from threading import Event
from uuid import uuid4

import pytest
from test_conversation import host, planning, repo, team  # noqa: F401
from test_plan_cards import scenario  # noqa: F401
from test_project_integration import Remote
from test_project_start import git

from orchestrator.application import plan_analysis, plan_cards, plan_execution
from orchestrator.application import project_delivery as delivery
from orchestrator.application import project_integration as integration
from orchestrator.application import project_review as review
from orchestrator.application.project_order import OrderError

execute = plan_execution.execute


@pytest.fixture
def program(scenario, monkeypatch):  # noqa: F811
    h, b, p = scenario
    h.stop = Event()
    monkeypatch.setattr(plan_execution, "execute", execute)
    a, second = p["tasks"]
    second.update(kind="tests", files=["checks.py"], worker="Worker-2")
    p["tasks"].extend([
        dict(a, key="C", title="Document", files=["guide.md"], kind="docs",
             worker="Worker-3", depends_on=["B"]),
        dict(a, key="D", title="Review", files=["report.py", "checks.py"], kind="analysis",
             depends_on=["C"]),
    ])
    remote = Remote(git(h.root, "rev-parse", "HEAD").stdout.strip())
    for module in (delivery, integration, review, plan_analysis):
        monkeypatch.setattr(module, "operator_connection", plan_cards.operator_connection)
        monkeypatch.setattr(module, "verify", lambda *a: None)
    for module in (integration, plan_execution):
        monkeypatch.setattr(module, "PullRequest", lambda *_: remote)
    monkeypatch.setattr(h.team, "confirm_inactive", lambda slot: True)

    async def write(tool, args):
        data = args.get("request", args)
        if tool == "update_epic_status":
            row = b.epics[0]
        else:
            row = next(r for r in b.tasks if r["taskId"] == data["taskId"])
        assert data["version"] == row["version"]
        row.update(status=data["status"], version=data["version"]+1)

    monkeypatch.setattr(b, "write", write, raising=False)

    def act(member, prompt, bind, invoke, **kw):
        turn = str(uuid4())
        bind(turn)
        if member is h.team.members["Coordinator"]:
            card = next(t for t in b.tasks if t["taskId"] in prompt)
            worker = p["tasks"][b.tasks.index(card)]["worker"]
            assert invoke(turn, "select_task", dict(worker=worker, task=card["taskId"]))[
                "worker"] == worker
            return
        slots = [slot for slot in h.team.slots.overview() if slot.run]
        assert len(slots) == 1
        item = h.queue.work(slots[0].task)
        invoke(turn, "working", {"correlation": item["correlation"]})
        path = item["order"]["files"][0]
        if path == "guide.md" and item["planned"]["findings"]:
            assert "report.py line 1" in prompt
        if path != "report.py":
            assert "x = 1" in prompt
        invoke(turn, "write_file", dict(path=path, content="x = 1\n"))
        result = invoke(turn, "request_commit", {"key": item["key"]})
        invoke(turn, "worker_report", dict(id=item["report_id"], status="READY_FOR_REVIEW",
                                           commit=result["commit"], tests="PASS",
                                           summary="Added x", files=path))

    def approved(member, prompt, *args, **kwargs):
        assert member == h.team.members["Coordinator"]
        assert "+x = 1" in prompt
        if "whole pilot" in prompt:
            assert "report.py line 1" in prompt and "plan_evidence" in prompt
        return dict(decision="APPROVED", criterion="0", note="Matches acceptance")

    def read_only(member, prompt, bind, invoke, **kwargs):
        assert "x = 1" in prompt and "checks.py" in prompt
        assert invoke("", "write_file", {}) == {"error": "READ_ONLY"}
        bind(str(uuid4()))
        if member == h.team.members["Coordinator"]:
            assert "report.py line 1" in prompt
            return dict(decision="APPROVED", note="Compared with both files")
        return {"criterion_1": "report.py line 1 sets x to 1, same as checks.py."}

    monkeypatch.setattr(delivery, "run_turn", act)
    monkeypatch.setattr(review, "run_turn", approved)
    monkeypatch.setattr(integration, "run_turn", approved)
    monkeypatch.setattr(plan_analysis, "run_turn", read_only)
    return h, b, p, remote


