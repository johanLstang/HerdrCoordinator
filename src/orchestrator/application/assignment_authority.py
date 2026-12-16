"""One project host's V2 authority. Internal APIs, never exposed as agent tools."""

from dataclasses import dataclass
from hashlib import sha256
from threading import Lock
from uuid import uuid4

from pydantic import ValidationError

from orchestrator.domain.assignment import Assignment, AssignmentRef, Receipt, Report
from orchestrator.domain.policy import Role
from orchestrator.domain.worker_contracts import ContractError, canonical_json, object_from_json


class AccessDenied(PermissionError):
    pass


def require(condition):
    if not condition:
        raise AccessDenied("ASSIGNMENT_DENIED")


@dataclass(frozen=True, eq=False)
class Connection:
    """Identity is the registered transport object, never a request-supplied ID."""

    transport: object
    session: str
    role: Role


@dataclass(frozen=True, eq=False)
class Turn:
    """Host-only handle, attached to one dispatch, never sent to Codex."""

    connection: Connection
    assignment: Assignment


class AssignmentAuthority:
    """Serializes short synchronous effects with revocation, within one host lifetime."""

    def __init__(self, project_id: str):
        self.project_id = project_id
        self._epoch = str(uuid4())
        self._lock = Lock()
        self._connections = set()
        self._revision = 0
        self._active = {}
        self._receipts = {}
        self._integration = Connection(object(), self._epoch, Role.INTEGRATION)

    def register(self, transport, session: str, role: Role):
        """Called only by the host after it verifies the peer and Codex session."""
        with self._lock:
            require(role is Role.WORKER or role is Role.COORDINATOR)
            require(transport is not None and type(session) is str and session.strip())
            require(all(c.transport is not transport and c.session != session
                        for c in self._connections))
            require(role is not Role.COORDINATOR or not any(
                c.role is Role.COORDINATOR for c in self._connections
            ))
            conn = Connection(transport, session, role)
            self._connections.add(conn)
            return conn

    def disconnect(self, conn):
        with self._lock:
            require(conn in self._connections)
            if conn.role is Role.COORDINATOR:
                self._active.clear()
            else:
                self._active.pop(conn, None)
            self._connections.remove(conn)

    def assign(self, coordinator, worker, *, task_run_id, worktree_id, files, instruction):
        """Host uses already checked worktree and reservation facts."""
        with self._lock:
            require(coordinator in self._connections and coordinator.role is Role.COORDINATOR)
            require(worker in self._connections and worker.role is Role.WORKER)
            require(worker not in self._active)
            require(all(t.assignment.ref.task_run_id != task_run_id
                        and t.assignment.worktree_id != worktree_id
                        for t in self._active.values()))
            self._revision += 1
            ref = AssignmentRef(version=1, project_id=self.project_id, epoch=self._epoch,
                                task_run_id=task_run_id, session_id=worker.session,
                                revision=self._revision)
            item = Assignment(version=1, kind="assignment", ref=ref, files=files,
                              instruction=instruction, worktree_id=worktree_id)
            turn = Turn(worker, item)
            self._active[worker] = turn
            return turn

    def _binding(self, turn, ref):
        require(isinstance(turn, Turn) and self._active.get(turn.connection) is turn)
        require(turn.assignment.ref == ref)
        return turn.assignment

    def idle(self, worker):
        with self._lock:
            return (worker in self._connections and worker.role is Role.WORKER
                    and worker not in self._active)

    def check_turn(self, turn):
        with self._lock:
            self._binding(turn, turn.assignment.ref)

    def extend(self, coordinator, turn, path):
        with self._lock:
            require(coordinator in self._connections and coordinator.role is Role.COORDINATOR)
            old = self._binding(turn, turn.assignment.ref)
            require(path not in old.files)
            self._revision += 1
            updated = Assignment(version=old.version, kind="assignment",
                ref=old.ref.model_copy(update={"revision": self._revision}),
                files=(*old.files, path), instruction=old.instruction,
                worktree_id=old.worktree_id)
            replacement = Turn(turn.connection, updated)
            self._active[turn.connection] = replacement
            return replacement

    def revoke(self, coordinator, turn):
        with self._lock:
            require(coordinator in self._connections and coordinator.role is Role.COORDINATOR)
            self._binding(turn, turn.assignment.ref)
            del self._active[turn.connection]

    def execute(self, sender, ref, action, effect, *, path=None):
        """The host binds the callback to an operation. It must not outlive this call."""
        with self._lock:
            if sender is self._integration:
                require(action in {"verify", "merge", "board_update"})
            elif sender in self._connections and sender.role is Role.COORDINATOR:
                require(action in {"review", "request_integration"})
            else:
                item = self._binding(sender, ref)
                require(action in {"read", "write", "test", "request_commit"})
                if action in {"read", "write"}:
                    require(path in item.files)
                else:
                    require(path is None)
                return effect(item)
            require(path is None)
            item = next((t.assignment for t in self._active.values()
                         if t.assignment.ref == ref), None)
            require(item is not None)
            return effect(item)

    def report(self, sender, wire: str):
        """Receipt means accepted by this host, not verified or delivered."""
        try:
            raw = object_from_json(wire)
            report = Report.model_validate_json(canonical_json(raw))
            digest = sha256(canonical_json(raw).encode()).hexdigest()
        except (ValidationError, ContractError, ValueError, RecursionError):
            raise AccessDenied("INVALID_REPORT") from None
        with self._lock:
            item = self._binding(sender, report.ref)
            require(set(report.files_changed) <= set(item.files))
            prior = self._receipts.get(report.report_id)
            if prior:
                require(prior.digest == digest and prior.ref == report.ref)
                return prior
            receipt = Receipt(version=1, kind="receipt", ref=item.ref,
                              report_id=report.report_id, digest=digest)
            self._receipts[report.report_id] = receipt
            return receipt
