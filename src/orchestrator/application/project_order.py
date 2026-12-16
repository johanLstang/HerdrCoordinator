"""An explicit operator order bounds every V2 pilot board interaction."""

import re
import shlex
from dataclasses import asdict, dataclass
from uuid import UUID

from orchestrator.application.registration import choices
from orchestrator.domain.assignment import checked_path


class OrderError(RuntimeError):
    pass


def require(condition, reason):
    if not condition:
        raise OrderError(reason)


@dataclass(frozen=True)
class Order:
    project: str
    epic: str
    task: str
    version: int
    base: str
    files: tuple[str, ...]

    @classmethod
    def parse(cls, line, project):
        action, epic, task, version, base, *files = shlex.split(line)
        require(action == "kör" and version.isdecimal() and int(version) > 0
                and re.fullmatch("[0-9a-f]{40}", base), "INVALID_ORDER")
        require(0 < len(files) <= 16 and len(set(files)) == len(files), "INVALID_FILES")
        for path in files:
            checked_path(path)
            require(re.fullmatch(r"[a-zA-Z0-9_-][a-zA-Z0-9_./-]{0,199}", path)
                    and all(not p.startswith(".") for p in path.split("/")), "UNSAFE_PATH")
        return cls(str(project), str(UUID(epic)), str(UUID(task)), int(version), base, tuple(files))

    def fields(self):
        return dict(asdict(self), files=list(self.files))


async def read_order(board, registration, order, queue, git, *, claimed=False):
    user, grants = await choices(board)
    project = str(registration.teamplayer_project_id)
    require(order.project == str(registration.project_id) and user == registration.user_id
            and registration.teamplayer_project_id in grants, "BOARD_MISMATCH")
    epics = await board.read("list_epics", dict(projectId=project, includeArchived=True))
    matches = [e for e in epics if e["id"] == order.epic]
    require(len(matches) == 1, "EPIC_UNKNOWN")
    epic = matches[0]
    require(epic["isArchived"] is False and epic["projectId"] == project
            and epic["status"] in {"Pending", "InProgress"}
            and order.project in epic["description"], "PILOT_EPIC_REQUIRED")
    task = await board.read("get_task", dict(projectId=project, taskId=order.task))
    require(task["isArchived"] is False and task["projectId"] == project
            and task["taskId"] == order.task and task["epicId"] == order.epic
            and order.project in task["description"] and task["acceptanceCriteria"]
            and task["executionOwnerKind"] == "User" and task["responsibleUserId"] == str(user),
            "TASK_NOT_OWNED")
    require((task["status"], task["version"]) ==
            (("InProgress", order.version+1) if claimed else ("Pending", order.version)),
            "TASK_STALE")
    for dep in task["dependencyTaskIds"]:
        previous = await board.read("get_task", dict(projectId=project, taskId=dep))
        proof = queue.work(dep)
        source = proof.get("merge") if proof else None
        if proof and proof.get("analysis"):
            from orchestrator.application.plan_analysis import validate_proof

            source = validate_proof(proof, git)
        require(previous["isArchived"] is False and previous["status"] == "Done"
                and previous["taskId"] == dep and previous["projectId"] == project
                and source
                and git.contains_commit("feature/epic-"+order.epic, source),
                "DEPENDENCY_UNVERIFIED")
    return epic, task


async def claim(board, registration, order, queue, git):
    project = str(registration.teamplayer_project_id)
    epic, task = await read_order(board, registration, order, queue, git)
    if epic["status"] == "Pending":
        await board.write("update_epic_status", dict(projectId=project, epicId=order.epic,
                                                    version=epic["version"], status="InProgress"))
        epic, task = await read_order(board, registration, order, queue, git)
    require(epic["status"] == "InProgress", "EPIC_NOT_ACTIVE")
    item = queue.work(order.task)
    item["claim_version"] = task["version"]
    queue.save_work(item)
    await board.write("update_task_status", {"request": dict(
        projectId=project, taskId=order.task, version=task["version"], status="InProgress",
        statusReason=f"V2 pilot {order.project}, run {queue.work(order.task)['run']}")})
    current, _ = await read_order(board, registration, order, queue, git, claimed=True)
    require(current["status"] == "InProgress", "EPIC_NOT_ACTIVE")
