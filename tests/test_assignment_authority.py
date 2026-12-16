import json
import socket
from concurrent.futures import ThreadPoolExecutor
from threading import Event

import pytest
from pydantic import ValidationError

from orchestrator.application.assignment_authority import (
    AccessDenied,
    AssignmentAuthority,
    Connection,
    Turn,
)
from orchestrator.domain.assignment import Assignment, Receipt, Report
from orchestrator.domain.policy import Role


def assign(host, coordinator, worker, run="run", files=("src/a.py",)):
    return host.assign(coordinator, worker, task_run_id=run, worktree_id=f"wt-{run}",
                       files=files, instruction="Implement A")


def wire(turn, **changes):
    return json.dumps(dict(
        version=1, kind="report", report_id="one", ref=turn.assignment.ref.model_dump(),
        status="READY_FOR_REVIEW", summary="A", files_changed=["src/a.py"], tests=["pytest"],
        limitations=[],
    ) | changes)


@pytest.fixture
def bound():
    host = AssignmentAuthority("project")
    coordinator, worker = socket.socketpair()
    with coordinator, worker:
        c = host.register(coordinator, "control", Role.COORDINATOR)
        w = host.register(worker, "session", Role.WORKER)
        yield host, c, w, assign(host, c, w)


@pytest.mark.parametrize("role,allowed", [
    ("worker", {"read", "write", "test", "request_commit"}),
    ("idle", set()),
    ("coordinator", {"review", "request_integration"}),
    ("integration", {"verify", "merge", "board_update"}),
])
def test_role_matrix(bound, role, allowed):
    host, c, w, turn = bound
    idle = host.register(object(), "idle", Role.WORKER)
    actor = dict(worker=turn, idle=idle, coordinator=c, integration=host._integration)[role]
    calls = []
    for action in ("read", "write", "test", "request_commit", "review", "request_integration",
                   "verify", "merge", "board_update", "commit", "exec"):
        path = "src/a.py" if action in ("read", "write") else None
        if action in allowed:
            host.execute(actor, turn.assignment.ref, action, calls.append, path=path)
        else:
            with pytest.raises(AccessDenied):
                host.execute(actor, turn.assignment.ref, action, calls.append, path=path)
    assert calls == [turn.assignment] * len(allowed)


def test_only_registered_handle_for_this_dispatch_can_act(bound):
    host, c, w, turn = bound
    ref = turn.assignment.ref
    other = host.register(object(), "other", Role.WORKER)
    for sender in (w, other, Turn(w, turn.assignment), Turn(other, turn.assignment),
                   Connection(w.transport, w.session, Role.INTEGRATION)):
        with pytest.raises(AccessDenied):
            host.execute(sender, ref, "write", pytest.fail, path="src/a.py")
        with pytest.raises(AccessDenied):
            host.report(sender, wire(turn))
    for prop in ("project_id", "session_id", "epoch", "task_run_id", "revision"):
        changed = ref.model_dump() | {prop: 55 if prop == "revision" else "other"}
        with pytest.raises(AccessDenied):
            host.report(turn, wire(turn, ref=changed))
    for role in ("Integration", "Coordinator"):
        with pytest.raises(AccessDenied):
            host.report(turn, wire(turn, role=role))
    with pytest.raises(AccessDenied):
        host.register(object(), "service", Role.INTEGRATION)
    with pytest.raises(AccessDenied):
        host.register(w.transport, "fake", Role.COORDINATOR)
    with pytest.raises(AccessDenied):
        assign(host, c, other)
    with pytest.raises(AccessDenied):
        assign(host, c, w, "new")
    with pytest.raises(AccessDenied):
        assign(host, w, other, "other")
    with pytest.raises(AccessDenied):
        host.execute(turn, ref, "write", pytest.fail, path="src/b.py")
    with pytest.raises(AccessDenied):
        host.report(turn, wire(turn, files_changed=["src/b.py"]))


def test_connection_cannot_send_report_for_another_turn(bound):
    host, c, w, turn = bound
    remote = host.register(object(), "not-the-sender", Role.WORKER)
    wrong = assign(host, c, remote, "other")
    c.transport.sendall(wire(turn).encode() + b"\n")
    with w.transport.makefile("r") as stream:
        payload = stream.readline()
    with pytest.raises(AccessDenied):
        host.report(wrong, payload)
    assert host.report(turn, payload).ref == turn.assignment.ref
    host.disconnect(w)
    with pytest.raises(AccessDenied):
        host.report(turn, payload)


def test_version_and_receipt_replay(bound):
    host, _, _, turn = bound
    msg = wire(turn)
    receipt = host.report(turn, msg)
    assert receipt is host.report(turn, json.dumps(json.loads(msg), sort_keys=True))
    for obj in (turn.assignment, receipt, Report.model_validate_json(msg)):
        assert type(obj).model_validate_json(obj.model_dump_json()) == obj
        for version in (True, 1.0, "1", 2):
            with pytest.raises(ValidationError):
                type(obj).model_validate_json(json.dumps(obj.model_dump() | {"version": version}))
    assert isinstance(receipt, Receipt) and isinstance(turn.assignment, Assignment)
    for invalid in [wire(turn, summary="conflict"), wire(turn, kind="receipt"),
                    msg.replace('"version": 1', '"version": 1, "version": 1', 1)]:
        with pytest.raises(AccessDenied):
            host.report(turn, invalid)


def test_same_session_reassigned_then_host_restarted(bound):
    host, c, w, first = bound
    host.report(first, wire(first))
    host.revoke(c, first)
    with pytest.raises(AccessDenied):
        host.report(first, wire(first))
    second = assign(host, c, w)
    assert second.assignment.ref.revision > first.assignment.ref.revision
    with pytest.raises(AccessDenied):
        host.report(first, wire(second, report_id="fresh"))
    with pytest.raises(AccessDenied):
        host.report(second, wire(first))
    with pytest.raises(AccessDenied):
        host.revoke(c, first)
    assert host.report(second, wire(second, report_id="two"))
    restart = AssignmentAuthority("project")
    c2 = restart.register(c.transport, c.session, c.role)
    w2 = restart.register(w.transport, w.session, w.role)
    current = assign(restart, c2, w2)
    assert current.assignment.ref.epoch != first.assignment.ref.epoch
    for stale in (first, current):
        with pytest.raises(AccessDenied):
            restart.report(stale, wire(first))
    restart.disconnect(c2)
    with pytest.raises(AccessDenied):
        restart.report(current, wire(current))


@pytest.mark.parametrize("path", [".", "../x", "/tmp/file", "a//b", ".git/config",
                                  "AgentCoordinator/state", "x\\b", "a/../x"])
def test_worker_file_scope(bound, path):
    host, c, w, turn = bound
    host.revoke(c, turn)
    with pytest.raises(ValidationError):
        assign(host, c, w, files=(path,))


def test_revoke_serializes_with_active_write(bound):
    host, c, w, turn = bound
    started, release = Event(), Event()

    def write(item):
        started.set()
        assert release.wait(5)
        return item.worktree_id

    with ThreadPoolExecutor(max_workers=2) as pool:
        future = pool.submit(host.execute, turn, turn.assignment.ref, "write", write,
                             path="src/a.py")
        assert started.wait(5)
        revoke = pool.submit(host.revoke, c, turn)
        assert not revoke.done()
        release.set()
        assert future.result() == "wt-run"
        revoke.result()
    with pytest.raises(AccessDenied):
        host.execute(turn, turn.assignment.ref, "write", pytest.fail, path="src/a.py")
