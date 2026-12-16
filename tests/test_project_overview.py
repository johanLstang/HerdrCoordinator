import json
from copy import deepcopy
from io import StringIO
from uuid import uuid4

from test_project_batch import host, planning, prepared, program, repo, scenario, team  # noqa: F401

from orchestrator.application import conversation, project_batch, project_host
from orchestrator.application.project_delivery import respond


def test_overview_read_only_project_filter_and_source_loss(prepared, monkeypatch):  # noqa: F811
    h, board, plan, cards = prepared
    jobs = project_batch.prepare_batch(h, plan, cards, plan["sha"])
    queue = h.queue
    passive = queue.enqueue(uuid4(), "observe")
    foreign = str(uuid4())
    board.tasks.append(dict(board.tasks[0], taskId=foreign, name="Secret stuff"))
    board.tasks[0]["description"] += " password=leak"
    before = queue.db.total_changes, deepcopy(board.tasks), queue.get(passive.key)
    view = respond(h, "Vad pågår?")
    assert view["epic"] == cards["@epic"]["remote"]
    assert view["upcoming"] == [dict(key="D", worker="Worker-1", task=cards["D"]["remote"],
                                     waiting=True)]
    assert [s["task"] for s in view["workers"]] == [item["task"] for _, item, _ in jobs]
    assert all(v["current"] for v in view["sources"].values())
    assert view["waiting"][cards["D"]["remote"]]["resource"] == "path:a.py"
    assert view["progress"]["A"]["phase"] == "CLAIMED"
    assert view["progress"]["B"]["updated_at"]
    assert not view["effects"] and not view["questions"]
    assert "frisläppning" in view["next"]
    for forbidden in ("leak", foreign, "Secret stuff", jobs[0][1]["key"]):
        assert forbidden not in json.dumps(view)

    async def lost(_):
        raise TimeoutError("password=leak")

    monkeypatch.setattr(conversation, "board_scope", lost)
    stale = respond(h, "status")
    assert stale["board"] is None and stale["git"] == view["git"]
    assert stale["sources"]["TeamPlayer"] == dict(current=False,
        last_ok=view["sources"]["TeamPlayer"]["last_ok"])
    assert "leak" not in json.dumps(stale)
    assert (queue.db.total_changes, board.tasks, queue.get(passive.key)) == before


def test_session_and_git_drift_not_cached_as_current(prepared, monkeypatch):  # noqa: F811
    h, _, plan, cards = prepared
    jobs = project_batch.prepare_batch(h, plan, cards, plan["sha"])
    current = respond(h, "status")
    record = h.team.members["Worker-2"][1]
    monkeypatch.setitem(record, "session", str(uuid4()))
    monkeypatch.setattr("orchestrator.application.project_overview.GitAdapter.head",
                        lambda *a: None)
    view = respond(h, "status")
    assert view["workers"][1] == dict(worker="Worker-2", status="Unknown")
    assert view["workers"][0] == current["workers"][0]
    assert view["sources"]["Git"] == dict(current=False,
                                           last_ok=current["sources"]["Git"]["last_ok"])
    assert view["git"] is None
    assert record["session"] not in str(view)
    monkeypatch.setitem(h.team.members["Coordinator"][1], "server", "foreign")
    assert respond(h, "status") == {"error": "FOREIGN_CONVERSATION"}
    assert all(h.queue.work(item["task"]) == item for _, item, _ in jobs)


def test_input_during_work_never_starts_another_plan(planning, monkeypatch):  # noqa: F811
    h, _, _ = planning
    results = []
    h.emit = results.append
    stream = StringIO("Vad pågår?\nkör planen ny\n")
    monkeypatch.setattr(stream, "isatty", lambda: True)
    monkeypatch.setattr(project_host.sys, "stdin", stream)
    monkeypatch.setattr(project_host.select, "select", lambda *a: ([stream], [], []))
    before = h.queue.db.total_changes
    h.poll_operator()
    h.poll_operator()
    assert results[0]["plan"] is None and len(results[0]["workers"]) == 3
    assert results[1]["status"] == "BUSY" and h.queue.db.total_changes == before


def test_unknown_journal_has_no_foreign_results(prepared, monkeypatch):  # noqa: F811
    h, _, _, _ = prepared
    first = respond(h, "status")
    monkeypatch.setattr(h.queue, "current_plan", lambda: {"project": "foreign"})
    report = respond(h, "status")
    assert report["sources"]["journal"] == dict(current=False,
                                                 last_ok=first["sources"]["journal"]["last_ok"])
    assert not report.get("progress") and "foreign" not in str(report)


def test_pending_effect_and_blocker_are_distinct(prepared):  # noqa: F811
    h, _, plan, cards = prepared
    jobs = project_batch.prepare_batch(h, plan, cards, plan["sha"])
    for (_, item, _), phase in zip(jobs, ("CLAIMING", "NEEDS_INPUT", "WORKING"), strict=True):
        item.update(phase=phase)
        h.queue.save_work(item)
    state = respond(h, "status")
    assert state["effects"] == [cards["A"]["remote"]]
    assert state["questions"] == [dict(task=cards["B"]["remote"], worker="Worker-2",
                                       status="NEEDS_INPUT")]
    assert "Stäm av" in state["next"]
