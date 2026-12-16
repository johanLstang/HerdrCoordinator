"""Private offline snapshot of a dedicated deployment directory on Linux."""

import argparse
import hashlib
import json
import os
import shutil
import sqlite3
import stat
import tempfile
from contextlib import closing
from pathlib import Path

from orchestrator.adapters.git import GitAdapter
from orchestrator.application.audit import pending_operations
from orchestrator.config import load_settings
from orchestrator.persistence.store import SCHEMA_VERSION


def inventory(root, skip=()):
    entries = {}
    for path in sorted(root.rglob("*")):
        if path in skip:
            continue
        mode = path.lstat().st_mode
        if stat.S_ISLNK(mode):
            value = os.readlink(path)
            if Path(value).is_absolute() or not (path.parent / value).resolve().is_relative_to(
                root
            ):
                raise ValueError("external symbolic link requires separate backup planning")
        elif stat.S_ISREG(mode):
            with path.open("rb") as stream:
                value = hashlib.file_digest(stream, "sha256").hexdigest()
        elif stat.S_ISDIR(mode):
            value = None
        else:
            raise ValueError("stop runtime and remove sockets or special files from snapshot scope")
        entries[str(path.relative_to(root))] = (mode, value)
    return entries


def digest(entries):
    return hashlib.sha256(json.dumps(entries, sort_keys=True).encode()).hexdigest()


def validate_db(path):
    with closing(sqlite3.connect(path.as_uri() + "?mode=ro", uri=True)) as db:
        if (
            db.execute("PRAGMA user_version").fetchone() != (SCHEMA_VERSION,)
            or db.execute("PRAGMA integrity_check").fetchall() != [("ok",)]
            or db.execute("PRAGMA foreign_key_check").fetchone()
        ):
            raise ValueError("SQLite integrity check failed")


def separate(root, snapshot):
    if Path.home().resolve().is_relative_to(root):
        raise ValueError("use a dedicated project directory, not the home or system tree")
    if root.is_relative_to(snapshot) or snapshot.is_relative_to(root):
        raise ValueError("backup and deployment directories must be disjoint")


def save(root, snapshot, config):
    separate(root, snapshot)
    if snapshot.exists() or snapshot.is_symlink():
        raise FileExistsError("choose a new backup directory")
    settings = load_settings(config)
    paths = (settings.repository, settings.worktree_root, settings.sqlite_path)
    if not all(path.is_relative_to(root) for path in paths):
        raise ValueError("all registered data must belong to this dedicated deployment directory")
    git = GitAdapter(settings.repository)
    if (
        not git.common_dir.is_relative_to(root)
        or (git.common_dir / "objects/info/alternates").exists()
        or not all(path.is_relative_to(root) and path.is_dir() for path in git.worktrees())
    ):
        raise ValueError("repository has external or missing worktrees or object storage")
    database = settings.sqlite_path
    skip = {database, *(Path(str(database) + s) for s in ("-wal", "-shm", "-journal"))}
    with tempfile.TemporaryDirectory(dir=snapshot.parent) as temp:
        staging = Path(temp) / "snapshot"
        staging.mkdir(mode=0o700)
        files = staging / "files"
        # The operator has stopped writers. Also exclude SQLite writers across
        # the file copy and use a separate reader for the online backup API.
        with closing(sqlite3.connect(database.as_uri() + "?mode=rw", uri=True)) as lock:
            lock.execute("BEGIN IMMEDIATE")
            before = inventory(root, skip)
            shutil.copytree(
                root,
                files,
                symlinks=True,
                ignore=lambda directory, names: [
                    name for name in names if Path(directory) / name in skip
                ],
            )
            if inventory(files) != before or inventory(root, skip) != before:
                raise ValueError("files changed during snapshot")
            relative_db = database.relative_to(root)
            saved_db = files / relative_db
            with closing(sqlite3.connect(database.as_uri() + "?mode=ro", uri=True)) as reader:
                with closing(sqlite3.connect(saved_db)) as copy:
                    journal = reader.execute("PRAGMA journal_mode").fetchone()[0]
                    reader.backup(copy)
                    copy.execute("PRAGMA journal_mode=DELETE")
            shutil.copymode(database, saved_db)
        validate_db(saved_db)
        manifest = dict(
            version=1,
            root=str(root),
            database=str(relative_db),
            journal=journal,
            digest=digest(inventory(files)),
        )
        (staging / "manifest.json").write_text(json.dumps(manifest) + "\n")
        snapshot.mkdir(mode=0o700)  # Reserve this new name before publishing the verified copy.
        staging.rename(snapshot)


