"""Private Git reference-transaction hook. Runs in the destination worktree."""

import os
import subprocess
import sys
from pathlib import Path


def git(*args: str) -> bytes:
    return subprocess.check_output(["git", *args])


def ignored_collision(target: str, source: str) -> bool:
    # Git can overwrite an ignored file during an ort merge. Collapse wholly
    # ignored directories so build outputs do not require a filesystem walk.
    ignored = {
        name.rstrip(b"/") for name in git(
            "ls-files", "--others", "--ignored", "--exclude-standard", "--directory", "-z",
        ).split(b"\0") if name
    }
    if not ignored:
        return False
    incoming = set(git(
        "diff", "--no-ext-diff", "--no-renames", "--name-only", "--diff-filter=AMT",
        "-z", target, source, "--",
    ).split(b"\0")) - {b""}

    # Check exact names and file/directory changes in both directions.
    def overlaps(path, others):
        while path:
            if path in others:
                return True
            path = path.rpartition(b"/")[0]
        return False

    return any(overlaps(path, ignored) for path in incoming) or any(
        overlaps(path, incoming) for path in ignored
    )


def prepared() -> bool:
    env = os.environ
    source, target = env["HERDR_SOURCE_COMMIT"], env["HERDR_TARGET_COMMIT"]
    branch = os.fsencode(env["HERDR_TARGET_REF"])
    if (
        Path.cwd() != Path(env["HERDR_MERGE_PATH"])
        or git("rev-parse", "--path-format=absolute", "--git-common-dir").rstrip(b"\n")
        != os.fsencode(env["HERDR_COMMON_DIR"])
        or git("symbolic-ref", "--quiet", "HEAD").strip() != branch
        or git("rev-parse", "--verify", env["HERDR_SOURCE_REF"]).strip() != source.encode()
    ):
        return False
    for line in sys.stdin.buffer:
        old, new, ref = line.split()
        if ref == b"ORIG_HEAD":
            if new != target.encode() or git(
                "status", "--porcelain=v1", "-z", "--untracked-files=normal",
                "--ignore-submodules=none",
            ):
                return False
            index_entries = git("ls-files", "-v", "-z").split(b"\0")
            if any(entry[:1].islower() or entry.startswith(b"S ") for entry in index_entries):
                return False
            if ignored_collision(target, source):
                return False
        elif ref in (b"HEAD", branch):
            if old != target.encode():
                return False
            parents = git("rev-list", "--parents", "-n", "1", new.decode()).split()
            if parents != [new, target.encode(), source.encode()]:
                return False
        elif ref != b"AUTO_MERGE":
            return False
    return True


if __name__ == "__main__":
    sys.exit(0 if prepared() else 1)
