"""Finalize an unstarted F45 fixture; never start agents or alter board objects."""

import hashlib
import shutil
import subprocess
import sys
import tomllib
from pathlib import Path
from uuid import uuid4

from native_f37_host import protected_config
from native_f45_gate import isolated_argv
from native_f45_permissions import with_tool_scope
from prepare_f45_project import PROJECT_ID, USER_ID, write_json

from orchestrator.adapters.git import GitAdapter
from orchestrator.config import Settings
from orchestrator.domain.coordinator_contracts import CoordinatorSpec
from orchestrator.domain.coordinator_review import CoordinatorReviewPolicy
from orchestrator.domain.integration_contracts import EpicIntegrationSpec
from orchestrator.domain.policy import Actor, Role
from orchestrator.domain.worker_contracts import canonical_json
from orchestrator.persistence.store import StateStore


def freeze_source(source, snapshot):
    pins = {}
    for path in [*sorted((source / "src/orchestrator").rglob("*.py")),
                 *sorted((source / "prompts").glob("*.md")),
                 *sorted((source / "tests").glob("native_f45_*.py")),
                 source / "tests/native_f37_host.py", source / "tests/native_f37_probe.py",
                 source / "tests/prepare_f45_project.py"]:
        name = str(path.relative_to(source))
        target = snapshot / name
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(path, target)
        pins[name] = hashlib.sha256(path.read_bytes()).hexdigest()
    return pins


