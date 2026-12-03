"""Distinct role launch profiles, real Git/SQLite, controlled native/board peers."""

import asyncio
import io
from copy import copy
from pathlib import Path

import pytest
from test_epic_start import setup as epic_setup  # noqa: F401
from test_integration_control import setup as control_setup  # noqa: F401
from test_reconciliation import start_one

from orchestrator.application.integration_control_service import IntegrationControlService
from orchestrator.application.session_recovery_service import (
    SessionRecoveryError,
    SessionRecoveryService,
)
from orchestrator.application.task_scheduler_service import TaskSchedulerService
from orchestrator.event_log import EventLog


@pytest.fixture
def separate_profiles(control_setup):  # noqa: F811
    original, _, actor, board, integration = control_setup
    workers = copy(integration)  # Share actual controlled pane/thread inventory.
    workers.sandbox = "workspace-write"
    workers.mcp_fingerprint = "controlled-worker-mcp-profile"
    old = original.scheduler
    scheduler = TaskSchedulerService(old.settings, old.store, old.selection, old.sync,
                                     workers, integration, processes=integration)
    control = IntegrationControlService(original.epic_start, scheduler,
                                        EventLog(stream=io.StringIO()))
    task = start_one(control, actor)
    parent = original.epic_start

    def recovery(*, resumers=True):
        return SessionRecoveryService(
            old.settings, old.store, old.selection.reader, project_id=actor.project_id,
            integrations=[parent],
            resumers={actor.epic_run_id: scheduler.resume} if resumers else None,
        )

    return control, actor, task, integration, workers, recovery


def test_native_worker_binding_uses_its_original_resumer_profile_after_reopen(separate_profiles):
    control, _, task, integration, workers, recovery = separate_profiles
    path = Path(task.worktree_path) / "uncommitted.txt"
    path.write_text("retain actual bytes\n")
    before = integration.starts, workers.starts, list(workers.sent), control.store.get_task(task.id)
    legacy = asyncio.run(recovery(resumers=False).audit.inspect())
    row = next(r for r in legacy["runs"] if r["run_id"] == task.id)
    assert "RUNTIME_BINDING_UNVERIFIED" in {f["code"] for f in row["findings"]}
    actual = asyncio.run(recovery().poll())
    assert all(r["stage"] == "CONNECTED" for r in actual["sessions"]), actual
    assert asyncio.run(recovery().poll()) == actual
    assert before == (integration.starts, workers.starts, list(workers.sent),
                      control.store.get_task(task.id))
    assert path.read_text() == "retain actual bytes\n"


def test_role_profile_fix_cannot_accept_changed_worker_mcp_binding(separate_profiles):
    control, _, task, integration, workers, recovery = separate_profiles
    before = integration.starts, workers.starts, list(workers.sent)
    workers.mcp_fingerprint = "not-the-original-worker-launch"
    actual = asyncio.run(recovery().poll())
    row = next(r for r in actual["sessions"] if r["run_id"] == task.id)
    assert row["stage"] == "ATTENTION" and "RUNTIME_BINDING_UNVERIFIED" in row["codes"]
    assert control.store.get_task(task.id).worker_slot == task.worker_slot
    assert before == (integration.starts, workers.starts, list(workers.sent))


def test_resumer_on_another_herdr_server_is_rejected_before_observation(separate_profiles):
    control, _, _, _, workers, recovery = separate_profiles
    workers.server_session = "unrelated-server"
    before = control.store.db.total_changes
    with pytest.raises(SessionRecoveryError, match="CONFIGURATION_INVALID"):
        recovery()
    assert control.store.db.total_changes == before


@pytest.mark.parametrize("field", ["store", "settings"])
def test_worker_lifecycle_cannot_cross_the_original_database_or_settings(separate_profiles, field):
    control, _, _, _, _, recovery = separate_profiles
    resume = control.scheduler.resume
    resume.lifecycle = copy(resume.lifecycle)
    if field == "store":
        resume.lifecycle.store = object()
    else:
        resume.lifecycle.settings = resume.settings.model_copy(update={"max_workers": 1})
    before = control.store.db.total_changes
    with pytest.raises(SessionRecoveryError, match="CONFIGURATION_INVALID"):
        recovery()
    assert control.store.db.total_changes == before
