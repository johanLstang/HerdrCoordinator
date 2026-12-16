import json
from uuid import uuid4

import pytest
from test_project_batch import host, planning, prepared, program, repo, scenario, team  # noqa: F401

from orchestrator.application import project_batch as batch
from orchestrator.application import project_input as inputs
from orchestrator.application.project_delivery import Delivery, respond
from orchestrator.application.project_host import database
from orchestrator.application.project_order import OrderError


@pytest.fixture
def questions(prepared, monkeypatch):  # noqa: F811
    h, _, plan, cards = prepared
    jobs = batch.prepare_batch(h, plan, cards, plan["sha"])
    for co, item, card in jobs[:2]:
        with Delivery(h).assignment(co, item, card) as (_, _, tools):
            turn = str(uuid4())
            tools.bind(turn)
            tools.invoke(turn, "working", {"correlation": item["correlation"]})
            report = dict(id=item["report_id"], status="NEEDS_INPUT",
                          summary="Prefix for "+item["worker"]+"?", commit="", files="", tests="")
            receipt = tools.invoke(turn, "worker_report", report)
            assert receipt == tools.invoke(turn, "worker_report", report)
            with pytest.raises(OrderError, match="WORKER_INACTIVE"):
                tools.invoke(turn, "request_commit", dict(key=item["key"]))
    saved, sent = {}, []

    def send(member, prompt, bind, invoke, **kw):
        session = member[2].session
        value = json.loads(prompt.split("\n")[-1])
        with database(h.project) as db:
            job = next(i for _, i, _ in jobs if i["session"] == session)
            reply = db.work(job["task"])["questions"][-1]["reply"]
            assert reply == dict(event=value["event"], answer=value["answer"])
        sent.append(session)
        assert invoke("", "write_file", {}) == dict(error="ACK_ONLY")
        turn = str(uuid4())
        bind(turn)
        saved[session] = dict(id=session, turns=[dict(id=turn, status="completed", items=[
            dict(type="userMessage", content=[dict(type="text", text=prompt)]),
            dict(type="agentMessage", id=str(uuid4()), text=json.dumps(value)),
        ])])
        return value

    def read(method, args):
        assert method == "thread/read"
        return dict(thread=saved[args["threadId"]])

    for member in h.team.members.values():
        monkeypatch.setattr(member[0], "call", read, raising=False)
    monkeypatch.setattr(inputs, "run_turn", send)
    return h, [job[1] for job in jobs], sent, saved


def test_addressed_answer_survives_lost_ack(questions, monkeypatch):
    h, (a, b, _), sent, saved = questions
    ids = {q["id"] for q in respond(h, "status")["questions"]}
    assert ids == {a["report_id"], b["report_id"]}
    assert respond(h, "svara 007")["status"] == "PRECISERA"
    assert not sent
    cmd = "svara "+b["report_id"]+" 007"
    with monkeypatch.context() as patch:
        def interrupt(*args):
            raise TimeoutError

        patch.setattr(inputs, "confirm", interrupt)
        assert respond(h, cmd)["error"] == "TimeoutError"
    assert h.queue.work(a["task"])["phase"] == "NEEDS_INPUT"
    assert h.queue.work(b["task"])["phase"] == "NEEDS_INPUT"
    with database(h.project) as reopened:
        monkeypatch.setattr(h, "queue", reopened)
        monkeypatch.setattr(h.team.slots, "queue", reopened)
        result = respond(h, cmd)
        assert result["status"] == "ACKNOWLEDGED" and respond(h, cmd) == result
        assert respond(h, cmd+"x") == {"error": "ANSWER_CONFLICT"}
        evidence = inputs.evidence(reopened.work(b["task"]))
        assert evidence[0]["ack"]["receipt"]["answer"] == evidence[0]["answer"] == "007"
        assert respond(h, "svara "+a["report_id"]+"  007 ")["status"] == "ACKNOWLEDGED"
        assert inputs.evidence(reopened.work(a["task"]))[0]["answer"] == " 007 "
    assert sent == [b["session"], a["session"]]


def test_wrong_binding_never_gets_answer(questions, monkeypatch):
    h, (a, _, _), sent, _ = questions
    cmd = "svara "+a["report_id"]+" 007"
    with monkeypatch.context() as patch:
        patch.setitem(h.team.members[a["worker"]][1], "session", str(uuid4()))
        assert respond(h, cmd) == dict(error="FOREIGN_RECIPIENT")
    item = h.queue.work(a["task"])
    item["revision"] += 1
    h.queue.save_work(item)
    assert respond(h, cmd) == dict(error="QUESTION_SCOPE_CHANGED")
    assert not sent


def test_mismatched_history_is_never_retried(questions, monkeypatch):
    h, (a, _, _), sent, saved = questions
    cmd = "svara "+a["report_id"]+" 007"
    original = inputs.run_turn

    def wrong(*args, **kw):
        original(*args, **kw)
        saved[a["session"]]["turns"][0]["items"][1]["text"] = '{"answer":"7"}'

    monkeypatch.setattr(inputs, "run_turn", wrong)
    for _ in range(2):
        assert respond(h, cmd) == {"error": "INPUT_ACK_UNVERIFIED"}
    assert sent == [a["session"]]
    assert h.queue.work(a["task"])["phase"] == "NEEDS_INPUT"
