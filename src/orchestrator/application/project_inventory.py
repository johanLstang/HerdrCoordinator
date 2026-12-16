"""Cross-check the owner, active runs, immutable bindings and external evidence."""

import asyncio
import json

from orchestrator.adapters import team_agent
from orchestrator.adapters.git import GitAdapter
from orchestrator.application.project_order import read_order, require
from orchestrator.application.project_review import checkout, member_for
from orchestrator.application.project_start import discover, private
from orchestrator.application.project_team import ROLES, RuntimeBinding
from orchestrator.application.registration import choices
from orchestrator.domain.worker_contracts import object_from_json


def bindings(team):
    """Check all saved identities before opening even the first transport."""
    team.host.owner.check()
    private(team.runtime, directory=True)
    records, errors = {}, {}
    seen = {}
    slots = team.slots.overview()
    for number, name in enumerate(ROLES):
        path = team.runtime / (name+".json")
        slot = slots[number-1] if number else None
        if not path.exists() and not path.is_symlink():
            if name in team.members or slot or (not number and any(slots)):
                errors[name] = "REGISTRATION_MISSING"
            continue
        try:
            private(path)
            raw = path.read_text()
            RuntimeBinding.model_validate_json(raw)
            row = object_from_json(raw)
            require(row["project_id"] == team.identity and row["role"] == name, "FOREIGN_RECORD")
            for key in ("session", "pid", "pane_id", "terminal_id"):
                value = row[key]
                if value is not None:
                    # Herdr can reuse numeric pane IDs across servers and restarts.
                    if key in {"pane_id", "terminal_id"}:
                        value = (row["server"], row["stamp"].split("/")[0], value)
                    other = seen.setdefault((key, value), name)
                    if other != name:
                        errors[other] = errors[name] = "DUPLICATE_"+key.upper()
            if slot and str(slot.session) != row["session"]:
                errors.setdefault(name, "SESSION_CHANGED")
            records[name] = row
        except Exception:
            errors[name] = "INVALID_BINDING"
    return records, errors


def verified_tip(host, co, item):
    """Only earlier tested task merges may have advanced a parked assignment."""
    tip = co.git.head(co.branch)
    if tip == item["base"]:
        return
    require(item.get("planned"), "EPIC_CHANGED")
    merges = {}
    for card in host.queue.cards(item["planned"]["revision"]).values():
        prior = host.queue.work(card["remote"])
        if prior and prior["phase"] in {"TASK_DONE", "DONE"} and prior.get("merge"):
            require(prior["order"]["epic"] == co.order.epic and
                    prior["merge"] == prior.get("merge_tested"), "UNVERIFIED_MERGE")
            merges[prior["merge"]] = prior
    while tip != item["base"]:
        prior = merges.pop(tip, None)
        require(prior and co.git.parents(tip) == (prior["base"], prior["commit"]),
                "EPIC_CHANGED")
        tip = prior["base"]


def local(host, item, slot):
    co = checkout(host, item)
    g = co.git
    require(item["order"]["project"] == host.team.identity and item["slot"] == slot.number
            and item["worker"] == ROLES[slot.number] and item["branch"] == co.task_branch
            and item["path"] == str(co.path), "WORK_SCOPE_CHANGED")
    member_for(host, item)
    with co.lock():
        require(g.inspect(host.root, co.target, clean=True) == item["target_sha"]
                and not g.in_progress(host.root), "TARGET_CHANGED")
        require(g.owner(co.branch) == co.order.project
                and g.inspect(co.epic, co.branch, clean=True) == g.head(co.branch)
                and g.contains_commit(co.branch, item["base"])
                and not g.in_progress(co.epic), "EPIC_CHANGED")
        if item["phase"] in {"PAUSED", "NEEDS_INPUT", "ANSWERED", "RESUMING"}:
            verified_tip(host, co, item)
        else:
            require(item.get("merge", item.get("isolated_head", item["base"]))
                    == g.head(co.branch), "EPIC_CHANGED")
        co.guard(item)
        changes = g.working_changes(co.path)
        if changes:
            require(item["phase"] in {"PAUSED", "NEEDS_INPUT", "ANSWERED", "RESUMING"},
                    "UNEXPECTED_CHANGES")
            co.snapshot(item)
        else:
            co.verify_scope(item, [])
    return co, len(changes)


def active_work(host):
    queue = host.queue
    slots = {str(s.run): s for s in host.team.slots.overview() if s and s.run}
    work = {run: json.loads(raw) for run, raw in queue.db.execute(
        "SELECT run,state FROM work WHERE json_extract(state,'$.phase') NOT IN ('TASK_DONE','DONE')"
    )}
    held = {r for r, in queue.db.execute("SELECT run FROM reservations WHERE ended IS NULL")}
    require(slots.keys() == work.keys() and held == {
        r for r, w in work.items() if isinstance(w["scope"], dict)}, "ORPHAN_RESERVATION")
    require(all(str(slots[r].task) == w["task"] and w["run"] == r for r, w in work.items()),
            "ASSIGNMENT_CHANGED")
    return [(slots[r], w) for r, w in work.items()]


async def inspect(host, board):
    host.owner.check()
    require(discover(host.project.directory) == host.project, "PROJECT_CHANGED")
    reg = host.project.registration
    user, grants = await choices(board)
    require(reg.user_id == user and reg.teamplayer_project_id in grants, "BOARD_CHANGED")
    git = GitAdapter(host.root)
    drivers = git.run("config", "--get-regexp", r"^filter\..*\.(process|clean|smudge)$",
                      missing=True)
    require(not drivers, "EXTERNAL_FILTER")
    require(git.head(reg.target_branch), "TARGET_CHANGED")
    records, errors = bindings(host.team)
    findings = []
    for role in ROLES:
        try:
            channel, record, conn = host.team.members[role]
            require(role not in errors and record == records[role]
                    and record["session"] == conn.session, "SESSION_CHANGED")
            team_agent.verify(host.herdr, host.team.policy, record, channel)
        except Exception:
            findings.append(dict(resource=role, reason=errors.get(role, "SESSION_UNVERIFIED"),
                                 next="Kontrollera originalsession, panel och process före start."))
    runs = []
    for slot, item in active_work(host):
        step = "Kontrollera branch, lokala filer, HEAD och reservation. Bevara arbetskopian."
        try:
            co, count = local(host, item, slot)
            step = "Läs om tilldelning, beroenden, kortversion och status i TeamPlayer."
            epic, task = await read_order(board, host.project.registration, co.order, host.queue,
                                          co.git, claimed=True)
            require(epic["status"] == "InProgress", "INACTIVE_EPIC")
            runs.append(dict(task=task["taskId"], worker=ROLES[slot.number],
                             phase=item["phase"], changes=count))
        except Exception:
            findings.append(dict(resource=ROLES[slot.number], task=str(slot.task),
                                 reason="RUN_UNVERIFIED", next=step))
    return dict(status="ATTENTION" if findings else "VERIFIED", findings=findings, runs=runs)


def audit(host):
    from orchestrator.application.project_delivery import operator_connection

    async def read():
        async with operator_connection() as board:
            return await inspect(host, board)

    try:
        return asyncio.run(read())
    except Exception:
        return dict(status="ATTENTION", findings=[dict(resource="project",
                    next="Verifiera projektlås, Git-filter, journal, platser och boardåtkomst.")])
