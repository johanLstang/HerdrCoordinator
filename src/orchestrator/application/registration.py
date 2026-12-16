"""First registration and revalidation using the operator's TeamPlayer connection."""

import os
import re
import shlex
import tempfile
import tomllib
from pathlib import Path
from uuid import UUID, uuid4

from pydantic import ValidationError, field_validator

from orchestrator.adapters.project_memory import MEMORY, ensure_untracked, exclude, publish
from orchestrator.adapters.teamplayer_mcp import (
    OperatorHeaders,
    TeamPlayerError,
    teamplayer_connection,
)
from orchestrator.application.git_guide import save
from orchestrator.application.project_start import DiscoveryError, Registration, discover, private
from orchestrator.domain.worker_contracts import ID, Contract, ContractError, object_from_json
from orchestrator.process_lock import Level, process_lock


class Verification(Contract):
    argv: tuple[ID, ...]
    cwd: str

    @field_validator("argv")
    @classmethod
    def validate_argv(cls, args):
        if not args or any(re.search(
            r"(?i)(://|password|token(?:=|$)|bearer|api[_-]?key|secret(?:=|$)|^sk-|^gh[pousr]_)",
            arg
        ) for arg in args):
            raise ValueError("specify local command without credentials")
        return args

    @field_validator("cwd")
    @classmethod
    def at_root(cls, value):
        if value != ".":
            raise ValueError("worktree root required")
        return value


async def choices(adapter):
    me = await adapter.read("get_me", {})
    rows = await adapter.read("list_projects", {})
    try:
        user = UUID(me["userId"])
        projects = {UUID(p["projectId"]): p["name"] for p in rows if p["access"] == "Write"}
        if len({UUID(p["projectId"]) for p in rows}) != len(rows) or not projects:
            raise ValueError
        if any(not isinstance(name, str) or not name.strip() for name in projects.values()):
            raise ValueError
        return user, projects
    except (AttributeError, TypeError, KeyError, ValueError):
        raise DiscoveryError("TEAMPLAYER_WRITE_REQUIRED") from None


def _load(path, model):
    private(path)
    try:
        with os.fdopen(os.open(path, os.O_RDONLY | os.O_NOFOLLOW)) as source:
            data = source.read(65537)
        object_from_json(data)
        return model.model_validate_json(data)
    except (ValidationError, UnicodeError, ContractError):
        raise DiscoveryError("REGISTRATION_INVALID") from None


def _validate_tree(memory):
    private(memory, directory=True)
    allowed = {"project.json", "verification.json", "decisions", "runtime", "evidence",
               "state.sqlite3", "state.sqlite3-wal", "state.sqlite3-shm", "state.sqlite3-journal"}
    for required in ("runtime", "decisions", "evidence"):
        if not (memory / required).exists():
            raise DiscoveryError("PROJECT_MEMORY_INCOMPLETE")
    for child in memory.iterdir():
        if child.name not in allowed:
            raise DiscoveryError("PROJECT_MEMORY_UNKNOWN_ITEM")
        try:
            private(child, directory=child.name in {"decisions", "runtime", "evidence"})
        except FileNotFoundError:
            # SQLite removes these transient files on transaction/connection close.
            if child.name not in {
                "state.sqlite3-journal", "state.sqlite3-wal", "state.sqlite3-shm"
            }:
                raise


