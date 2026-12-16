"""Linux publication and access boundaries for a V2 primary worktree."""

import ctypes
import os
import stat
from pathlib import Path

from orchestrator.adapters.git import GitAdapter, GitError

MEMORY = "AgentCoordinator"


def ensure_untracked(root, target):
    git = GitAdapter(root)
    if not git.head(target):
        raise GitError("TARGET_BRANCH_MISSING")
    if git.run("ls-files", "-z", "--", MEMORY) or git.run(
        "ls-tree", "-z", "refs/heads/" + target, "--", MEMORY
    ):
        raise GitError("PROJECT_MEMORY_TRACKED")
    return git


def exclude(git):
    """Preserve existing operator rules. Never follow links outside Git metadata."""
    info = git.common_dir / "info"
    info.mkdir(exist_ok=True, mode=0o700)
    if info.resolve() != info or not info.is_dir():
        raise GitError("UNSAFE_GIT_INFO")
    path = info / "exclude"
    flags = os.O_NOFOLLOW | os.O_NONBLOCK | os.O_RDWR | os.O_CREAT | os.O_APPEND
    with os.fdopen(os.open(path, flags, 0o600), "r+b") as output:
        metadata = os.fstat(output.fileno())
        if (not stat.S_ISREG(metadata.st_mode) or metadata.st_uid != os.getuid()
                or metadata.st_nlink != 1 or metadata.st_mode & 0o022):
            raise GitError("UNSAFE_GIT_EXCLUDE")
        rule = b"/AgentCoordinator/"
        if rule not in output.read().splitlines():
            output.write(b"\n" + rule + b"\n")
            output.flush()
            os.fsync(output.fileno())
    if git.run("check-ignore", "--no-index", "-q", "--", MEMORY + "/project.json",
               missing=True) is None:
        raise GitError("PROJECT_MEMORY_NOT_IGNORED")


def publish(staged, destination):
    """Same-device, atomic and no replacement, including an unexpected empty directory."""
    libc = ctypes.CDLL(None, use_errno=True)
    if not hasattr(libc, "renameat2"):
        raise OSError("requires Linux renameat2")
    # AT_FDCWD, RENAME_NOREPLACE
    if libc.renameat2(-100, os.fsencode(staged), -100, os.fsencode(destination), 1):
        err = ctypes.get_errno()
        raise OSError(err, os.strerror(err))
    for directory in (destination.parent, staged.parent):
        fd = os.open(directory, os.O_DIRECTORY)
        try:
            os.fsync(fd)
        finally:
            os.close(fd)


def verification_argv(worktree: Path, command: tuple[str, ...]) -> list[str]:
    """Run offline tests in a private mount namespace, without home or shared Git."""
    if (worktree.resolve(strict=True) != worktree or not worktree.is_dir()
            or os.path.lexists(worktree / MEMORY) or not (worktree / ".git").is_file()
            or (worktree / ".git").is_symlink() or not command):
        raise ValueError("isolated linked worktree required")
    argv = ["/usr/bin/bwrap", "--unshare-all", "--die-with-parent", "--new-session",
            "--ro-bind", "/usr", "/usr", "--ro-bind", "/lib", "/lib"]
    if Path("/lib64").exists():
        argv.extend(["--ro-bind", "/lib64", "/lib64"])
    return [*argv, "--proc", "/proc", "--dev", "/dev", "--tmpfs", "/tmp",
            "--ro-bind", str(worktree), "/work", "--chdir", "/work", "--clearenv",
            "--setenv", "PATH", "/usr/bin:/bin", "--setenv", "PYTHONDONTWRITEBYTECODE", "1",
            "--", *command]