def verify(snapshot):
    manifest = json.loads((snapshot / "manifest.json").read_text())
    files = snapshot / "files"
    database = (files / manifest["database"]).resolve()
    if (
        manifest["version"] != 1
        or not database.is_relative_to(files)
        or digest(inventory(files)) != manifest["digest"]
    ):
        raise ValueError("backup contents do not match manifest")
    validate_db(database)
    return manifest


def verify_upgrade(snapshot):
    """Check a frozen V1 deployment before a separate V2 project is started."""
    manifest = verify(snapshot)
    path = snapshot / "files" / manifest["database"]
    with closing(sqlite3.connect(path.as_uri() + "?mode=ro", uri=True)) as db:
        db.execute("PRAGMA trusted_schema=OFF")
        if db.execute("PRAGMA application_id").fetchone() != (0,):
            raise ValueError("not a V1 deployment")
        for table, field, terminal in (
            ("coordinator_runs", "status", "STOPPED"),
            ("epic_runs", "status", "DONE"),
            ("task_runs", "internal_status", "DONE"),
        ):
            if db.execute(f"SELECT 1 FROM {table} WHERE completed_at IS NULL "
                          f"OR {field} IS NOT ? "
                          f"OR json_extract(payload,'$.{field}') IS NOT {field} "
                          "OR json_extract(payload,'$.completed_at') IS NULL LIMIT 1",
                          (terminal,)).fetchone():
                raise ValueError("V1 run is not confirmed complete")
        projects = db.execute("SELECT project_id FROM coordinator_runs "
                              "UNION SELECT project_id FROM epic_runs").fetchall()
        if any(pending_operations(db, project) for project, in projects):
            raise ValueError("V1 operation needs reconciliation")


def restore(root, snapshot):
    separate(root, snapshot)
    manifest = verify(snapshot)
    if str(root) != manifest["root"] or root.exists() or root.is_symlink():
        raise ValueError("restore requires the original absolute path and an absent destination")
    # Keep incomplete output private and outside the operational path.
    with tempfile.TemporaryDirectory(dir=root.parent) as temp:
        staging = Path(temp) / "restored"
        shutil.copytree(snapshot / "files", staging, symlinks=True)
        if digest(inventory(staging)) != manifest["digest"]:
            raise ValueError("restore verification failed")
        validate_db(staging / manifest["database"])
        if manifest["journal"] == "wal":
            with closing(sqlite3.connect(staging / manifest["database"])) as db:
                if db.execute("PRAGMA journal_mode=WAL").fetchone() != ("wal",):
                    raise ValueError("could not restore WAL mode")
        root.mkdir(mode=0o700)  # A concurrent restore must not replace an existing directory.
        staging.rename(root)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    for name in ("save", "verify", "verify-upgrade", "restore"):
        cmd = commands.add_parser(name)
        cmd.add_argument("snapshot", type=Path)
        if name in {"save", "restore"}:
            cmd.add_argument("root", type=Path)
        if name == "save":
            cmd.add_argument("config", type=Path)
    args = parser.parse_args()
    os.umask(0o077)
    snapshot = args.snapshot.absolute()
    if snapshot != snapshot.resolve():
        parser.error("snapshot path must be canonical")
    if args.command == "verify-upgrade":
        verify_upgrade(snapshot)
    elif args.command == "verify":
        verify(snapshot)
    else:
        root = args.root.absolute()
        if root != root.resolve():
            parser.error("deployment path must be canonical")
        if args.command == "save":
            save(root, snapshot, args.config)
        else:
            restore(root, snapshot)
    print(args.command + " verified")
