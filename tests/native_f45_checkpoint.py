"""Read-only interruption evidence. This recorder never reconciles or resumes a run.

Each directory is exclusive. SQLite is backed up consistently through a read-only
connection. Git/native/board observations have separate timestamps: no distributed
atomic snapshot or runtime inactivity is inferred from this local checkpoint.
"""

import argparse
import hashlib
import json
import os
import re
import socket
import sqlite3
import subprocess
import tarfile
from datetime import UTC, datetime
from pathlib import Path

from native_f37_host import protected_config
from prepare_f45_project import write_json


def now():
    return datetime.now(UTC).isoformat()


def command(argv, cwd=None):
    try:
        result = subprocess.run(argv, cwd=cwd, capture_output=True, text=True, timeout=30,
                                env={k: v for k, v in os.environ.items()
                                     if not k.startswith("GIT_")} | {"GIT_OPTIONAL_LOCKS": "0",
                                                                    "GIT_TERMINAL_PROMPT": "0"})
        return dict(observed_at=now(), exit_code=result.returncode, stdout=result.stdout,
                    stderr=result.stderr)
    except (OSError, subprocess.TimeoutExpired) as error:
        return dict(observed_at=now(), uncertain=True, error_type=type(error).__name__)


def archive_worktree(path, output):
    """Preserve actual uncommitted bytes too; symlinks are archived, never followed."""
    size = 0
    fd = os.open(output, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
    os.close(fd)
    with tarfile.open(output, mode="w", dereference=False) as archive:
        for directory, dirs, files in os.walk(path, followlinks=False):
            dirs[:] = [d for d in dirs if d != ".git"]
            for name in [*dirs, *files]:
                candidate = Path(directory) / name
                if candidate.name == ".git":
                    continue
                size += candidate.lstat().st_size
                if size > 128 * 1024 * 1024:
                    raise ValueError("F45_WORKTREE_ARCHIVE_LIMIT")
                archive.add(candidate, arcname=str(candidate.relative_to(path)), recursive=False)
    return dict(observed_bytes=size, sha256=hashlib.sha256(output.read_bytes()).hexdigest())


def checkpoint(config_path, label):
    if not re.fullmatch(r"[a-z0-9][a-z0-9-]{0,63}", label):
        raise ValueError("F45_CHECKPOINT_LABEL_INVALID")
    config_path = config_path.resolve()
    c = protected_config(config_path)
    root = config_path.parent
    target = root / "checkpoints" / label
    target.mkdir(mode=0o700)  # Existing checkpoint is evidence, never overwrite it.
    record = dict(version=1, label=label, started_at=now(), hostname=socket.gethostname(),
                  boot_id=Path("/proc/sys/kernel/random/boot_id").read_text().strip(),
                  configuration_sha256=hashlib.sha256(config_path.read_bytes()).hexdigest(),
                  source_pins=c["source_pins"], server=c["server"],
                  stage="OBSERVATION_ONLY_NOT_RECOVERY_AUTHORITY")
    settings = c["settings"]
    db_path = Path(settings["sqlite_path"])
    # mode=ro fails on a missing database instead of manufacturing an empty one.
    destination = target / "state.db"
    fd = os.open(destination, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
    os.close(fd)
    with sqlite3.connect(db_path.as_uri() + "?mode=ro", uri=True) as db:
        with sqlite3.connect(destination) as backup:
            db.backup(backup)
            record["sqlite_integrity"] = backup.execute("PRAGMA integrity_check").fetchall()
            record["tables"] = {}
            for (table,) in backup.execute(
                "SELECT name FROM sqlite_master WHERE type='table' ORDER BY name"
            ).fetchall():
                if not re.fullmatch(r"[a-z_]+", table):
                    raise ValueError("F45_SQLITE_TABLE_INVALID")
                columns = [r[1] for r in backup.execute(f'PRAGMA table_info("{table}")')]
                record["tables"][table] = [dict(zip(columns, row, strict=True)) for row in
                                            backup.execute(f'SELECT * FROM "{table}"')]
    record["database_sha256"] = hashlib.sha256(destination.read_bytes()).hexdigest()
    repository = settings["repository"]
    git = ["git", "--no-replace-objects", "-c", "core.hooksPath=/dev/null", "-c",
           "core.fsmonitor=false", "-C", repository]
    # Avoid status/diff: a repository's external filters must not run while recording.
    record["git"] = {key: command([*git, *args]) for key, args in {
        "refs": ("show-ref", "--head"),
        "worktrees": ("worktree", "list", "--porcelain"),
        "graph": ("log", "--all", "--format=%H %P", "-100"),
    }.items()}
    record["git_bundle"] = command([*git, "bundle", "create", str(target / "refs.bundle"),
                                     "--all"])
    if (target / "refs.bundle").exists():
        (target / "refs.bundle").chmod(0o600)
    record["worktree_archives"] = []
    trees = record["git"]["worktrees"]
    if trees.get("exit_code") == 0:
        for line in trees["stdout"].splitlines():
            if not line.startswith("worktree "):
                continue
            path = Path(line.removeprefix("worktree "))
            entry = dict(path=str(path))
            try:
                resolved = path.resolve()
                if (path.is_symlink() or resolved != path
                        or not (resolved == Path(repository)
                                or Path(settings["worktree_root"]) in resolved.parents)):
                    raise ValueError("F45_WORKTREE_SCOPE_UNVERIFIED")
                if not path.is_dir():
                    raise FileNotFoundError
                entry.update(archive_worktree(path, target / (
                    "worktree-" + str(len(record["worktree_archives"])) + ".tar")))
            except (OSError, ValueError) as error:
                entry.update(uncertain=True, error_type=type(error).__name__)
            record["worktree_archives"].append(entry)
    # Saved /proc facts establish observed identities, never a stop decision.
    identities = []
    for path in Path("/proc").iterdir():
        if not path.name.isdigit():
            continue
        try:
            fields = (path / "stat").read_text().rsplit(")", 1)[1].split()
            identities.append(dict(pid=int(path.name), parent=int(fields[1]),
                                   group=int(fields[2]), start_time=fields[19]))
        except (OSError, ValueError, IndexError):
            continue
    record["observed_process_identities"] = identities
    if os.environ.get("HERDR_ENV") == "1" and c["server"].startswith("hc-f45-"):
        record["herdr_status"] = command(["herdr", "--session", c["server"], "status"])
        record["herdr_agents"] = command(["herdr", "--session", c["server"], "agent", "list"])
    else:
        record["herdr_uncertain"] = "HERDR_CONTEXT_OR_TEST_SERVER_UNVERIFIED"
    record["finished_at"] = now()
    write_json(target / "checkpoint.json", record)
    return target


def compare_boot(before, after):
    a, b = (protected_config(p / "checkpoint.json") for p in (before, after))
    if a["configuration_sha256"] != b["configuration_sha256"] or a["hostname"] != b["hostname"]:
        raise ValueError("F45_CHECKPOINT_SCOPE_CHANGED")
    return dict(observation_only=True, boot_changed=a["boot_id"] != b["boot_id"],
                before=a["label"], after=b["label"],
                recovery_verified=False)  # Different boots alone are not acceptance.


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("config", type=Path)
    parser.add_argument("label")
    args = parser.parse_args()
    print(json.dumps(dict(checkpoint=str(checkpoint(args.config, args.label)))))
