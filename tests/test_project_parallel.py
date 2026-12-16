import re
from threading import Barrier
from uuid import uuid4

import pytest
from test_plan_execution import execute
from test_project_batch import host, planning, prepared, program, repo, scenario, team  # noqa: F401

from orchestrator.adapters.git import GitAdapter
from orchestrator.application import project_batch as batch
from orchestrator.application import project_integration as integration
from orchestrator.application import project_review as review
from orchestrator.application.assignment_authority import AccessDenied
from orchestrator.application.project_delivery import Delivery, WorkerTools
from orchestrator.application.project_order import OrderError
from orchestrator.application.worker_slots import SlotError


@pytest.fixture
def turns(prepared, monkeypatch):  # noqa: F811
    h, board, plan, cards = prepared
    gate = Barrier(3)
    calls, handlers = [], []
    original = WorkerTools.bind

    def track(tools, turn):
        handlers.append((tools, turn))
        original(tools, turn)

    monkeypatch.setattr(WorkerTools, "bind", track)

    def act(member, prompt, bind, invoke):
        turn = str(uuid4())
        bind(turn)
        invoke(turn, "working", {"correlation": prompt.split("correlation ")[1][:36]})
        path = re.search(r'"files": \["(\w+.py)"', prompt)[1]
        calls.append(path)
        number = len(calls)
        invoke(turn, "write_file", dict(path=path, content=f"x = {number}\n"))
        result = invoke(turn, "request_commit", dict(key=prompt.split("with key ")[1][:36]))
        if number <= 3:
            gate.wait(timeout=15)
        invoke(turn, "worker_report", dict(id=prompt.split("with id ")[1][:36],
                                           status=review.READY, commit=result["commit"],
                                           tests="PASS", summary="Set x", files=path))

    def reply(member, prompt, bind, invoke, **kw):
        if member == h.team.members["Coordinator"]:
            return dict(decision="APPROVED", criterion="0", note="Matches acceptance")
        bind(str(uuid4()))
        return dict(id=prompt.split("Report id ")[1][:36], status=review.READY,
                    commit=prompt.split("commit ")[1][:40], tests="PASS", summary="Set x",
                    files=prompt.split("comma-separated string ")[1].split(". Add")[0])

    monkeypatch.setattr(batch, "run_turn", act)
    monkeypatch.setattr(review, "run_turn", reply)
    monkeypatch.setattr(integration, "run_turn", reply)
    return h, plan, cards, handlers


def test_recheck_after_sync_and_no_reuse_until_inactive(turns, monkeypatch):
    h, plan, cards, calls = turns
    monkeypatch.setattr(h.team, "confirm_inactive", lambda slot: False)
    with pytest.raises(SlotError, match="INACTIVITY_UNVERIFIED"):
        execute(h, plan, cards)
    first = h.queue.work(cards["A"]["remote"])
    assert first["merge_tested"] == first["merge"] and first["phase"] == "APPROVED"
    assert len(calls) == 3 and not h.queue.work(cards["D"]["remote"])
    assert all(s.run for s in h.team.slots.overview())
    monkeypatch.setattr(h.team, "confirm_inactive", lambda slot: True)
    original = GitAdapter.merge_commit

    def interrupt(git, path, intent):
        original(git, path, intent)
        if intent.kind == "sync_task_with_epic":
            raise RuntimeError("after sync")

    monkeypatch.setattr(GitAdapter, "merge_commit", interrupt)
    with pytest.raises(RuntimeError, match="after sync"):
        execute(h, plan, cards)
    monkeypatch.setattr(GitAdapter, "merge_commit", original)
    result = execute(h, plan, cards)
    assert result["phase"] == "DONE" and execute(h, plan, cards) == result
    assert len(calls) == 4 and (h.root/"a.py").read_text() == "x = 4\n"
    assert all(not s.run for s in h.team.slots.overview())
    assert not h.queue.waiting(plan["revision"])
    base = plan["sha"]
    for key in "ABCD":
        item = h.queue.work(cards[key]["remote"])
        assert item["base"] == base
        assert item["reviews"][item["receipt"]["id"]]["base"] == base
        assert len(item["reviews"]) == (2 if key in "BC" else 1)
        if key == "D":
            assert item["order"]["base"] == base
        base = item["merge"]
    spans = h.queue.db.execute("SELECT started,ended FROM reservations ORDER BY rowid").fetchall()
    assert spans[0][1] <= spans[3][0]
    old, turn = next(c for c in calls if c[1] == first["turn"])
    with pytest.raises(OrderError, match="WRONG_TURN"):
        old.invoke(turn, "write_file", dict(path="a.py", content="stale"))


def test_expansion_conflict_rotation_and_rename(prepared):  # noqa: F811
    h, board, plan, cards = prepared
    jobs = batch.prepare_batch(h, plan, cards, plan["sha"])
    co, item, card = jobs[0]
    with Delivery(h).assignment(co, item, card) as (_, _, tools):
        turn = str(uuid4())
        tools.bind(turn)
        tools.invoke(turn, "working", dict(correlation=item["correlation"]))
        old = tools.turn
        assert tools.invoke(turn, "write_file", dict(path="extra.py", content="bad")) == {
            "error": "FILE_NOT_RESERVED"}
        for path, error in (("bad.py", "EXTENSION_NOT_APPROVED"), ("b.py", "RESOURCE_BUSY")):
            assert tools.invoke(turn, "request_extension", dict(path=path))["error"] == error
        assert tools.invoke(turn, "request_extension", dict(path="extra.py"))[
            "reserved"] == "extra.py"
        assert h.queue.work(item["task"])["extra"] == ["extra.py"]
        with pytest.raises(AccessDenied):
            h.team.authority.execute(old, old.assignment.ref, "test", lambda _: None)
        tools.invoke(turn, "write_file", dict(path="extra.py", content="x = 1\n"))
        (co.path/"extra.py").rename(co.path/"outside.py")
        with pytest.raises(OrderError, match="OUT_OF_SCOPE"):
            tools.invoke(turn, "request_commit", dict(key=item["key"]))
        assert (co.path/"outside.py").read_text() == "x = 1\n"
        assert co.git.head(co.task_branch) == plan["sha"]
        (co.path/"outside.py").rename(co.path/"extra.py")
        assert tools.invoke(turn, "request_commit", dict(key=item["key"]))["commit"]
    with pytest.raises(AccessDenied):
        h.team.authority.execute(tools.turn, tools.turn.assignment.ref, "test", lambda _: None)


def test_staged_rename_from_unreserved_source_preserved(prepared):  # noqa: F811
    h, _, plan, cards = prepared
    co, item, _ = batch.prepare_batch(h, plan, cards, plan["sha"])[0]
    co.git.run("mv", "kept.py", "a.py", cwd=co.path, writing=True)
    with pytest.raises(OrderError, match="OUT_OF_SCOPE"):
        co.commit(item)
    assert (co.path/"a.py").read_text() == "unchanged = True\n"
    assert co.git.head(co.task_branch) == plan["sha"]
    assert co.git.working_changes(co.path)[0].original_path == "kept.py"
