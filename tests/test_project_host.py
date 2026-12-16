import json
import os
import shutil
import signal
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from threading import Event
from uuid import uuid4

import pytest
from test_project_start import git, repo  # noqa: F401
from test_registration import Board, enroll

from orchestrator.application.project_host import ProjectHost, database
from orchestrator.application.project_start import DiscoveryError
from orchestrator.persistence.store import StateStore, StoreError

PANEL = {"session": "local-test", "pane_id": "w1:p1"}

CHILD = """
import sys, os, signal
from pathlib import Path
from orchestrator.application.project_start import discover, DiscoveryError
from orchestrator.application.project_host import ProjectHost, stopping
host = ProjectHost(discover(Path(sys.argv[1])), {"session": "local-test"})
try:
    with stopping() as stop, host.owned():
        if sys.argv[2] == "wait":
            print("ready", flush=True)
            stop.wait(10)
        else:
            event = host.queue.next_event()
            if sys.argv[2] == "record":
                host.queue.transition(event, host.dispatch(event))
            os.kill(os.getpid(), signal.SIGKILL)
except DiscoveryError as exc:
    print(exc, flush=True)
"""


@pytest.fixture(autouse=True)
def adapter_context(monkeypatch):
    # Local queue tests only. No Herdr calls or runtime identities are created.
    monkeypatch.setenv("HERDR_ENV", "1")


def child(root, mode):
    return subprocess.Popen([sys.executable, "-c", CHILD, str(root), mode],
                            stdout=subprocess.PIPE, text=True)


def test_process_exclusion_and_separate_projects(repo, tmp_path):  # noqa: F811
    other = tmp_path / "second"
    git(tmp_path, "clone", str(repo), str(other))
    board = Board()
    enroll(repo, board)
    enroll(other, board)
    processes = []
    try:
        for directory in (repo, repo, other):
            processes.append(child(directory, "wait"))
        assert sorted(p.stdout.readline().strip() for p in processes) == [
            "HOST_ACTIVE", "ready", "ready",
        ]
    finally:
        for p in processes:
            p.terminate()
            p.wait(timeout=5)


@pytest.mark.parametrize("stage", ["claim", "record"])
def test_crash_recovery_does_not_repeat_recorded_observation(repo, stage):  # noqa: F811
    project, key = enroll(repo, Board()), uuid4()
    with database(project) as q:
        first = q.enqueue(key, "observe")
    p = child(repo, stage)
    assert p.wait(timeout=8) == -signal.SIGKILL
    old = git(repo, "rev-parse", "HEAD").stdout.strip()
    git(repo, "commit", "--allow-empty", "-m", "move")
    new = git(repo, "rev-parse", "HEAD").stdout.strip()
    with ProjectHost(project, PANEL).owned() as host:
        ack = host.step(Event())
        assert ack.phase == "acked" and ack.operation == first.operation
        assert json.loads(ack.result)["head"] == (old if stage == "record" else new)
    with ProjectHost(project, PANEL).owned() as host:
        assert host.queue.enqueue(key, "observe") == ack
        assert host.step(Event()) is None


def test_stop_during_operation_preserves_result_and_stops_dispatch(repo):  # noqa: F811
    project, stop = enroll(repo, Board()), Event()
    keys = [uuid4(), uuid4()]
    with ProjectHost(project, PANEL).owned() as host:
        for key in keys:
            host.queue.enqueue(key, "observe")

        def dispatch(event):
            stop.set()
            return "once"

        host.dispatch = dispatch
        assert host.step(stop) is None
        assert host.step(stop) is None
        assert [host.queue.get(k).phase for k in keys] == ["recorded", "pending"]
    with ProjectHost(project, PANEL).owned() as host:
        assert host.step(Event()).result == "once"
        assert host.step(Event()).key == str(keys[1])


def test_concurrent_retries_and_stale_ack(repo):  # noqa: F811
    project, key = enroll(repo, Board()), uuid4()

    def submit(_):
        with database(project) as queue:
            return queue.enqueue(key, "observe")

    with ThreadPoolExecutor(4) as pool:
        assert len(set(pool.map(submit, range(8)))) == 1
    with ProjectHost(project, PANEL).owned() as host:
        ack = host.step(Event())
        with pytest.raises(StoreError, match="STALE"):
            host.queue.transition(ack)
        with pytest.raises(StoreError, match="UNKNOWN"):
            host.queue.enqueue(uuid4(), "merge")
        assert host.queue.get(key) == ack


def test_copied_database_rejected(repo, tmp_path):  # noqa: F811
    board = Board()
    other = tmp_path / "other"
    git(tmp_path, "clone", str(repo), str(other))
    first, second = enroll(repo, board), enroll(other, board)
    with database(first) as queue:
        queue.enqueue(uuid4(), "observe")
    path = "AgentCoordinator/state.sqlite3"
    shutil.copy(repo / path, other / path)
    with pytest.raises(StoreError, match="MISMATCH"):
        database(second)


@pytest.mark.parametrize("bad", ["symlink", "mode", "v1"])
def test_dont_adopt_unsafe_or_v1_state(repo, tmp_path, bad):  # noqa: F811
    project = enroll(repo, Board())
    path = repo / "AgentCoordinator/state.sqlite3"
    original = tmp_path / "v1"
    with StateStore(original):
        pass
    if bad == "symlink":
        path.symlink_to(original)
    else:
        shutil.copy(original, path)
        os.chmod(path, 0o600 if bad == "v1" else 0o644)
    with pytest.raises((StoreError, DiscoveryError)):
        database(project)
    assert original.read_bytes() == path.read_bytes()
