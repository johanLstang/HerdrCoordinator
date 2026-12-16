"""Read-only V2 project discovery. No nested session or implicit registration."""

import asyncio
import json
import os
import stat
from dataclasses import dataclass
from pathlib import Path
from uuid import UUID

from pydantic import ValidationError

from orchestrator.adapters.git import GitAdapter, GitError
from orchestrator.adapters.herdr import HerdrError, current_panel
from orchestrator.domain.worker_contracts import ID, Contract, ContractError, object_from_json


class DiscoveryError(RuntimeError):
    pass


class RepositoryIdentity(Contract):
    root: str
    common: str
    device: int
    inode: int


class Registration(Contract):
    project_id: UUID
    repository: RepositoryIdentity
    teamplayer_project_id: UUID
    user_id: UUID
    target_branch: ID


@dataclass(frozen=True)
class Project:
    directory: Path
    worktree: Path | None = None
    repository: RepositoryIdentity | None = None
    registration: Registration | None = None

    @property
    def status(self):
        if not self.repository:
            return "GIT_REQUIRED"
        return "REGISTERED" if self.registration else "REGISTRATION_REQUIRED"


def private(path, directory=False):
    mode = path.lstat()
    correct_kind = stat.S_ISDIR(mode.st_mode) if directory else stat.S_ISREG(mode.st_mode)
    if (not correct_kind or mode.st_uid != os.getuid() or mode.st_mode & 0o077
            or (not directory and mode.st_nlink != 1)):
        raise DiscoveryError("PROJECT_MEMORY_UNSAFE")


def read_registration(repo):
    memory = Path(repo.root) / "AgentCoordinator"
    if not os.path.lexists(memory):
        return None
    private(memory, directory=True)
    file = memory / "project.json"
    if not os.path.lexists(file):
        raise DiscoveryError("PROJECT_MEMORY_UNRECOGNIZED")
    private(file)
    try:
        with os.fdopen(os.open(file, os.O_RDONLY | os.O_NOFOLLOW)) as source:
            text = source.read(65537)
        object_from_json(text)
        record = Registration.model_validate_json(text)
    except (ValidationError, UnicodeError, ContractError, OSError):
        raise DiscoveryError("PROJECT_REGISTRATION_INVALID") from None
    if record.repository != repo:
        raise DiscoveryError("PROJECT_IDENTITY_CHANGED")
    return record


def discover(directory: Path) -> Project:
    directory = directory.resolve(strict=True)
    root = next((p for p in (directory, *directory.parents)
                 if os.path.lexists(p / ".git")), None)
    if root is None:
        if any(os.path.lexists(p / "AgentCoordinator") or
               ((p / "HEAD").is_file() and (p / "objects").is_dir())
               for p in (directory, *directory.parents)):
            raise DiscoveryError("REPOSITORY_UNRESOLVED")
        return Project(directory)
    if (root / ".git").is_symlink():
        raise DiscoveryError("GIT_METADATA_UNSAFE")
    git = GitAdapter(root)
    line = git.run("worktree", "list", "--porcelain", "-z").split("\0", 1)[0]
    if not line.startswith("worktree "):
        raise DiscoveryError("PRIMARY_WORKTREE_UNKNOWN")
    primary = Path(line.removeprefix("worktree ")).resolve(strict=True)
    trees = git.worktrees()
    if primary not in trees or "bare" in trees[primary] or root not in trees or (
        GitAdapter(primary).common_dir != git.common_dir
    ):
        raise DiscoveryError("WORKTREE_UNREGISTERED")
    for path in (directory, *directory.parents):
        if path != primary and os.path.lexists(path / "AgentCoordinator"):
            raise DiscoveryError("AMBIGUOUS_REGISTRATION")
        if path == root:
            break
    info = git.common_dir.stat()
    repo = RepositoryIdentity(version=1, root=str(primary), common=str(git.common_dir),
                              device=info.st_dev, inode=info.st_ino)
    return Project(directory, root, repo, read_registration(repo))


def start(*, inspect_only=False, host=False, observe=None, register_only=False):
    from orchestrator.application.git_guide import guide
    from orchestrator.application.project_host import execute
    from orchestrator.application.registration import onboard
    from orchestrator.persistence.store import StoreError

    try:
        panel = current_panel()
        project = discover(Path.cwd())
        target = None
        if not inspect_only:
            project, target = guide(project)
            if not target:
                return 1
            project = asyncio.run(onboard(project, target))
            if not project:
                return 1
            if not register_only:
                return execute(project, panel, observe, team=not host)
        print(json.dumps({
            "target_branch": target,
            "status": project.status, "panel": panel, "directory": str(project.directory),
            "root": project.repository.root if project.repository else None,
            "project_id": str(project.registration.project_id) if project.registration else None,
        }))
        return 0
    except HerdrError as exc:
        if exc.code == "PRIVATE_CODEX_RUNTIME_REQUIRED":
            print("Kontrollera HERDR_COORDINATOR_RUNTIME och den privata läsprofilen.")
            return 2
        print(f"{exc.code} · Öppna projektkatalogen i en befintlig Herdr-panel "
              "och kör herdr-coordinator start där.")
    except DiscoveryError as exc:
        if str(exc) == "HOST_ACTIVE":
            print("HOST_ACTIVE · Projektvärden kör redan i en annan panel.")
            return 1
        print(f"{exc} · Kontrollera Git-roten och projektets registrering innan du fortsätter.")
    except (KeyboardInterrupt, EOFError):
        print("Avbrutet. Kör start igen för att läsa av befintligt Git-läge.")
        return 1
    except StoreError:
        print("PROJECT_STATE_UNVERIFIED · Kontrollera händelsekön före återstart.")
    except (OSError, GitError):
        print("PROJECT_DISCOVERY_FAILED · Kontrollera behörigheter och Git-metadata.")
    return 2
