import json
import os
from dataclasses import replace
from uuid import uuid4

import pytest
from test_conversation import host, outline, planning, repo, team  # noqa: F401
from test_project_start import git

from orchestrator.application import conversation
from orchestrator.application.project_delivery import respond
from orchestrator.application.project_order import OrderError
from orchestrator.application.project_resources import resolve
from orchestrator.application.project_start import discover
from orchestrator.domain.project_plan import ProposedTask


def resource(name, access="write", kind="path", destination=""):
    return dict(name=name, access=access, kind=kind, destination=destination)


def task(file, *extra, read=False):
    row = outline()["tasks"][0]
    row.update(files=[file] if file else [], exclusive=False, resources=extra)
    if read:
        row["kind"] = "analysis"
    return ProposedTask.model_validate_json(json.dumps(row))


@pytest.mark.parametrize(("left", "right", "conflict"), [
    (task("a", read=True), task("a", read=True), None),
    (task("dir/a"), task("dir/b"), None),
    (task("dir/a"), task("dir2/a"), None),
    (task("dir"), task("dir/a", read=True), "path:dir"),
    (task("a", read=True), task("A"), "path:a"),
    (task("a", resource("data", "read")), task("data/y"), "path:data"),
    (task("a", resource("in", "rename", destination="out")), task("in"), "path:in"),
    (task("a", resource("in", "rename", destination="out")), task("out"), "path:out"),
    (task("a", resource("lib/file", "delete")), task("lib"), "path:lib"),
    (task("a", resource("dist/a", "generate")), task("dist"), "path:dist"),
    (task(None), task("unrelated"), "project:*"),
])
def test_conflict_matrix(host, left, right, conflict):  # noqa: F811
    a, b = resolve(host, left), resolve(host, right)
    assert a.conflict(b) == b.conflict(a) == conflict
    assert a.conflict(replace(b, project=str(uuid4()))) is None


@pytest.mark.parametrize("kind", ["api", "schema", "build", "test"])
def test_scoped_named_resource_in_linked_worktree(host, kind, tmp_path):  # noqa: F811
    other = tmp_path / "linked"
    git(host.root, "worktree", "add", "-b", "linked", str(other))
    first = resolve(host, task("one", resource("café", "read", kind)))
    host.project = discover(other)
    second = resolve(host, task("two", resource("CAFE\u0301", "write", kind)))
    assert first.conflict(second) == kind+":café"
    assert first.conflict(resolve(host, task("two", resource("café", "read", kind)))) is None


def test_linked_path_and_external_links(host):  # noqa: F811
    root = host.root
    (root/"data").mkdir()
    (root/"alias").symlink_to("data")
    (root/"external").symlink_to("../")
    (root/"hidden").symlink_to("AgentCoordinator")
    (root/"data"/"a").touch()
    linked = resolve(host, task("alias/a", read=True))
    assert linked.conflict(resolve(host, task("data/a"))) == "path:data/a"
    assert linked.conflict(resolve(host, task("alias"))) == "path:alias"
    os.link(root/"data"/"a", root/"other")
    for path in ("external/file", "hidden/file", "other", "data/a"):
        with pytest.raises(OrderError, match="UNSAFE_RESOURCE"):
            resolve(host, task(path))


@pytest.mark.parametrize("value", ["/tmp/test", "../test", "x/../y", "x//file", ".git/config",
                                   "AgentCoordinator/log", "a\\test", "C:/file", "x/./t"])
def test_unsafe_path_is_not_a_free_resource(host, value):  # noqa: F811
    with pytest.raises(OrderError, match="UNSAFE_RESOURCE"):
        resolve(host, task("a", resource(value)))


def test_preview_is_bound_to_runtime_and_names_owner(planning, monkeypatch):  # noqa: F811
    h, _, _ = planning
    draft = outline()
    draft["tasks"] = [
        dict(task("a", resource("db", kind="test")).model_dump(mode="json"), key="A"),
        dict(task("b", resource("DB", kind="test")).model_dump(mode="json"), key="B")]
    monkeypatch.setattr(conversation, "run_turn", lambda *a, **k: draft)
    plan = respond(h, "planera med delad testdatabas")
    assert plan["resources"]["conflicts"] == [dict(task="B", owner="A", resource="test:db")]
    assert not h.queue.current_plan()["decision"]


def test_old_plan_defaults_to_exclusive(host):  # noqa: F811
    spec = ProposedTask.model_validate_json(json.dumps(outline()["tasks"][0]))
    assert resolve(host, spec).conflict(resolve(host, task("independent"))) == "project:*"


def test_recheck_link_target_and_reject_escape_then_return(host):  # noqa: F811
    root = host.root
    (root/"first").mkdir()
    (root/"second").mkdir()
    alias = root/"link"
    alias.symlink_to("first")
    spec = task("link/child")
    saved = resolve(host, spec)
    alias.unlink()
    alias.symlink_to("second")
    assert saved.fields() != resolve(host, spec).fields()
    alias.unlink()
    alias.symlink_to("../"+root.name+"/first")
    with pytest.raises(OrderError, match="UNSAFE_RESOURCE_LINK"):
        resolve(host, spec)
