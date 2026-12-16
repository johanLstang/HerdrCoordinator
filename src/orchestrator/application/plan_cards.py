"""Reconcile a decided revision. Never identify a card by its title alone."""

from uuid import UUID, uuid5

from orchestrator.adapters.git import GitAdapter
from orchestrator.application.conversation import digest
from orchestrator.application.project_order import require
from orchestrator.application.project_start import discover
from orchestrator.application.registration import choices, operator_connection
from orchestrator.domain.project_plan import Outline
from orchestrator.domain.worker_contracts import canonical_json

EPIC = "@epic"


def validate_decision(plan, reg):
    d = plan["decision"]
    require(d and not plan["missing"] and d["revision"] == plan["revision"]
            and d["project"] == plan["project"] == str(reg.project_id)
            and plan["target"] == reg.target_branch and d["user"] == str(reg.user_id)
            and d["digest"] == digest(plan["outline"]), "DECISION_REQUIRED")
    return Outline.model_validate_json(canonical_json(plan["outline"]))


async def snapshot(board, reg):
    user, grants = await choices(board)
    require(user == reg.user_id and reg.teamplayer_project_id in grants, "BOARD_CHANGED")
    pid = str(reg.teamplayer_project_id)
    rows = await board.read("list_epics", dict(projectId=pid, includeArchived=True))
    tasks = await board.read("list_tasks", dict(projectId=pid))
    require(tasks["projectId"] == pid and all(r["projectId"] == pid for r in rows)
            and all(r["projectId"] == pid for r in tasks["tasks"]), "WRONG_BOARD")
    return rows, tasks["tasks"]


def match(rows, field, explicit, recorded, marker, title):
    known = explicit or recorded
    marked = [r for r in rows if marker in (r["description"] or "")]
    matches = [r for r in rows if r[field] == known] if known else marked
    require(len(marked) <= 1 and len(matches) <= 1, "DUPLICATE_MARKER")
    if matches:
        row = matches[0]
        require(row["isArchived"] is False and row["status"] == "Pending"
                and row["name"] == title and row["version"] > 0, "CARD_CHANGED")
        return row
    require(not known, "CARD_MISSING")
    conflicts = [str(UUID(r[field])) for r in rows if r["isArchived"] is False
                 and r["name"].strip().casefold() == title.strip().casefold()]
    require(not conflicts, "CHOOSE_CARD "+",".join(conflicts))
    return None


def request(reg, outline, spec, marker, cards):
    common = dict(projectId=str(reg.teamplayer_project_id), name=spec.title)
    prefix = f"Projekt {reg.project_id} · {marker}\n"
    if spec is outline:
        return dict(**common, description=prefix+outline.goal, status="Pending")
    optional = [r.name for r in spec.resources if r.access == "extend"]
    extra = "\nValfritt efter reservation: "+", ".join(optional) if optional else ""
    return dict(request=dict(
        **common, description=(prefix+spec.result+"\nOmråde: "+", ".join(spec.files)+extra
                               +"\nVerifiering: "+spec.verification),
        epicId=cards[EPIC]["remote"], priority=spec.priority, taskType="Task",
        acceptanceCriteria=list(spec.acceptance), executionOwnerKind="User",
        responsibleUserId=str(reg.user_id), validationOwnerKind="User",
        validationUserId=str(reg.user_id),
        dependsOnTaskIds=[cards[key]["remote"] for key in spec.depends_on]))


def verify_task(row, expected, spec):
    require(all(row.get(k) == expected[k] for k in (
        "projectId", "epicId", "name", "taskType", "acceptanceCriteria",
        "executionOwnerKind", "responsibleUserId"))
        and row["priority"] == {"Low": 0, "Medium": 1, "High": 2}[spec.priority]
        and sorted(row["dependencyTaskIds"]) == sorted(expected["dependsOnTaskIds"]),
        "CARD_CONTRACT_CHANGED")


def check_members(tasks, remote, plan, specs, refs, saved, reg):
    revision = plan["revision"]
    candidates = [t for t in tasks if t["epicId"] == remote]
    members = {t["taskId"] for t in tasks if t["epicId"] == remote
               and t["isArchived"] is False}
    planned = {r["remote"] for r in saved.values()} | set(refs.values())
    for k, s in specs.items():
        if k == EPIC:
            continue
        marker_k = f"Plan {revision} / {uuid5(UUID(revision), k)}"
        prior = saved.get(k, {})
        found = match(candidates, "taskId", refs[k], prior.get("remote"),
                      marker_k, s.title)
        if found:
            planned.add(found["taskId"])
            require(found["executionOwnerKind"] == "User"
                    and found["responsibleUserId"] == str(reg.user_id),
                    "TASK_NOT_OWNED")
            expected = (plan["board"]["tasks"].get(refs[k]) if refs[k] else prior)
            require(expected and (not expected["version"]
                    or expected["version"] == found["version"]), "VERSION_CONFLICT")
    require(members <= planned, "UNPLANNED_TASKS")
    return members


