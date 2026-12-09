"""Prepare an independent trial in the two existing approved repositories.

No resets, worktrees, board objects, runtime starts or copied success receipts.
Finalization and native gates are separate steps after returned board IDs exist.
"""

import hashlib
import re
import sys
from pathlib import Path

from native_f37_host import protected_config
from native_f45_host import WORKER_TOOLS, fingerprint_files
from native_f45_permissions import approved_tools
from prepare_f45_project import PROJECT_ID, USER_ID, specification, write_json

from orchestrator.adapters.git import GitAdapter
from orchestrator.config import Settings
from orchestrator.domain.codex_execution import CodexExecutionPolicy
from orchestrator.persistence.store import StateStore


def prepare(previous_config, target, attempt):
    previous_config, target = previous_config.resolve(), target.absolute()
    previous = protected_config(previous_config)
    fingerprint_files(previous)
    approved_tools(previous, "worker", WORKER_TOOLS)
    old_settings = Settings.model_validate(previous["settings"])
    old_root = old_settings.sqlite_path.parent
    original = protected_config(old_root / "manifest.json")
    preflight_path = Path(previous["preflight_config"])
    preflight = protected_config(preflight_path)
    pre_repo = Settings.model_validate(preflight["settings"]).repository
    if (not re.fullmatch(r"r[2-9][0-9]{0,2}", attempt)
            or previous["native_project"] != PROJECT_ID or previous["user"] != USER_ID
            or target.exists() or target.is_symlink() or target.name != attempt
            or target.parent.resolve() != old_root.parent.resolve()
            or old_settings.max_workers != 2
            or {str(old_settings.repository), str(pre_repo)} != set(
                previous["tool_approval_scope"]["repositories"])):
        raise RuntimeError("F45_INDEPENDENT_ATTEMPT_SCOPE_INVALID")
    seed = GitAdapter(old_settings.repository).inspect(old_settings.repository, "main", clean=True)
    if seed != original["seed_commit"]:
        raise RuntimeError("F45_PRIMARY_SEED_CHANGED")
    for name, digest in original["fixture_files"].items():
        if hashlib.sha256((old_settings.repository / name).read_bytes()).hexdigest() != digest:
            raise RuntimeError("F45_FIXTURE_CHANGED")
    pre_seed = GitAdapter(pre_repo).inspect(pre_repo, "main", clean=True)
    source = Path(__file__).resolve().parents[1]
    commit = GitAdapter(source).inspect(source, "task/e11-f45", clean=True)
    spec = specification(attempt)
    if spec.project_id == previous["spec"]["project_id"]:
        raise RuntimeError("F45_ATTEMPT_MUST_BE_INDEPENDENT")
    profiles = {}
    for role, configured in previous["profiles"].items():
        binary = Path(configured["binary"])
        with binary.open("rb") as stream:
            digest = hashlib.file_digest(stream, "sha256").hexdigest()
        policy = CodexExecutionPolicy.model_validate(configured | dict(binary_sha256=digest))
        policy.verify_files(old_settings.repository)
        profiles[role] = policy.model_dump(mode="json")
    settings = Settings.model_validate(old_settings.model_dump() | dict(
        worktree_root=target / "worktrees", sqlite_path=target / "state.db",
    ))
    target.mkdir(mode=0o700)
    for name in ("logs", "backups", "evidence", "worktrees"):
        (target / name).mkdir(mode=0o700)
    with StateStore(settings.sqlite_path) as store:
        if any(store.project_inventory(spec.project_id).values()):
            raise RuntimeError("F45_NEW_STATE_NOT_EMPTY")
    settings.sqlite_path.chmod(0o600)
    write_json(target / "spec.json", spec.model_dump(mode="json"))
    write_json(target / "settings.json", settings.model_dump(mode="json"))
    write_json(target / "runtime-profiles-draft.json", dict(profiles=profiles))
    write_json(target / "manifest.json", dict(
        version=1, attempt=attempt, stage="PREPARED_NOT_STARTED", repository=str(
            old_settings.repository), state_dir=str(target), seed_commit=seed,
        source_commit=commit, fixture_files=original["fixture_files"],
        local_project_id=spec.project_id, local_epic_id=spec.epic_id,
        external_project_id=PROJECT_ID, responsible_user_id=USER_ID,
        planned_herdr_server="hc-f45-" + attempt,
        previous_configuration=str(previous_config), previous_preflight_config=str(preflight_path),
        preflight_seed_commit=pre_seed, runtime_started=False,
        registered_runs=0, board_objects_created=False,
        pending=["Bind returned independent PROV board IDs", "Freeze/finalize current source",
                 "Record existing user authorization against exact new scope",
                 "Verify old Worker inactivity through original services before native start",
                 "Complete actual fresh native preflight and interruption matrix"],
    ))
    return target


if __name__ == "__main__":
    print(prepare(Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3]))
