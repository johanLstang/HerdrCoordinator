"""Canonical project-relative access sets, independent of worktree location."""

import re
import unicodedata
from dataclasses import asdict, dataclass
from typing import Literal
from uuid import UUID

from orchestrator.domain.assignment import checked_path


@dataclass(frozen=True, order=True)
class Claim:
    kind: Literal["path", "api", "schema", "build", "test", "project"]
    name: str
    write: bool


@dataclass(frozen=True)
class Scope:
    project: str
    claims: tuple[Claim, ...]

    def fields(self):
        return dict(project=self.project, claims=[asdict(c) for c in self.claims])

    def conflict(self, other):
        if self.project != other.project:
            return None
        for a in self.claims:
            for b in other.claims:
                if not (a.write or b.write):
                    continue
                if "project" in (a.kind, b.kind):
                    return "project:*"
                if a.kind != b.kind:
                    continue
                if a.name == b.name:
                    return f"{a.kind}:{a.name}"
                if a.kind == "path":
                    parent, child = sorted((a.name, b.name), key=len)
                    if child.startswith(parent+"/"):
                        return "path:"+parent
        return None


def canonical(name):
    value = unicodedata.normalize("NFKC", name).strip().casefold()
    if not value or any(unicodedata.category(c).startswith("C") for c in name):
        raise ValueError("invalid resource")
    return value


def path_key(name):
    raw = checked_path(name)
    value = checked_path(canonical(raw))
    if (re.match(r"^[a-z]:", value) or any(
            part in {".git", "agentcoordinator"} for part in value.split("/"))):
        raise ValueError("private or absolute path")
    return value


def scope(project, task, aliases, *, references=()):
    claims = set()

    def path(name, write):
        for alias in aliases(name):
            claims.add(Claim("path", path_key(alias), write))

    if task.exclusive or not task.files:
        claims.add(Claim("project", "*", True))
    for file in task.files:
        path(file, task.kind != "analysis")
    for name in references:
        path(name, False)
    for resource in task.resources:
        if resource.access == "extend":
            aliases(resource.name)
            continue
        if resource.kind == "path":
            path(resource.name, resource.access != "read")
            if resource.destination:
                path(resource.destination, True)
        else:
            name = canonical(resource.name)
            if not re.fullmatch(r"[\w][\w.:/-]*", name) or any(
                    part in {"", ".", ".."} for part in name.split("/")):
                raise ValueError("invalid named resource")
            claims.add(Claim(resource.kind, name, resource.access == "write"))
    return Scope(str(UUID(str(project))), tuple(sorted(claims)))
