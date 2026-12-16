"""A Coordinator suggests content. The host chooses IDs, scope and execution authority."""

import re
from typing import Literal

from pydantic import BaseModel, ConfigDict, model_validator

from orchestrator.domain.assignment import checked_path


class Proposal(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True, strict=True)


class Resource(Proposal):
    kind: Literal["path", "api", "schema", "build", "test"]
    access: Literal["read", "write", "rename", "delete", "generate", "extend"]
    name: str
    destination: str

    @model_validator(mode="after")
    def check(self):
        if self.kind != "path" and self.access not in {"read", "write"}:
            raise ValueError("file operation on named resource")
        if (self.access == "rename") != bool(self.destination):
            raise ValueError("rename requires two paths")
        if self.access == "extend":
            checked_path(self.name)
            if (not re.fullmatch(r"[a-zA-Z0-9_-][a-zA-Z0-9_./-]{0,199}", self.name)
                    or any(p.startswith(".") for p in self.name.split("/"))):
                raise ValueError("invalid optional path")
        if not self.name.strip() or max(len(self.name), len(self.destination)) > 240:
            raise ValueError("invalid resource name")
        return self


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
    resources: tuple[Resource, ...]
    exclusive: bool

    @model_validator(mode="before")
    @classmethod
    def legacy(cls, value):
        # Schema-6 plans predating resource declarations are always serial.
        if not isinstance(value, dict):
            return value
        fields = dict(value)
        if not {"resources", "exclusive"} & fields.keys():
            fields.update(resources=(), exclusive=True)
        for key in ("acceptance", "files", "depends_on", "resources"):
            if isinstance(fields.get(key), list):
                fields[key] = tuple(fields[key])
        return fields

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
        if len(self.resources) > 64 or (self.kind == "analysis" and any(
                r.access != "read" for r in self.resources)):
            raise ValueError("invalid access declaration")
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
