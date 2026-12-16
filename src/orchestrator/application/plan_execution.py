"""Run one approved plan in dependency order. Only the host advances the board."""

import asyncio
import re

from orchestrator.adapters.git import GitAdapter
from orchestrator.adapters.pilot_pr import PullRequest
from orchestrator.application.conversation import digest
from orchestrator.application.plan_analysis import (
    analyze,
    finish_analysis,
    read_sources,
    validate_proof,
)
from orchestrator.application.plan_cards import EPIC, validate_decision
from orchestrator.application.project_checkout import Checkout
from orchestrator.application.project_delivery import Delivery
from orchestrator.application.project_integration import Integration
from orchestrator.application.project_order import Order, require
from orchestrator.application.project_review import checkout, collect


def repository(host):
    git = GitAdapter(host.root)
    if "origin" not in git.run("remote").splitlines():
        return None
    names = set()
    for flags in ((), ("--push",)):
        urls = git.run("remote", "get-url", *flags, "--all", "origin").splitlines()
        require(len(urls) == 1, "REMOTE_REQUIRED")
        match = re.fullmatch(r"(?:https://github.com/|git@github.com:)"
                             r"([a-zA-Z0-9_-]+/[a-zA-Z0-9_.-]+)", urls[0])
        names.add(match[1].removesuffix(".git") if match else None)
    require(len(names) == 1, "REMOTE_CHANGED")
    return names.pop()


def scheduled(queue, outline, cards):
    # Completed work follows integration order, then unfinished reservations.
    # Older completions predate the journal and used reservation order.
    by_id = {cards[t.key]["remote"]: t for t in outline.tasks}
    require(len(by_id) == len(outline.tasks), "DUPLICATE_TASK")
    seen = set()
    rows = queue.db.execute("""
        SELECT w.task FROM work w LEFT JOIN decisions d ON d.task=w.task AND d.kind='TASK_DONE'
        ORDER BY CASE WHEN json_extract(w.state,'$.phase') IN ('DONE','TASK_DONE') THEN 0
                      ELSE 1 END, d.seq, w.rowid""").fetchall()
    for task, in rows:
        if task in by_id:
            spec = by_id[task]
            require(set(spec.depends_on) <= seen, "INVALID_DEPENDENCY_ORDER")
            seen.add(spec.key)
            yield spec, task


def evidence(host, git, item, rows):
    plan = host.queue.current_plan()
    outline = validate_decision(plan, host.project.registration)
    cards = host.queue.cards(plan["revision"])
    epic = cards[EPIC]["remote"]
    require(epic == item["order"]["epic"], "WRONG_EPIC")
    bundle, expected, base = [], set(), plan["sha"]
    for spec, task in scheduled(host.queue, outline, cards):
        card = cards[spec.key]
        expected.add(task)
        found = [r for r in rows if r["taskId"] == task]
        require(len(found) == 1, "TASK_MISSING")
        row = found[0]
        work = host.queue.work(task)
        require(work and work["phase"] in {"TASK_DONE", "DONE"}
                and work["planned"]["revision"] == plan["revision"]
                and work["planned"]["kind"] == spec.kind and work["worker"] == spec.worker
                and work["order"]["files"] == list(spec.files) and work["base"] == base
                and work["order"]["epic"] == row["epicId"] == epic
                and row["projectId"] == str(host.project.registration.teamplayer_project_id)
                and row["executionOwnerKind"] == "User" and row["isArchived"] is False
                and row["responsibleUserId"] == plan["decision"]["user"]
                and row["status"] == "Done" and row["version"] == card["version"]+2
                and row["acceptanceCriteria"] == list(spec.acceptance)
                and sorted(row["dependencyTaskIds"]) ==
                sorted(cards[k]["remote"] for k in spec.depends_on), "PLAN_TASK_UNVERIFIED")
        proof = dict(task=task, kind=spec.kind, criteria=spec.acceptance, goal=spec.result)
        if spec.kind == "analysis":
            require(validate_proof(work, git) == base and work["analysis"]["files_digest"]
                    == digest(read_sources(checkout(host, work), base, spec.files)),
                    "STALE_ANALYSIS")
            proof.update(report=work["analysis"], review=work["analysis_review"])
        else:
            review = work["reviews"][work["receipt"]["id"]]
            require(review["decision"] == "APPROVED" and review["task"] == task
                    and review["commit"] == work["commit"] and review["base"] == base
                    and review["reviewer"] != work["session"]
                    and work["merge_tested"] == work["merge"]
                    and git.parents(work["merge"]) == (base, work["commit"]),
                    "TASK_INTEGRATION_UNVERIFIED")
            base = work["merge"]
            proof.update(commit=work["commit"], merge=base, review=review["note"])
        bundle.append(proof)
    require(base == item["merge"] and len(expected) == len(outline.tasks), "PLAN_CHAIN_CHANGED")
    return expected, bundle


