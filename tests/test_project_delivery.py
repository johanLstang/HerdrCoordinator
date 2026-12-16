from contextlib import asynccontextmanager
from threading import Event
from uuid import uuid4

import pytest
from test_project_start import git, repo  # noqa: F401
from test_project_team import host, team  # noqa: F401

from orchestrator.application import project_delivery as delivery
from orchestrator.application.assignment_authority import AccessDenied
from orchestrator.application.project_order import OrderError


class Board:
    def __init__(self, reg):
        self.writes = []
        self.board, self.user = str(reg.teamplayer_project_id), str(reg.user_id)
        shared = dict(projectId=self.board, status="Pending", isArchived=False, version=1,
                      description=str(reg.project_id))
        self.epic = dict(shared, id=str(uuid4()))
        self.task = dict(shared, taskId=str(uuid4()), epicId=self.epic["id"], name="Task",
                         executionOwnerKind="User", responsibleUserId=self.user,
                         dependencyTaskIds=[], acceptanceCriteria=["Create a.py"])

    async def read(self, tool, args):
        if tool == "get_me":
            return {"userId": self.user}
        if tool == "list_projects":
            return [dict(projectId=self.board, name="Test", access="Write")]
        assert args["projectId"] == self.board
        if tool == "list_tasks":
            return {"projectId": self.board, "tasks": [self.task]}
        if tool == "list_epics":
            return [dict(self.epic)]
        if args["taskId"] != self.task["taskId"]:
            return dict(self.task, taskId=args["taskId"], status="Done")
        return dict(self.task)

    async def write(self, tool, args):
        self.writes.append(tool)
        target = self.epic if tool == "update_epic_status" else self.task
        values = args.get("request", args)
        assert values["version"] == target["version"]
        target.update(version=values["version"]+1, status=values["status"])


@pytest.fixture
def pilot(team, monkeypatch):  # noqa: F811
    instance, _, _ = team
    owner = instance.host
    owner.stop, owner.team = Event(), instance
    board = Board(owner.project.registration)

    @asynccontextmanager
    async def connect(writable=False):
        assert isinstance(writable, bool)
        yield board

    monkeypatch.setattr(delivery, "operator_connection", connect)
    monkeypatch.setattr(delivery, "verify", lambda *args: None)
    monkeypatch.setattr(delivery, "select_worker", lambda *args: "Worker-1")
    base = git(owner.root, "rev-parse", "HEAD").stdout.strip()
    line = f"kör {board.epic['id']} {board.task['taskId']} 1 {base} a.py"
    return owner, board, line


def test_same_request_before_and_after_ack_exactly_one_commit(pilot, monkeypatch):
    owner, board, line = pilot
    worker = []

    def act(member, instruction, bind, invoke):
        worker.append(member)
        turn = str(uuid4())
        bind(turn)
        item = owner.queue.work(board.task["taskId"])
        key = {"key": item["key"]}
        assert invoke(turn, "request_commit", key)["error"] == "WORKING_ACK_REQUIRED"
        assert "error" in invoke(turn, "working", {"correlation": "wrong"})
        with pytest.raises(OrderError):
            invoke("foreign", "working", {"correlation": item["correlation"]})
        assert invoke(turn, "working", {"correlation": item["correlation"]})["status"] == "WORKING"
        with pytest.raises(AccessDenied):
            invoke(turn, "write_file", {"path": "b.py", "content": "denied"})
        invoke(turn, "write_file", {"path": "a.py", "content": "x = 1\n"})
        assert invoke(turn, "verify_work", {})["exit_code"] == 0
        result = invoke(turn, "request_commit", key)
        assert result["commit"] and invoke(turn, "request_commit", key) == result

    monkeypatch.setattr(delivery, "run_turn", act)
    controller = delivery.Delivery(owner)
    result = controller.start(line)
    assert controller.start(line) == result
    assert len(worker) == 1 and board.writes == ["update_epic_status", "update_task_status"]
    assert git(owner.root, "rev-parse", result["commit"]+"^").stdout.strip() == line.split()[4]
    assert [s.run is not None for s in owner.team.slots.overview()] == [True, False, False]


@pytest.mark.parametrize("change", ["owner", "archive", "version", "dependency", "base",
                                    "project", "epic", "path"])
def test_invalid_order_allocates_nothing(pilot, change):
    owner, board, line = pilot
    if change == "owner":
        board.task["responsibleUserId"] = str(uuid4())
    if change == "archive":
        board.task["isArchived"] = True
    if change == "version":
        board.task["version"] += 1
    if change == "dependency":
        board.task["dependencyTaskIds"] = [str(uuid4())]
    if change == "base":
        git(owner.root, "commit", "--allow-empty", "-m", "move")
    if change == "project":
        board.task["description"] = "different pilot"
    if change == "epic":
        board.epic["isArchived"] = True
    if change == "path":
        line += " ../escape"
    with pytest.raises((OrderError, ValueError)):
        delivery.Delivery(owner).start(line)
    assert not board.writes
    assert owner.queue.work(board.task["taskId"]) is None
    assert not any(owner.team.slots.overview())
    assert len(git(owner.root, "worktree", "list").stdout.splitlines()) == 1
