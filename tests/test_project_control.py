import json
from uuid import uuid4

import pytest
from test_plan_execution import execute
from test_project_batch import host, planning, prepared, program, repo, scenario, team  # noqa: F401

from orchestrator.application import project_batch as batch
from orchestrator.application.project_control import export
from orchestrator.application.project_delivery import Delivery, respond
from orchestrator.application.project_host import database
from orchestrator.application.project_order import OrderError


def test_reorder_only_unstarted_and_replay_stale_decisions(prepared):  # noqa: F811
    h, _, plan, cards = prepared
    rev = plan["revision"]
    assert respond(h, f"omplanera {rev} 0 D A B")["error"] == "INVALID_PENDING_ORDER"
    assert respond(h, f"omplanera {uuid4()} 0 A D B C")["error"] == "STALE_PLAN"
    assert respond(h, f"omplanera {rev} 0 D B A C")["generation"] == 1
    assert respond(h, f"omplanera {rev} 0 A B C D")["error"] == "STALE_SCHEDULE"
    assert [s["key"] for s in respond(h, "status")["upcoming"]] == list("DBAC")
    jobs = batch.prepare_batch(h, plan, cards, plan["sha"])
    assert [j[1]["task"] for j in jobs] == [cards[k]["remote"] for k in "DBC"]
    assert respond(h, f"omplanera {rev} 1 B A")["error"] == "INVALID_PENDING_ORDER"
    assert respond(h, f"omplanera {rev} 1 A")["generation"] == 2


def test_pause_revokes_access_and_preserves_local_work(prepared):  # noqa: F811
    h, _, plan, cards = prepared
    rev = plan["revision"]
    co, item, card = batch.prepare_batch(h, plan, cards, plan["sha"])[0]
    task = item["task"]
    with Delivery(h).assignment(co, item, card) as (_, _, tools):
        turn = str(uuid4())
        tools.bind(turn)
        tools.invoke(turn, "working", {"correlation": item["correlation"]})
        tools.invoke(turn, "write_file", dict(path="a.py", content="draft"))
        assert respond(h, f"pausa {rev} 0 {task}")["phase"] == "PAUSED"
        for name in ("write_file", "request_extension", "request_commit", "worker_report"):
            result = tools.invoke(turn, name, dict(path="a.py", content="lost"))
            assert result["error"] == "PAUSED"
        assert (co.path/"a.py").read_text() == "draft"
        assert h.team.slots.get(1).run
    assert respond(h, f"omplanera {rev} 0 D")["generation"] == 1
    assert respond(h, f"återuppta {rev} 0 {task}")["error"] == "STALE_SCHEDULE"
    assert respond(h, f"återuppta {rev} 1 {task}")["phase"] == "RESUMING"
    assert respond(h, f"återuppta {rev} 1 {task}")["phase"] == "RESUMING"
    assert sum(r["kind"] == "RESUMING" for r in h.queue.history()) == 1


def test_three_waiting_rebuild_decisions_from_sqlite(prepared, monkeypatch):  # noqa: F811
    h, _, plan, cards = prepared
    jobs = batch.prepare_batch(h, plan, cards, plan["sha"])
    for co, item, card in jobs:
        with Delivery(h).assignment(co, item, card) as (_, _, tools):
            turn = str(uuid4())
            tools.bind(turn)
            tools.invoke(turn, "working", {"correlation": item["correlation"]})
            tools.invoke(turn, "worker_report", dict(id=item["report_id"], status="NEEDS_INPUT",
                         summary="Which prefix?", commit="", files="", tests=""))
    assert len(execute(h, plan, cards)["questions"]) == 3
    assert len(respond(h, "status")["questions"]) == 3
    assert all(s.run for s in h.team.slots.overview())
    assert not h.queue.work(cards["D"]["remote"])
    path = h.root/"AgentCoordinator/decisions/journal.json"
    n = export(h)
    data = path.read_bytes()
    path.unlink()
    with database(h.project) as db, monkeypatch.context() as patch:
        patch.setattr(h, "queue", db)
        assert export(h) == n
        assert path.read_bytes() == data
        assert export(h) == n
        assert [r["seq"] for r in db.history()] == list(range(1, n+1))
        assert sum(r["kind"] == "NEEDS_INPUT" for r in db.history()) == 3
    path.write_text(json.dumps(dict(project="other", decisions=[])))
    with pytest.raises(OrderError, match="UNEXPECTED_LOG"):
        export(h)
    assert "other" in path.read_text()
