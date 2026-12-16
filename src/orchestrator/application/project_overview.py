"""Read-only status for the current host and its approved project scope."""

import asyncio
from datetime import UTC, datetime
from functools import partial

from orchestrator.adapters import team_agent
from orchestrator.adapters.git import GitAdapter
from orchestrator.application.conversation import safe
from orchestrator.application.plan_analysis import validate_proof
from orchestrator.application.plan_cards import EPIC
from orchestrator.application.project_order import require
from orchestrator.application.project_start import discover
from orchestrator.application.project_team import ROLES

FINISHED = {"TASK_DONE", "DONE"}


def journal(host):
    queue = host.queue
    with queue.transaction(read_only=True):
        plan = queue.current_plan()
        revision = plan["revision"] if plan else None
        cards = queue.cards(revision) if plan else {}
        epic = cards.get(EPIC, {}).get("remote")
        tasks = {k: v["remote"] for k, v in cards.items() if k != EPIC and v["remote"]}
        slots = host.team.slots.overview()
        if plan:
            require(plan["project"] == host.team.identity, "WRONG_PROJECT")
        for slot in slots:
            if slot and slot.run and str(slot.task) not in tasks.values():
                item = queue.work(slot.task)
                require(item and not item.get("planned") and (not epic or
                        item["order"]["epic"] == epic), "UNRELATED_RUN")
                epic = item["order"]["epic"]
                tasks[str(slot.task)] = str(slot.task)
        work = {}
        for key, task in tasks.items():
            w = queue.work(task)
            if w:
                require(w["task"] == task and w["order"]["project"] == host.team.identity
                        and w["order"]["epic"] == epic and w["worker"] in ROLES[1:]
                        and w.get("planned", {}).get("revision", revision) == revision,
                        "UNRELATED_RUN")
                work[key] = w
        waiting = queue.waiting(revision) if revision else {}
        known = set(tasks.values())
        for task, row in waiting.items():
            require(task in known and (not row.get("owner") or row["owner"] in known),
                    "FOREIGN_WAIT")
            safe(str(row))
        return plan, epic, tasks, work, waiting, slots


def runtime(host, name, slot, work):
    channel, record, connection = host.team.members[name]
    require(record["project_id"] == host.team.identity and record["role"] == name
            and record["server"] == host.panel["session"]
            and record["workspace_id"] == host.panel["workspace_id"]
            and record["session"] == connection.session == str(slot.session), "FOREIGN_SESSION")
    if slot.run:
        w = next(w for w in work.values() if w["task"] == str(slot.task))
        require(w["run"] == str(slot.run) and w["revision"] == slot.revision
                and w["session"] == record["session"] and w["worker"] == name, "STALE_BINDING")
    if host.team.authority.idle(connection):
        team_agent.verify(host.herdr, host.team.policy, record, channel)
    else:
        # Never consume a turn notification on a socket owned by the Worker transport.
        team_agent.verify_process(host.herdr, host.team.policy, record)
    return dict(worker=name, status="Assigned" if slot.run else "Idle",
                task=str(slot.task) if slot.run else None)


def board_view(snapshot, reg, epic, tasks, work):
    if not epic:
        return dict(epic=None, tasks={})
    result = {}
    for key, task in tasks.items():
        card = snapshot["tasks"][task]
        require(card["epicId"] == epic and card["executionOwnerKind"] == "User"
                and card["responsibleUserId"] == str(reg.user_id), "TASK_CHANGED")
        item = work.get(key)
        if item and item.get("planned"):
            require(card["acceptanceCriteria"] == item["planned"]["criteria"],
                    "CRITERIA_CHANGED")
        result[task] = dict(status=card["status"], version=card["version"])
    return dict(epic=snapshot["epics"][epic]["status"], tasks=result)


def git_view(host, epic, work):
    git = GitAdapter(host.root)
    target = host.project.registration.target_branch
    head = git.head(target)
    require(head, "TARGET_MISSING")
    branch = "feature/epic-"+epic if epic else None
    tip = git.head(branch) if branch else None
    proofs = {}
    for key, w in work.items():
        if w["phase"] not in FINISHED:
            continue
        if w.get("analysis"):
            validate_proof(w, git)
        else:
            review = w["reviews"][w["receipt"]["id"]]
            require(review["commit"] == w["commit"] == git.head(w["branch"])
                    and review["base"] == w["base"] and review["decision"] == "APPROVED"
                    and review["reviewer"] != w["session"] and review["task"] == w["task"]
                    and w["merge_tested"] == w["merge"]
                    and git.parents(w["merge"]) == (w["base"], w["commit"])
                    and git.contains_commit(branch, w["merge"]), "STALE_PROOF")
            if w["phase"] == "DONE":
                require(w["delivery_tested"] == w["delivery"]
                        and git.contains_commit(target, w["delivery"]), "STALE_DELIVERY")
        proofs[key] = len(w.get("planned", {}).get("criteria", []))
    return dict(target=head, epic=tip, verified=proofs)


