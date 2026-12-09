"""Real Git/SQLite, controlled runtime facts; native evidence is collected separately."""

import pytest
from test_coordinator_runtime import setup as runtime_setup  # noqa: F401
from test_epic_start import setup as epic_setup  # noqa: F401

from orchestrator.adapters.codex import CodexError
from orchestrator.adapters.herdr import HerdrError
from orchestrator.application.coordinator_runtime_service import (
    CoordinatorError,
    CoordinatorRuntimeService,
)
from orchestrator.application.coordinator_session_service import (
    CoordinatorSessionError,
    CoordinatorSessionService,
    machine_identity,
)
from orchestrator.domain.codex_execution import ExecutionPolicyError
from orchestrator.domain.coordinator import ProjectOperation
from orchestrator.domain.policy import Actor, Role
from orchestrator.persistence.store import StateStore


@pytest.fixture
def active(runtime_setup):  # noqa: F811
    runtime, actor, herdr, processes = runtime_setup
    initial = runtime.start(actor)
    herdr.resumes, herdr.resume_unknown = 0, False

    def resume(name, pane, cwd, sid):
        assert sid == initial.codex_session_id and cwd == initial.worktree_path
        herdr.resumes += 1
        herdr.agents[name] = herdr.workspaces[pane] | dict(name=name)
        herdr.process_changed, processes.alive = True, True
        if herdr.resume_unknown:
            herdr.blocked = True
            raise HerdrError("UNKNOWN_RUNTIME_OUTCOME")

    herdr.resume_agent = resume
    return CoordinatorSessionService(runtime), runtime, actor, herdr, processes, initial


def test_nonterminal_park_reopen_same_session_and_no_duplicate_resume_or_prompt(active):
    service, runtime, actor, herdr, processes, initial = active
    park = service.park(actor, key="park")
    assert park.status == "SUCCEEDED" and herdr.exits == 1 and herdr.interrupts == 0
    assert runtime.store.get_coordinator(runtime.run_id) == initial
    assert service.park(actor, key="park") == park
    with StateStore(runtime.settings.sqlite_path) as reopened:
        original = CoordinatorRuntimeService(runtime.settings, reopened, herdr, runtime.spec,
            actor, runtime.run_id, codex=runtime.codex, processes=processes)
        resumed = CoordinatorSessionService(original).resume(actor, key="resume", park_key="park")
        assert resumed.status == "SUCCEEDED"
        assert original.connection_principal(actor) == actor
        assert CoordinatorSessionService(original).resume(
            actor, key="resume", park_key="park") == resumed
        assert reopened.get_coordinator(runtime.run_id) == initial
    assert herdr.resumes == 1 and len(herdr.prompts) == 1
    with pytest.raises(CoordinatorSessionError, match="GENERATION_CHANGED"):
        service.park(actor, key="park")
    with pytest.raises(CoordinatorSessionError, match="GENERATION_CHANGED"):
        service.resume(actor, key="different-resume", park_key="park")
    assert herdr.resumes == 1


def test_unknown_launch_reconciles_exact_saved_intent_without_second_start(active):
    service, runtime, actor, herdr, _, _ = active
    service.park(actor, key="park")
    herdr.resume_unknown = True
    with pytest.raises(CoordinatorSessionError, match="UNCONFIRMED"):
        service.resume(actor, key="resume", park_key="park")
    pending = runtime.store.get_project_operation("p", service.RESUME, "resume")
    assert pending.status == "PENDING" and herdr.resumes == 1
    with pytest.raises(CoordinatorError, match="LIFECYCLE_PENDING"):
        runtime.connection_principal(actor)
    herdr.blocked = False
    result = service.resume(actor, key="resume", park_key="park")
    assert result.id == pending.id and result.status == "SUCCEEDED" and herdr.resumes == 1
    assert runtime.connection_principal(actor) == actor


def test_main_change_after_launch_preserves_pending_intent_and_denies_registration(active):
    service, runtime, actor, herdr, _, _ = active
    service.park(actor, key="park")
    original = herdr.resume_agent

    def changed_during_launch(*args):
        original(*args)
        (runtime.settings.repository / "README.md").write_text("Concurrent main change\n")
        runtime.git.run("add", ".")
        runtime.git.run("commit", "-m", "concurrent main")

    herdr.resume_agent = changed_during_launch
    with pytest.raises(CoordinatorSessionError, match="SUBJECT_CHANGED"):
        service.resume(actor, key="resume", park_key="park")
    op = runtime.store.get_project_operation("p", service.RESUME, "resume")
    assert op.status == "PENDING" and herdr.resumes == 1
    with pytest.raises(CoordinatorError, match="LIFECYCLE_PENDING"):
        runtime.connection_principal(actor)
    with pytest.raises(CoordinatorSessionError, match="MAIN_CHANGED"):
        service.resume(actor, key="resume", park_key="park")
    assert herdr.resumes == 1


def test_lingering_processes_do_not_confirm_park_and_retry_never_exits_twice(active):
    service, runtime, actor, herdr, processes, initial = active
    processes.lingering = True
    with pytest.raises(CoordinatorSessionError, match="UNCONFIRMED"):
        service.park(actor, key="park")
    assert runtime.store.get_coordinator(runtime.run_id) == initial
    assert herdr.exits == 1
    with pytest.raises(CoordinatorError, match="LIFECYCLE_PENDING"):
        runtime.connection_principal(actor)
    with pytest.raises(CoordinatorError, match="OPERATION_PENDING"):
        runtime.stop(actor, "conflicting-terminal-stop")
    processes.lingering = False
    assert service.park(actor, key="park").status == "SUCCEEDED"
    assert herdr.exits == 1


