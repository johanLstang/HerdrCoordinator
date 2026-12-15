"""Classify durable registrations without consuming or modifying journal entries."""


def passive_registration(kind, result, error_code):
    if error_code or any(result.get(key) for key in (
        "requires_reconciliation", "provider_pending", "failure",
    )):
        return False
    if kind == "task_schedule" and result.get("phase") == "WAITING_INPUT":
        # The reason belongs to the parked blocker. Recovery checks the slot separately.
        return True
    if result.get("reason"):
        return False
    return (
        kind == "epic_schedule" and bool(result.get("scheduler_id"))
        or kind == "epic_claim" and result.get("stage") == "REGISTERED"
        or kind == "task_schedule"
        and result.get("phase") in ("OBSERVING", "AWAITING_REVIEW", "DONE")
    )