def test_four_orders_one_approval_and_replay(program, monkeypatch):
    h, b, p, remote = program
    draft = delivery.respond(h, "Planera ett uppdrag")
    p["tasks"][0]["acceptance"] = ["Set x"]
    plan = delivery.respond(h, "Ändra första kravet")
    assert delivery.respond(h, "kör planen "+draft["revision"])["error"] == "STALE_PLAN"
    assert not b.operations
    cmd = "kör planen "+plan["revision"]
    result = delivery.respond(h, cmd)
    assert "error" not in result, result
    assert result["delivery"]["phase"] == "DONE"
    assert all(t["status"] == "Done" for t in b.tasks) and b.epics[0]["status"] == "Done"
    assert all(not slot.run for slot in h.team.slots.overview())
    monkeypatch.setattr(remote, "publish", lambda *_: pytest.fail("second publish"))
    assert delivery.respond(h, cmd) == result
    assert remote.count == 1 and len(b.operations) == 5
    overview = delivery.respond(h, "status")["progress"]
    assert overview["D"]["analysis_review"]["decision"] == "APPROVED"
    assert overview["C"]["delivery"] == remote.target
    work = [h.queue.work(t["taskId"]) for t in b.tasks]
    assert [w["worker"] for w in work] == ["Worker-1", "Worker-2", "Worker-3", "Worker-1"]
    assert "commit" not in work[-1] and "merge" not in work[-1]
    assert work[-1]["analysis"]["source"] == work[2]["merge"]
    assert git(h.root, "rev-list", "--count", "HEAD").stdout.strip() == "8"
    assert delivery.respond(h, "planera ny epic")["number"] == 3


def test_interrupted_analysis_ack_resumes_without_commit(program, monkeypatch):
    h, b, _, remote = program
    command = "kör planen "+delivery.respond(h, "planera rapport")["revision"]
    write = b.write

    async def lost(tool, args):
        await write(tool, args)
        if b.tasks[-1]["status"] == "Done":
            raise TimeoutError

    monkeypatch.setattr(b, "write", lost)
    assert delivery.respond(h, command)["error"] == "TimeoutError"
    assert remote.count == 0 and b.epics[0]["status"] == "InProgress"
    assert h.team.slots.get(1).run
    monkeypatch.setattr(b, "write", write)
    assert delivery.respond(h, command)["delivery"]["phase"] == "DONE"
    assert remote.count == 1


def test_missing_analysis_scope_never_creates_cards(program):
    h, b, p, _ = program
    p["tasks"][-1]["files"] = []
    cmd = "kör planen "+delivery.respond(h, "planera rapport")["revision"]
    assert delivery.respond(h, cmd)["error"] == "UNRESOLVED_PLAN"
    assert not b.operations


def test_tampered_analysis_rejected(program, monkeypatch):
    h, b, _, remote = program
    command = "kör planen "+delivery.respond(h, "planera rapport")["revision"]
    finish = plan_execution.finish_analysis

    async def corrupt(owner, item):
        item["analysis"]["findings"]["criterion_1"] = "modified"
        with pytest.raises(OrderError, match="INVALID_ANALYSIS_PROOF"):
            await finish(owner, item)
        raise OrderError("STOPPED")

    monkeypatch.setattr(plan_execution, "finish_analysis", corrupt)
    assert delivery.respond(h, command)["error"] == "STOPPED"
    assert b.tasks[-1]["status"] == "InProgress" and remote.count == 0


def test_unknown_source_and_analysis_only_require_clarification(program):
    h, b, p, _ = program
    analysis = p["tasks"][-1]
    analysis.update(files=["absent.py"], depends_on=[])
    p["tasks"] = [analysis]
    response = delivery.respond(h, "planera ren analys")
    assert len(response["missing"]) == 2
    assert delivery.respond(h, "kör planen "+response["revision"])["error"] == "UNRESOLVED_PLAN"
    assert not b.operations


def test_changed_origin_prevents_decision(program, monkeypatch):
    h, b, p, _ = program
    revision = delivery.respond(h, "planera rapport")["revision"]
    monkeypatch.setattr(plan_execution, "repository", lambda h: "other/remote")
    assert delivery.respond(h, "kör planen "+revision)["error"] == "REMOTE_CHANGED"
    assert not b.operations and not h.queue.current_plan()["decision"]


def test_repository_checks_fetch_and_push_before_any_order(host):  # noqa: F811
    assert plan_execution.repository(host) is None
    git(host.root, "remote", "add", "origin", "https://github.com/sample/repo.git")
    assert plan_execution.repository(host) == "sample/repo"
    git(host.root, "remote", "set-url", "--push", "origin", "git@github.com:sample/other.git")
    with pytest.raises(OrderError, match="REMOTE_CHANGED"):
        plan_execution.repository(host)


def test_documentation_can_depend_on_reviewed_analysis(program):
    h, b, p, remote = program
    a, tests, docs, analysis = p["tasks"]
    analysis["depends_on"] = ["B"]
    docs["depends_on"] = ["D"]
    p["tasks"] = [a, tests, analysis, docs]
    cmd = "kör planen "+delivery.respond(h, "planera med rapportfil")["revision"]
    result = delivery.respond(h, cmd)
    assert "error" not in result, result
    assert remote.count == 1
    work = h.queue.work(b.tasks[-1]["taskId"])
    assert work["planned"]["findings"]["D"] == result["delivery"]["analyses"]["D"]
