"""Prepare a separate corrected preflight after the original launch failed safely.

No old configuration, run, worktree or intent is rewritten. The primary fixture
must still be unregistered. Its existing board mapping and repositories remain.
No native launch is possible until the exact new tool scope has user consent.
"""

import re
import sys
from pathlib import Path
from uuid import uuid4

from native_f37_host import protected_config
from native_f45_host import adapter_for
from native_f45_permissions import with_tool_scope
from native_f45_setup import freeze_source
from prepare_f45_project import write_json

from orchestrator.adapters.git import GitAdapter
from orchestrator.application.runtime_lifecycle_service import RuntimeLifecycleService
from orchestrator.config import Settings
from orchestrator.domain.models import TaskRun
from orchestrator.domain.policy import Actor, Role
from orchestrator.persistence.store import StateStore


def prepare_revision(root, revision="r2"):
    root = root.resolve()
    if not re.fullmatch(r"r[2-9][0-9]?", revision):
        raise ValueError("F45_REVISION_INVALID")
    target = root / "revisions" / revision
    home = root / ("preflight-" + revision)
    if target.exists() or home.exists():
        raise RuntimeError("F45_REVISION_EXISTS_NO_OVERWRITE")
    original = protected_config(root / "config.json")
    prior = protected_config(root / "preflight.json")
    primary = Settings.model_validate(original["settings"])
    with StateStore(primary.sqlite_path) as store:
        if any(store.project_inventory(original["spec"]["project_id"]).values()):
            raise RuntimeError("F45_PRIMARY_ALREADY_REGISTERED")
    # Observe the real original lifecycle, not an operator-authored STOPPED boolean.
    settings = Settings.model_validate(prior["settings"])
    with StateStore(settings.sqlite_path) as store:
        tasks = [r for r in store.get_runs() if isinstance(r, TaskRun)]
        if len(tasks) != 1 or store.get_operations(tasks[0].epic_run_id, kind="worker_commit"):
            raise RuntimeError("F45_ORIGINAL_FAILURE_SCOPE_CHANGED")
        task = tasks[0]
        actor = Actor(actor_id="f45-preflight-integration", role=Role.INTEGRATION,
                      project_id=task.project_id, epic_run_id=task.epic_run_id)
        lifecycle = RuntimeLifecycleService(settings, store,
                                            adapter_for(prior, root / "preflight.json", "worker"))
        if lifecycle.reconnect_task(actor, task.id)["status"] != "STOPPED":
            raise RuntimeError("F45_ORIGINAL_PHYSICAL_STOP_REQUIRED")
    git = GitAdapter(primary.repository)
    seed = protected_config(root / "manifest.json")["seed_commit"]
    if git.inspect(primary.repository, "main", clean=True) != seed:
        raise RuntimeError("F45_PRIMARY_SEED_CHANGED")
    GitAdapter(settings.repository).inspect(settings.repository, "main", clean=True)
    source = Path(__file__).resolve().parents[1]
    source_commit = GitAdapter(source).inspect(source, "task/e11-f45", clean=True)
    (root / "revisions").mkdir(mode=0o700, exist_ok=True)
    target.mkdir(mode=0o700)
    home.mkdir(mode=0o700)
    snapshot = target / "runtime-source"
    pins = freeze_source(source, snapshot)
    current = original | dict(
        source_commit=source_commit, implementation=str(snapshot), source_pins=pins,
        host=str(snapshot / "tests/native_f45_host.py"), run_id=str(uuid4()),
        root=str(target / "observations"), gate_receipt=str(target / "gate.json"),
        preflight_config=str(target / "preflight.json"),
        preflight_identity=dict(epic_id="PREFLIGHT" + revision.upper(),
                                run_id="f45-native-preflight-" + revision),
    )
    current = with_tool_scope(current, target, settings.repository, "F45-r1-launch-" + revision)
    pre_settings = Settings(repository=settings.repository, worktree_root=home / "worktrees",
                            sqlite_path=home / "state.db", max_workers=2,
                            worker_test_command=primary.worker_test_command)
    for directory in (target / "observations", home / "observations", target / "checkpoints"):
        directory.mkdir(mode=0o700)
    write_json(target / "tool-scope.json", current["tool_approval_scope"])
    write_json(target / "preflight.json", current | dict(
        root=str(home / "observations"), settings=pre_settings.model_dump(mode="json")))
    write_json(target / "config.json", current)
    write_json(target / "preparation.json", dict(
        stage="PREPARED_AWAITING_USER_SCOPE_RECORD", previous_config=str(root / "config.json"),
        previous_task_run_id=task.id, previous_session_id=task.codex_session_id,
        previous_physical_stop="VERIFIED_BY_ORIGINAL_LIFECYCLE",
        source_commit=source_commit, primary_runtime_registered=False,
        native_started=False, acceptance_verified=0,
    ))
    return target / "config.json"


if __name__ == "__main__":
    print(prepare_revision(Path(sys.argv[1]), sys.argv[2] if len(sys.argv) > 2 else "r2"))
