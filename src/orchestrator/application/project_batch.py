"""Bounded Worker turns. The project owner alone processes tool calls and writes."""

import asyncio
from concurrent.futures import Future, ThreadPoolExecutor
from contextlib import ExitStack
from queue import Empty, Queue

from orchestrator.adapters.pilot_pr import PullRequest
from orchestrator.adapters.team_turn import run_turn
from orchestrator.application.plan_analysis import read_sources
from orchestrator.application.plan_cards import EPIC, validate_decision
from orchestrator.application.plan_execution import references, repository
from orchestrator.application.project_checkout import Checkout
from orchestrator.application.project_control import ordered
from orchestrator.application.project_delivery import Delivery
from orchestrator.application.project_order import Order, require
from orchestrator.application.project_resources import resolve
from orchestrator.application.project_review import fresh_task
from orchestrator.application.project_team import ROLES


def choose(host, spec, scope, cards):
    for dep in spec.depends_on:
        task = cards[dep]["remote"]
        work = host.queue.work(task)
        if not work or work["phase"] not in {"TASK_DONE", "DONE"}:
            return dict(reason="dependency", owner=task)
    busy = host.team.slots.blockers(scope)
    if busy:
        return dict(reason="conflict", **busy)
    slot = host.team.slots.get(ROLES.index(spec.worker))
    if not slot or slot.run:
        return dict(reason="occupied", worker=spec.worker,
                    owner=str(slot.task) if slot else None)
    return None


def prepare_batch(host, plan, cards, base):
    host.owner.check()
    require(plan == host.queue.current_plan() and not host.stop.is_set(), "PLAN_CHANGED")
    outline = validate_decision(plan, host.project.registration)
    repo = plan["decision"]["repository"]
    require(repo == repository(host), "REMOTE_CHANGED")
    selected = []
    service = Delivery(host)
    epic = cards[EPIC]["remote"]
    version = plan["revision"]
    saved = host.queue.cards(version)
    for k in (EPIC, *(t.key for t in outline.tasks)):
        require(saved[k]["remote"] and all(saved[k][f] == cards[k][f]
                for f in ("remote", "version")), "CARD_CHANGED")
    for spec in ordered(outline.tasks, host.queue.schedule(version)):
        info = cards[spec.key]
        task = info["remote"]
        if host.queue.work(task):
            continue
        scope = resolve(host, spec)
        if plan.get("resources"):
            require(scope.fields() == plan["resources"]["scopes"][spec.key], "RESOURCE_CHANGED")
        waiting = choose(host, spec, scope, cards)
        if waiting:
            host.queue.defer(version, task, waiting)
            continue
        # Analysis requires the Coordinator for independent review on a stable base.
        if selected and (spec.kind == "analysis"
                         or selected[0][1]["planned"]["kind"] == "analysis"):
            host.queue.defer(version, task, dict(reason="review", owner=selected[0][1]["task"]))
            continue
        order = Order(plan["project"], epic, task, info["version"], base, spec.files)
        co = Checkout(host, order)
        require(PullRequest(co, repo).remote(co.target) == plan["sha"], "TARGET_CHANGED")
        sources, findings = set(), {}
        for key in spec.depends_on:
            work = host.queue.work(cards[key]["remote"])
            if work.get("analysis"):
                findings[key] = work["analysis"]["findings"]
            else:
                sources.update(work["order"]["files"])
        planned = dict(kind=spec.kind, worker=spec.worker, revision=version,
                       criteria=list(spec.acceptance), references=[], findings=findings,
                       optional=[r.name for r in spec.resources if r.access == "extend"])
        if spec.kind == "analysis":
            read_sources(co, base, spec.files)
        else:
            planned["references"] = references(co, spec, sources)
            scope = resolve(host, spec, references=planned["references"])
            waiting = choose(host, spec, scope, cards)
            if waiting:
                host.queue.defer(version, task, waiting)
                continue
        item, card = asyncio.run(service.prepare(order, co, planned=planned, scope=scope))
        co.create(item)
        selected.append((co, item, card))
    return selected


def dispatch(calls, member, prompt, tools):
    def submit(callback, *args):
        reply = Future()
        calls.put((callback, args, reply))
        return reply.result()

    return run_turn(member, prompt, lambda turn: submit(tools.bind, turn),
                    lambda *args: submit(tools.invoke, *args))


def run_batch(host, batch):
    require(0 < len(batch) <= 3, "INVALID_BATCH")
    service = Delivery(host)
    calls = Queue()
    with ExitStack() as stack:
        assignments, validated = [], []
        for co, item, _ in batch:
            require(item["phase"] == "CLAIMED" and item["planned"]["kind"] != "analysis"
                    and host.queue.work(item["task"]) == item, "ASSIGNMENT_CHANGED")
            card = asyncio.run(fresh_task(host, co))
            co.guard(item, clean=True)
            validated.append((co, item, card))
        for co, item, card in validated:
            assignments.append(stack.enter_context(service.assignment(co, item, card)))
        require(not host.stop.is_set(), "STOPPING")
        with ThreadPoolExecutor(max_workers=3) as pool:
            jobs = [pool.submit(dispatch, calls, *args) for args in assignments]
            while not all(job.done() for job in jobs):
                host.poll_operator()
                try:
                    callback, args, reply = calls.get(timeout=.05)
                except Empty:
                    continue
                try:
                    host.owner.check()
                    reply.set_result(callback(*args))
                except BaseException as exc:
                    reply.set_exception(exc)
            for job in jobs:
                job.result()
    for co, item, _ in batch:
        service.check_result(co, item)
