"""One three-task delivery on real Git/SQLite, with controlled session and board peers."""

import asyncio
import multiprocessing
import subprocess
import sys
from pathlib import Path
from uuid import uuid4

from test_epic_start import setup as epic_setup  # noqa: F401
from test_integration_control import T1, T2, approve, finish, task
from test_integration_control import setup as control_setup  # noqa: F401

from orchestrator.application.epic_integration_service import EpicIntegrationService
from orchestrator.application.worktree_service import WorktreeService
from orchestrator.domain.policy import Actor, Role
from orchestrator.domain.states import TaskState
from orchestrator.persistence.store import StateStore

SNAPSHOT = Path(__file__).resolve().parents[1] / "scripts/offline_snapshot.py"


def test_three_tasks_attention_correction_restore_and_main(control_setup, tmp_path_factory):  # noqa: F811
    control, runtime, _, board, peers = control_setup
    target = dict(project_id="p", epic_run_id="e")
    names = ("F-01", "F-02", "F-03")
    settings = control.settings
    store = control.store

    async def call(tool, **args):
        reply = await runtime.call_async(tool, {"project_id": "p", **args})
        assert reply.ok, (tool, reply.code, reply.message)
        return reply.data

    def context(t):
        return [
            op.result["context"]
            for op in store.get_operations("e", kind="task_review_request")
            if op.task_run_id == t.id
        ][-1]

    async def workers():
        for identity in (T1, T2):
            await call(
                "task_start", epic_run_id="e", task=control.scheduler.selection.specs[identity]
            )
        assert {t.worker_slot for t in store.get_tasks("e")} == {1, 2}
        for name in names:
            t = task(control, name)
            finish(control, peers, name)
            await call("task_schedule", **target)
            if name == "F-01":
                blocked = await call(
                    "task_block_review",
                    task_run_id=t.id,
                    decision=dict(
                        version=1,
                        result="NEEDS_INPUT",
                        context_id=context(t)["context_id"],
                        reason="Select fixture label",
                        input_required="Supply a label",
                        responsible_role="User",
                    ),
                )
                assert store.get_task(t.id).worker_slot is None
                await call(
                    "resume_task",
                    task_run_id=t.id,
                    decision=dict(
                        version=1,
                        input_id=str(uuid4()),
                        blocker_id=blocked["blocker_id"],
                        answer="Use the approved fixture label",
                    ),
                )
                assert store.get_task(t.id).codex_session_id == t.codex_session_id
            if name == "F-02":
                old = context(t)
                await call(
                    "task_request_changes",
                    task_run_id=t.id,
                    request_key="fix",
                    decision=dict(
                        version=1,
                        result="CHANGES_REQUESTED",
                        context_id=old["context_id"],
                        issues=[
                            dict(
                                number=1,
                                problem="Missing fixture explanation",
                                requested_change="Document fixture",
                                acceptance_criteria=["Verified"],
                            )
                        ],
                    ),
                )
                finish(control, peers, name)
                await call("task_schedule", **target)
                assert context(t)["task_commit"] != old["task_commit"]
                assert store.get_task(t.id).codex_session_id == t.codex_session_id
            await call(
                "task_approve",
                task_run_id=t.id,
                request_key="approve-" + name,
                decision=approve(context(t)),
            )
            await call(
                "task_merge",
                task_run_id=t.id,
                request_key="merge-" + name,
                verification_key="verify-" + name,
            )
            await call("task_schedule", **target)
            assert store.get_task(t.id).internal_status == TaskState.DONE

    asyncio.run(workers())
    assert all(t["status"] == "Done" for t in board.tasks)
    epic = store.get_epic("e")
    records = store.get_tasks("e")
    expected = {t.id: (t.codex_session_id, t.merge_commit, t.worktree_path) for t in records}
    assert len(expected) == 3 and all(t.worker_slot is None for t in records)
    root = settings.sqlite_path.parent
    config = root / "operator.toml"
    config.write_text(
        'repository="repo with spaces"\nworktree_root="trees"\nsqlite_path="state.db"\n'
    )
    private_note = Path(records[0].worktree_path) / "operator-note"
    private_note.write_text("Preserve uncommitted work\n")
    store.db.execute("PRAGMA journal_mode=WAL")
    store.close()
    vault = tmp_path_factory.mktemp("offline-backup")
    snapshot = vault / "snapshot"

    def run(*args, check=True):
        return subprocess.run([sys.executable, SNAPSHOT, *args], check=check, capture_output=True)

    run("save", snapshot, root, config)
    run("verify", snapshot)
    assert run("restore", snapshot, root, check=False).returncode != 0
    root.rename(vault / "preserved-original")
    run("restore", snapshot, root)
    assert private_note.read_text() == "Preserve uncommitted work\n"
    # Restart into a different OS process with a fresh SQLite connection and Git adapter.
    controller = multiprocessing.get_context("spawn").Process(
        target=verify_restored_delivery,
        args=(settings, expected, names, epic.branch),
    )
    controller.start()
    try:
        controller.join(120)
        assert controller.exitcode == 0
    finally:
        if controller.is_alive():
            controller.kill()
            controller.join()
    # Mutating a copy after a successful restore must invalidate its inventory.
    (snapshot / "files/operator.toml").write_text("changed")
    assert run("verify", snapshot, check=False).returncode != 0


