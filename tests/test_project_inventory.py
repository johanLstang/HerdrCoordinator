import json
from threading import Event
from uuid import uuid4

import pytest
from test_project_batch import host, planning, prepared, program, repo, scenario, team  # noqa: F401
from test_project_start import git

from orchestrator.application import project_batch as batch
from orchestrator.application.project_delivery import respond
from orchestrator.application.project_inventory import audit
from orchestrator.application.project_order import OrderError
from orchestrator.application.project_start import discover


def test_registration_and_inventory_do_not_change_checkout_or_cards(prepared):  # noqa: F811
    h, board, plan, cards = prepared
    jobs = batch.prepare_batch(h, plan, cards, plan["sha"])
    co, item, _ = jobs[0]
    item.update(phase="NEEDS_INPUT")
    h.queue.save_work(item)
    (co.path/"a.py").write_text("private draft")
    (h.root/"subdir").mkdir()
    for path in (h.root/"subdir", co.path):
        assert discover(path).registration == h.project.registration
    before = len(board.operations), h.queue.db.total_changes
    for _ in range(2):
        report = respond(h, "stäm av")
        assert report["status"] == "VERIFIED"
        assert len(report["runs"]) == 3
        assert next(row for row in report["runs"] if row["task"] == item["task"])["changes"] == 1
        assert "private draft" not in str(report)
    assert before == (len(board.operations), h.queue.db.total_changes)
    assert (co.path/"a.py").read_text() == "private draft"


@pytest.mark.parametrize("fault", ["wrong_head", "foreign_owner", "unknown_file",
                                   "missing_scope", "new_epic_head"])
def test_failed_checks_preserve_slots_and_local_edits(prepared, fault):  # noqa: F811
    h, board, plan, cards = prepared
    co, item, _ = batch.prepare_batch(h, plan, cards, plan["sha"])[0]
    item.update(phase="PAUSED")
    h.queue.save_work(item)
    before = h.team.slots.overview()
    if fault == "wrong_head":
        git(co.path, "commit", "--allow-empty", "-m", "unverified")
    elif fault == "foreign_owner":
        board.tasks[0]["responsibleUserId"] = str(uuid4())
    elif fault == "unknown_file":
        (co.path/"extra.py").write_text("unknown")
    elif fault == "missing_scope":
        h.queue.db.execute("DELETE FROM reservations WHERE run=?", (item["run"],))
    else:
        git(co.epic, "commit", "--allow-empty", "-m", "new unverified epic head")
    (co.path/"a.py").write_text("draft")
    report = audit(h)
    assert report["status"] == "ATTENTION" and report["findings"][0]["next"]
    assert before == h.team.slots.overview()
    assert h.queue.work(item["task"]) == item
    assert (co.path/"a.py").read_text() == "draft"


@pytest.mark.parametrize("fault", ["duplicate", "missing"])
def test_saved_identity_checked_even_when_original_host_disappeared(planning, fault):  # noqa: F811
    h, _, launched = planning
    instance = h.team
    path = instance.runtime/"Worker-2.json"
    if fault == "duplicate":
        record = json.loads(path.read_text())
        record["session"] = instance.members["Worker-1"][2].session
        path.write_text(json.dumps(record))
    else:
        path.unlink()
    instance.close_member("Worker-2")
    result = instance.reconcile(Event())
    assert result["status"] == "TEAM_PARTIAL" and len(launched) == 4
    assert result["agents"][2]["next"]
    if fault == "duplicate":
        assert result["agents"][1]["reason"] == "DUPLICATE_SESSION"


def test_failed_inventory_stops_next_claim(prepared, monkeypatch):  # noqa: F811
    h, board, plan, cards = prepared
    import orchestrator.application.project_inventory as inventory

    async def broken(*args):
        return dict(status="ATTENTION")

    monkeypatch.setattr(inventory, "inspect", broken)
    with pytest.raises(OrderError, match="CHECK_INVENTORY"):
        batch.prepare_batch(h, plan, cards, plan["sha"])
    assert not h.queue.db.execute("SELECT run FROM assignments").fetchall()
    assert all(t["status"] == "Pending" for t in board.tasks)
