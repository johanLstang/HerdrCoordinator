"""Resolve each path relative to the verified project root before scheduling."""

import os
import stat
from pathlib import Path

from orchestrator.application.project_order import OrderError, require
from orchestrator.application.project_start import discover
from orchestrator.domain.project_resources import path_key, scope


def aliases(root, name):
    path_key(name)
    path = root
    remaining = list(Path(name).parts)
    links = 0
    while remaining:
        part = remaining.pop(0)
        if part == "..":
            require(path != root, "UNSAFE_RESOURCE_LINK")
            path = path.parent
            continue
        path = path / part
        path_key(path.relative_to(root).as_posix())
        if path.is_symlink():
            raw = Path(os.readlink(path))
            links += 1
            require(not raw.is_absolute() and links <= 40, "UNSAFE_RESOURCE_LINK")
            remaining[:0] = raw.parts
            path = path.parent
            continue
        if os.path.lexists(path):
            meta = path.lstat()
            require(stat.S_ISDIR(meta.st_mode) or (
                not remaining and stat.S_ISREG(meta.st_mode) and meta.st_nlink == 1),
                "UNSAFE_RESOURCE_FILE")
    require(path != root, "UNSAFE_RESOURCE_LINK")
    return {name, path.relative_to(root).as_posix()}


def resolve(host, task, *, references=()):
    reg = host.project.registration
    require(host.root == Path(reg.repository.root)
            and discover(host.root).registration == reg, "PROJECT_CHANGED")
    try:
        return scope(reg.project_id, task, lambda n: aliases(host.root, n), references=references)
    except OrderError:
        raise
    except (OSError, RuntimeError, ValueError):
        raise OrderError("UNSAFE_RESOURCE") from None


def preview(host, outline):
    scopes = {task.key: resolve(host, task) for task in outline.tasks}
    seen, blockers = {}, []
    for key, current in scopes.items():
        for other, earlier in seen.items():
            resource = current.conflict(earlier)
            if resource:
                blockers.append(dict(task=key, owner=other, resource=resource))
        seen[key] = current
    return dict(scopes={k: v.fields() for k, v in scopes.items()}, conflicts=blockers)
