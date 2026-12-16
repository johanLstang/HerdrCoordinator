from contextlib import asynccontextmanager
from threading import Event
from uuid import uuid4

import pytest
from test_project_start import git, repo  # noqa: F401
from test_project_team import host, team  # noqa: F401

from orchestrator.application import conversation
from orchestrator.application.project_delivery import respond
from orchestrator.application.project_order import OrderError
from orchestrator.domain.project_plan import Outline


def outline(criterion="Return status"):
    return dict(title="Status", goal="Count", existing_epic="", questions=[], tasks=[
        dict(key="A", title="Implementation", kind="code", result="Totals",
             acceptance=[criterion], files=["report.py"], depends_on=[], worker="Worker-1",
             priority="High", verification="unittest", existing_task=""),
    ])


@pytest.fixture
def planning(team, monkeypatch):  # noqa: F811
    monkeypatch.setattr("orchestrator.application.plan_execution.repository", lambda h: "org/test")
    monkeypatch.setattr("orchestrator.application.plan_execution.execute", lambda *args: None)
    instance, launched, live = team
    owner = instance.host
    owner.team = instance
    instance.reconcile(Event())
    reg = owner.project.registration
    board_id = str(reg.teamplayer_project_id)
    calls = []

    class Reader:
        async def read(self, tool, args):
            calls.append(tool)
            return {"get_me": {"userId": str(reg.user_id)},
                    "list_projects": [dict(projectId=board_id, name="Test", access="Write")],
                    "list_epics": [], "list_tasks": dict(projectId=board_id, tasks=[])}[tool]

    @asynccontextmanager
    async def open_board():
        yield Reader()

    def propose(member, prompt, *args, **kwargs):
        assert member == instance.members["Coordinator"]
        calls.append("draft")
        return outline("Handle empty" if "hantera tom lista" in prompt else "Return status")

    monkeypatch.setattr(conversation, "operator_connection", open_board)
    monkeypatch.setattr(conversation, "verify", lambda *args: None)
    monkeypatch.setattr(conversation, "run_turn", propose)
    return owner, calls, launched


def test_status_and_ambiguous_intent_are_read_only(planning):
    owner, calls, launched = planning
    changes = owner.queue.db.total_changes
    assert respond(owner, "Vad pågår?")["plan"] is None
    for text in ("ok", "Kan du planera något?", "kör planen", "Planera mer?"):
        assert "förtydliga" in respond(owner, text)
    assert owner.queue.db.total_changes == changes
    assert calls == ["get_me", "list_projects", "list_epics", "list_tasks"]
    assert len(launched) == 4 and all(s.run is None for s in owner.team.slots.overview())


def test_amended_plan_bound_to_current_project_revision(planning, monkeypatch):
    from unittest.mock import AsyncMock

    monkeypatch.setattr("orchestrator.application.plan_cards.register_cards",
                        AsyncMock(return_value={}))
    owner, calls, launched = planning
    first = respond(owner, "Planera en rapport")
    assert first["plan"]["tasks"][0]["acceptance"] == ["Return status"]
    second = respond(owner, "Ändra hantera tom lista")
    assert first["revision"] != second["revision"] and second["number"] == 2
    assert second["plan"]["tasks"][0]["acceptance"] == ["Handle empty"]
    assert second["plan"]["tasks"][0]["worker"] == "Worker-1"
    for stale in (first["revision"], str(uuid4())):
        assert respond(owner, "kör planen "+stale) == {"error": "STALE_PLAN"}
    assert owner.queue.current_plan()["decision"] is None
    command = "kör planen "+second["revision"]
    approved = respond(owner, command)
    assert approved["decision"]["revision"] == second["revision"]
    assert approved["decision"]["project"] == second["project"]
    assert respond(owner, command) == approved
    assert len(launched) == 4 and calls.count("draft") == 2
    assert respond(owner, "ändra mer")["error"] == "NO_EDITABLE_PLAN"


def test_changed_base_and_foreign_decision(planning):
    owner, _, _ = planning
    first = respond(owner, "Planera en rapport")
    assert first["plan"]["tasks"][0]["acceptance"] == ["Return status"]
    git(owner.root, "commit", "--allow-empty", "-m", "changed")
    with pytest.raises(OrderError, match="CONTEXT_CHANGED"):
        conversation.decide(owner, first["revision"])
    with owner.queue.transaction() as db:
        db.execute("UPDATE plans SET document=replace(document,?,?)",
                   (first["project"], str(uuid4())))
    with pytest.raises(OrderError, match="STALE_PLAN"):
        conversation.decide(owner, first["revision"])


def test_missing_scope_or_questions_prevent_execution(planning, monkeypatch):
    owner, _, _ = planning
    proposal = outline()
    proposal["tasks"][0]["files"] = []
    proposal["questions"] = ["Vilken fil?"]
    monkeypatch.setattr(conversation, "run_turn", lambda *a, **k: proposal)
    plan = respond(owner, "planera utan fil")
    assert len(plan["missing"]) == 2
    assert respond(owner, "kör planen "+plan["revision"])["error"] == "UNRESOLVED_PLAN"


def test_bad_proposal_or_suspicious_context_denied(planning):
    owner, _, _ = planning
    proposal = outline()
    proposal["tasks"][0]["depends_on"] = ["A"]
    import json
    with pytest.raises(ValueError):
        Outline.model_validate_json(json.dumps(proposal))
    assert respond(owner, "planera token=example")["error"] == "SENSITIVE_CONTEXT"
