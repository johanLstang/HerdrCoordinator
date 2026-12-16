import asyncio
import json
import os
import subprocess
from pathlib import Path
from uuid import uuid4

import pytest
from test_project_start import git, repo  # noqa: F401

from orchestrator.adapters.git import GitError
from orchestrator.adapters.project_memory import MEMORY, verification_argv
from orchestrator.application import registration
from orchestrator.application.project_start import DiscoveryError, discover
from orchestrator.domain.codex_execution import CodexExecutionPolicy


class Board:
    def __init__(self):
        self.uid, self.pid = str(uuid4()), str(uuid4())
        self.access = "Write"
        self.calls = []

    async def read(self, tool, args):
        self.calls.append(tool)
        if tool == "get_me":
            return {"userId": self.uid}
        assert tool == "list_projects"
        return [{"projectId": self.pid, "name": "HerdrCoordinator", "access": self.access}]


def run(root, board, *values):
    replies = iter(values)
    return asyncio.run(registration.register(
        discover(root), "main", board, ask=lambda _: next(replies), show=lambda _: None
    ))


def enroll(root, board):
    return run(root, board, "1", "python3 -m unittest", "ja")


def test_two_repos_same_board_resume_without_prompts(repo, tmp_path):  # noqa: F811
    board = Board()
    other = tmp_path / "second"
    git(tmp_path, "clone", str(repo), str(other))
    one = enroll(repo, board)
    two = enroll(other, board)
    assert one.registration.project_id != two.registration.project_id
    assert one.registration.teamplayer_project_id == two.registration.teamplayer_project_id
    for root, initial in ((repo, one), (other, two)):
        assert run(root, board) == initial
        memory = root / MEMORY
        assert json.loads((memory / "verification.json").read_text())["argv"] == [
            "python3", "-m", "unittest",
        ]
        for item in (memory, *memory.iterdir()):
            assert not item.stat().st_mode & 0o077
        assert git(root, "status", "--porcelain").stdout == ""
        assert git(root, "ls-files", MEMORY).stdout == ""
        assert (root / ".git/info/exclude").read_text().count("/AgentCoordinator/") == 1
    assert board.calls == ["get_me", "list_projects"] * 8


def test_recover_after_exclude_no_reentry_or_duplication(repo, monkeypatch):  # noqa: F811
    board = Board()
    original = registration.publish

    def stop(source, destination):
        if destination.name == MEMORY:
            raise KeyboardInterrupt
        original(source, destination)

    with monkeypatch.context() as m:
        m.setattr(registration, "publish", stop)
        with pytest.raises(KeyboardInterrupt):
            enroll(repo, board)
    assert not (repo / MEMORY).exists()
    pending = (repo / ".git/herdr-registration-v1/project.json").read_bytes()
    assert run(repo, board).registration
    assert (repo / MEMORY / "project.json").read_bytes() == pending
    assert (repo / ".git/info/exclude").read_text().count("/AgentCoordinator/") == 1


@pytest.mark.parametrize("attack", ["wrong_user", "no_write", "unknown", "link", "tracked"])
def test_unsafe_registration_is_not_overwritten(repo, tmp_path, attack):  # noqa: F811
    board = Board()
    memory = repo / MEMORY
    if attack == "wrong_user":
        enroll(repo, board)
        board.uid = str(uuid4())
    elif attack == "no_write":
        board.access = "Read"
    elif attack == "unknown":
        memory.mkdir(mode=0o700)
        (memory / "unknown").write_text("keep")
    elif attack == "link":
        memory.symlink_to(tmp_path)
    else:
        memory.write_text("test")
        git(repo, "add", MEMORY)
        memory.unlink()
    rules = (repo / ".git/info/exclude").read_bytes()
    files = {f: f.read_bytes() for f in memory.iterdir() if f.is_file()} if (
        memory.is_dir() and not memory.is_symlink()
    ) else {}
    with pytest.raises((DiscoveryError, GitError)):
        enroll(repo, board)
    assert (repo / ".git/info/exclude").read_bytes() == rules
    assert all(f.read_bytes() == original for f, original in files.items())
    if not files:
        assert not (memory / "project.json").exists()


