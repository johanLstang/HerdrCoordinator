from pathlib import Path
from uuid import uuid4

import pytest
from test_project_delivery import host, pilot, repo, team  # noqa: F401

from orchestrator.adapters.git import GitAdapter
from orchestrator.application import project_delivery as delivery
from orchestrator.application import project_review as review
from orchestrator.application.project_checkout import Checkout
from orchestrator.application.project_host import database
from orchestrator.application.project_order import OrderError


@pytest.fixture
def interrupted(pilot, monkeypatch):  # noqa: F811
    h, board, line = pilot
    monkeypatch.setattr(h.team, "confirm_inactive", lambda slot: True)
    monkeypatch.setattr(review, "operator_connection", delivery.operator_connection)
    calls = []

    def act(member, prompt, bind, invoke):
        turn = str(uuid4())
        calls.append((prompt, turn))
        bind(turn)
        item = h.queue.work(board.task["taskId"])
        invoke(turn, "working", {"correlation": item["correlation"]})
        invoke(turn, "write_file", dict(path="a.py", content="x = 1\n"))
        invoke(turn, "request_commit", dict(key=item["key"]))

    monkeypatch.setattr(delivery, "run_turn", act)
    return h, board, line, calls


def cut(patch, target, method, when):
    original = getattr(target, method)

    def invoke(*args, **kw):
        if when == "after":
            original(*args, **kw)
        raise ConnectionError

    patch.setattr(target, method, invoke)


@pytest.mark.parametrize("when", ["before", "after"])
@pytest.mark.parametrize("method", ["claim", "create", "worker_commit_object",
                                    "worker_update_ref", "worker_sync_index"])
def test_repeat_after_each_boundary(interrupted, monkeypatch, method, when):
    h, board, line, calls = interrupted
    task = board.task["taskId"]
    with monkeypatch.context() as patch:
        if method == "claim":
            write = board.write

            async def fail(name, data):
                if name != "update_task_status" or when == "after":
                    await write(name, data)
                if name == "update_task_status":
                    raise ConnectionError

            patch.setattr(board, "write", fail)
        else:
            cut(patch, Checkout if method == "create" else GitAdapter, method, when)
        with pytest.raises(ConnectionError):
            delivery.Delivery(h).start(line)
    prior = h.queue.work(task)
    h.queue.close()
    with database(h.project) as new:
        h.queue = h.team.slots.queue = new
        first = delivery.Delivery(h).start(line)
        assert first["phase"] == "COMMITTED" and first == delivery.Delivery(h).start(line)
        saved = new.work(task)
        assert all(saved[k] == prior[k] for k in ("key", "run", "revision", "session"))
        assert first["commit"] == prior.get("candidate", first["commit"])
        git = GitAdapter(h.root)
        assert git.parents(saved["commit"]) == (saved["base"],)
        assert len(calls) == 1 and board.task["version"] == 2
        assert board.writes == ["update_epic_status", "update_task_status"]


def test_recovery_preserves_edits_after_ref_update(interrupted, monkeypatch):
    h, board, line, _ = interrupted
    with monkeypatch.context() as patch:
        cut(patch, GitAdapter, "worker_update_ref", "after")
        with pytest.raises(ConnectionError):
            delivery.Delivery(h).start(line)
    pending = h.queue.work(board.task["taskId"])
    draft = Path(pending["path"])/"a.py"
    draft.write_text("changed outside")
    with pytest.raises(OrderError, match="FILES_CHANGED"):
        delivery.Delivery(h).start(line)
    assert h.queue.work(board.task["taskId"]) == pending
    assert draft.read_text() == "changed outside" and board.task["status"] == "InProgress"


@pytest.mark.parametrize("point", ["unknown", "sent", "bound", "acknowledged"])
def test_no_redispatch_after_lost_start_or_ack(interrupted, monkeypatch, point):
    h, board, line, calls = interrupted
    history = []

    def interrupt(member, prompt, bind, invoke):
        turn = str(uuid4())
        calls.append(turn)
        if point != "unknown":
            history.append(dict(id=turn, status="interrupted", items=[
                dict(type="userMessage", content=[dict(type="text", text=prompt)])]))
        if point in ("bound", "acknowledged"):
            bind(turn)
        if point == "acknowledged":
            w = h.queue.work(board.task["taskId"])
            invoke(turn, "working", dict(correlation=w["correlation"]))
            invoke(turn, "write_file", dict(path="a.py", content="draft"))
        raise ConnectionError

    monkeypatch.setattr(delivery, "run_turn", interrupt)
    with pytest.raises(ConnectionError):
        delivery.Delivery(h).start(line)
    w = h.queue.work(board.task["taskId"])
    response = dict(thread=dict(id=w["session"], turns=history, status=dict(type="idle")))
    monkeypatch.setattr(h.team.members[w["worker"]][0], "call", lambda *_: response, raising=False)
    for _ in range(2):
        if point == "unknown":
            with pytest.raises(OrderError, match="START_UNCERTAIN"):
                delivery.Delivery(h).start(line)
        else:
            assert delivery.Delivery(h).start(line)["phase"] == "PAUSED"
        assert len(calls) == 1 and h.team.slots.get(1).run
    if point == "acknowledged":
        assert (Path(w["path"])/"a.py").read_text() == "draft"


def test_unverified_original_thread_blocks_replacement(monkeypatch):
    from types import SimpleNamespace

    from orchestrator.adapters.herdr import HerdrError
    from orchestrator.adapters.team_agent import Channel

    channel = Channel.__new__(Channel)
    calls = []

    def call(method, params):
        calls.append(method)
        if method == "thread/resume":
            raise HerdrError("CODEX_REPLY_UNVERIFIED")

    monkeypatch.setattr(channel, "call", call)
    monkeypatch.setattr(channel, "send", lambda _: None)
    with pytest.raises(HerdrError, match="ORIGINAL_SESSION_UNVERIFIED"):
        channel.initialize("Worker-2", "/neutral", SimpleNamespace(name="read"), [],
                           resume={"session": str(uuid4())})
    assert calls == ["initialize", "thread/resume"]