async def reconcile(host, board):
    queue, reg = host.queue, host.project.registration
    plan = queue.current_plan()
    outline = validate_decision(plan, reg)
    revision = plan["revision"]
    specs = {EPIC: outline, **{s.key: s for s in outline.tasks}}
    refs = {EPIC: outline.existing_epic, **{s.key: s.existing_task for s in outline.tasks}}
    titles = [s.title.strip().casefold() for s in outline.tasks]
    require(all(refs[k] or titles.count(s.title.strip().casefold()) == 1
                for k, s in specs.items() if k != EPIC), "AMBIGUOUS_TITLE")
    pinned = [v for v in refs.values() if v]
    require(len(set(pinned)) == len(pinned) and (outline.existing_epic or not pinned),
            "AMBIGUOUS_REFERENCE")
    # Restart at the first item after each write. This verifies every predecessor,
    # including changes made between calls and results lost in transit.
    response = {}
    while True:
        host.owner.check()
        require(queue.current_plan() == plan and discover(host.root).registration == reg
                and GitAdapter(host.root).inspect(host.root, reg.target_branch, clean=True)
                == plan["sha"], "CONTEXT_CHANGED")
        epics, tasks = await snapshot(board, reg)
        saved = queue.cards(revision)
        cards = {}
        attached = None
        for key, spec in specs.items():
            epic = key == EPIC
            field = "id" if epic else "taskId"
            rows = epics if epic else [t for t in tasks if t["epicId"] == cards[EPIC]["remote"]]
            op = str(uuid5(UUID(revision), key))
            marker = f"Plan {revision} / {op}"
            args = request(reg, outline, spec, marker, cards)
            fingerprint = digest(dict(args=args, ref=refs[key]))
            old = saved.get(key, {})
            if old:
                require(old["operation"] == op and old["fingerprint"] == fingerprint,
                        "INTENT_CHANGED")
            row = match(rows, field, refs[key], old.get("remote"), marker, spec.title)
            if refs[key]:
                prior = plan["board"]["epics" if epic else "tasks"].get(refs[key])
                require(prior and (old.get("version") or prior["version"] == row["version"]),
                        "VERSION_CONFLICT")
            if not old:
                require(refs[key] or row is None, "UNKNOWN_CREATION")
                with queue.transaction() as db:
                    db.execute("INSERT INTO plan_cards(revision,item,operation,fingerprint) "
                               "VALUES (?,?,?,?)", (revision, key, op, fingerprint))
            if row is None:
                require(key not in response, "AWAITING_READBACK")
                host.owner.check()
                result = await board.create_plan_card("create_epic" if epic else "create_task",
                                                      dict(args, idempotencyKey=op))
                response[key] = str(UUID(result[field]))
                break
            remote = str(UUID(row[field]))
            require(remote == response.get(key, remote), "UUID_MISMATCH")
            if old.get("version") and row["version"] != old["version"]:
                # TeamPlayer increments the parent once per linked card. Advance the
                # stored version only together with the verified child receipt.
                require(epic and row["version"] == old["version"] + 1, "VERSION_CONFLICT")
                pending = [k for k, r in saved.items() if not r["remote"] and not refs[k]]
                require(len(pending) == 1, "VERSION_CONFLICT")
                attached = pending[0]
                token = f"Plan {revision} / {saved[attached]['operation']}"
                require(any(t["epicId"] == remote and token in (t["description"] or "")
                            for t in tasks), "VERSION_CONFLICT")
            if not epic:
                detail = await board.read("get_task", dict(
                    projectId=str(reg.teamplayer_project_id), taskId=remote))
                require(detail == row, "VERSION_CONFLICT")
                verify_task(detail, args["request"], spec)
            description = row["description"]
            if refs[key]:
                require(str(reg.project_id) in description
                        and (outline.goal if epic else spec.result) in description,
                        "SCOPE_MISMATCH")
            else:
                require(description == (args if epic else args["request"])["description"],
                        "DESCRIPTION_CHANGED")
            if not old.get("remote"):
                with queue.transaction() as db:
                    if attached == key:
                        db.execute("UPDATE plan_cards SET version=? WHERE revision=? AND item=?",
                                   (cards[EPIC]["version"], revision, EPIC))
                    db.execute("UPDATE plan_cards SET remote=?,version=? "
                               "WHERE operation=? AND remote IS NULL", (remote, row["version"], op))
            cards[key] = dict(remote=remote, version=row["version"])
            if epic:
                members = check_members(tasks, remote, plan, specs, refs, saved, reg)
        else:
            require(members == {r["remote"] for k, r in cards.items() if k != EPIC},
                    "UNPLANNED_TASKS")
            return cards


async def register_cards(host):
    async with operator_connection(writable=True) as board:
        return await reconcile(host, board)
