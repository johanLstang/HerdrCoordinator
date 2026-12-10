"""F46. Independent Linux processes, real Git/SQLite, controlled native runtime."""

import asyncio
import fcntl
import multiprocessing
import os
import shutil
import signal
import time
from contextlib import ExitStack, contextmanager
from contextvars import copy_context
from uuid import uuid4

import pytest
from test_coordinator_runtime import setup as coordinator_setup  # noqa: F401
from test_epic_start import setup as epic_setup  # noqa: F401
from test_task_start import setup as task_setup  # noqa: F401

from orchestrator.adapters.git import MergeIntent
from orchestrator.application.coordinator_runtime_service import (
    CoordinatorError,
    CoordinatorRuntimeService,
)
from orchestrator.application.epic_start_service import EpicStartError, EpicStartService
from orchestrator.application.task_start_service import TaskStartError, TaskStartService
from orchestrator.persistence.store import StateStore, StoreError
from orchestrator.process_lock import OwnershipError, task_lock


@contextmanager
def process(target):
    # Each controller opens a separate SQLite connection. Pipes place the contender
    # at an exact operation boundary without relying on process start time or sleep.
    ctx = multiprocessing.get_context("fork")
    reader, writer = ctx.Pipe(duplex=False)
    child = ctx.Process(target=target, args=(writer,))
    child.start()
    writer.close()
    try:
        assert reader.poll(15), "owner did not reach the requested checkpoint"
        yield child, reader.recv()
    finally:
        if child.is_alive():
            child.kill()
        child.join(10)
        reader.close()
        assert not child.is_alive()


@pytest.mark.parametrize("scope", ["project", "epic"])
def test_competing_run_ids_get_one_durable_owner(scope, coordinator_setup, epic_setup):  # noqa: F811
    coord, actor, coord_native, processes = coordinator_setup
    epic, _, integration, epic_native = epic_setup
    native = coord_native if scope == "project" else epic_native

    def start(db, run_id):
        if scope == "project":
            service = CoordinatorRuntimeService(
                coord.settings, db, native, coord.spec, actor, run_id, codex=native,
                processes=processes,
            )
            return service.start(actor)
        service = EpicStartService(epic.settings, db, native, epic.spec,
                                   integration.model_copy(update={"epic_run_id": run_id}), native)
        return asyncio.run(service.start(actor, actor.project_id, epic.spec.epic_id, run_id))

    def owner(pipe):
        def slow_prompt(*args, **kwargs):
            pipe.send(native.starts)
            signal.pause()

        native.prompt = slow_prompt
        with StateStore(epic.settings.sqlite_path) as db:
            start(db, "first")

    error = CoordinatorError if scope == "project" else EpicStartError
    with process(owner) as (_, starts):
        assert starts == 1
        with pytest.raises(error, match="BUSY"):
            start(epic.store, "second")
    # Death frees the kernel lock. The surviving claim still excludes another run.
    conflict = StoreError if scope == "project" else EpicStartError
    reason = "uniqueness" if scope == "project" else "ALREADY_OWNED"
    with pytest.raises(conflict, match=reason):
        start(epic.store, "second")
    runs = (epic.store.project_coordinators("p") if scope == "project" else epic.store.get_runs())
    assert [r.id for r in runs] == ["first"]
    assert native.starts == 0


def test_killed_worker_launcher_reconciles_live_agent_before_ack(task_setup):  # noqa: F811
    service, actor, spec, native, history = task_setup

    def owner(pipe):
        # The external fake runtime remains observable across controller death.
        original = native.start_agent

        def slow_start(*args):
            original(*args)
            pipe.send((native.workspaces, native.agents, native.starts))
            signal.pause()

        native.start_agent = slow_start
        with StateStore(service.settings.sqlite_path) as db:
            TaskStartService(service.settings, db, native, history).start(actor, "epic-run", spec)

    with process(owner) as (child, external):
        native.workspaces, native.agents, native.starts = external
        run, = service.store.get_tasks("epic-run")
        assert run.worker_slot == 1
        assert service.store.get_operation("p", "start_runtime", run.id).result[
            "stage"
        ] == "AGENT_START_REQUESTED"
        with pytest.raises(TaskStartError, match="TASK_START_BUSY"):
            service.start(actor, "epic-run", spec)
        with pytest.raises(TaskStartError, match="CAPACITY"):
            service.start(actor, "epic-run", spec | {"task_id": "other"})
        child.kill()
        child.join(10)
        assert child.exitcode == -signal.SIGKILL

    result = service.start(actor, "epic-run", spec)
    assert result["status"] == "CONFIRMED" and result["task"]["id"] == run.id
    assert service.start(actor, "epic-run", spec)["status"] == "EXISTING"
    assert native.starts == len(native.agents) == len(native.workspaces) == len(native.sent) == 1
    assert [t.worker_slot for t in service.store.get_tasks("epic-run")] == [1]


