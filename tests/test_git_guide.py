import json
from hashlib import sha256

import pytest
from test_project_start import git, repo  # noqa: F401

from orchestrator.adapters.git import GitError
from orchestrator.application import git_guide
from orchestrator.application.project_start import DiscoveryError, discover


def run(root, *answers):
    replies = iter(answers)
    return git_guide.guide(discover(root), ask=lambda _: next(replies), show=lambda _: None,
                           state=root.parent / "state")


def test_init_preserves_nonempty_work_and_requires_commit(tmp_path):
    root = tmp_path / "folder"
    root.mkdir()
    original = root / "notes"
    original.write_bytes(b"untouched")
    before = sha256(original.read_bytes()).digest()
    with pytest.raises(DiscoveryError, match="EMPTY"):
        run(root, "klona")
    for args in [("avbryt",), ("öppna",), ("init", "nej")]:
        assert run(root, *args)[1] is None
        assert list(root.iterdir()) == [original]
    assert run(root, "init", "ja")[1] is None
    inode = (root / ".git").stat().st_ino
    assert run(root)[1] is None and (root / ".git").stat().st_ino == inode
    assert sha256(original.read_bytes()).digest() == before
    git(root, "commit", "--allow-empty", "-m", "ready")
    assert run(root, "main")[1] == "main"


def test_existing_repo_ambiguous_never_switches_branch(repo):  # noqa: F811
    git(repo, "branch", "feature")
    before = git(repo, "show-ref").stdout
    assert run(repo, "")[1] is None
    with pytest.raises(DiscoveryError, match="TARGET_BRANCH"):
        run(repo, "fea")
    assert run(repo, "feature")[1] == "feature"
    assert run(repo)[1] == "feature"
    assert git(repo, "show-ref").stdout == before
    assert git(repo, "branch", "--show-current").stdout.strip() == "main"


def test_clone_interrupted_after_effect_recovers_without_repeating(repo, tmp_path, monkeypatch):  # noqa: F811
    bare = tmp_path / "bare"
    git(tmp_path, "clone", "--bare", str(repo), str(bare))
    target = tmp_path / "target"
    target.mkdir()
    prepare = git_guide.prepare_repository
    calls = []

    def interrupted(*args):
        calls.append(args)
        prepare(*args)
        raise KeyboardInterrupt

    monkeypatch.setattr(git_guide, "prepare_repository", interrupted)
    with pytest.raises(KeyboardInterrupt):
        run(target, "klona", str(bare), "ja")
    assert run(target, "main")[1] == "main"
    assert run(target)[1] == "main" and len(calls) == 1
    assert git(repo, "rev-parse", "HEAD").stdout == git(target, "rev-parse", "HEAD").stdout
    data = next((tmp_path / "state").glob("*.json")).read_text()
    assert json.loads(data)["action"] == "clone" and str(bare) not in data


def test_partial_clone_does_not_restart_into_original_files(tmp_path, monkeypatch):
    root = tmp_path / "dest"
    root.mkdir()

    def partial(*_):
        (root / "interrupted").write_text("keep")
        raise KeyboardInterrupt

    monkeypatch.setattr(git_guide, "prepare_repository", partial)
    with pytest.raises(KeyboardInterrupt):
        run(root, "klona", "https://example.invalid/repo", "ja")
    with pytest.raises(DiscoveryError, match="UNRESOLVED"):
        run(root)
    assert (root / "interrupted").read_text() == "keep"


@pytest.mark.parametrize("address", ["https://a:secret@host/repo", "https://host/r?token=secret",
                                     "ext::secret", "-c", "ssh://other@host/repo"])
def test_invalid_addresses_are_never_echoed_or_stored(tmp_path, address):
    target = tmp_path / "new"
    target.mkdir()
    with pytest.raises(GitError) as error:
        run(target, "klona", address)
    assert address not in str(error.value)
    assert not list(target.iterdir()) and not list((tmp_path / "state").glob("*.json"))


def test_interrupted_before_git_needs_a_new_choice(tmp_path, monkeypatch):
    root = tmp_path / "dest"
    root.mkdir()

    def before(*_):
        raise KeyboardInterrupt

    with monkeypatch.context() as patch:
        patch.setattr(git_guide, "prepare_repository", before)
        with pytest.raises(KeyboardInterrupt):
            run(root, "init", "ja")
    assert run(root, "nej")[1] is None
    assert not list(root.iterdir())
    assert run(root, "ja", "init", "ja")[0].repository is not None
