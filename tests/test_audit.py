import json

import pytest
from test_mcp import seed, worker

from orchestrator.application.audit import export_audit
from orchestrator.application.runtime_service import RuntimeService
from orchestrator.domain.models import EpicRun, Operation
from orchestrator.event_log import EventLog
from orchestrator.persistence.store import StateStore, StoreError


def test_reopened_audit_and_status_scope_pending_writes_without_private_payloads(tmp_path):
    path = tmp_path / "state.db"
    secret = "planted-private-value"
    with StateStore(path) as store:
        seed(store)
        store.add_epic(
            EpicRun(
                id="foreign-run",
                project_id="foreign",
                epic_id="foreign-board",
                branch="feature/foreign",
                worktree_path="/foreign",
            )
        )
        for project, epic, task in (
            ("p", "epic", "own"),
            ("p", "epic", "other"),
            ("foreign", "foreign-run", None),
        ):
            store.add_operation(
                Operation(
                    project_id=project,
                    epic_run_id=epic,
                    task_run_id=task,
                    kind="teamplayer_sync",
                    idempotency_key=secret + str(task),
                    result={"stage": "HISTORY_INTENT", "text": secret},
                )
            )
    data = export_audit(path, "p", "epic")
    assert [r["result"] for r in data["decisions"]] == ["CHANGES_REQUESTED", "APPROVED"]
    assert {op["task_run_id"] for op in data["pending_operations"]} == {"own", "other"}
    assert "foreign" not in json.dumps(data) and secret not in json.dumps(data)
    assert "fix this" not in json.dumps(data)
    with pytest.raises(StoreError):
        export_audit(path, "p", "foreign-run")
    with StateStore(path) as store:
        service = RuntimeService(store, worker(), EventLog(secrets=(secret,)))
        reply = service.call("runtime_status", {"project_id": "p", "task_run_id": "own"})
        assert [p["task_run_id"] for p in reply.data["pending_operations"]] == ["own"]
        assert secret not in reply.model_dump_json()
        denied = service.call(
            "runtime_status", dict(project_id="foreign", epic_run_id="foreign-run")
        )
        assert not denied.ok and not denied.data


def test_registered_watchers_are_visible_separately_and_uncertainty_wins(tmp_path):
    from orchestrator.application.reconciliation_service import ReconciliationService

    path = tmp_path / "state.db"
    with StateStore(path) as store:
        seed(store)
        for key, kind, result, passive in (
            ("loop", "epic_schedule", {"scheduler_id": "private-value"}, True),
            ("watch", "task_schedule", {"phase": "AWAITING_REVIEW"}, True),
            ("unknown", "task_schedule", {"phase": "OBSERVING", "reason": "private-value"}, False),
            ("review", "task_schedule", {"phase": "AWAITING_REVIEW", "provider_pending": 1}, False),
            ("flag", "epic_schedule", {"requires_reconciliation": True}, False),
            ("effect", "worker_commit", {"phase": "DONE"}, False),
        ):
            op = Operation(project_id="p", epic_run_id="epic", kind=kind, idempotency_key=key,
                           result=result, task_run_id=None if kind == "epic_schedule" else "own")
            store.add_operation(op)
            assert ReconciliationService._pending(op) is not passive
    before = path.read_bytes()
    data = export_audit(path, "p", "epic")
    assert len(data["registrations"]) == 2 and len(data["pending_operations"]) == 4
    assert "private-value" not in json.dumps(data)
    assert path.read_bytes() == before
