"""Resumable Git choice before private project registration is available."""

import hashlib
import json
import os
import tempfile
from pathlib import Path

from orchestrator.adapters.git import GitAdapter
from orchestrator.adapters.git_setup import prepare_repository, source
from orchestrator.application.project_start import DiscoveryError, discover, private
from orchestrator.process_lock import Level, process_lock


def _digest(text):
    return hashlib.sha256(text.encode()).hexdigest()


def save(path, data, *, indent=None):
    with tempfile.NamedTemporaryFile(dir=path.parent, mode="w", delete=False) as out:
        json.dump(data, out, indent=indent)
        out.flush()
        os.fsync(out.fileno())
    os.replace(out.name, path)
    fd = os.open(path.parent, os.O_DIRECTORY)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


def _read(path):
    if not os.path.lexists(path):
        return {}
    private(path)
    try:
        data = json.loads(path.read_text())
        if not isinstance(data, dict) or data.get("step") not in {"pending", "git", "branch"}:
            raise ValueError
        return data
    except ValueError:
        raise DiscoveryError("GIT_CHOICE_UNREADABLE") from None


def guide(project, ask=input, show=print, *, state=None):
    if project.registration:
        return project, project.registration.target_branch
    root = Path(project.repository.root) if project.repository else project.directory
    base = state or Path.home() / ".local/state/herdr-coordinator/onboarding"
    if root == base.resolve() or root in base.resolve().parents:
        raise DiscoveryError("STATE_INSIDE_PROJECT")
    base.mkdir(mode=0o700, parents=True, exist_ok=True)
    private(base, directory=True)
    path = base / (_digest(str(root)) + ".json")
    lock_error = DiscoveryError("GIT_SETUP_BUSY")
    with process_lock(path.with_suffix(".lock"), Level.PROJECT,
                      busy=lock_error, unavailable=lock_error):
        if discover(project.directory) != project:
            raise DiscoveryError("PROJECT_CHANGED")
        return _choose(root, project, path, ask, show)


def _choose(root, project, path, ask, show):
    data = _read(path)
    if project.repository is None:
        entries = sorted(p.name for p in root.iterdir())
        if data:
            if data["step"] != "pending" or entries:
                raise DiscoveryError("GIT_SETUP_UNRESOLVED")
            if ask("Avbruten Git-start i tom katalog. Välja på nytt? [ja/nej] > ") != "ja":
                return project, None
        show(f"Mål {str(root)!r}. Innehåll {entries!r}")
        choices = "init / öppna / avbryt" if entries else "klona / init / öppna / avbryt"
        choice = ask(f"Välj {choices} > ").strip()
        if choice == "öppna":
            show("Gå till det befintliga repots katalog och kör herdr-coordinator start där.")
            return project, None
        if choice not in ("init", "klona"):
            return project, None
        if choice == "klona" and entries:
            raise DiscoveryError("CLONE_REQUIRES_EMPTY_DIRECTORY")
        remote = None
        if choice == "klona":
            value = ask("Git-adress utan lösenord eller absolut lokal sökväg > ").strip()
            if not value:
                return project, None
            remote = source(value)
        if ask(f"Bekräfta {choice} i {str(root)!r} med ja > ").strip().lower() != "ja":
            return project, None
        if sorted(p.name for p in root.iterdir()) != entries or discover(root) != project:
            raise DiscoveryError("GIT_TARGET_CHANGED")
        data = dict(step="pending", action="clone" if remote else "init",
                    source=_digest(remote) if remote else None)
        save(path, data)
        prepare_repository(root, data["action"], remote)
        project = discover(root)

    if not project.repository or str(root) != project.repository.root:
        raise DiscoveryError("GIT_SETUP_UNRESOLVED")
    git = GitAdapter(root)
    identity = project.repository.model_dump()
    if data.get("step") == "pending":
        origin = git.run("config", "--local", "--get", "remote.origin.url", missing=True)
        if data.get("action") == "clone":
            if (not origin or _digest(origin.strip()) != data.get("source")
                    or git.working_changes(root) or git.in_progress(root)):
                raise DiscoveryError("CLONE_REQUIRES_RECONCILIATION")
        elif data.get("action") != "init" or origin:
            raise DiscoveryError("GIT_SETUP_UNRESOLVED")
        data.update(step="git", repository=identity)
        save(path, data)
    if data and data.get("repository") != identity:
        raise DiscoveryError("GIT_IDENTITY_CHANGED")

    branches = git.run("for-each-ref", "--format=%(refname:strip=2)", "refs/heads").splitlines()
    if not branches or not git.run(
        "rev-parse", "--verify", "--quiet", "HEAD", missing=True
    ):
        show("Ingen bascommit. Skapa eller checka ut en första commit och kör start igen.")
        return project, None
    target = data.get("target")
    if target in branches:
        return project, target
    show(f"Befintligt repo {str(root)!r}. Lokala målbrancher {branches!r}")
    target = ask("Ange exakt målbranch eller lämna tomt för att avbryta > ").strip()
    if not target:
        return project, None
    if target not in branches or not git.head(target):
        raise DiscoveryError("TARGET_BRANCH_UNRESOLVED")
    if discover(project.directory) != project:
        raise DiscoveryError("PROJECT_CHANGED")
    save(path, dict(step="branch", repository=identity, target=target,
                    action=data.get("action", "existing")))
    return project, target
