"""Real, isolated first-launch interruption. No assignment, board writes or delivery."""

import argparse
import json
import time
from pathlib import Path

from native_f37_host import protected_config

from orchestrator.adapters.herdr import HerdrAdapter
from orchestrator.application.runtime_lifecycle_service import RuntimeLifecycleService
from orchestrator.application.runtime_start_service import RuntimeStartError, RuntimeStartService
from orchestrator.application.state_service import StateService
from orchestrator.application.worktree_service import WorktreeService
from orchestrator.config import Settings
from orchestrator.domain.codex_execution import CodexExecutionPolicy
from orchestrator.domain.codex_mcp_launch import CodexMCPLaunch
from orchestrator.domain.policy import Actor, Role, VerifiedFacts
from orchestrator.domain.states import EpicState, TaskState
from orchestrator.persistence.store import StateStore


class InterruptedStart(HerdrAdapter):
    def start_agent(self, name, pane_id, cwd):
        # The real process exits in the interval between launch and registration.
        super().start_agent(name, pane_id, cwd)
        self.exit_agent(name)
        deadline = time.monotonic() + 10
        while self.get_agent(name) is not None:
            if time.monotonic() >= deadline:
                raise RuntimeError("F45_PROBE_EXIT_UNCONFIRMED")
            time.sleep(0.1)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["interrupt", "retry", "finish"])
    parser.add_argument("--attempt", type=int, choices=range(1, 100), default=1)
    args = parser.parse_args()
    base = Path.home() / ".local/state/herdr-coordinator/tests/F45"
    source = protected_config(base / "r3/preflight.json")
    root = base / f"first-worker-exit-{args.attempt}"
    root.mkdir(exist_ok=True, mode=0o700)
    settings = Settings.model_validate(
        source["settings"] | dict(sqlite_path=root / "state.db", worktree_root=root / "worktrees")
    )
    project = f"f45-first-worker-exit-{args.attempt}"
    coordinator = Actor(actor_id="probe-c", role=Role.COORDINATOR, project_id=project)
    integration = Actor(
        actor_id="probe-i", role=Role.INTEGRATION, project_id=project, epic_run_id="probe-epic"
    )
    adapter = InterruptedStart if args.action == "interrupt" else HerdrAdapter
    herdr = adapter(
        "hc-f45-first-worker-exit-1",
        sandbox="workspace-write",
        execution_policy=CodexExecutionPolicy.model_validate(source["profiles"]["worker"]),
        mcp=CodexMCPLaunch(
            command=source["python"],
            args=(
                str(Path(__file__).with_name("native_f45_terminal_restart.py").resolve()),
                "stdio",
            ),
            disabled_servers=tuple(source["disabled_servers"]),
            disabled_plugins=tuple(source["disabled_plugins"]),
        ),
    )
    with StateStore(settings.sqlite_path) as store:
        service = RuntimeStartService(settings, store, herdr)
        run_id = "probe-task"
        if args.action == "interrupt":
            if store.get_task(run_id):
                raise RuntimeError("F45_PROBE_ALREADY_STARTED")
            worktrees = WorktreeService(settings, store)
            epic = worktrees.create_epic_worktree(
                coordinator, epic_id=f"EXITPROBE{args.attempt}", run_id=integration.epic_run_id
            )
            state = StateService(store)
            state.transition_epic(
                epic.id,
                EpicState.ACTIVE,
                expected=EpicState.PLANNED,
                event_id="probe-activate",
                actor=coordinator,
            )
            worktrees.create_task_worktree(
                integration, epic_run_id=epic.id, task_id="START", run_id=run_id
            )
            state.transition_task(
                run_id,
                TaskState.CLAIMED,
                expected=TaskState.PLANNED,
                event_id="probe-claim",
                actor=integration,
                facts=VerifiedFacts(dependencies_ready=True),
            )
            try:
                service.start_task(integration, run_id)
            except RuntimeStartError as exc:
                if str(exc) != "START_OUTCOME_UNKNOWN":
                    raise
            op = store.get_operation(project, service.KIND, run_id)
            if not op.result.get("first_launch") or op.result.get("retry_reserved_at"):
                raise RuntimeError("F45_FIRST_LAUNCH_PROOF_MISSING")
        elif args.action == "retry":
            service.start_task(integration, run_id)
            op = store.get_operation(project, service.KIND, run_id)
            if not op.result.get("retry_reserved_at") or op.status != "SUCCEEDED":
                raise RuntimeError("F45_RETRY_UNCONFIRMED")
        else:
            lifecycle = RuntimeLifecycleService(settings, store, herdr)
            op = lifecycle.stop_task(integration, run_id, key="probe-final-stop")
        run = store.get_task(run_id)
        print(
            json.dumps(
                dict(
                    stage=op.result["stage"],
                    operation=op.id,
                    run=run.id,
                    terminal=run.herdr_terminal_id,
                    slot=run.worker_slot,
                    session=run.codex_session_id,
                )
            )
        )


if __name__ == "__main__":
    main()
