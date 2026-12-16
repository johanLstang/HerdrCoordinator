"""Git operations available before a repository can have a GitAdapter."""

import re
import subprocess
from pathlib import Path

from orchestrator.adapters.bounded_process import run_command
from orchestrator.adapters.git import GitAdapter, GitError


def source(value: str) -> str:
    """Never put tokens or an arbitrary Git remote helper on the command line."""
    if value.startswith("/") and Path(value).is_dir():
        return str(Path(value).resolve(strict=True))
    if re.fullmatch(r"git@[a-zA-Z0-9.-]+:[a-zA-Z0-9._/-]+", value):
        return value
    if re.fullmatch(r"(?:https://|ssh://git@)[a-zA-Z0-9.-]+(?::[0-9]+)?/[a-zA-Z0-9._/-]+", value):
        return value
    raise GitError("USE_LOCAL_PATH_OR_CREDENTIAL_FREE_URL")


def prepare_repository(directory: Path, action: str, remote: str | None):
    if (directory / ".git").exists() or (directory / ".git").is_symlink():
        raise GitError("GIT_TARGET_CHANGED")
    if action == "init" and remote is None:
        args = ["init", "--template=", "-b", "main", "."]
    elif action == "clone" and remote and not any(directory.iterdir()):
        args = ["clone", "--template=", "--no-local", "--", source(remote), "."]
    else:
        raise GitError("UNSAFE_GIT_SETUP")
    env = GitAdapter._environment()
    env["GIT_ALLOW_PROTOCOL"] = "file" if remote and remote.startswith("/") else "https:ssh"
    try:
        proc = run_command(
            GitAdapter._command(*args), timeout=120, cwd=directory, env=env,
            stdin=subprocess.DEVNULL, capture_output=True,
        )
    except (OSError, subprocess.TimeoutExpired):
        raise GitError("GIT_SETUP_UNKNOWN") from None
    if proc.returncode:
        raise GitError("GIT_SETUP_UNKNOWN")
