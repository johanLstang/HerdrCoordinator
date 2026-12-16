import asyncio
from contextlib import asynccontextmanager
from copy import deepcopy
from uuid import uuid4

import pytest
from test_conversation import host, outline, planning, repo, team  # noqa: F401
from test_teamplayer_writer import writer

from orchestrator.adapters.teamplayer_mcp import TeamPlayerError
from orchestrator.application import conversation, plan_cards
from orchestrator.application.project_delivery import respond


class Board:
    def __init__(self, reg):
        self.pid = str(reg.teamplayer_project_id)
        self.user = str(reg.user_id)
        self.epics, self.tasks, self.operations = [], [], []
        self.loss = 0

    async def read(self, tool, args):
        if tool == "get_task":
            return deepcopy(next(t for t in self.tasks if t["taskId"] == args["taskId"]))
        return deepcopy({"get_me": {"userId": self.user},
                         "list_projects": [dict(projectId=self.pid, name="Test", access="Write")],
                         "list_epics": self.epics,
                         "list_tasks": dict(projectId=self.pid, tasks=self.tasks)}[tool])

    async def create_plan_card(self, name, args):
        assert args["idempotencyKey"] not in self.operations
        self.operations.append(args.pop("idempotencyKey"))
        if name == "create_epic":
            row = dict(args, id=str(uuid4()), version=1, isArchived=False)
            self.epics.append(row)
        else:
            assert name == "create_task"
            req = args["request"]
            row = dict(req, version=1, status="Pending", isArchived=False, taskId=str(uuid4()),
                       dependencyTaskIds=req["dependsOnTaskIds"], priority=2)
            self.epics[0]["version"] += 1
            self.tasks.append(row)
        if self.loss == len(self.operations):
            raise TimeoutError
        return row


@pytest.fixture
def scenario(planning, monkeypatch):  # noqa: F811
    h, _, _ = planning
    board = Board(h.project.registration)
    proposal = outline()
    first = proposal["tasks"][0]
    proposal["tasks"].append(dict(first, key="B", title="Verify", depends_on=["A"]))

    @asynccontextmanager
    async def connect(**kwargs):
        yield board

    monkeypatch.setattr(conversation, "operator_connection", connect)
    monkeypatch.setattr(plan_cards, "operator_connection", connect)
    monkeypatch.setattr(conversation, "run_turn", lambda *a, **k: proposal)
    return h, board, proposal


def order(h):
    return "kör planen "+respond(h, "planera räknare")["revision"]


@pytest.mark.parametrize("loss", [1, 2, 3])
def test_recover_after_each_write_and_recheck_versions(scenario, loss):
    h, b, _ = scenario
    command = order(h)
    b.loss = loss
    assert respond(h, command)["error"] == "TimeoutError"
    saved = h.queue.cards(command.split()[-1])
    assert len(saved) == loss and sum(r["remote"] is None for r in saved.values()) == 1
    result = respond(h, command)
    assert result["cards"]["@epic"]["version"] == 3
    assert respond(h, command) == result
    assert len(b.operations) == 3 and b.tasks[1]["dependencyTaskIds"] == [b.tasks[0]["taskId"]]
    b.tasks[0]["version"] += 1
    assert respond(h, command)["error"] == "VERSION_CONFLICT"
    assert len(b.operations) == 3


@pytest.mark.parametrize("change", ["owner", "board", "parent", "description", "archived"])
def test_drift_stops_before_next_write(scenario, change):
    h, b, _ = scenario
    command = order(h)
    b.loss = 2
    assert respond(h, command)["error"] == "TimeoutError"
    if change == "owner":
        b.tasks[0]["responsibleUserId"] = str(uuid4())
    elif change == "board":
        b.tasks[0]["projectId"] = str(uuid4())
    elif change == "parent":
        b.epics[0]["version"] += 1
    elif change == "description":
        b.tasks[0]["description"] += " external"
    else:
        b.tasks[0]["isArchived"] = True
    assert respond(h, command)["error"] in {
        "TASK_NOT_OWNED", "WRONG_BOARD", "VERSION_CONFLICT", "DESCRIPTION_CHANGED", "CARD_CHANGED"}
    assert len(b.operations) == 2


def test_reuse_explicit_existing_cards_and_link_new_child(scenario):
    h, b, p = scenario
    epic = dict(id=str(uuid4()), name=p["title"], status="Pending", version=4,
                isArchived=False, projectId=b.pid,
                description=str(h.project.registration.project_id)+" Count")
    b.epics.append(epic)
    p["existing_epic"] = epic["id"]
    task = dict(taskId=str(uuid4()), epicId=epic["id"], projectId=b.pid, isArchived=False,
                name="Implementation", status="Pending", version=3, taskType="Task",
                priority=2, description=epic["description"]+" Totals", dependencyTaskIds=[],
                executionOwnerKind="User", responsibleUserId=b.user,
                acceptanceCriteria=["Return status"])
    b.tasks.append(task)
    p["tasks"][0]["existing_task"] = task["taskId"]
    command = order(h)
    result = respond(h, command)
    assert result["cards"]["A"] == {"remote": task["taskId"], "version": 3}
    assert len(b.operations) == 1 and respond(h, command) == result


def test_same_title_requires_disambiguation(scenario):
    h, b, p = scenario
    for _ in range(2):
        b.epics.append(dict(id=str(uuid4()), name=p["title"], status="Pending", version=1,
                            isArchived=False, projectId=b.pid, description="Other project"))
    result = respond(h, order(h))
    assert all(e["id"] in result["error"] for e in b.epics)
    assert not b.operations


def test_v2_creation_requires_verified_schema():
    adapter, client = writer()
    del adapter._catalog["create_task"]
    with pytest.raises(TeamPlayerError, match="UNVERIFIED"):
        asyncio.run(adapter.create_plan_card("create_task", {}))
    client.call_tool.assert_not_called()


@pytest.mark.parametrize("index", [0, 1, 2])
def test_retry_before_creation_uses_original_key(scenario, index, monkeypatch):
    h, board, _ = scenario
    command = order(h)
    attempted = []
    create = board.create_plan_card

    async def cut(name, args):
        attempted.append(args["idempotencyKey"])
        if len(attempted) == index + 1:
            raise TimeoutError
        return await create(name, args)

    monkeypatch.setattr(board, "create_plan_card", cut)
    assert respond(h, command)["error"] == "TimeoutError"
    assert len(board.operations) == index
    result = respond(h, command)
    assert "cards" in result and respond(h, command) == result
    assert len(board.operations) == 3 and attempted[index] == board.operations[index]
    assert len(board.epics) == 1 and len(board.tasks) == 2
