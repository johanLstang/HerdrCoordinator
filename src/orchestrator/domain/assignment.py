"""V2 protocol version 1. No field in a message grants permission."""

from pathlib import PurePosixPath
from typing import Annotated, Literal

from pydantic import Field, field_validator

from orchestrator.domain.models import Commit
from orchestrator.domain.worker_contracts import ID, Contract, Text


def checked_path(value: str) -> str:
    path = PurePosixPath(value)
    if (
        not path.parts or path.is_absolute() or str(path) != value
        or any(part in {"..", ".git", "AgentCoordinator"} for part in path.parts)
        or "\\" in value or "\x00" in value
    ):
        raise ValueError("relative project file required")
    return value


class AssignmentRef(Contract):
    project_id: ID
    epoch: ID
    session_id: ID
    task_run_id: ID
    revision: Annotated[int, Field(gt=0)]


class Assignment(Contract):
    kind: Literal["assignment"]
    ref: AssignmentRef
    worktree_id: ID
    files: tuple[Text, ...]
    instruction: Text

    @field_validator("files")
    @classmethod
    def allowed_paths(cls, files):
        if len(set(files)) != len(files):
            raise ValueError("duplicate file")
        return tuple(checked_path(path) for path in files)


class Report(Contract):
    kind: Literal["report"]
    ref: AssignmentRef
    report_id: ID
    status: Literal["READY_FOR_REVIEW", "BLOCKED", "NEEDS_INPUT"]
    summary: Text
    files_changed: tuple[Text, ...]
    commit: Commit | None = None
    tests: tuple[Text, ...]
    limitations: tuple[Text, ...]


class Receipt(Contract):
    kind: Literal["receipt"]
    ref: AssignmentRef
    report_id: ID
    digest: Annotated[str, Field(pattern="^[0-9a-f]{64}$")]