def test_busy_native_session_is_not_parked_or_signaled(active):
    service, runtime, actor, herdr, _, _ = active
    herdr.blocked = True
    with pytest.raises(CoordinatorSessionError, match="NOT_IDLE"):
        service.park(actor, key="park")
    assert runtime.store.get_project_operation("p", service.PARK, "park") is None
    assert herdr.exits == herdr.interrupts == 0


def test_changed_installation_is_rejected_before_consuming_resume_intent(active):
    service, runtime, actor, herdr, _, _ = active
    service.park(actor, key="park")

    class ChangedFiles:
        def verify_files(self, cwd):
            raise ExecutionPolicyError("EXECUTION_POLICY_FILES_UNVERIFIED")

    herdr.execution_policy = ChangedFiles()
    with pytest.raises(ExecutionPolicyError, match="FILES_UNVERIFIED"):
        service.resume(actor, key="resume", park_key="park")
    assert herdr.resumes == 0
    assert runtime.store.get_project_operation("p", service.RESUME, "resume") is None


def test_missing_original_ack_cannot_authorize_resume_even_with_saved_park(active):
    service, runtime, actor, herdr, _, _ = active
    service.park(actor, key="park")
    herdr.turns[0]["items"][1]["text"] = "{}"
    with pytest.raises(CoordinatorError, match="ACK_(TIMEOUT|UNVERIFIED)"):
        service.resume(actor, key="resume", park_key="park")
    assert herdr.resumes == 0
    assert runtime.store.get_project_operation("p", service.RESUME, "resume") is None


def test_foreign_pending_operation_blocks_before_stop_or_new_intent(active):
    service, runtime, actor, herdr, _, _ = active
    op = ProjectOperation(project_id="p", coordinator_run_id=runtime.run_id,
                          kind="coordinator_epic_delivery", idempotency_key="pending")
    runtime.store.add_project_operation(op)
    with pytest.raises(CoordinatorSessionError, match="OPERATION_PENDING"):
        service.park(actor, key="park")
    assert herdr.exits == 0
    assert runtime.store.get_project_operation("p", service.PARK, "park") is None


def test_terminal_stop_cannot_be_reopened_by_session_lifecycle(active):
    service, runtime, actor, herdr, _, _ = active
    runtime.stop(actor, "closed")
    with pytest.raises(CoordinatorSessionError, match="ACTIVE_COORDINATOR_REQUIRED"):
        service.park(actor, key="park")
    with pytest.raises(CoordinatorSessionError, match="ACTIVE_COORDINATOR_REQUIRED"):
        service.resume(actor, key="resume", park_key="park")
    assert herdr.resumes == 0


@pytest.mark.parametrize("fault", ["machine", "pane", "session", "main"])
def test_drift_never_launches_or_rebinds_original_session(active, monkeypatch, fault):
    service, runtime, actor, herdr, _, initial = active
    service.park(actor, key="park")
    if fault == "machine":
        old = machine_identity()
        monkeypatch.setattr("orchestrator.application.coordinator_session_service.machine_identity",
                            lambda: old | dict(machine_sha256="foreign"))
    elif fault == "pane":
        herdr.workspaces[initial.herdr_pane_id]["terminal_id"] = "foreign"
    elif fault == "session":
        def changed_session(*args):
            raise CodexError("CODEX_SESSION_CHANGED")

        herdr.read_session = changed_session
    else:
        (runtime.settings.repository / "README.md").write_text("Changed main\n")
        runtime.git.run("add", ".")
        runtime.git.run("commit", "-m", "unexpected main change")
    with pytest.raises((CoordinatorSessionError, CodexError)):
        service.resume(actor, key="resume", park_key="park")
    assert herdr.resumes == 0
    assert runtime.store.get_project_operation("p", service.RESUME, "resume") is None


def test_new_boot_uses_machine_and_empty_original_pane_not_reused_numeric_process_groups(
    active, monkeypatch,
):
    service, runtime, actor, herdr, processes, initial = active
    service.park(actor, key="park")
    old = machine_identity()
    monkeypatch.setattr("orchestrator.application.coordinator_session_service.machine_identity",
        lambda: old | dict(boot_id="00000000-0000-4000-8000-000000000099"))
    processes.lingering = True  # Simulated unrelated reused old group on another boot.
    assert service.resume(actor, key="resume", park_key="park").status == "SUCCEEDED"
    assert herdr.resumes == 1 and runtime.store.get_coordinator(runtime.run_id) == initial


@pytest.mark.parametrize("key", ["", "../foreign", "has\nnewline"])
def test_invalid_keys_and_foreign_role_do_not_write_or_signal(active, key):
    service, runtime, actor, herdr, _, _ = active
    with pytest.raises(CoordinatorSessionError):
        service.park(actor, key=key)
    foreign = Actor(actor_id=actor.actor_id, role=Role.WORKER, project_id="p")
    with pytest.raises(CoordinatorError, match="SCOPE_DENIED"):
        service.park(foreign, key="valid")
    assert herdr.exits == 0 and not runtime.store.pending_project_operations(runtime.run_id)
