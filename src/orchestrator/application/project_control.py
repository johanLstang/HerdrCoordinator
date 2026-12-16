"""Panel-only decisions. Reordering cannot change a task, owner or reservation."""

import json
import os
from uuid import UUID

from orchestrator.adapters.project_memory import MEMORY
from orchestrator.application.git_guide import save
from orchestrator.application.plan_cards import validate_decision
from orchestrator.application.project_order import require
from orchestrator.application.project_review import checkout, member_for
from orchestrator.application.project_start import discover, private


def export(host):
    host.owner.check()
    require(discover(host.project.directory) == host.project, "WRONG_PROJECT")
    path = host.root / MEMORY / "decisions" / "journal.json"
    private(path.parent.parent, directory=True)
    private(path.parent, directory=True)
    rows = host.queue.history()
    document = dict(project=host.team.identity, decisions=rows)
    if os.path.lexists(path):
        private(path)
        old = json.loads(path.read_text())
        require(old["project"] == host.team.identity and set(old) == set(document)
                and old["decisions"] == rows[:len(old["decisions"])], "UNEXPECTED_LOG")
        if old == document:
            return len(rows)
    save(path, document, indent=2)
    return len(rows)


def ordered(tasks, schedule):
    ranks = {k: i for i, k in enumerate(schedule["order"])}
    priority = {"High": 0, "Medium": 1, "Low": 2}
    return sorted(tasks, key=lambda spec: (ranks.get(spec.key, len(ranks)),
                                           priority[spec.priority]))


def control(host, action, body):
    host.owner.check()
    if action == "beslutslogg":
        return dict(decisions=export(host))
    args = body.split()
    require(len(args) >= 3, "REVISION_GENERATION_AND_TASK_REQUIRED")
    rev, generation, *keys = args
    queue = host.queue
    with queue.transaction():
        plan = queue.current_plan()
        require(plan and plan["revision"] == rev and not host.stop.is_set(), "STALE_PLAN")
        outline = validate_decision(plan, host.project.registration)
        schedule = queue.schedule(rev)
        require(str(schedule["generation"]) == generation, "STALE_SCHEDULE")
        cards = queue.cards(rev)
        require(all(t.key in cards and cards[t.key]["remote"] for t in outline.tasks),
                "PLAN_NOT_REGISTERED")
        if action == "omplanera":
            pending = {t.key: t for t in outline.tasks
                       if not queue.work(cards[t.key]["remote"])}
            require(len(keys) == len(pending) and set(keys) == set(pending)
                    and all(not (set(pending[k].depends_on) & set(keys[i:]))
                            for i, k in enumerate(keys)), "INVALID_PENDING_ORDER")
            if schedule["order"] != keys:
                schedule = dict(generation=int(generation)+1, order=keys)
                queue.decide(rev, "REORDER", plan["decision"]["user"], schedule)
            return schedule
        require(len(keys) == 1, "ONE_TASK_REQUIRED")
        task = str(UUID(keys[0]))
        item = queue.work(task)
        require(item and item["planned"]["revision"] == rev and isinstance(item["scope"], dict)
                and item["planned"]["kind"] != "analysis"
                and any(cards[t.key]["remote"] == task for t in outline.tasks),
                "STALE_ASSIGNMENT")
        member_for(host, item)
        co = checkout(host, item)
        co.guard(item)
        co.verify_scope(item, [])
        if action == "pausa":
            require(item["phase"] in {"WORKING", "PAUSED"} and not item.get("commit"),
                    "NOT_PAUSABLE")
            item.update(phase="PAUSED")
        else:
            require(action == "återuppta" and item["phase"] in {"PAUSED", "RESUMING"}
                    and host.team.confirm_inactive(host.team.slots.get(item["slot"])),
                    "NOT_PARKED")
            item.update(phase="RESUMING", generation=int(generation))
        queue.save_work(item)
        return dict(task=task, phase=item["phase"], generation=int(generation))
