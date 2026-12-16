"""Fresh project selection and durable single-epic reservation before F34 side effects."""

from uuid import uuid4

from orchestrator.application.audit import pending_operations
from orchestrator.application.coordinator_runtime_service import CoordinatorError
from orchestrator.application.epic_start_service import EpicStartService
from orchestrator.application.git_integration_service import GitIntegrationService
from orchestrator.application.reconciliation_service import (
    CoordinatorObserver,
    IntegrationObserver,
    ReconciliationService,
    bind_selection,
)
from orchestrator.application.runtime_assignment_service import digest
from orchestrator.application.teamplayer_evidence import TeamPlayerEvidence
from orchestrator.domain.coordinator import ProjectOperation
from orchestrator.domain.coordinator_contracts import RuntimeGateEvidence
from orchestrator.domain.models import EpicRun, utc_now
from orchestrator.domain.policy import Role
from orchestrator.domain.review_contracts import EpicReviewSpec
from orchestrator.domain.states import EpicState
from orchestrator.domain.teamplayer import BoardStatus
from orchestrator.domain.worker_contracts import canonical_json


class CoordinatorClaimService:
    KIND = "epic_claim"

    def __init__(
        self, runtime, reader, integration_factory, *, runtime_gate=None,
        delivery_contexts=None, scopes=None, prerequisite_probe=None,
        completed_plan=None,
        reconciliation=None,
    ):
        self.runtime, self.reader, self.factory = runtime, reader, integration_factory
        self.settings, self.store, self.spec = runtime.settings, runtime.store, runtime.spec
        self.integration = GitIntegrationService(self.settings, self.store)
        self.gate = runtime_gate
        self.prerequisite_probe = prerequisite_probe
        self.contexts, self.scopes = dict(delivery_contexts or {}), dict(scopes or {})
        self.completed_plan = completed_plan
        self.reconciliation = reconciliation
        self.last_reconciliation = None
        self.epic_observers = {}
        if reader.project_id != self.spec.native_project_id:
            raise CoordinatorError("COORDINATOR_BOARD_CONFIGURATION_INVALID")

    def register_epic_observer(self, startup):
        """Operator composition only; cache a known context without creating/adopting runs."""
        if not isinstance(startup, EpicStartService):
            raise CoordinatorError("RECONCILIATION_EPIC_CONTEXT_INVALID")
        configured = next((e for e in self.spec.epics if e.spec == startup.spec), None)
        if configured is None or (
            startup.store is not self.store
            or startup.principal.project_id != self.spec.project_id
            or startup.principal.role != Role.INTEGRATION
            or startup.external_epic_id not in {None, configured.native_epic_id}
            or startup.settings.model_dump(exclude={"review_context"})
            != self.settings.model_dump(exclude={"review_context"})
        ):
            raise CoordinatorError("RECONCILIATION_EPIC_CONTEXT_INVALID")
        existing = self.epic_observers.get(startup.principal.epic_run_id)
        if existing is not None and existing.startup.configuration != startup.configuration:
            raise CoordinatorError("RECONCILIATION_EPIC_CONTEXT_CHANGED")
        self.epic_observers[startup.principal.epic_run_id] = IntegrationObserver(startup)

    async def reconcile(self, *, continuation_key=None):
        self.last_reconciliation = None
        service = self.reconciliation
        if service is None:
            def observers(run):
                if run.id == self.runtime.run_id:
                    return CoordinatorObserver(self.runtime)
                if isinstance(run, EpicRun):
                    return self.epic_observers.get(run.id)
                return None
            service = ReconciliationService(
                self.settings, self.store, self.reader, project_id=self.spec.project_id,
                observers=observers, evidence_contexts=self.contexts, scopes=self.scopes,
                codex=self.runtime.codex, processes=self.runtime.processes,
            )
        if service.store is not self.store or service.project_id != self.spec.project_id or (
            service.settings != self.settings
        ):
            raise CoordinatorError("RECONCILIATION_CONFIGURATION_INVALID")
        self.last_reconciliation = await service.inspect(continuation_key=continuation_key)
        if not service.current(self.last_reconciliation):
            self.last_reconciliation["scheduling_allowed"] = False
        return self.last_reconciliation

    def _scope(self, actor, project_id):
        if project_id != self.spec.project_id:
            raise CoordinatorError("COORDINATOR_PROJECT_DENIED")
        self.runtime.connection_principal(actor)

    def _effective(self, configured, board):
        native = board.dependency_epic(configured.native_epic_id)
        if native is None or native.status != "Done" or self.completed_plan is None:
            return configured
        effective = self.completed_plan(configured)
        # The trusted completed-delivery provider may only append verified tasks.
        original = configured.spec.model_dump(exclude={"tasks"})
        if effective.model_dump(exclude={"spec", "native_task_ids"}) != configured.model_dump(
            exclude={"spec", "native_task_ids"}
        ) or effective.spec.model_dump(exclude={"tasks"}) != original or (
            effective.spec.tasks[:len(configured.spec.tasks)] != configured.spec.tasks
            or effective.native_task_ids[:len(configured.native_task_ids)]
            != configured.native_task_ids
        ):
            raise CoordinatorError("EPIC_COMPLETED_PLAN_CHANGED")
        return effective

    def _board_spec(self, configured, board, *, for_proof=False):
        configured = self._effective(configured, board)
        native = (board.dependency_epic if for_proof else board.epic)(configured.native_epic_id)
        if native is None and board.dependency_epic(configured.native_epic_id):
            raise CoordinatorError("EPIC_ARCHIVED")
        if native is None or native.binding is None or (
            native.binding.local_id != configured.spec.epic_id
            or native.name != configured.spec.title
            or native.project_id != self.spec.native_project_id
        ):
            raise CoordinatorError("EPIC_SPEC_BOARD_MISMATCH")
        rows = (board.delivery_scope if for_proof else board.epic_tasks)(native.id)
        if {r.id for r in rows} != set(configured.native_task_ids):
            raise CoordinatorError("EPIC_TASK_SCOPE_CHANGED")
        for identity, entry in zip(configured.native_task_ids, configured.spec.tasks, strict=True):
            task = board.dependency(identity) if for_proof else board.task(identity)
            dependencies = [board.dependency(d) for d in task.dependencies]
            if task.binding is None or any(d is None or d.binding is None for d in dependencies):
                raise CoordinatorError("TASK_BINDING_MISSING")
            if task.execution_owner_kind != "User" or (
                task.responsible_user_id != self.reader.user_id
            ):
                raise CoordinatorError("TASK_OWNER_CHANGED")
            if task.binding.local_id != entry.task.task_id or task.name != entry.task.name or (
                tuple(entry.task.acceptance_criteria) != task.acceptance_criteria
                or set(entry.task.dependencies) != {d.binding.local_id for d in dependencies}
                or len(set(entry.task.dependencies)) != len(entry.task.dependencies)
            ):
                raise CoordinatorError("TASK_SPEC_BOARD_MISMATCH")
            if int(task.priority) != {"P0": 3, "P1": 2, "P2": 1, "P3": 0}[entry.priority]:
                raise CoordinatorError("TASK_PRIORITY_CHANGED")
        if any(
            i.task_id in {native.id, *configured.native_task_ids}
            and not (i.code == "DEPENDENCY_NOT_DONE"
                     and i.related_id in configured.native_task_ids)
            for i in board.proof_issues
        ):
            raise CoordinatorError("EPIC_BOARD_ISSUES")
        return native, rows

    def _dependency(self, local_id, board, actor, main):
        configured = next(e for e in self.spec.epics if e.spec.epic_id == local_id)
        dependency = board.dependency_epic(configured.native_epic_id)
        if dependency and dependency.status != "Done":
            raise CoordinatorError("EPIC_DEPENDENCY_NOT_DONE")
        native, rows = self._board_spec(configured, board, for_proof=True)
        configured = self._effective(configured, board)
        if native.status != "Done" or any(r.status != BoardStatus.DONE for r in rows):
            raise CoordinatorError("EPIC_DEPENDENCY_NOT_DONE")
        runs = [r for r in self.store.get_runs() if isinstance(r, EpicRun)
                and r.project_id == self.spec.project_id and r.epic_id == local_id]
        if len(runs) != 1 or runs[0].status != EpicState.DONE:
            raise CoordinatorError("EPIC_DEPENDENCY_RUN_UNVERIFIED")
        previous = runs[0]
        context = self.contexts.get(previous.id)
        if context is None or context.repository != self.settings.repository or (
            context.sqlite_path != self.settings.sqlite_path
            or tuple(sorted(self.scopes.get(previous.id, ())))
            != tuple(sorted(t.task.task_id for t in configured.spec.tasks))
        ):
            raise CoordinatorError("EPIC_DEPENDENCY_CONTEXT_UNVERIFIED")
        try:
            evidence = TeamPlayerEvidence(
                context, self.store, scopes=self.scopes, codex=self.runtime.codex,
                processes=self.runtime.processes,
            )
            for entry in configured.spec.tasks:
                tasks = [t for t in self.store.get_tasks(previous.id)
                         if t.task_id == entry.task.task_id]
                if len(tasks) != 1 or evidence.spec(tasks[0]) != entry.task or (
                    evidence.task(tasks[0])[0] != "Done"
                ):
                    raise ValueError
            status, proof, _ = evidence.epic(actor, previous)
            if status != "Done" or not self.runtime.git.contains_commit(
                "main", proof["merge_commit"]
            ) or self.runtime.main() != main:
                raise ValueError
        except Exception:
            raise CoordinatorError("EPIC_MAIN_DELIVERY_UNVERIFIED") from None
        return proof

    def _gate(self, main):
        if self.gate is None:
            raise CoordinatorError("RUNTIME_SECURITY_GATE_UNVERIFIED")
        try:
            evidence = RuntimeGateEvidence.model_validate(self.gate(self.runtime, main))
            if not evidence.ready or evidence.configuration_hash != self.runtime.configuration_hash:
                raise ValueError
            if evidence.main_commit != main or self.runtime.main() != main:
                raise ValueError
        except Exception:
            raise CoordinatorError("RUNTIME_SECURITY_GATE_UNVERIFIED") from None
        return evidence.model_dump(mode="json")

    def _evaluate(self, board, actor, main):
        if board.project_id != self.spec.native_project_id or (
            board.authenticated_user_id != self.reader.user_id
        ):
            raise CoordinatorError("COORDINATOR_BOARD_SCOPE_MISMATCH")
        candidates, blockers = [], []
        for index, configured in enumerate(self.spec.epics):
            if board.epic(configured.native_epic_id) is None and board.dependency_epic(
                configured.native_epic_id
            ):
                continue
            try:
                native, rows = self._board_spec(configured, board)
                if native.status == "Done":
                    continue
                if native.status != "Pending":
                    raise CoordinatorError("UNOWNED_ACTIVE_EPIC")
                if any(r.status != BoardStatus.PENDING for r in rows):
                    raise CoordinatorError("EPIC_TASKS_NOT_PLANNED")
                self._prerequisites(configured)
                for dependency in configured.spec.dependencies:
                    self._dependency(dependency, board, actor, main)
                candidates.append((configured.priority, index, configured))
            except CoordinatorError as error:
                blockers.append(dict(epic_id=configured.spec.epic_id, code=str(error)))
        candidates.sort(key=lambda row: (row[0], row[1]))
        return [c[2] for c in candidates], blockers

    def _prerequisites(self, configured):
        if configured.spec.external_prerequisites:
            try:
                if self.prerequisite_probe is None or (
                    self.prerequisite_probe(configured) is not True
                ):
                    raise ValueError
            except Exception:
                raise CoordinatorError("EPIC_PREREQUISITE_UNVERIFIED") from None

    def _active_claims(self):
        rows = self.store.db.execute(
            "SELECT payload FROM project_operations WHERE project_id=? AND kind=?",
            (self.spec.project_id, self.KIND),
        ).fetchall()
        claims = [ProjectOperation.model_validate_json(row[0]) for row in rows]
        return [op for op in claims if op.result.get("stage") != "RELEASED"]

    def _foreign_epics(self, board, active):
        owned_epics = {op.result["epic_id"] for op in active}
        owned_runs = {op.result["epic_run_id"] for op in active}
        started_tasks = {BoardStatus.IN_PROGRESS, BoardStatus.TESTING, BoardStatus.PAUSED,
                         BoardStatus.NEEDS_REVIEW, BoardStatus.DONE}
        blockers = []
        for entry in self.spec.epics:
            native = board.epic(entry.native_epic_id)
            if native is None or entry.spec.epic_id in owned_epics:
                continue
            if native.status not in {"Pending", "Done"}:
                blockers.append(dict(epic_id=entry.spec.epic_id, code="UNOWNED_ACTIVE_EPIC"))
            elif native.status == "Pending" and any(
                task.status in started_tasks for task in board.epic_tasks(native.id)
            ):
                blockers.append(dict(epic_id=entry.spec.epic_id, code="EPIC_TASKS_NOT_PLANNED"))
        blockers.extend(dict(epic_id=run.epic_id, code="UNOWNED_EPIC_RUNTIME")
                        for run in self.store.get_runs()
                        if isinstance(run, EpicRun) and run.project_id == self.spec.project_id
                        and run.id not in owned_runs
                        and (run.status != EpicState.DONE or run.completed_at is None))
        return blockers

    async def overview(self, actor, project_id):
        self._scope(actor, project_id)
        board = await self.reader.read_project()
        reconciliation = bind_selection(await self.reconcile(), board)
        with self.runtime.lock(), self.integration._lock():
            self._scope(actor, project_id)
            main = self.runtime.main()
            candidates, blockers = self._evaluate(board, actor, main)
            active = self._active_claims()
            foreign = self._foreign_epics(board, active)
            if foreign:
                candidates = []
                blockers = [b for b in blockers if b not in foreign] + foreign
            if active:
                candidates = []
                blockers = [b for b in blockers if not (
                    b["code"] == "UNOWNED_ACTIVE_EPIC" and any(
                        op.result["epic_id"] == b["epic_id"] for op in active
                    )
                )]
            if not reconciliation["scheduling_allowed"]:
                candidates = []
                blockers.append(dict(epic_id=None, code="STARTUP_RECONCILIATION_REQUIRED"))
            try:
                self._gate(main)
                gate = "READY"
            except CoordinatorError as error:
                gate = str(error)
            return dict(
                project_id=project_id, coordinator_run_id=self.runtime.run_id,
                main_commit=main, candidates=[e.spec.epic_id for e in candidates],
                blockers=blockers, runtime_gate=gate, reservation=False,
                pending_operations=pending_operations(self.store.db, project_id),
                reconciliation=reconciliation,
                active_epics=[op.result["epic_id"] for op in active],
            )

    async def claim(self, actor, project_id, key):
        self._scope(actor, project_id)
        if not isinstance(key, str) or not key.strip() or len(key) > 128 or any(
            c in key for c in "\x00\r\n"
        ):
            raise CoordinatorError("EPIC_CLAIM_KEY_INVALID")
        with self.runtime.lock(), self.integration._lock():
            self._scope(actor, project_id)
            main = self.runtime.main()
            # The reader re-verifies get_me, Write access and all board versions.
            board = await self.reader.read_project()
            projects = await self.reader.adapter.read("list_projects", {})
            matches = [p for p in projects if isinstance(p, dict)
                       and p.get("projectId") == self.spec.native_project_id]
            if len(matches) != 1 or matches[0].get("access") != "Write":
                raise CoordinatorError("COORDINATOR_BOARD_WRITE_DENIED")
            candidates, blockers = self._evaluate(board, actor, main)
            report = bind_selection(await self.reconcile(continuation_key=key), board)
            with self.store.transaction():
                existing = self.store.get_project_operation(project_id, self.KIND, key)
                active = self._active_claims()
                foreign = self._foreign_epics(board, active)
                if foreign:
                    return dict(status="WAIT", reason="UNOWNED_ACTIVE_EPIC",
                                blockers=[b for b in blockers if b not in foreign] + foreign)
                if any(o.coordinator_run_id != self.runtime.run_id for o in active):
                    raise CoordinatorError("EPIC_CLAIM_FOREIGN_OWNER")
                if len(active) > 1:
                    raise CoordinatorError("EPIC_CLAIM_OWNERSHIP_AMBIGUOUS")
                if existing is not None and existing.coordinator_run_id != self.runtime.run_id:
                    raise CoordinatorError("EPIC_CLAIM_KEY_CONFLICT")
                if active and existing is None:
                    selected = next(e for e in self.spec.epics
                                    if e.spec.epic_id == active[0].result["epic_id"])
                    self._board_spec(selected, board)
                    return dict(status="EXISTING", **active[0].result)
                if existing is None:
                    if not candidates:
                        return dict(status="WAIT", reason="NO_RUNNABLE_EPIC", blockers=blockers)
                    try:
                        gate = self._gate(main)
                    except CoordinatorError as error:
                        return dict(status="WAIT", reason=str(error), blockers=blockers)
                    selected = candidates[0]
                    if not report["scheduling_allowed"]:
                        return dict(status="WAIT", reason="STARTUP_RECONCILIATION_REQUIRED",
                                    reconciliation=report)
                    spec_hash = digest(canonical_json(selected.model_dump(mode="json")))
                    existing = ProjectOperation(
                        project_id=project_id, coordinator_run_id=self.runtime.run_id,
                        kind=self.KIND, idempotency_key=key, result=dict(
                            stage="RESERVED", epic_id=selected.spec.epic_id,
                            native_epic_id=selected.native_epic_id, epic_run_id=str(uuid4()),
                            main_commit=main, spec_hash=spec_hash, configuration_hash=
                            self.runtime.configuration_hash, runtime_gate=gate,
                            selection_blockers=blockers,
                        ),
                    )
                    self.store.add_project_operation(existing)
            try:
                return await self._drive(actor, existing, board, main)
            except Exception:
                # Keep the reservation and the child journal; never replace an unknown start.
                current = self.store.get_project_operation(project_id, self.KIND, key)
                self.store.update_project_operation(current.model_copy(update={
                    "error_code": "EPIC_CLAIM_START_UNVERIFIED", "updated_at": utc_now(),
                }))
                raise CoordinatorError("EPIC_CLAIM_START_UNVERIFIED") from None

    async def _drive(self, actor, op, board, main):
        selected = next(
            (e for e in self.spec.epics if e.spec.epic_id == op.result["epic_id"]), None
        )
        if selected is None or op.result["configuration_hash"] != self.runtime.configuration_hash:
            raise CoordinatorError("EPIC_CLAIM_CONFIGURATION_CHANGED")
        if op.result["spec_hash"] != digest(canonical_json(selected.model_dump(mode="json"))):
            raise CoordinatorError("EPIC_CLAIM_SPEC_CHANGED")
        if op.result["main_commit"] != main:
            raise CoordinatorError("EPIC_CLAIM_MAIN_CHANGED")
        native, rows = self._board_spec(selected, board)
        if op.result["stage"] != "REGISTERED" and (
            native.status not in {"Pending", "InProgress"}
            or any(r.status != BoardStatus.PENDING for r in rows)
        ):
            raise CoordinatorError("EPIC_CLAIM_BOARD_CHANGED")
        for dependency in selected.spec.dependencies:
            self._dependency(dependency, board, actor, main)
        self._prerequisites(selected)
        self._gate(main)
        service = self.factory(selected, op.result["epic_run_id"])
        review_context = EpicReviewSpec(
            version=1, project_id=selected.spec.project_id, epic_id=selected.spec.epic_id,
            requirements=selected.spec.requirements,
            acceptance_criteria=selected.spec.acceptance_criteria, sources=selected.spec.sources,
        )
        valid_settings = isinstance(service, EpicStartService) and (
            service.settings.model_dump(exclude={"review_context"})
            == self.settings.model_dump(exclude={"review_context"})
            and (service.settings.review_context == review_context or (
                "coordinator_review" not in self.runtime.capabilities
                and service.settings.review_context == self.settings.review_context
            ))
        )
        if not isinstance(service, EpicStartService) or service.spec != selected.spec or (
            service.store is not self.store or not valid_settings
            or service.principal.role != Role.INTEGRATION
            or service.principal.epic_run_id != op.result["epic_run_id"]
            or service.external_epic_id != selected.native_epic_id or service.sync is None
        ):
            raise CoordinatorError("EPIC_CLAIM_INTEGRATION_CONFIGURATION_INVALID")
        if op.result["stage"] == "REGISTERED":
            service.connection_principal(service.principal)
            self.register_epic_observer(service)
            return dict(status="REGISTERED", **op.result)
        # Genuine F05 preparation, after the reservation, under the repository lock.
        # This is a product run intended for this actual F34 start, never a bootstrap adoption.
        prepared = service.worktrees.create_epic_worktree(
            actor, epic_id=selected.spec.epic_id, run_id=op.result["epic_run_id"],
            prepare_only=True,
        )
        if prepared.base_commit != main or self.runtime.main() != main:
            raise CoordinatorError("EPIC_CLAIM_PREPARED_BASE_CHANGED")
        self._scope(actor, op.project_id)
        # F34 owns detailed start intents, known resource recovery and its native ACK.
        outcome = await service.start(actor, op.project_id, selected.spec.epic_id,
                                      op.result["epic_run_id"])
        if outcome.get("session_id") == self.store.get_coordinator(
            self.runtime.run_id
        ).codex_session_id:
            raise CoordinatorError("EPIC_CLAIM_SESSION_NOT_ISOLATED")
        with self.store.transaction():
            current = self.store.get_project_operation(op.project_id, self.KIND, op.idempotency_key)
            result = current.result | dict(start=outcome)
            if outcome["stage"] == "REGISTERED":
                service.connection_principal(service.principal)
                self.register_epic_observer(service)
                result["stage"] = "REGISTERED"
            current = current.model_copy(update={
                "result": result, "updated_at": utc_now(),
                "status": "SUCCEEDED" if result["stage"] == "REGISTERED" else "PENDING",
            })
            self.store.update_project_operation(current)
        return dict(status=result["stage"], **result)