def verify_restored_delivery(settings, expected, names, epic_branch):
    with StateStore(settings.sqlite_path) as reopened:
        assert reopened.db.execute("PRAGMA journal_mode").fetchone() == ("wal",)
        restored = reopened.get_tasks("e")
        assert expected == {
            t.id: (t.codex_session_id, t.merge_commit, t.worktree_path) for t in restored
        }
        trees = WorktreeService(settings, reopened)
        for t in restored:
            assert trees.verify_owned_worktree(t) == t.current_commit
            assert trees.git.contains_commit(epic_branch, t.merge_commit)
        command = (
            sys.executable,
            "-c",
            "from pathlib import Path; "
            "assert [p.read_text() for p in sorted(Path('.').glob('*.result'))]"
            " == ['verified\\n'] * 3",
        )
        manager = EpicIntegrationService(
            settings, reopened, expected_task_ids=names, test_command=command
        )
        coordinator = Actor(actor_id="c", role=Role.COORDINATOR, project_id="p")
        assert manager.verify_epic(coordinator, "e", key="aggregate").status == "SUCCEEDED"
        review = manager.register_epic_review(
            coordinator, "e", verification_key="aggregate", key="review", approved=True
        )
        merge = manager.merge_epic_to_main(coordinator, "e", key="deliver")
        sha = merge.result["merge_commit"]
        assert trees.git.parents(sha) == (
            review.result["target_commit"],
            review.result["source_commit"],
        )
        assert (
            manager.verify_main_merge(coordinator, "e", merge_key="deliver", key="final").status
            == "SUCCEEDED"
        )
        assert manager.merge_epic_to_main(coordinator, "e", key="deliver").id == merge.id
        assert trees.git.head("main") == sha


def test_snapshot_includes_uncheckpointed_wal_and_does_not_replace_existing_backup(tmp_path):
    import sqlite3

    root = tmp_path / "deployment"
    repo = root / "repo"
    repo.mkdir(parents=True)
    subprocess.run(["git", "init", "-q", "-b", "main", repo], check=True)
    config = root / "local.toml"
    config.write_text('repository="repo"\nworktree_root="trees"\nsqlite_path="state.db"\n')
    database = root / "state.db"
    with StateStore(database) as state:
        state.db.execute("PRAGMA journal_mode=WAL")
        state.db.execute("PRAGMA wal_autocheckpoint=0")
        state.db.execute("CREATE TABLE probe (value TEXT)")
        state.db.execute("INSERT INTO probe VALUES ('committed-in-wal')")
        assert Path(str(database) + "-wal").stat().st_size > 0
        snapshot = tmp_path / "backup"
        cmd = [sys.executable, SNAPSHOT, "save", snapshot, root, config]
        subprocess.run(cmd, check=True, capture_output=True)
        assert subprocess.run(cmd, capture_output=True).returncode != 0
    with sqlite3.connect(snapshot / "files/state.db") as copied:
        assert copied.execute("SELECT value FROM probe").fetchall() == [("committed-in-wal",)]