async def register(project, target, adapter, *, ask=input, show=print):
    if not project.repository or not target:
        raise DiscoveryError("GIT_REQUIRED")
    user, boards = await choices(adapter)
    repo = project.repository
    if project.registration and (project.registration.user_id != user or
                                 project.registration.teamplayer_project_id not in boards):
        raise DiscoveryError("REGISTRATION_MISMATCH")
    root, common = Path(repo.root), Path(repo.common)
    memory = root / MEMORY
    staged = common / "herdr-registration-v1"
    busy = DiscoveryError("REGISTRATION_BUSY")
    with process_lock(common / "herdr-registration.lock", Level.PROJECT,
                      busy=busy, unavailable=busy, wait=10 if project.registration else 0):
        if discover(project.directory) != project:
            raise DiscoveryError("PROJECT_CHANGED")
        ensure_untracked(root, target)
        if project.registration and os.path.lexists(staged):
            raise DiscoveryError("AMBIGUOUS_REGISTRATION")
        location = memory if project.registration else staged
        if os.path.lexists(location):
            _validate_tree(location)
            record = _load(location / "project.json", Registration)
            verify = _load(location / "verification.json", Verification)
            if (record.repository != repo or record.target_branch != target
                    or record.teamplayer_project_id not in boards or record.user_id != user
                    or (project.registration and project.registration != record)):
                raise DiscoveryError("REGISTRATION_MISMATCH")
        else:
            show(f"TeamPlayer-konto {user}. Välj projekt med Write.")
            for number, name in enumerate(boards.values(), 1):
                show(f"{number}. {name!r}")
            selection = ask("Projektnummer eller tomt för avbrott > ").strip()
            if not selection:
                return None
            if selection not in {str(n) for n in range(1, len(boards)+1)}:
                raise DiscoveryError("PROJECT_CHOICE_INVALID")
            board = list(boards)[int(selection)-1]
            command = ask("Lokalt testkommando utan hemligheter (från reporoten) > ")
            if not command.strip():
                return None
            try:
                verify = Verification(version=1, cwd=".", argv=tuple(shlex.split(command)))
            except ValueError:
                raise DiscoveryError("VERIFICATION_COMMAND_INVALID") from None
            record = Registration(version=1, project_id=uuid4(), repository=repo,
                                  teamplayer_project_id=board, user_id=user, target_branch=target)
            show(f"Projekt {boards[board]!r} ({board}), repo {str(root)!r}, "
                 f"mål {target!r}, prov {verify.argv!r}")
            if ask("Spara lokalt? [ja/nej] > ").strip().lower() != "ja":
                return None

        # User or grant can change while the operator is answering.
        fresh_user, fresh_boards = await choices(adapter)
        selected = record.teamplayer_project_id
        if user != fresh_user or fresh_boards.get(selected) != boards[selected]:
            raise DiscoveryError("TEAMPLAYER_ACCESS_CHANGED")
        if discover(project.directory) != project:
            raise DiscoveryError("PROJECT_CHANGED")
        git = ensure_untracked(root, target)
        if not project.registration and not os.path.lexists(staged):
            # A crash while preparing files can leave a private scratch directory,
            # never a partially visible registration. Publish only complete choices.
            scratch = Path(tempfile.mkdtemp(dir=common, prefix="herdr-prepare-"))
            save(scratch / "project.json", record.model_dump(mode="json"))
            save(scratch / "verification.json", verify.model_dump(mode="json"))
            for part in ("runtime", "evidence", "decisions"):
                (scratch / part).mkdir(mode=0o700)
            publish(scratch, staged)
        exclude(git)
        if not project.registration:
            _validate_tree(staged)
            if (_load(staged / "project.json", Registration) != record
                    or _load(staged / "verification.json", Verification) != verify):
                raise DiscoveryError("STAGED_REGISTRATION_CHANGED")
            publish(staged, memory)
        result = discover(project.directory)
        if result.registration != record:
            raise DiscoveryError("REGISTRATION_CHANGED")
        return result


def operator_connection(*, writable=False):
    try:
        config = Path(os.environ.get("CODEX_HOME", Path.home() / ".codex")) / "config.toml"
        settings = tomllib.loads(config.read_text())["mcp_servers"]["teamplayer"]
        auth = OperatorHeaders(
            command=tuple(shlex.split(settings.get("http_headers_helper", ""))),
            bearer_env=settings.get("bearer_token_env_var"),
        )
        return teamplayer_connection(settings["url"], auth, writable=writable)
    except (KeyError, OSError, TypeError, ValueError):
        raise DiscoveryError("TEAMPLAYER_CONNECTION_CONFIG_INVALID") from None


async def onboard(project, target):
    try:
        async with operator_connection() as adapter:
            return await register(project, target, adapter)
    except (TeamPlayerError, KeyError, OSError, TypeError, ValueError):
        raise DiscoveryError("TEAMPLAYER_REGISTRATION_FAILED") from None
