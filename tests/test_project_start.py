import os
import shutil
import subprocess
from uuid import uuid4

import pytest

from orchestrator.adapters.herdr import HerdrAdapter, HerdrError, current_panel
from orchestrator.application.project_start import DiscoveryError, Registration, discover
from orchestrator.cli import main


def git(cwd, *args):
    return subprocess.run(["git", *args], cwd=cwd, check=True, capture_output=True, text=True)


@pytest.fixture
def repo(tmp_path):
    root = tmp_path / "example repo"
    root.mkdir()
    git(root, "init", "-b", "main")
    git(root, "commit", "--allow-empty", "-m", "seed")
    return root


def register(repo):
    location = discover(repo)
    record = Registration(version=1, project_id=uuid4(), repository=location.repository,
                          teamplayer_project_id=uuid4(), user_id=uuid4(), target_branch="main")
    memory = repo / "AgentCoordinator"
    memory.mkdir(mode=0o700)
    path = memory / "project.json"
    path.write_text(record.model_dump_json())
    path.chmod(0o600)
    return record


def test_current_panel_does_not_follow_focus_or_trust_unrelated_shell(monkeypatch):
    pane = dict(workspace_id="w1", pane_id="w1:p1", tab_id="w1:t1", terminal_id="term_id")
    for key, value in pane.items():
        monkeypatch.setenv("HERDR_" + key.upper(), value)
    monkeypatch.setenv("HERDR_ENV", "1")
    monkeypatch.setenv("HERDR_SESSION", "test")
    calls = []

    def current(self, *args):
        calls.append(args)
        return {"pane": pane | {"focused": False}}

    monkeypatch.setattr(HerdrAdapter, "call", current)
    info = dict(shell_pid=os.getppid(), pane_id=pane["pane_id"])
    monkeypatch.setattr(HerdrAdapter, "process_info", lambda *_: info)
    assert current_panel() == pane | {"session": "test"}
    assert calls == [("pane", "current", "--current")]
    info["shell_pid"] = 1
    with pytest.raises(HerdrError, match="PROCESS_MISMATCH"):
        current_panel()
    monkeypatch.setenv("HERDR_WORKSPACE_ID", "foreign")
    with pytest.raises(HerdrError, match="PANEL_MISMATCH"):
        current_panel()


def test_start_outside_herdr_has_no_side_effects(tmp_path, monkeypatch, capsys):
    monkeypatch.chdir(tmp_path)
    monkeypatch.delenv("HERDR_ENV", raising=False)
    assert main(["start"]) == 2
    assert "herdr-coordinator start" in capsys.readouterr().out
    assert not list(tmp_path.iterdir())
    assert discover(tmp_path).status == "GIT_REQUIRED"


def test_registration_found_from_all_worktrees_without_changes(repo, tmp_path):
    linked = tmp_path / "linked"
    git(repo, "worktree", "add", "-b", "other", str(linked))
    record = register(repo)
    before = git(repo, "status", "--porcelain").stdout
    for root in repo, linked:
        (root / "sub").mkdir()
        for path in root, root / "sub":
            location = discover(path)
            assert location.worktree == root
            assert location.repository.root == str(repo)
            assert location.registration == record and location.status == "REGISTERED"
    assert git(repo, "status", "--porcelain").stdout == before
    (linked / "AgentCoordinator").mkdir()
    with pytest.raises(DiscoveryError, match="AMBIGUOUS"):
        discover(linked)


def test_same_remote_different_registration_and_copied_state(repo, tmp_path):
    one, two = tmp_path / "one", tmp_path / "two"
    for path in one, two:
        git(tmp_path, "clone", "--local", str(repo), str(path))
    register(one)
    assert discover(two).status == "REGISTRATION_REQUIRED"
    shutil.copytree(one / "AgentCoordinator", two / "AgentCoordinator")
    with pytest.raises(DiscoveryError, match="IDENTITY_CHANGED"):
        discover(two)


def test_symlink_unknown_memory_and_duplicate_keys_stop_discovery(repo, tmp_path):
    memory = repo / "AgentCoordinator"
    memory.symlink_to(tmp_path)
    with pytest.raises(DiscoveryError, match="UNSAFE"):
        discover(repo)
    memory.unlink()
    memory.mkdir(mode=0o700)
    with pytest.raises(DiscoveryError, match="UNRECOGNIZED"):
        discover(repo)
    record = memory / "project.json"
    record.write_text('{"version":1,"version":1}')
    record.chmod(0o600)
    with pytest.raises(DiscoveryError, match="INVALID"):
        discover(repo)