def test_recheck_identity_before_writes_and_cancel(repo):  # noqa: F811
    board = Board()
    assert not run(repo, board, "1", "pytest", "nej")
    with pytest.raises(DiscoveryError):
        run(repo, board, "1", "pytest --token=secret", "ja")

    def change(_):
        board.uid = str(uuid4())
        return next(answers)

    answers = iter(("1", "pytest", "ja"))
    with pytest.raises(DiscoveryError, match="ACCESS_CHANGED"):
        asyncio.run(registration.register(discover(repo), "main", board, ask=change))
    assert not (repo / MEMORY).exists()


def test_real_verification_process_cannot_reach_primary_memory(repo, tmp_path):  # noqa: F811
    enroll(repo, Board())
    linked = tmp_path / "linked"
    git(repo, "worktree", "add", "-b", "task", str(linked))
    marker = repo / MEMORY / "project.json"
    assert marker.exists()
    (linked / "alias").symlink_to(marker)
    command = ("python3", "-c",
               "import os,sys; assert not os.path.exists(sys.argv[1]) and not os.path.exists("
               "'alias') and 'HOME' not in os.environ; print('isolated')", str(marker))
    result = subprocess.run(verification_argv(linked, command), timeout=10,
                            capture_output=True, check=True, text=True)
    assert result.stdout.strip() == "isolated"
    with pytest.raises(ValueError):
        verification_argv(repo, command)


@pytest.mark.skipif(not os.environ.get("F65_READ_PROFILE"), reason="private Codex profile required")
def test_real_worker_profile_cannot_read_or_write_memory(repo, tmp_path):  # noqa: F811
    enroll(repo, Board())
    marker = repo / MEMORY / "project.json"
    before = marker.read_bytes()
    policy = CodexExecutionPolicy.model_validate_json(
        Path(os.environ["F65_READ_PROFILE"]).read_text()
    )
    neutral = tmp_path / "neutral"
    neutral.mkdir()
    policy.verify_files(neutral)
    assert policy.workspace_access == "read"
    code = """from pathlib import Path
import sys
marker=Path(sys.argv[1])
for operation in [lambda: marker.read_bytes(),lambda: marker.with_suffix('.probe').touch()]:
    try: operation()
    except OSError: continue
    raise RuntimeError("exposed")
print("denied")
"""
    result = subprocess.run(
        [str(policy.binary), "sandbox", "-P", policy.name, *policy.cli_args(), "-C", str(neutral),
         "python3", "-c", code, str(marker)], timeout=15, check=True, text=True, capture_output=True
    )
    assert result.stdout.strip() == "denied"
    assert marker.read_bytes() == before and not marker.with_suffix(".probe").exists()


def test_unknown_item_and_unsafe_link_in_existing_registration(repo, tmp_path):  # noqa: F811
    board = Board()
    enroll(repo, board)
    memory = repo / MEMORY
    (memory / "other").touch(mode=0o600)
    with pytest.raises(DiscoveryError, match="UNKNOWN_ITEM"):
        run(repo, board)
    (memory / "other").unlink()
    verify = memory / "verification.json"
    verify.rename(tmp_path / "elsewhere")
    verify.symlink_to(tmp_path / "elsewhere")
    with pytest.raises(DiscoveryError, match="UNSAFE"):
        run(repo, board)


def test_late_directory_collision_does_not_replace_empty_directory(tmp_path):
    source, destination = tmp_path / "before", tmp_path / "after"
    source.mkdir()
    destination.mkdir()
    (source / "project.json").touch()
    with pytest.raises(FileExistsError):
        registration.publish(source, destination)
    assert not list(destination.iterdir())
    assert (source / "project.json").exists()


def test_explicit_init_without_git_template_can_register(tmp_path):
    from orchestrator.adapters.git_setup import prepare_repository

    root = tmp_path / "empty"
    root.mkdir()
    prepare_repository(root, "init", None)
    git(root, "commit", "--allow-empty", "-m", "seed")
    assert enroll(root, Board()).registration is not None
    assert not git(root, "status", "--porcelain").stdout
