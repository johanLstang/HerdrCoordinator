"""F-83. A stopped V1 installation and a separate, crash-safe V2 database."""

import hashlib
import sqlite3
import subprocess
import sys
from contextlib import closing
from pathlib import Path
from uuid import uuid4

import pytest
from test_coordinator_persistence import coordinator
from test_persistence import epic, task
from test_project_start import git

from orchestrator.adapters import team_agent
from orchestrator.adapters.herdr import HerdrError
from orchestrator.domain.models import Operation, utc_now
from orchestrator.persistence.project_queue import APPLICATION, ProjectQueue
from orchestrator.persistence.store import StateStore, StoreError

SNAPSHOT = Path(__file__).resolve().parents[1] / "scripts/offline_snapshot.py"
ADDED = {
    8: ["decisions"], 7: ["reservations", "scheduling"], 6: ["plan_cards"],
    5: ["plans"], 4: ["reports"], 3: ["work"], 2: ["assignments", "workers"],
}


def old_queue(path, version):
    with ProjectQueue(path, "pilot") as q:
        event = q.enqueue(uuid4(), "observe")
        with q.transaction() as db:
            for introduced, tables in ADDED.items():
                if introduced > version:
                    for table in tables:
                        db.execute("DROP TABLE " + table)
            db.execute(f"PRAGMA user_version={version}")
    return event


@pytest.mark.parametrize("version", range(1, 9))
def test_upgrade_each_project_schema_twice(tmp_path, version):
    path = tmp_path / "queue"
    event = old_queue(path, version)
    for _ in range(2):
        with ProjectQueue(path, "pilot") as queue:
            assert queue.db.execute("PRAGMA user_version").fetchone() == (8,)
            assert queue.db.execute("PRAGMA application_id").fetchone() == (APPLICATION,)
            assert queue.get(event.key) == event
            assert not queue.db.execute("PRAGMA foreign_key_check").fetchall()
            assert queue.db.execute("PRAGMA integrity_check").fetchall() == [("ok",)]


def test_process_exit_inside_migration_leaves_original_version_and_event(tmp_path):
    path = tmp_path / "queue"
    event = old_queue(path, 1)
    child = """
import os, sys
from pathlib import Path
from orchestrator.domain.models import Operation, utc_now
from orchestrator.persistence.project_queue import ProjectQueue
class Crash(ProjectQueue):
    def initialize(self):
        def stop(sql):
            if sql.startswith("CREATE TABLE decisions"):
                os._exit(73)
        self.db.set_trace_callback(stop)
        super().initialize()
Crash(Path(sys.argv[1]), "pilot")
"""
    assert subprocess.run([sys.executable, "-c", child, path]).returncode == 73
    with closing(sqlite3.connect(path)) as db:
        assert db.execute("PRAGMA user_version").fetchone() == (1,)
        assert not db.execute("SELECT 1 FROM sqlite_master WHERE name='workers'").fetchone()
    with ProjectQueue(path, "pilot") as q:
        assert q.get(event.key) == event
        assert q.db.execute("PRAGMA user_version").fetchone() == (8,)


def test_unknown_version_never_migrates(tmp_path):
    path = tmp_path / "queue"
    old_queue(path, 99)
    before = path.read_bytes()
    with pytest.raises(StoreError, match="UNKNOWN_PROJECT_DATABASE"):
        ProjectQueue(path, "pilot")
    assert path.read_bytes() == before


@pytest.mark.parametrize("run", ["coordinator", "epic", "task", "pending", "closed", "empty"])
def test_upgrade_gate_is_separate_from_v1_backup(tmp_path, run):
    root, snapshot = tmp_path / "v1", tmp_path / "snapshot"
    root.mkdir()
    git(root, "init", "-q", "-b", "main", "repo")
    config = root / "config.toml"
    config.write_text('repository="repo"\nworktree_root="trees"\nsqlite_path="state.db"\n')
    path = root / "state.db"
    with StateStore(path) as store:
        if run == "coordinator":
            store.add_coordinator(coordinator())
        if run == "epic":
            store.add_epic(epic())
        if run in {"task", "pending", "closed"}:
            store.add_epic(epic(status="DONE", completed_at=utc_now()))
        if run == "task":
            store.add_task(task())
        if run == "pending":
            store.add_operation(Operation(project_id="test-project", epic_run_id="epic-run",
                                          kind="worker_commit", idempotency_key="pending"))
    before = hashlib.sha256(path.read_bytes()).digest()
    cmd = [sys.executable, SNAPSHOT]
    subprocess.run([*cmd, "save", snapshot, root, config], check=True)
    subprocess.run([*cmd, "verify", snapshot], check=True)
    result = subprocess.run([*cmd, "verify-upgrade", snapshot], capture_output=True)
    if run in {"empty", "closed"}:
        assert result.returncode == 0
    elif run == "pending":
        assert result.returncode and b"V1 operation needs reconciliation" in result.stderr
    else:
        assert result.returncode and b"V1 run is not confirmed complete" in result.stderr
    with pytest.raises(StoreError, match="UNKNOWN_PROJECT_DATABASE"):
        ProjectQueue(path, "pilot")
    assert hashlib.sha256(path.read_bytes()).digest() == before


def test_reject_changed_worker_profile_before_launch(tmp_path, monkeypatch):
    runtime = tmp_path / "runtime"
    runtime.mkdir()
    (runtime / "read.json").write_text(
        '{"workspace_access":"write","helper":"/private/tools/codex-linux-sandbox",'
        '"binary":"/private/bin/codex","binary_sha256":"' + team_agent.CODEX + '"}'
    )
    monkeypatch.setenv("HERDR_COORDINATOR_RUNTIME", str(runtime))
    with pytest.raises(HerdrError, match="READ_PROFILE_REQUIRED"):
        team_agent.profile(tmp_path / "repo")
