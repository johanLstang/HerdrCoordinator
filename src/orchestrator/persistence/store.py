import sqlite3
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path
from uuid import uuid4

from orchestrator.domain.coordinator import CoordinatorRun, ProjectOperation
from orchestrator.domain.models import (
    EpicRun,
    ExternalReference,
    Operation,
    Review,
    TaskRun,
    TransitionEvent,
)
from orchestrator.process_lock import check_ownership

SCHEMA_VERSION = 3
_PROJECT_SCHEMA = (
    """CREATE TABLE coordinator_runs (
        id TEXT PRIMARY KEY, project_id TEXT NOT NULL, actor_id TEXT NOT NULL,
        status TEXT NOT NULL, completed_at TEXT, payload TEXT NOT NULL,
        UNIQUE(id, project_id))""",
    """CREATE UNIQUE INDEX coordinator_owner ON coordinator_runs(project_id)
        WHERE completed_at IS NULL""",
    """CREATE TABLE project_operations (
        id TEXT PRIMARY KEY, project_id TEXT NOT NULL, coordinator_run_id TEXT NOT NULL,
        kind TEXT NOT NULL, idempotency_key TEXT NOT NULL, payload TEXT NOT NULL,
        UNIQUE(project_id, kind, idempotency_key),
        FOREIGN KEY(coordinator_run_id, project_id) REFERENCES coordinator_runs(id, project_id))""",
    """CREATE UNIQUE INDEX project_claim_owner ON project_operations(project_id)
        WHERE kind = 'epic_claim'
        AND coalesce(json_extract(payload, '$.result.stage'), '') != 'RELEASED'""",
)
_EVENT_SCHEMA = """CREATE TABLE transition_events (
    project_id TEXT NOT NULL, event_id TEXT NOT NULL, epic_run_id TEXT NOT NULL,
    task_run_id TEXT, payload TEXT NOT NULL, PRIMARY KEY(project_id, event_id),
    FOREIGN KEY(epic_run_id, project_id) REFERENCES epic_runs(id, project_id),
    FOREIGN KEY(task_run_id, epic_run_id, project_id)
        REFERENCES task_runs(id, epic_run_id, project_id))"""
_SCHEMA = (
    """CREATE TABLE epic_runs (
        id TEXT PRIMARY KEY, project_id TEXT NOT NULL, epic_id TEXT NOT NULL,
        status TEXT NOT NULL, completed_at TEXT, payload TEXT NOT NULL,
        UNIQUE(id, project_id))""",
    """CREATE TABLE task_runs (
        id TEXT PRIMARY KEY, project_id TEXT NOT NULL, epic_run_id TEXT NOT NULL,
        task_id TEXT NOT NULL, internal_status TEXT NOT NULL, completed_at TEXT,
        payload TEXT NOT NULL, UNIQUE(id, epic_run_id, project_id),
        FOREIGN KEY(epic_run_id, project_id) REFERENCES epic_runs(id, project_id))""",
    """CREATE UNIQUE INDEX task_owner ON task_runs(project_id, task_id)
        WHERE completed_at IS NULL""",
    """CREATE TABLE reviews (
        id TEXT PRIMARY KEY, task_run_id TEXT NOT NULL REFERENCES task_runs(id),
        review_number INTEGER NOT NULL CHECK(review_number > 0), payload TEXT NOT NULL,
        UNIQUE(task_run_id, review_number))""",
    """CREATE TABLE operations (
        id TEXT PRIMARY KEY, project_id TEXT NOT NULL, epic_run_id TEXT NOT NULL,
        task_run_id TEXT, kind TEXT NOT NULL, idempotency_key TEXT NOT NULL,
        payload TEXT NOT NULL, UNIQUE(project_id, kind, idempotency_key),
        FOREIGN KEY(epic_run_id, project_id) REFERENCES epic_runs(id, project_id),
        FOREIGN KEY(task_run_id, epic_run_id, project_id)
            REFERENCES task_runs(id, epic_run_id, project_id))""",
    """CREATE TABLE external_references (
        id TEXT PRIMARY KEY, project_id TEXT NOT NULL, epic_run_id TEXT NOT NULL,
        task_run_id TEXT, provider TEXT NOT NULL, kind TEXT NOT NULL,
        external_id TEXT NOT NULL, payload TEXT NOT NULL,
        UNIQUE(project_id, provider, kind, external_id),
        FOREIGN KEY(epic_run_id, project_id) REFERENCES epic_runs(id, project_id),
        FOREIGN KEY(task_run_id, epic_run_id, project_id)
            REFERENCES task_runs(id, epic_run_id, project_id))""",
    """CREATE UNIQUE INDEX reference_owner ON external_references
        (epic_run_id, coalesce(task_run_id, ''), provider, kind)""",
)


