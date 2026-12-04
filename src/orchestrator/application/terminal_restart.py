"""Journal one verified terminal rotation on its successful, generation-specific stop."""

from orchestrator.adapters.herdr import HerdrError
from orchestrator.adapters.herdr_restart import empty_terminal, machine_identity, process_exists
from orchestrator.domain.models import utc_now


def live_binding(start):
    binding = start.result["binding"]
    terminal = start.result.get("restored_terminal_id", binding["terminal_id"])
    return binding | {"terminal_id": terminal}


def terminal_restart(service, run, start, stop, head, *, prepare, project_operation=False):
    """Caller holds original runtime scope and SQLite write transaction throughout."""
    result = stop.result
    if (
        stop.status != "SUCCEEDED"
        or result.get("inactive") is not True
        or result["stage"] not in {"STOPPED", "PARKED"}
        or run.completed_at
        or not run.codex_session_id
    ):
        raise HerdrError("RESTORE_CONFIRMED_STOP_REQUIRED")
    binding = live_binding(start)
    label = start.result.get("label") or "hc-c-" + start.id
    anchor = dict(
        run_id=run.id,
        session=run.codex_session_id,
        config=getattr(service.herdr, "mcp_fingerprint", None),
        server=service.herdr.server_session,
        start_id=start.id,
        stop_id=stop.id,
        generation=start.result.get("generation", start.id),
        cwd=run.worktree_path,
        branch=run.branch,
        head=head,
        sandbox=service.herdr.sandbox,
    )
    generation = result.get("generation") or result.get("anchor", {}).get("generation")
    if generation != anchor["generation"]:
        raise HerdrError("RESTORE_STALE_STOP")
    service.codex.read_session(run.codex_session_id, run.worktree_path)
    policy = getattr(service.herdr, "execution_policy", None)
    if policy:
        policy.verify_files(run.worktree_path)
    observed = empty_terminal(
        service.herdr, binding, label, run.worktree_path, run.codex_session_id
    )
    receipt = result.get("terminal_restart")
    write = (
        service.store.update_project_operation
        if project_operation
        else service.store.update_operation
    )
    marker = dict(generation=generation, stop_id=stop.id)
    if prepare:
        if binding["terminal_id"] != observed["terminal_id"] or not service.processes.inactive(
            result["process_proof"]
        ):
            raise HerdrError("RESTORE_ORIGINAL_STOP_CHANGED")
        previous = start.result.get("planned_restart")
        if previous and previous["generation"] == generation and previous != marker:
            raise HerdrError("RESTORE_STOP_CONFLICT")
        if previous != marker:
            write(
                start.model_copy(
                    update=dict(
                        updated_at=utc_now(), result=start.result | dict(planned_restart=marker)
                    )
                )
            )
        expected = dict(anchor=anchor, before=observed)
        if receipt is not None and receipt != expected:
            raise HerdrError("RESTORE_PREPARATION_CHANGED")
        receipt = expected
    else:
        if (
            not receipt
            or receipt["anchor"] != anchor
            or start.result.get("planned_restart") != marker
        ):
            raise HerdrError("RESTORE_PREPARATION_REQUIRED")
        before = receipt["before"]
        if receipt.get("after"):
            if receipt["after"] != observed or binding["terminal_id"] != observed["terminal_id"]:
                raise HerdrError("RESTORE_REGISTERED_TERMINAL_CHANGED")
            return receipt
        if before["machine_sha256"] != observed["machine_sha256"] or (
            before["terminal_id"] != binding["terminal_id"]
            or before["terminal_id"] == observed["terminal_id"]
        ):
            raise HerdrError("RESTORE_TERMINAL_UNVERIFIED")
        if before["boot_id"] == observed["boot_id"] and (
            before["server"] == observed["server"]
            or before["shell"] == observed["shell"]
            or process_exists(before["server"])
            or process_exists(before["shell"])
            or not service.processes.inactive(result["process_proof"])
        ):
            raise HerdrError("RESTORE_RESTART_UNVERIFIED")
        write(
            start.model_copy(
                update=dict(
                    updated_at=utc_now(),
                    result=start.result | dict(restored_terminal_id=observed["terminal_id"]),
                )
            )
        )
        receipt = receipt | dict(after=observed)
    write(
        stop.model_copy(
            update=dict(updated_at=utc_now(), result=result | dict(terminal_restart=receipt))
        )
    )
    return receipt


def process_proof_inactive(processes, run, start, stop):
    """Old kernel groups may have been reassigned after a verified boot change."""
    receipt = stop.result.get("terminal_restart")
    if receipt and receipt.get("after"):
        before, after = receipt["before"], receipt["after"]
        anchor = receipt["anchor"]
        if before["boot_id"] != after["boot_id"] and (
            anchor["run_id"] == run.id
            and anchor["stop_id"] == stop.id
            and anchor["generation"] == start.result.get("generation", start.id)
            and anchor["start_id"] == start.id
            and anchor["session"] == run.codex_session_id
            and live_binding(start)["terminal_id"] == after["terminal_id"]
            and machine_identity() == {k: after[k] for k in ("machine_sha256", "boot_id")}
        ):
            return True
    return processes.inactive(stop.result["process_proof"])


def verify_restored_destination(service, run, start, stop, read_head):
    receipt = stop.result.get("terminal_restart")
    marker = start.result.get("planned_restart")
    if marker and marker["generation"] == start.result.get("generation", start.id):
        if not receipt or marker["stop_id"] != stop.id:
            raise HerdrError("RESTORE_ORIGINAL_STOP_REQUIRED")
    if receipt is None:
        return
    if receipt["anchor"]["head"] != read_head():
        raise HerdrError("RESTORE_GIT_HEAD_CHANGED")
    binding = live_binding(start)
    target = empty_terminal(
        service.herdr,
        binding,
        start.result.get("label") or "hc-c-" + start.id,
        run.worktree_path,
        run.codex_session_id,
    )
    if receipt.get("after") != target or target["terminal_id"] != binding["terminal_id"]:
        raise HerdrError("RESTORE_REGISTERED_TERMINAL_CHANGED")
