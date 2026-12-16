"""A Coordinator suggests content. The host chooses IDs, scope and execution authority."""

import re
from typing import Literal

from pydantic import BaseModel, ConfigDict, model_validator

from orchestrator.domain.assignment import checked_path


class Proposal(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True, strict=True)


class ProposedTask(Proposal):
    key: str
    title: str
    kind: Literal["code", "tests", "docs", "analysis"]
    result: str
    acceptance: tuple[str, ...]
    files: tuple[str, ...]
    depends_on: tuple[str, ...]
    worker: Literal["Worker-1", "Worker-2", "Worker-3"]
    priority: Literal["High", "Medium", "Low"]
    verification: str
    existing_task: str

    @model_validator(mode="after")
    def check(self):
        if not re.fullmatch(r"[a-zA-Z0-9_-]{1,32}", self.key):
            raise ValueError("invalid key")
        if (not self.acceptance or len(self.title) > 160 or len(self.files) > 16
                or len(set(self.files)) != len(self.files)
                or len(set(self.depends_on)) != len(self.depends_on)):
            raise ValueError("invalid task")
        for value in (self.title, self.result, self.verification, *self.acceptance):
            if not value.strip() or len(value) > 2048:
                raise ValueError("incomplete task")
        for path in self.files:
            checked_path(path)
            if (not re.fullmatch(r"[a-zA-Z0-9_-][a-zA-Z0-9_./-]{0,199}", path)
                    or any(p.startswith(".") for p in path.split("/"))):
                raise ValueError("unsafe scope")
        return self


class Outline(Proposal):
    title: str
    goal: str
    existing_epic: str
    tasks: tuple[ProposedTask, ...]
    questions: tuple[str, ...]

    @model_validator(mode="after")
    def check(self):
        if (not self.title.strip() or len(self.title) > 160 or not self.goal.strip()
                or len(self.goal) > 2048 or len(self.tasks) > 32):
            raise ValueError("invalid proposal")
        keys = set()
        for task in self.tasks:
            if task.key in keys or not set(task.depends_on) <= keys:
                raise ValueError("tasks must be in dependency order")
            keys.add(task.key)
        return self

    def missing(self):
        missing = list(self.questions)
        if not self.tasks:
            missing.append("Ange ett konkret uppdrag.")
        if self.tasks and all(task.kind == "analysis" for task in self.tasks):
            missing.append("Ange en dokumentationsuppgift med rapportfil för leverans via PR.")
        for task in self.tasks:
            if not task.files:
                missing.append(f"Ange filområde eller analyskällor för {task.key}.")
        return missing
