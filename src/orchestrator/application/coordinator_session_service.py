"""Operator-only, nonterminal park/resume of the original project session."""

import hashlib
import re
import time
from pathlib import Path
from uuid import UUID

from orchestrator.adapters.herdr import HerdrError
from orchestrator.application.coordinator_runtime_service import CoordinatorRuntimeService
from orchestrator.application.terminal_restart import (
    live_binding,
    terminal_restart,
    verify_restored_destination,
)
from orchestrator.domain.coordinator import ProjectOperation
from orchestrator.domain.models import utc_now


class CoordinatorSessionError(RuntimeError):
    pass


def machine_identity():
    try:
        machine = Path("/etc/machine-id").read_text().strip()
        boot = str(UUID(Path("/proc/sys/kernel/random/boot_id").read_text().strip()))
        if not re.fullmatch(r"[0-9a-f]{32}", machine):
            raise ValueError
        return dict(machine_sha256=hashlib.sha256(machine.encode()).hexdigest(), boot_id=boot)
    except (OSError, ValueError):
        raise CoordinatorSessionError("COORDINATOR_MACHINE_UNVERIFIED") from None


class CoordinatorSessionService:
    PARK, RESUME = "coordinator_session_park", "coordinator_session_resume"

    def __init__(self, runtime):
        if not isinstance(runtime, CoordinatorRuntimeService):
            raise CoordinatorSessionError("ORIGINAL_COORDINATOR_SERVICE_REQUIRED")
        self.runtime, self.store = runtime, runtime.store

    def _scope(self, actor, key):
        if not isinstance(key, str) or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9:_-]{0,127}", key):
            raise CoordinatorSessionError("INVALID_COORDINATOR_SESSION_KEY")
        r = self.runtime
        r.scope(actor)
        run = self.store.get_coordinator(r.run_id)
        start = self.store.get_project_operation(r.spec.project_id, r.KIND, r.run_id)
        if run is None or start is None or run.status != "ACTIVE" or run.completed_at or (
            run.project_id != r.spec.project_id or run.actor_id != actor.actor_id
            or run.configuration_hash != r.configuration_hash
            or run.worktree_path != str(r.settings.repository) or run.branch != "main"
            or run.herdr_server_session != r.herdr.server_session
            or start.status != "SUCCEEDED" or start.result.get("stage") != "REGISTERED"
            or run.coordinator_agent_id != start.result.get("name") or not run.codex_session_id
        ):
            raise CoordinatorSessionError("ORIGINAL_ACTIVE_COORDINATOR_REQUIRED")
        binding = start.result.get("binding")
        if not binding or any(getattr(run, "herdr_" + k) != v for k, v in binding.items()):
            raise CoordinatorSessionError("COORDINATOR_BINDING_CHANGED")
        r.main()
        if start.result.get("ack") != r._ack_proof(run, start, run.codex_session_id):
            raise CoordinatorSessionError("COORDINATOR_ORIGINAL_ACK_CHANGED")
        return run, start

    def _anchor(self, run, start):
        return dict(run_id=run.id, start_id=start.id, configuration_hash=run.configuration_hash,
                    principal=self.runtime.principal.model_dump(mode="json"),
                    session_id=run.codex_session_id, binding=start.result["binding"],
                    generation=start.result.get("generation", start.id))

    def _busy(self, current=None):
        if any(o.id != current for o in
               self.store.pending_project_operations(self.runtime.run_id)):
            raise CoordinatorSessionError("COORDINATOR_SESSION_OPERATION_PENDING")

    def _owner(self, op, run, start):
        anchor = self._anchor(run, start)
        if op.coordinator_run_id != run.id or any(
            op.result["anchor"].get(k) != v for k, v in anchor.items() if k != "generation"
        ):
            raise CoordinatorSessionError("COORDINATOR_SESSION_OWNER_CHANGED")

    def _save(self, op, *, status=None, **changes):
        with self.store.transaction():
            current = self.store.get_project_operation(op.project_id, op.kind, op.idempotency_key)
            if current is None or current.id != op.id or current.result["anchor"] != op.result[
                "anchor"
            ]:
                raise CoordinatorSessionError("COORDINATOR_SESSION_INTENT_CHANGED")
            value = current.model_copy(update=dict(
                result=current.result | changes, status=status or current.status,
                updated_at=utc_now(),
            ))
            self.store.update_project_operation(value)
            return value

    def _stopped(self, run, op):
        identity = machine_identity()
        if identity["machine_sha256"] != op.result["machine"]["machine_sha256"]:
            raise CoordinatorSessionError("COORDINATOR_MACHINE_CHANGED")
        # A new boot proves the old kernel processes are gone, but never proves
        # that a new pane with different ownership is the original launch target.
        pane = self.runtime.herdr.pane(run.herdr_pane_id)
        start = self.store.get_project_operation(run.project_id, self.runtime.KIND, run.id)
        if (any(pane.get(k) != v for k, v in live_binding(start).items())
                or pane.get("cwd") != run.worktree_path):
            raise CoordinatorSessionError("COORDINATOR_PARK_PANE_CHANGED")
        if identity["boot_id"] != op.result["machine"]["boot_id"]:
            info = self.runtime.herdr.process_info(run.herdr_pane_id)
            foreground = info.get("foreground_processes", [])
            return (self.runtime.herdr.get_agent(run.coordinator_agent_id) is None
                    and info.get("pane_id") == run.herdr_pane_id
                    and len(foreground) == 1 and foreground[0]["pid"] == info["shell_pid"])
        return self.runtime._stopped(run, op)

    def prepare_terminal_restart(self, actor, *, park_key):
        return self._terminal_restart(actor, park_key, prepare=True)

    def restore_terminal(self, actor, *, park_key):
        return self._terminal_restart(actor, park_key, prepare=False)

    def _terminal_restart(self, actor, park_key, *, prepare):
        with self.runtime.lock(), self.store.transaction():
            run, start = self._scope(actor, park_key)
            self._busy()
            park = self.store.get_project_operation(run.project_id, self.PARK, park_key)
            if park is None or park.result["anchor"] != self._anchor(run, start):
                raise CoordinatorSessionError("ORIGINAL_COORDINATOR_PARK_REQUIRED")
            head = self.runtime.main()
            if head != park.result["main_commit"]:
                raise CoordinatorSessionError("COORDINATOR_PARK_MAIN_CHANGED")
            return terminal_restart(self.runtime, run, start, park, head, prepare=prepare,
                                    project_operation=True)

    def park(self, actor, *, key):
        with self.runtime.lock():
            run, start = self._scope(actor, key)
            op = self.store.get_project_operation(run.project_id, self.PARK, key)
            if op:
                self._owner(op, run, start)
            self._busy(op.id if op else None)
            if op and op.result["anchor"] != self._anchor(run, start):
                raise CoordinatorSessionError("COORDINATOR_PARK_GENERATION_CHANGED")
            if op is None:
                facts = self.runtime._native(run, start, for_stop=True)
                if not facts["ready"]:
                    raise CoordinatorSessionError("COORDINATOR_PARK_NOT_IDLE")
                info = self.runtime.herdr.process_info(run.herdr_pane_id)
                proof = self.runtime.processes.capture(facts["processes"], info["shell_pid"])
                op = ProjectOperation(project_id=run.project_id, coordinator_run_id=run.id,
                    kind=self.PARK, idempotency_key=key, result=dict(
                        anchor=self._anchor(run, start), machine=machine_identity(),
                        process_proof=proof, main_commit=self.runtime.main(),
                        stage="STOP_REQUESTED"))
                with self.store.transaction():
                    self.store.add_project_operation(op)
            if op.status == "SUCCEEDED":
                if not self._stopped(run, op):
                    raise CoordinatorSessionError("PARKED_COORDINATOR_REAPPEARED")
                return op
            if op.result["stage"] == "STOP_REQUESTED":
                facts = self.runtime._native(run, start, for_stop=True)
                if not facts["ready"]:
                    raise CoordinatorSessionError("COORDINATOR_PARK_NOT_IDLE")
                proof = self.runtime.processes.capture(facts["processes"],
                    self.runtime.herdr.process_info(run.herdr_pane_id)["shell_pid"])
                op = self._save(op, stage="EXIT_PENDING", process_proof=
                                self.runtime.processes.combine(op.result["process_proof"], proof))
                self.runtime.herdr.exit_agent(run.coordinator_agent_id)
            deadline = time.monotonic() + 3
            while not self._stopped(run, op):
                if time.monotonic() >= deadline:
                    raise CoordinatorSessionError("COORDINATOR_PARK_UNCONFIRMED")
                time.sleep(0.1)
            current, current_start = self._scope(actor, key)
            if (current != run or self._anchor(current, current_start) != op.result["anchor"]
                    or self.runtime.main() != op.result["main_commit"]):
                raise CoordinatorSessionError("COORDINATOR_PARK_SUBJECT_CHANGED")
            return self._save(op, stage="PARKED", status="SUCCEEDED", inactive=True)

    def resume(self, actor, *, key, park_key):
        with self.runtime.lock():
            run, start = self._scope(actor, key)
            op = self.store.get_project_operation(run.project_id, self.RESUME, key)
            self._busy(op.id if op else None)
            park = self.store.get_project_operation(run.project_id, self.PARK, park_key)
            if park is None or park.status != "SUCCEEDED" or park.result["stage"] != "PARKED":
                raise CoordinatorSessionError("ORIGINAL_COORDINATOR_PARK_REQUIRED")
            self._owner(park, run, start)
            if op:
                self._owner(op, run, start)
            if machine_identity()["machine_sha256"] != park.result["machine"]["machine_sha256"]:
                raise CoordinatorSessionError("COORDINATOR_MACHINE_CHANGED")
            if op and op.result["park_id"] != park.id:
                raise CoordinatorSessionError("COORDINATOR_RESUME_KEY_CONFLICT")
            if op and op.status == "SUCCEEDED":
                if start.result.get("generation") != op.id:
                    raise CoordinatorSessionError("COORDINATOR_RESUME_GENERATION_CHANGED")
                self.runtime._native(run, start)
                return op
            if self.runtime.main() != park.result["main_commit"]:
                raise CoordinatorSessionError("COORDINATOR_PARK_MAIN_CHANGED")
            if park.result["anchor"] != self._anchor(run, start):
                raise CoordinatorSessionError("COORDINATOR_PARK_GENERATION_CHANGED")
            if op is None:
                if not self._stopped(run, park):
                    raise CoordinatorSessionError("COORDINATOR_STOP_PROOF_REQUIRED")
                verify_restored_destination(self.runtime, run, start, park, self.runtime.main)
                self.runtime.codex.read_session(run.codex_session_id, run.worktree_path)
                policy = getattr(self.runtime.herdr, "execution_policy", None)
                if policy is not None:
                    policy.verify_files(run.worktree_path)
                op = ProjectOperation(project_id=run.project_id, coordinator_run_id=run.id,
                    kind=self.RESUME, idempotency_key=key, result=dict(
                        anchor=self._anchor(run, start), park_id=park.id, stage="START_REQUESTED"))
                with self.store.transaction():
                    self.store.add_project_operation(op)
                try:
                    self.runtime.herdr.resume_agent(run.coordinator_agent_id, run.herdr_pane_id,
                                                    run.worktree_path, run.codex_session_id)
                except HerdrError:
                    pass  # Observe this exact intent; never replay an uncertain start.
            agent = self.runtime.herdr.get_agent(run.coordinator_agent_id)
            if agent is None:
                raise CoordinatorSessionError("COORDINATOR_RESUME_OUTCOME_UNKNOWN")
            facts = self.runtime.herdr.verify_agent(agent, live_binding(start),
                                                    run.worktree_path, run.coordinator_agent_id)
            if not facts["ready"] or facts["session_id"] != run.codex_session_id:
                raise CoordinatorSessionError("COORDINATOR_RESUME_UNCONFIRMED")
            self.runtime.codex.read_session(run.codex_session_id, run.worktree_path)
            with self.store.transaction():
                current, current_start = self._scope(actor, key)
                if (current != run or self._anchor(current, current_start) != op.result["anchor"]
                        or self.runtime.main() != park.result["main_commit"]):
                    raise CoordinatorSessionError("COORDINATOR_RESUME_SUBJECT_CHANGED")
                self.store.update_project_operation(current_start.model_copy(update=dict(
                    result=current_start.result | dict(
                        processes=facts["processes"], generation=op.id),
                    updated_at=utc_now(),
                )))
                return self._save(op, status="SUCCEEDED", stage="RESUMED",
                                  processes=facts["processes"])
