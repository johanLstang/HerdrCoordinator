"""Resume a saved attempt. Never infer that a missing remote reply means absence."""

import asyncio
import hashlib
import os

from orchestrator.adapters import team_agent
from orchestrator.application.project_delivery import Delivery
from orchestrator.application.project_guard import check_scope
from orchestrator.application.project_inventory import audit
from orchestrator.application.project_order import claim, read_order, require
from orchestrator.application.project_review import checkout, fresh_task, member_for

UNCERTAIN = {"DISPATCHING", "STARTING", "WORKING"}
PENDING = UNCERTAIN | {"CLAIMING", "CLAIMED", "COMMITTING"}


async def settle_claim(host, co, item):
    from orchestrator.application.project_delivery import operator_connection

    reg = host.project.registration
    async with operator_connection(writable=True) as board:
        remote = await board.read("get_task", dict(
            projectId=str(reg.teamplayer_project_id), taskId=item["task"]))
        if remote["status"] == "Pending":
            await claim(board, reg, co.order, host.queue, co.git)
        else:
            require(item.get("claim_version") == co.order.version, "CLAIM_NOT_PROVEN")
        epic, _ = await read_order(board, reg, co.order, host.queue, co.git, claimed=True)
        require(epic["status"] == "InProgress", "EPIC_NOT_ACTIVE")
    item.update(phase="CLAIMED", claim_version=co.order.version)
    host.queue.save_work(item)


def park(host, item, member):
    session = item["session"]
    thread = member[0].call("thread/read", dict(threadId=session, includeTurns=True))["thread"]
    require(thread["id"] == session and thread["status"]["type"] == "idle", "THREAD_BUSY")
    matching = [turn for turn in thread["turns"] if any(
        msg["type"] == "userMessage" and any(part.get("type") == "text"
        and hashlib.sha256(part["text"].encode()).hexdigest() == item.get("instruction_digest")
        for part in msg["content"]) for msg in turn["items"])]
    require(len(matching) == 1 and matching[0]["id"] == item.get("turn", matching[0]["id"])
            and matching[0]["status"] in {"completed", "interrupted", "failed"}
            and item.get("ack", matching[0]["id"]) == matching[0]["id"],
            "START_UNCERTAIN")
    item.update(phase="PAUSED", turn=matching[0]["id"], interrupted=True)
    host.queue.save_work(item)


def recover(host, item):
    if item["phase"] not in PENDING:
        return
    host.owner.check()
    require(not host.stop.is_set() and host.queue.work(item["task"]) == item,
            "ASSIGNMENT_CHANGED")
    co = checkout(host, item)
    member = member_for(host, item)
    team_agent.verify(host.herdr, host.team.policy, member[1], member[0])
    require(host.team.confirm_inactive(host.team.slots.get(item["slot"])), "WORKER_BUSY")
    require(str(host.project.registration.project_id) == co.order.project
            and co.git.head(co.target) == item["target_sha"]
            and item["branch"] == co.task_branch and item["path"] == str(co.path),
            "WORK_SCOPE_CHANGED")
    if item["phase"] == "CLAIMING":
        with co.lock():
            require(co.check_base() == item["target_sha"], "BASE_CHANGED")
            if isinstance(item.get("scope"), dict):
                check_scope(co, item)
        asyncio.run(settle_claim(host, co, item))
    card = asyncio.run(fresh_task(host, co))
    if item["phase"] == "CLAIMED":
        require(item.get("pending_start") is True, "START_UNCERTAIN")
        if not co.git.head(co.task_branch) and not os.path.lexists(co.path):
            co.create(item)
        co.guard(item, clean=True)
        require(audit(host)["status"] == "VERIFIED", "CHECK_INVENTORY")
        if item.get("planned", {}).get("kind") != "analysis":
            Delivery(host).work(co, item, card)
    elif item["phase"] == "COMMITTING":
        with co.lock():
            co.complete_commit(item)
    else:
        with co.lock():
            co.guard(item)
            if co.git.working_changes(co.path):
                co.snapshot(item)
            else:
                co.verify_scope(item, [])
        park(host, item, member)