class StoreError(RuntimeError):
    """Safe storage error without payloads, paths, or credentials."""


class StateStore:
    """One connection per service thread; explicit transactions and relational ownership."""

    def __init__(self, path: Path):
        self.connection: sqlite3.Connection | None = None
        try:
            path.parent.mkdir(parents=True, exist_ok=True)
            self.connection = sqlite3.connect(
                path,
                timeout=5,
                isolation_level=None,
                autocommit=sqlite3.LEGACY_TRANSACTION_CONTROL,
            )
            self.connection.execute("PRAGMA foreign_keys = ON")
            self.initialize()
        except (OSError, sqlite3.Error, StoreError) as exc:
            self.close()
            if isinstance(exc, StoreError):
                raise
            raise StoreError("state database cannot be opened or initialized") from None

    def __enter__(self):
        return self

    def __exit__(self, *_):
        self.close()

    def close(self) -> None:
        if self.connection is not None:
            self.connection.close()
            self.connection = None

    @property
    def db(self) -> sqlite3.Connection:
        check_ownership()
        if self.connection is None:
            raise StoreError("state database is closed")
        return self.connection

    @contextmanager
    def transaction(self, *, read_only: bool = False) -> Iterator[sqlite3.Connection]:
        db = self.db
        nested = db.in_transaction
        savepoint = "save_" + uuid4().hex
        try:
            db.execute(f"SAVEPOINT {savepoint}" if nested else
                       "BEGIN" if read_only else "BEGIN IMMEDIATE")
            yield db
            check_ownership()
            db.execute(f"RELEASE {savepoint}" if nested else "COMMIT")
        except BaseException as exc:
            if db.in_transaction:
                if nested:
                    db.execute(f"ROLLBACK TO {savepoint}")
                    db.execute(f"RELEASE {savepoint}")
                else:
                    db.execute("ROLLBACK")
            if isinstance(exc, sqlite3.IntegrityError):
                raise StoreError(
                    "state violates identity, relation or uniqueness constraints"
                ) from None
            if isinstance(exc, sqlite3.Error):
                raise StoreError("state database operation failed") from None
            raise

    def initialize(self) -> None:
        with self.transaction() as db:
            version = db.execute("PRAGMA user_version").fetchone()[0]
            if version in {1, 2, SCHEMA_VERSION}:
                required = {
                    "epic_runs",
                    "task_runs",
                    "reviews",
                    "operations",
                    "external_references",
                    "task_owner",
                    "reference_owner",
                }
                actual = {row[0] for row in db.execute("SELECT name FROM sqlite_master")}
                if not required <= actual:
                    raise StoreError("state database schema is incomplete")
                if version == 1:
                    db.execute(_EVENT_SCHEMA)
                elif "transition_events" not in actual:
                    raise StoreError("state database schema is incomplete")
                if version < 3:
                    for statement in _PROJECT_SCHEMA:
                        db.execute(statement)
                    db.execute(f"PRAGMA user_version = {SCHEMA_VERSION}")
                elif not {
                    "coordinator_runs", "coordinator_owner", "project_operations",
                    "project_claim_owner",
                } <= actual:
                    raise StoreError("state database schema is incomplete")
                return
            if version != 0:
                raise StoreError("unsupported state database schema version")
            if db.execute(
                "SELECT 1 FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'"
            ).fetchone():
                raise StoreError("unversioned database already contains tables")
            for statement in _SCHEMA:
                db.execute(statement)
            db.execute(_EVENT_SCHEMA)
            for statement in _PROJECT_SCHEMA:
                db.execute(statement)
            db.execute(f"PRAGMA user_version = {SCHEMA_VERSION}")

    def add_coordinator(self, record: CoordinatorRun) -> None:
        record = CoordinatorRun.model_validate(record.model_dump())
        with self.transaction() as db:
            db.execute(
                "INSERT INTO coordinator_runs VALUES (?, ?, ?, ?, ?, ?)",
                (record.id, record.project_id, record.actor_id, record.status,
                 record.completed_at.isoformat() if record.completed_at else None,
                 record.model_dump_json()),
            )

    def get_coordinator(self, run_id: str) -> CoordinatorRun | None:
        row = self.db.execute(
            "SELECT payload FROM coordinator_runs WHERE id = ?", (run_id,)
        ).fetchone()
        return CoordinatorRun.model_validate_json(row[0]) if row else None

    def project_coordinators(self, project_id: str) -> list[CoordinatorRun]:
        return [CoordinatorRun.model_validate_json(row[0]) for row in self.db.execute(
            "SELECT payload FROM coordinator_runs WHERE project_id = ? ORDER BY id",
            (project_id,),
        )]

    def update_coordinator(self, record: CoordinatorRun) -> None:
        record = CoordinatorRun.model_validate(record.model_dump())
        with self.transaction() as db:
            prior = self.get_coordinator(record.id)
            if prior is None or any(
                getattr(record, name) != getattr(prior, name)
                for name in ("project_id", "actor_id", "branch", "worktree_path",
                             "initial_commit", "configuration_hash", "started_at")
            ):
                raise StoreError("Coordinator immutable identity changed")
            if prior.completed_at is not None and record != prior:
                raise StoreError("completed Coordinator cannot be adopted or reopened")
            if any(
                getattr(prior, name) is not None
                and getattr(record, name) != getattr(prior, name)
                for name in (
                    "coordinator_agent_id", "herdr_workspace_id", "herdr_server_session",
                    "herdr_tab_id", "herdr_pane_id", "herdr_terminal_id", "codex_session_id",
                )
            ):
                raise StoreError("registered Coordinator native identity changed")
            db.execute(
                "UPDATE coordinator_runs SET status=?, completed_at=?, payload=? WHERE id=?",
                (record.status, record.completed_at.isoformat() if record.completed_at else None,
                 record.model_dump_json(), record.id),
            )

    def add_project_operation(self, record: ProjectOperation) -> None:
        record = ProjectOperation.model_validate(record.model_dump())
        with self.transaction() as db:
            db.execute(
                "INSERT INTO project_operations VALUES (?, ?, ?, ?, ?, ?)",
                (record.id, record.project_id, record.coordinator_run_id, record.kind,
                 record.idempotency_key, record.model_dump_json()),
            )

    def get_project_operation(
        self, project_id: str, kind: str, key: str
    ) -> ProjectOperation | None:
        row = self.db.execute(
            "SELECT payload FROM project_operations "
            "WHERE project_id=? AND kind=? AND idempotency_key=?",
            (project_id, kind, key),
        ).fetchone()
        return ProjectOperation.model_validate_json(row[0]) if row else None

    def project_operations(
        self, coordinator_run_id: str, *, kind: str
    ) -> list[ProjectOperation]:
        return [ProjectOperation.model_validate_json(row[0]) for row in self.db.execute(
            "SELECT payload FROM project_operations WHERE coordinator_run_id=? AND kind=? "
            "ORDER BY rowid", (coordinator_run_id, kind),
        )]

    def pending_project_operations(self, coordinator_run_id: str) -> list[ProjectOperation]:
        records = [ProjectOperation.model_validate_json(row[0]) for row in self.db.execute(
            "SELECT payload FROM project_operations WHERE coordinator_run_id=? ORDER BY rowid",
            (coordinator_run_id,),
        )]
        return [record for record in records if record.status == "PENDING"]

    def update_project_operation(self, record: ProjectOperation) -> None:
        record = ProjectOperation.model_validate(record.model_dump())
        with self.transaction() as db:
            prior = self.get_project_operation(
                record.project_id, record.kind, record.idempotency_key
            )
            if prior is None or any(
                getattr(record, name) != getattr(prior, name)
                for name in ("id", "project_id", "coordinator_run_id", "kind",
                             "idempotency_key", "created_at")
            ):
                raise StoreError("project operation immutable identity changed")
            db.execute(
                "UPDATE project_operations SET payload=? WHERE id=?",
                (record.model_dump_json(), record.id),
            )

    def add_epic(self, record: EpicRun) -> None:
        with self.transaction() as db:
            db.execute(
                "INSERT INTO epic_runs VALUES (?, ?, ?, ?, ?, ?)",
                (
                    record.id,
                    record.project_id,
                    record.epic_id,
                    record.status,
                    record.completed_at.isoformat() if record.completed_at else None,
                    record.model_dump_json(),
                ),
            )

    def add_task(self, record: TaskRun) -> None:
        with self.transaction() as db:
            db.execute(
                "INSERT INTO task_runs VALUES (?, ?, ?, ?, ?, ?, ?)",
                (
                    record.id,
                    record.project_id,
                    record.epic_run_id,
                    record.task_id,
                    record.internal_status,
                    record.completed_at.isoformat() if record.completed_at else None,
                    record.model_dump_json(),
                ),
            )

    def add_review(self, record: Review) -> None:
        with self.transaction() as db:
            db.execute(
                "INSERT INTO reviews VALUES (?, ?, ?, ?)",
                (
                    record.id,
                    record.task_run_id,
                    record.review_number,
                    record.model_dump_json(),
                ),
            )

    def get_epic(self, run_id: str) -> EpicRun | None:
        row = self.db.execute("SELECT payload FROM epic_runs WHERE id = ?", (run_id,)).fetchone()
        return EpicRun.model_validate_json(row[0]) if row else None

    def get_task(self, run_id: str) -> TaskRun | None:
        row = self.db.execute("SELECT payload FROM task_runs WHERE id = ?", (run_id,)).fetchone()
        return TaskRun.model_validate_json(row[0]) if row else None

    def get_reviews(self, task_run_id: str) -> list[Review]:
        return [
            Review.model_validate_json(row[0])
            for row in self.db.execute(
                "SELECT payload FROM reviews WHERE task_run_id = ? ORDER BY review_number",
                (task_run_id,),
            )
        ]

    def add_operation(self, record: Operation) -> None:
        with self.transaction() as db:
            db.execute(
                "INSERT INTO operations VALUES (?, ?, ?, ?, ?, ?, ?)",
                (
                    record.id,
                    record.project_id,
                    record.epic_run_id,
                    record.task_run_id,
                    record.kind,
                    record.idempotency_key,
                    record.model_dump_json(),
                ),
            )

    def get_operation(self, project_id: str, kind: str, key: str) -> Operation | None:
        row = self.db.execute(
            "SELECT payload FROM operations "
            "WHERE project_id = ? AND kind = ? AND idempotency_key = ?",
            (project_id, kind, key),
        ).fetchone()
        return Operation.model_validate_json(row[0]) if row else None

    def complete_worktree_creation(self, record: EpicRun | TaskRun, operation: Operation) -> None:
        """Persist verified creation metadata and result together, without a state transition."""
        with self.transaction() as db:
            is_epic = isinstance(record, EpicRun)
            prior = self.get_epic(record.id) if is_epic else self.get_task(record.id)
            intent = self.get_operation(
                operation.project_id, operation.kind, operation.idempotency_key
            )
            if (
                prior is None
                or intent is None
                or intent.id != operation.id
                or intent.status != "PENDING"
                or operation.status != "SUCCEEDED"
                or operation.project_id != record.project_id
                or operation.epic_run_id != (record.id if is_epic else record.epic_run_id)
                or operation.task_run_id != (None if is_epic else record.id)
                or operation.idempotency_key != record.id
                or operation.kind != ("create_epic_worktree" if is_epic else "create_task_worktree")
                or intent.model_dump(exclude={"status", "updated_at"})
                != operation.model_dump(exclude={"status", "updated_at"})
                or prior.model_dump(exclude={"current_commit"})
                != record.model_dump(exclude={"current_commit"})
                or record.current_commit != record.base_commit
                or record.base_commit is None
            ):
                raise StoreError("worktree completion does not match its stored intent")
            table = "epic_runs" if is_epic else "task_runs"
            db.execute(
                f"UPDATE {table} SET payload=? WHERE id=?", (record.model_dump_json(), record.id)
            )
            db.execute(
                "UPDATE operations SET payload=? WHERE id=?",
                (operation.model_dump_json(), operation.id),
            )

    def add_reference(self, record: ExternalReference) -> None:
        with self.transaction() as db:
            db.execute(
                "INSERT INTO external_references VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                (
                    record.id,
                    record.project_id,
                    record.epic_run_id,
                    record.task_run_id,
                    record.provider,
                    record.kind,
                    record.external_id,
                    record.model_dump_json(),
                ),
            )

    def update_operation(self, record: Operation) -> None:
        """Update an existing operation without changing its owning intent identity."""
        with self.transaction() as db:
            prior = self.get_operation(record.project_id, record.kind, record.idempotency_key)
            mutable = {"status", "result", "error_code", "updated_at"}
            if prior is None or prior.model_dump(exclude=mutable) != record.model_dump(
                exclude=mutable
            ):
                raise StoreError("operation identity changed")
            db.execute("UPDATE operations SET payload=? WHERE id=?", (
                record.model_dump_json(), record.id,
            ))

    def update_run_metadata(self, record: EpicRun | TaskRun) -> None:
        """Only commit metadata may change here; state changes use transition_events."""
        with self.transaction() as db:
            is_epic = isinstance(record, EpicRun)
            prior = self.get_epic(record.id) if is_epic else self.get_task(record.id)
            mutable = {
                "current_commit", "approved_source_commit", "approved_target_commit",
                "merge_commit",
            }
            if prior is None or prior.model_dump(exclude=mutable) != record.model_dump(
                exclude=mutable
            ):
                raise StoreError("run identity or state changed during metadata update")
            table = "epic_runs" if is_epic else "task_runs"
            db.execute(f"UPDATE {table} SET payload=? WHERE id=?", (
                record.model_dump_json(), record.id,
            ))

    def update_runtime_metadata(self, record: EpicRun | TaskRun) -> None:
        """Persist runtime binding/slot only; domain state uses StateService events."""
        with self.transaction() as db:
            is_epic = isinstance(record, EpicRun)
            prior = self.get_epic(record.id) if is_epic else self.get_task(record.id)
            mutable = {
                "herdr_server_session", "herdr_workspace_id", "herdr_tab_id",
                "herdr_pane_id", "herdr_terminal_id", "codex_session_id",
                "integration_agent_id" if is_epic else "worker_agent_id",
            }
            if not is_epic:
                mutable.add("worker_slot")
            if prior is None or prior.model_dump(exclude=mutable) != record.model_dump(
                exclude=mutable
            ):
                raise StoreError("runtime metadata changed run identity or state")
            table = "epic_runs" if is_epic else "task_runs"
            db.execute(f"UPDATE {table} SET payload=? WHERE id=?", (
                record.model_dump_json(), record.id,
            ))

    def get_operations(self, epic_run_id: str, *, kind: str) -> list[Operation]:
        return [
            Operation.model_validate_json(row[0])
            for row in self.db.execute(
                "SELECT payload FROM operations WHERE epic_run_id=? AND kind=? ORDER BY rowid",
                (epic_run_id, kind),
            )
        ]

    def get_runs(self) -> list[EpicRun | TaskRun]:
        """All persisted resource claims, including completed runs and other projects."""
        return [
            model.model_validate_json(row[0])
            for table, model in (("epic_runs", EpicRun), ("task_runs", TaskRun))
            for row in self.db.execute(f"SELECT payload FROM {table} ORDER BY id")
        ]

    def project_inventory(self, project_id: str) -> dict[str, tuple]:
        """One local snapshot, including journals of completed runs. No writes/migration."""
        tables = {
            "coordinators": ("coordinator_runs", CoordinatorRun),
            "epics": ("epic_runs", EpicRun),
            "tasks": ("task_runs", TaskRun),
            "operations": ("operations", Operation),
            "project_operations": ("project_operations", ProjectOperation),
            "references": ("external_references", ExternalReference),
            "events": ("transition_events", TransitionEvent),
        }
        with self.transaction(read_only=True):
            result = {
                name: tuple(model.model_validate_json(row[0]) for row in self.db.execute(
                    f"SELECT payload FROM {table} WHERE project_id=? "
                    f"ORDER BY {'event_id' if name == 'events' else 'id'}", (project_id,)
                )) for name, (table, model) in tables.items()
            }
            result["reviews"] = tuple(Review.model_validate_json(row[0]) for row in self.db.execute(
                "SELECT r.payload FROM reviews r JOIN task_runs t ON r.task_run_id=t.id "
                "WHERE t.project_id=? ORDER BY r.id", (project_id,),
            ))
            return result

    def get_tasks(self, epic_run_id: str) -> list[TaskRun]:
        return [
            TaskRun.model_validate_json(row[0])
            for row in self.db.execute(
                "SELECT payload FROM task_runs WHERE epic_run_id = ? ORDER BY id", (epic_run_id,)
            )
        ]

    def get_event(self, project_id: str, event_id: str) -> TransitionEvent | None:
        row = self.db.execute(
            "SELECT payload FROM transition_events WHERE project_id = ? AND event_id = ?",
            (project_id, event_id),
        ).fetchone()
        return TransitionEvent.model_validate_json(row[0]) if row else None

    def events(
        self, project_id: str, epic_run_id: str, task_run_id: str | None = None
    ) -> list[TransitionEvent]:
        return [
            TransitionEvent.model_validate_json(row[0])
            for row in self.db.execute(
                "SELECT payload FROM transition_events WHERE project_id=? AND epic_run_id=? "
                "AND task_run_id IS ? ORDER BY rowid",
                (project_id, epic_run_id, task_run_id),
            )
        ]

    def latest_event(
        self, project_id: str, epic_run_id: str, task_run_id: str | None = None
    ) -> TransitionEvent | None:
        """Insertion order is the durable local event order; timestamps need not be unique."""
        row = self.db.execute(
            "SELECT payload FROM transition_events WHERE project_id=? AND epic_run_id=? "
            "AND task_run_id IS ? ORDER BY rowid DESC LIMIT 1",
            (project_id, epic_run_id, task_run_id),
        ).fetchone()
        return TransitionEvent.model_validate_json(row[0]) if row else None

    def record_transition(self, record: EpicRun | TaskRun, event: TransitionEvent) -> None:
        with self.transaction() as db:
            if isinstance(record, TaskRun):
                cursor = db.execute(
                    "UPDATE task_runs SET internal_status=?, completed_at=?, payload=? WHERE id=?",
                    (
                        record.internal_status,
                        record.completed_at.isoformat() if record.completed_at else None,
                        record.model_dump_json(),
                        record.id,
                    ),
                )
            else:
                cursor = db.execute(
                    "UPDATE epic_runs SET status=?, completed_at=?, payload=? WHERE id=?",
                    (
                        record.status,
                        record.completed_at.isoformat() if record.completed_at else None,
                        record.model_dump_json(),
                        record.id,
                    ),
                )
            if cursor.rowcount != 1:
                raise StoreError("transition target does not exist")
            db.execute(
                "INSERT INTO transition_events VALUES (?, ?, ?, ?, ?)",
                (
                    event.project_id,
                    event.id,
                    event.epic_run_id,
                    event.task_run_id,
                    event.model_dump_json(),
                ),
            )

    def get_references(self, epic_run_id: str) -> list[ExternalReference]:
        return [
            ExternalReference.model_validate_json(row[0])
            for row in self.db.execute(
                "SELECT payload FROM external_references WHERE epic_run_id = ? ORDER BY id",
                (epic_run_id,),
            )
        ]