def test_stale_context_cannot_write_after_reacquire_or_invert_order(task_setup):  # noqa: F811
    service, actor, spec, _, _ = task_setup
    def lock():
        return task_lock(service.settings.sqlite_path, actor.project_id, spec["task_id"],
                         busy=TaskStartError("busy"), unavailable=TaskStartError("unavailable"))

    with lock() as first:
        old = copy_context()
        first.check()
    with lock() as current:
        current.check()
        with pytest.raises(OwnershipError):
            old.run(first.check)
        with pytest.raises(OwnershipError):
            old.run(service.claim, actor, "epic-run", spec)
        with pytest.raises(OwnershipError):
            old.run(service.worktrees.git.run, "branch", "expired-owner")
        with pytest.raises(OwnershipError):
            old.run(lambda: service.store.db.execute("CREATE TABLE stale (x)"))
    with service.integration._lock(), pytest.raises(TaskStartError, match="BUSY"):
        service.start(actor, "epic-run", spec)
    assert not service.store.get_tasks("epic-run")
    assert service.worktrees.git.head("expired-owner") is None


def test_forked_child_cannot_write_or_keep_parents_lock_alive(task_setup):  # noqa: F811
    service, actor, spec, _, _ = task_setup
    git = service.worktrees.git

    def stale_child(pipe):
        with pytest.raises(OwnershipError):
            git.set_owner("main", "forked-controller")
        pipe.send(True)
        signal.pause()

    with ExitStack() as children:
        with service.integration._lock():
            child, rejected = children.enter_context(process(stale_child))
            assert rejected
        # A long-lived fork must not pin its parent's now-released descriptor.
        service.claim(actor, "epic-run", spec)
        assert child.is_alive()
        assert git.owner("main") is None


def test_inflight_git_retains_repository_lock_after_controller_death(task_setup, tmp_path):  # noqa: F811
    service, _, _, _, _ = task_setup
    git = service.worktrees.git
    base = git.head("main")
    git.run("checkout", "-b", "feature/epic-incoming")
    git.run("commit", "--allow-empty", "-m", "Incoming fixture")
    source = git.head("feature/epic-incoming")
    git.run("checkout", "main")
    operation = str(uuid4())
    entered, finish = tmp_path / "entered", tmp_path / "continue"

    def owner(pipe):
        # The command performs a real Git write once the test releases the FIFO.
        executable = tmp_path / "git"
        executable.write_text(
            '#!/bin/sh\ncase " $* " in *" merge --no-ff "*)\n'
            'touch "$F46_ENTERED"\n'
            'for i in $(seq 1 200); do [ -f "$F46_FINISH" ] && break; sleep 0.05; done\n'
            '[ -f "$F46_FINISH" ] || exit 1\n;; esac\n'
            'exec "$F46_GIT" "$@"\n'
        )
        executable.chmod(0o700)

        os.environ.update(F46_GIT=shutil.which("git"), F46_ENTERED=str(entered),
                          F46_FINISH=str(finish), PATH=str(tmp_path) + ":" + os.environ["PATH"])
        with service.integration._lock():
            pipe.send(True)
            git.merge_commit(git.repository, MergeIntent(
                "merge_epic_to_main", "feature/epic-incoming", "main", source, base, operation,
            ))

    with process(owner) as (controller, _):
        deadline = time.monotonic() + 5
        while not entered.exists() and time.monotonic() < deadline:
            time.sleep(0.02)
        assert entered.exists()
        controller.kill()
        controller.join(10)
        try:
            with (git.common_dir / "herdr-integration.lock").open("rb") as fd:
                with pytest.raises(BlockingIOError):
                    fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        finally:
            finish.touch()
    with service.integration._lock():
        merged = git.head("main")
        assert git.parents(merged) == (base, source)
        assert f"herdr-operation:{operation}" in git.run("show", "-s", "--format=%B", merged)
