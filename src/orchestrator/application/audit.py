"""Read-only, allowlisted projections of the durable decision journals."""

import hashlib
import json
import re
import sqlite3
from contextlib import closing
from datetime import datetime
from pathlib import Path

from orchestrator.application.journal import passive_registration
from orchestrator.domain.policy import Role
from orchestrator.domain.states import EpicState, TaskState
from orchestrator.persistence.store import SCHEMA_VERSION, StoreError

_STATES = set(TaskState) | set(EpicState)
_SYNC_STAGES = {"INTENT", "STATUS_INTENT", "STATUS_CONFIRMED", "HISTORY_INTENT", "SYNCED"}
_COMMITS = ("source_commit", "target_commit", "merge_commit", "verification_commit")
_OPS = {
    "merge_task_to_epic": Role.INTEGRATION,
    "merge_epic_to_main": Role.COORDINATOR,
    "task_attention": Role.INTEGRATION,
    "task_resume": Role.INTEGRATION,
    "epic_review": Role.COORDINATOR,
}


def _reference(value: str) -> str:
    # Transition keys can include operator text. Keep a stable join key without exporting it.
    return hashlib.sha256(value.encode()).hexdigest()


_PENDING_KINDS = set(_OPS) | {
    "teamplayer_sync",
    "epic_claim",
    "coordinator_start",
    "coordinator_epic_delivery",
    "coordinator_epic_review",
    "coordinator_epic_continuation",
    "epic_start",
    "epic_schedule",
    "task_schedule",
    "create_task_worktree",
    "create_epic_worktree",
    "start_runtime",
    "stop_runtime",
    "resume_runtime",
    "task_start",
    "task_merge",
    "task_review_request",
    "task_approve",
    "sync_task_with_epic",
    "sync_epic_with_main",
    "worker_commit",
    "worker_report",
    "session_recovery",
    "epic_complete",
    "verify_main_merge",
}


def pending_operations(db, project_id, epic_run_id=None, task_run_id=None):
    return _journal(db, project_id, epic_run_id, task_run_id)["pending_operations"]


def _journal(db, project_id, epic_run_id=None, task_run_id=None):
    query = """SELECT id, epic_run_id, task_run_id, kind, payload
               FROM operations WHERE project_id=? AND (
                   json_extract(payload,'$.status')='PENDING'
                   OR json_extract(payload,'$.result.requires_reconciliation')=1)"""
    args = [project_id]
    if epic_run_id is not None:
        query += " AND epic_run_id=?"
        args.append(epic_run_id)
    if task_run_id is not None:
        query += " AND task_run_id=?"
        args.append(task_run_id)
    rows = list(db.execute(query + " ORDER BY rowid", args))
    if task_run_id is None:
        query = """SELECT id, json_extract(payload,'$.result.epic_run_id'), NULL, kind, payload
                   FROM project_operations WHERE project_id=?
                   AND (
                   json_extract(payload,'$.status')='PENDING'
                   OR json_extract(payload,'$.result.requires_reconciliation')=1)"""
        if epic_run_id is not None:
            query += " AND json_extract(payload,'$.result.epic_run_id')=?"
        rows.extend(db.execute(query + " ORDER BY rowid", args))
    pending, registrations = [], []
    for key, epic, task, kind, raw in rows:
        record = json.loads(raw)
        result = record["result"]
        stage = result.get("stage")
        item = dict(
            operation_id=key, epic_run_id=epic, task_run_id=task,
            kind=kind if kind in _PENDING_KINDS else "OTHER",
        )
        if passive_registration(kind, result, record.get("error_code")):
            registrations.append(item)
        else:
            item["stage"] = (
                stage if kind == "teamplayer_sync" and stage in _SYNC_STAGES else "PENDING"
            )
            pending.append(item)
    return dict(pending_operations=pending, registrations=registrations)


