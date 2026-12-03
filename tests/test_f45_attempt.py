"""Independent preparation uses real Git/SQLite, no runtime or native acceptance."""

import hashlib
import json
import sys
from pathlib import Path
from uuid import uuid4

import native_f45_attempt as attempt
import native_f45_setup as setup
import pytest
from native_f45_permissions import with_tool_scope
from prepare_f45_project import PROJECT_ID, USER_ID, write_json
from test_codex_execution import execution_policy  # noqa: F401

from orchestrator.adapters.git import GitAdapter
from orchestrator.config import Settings
from orchestrator.domain.worker_contracts import canonical_json
from orchestrator.persistence.store import StateStore


def repository(root, branch="main"):
    import subprocess

    root.mkdir()
    subprocess.run(["git", "init", "-b", branch, str(root)], check=True, capture_output=True)
    git = GitAdapter(root)
    git.run("config", "user.name", "F45 unit")
    git.run("config", "user.email", "unit@example.invalid")
    (root / "README.md").write_text("Fixture only\n")
    git.run("add", ".")
    git.run("commit", "-m", "seed")
    return git


@pytest.fixture
def prepared(tmp_path, execution_policy, monkeypatch):  # noqa: F811
    source = tmp_path / "source"
    repository(source, "task/e11-f45")
    for folder in ("src/orchestrator", "prompts", "tests"):
        (source / folder).mkdir(parents=True, exist_ok=True)
    for name in ("native_f37_host.py", "native_f37_probe.py", "prepare_f45_project.py"):
        (source / "tests" / name).write_text("# Controlled preparation source only\n")
    source_git = GitAdapter(source)
    source_git.run("add", ".")
    source_git.run("commit", "-m", "controlled source fixtures")
    monkeypatch.setattr(attempt, "__file__", str(source / "tests/native_f45_attempt.py"))
    monkeypatch.setattr(setup, "__file__", str(source / "tests/native_f45_setup.py"))
    home = tmp_path / "home"
    (home / ".codex").mkdir(parents=True)
    (home / ".codex/config.toml").write_text("[mcp_servers]\n[plugins]\n")
    monkeypatch.setattr(Path, "home", staticmethod(lambda: home))
    main, pre = tmp_path / "main-repo", tmp_path / "pre-repo"
    git, pre_git = repository(main), repository(pre)
    old = tmp_path / "state" / "r1"
    old.mkdir(parents=True, mode=0o700)
    settings = Settings(repository=main, worktree_root=old / "worktrees",
                        sqlite_path=old / "state.db", max_workers=2,
                        worker_test_command=(sys.executable, "-B", "-m", "unittest"))
    with StateStore(settings.sqlite_path):
        pass
    write_json(old / "manifest.json", dict(seed_commit=git.run("rev-parse", "HEAD").strip(),
               fixture_files={"README.md": hashlib.sha256((main / "README.md").read_bytes())
                              .hexdigest()}))
    config = dict(version=1, implementation=str(source), source_pins={}, profiles={
        role: execution_policy.model_copy(update={
            "workspace_access": "write" if role == "worker" else "read",
        }).model_dump(mode="json") for role in ("worker", "integration", "coordinator")},
        server="hc-f45-r1-unit", native_project=PROJECT_ID, user=USER_ID,
        policies=[dict(native_epic_id=str(uuid4()), native_task_ids=[str(uuid4())])],
        spec=dict(project_id="f45-r1"), settings=settings.model_dump(mode="json"),
        preflight_config=str(old / "preflight.json"))
    config = with_tool_scope(config, old, pre, "controlled-unit")
    write_json(old / "tool-approval.json", dict(source="USER_AUTHORIZED_F45_TEST_RUN",
        recorded_at="controlled-unit", user_instruction="controlled-unit",
        authorization_basis="controlled-unit", scope_sha256=hashlib.sha256(
            canonical_json(config["tool_approval_scope"]).encode()).hexdigest()))
    write_json(old / "config.json", config)
    write_json(old / "preflight.json", config | dict(settings=settings.model_dump(mode="json")
        | dict(repository=str(pre))))
    return old, git, pre_git


def test_fresh_preparation_and_reused_preflight_preserve_original_repositories(prepared):
    old, main, pre = prepared
    original = {p.name: p.read_bytes() for p in old.iterdir() if p.is_file()}
    refs = (main.run("show-ref"), pre.run("show-ref"))
    target = old.parent / "r2"
    attempt.prepare(old / "config.json", target, "r2")
    write_json(target / "board-ids.json", dict(projectId=PROJECT_ID, userId=USER_ID,
               epicId=str(uuid4()), taskIds=[str(uuid4()) for _ in range(4)]))
    config_path = setup.finalize(target, preflight_config=old / "preflight.json")
    config = json.loads(config_path.read_text())
    preflight = json.loads((target / "preflight.json").read_text())
    assert config["spec"]["project_id"] == "f45-r2"
    assert config["server"] == "hc-f45-r2"
    assert preflight["settings"]["repository"] == str(pre.repository)
    assert preflight["preflight_identity"]["epic_id"] == "PREFLIGHTF45R2"
    assert not (target / "preflight/repo").exists()
    assert not Path(config["gate_receipt"]).exists()
    assert not Path(config["tool_approval"]).exists()
    assert (main.run("show-ref"), pre.run("show-ref")) == refs
    assert {p.name: p.read_bytes() for p in old.iterdir() if p.is_file()} == original
    with StateStore(Path(config["settings"]["sqlite_path"])) as store:
        assert not any(store.project_inventory("f45-r2").values())
    with pytest.raises(RuntimeError):
        attempt.prepare(old / "config.json", target, "r2")


@pytest.mark.parametrize("fault", ["seed", "attempt", "symlink"])
def test_changed_or_colliding_attempt_creates_no_new_state(prepared, fault):
    old, main, _ = prepared
    target = old.parent / "r2"
    name = "r2"
    if fault == "seed":
        (main.repository / "README.md").write_text("Changed seed\n")
        main.run("add", ".")
        main.run("commit", "-m", "changed seed")
    elif fault == "attempt":
        name = "r1"
    else:
        target.symlink_to(old, target_is_directory=True)
    with pytest.raises(RuntimeError):
        attempt.prepare(old / "config.json", target, name)
    if fault != "symlink":
        assert not target.exists()