def overview(host, board_scope):
    host.owner.check()
    reg = host.project.registration
    require(discover(host.project.directory) == host.project
            and host.team.identity == str(reg.project_id), "WRONG_PROJECT")
    _, record, conn = host.team.members["Coordinator"]
    require(record["session"] == conn.session and record["project_id"] == host.team.identity
            and record["server"] == host.panel["session"]
            and record["workspace_id"] == host.panel["workspace_id"], "FOREIGN_CONVERSATION")
    sources = {}

    def observe(name, read):
        identity = (host.team.identity, conn.session, name)
        try:
            result = read()
        except Exception:
            sources[name] = dict(current=False, last_ok=host.observed.get(identity))
            return None
        host.observed[identity] = datetime.now(UTC).isoformat()
        sources[name] = dict(current=True, last_ok=host.observed[identity])
        return result

    data = observe("journal", lambda: journal(host))
    if not data:
        return dict(sources=sources, next="Kontrollera projektjournalen före fortsatt arbete.")
    plan, epic, tasks, work, waiting, slots = data
    board = observe("TeamPlayer", lambda: board_view(
        asyncio.run(board_scope(reg)), reg, epic, tasks, work))
    git = observe("Git", lambda: git_view(host, epic, work))
    workers = []
    for name, slot in zip(ROLES[1:], slots, strict=True):
        workers.append(observe("Herdr/"+name, partial(runtime, host, name, slot, work))
                       or dict(worker=name, status="Unknown"))
    progress, questions, effects = {}, [], []
    for key, task in tasks.items():
        w = work.get(key)
        row = progress[key] = dict(id=task, verified=None)
        if not w:
            continue
        row.update(phase=w["phase"], worker=w["worker"], updated_at=w.get("updated_at"))
        if w["phase"] in {"NEEDS_INPUT", "BLOCKED"}:
            from orchestrator.application.project_input import open_question

            details = open_question(w) if w.get("questions") and w["phase"] == "NEEDS_INPUT" else {}
            questions.append(dict(task=task, worker=w["worker"], status=w["phase"], **details))
        if (w["phase"] in {"CLAIMING", "DISPATCHING", "COMMITTING"}
                or ("merge_operation" in w and w["phase"] not in FINISHED)
                or ("delivery_operation" in w and w["phase"] != "DONE")
                or ("sync" in w and w["base"] != w["sync"]["source"])):
            effects.append(task)
        row["criteria"] = len(w.get("planned", {}).get("criteria", []))
        if git and board:
            card = board["tasks"][task]
            if card["status"] == "Done" and card["version"] == w["order"]["version"]+2:
                row["verified"] = git["verified"].get(key)
                if row["verified"] is not None:
                    for field in ("commit", "merge", "delivery"):
                        if field in w:
                            row[field] = w[field]
                    if "analysis_review" in w:
                        row["analysis_review"] = dict(decision="APPROVED")
    if not all(s["current"] for s in sources.values()):
        action = "Kontrollera inaktuella källor."
    elif effects:
        action = "Stäm av påbörjade operationer."
    elif questions:
        action = "Besvara öppna frågor eller kontrollera hinder."
    elif any(w["phase"] == "PAUSED" for w in work.values()):
        action = "Kontrollera planen och återuppta pausade uppdrag."
    elif any(s["status"] == "Assigned" for s in workers):
        action = "Invänta granskning och frisläppning." if waiting else "Följ aktiva uppdrag."
    elif not plan or any(w["phase"] == "DONE" for w in work.values()):
        action = "Planera nästa uppdrag."
    elif plan["missing"]:
        action = "Förtydliga planen."
    else:
        action = "Kontrollera planen och kör aktuell revision."
    upcoming, schedule = [], None
    if plan:
        from orchestrator.application.project_control import ordered
        from orchestrator.domain.project_plan import Outline
        from orchestrator.domain.worker_contracts import canonical_json

        schedule = host.queue.schedule(plan["revision"])
        outline = Outline.model_validate_json(canonical_json(plan["outline"]))
        for task in ordered(outline.tasks, schedule):
            spec = task.model_dump()
            key = spec["key"]
            if key not in work:
                upcoming.append(dict(key=key, worker=spec["worker"], task=tasks.get(key),
                                     waiting=tasks.get(key) in waiting))
    summary = dict(revision=plan["revision"], approved=bool(plan["decision"])) if plan else None
    return dict(plan=summary, epic=epic, progress=progress, workers=workers, waiting=waiting,
                questions=questions, effects=effects, sources=sources, board=board, git=git,
                next=action, upcoming=upcoming, schedule=schedule)
