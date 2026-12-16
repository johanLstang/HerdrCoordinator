"""Cross-check runtime ownership and actual paths against approved resources."""

import json

from orchestrator.application.plan_cards import validate_decision
from orchestrator.application.project_order import require
from orchestrator.application.project_resources import aliases, resolve
from orchestrator.domain.project_resources import path_key
from orchestrator.domain.project_resources import scope as resolve_scope


def current(co, item, extra):
    host = co.host
    plan = host.queue.current_plan()
    outline = validate_decision(plan, host.project.registration)
    require(item["planned"]["revision"] == plan["revision"], "PLAN_CHANGED")
    ids = host.queue.cards(plan["revision"])
    spec = next((t for t in outline.tasks if ids[t.key]["remote"] == item["task"]), None)
    require(spec and spec.worker == item["worker"] and spec.files == co.order.files,
            "PLAN_SCOPE_CHANGED")
    require(set(extra) <= {r.name for r in spec.resources if r.access == "extend"},
            "EXTENSION_NOT_APPROVED")
    expanded = spec.model_copy(update={"files": (*spec.files, *extra)})
    scope = resolve(host, expanded, references=item["planned"]["references"])
    checkout_scope = resolve_scope(co.order.project, expanded, lambda name: aliases(co.path, name),
                                   references=item["planned"]["references"])
    require(checkout_scope == scope, "PATH_ALIAS_CHANGED")
    for f in (*expanded.files, *item["planned"]["references"]):
        require(aliases(host.root, f) == aliases(co.path, f) == {f}, "PATH_ALIAS_CHANGED")
    return scope


def check_scope(co, item):
    host = co.host
    binding = host.team.slots.get(item["slot"])
    require(binding and str(binding.run) == item["run"] and str(binding.task) == item["task"]
            and binding.revision == item["revision"] and str(binding.session) == item["session"],
            "STALE_ASSIGNMENT")
    scope = current(co, item, item.get("extra", ()))
    row = host.queue.db.execute(
        "SELECT scope FROM reservations WHERE run=? AND ended IS NULL", (item["run"],)).fetchone()
    require(row and scope.fields() == item["scope"] == json.loads(row[0]), "SCOPE_CHANGED")
    require(not host.team.slots.blockers(scope, skip=item["run"]), "RESOURCE_BUSY")


def extend(tools, args):
    item, co = tools.item, tools.checkout
    host = co.host
    path = args.get("path")
    if item["phase"] != "WORKING" or not path or path not in item.get("optional", ()):
        return {"error": "EXTENSION_NOT_APPROVED"}
    with co.lock(), host.queue.transaction() as db:
        co.guard(item)
        check_scope(co, item)
        require(host.queue.work(item["task"]) == item, "WORK_CHANGED")
        if path in co.allowed(item):
            return {"reserved": path}
        require(not any(path in (c.path, c.original_path) for c in co.git.working_changes(co.path)),
                "CHANGE_BEFORE_RESERVATION")
        extra = [*item.get("extra", []), path]
        scope = current(co, item, extra)
        conflict = host.team.slots.blockers(scope, skip=item["run"])
        if conflict:
            return dict(error="RESOURCE_BUSY", **conflict)
        updated = dict(item, scope=scope.fields(), extra=extra)
        db.execute("UPDATE reservations SET scope=? WHERE run=? AND ended IS NULL",
                   (json.dumps(updated["scope"], sort_keys=True), item["run"]))
        host.queue.save_work(updated)
    item.update(updated)
    tools.turn = host.team.authority.extend(host.team.members["Coordinator"][2], tools.turn, path)
    return dict(reserved=path, resource="path:"+path_key(path))