def references(co, spec, previous):
    # Include earlier outputs and explicitly named tracked sources as bounded read-only data.
    text = " ".join((spec.result, spec.verification, *spec.acceptance))
    paths = co.git.run("ls-tree", "-r", "--name-only", "-z", co.order.base).split("\0")
    selected = [p for p in paths if p and p not in spec.files and
                (p in previous or (re.fullmatch(r"[a-zA-Z0-9_-][a-zA-Z0-9_/.-]*", p)
                 and "." in p and not any(k.startswith(".") for k in p.split("/"))
                 and re.search(r"(?<![\w/.-])"+re.escape(p)+r"(?![\w/-])", text)))]
    read_sources(co, co.order.base, selected)
    return selected


def integrate(host, task, repo):
    for _ in range(8):
        item = host.queue.work(task)
        require(not host.stop.is_set(), "STOPPING")
        if item["phase"] == "COMMITTED":
            collect(host, task)
        elif item["phase"] == "REPORTED":
            require(host.step(host.stop), "REVIEW_EVENT_MISSING")
        elif item["phase"] == "APPROVED":
            return Integration(host, task, repo).integrate_task()
        elif item["phase"] in {"TASK_DONE", "DONE"}:
            return item["merge"]
        else:
            require(False, "TASK_REQUIRES_ATTENTION")
    require(False, "REVIEW_LIMIT")


def execute(host, plan, cards):
    outline = validate_decision(plan, host.project.registration)
    repo = plan["decision"]["repository"]
    require(repo == repository(host), "REMOTE_CHANGED")
    from orchestrator.application.project_recovery import recover

    for _, task in scheduled(host.queue, outline, cards):
        item = host.queue.work(task)
        require(item["planned"]["revision"] == plan["revision"], "ORDER_CHANGED")
        recover(host, item)
    if any("resources" in task for task in plan["outline"]["tasks"]):
        from orchestrator.application.parallel_plan import run_plan

        return run_plan(host, plan, cards, outline, repo)
    epic, base = cards[EPIC]["remote"], plan["sha"]
    last, previous, analyses = None, set(), {}
    for spec in outline.tasks:
        require(not host.stop.is_set() and host.queue.current_plan() == plan, "PLAN_CHANGED")
        info = cards[spec.key]
        task = info["remote"]
        order = Order(plan["project"], epic, task, info["version"], base, spec.files)
        co = Checkout(host, order)
        item = host.queue.work(task)
        if not item:
            require(PullRequest(co, repo).remote(co.target) == plan["sha"], "TARGET_CHANGED")
            planned = dict(kind=spec.kind, worker=spec.worker, revision=plan["revision"],
                           criteria=list(spec.acceptance), references=[])
            if spec.kind == "analysis":
                read_sources(co, base, spec.files)
            else:
                planned["references"] = references(co, spec, previous)
                planned["findings"] = {k: analyses[k] for k in spec.depends_on if k in analyses}
            service = Delivery(host)
            item, card = asyncio.run(service.prepare(order, co, planned=planned))
            co.create(item)
            if spec.kind != "analysis":
                service.work(co, item, card)
        require(item["order"] == order.fields() and item["target_sha"] == plan["sha"]
                and item["planned"]["revision"] == plan["revision"]
                and item["worker"] == spec.worker and item["planned"]["kind"] == spec.kind,
                "ORDER_CHANGED")
        if spec.kind == "analysis":
            if item["phase"] in {"CLAIMED", "ANALYSIS_REPORTED"}:
                analyze(host, item)
            if item["phase"] == "ANALYSIS_APPROVED":
                asyncio.run(finish_analysis(host, item))
            require(item["phase"] == "TASK_DONE" and validate_proof(item, co.git) == base,
                    "ANALYSIS_UNVERIFIED")
            analyses[spec.key] = item["analysis"]["findings"]
        else:
            base = integrate(host, task, repo)
            last = task
            previous.update(spec.files)
    require(last, "REPORT_FILE_REQUIRED")
    return dict(Integration(host, last, repo).deliver(), analyses=analyses)