def finalize(root, *, preflight_config=None):
    root = root.resolve()
    if any((root / p).exists() for p in ("config.json", "runtime-source", "preflight")):
        raise RuntimeError("F45_RUNTIME_ALREADY_PREPARED_NO_OVERWRITE")
    manifest = protected_config(root / "manifest.json")
    ids = protected_config(root / "board-ids.json")
    settings = Settings.model_validate(protected_config(root / "settings.json"))
    spec = EpicIntegrationSpec.model_validate(protected_config(root / "spec.json"))
    if (ids["projectId"] != PROJECT_ID or ids["userId"] != USER_ID
            or manifest["runtime_started"] or settings.max_workers != 2
            or len(ids["taskIds"]) != len(spec.tasks)
            or manifest["local_project_id"] != spec.project_id
            or manifest["local_epic_id"] != spec.epic_id):
        raise RuntimeError("F45_PREPARED_SCOPE_CHANGED")
    with StateStore(settings.sqlite_path) as store:
        if any(store.project_inventory(spec.project_id).values()):
            raise RuntimeError("F45_RUNTIME_ALREADY_REGISTERED")
    git = GitAdapter(settings.repository)
    if git.inspect(settings.repository, "main", clean=True) != manifest["seed_commit"]:
        raise RuntimeError("F45_SEED_CHANGED")
    for name, digest in manifest["fixture_files"].items():
        if hashlib.sha256((settings.repository / name).read_bytes()).hexdigest() != digest:
            raise RuntimeError("F45_FIXTURE_CHANGED")
    argv = isolated_argv("/usr/bin/python3", "-B", "-m", "unittest",
                         "discover", "-s", "tests", "-v")
    acceptance = isolated_argv("/usr/bin/python3", "-B", "-m", "unittest",
                               "discover", "-s", "acceptance", "-v")
    command = dict(argv=argv, timeout=60)
    independent = dict(argv=acceptance, timeout=60)
    completion = dict(version=1, project_id=spec.project_id, epic_id=spec.epic_id,
                      requirements=spec.requirements, acceptance_criteria=spec.acceptance_criteria,
                      sources=spec.sources, acceptance_version=1,
                      task_ids=[e.task.task_id for e in spec.tasks],
                      build=command, test=command, acceptance=independent,
                      known_limitations=["Acceptance alone does not prove interruption recovery"])
    policy = CoordinatorReviewPolicy.model_validate_json(canonical_json(dict(
        version=1, native_project_id=PROJECT_ID, native_epic_id=ids["epicId"],
        user_id=USER_ID, native_task_ids=ids["taskIds"], original=spec.model_dump(mode="json"),
        completion=completion, correction_completion=completion,
        verification=independent, templates=[],
    )))
    plan = CoordinatorSpec.model_validate_json(canonical_json(dict(
        version=1, project_id=spec.project_id, native_project_id=PROJECT_ID,
        title="F45 isolated interruption tests", sources=spec.sources,
        epics=[dict(version=1, native_epic_id=ids["epicId"], native_task_ids=ids["taskIds"],
                    priority="P1", spec=spec.model_dump(mode="json"))],
    )))
    source = Path(__file__).resolve().parents[1]
    source_commit = GitAdapter(source).inspect(source, "task/e11-f45", clean=True)
    reused_preflight = None
    if preflight_config is not None:
        if str(preflight_config.resolve()) != manifest.get("previous_preflight_config"):
            raise RuntimeError("F45_PREFLIGHT_REUSE_SCOPE_CHANGED")
        previous = protected_config(preflight_config)
        reused_preflight = Settings.model_validate(previous["settings"]).repository
        if GitAdapter(reused_preflight).inspect(reused_preflight, "main", clean=True) != (
            manifest["preflight_seed_commit"]
        ):
            raise RuntimeError("F45_PREFLIGHT_SEED_CHANGED")
    snapshot = root / "runtime-source"
    pins = freeze_source(source, snapshot)
    native = tomllib.loads((Path.home() / ".codex/config.toml").read_text())
    profiles = protected_config(root / "runtime-profiles-draft.json")["profiles"]
    settings = settings.model_copy(update={"worker_test_command": argv})
    config = dict(version=1, source_commit=source_commit,
                  root=str(root / "observations"), implementation=str(snapshot),
                  python=sys.executable, host=str(snapshot / "tests/native_f45_host.py"),
                  server=manifest["planned_herdr_server"], run_id=str(uuid4()),
                  native_project=PROJECT_ID, user=USER_ID,
                  coordinator=Actor(actor_id="f45-" + manifest["attempt"] + "-coordinator",
                                    role=Role.COORDINATOR,
                                    project_id=spec.project_id).model_dump(mode="json"),
                  profiles=profiles, source_pins=pins,
                  settings=settings.model_dump(mode="json"),
                  disabled_servers=[k for k in native.get("mcp_servers", {})
                                    if k != "herdr_coordinator"],
                  disabled_plugins=list(native.get("plugins", {})),
                  policies=[policy.model_dump(mode="json")], spec=plan.model_dump(mode="json"),
                  gate_receipt=str(root / "gate.json"),
                  preflight_config=str(root / "preflight.json"))
    home = root / "preflight"
    home.mkdir(mode=0o700)
    repo = reused_preflight or home / "repo"
    if reused_preflight is None:
        repo.mkdir(mode=0o700)
        for args in (("init", "-b", "main"), ("config", "user.name", "Herdr F45 preflight"),
                     ("config", "user.email", "blitterbot@gmail.com")):
            subprocess.run(["git", "-C", str(repo), *args], check=True, capture_output=True)
        (repo / "tests").mkdir()
        (repo / "README.md").write_text("# Separate F45 native broker preflight\n")
        (repo / "AGENTS.md").write_text(
            "First send the exact HERDR_ASSIGNMENT acknowledgement, then implement the assignment. "
            "Respect the broker ACK confirmation window before committing. "
            "Use worker_workspace/worker_commit for Git state and commit, never shell Git. "
            "No host access, merges, other worktrees, external communications or escalation. "
            "Use python3 -B for real tests, then return the required report with actual SHA.\n")
        (repo / ".gitignore").write_text("__pycache__/\n*.pyc\n")
        pre_git = GitAdapter(repo)
        pre_git.run("add", ".")
        pre_git.run("commit", "-m", "Seed separate F45 broker preflight")
    else:
        config["preflight_identity"] = dict(
            epic_id="PREFLIGHTF45" + manifest["attempt"].upper(),
            run_id="f45-" + manifest["attempt"] + "-native-preflight",
        )
    pre_settings = Settings(repository=repo, worktree_root=home / "worktrees",
                            sqlite_path=home / "state.db", max_workers=2,
                            worker_test_command=argv)
    for path in (root / "observations", home / "observations", root / "checkpoints"):
        path.mkdir(mode=0o700)
    config = with_tool_scope(config, root, repo, "initial")
    write_json(root / "tool-scope.json", config["tool_approval_scope"])
    write_json(root / "preflight.json", config | dict(
        root=str(home / "observations"), settings=pre_settings.model_dump(mode="json")))
    write_json(root / "config.json", config)
    return root / "config.json"


if __name__ == "__main__":
    print(finalize(Path(sys.argv[1])))
