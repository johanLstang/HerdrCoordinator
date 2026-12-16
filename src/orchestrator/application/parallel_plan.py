"""Run independent turns together, then integrate in durable reservation order."""

import asyncio
from uuid import uuid4

from orchestrator.adapters.git import MergeIntent
from orchestrator.application.plan_analysis import analyze, finish_analysis, validate_proof
from orchestrator.application.plan_execution import integrate, scheduled
from orchestrator.application.project_batch import prepare_batch, run_batch
from orchestrator.application.project_guard import check_scope, current
from orchestrator.application.project_integration import Integration
from orchestrator.application.project_order import require
from orchestrator.application.project_review import checkout, collect, fresh_task, subject
from orchestrator.domain.project_resources import Claim, Scope, path_key


def independent(co, item, base):
    git, old = co.git, item["base"]
    require(git.contains_commit(co.branch, old) and git.head(co.branch) == base
            and git.owner(co.branch) == co.order.project, "STALE_BASE")
    paths = git.run("diff", "--no-renames", "--name-only", "-z", old, base, "--")
    changed = Scope(co.order.project, tuple(Claim("path", path_key(p), True)
                                           for p in paths.split("\0") if p))
    scope = current(co, item, item.get("extra", ()))
    require(not scope.conflict(changed), "BASE_SCOPE_CHANGED")


def synchronize(host, item, base, repo):
    """Retry a recorded sync, never carry approval across the change of base."""
    service = Integration(host, item["task"], repo)
    co, git = service.co, service.git
    old, source = item["base"], item["commit"]
    asyncio.run(fresh_task(host, co))
    with co.lock():
        require(item["phase"] == "APPROVED" and "merge_operation" not in item
                and git.inspect(co.epic, co.branch, clean=True) == base
                and git.contains_commit(co.branch, old) and not git.in_progress(co.epic)
                and git.owner(co.branch) == co.order.project
                and git.inspect(host.root, co.target, clean=True) == item["target_sha"]
                and not host.stop.is_set(), "STALE_BASE")
        check_scope(co, item)
        independent(co, item, base)
        if "sync" not in item:
            service.validate_approval()
            item["sync"] = dict(operation=str(uuid4()), target=source, source=base)
            host.queue.save_work(item)
        intent = item["sync"]
        require(intent["target"] == source and intent["source"] == base, "SYNC_CHANGED")
        key = intent["operation"]
        sha = git.find_operation_merge(co.task_branch, key, source, base)
        if not sha:
            service.validate_approval()
            git.merge_commit(co.path, MergeIntent("sync_task_with_epic", co.branch,
                                                  co.task_branch, base, source, key))
            sha = git.find_operation_merge(co.task_branch, key, source, base)
        require(sha and git.parents(sha) == (source, base), "SYNC_UNVERIFIED")
        flags = ("diff", "--binary", "--no-renames", "--full-index")
        require(git.run(*flags, old, source, "--") == git.run(*flags, base, sha, "--"),
                "SYNC_DIFF_CHANGED")
        item.update(base=base, commit=sha, phase="COMMITTED", report_id=str(uuid4()))
        for key in ("receipt", "report_turn", "ack", "isolated_head"):
            item.pop(key, None)
        subject(co, item)
        host.queue.save_work(item)


def review_batch(host, tasks):
    # Consume queued reports while their original epic base is still current.
    for _ in range(8 * len(tasks)):
        require(not host.stop.is_set(), "STOPPING")
        pending = [host.queue.work(t) for t in tasks]
        if all(i["phase"] == "APPROVED" for i in pending):
            return
        if any(i["phase"] == "REPORTED" for i in pending):
            require(host.step(host.stop), "REVIEW_EVENT_MISSING")
        else:
            committed = next((i for i in pending if i["phase"] == "COMMITTED"), None)
            require(committed, "TASK_REQUIRES_ATTENTION")
            collect(host, committed["task"])
    require(False, "REVIEW_LIMIT")


def run_plan(host, plan, cards, outline, repo):
    for _ in range(len(outline.tasks)+1):
        require(not host.stop.is_set() and host.queue.current_plan() == plan, "PLAN_CHANGED")
        base, last, findings = plan["sha"], None, {}
        started = list(scheduled(host.queue, outline, cards))
        active = []
        for spec, task in started:
            item = host.queue.work(task)
            co = checkout(host, item)
            require(item["planned"]["revision"] == plan["revision"]
                    and item["worker"] == spec.worker and co.order.files == spec.files
                    and item["target_sha"] == plan["sha"], "ORDER_CHANGED")
            if spec.kind == "analysis":
                if item["phase"] in {"CLAIMED", "ANALYSIS_REPORTED"}:
                    analyze(host, item)
                if item["phase"] == "ANALYSIS_APPROVED":
                    asyncio.run(finish_analysis(host, item))
                require(item["phase"] == "TASK_DONE" and validate_proof(item, co.git) == base,
                        "ANALYSIS_UNVERIFIED")
                findings[spec.key] = item["analysis"]["findings"]
            elif item["phase"] in {"TASK_DONE", "DONE"}:
                require(not active and item["base"] == base and item["merge_tested"]
                        == item["merge"], "PLAN_CHAIN_CHANGED")
                base, last = item["merge"], task
            else:
                active.append(task)
        from orchestrator.application.project_input import open_question, resume

        for task in active:
            item = host.queue.work(task)
            if item["phase"] in {"ANSWERED", "RESUMING"}:
                resume(host, item, base)
        held = [host.queue.work(t) for t in active
                if host.queue.work(t)["phase"] in {"NEEDS_INPUT", "PAUSED"}]
        ready = [t for t in active if t not in {i["task"] for i in held}]
        if ready:
            review_batch(host, ready)
            for task in ready:
                item = host.queue.work(task)
                if item["base"] != base:
                    synchronize(host, item, base, repo)
                base, last = integrate(host, task, repo), task
        if not held and len(started) == len(outline.tasks):
            require(last, "REPORT_FILE_REQUIRED")
            return dict(Integration(host, last, repo).deliver(), analyses=findings)
        jobs = prepare_batch(host, plan, cards, base)
        if not jobs and held:
            questions = [dict(task=i["task"], worker=i["worker"], **open_question(i))
                         for i in held if i["phase"] == "NEEDS_INPUT"]
            return dict(phase="NEEDS_INPUT" if questions else "PAUSED", questions=questions,
                        paused=[i["task"] for i in held if i["phase"] == "PAUSED"])
        require(jobs, "NO_AVAILABLE_WORKER")
        if jobs[0][1]["planned"]["kind"] != "analysis":
            run_batch(host, jobs)
    require(False, "PLAN_INCOMPLETE")