def export_audit(path: Path, project_id: str, epic_run_id: str) -> dict:
    # A missing database must not be created and inspection never migrates a historical run.
    with closing(sqlite3.connect(path.resolve().as_uri() + "?mode=ro", uri=True)) as db:
        db.execute("BEGIN")
        epic = db.execute(
            "SELECT epic_id FROM epic_runs WHERE project_id=? AND id=?", (project_id, epic_run_id)
        ).fetchone()
        if db.execute("PRAGMA user_version").fetchone()[0] != SCHEMA_VERSION or not epic:
            raise StoreError("audit scope or schema unavailable")
        tasks = dict(
            db.execute(
                "SELECT id, task_id FROM task_runs WHERE project_id=? AND epic_run_id=?",
                (project_id, epic_run_id),
            )
        )
        events = []

        def append(kind, stamp, role, outcome, key, *, task=None, facts=None, actor_id=None):
            safe = dict(
                operation=kind,
                timestamp=datetime.fromisoformat(stamp).isoformat(),
                actor_role=role if role in Role else None,
                result=outcome,
                reference=_reference(key),
            )
            if actor_id:
                safe["actor_reference"] = _reference(actor_id)
            if task is not None:
                safe.update(task_run_id=task, task_id=tasks[task])
            for name in _COMMITS:
                sha = (facts or {}).get(name)
                if isinstance(sha, str) and re.fullmatch(r"[a-f0-9]{40}", sha):
                    safe[name] = sha
            events.append(safe)

        scope = (project_id, epic_run_id)
        for key, task, raw in db.execute(
            "SELECT event_id, task_run_id, payload FROM transition_events "
            "WHERE project_id=? AND epic_run_id=? ORDER BY rowid",
            scope,
        ):
            row = json.loads(raw)
            request = row["request"]
            state = request.get("target")
            if state in _STATES:
                actor = request.get("actor", {})
                append(
                    "task_transition" if task else "epic_transition",
                    row["created_at"],
                    actor.get("role"),
                    state,
                    key,
                    task=task,
                    facts=request.get("facts"),
                    actor_id=actor.get("actor_id"),
                )
        for key, task, raw in db.execute(
            "SELECT r.id,t.id,r.payload FROM reviews r JOIN task_runs t ON t.id=r.task_run_id "
            "WHERE t.project_id=? AND t.epic_run_id=? ORDER BY r.rowid",
            scope,
        ):
            row = json.loads(raw)
            decision = row["review_result"]
            append(
                "task_review",
                row["created_at"],
                Role.INTEGRATION,
                decision if decision in {"APPROVED", "CHANGES_REQUESTED"} else "RECORDED",
                key,
                task=task,
                facts={"source_commit": row["review_commit"], "target_commit": row["epic_commit"]},
            )
        for key, kind, task, raw in db.execute(
            "SELECT id,kind,task_run_id,payload FROM operations WHERE project_id=? "
            "AND epic_run_id=? AND kind IN (" + ",".join("?" for _ in _OPS) + ") ORDER BY rowid",
            (*scope, *_OPS),
        ):
            row = json.loads(raw)
            facts = row["result"]
            result = row["status"]
            result = result if result in {"PENDING", "SUCCEEDED", "FAILED", "CONFLICT"} else "OTHER"
            if kind == "epic_review" and isinstance(facts.get("approved"), bool):
                result = "APPROVED" if facts["approved"] else "CHANGES_REQUESTED"
            if kind == "task_attention":
                result = {"review": "REVIEW_NEEDS_INPUT", "worker": "WORKER_BLOCKED"}.get(
                    facts.get("source_kind"), "ATTENTION"
                )
            append(
                kind,
                row["created_at"] if kind == "task_attention" else row["updated_at"],
                _OPS[kind],
                result,
                key,
                task=task,
                facts=facts,
            )
        for key, stamp, actor in db.execute(
            "SELECT p.id,json_extract(p.payload,'$.created_at'),c.actor_id "
            "FROM project_operations p JOIN coordinator_runs c ON c.id=p.coordinator_run_id "
            "AND c.project_id=p.project_id WHERE p.kind='epic_claim' AND p.project_id=? "
            "AND json_extract(p.payload,'$.result.epic_run_id')=?",
            scope,
        ):
            append("epic_claim", stamp, Role.COORDINATOR, "SELECTED", key, actor_id=actor)
        return dict(
            project_id=project_id,
            epic_run_id=epic_run_id,
            epic_id=epic[0],
            decisions=sorted(events, key=lambda event: event["timestamp"]),
            **_journal(db, *scope),
        )
