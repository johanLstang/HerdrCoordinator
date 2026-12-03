"""Real Git/SQLite evidence tests; no simulated interruption is native acceptance."""

import json
import sqlite3
import tarfile
from pathlib import Path

import pytest
from native_f45_checkpoint import checkpoint, compare_boot
from native_f45_host import adapter_for
from native_f45_setup import finalize
from prepare_f45_project import write_json
from test_codex_execution import execution_policy  # noqa: F401

from orchestrator.adapters.git import GitAdapter


@pytest.fixture
def fixture(tmp_path, monkeypatch):
    monkeypatch.delenv("HERDR_ENV", raising=False)
    repo = tmp_path / "repo"
    repo.mkdir()
    import subprocess

    subprocess.run(["git", "init", "-b", "main", str(repo)], check=True, capture_output=True)
    git = GitAdapter(repo)
    git.run("config", "user.name", "Evidence test")
    git.run("config", "user.email", "test@example.invalid")
    (repo / "tracked").write_text("original\n")
    git.run("add", ".")
    git.run("commit", "-m", "seed")
    root = tmp_path / "private"
    root.mkdir(mode=0o700)
    (root / "checkpoints").mkdir(mode=0o700)
    db = root / "state.db"
    with sqlite3.connect(db) as connection:
        connection.execute("CREATE TABLE observations (id TEXT PRIMARY KEY, payload TEXT)")
        connection.execute("INSERT INTO observations VALUES ('original', 'retained intent')")
    db.chmod(0o600)
    config = root / "config.json"
    write_json(config, dict(source_pins={}, server="hc-f45-unit", settings=dict(
        repository=str(repo), worktree_root=str(root / "worktrees"), sqlite_path=str(db))))
    return config, repo, db


def test_checkpoint_preserves_dirty_work_without_database_or_git_mutation(fixture):
    config, repo, db = fixture
    original = db.read_bytes()
    git = GitAdapter(repo)
    before = git.run("show-ref")
    (repo / "tracked").write_text("uncommitted work\n")
    (repo / "new.py").write_text("untracked work\n")
    (repo / "outside-link").symlink_to(db)
    target = checkpoint(config, "before-interruption")
    record = json.loads((target / "checkpoint.json").read_text())
    assert record["sqlite_integrity"] == [["ok"]]
    assert record["stage"] == "OBSERVATION_ONLY_NOT_RECOVERY_AUTHORITY"
    assert record["herdr_uncertain"]
    with tarfile.open(target / "worktree-0.tar") as archive:
        assert archive.extractfile("tracked").read() == b"uncommitted work\n"
        assert archive.extractfile("new.py").read() == b"untracked work\n"
        assert archive.getmember("outside-link").issym()
        assert not any(n.startswith(".git") for n in archive.getnames())
    with sqlite3.connect(target / "state.db") as backup:
        assert backup.execute("SELECT payload FROM observations").fetchall() == [
            ("retained intent",)]
    assert db.read_bytes() == original
    assert git.run("show-ref") == before
    assert (repo / "tracked").read_text() == "uncommitted work\n"
    assert (target / "state.db").stat().st_mode & 0o077 == 0
    with pytest.raises(FileExistsError):
        checkpoint(config, "before-interruption")


def test_missing_database_is_not_recreated_and_invalid_label_has_no_effect(fixture):
    config, _, db = fixture
    with pytest.raises(ValueError, match="LABEL_INVALID"):
        checkpoint(config, "../escape")
    db.unlink()
    with pytest.raises(sqlite3.OperationalError):
        checkpoint(config, "missing-state")
    assert not db.exists()


def test_same_boot_cannot_count_as_machine_restart(fixture):
    config, _, _ = fixture
    before = checkpoint(config, "before")
    after = checkpoint(config, "after")
    result = compare_boot(before, after)
    assert result["boot_changed"] is False and result["recovery_verified"] is False
    data = json.loads((after / "checkpoint.json").read_text())
    data["configuration_sha256"] = "different configuration"
    (after / "checkpoint.json").write_text(json.dumps(data))
    with pytest.raises(ValueError, match="SCOPE_CHANGED"):
        compare_boot(before, after)


def test_prepared_runtime_cannot_be_overwritten(tmp_path):
    (tmp_path / "config.json").write_text("original")
    with pytest.raises(RuntimeError, match="NO_OVERWRITE"):
        finalize(tmp_path)
    assert (tmp_path / "config.json").read_text() == "original"


def test_f45_launch_does_not_inherit_prior_tool_approvals(execution_policy):  # noqa: F811
    config = dict(server="hc-f45-unit", python="/usr/bin/python3", host="/private/host.py",
                  disabled_servers=["teamplayer"], disabled_plugins=[],
                  profiles={k: execution_policy.model_copy(update={
                      "workspace_access": "write" if k == "worker" else "read",
                  }).model_dump(mode="json")
                            for k in ("worker", "integration", "coordinator")})
    for role in config["profiles"]:
        adapter = adapter_for(config, Path("/private/config.json"), role)
        assert adapter.mcp.auto_approved_tools == ()
