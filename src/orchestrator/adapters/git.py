import hashlib
import os
import re
import subprocess
import sys
import tempfile
from dataclasses import dataclass
from pathlib import Path

from orchestrator.adapters.bounded_process import run_command
from orchestrator.domain.git_facts import ChangedFile, GitDiff, GitSnapshot, WorktreeChange
from orchestrator.process_lock import check_ownership, git_lock_fds


class GitError(RuntimeError):
    """Safe Git error: no command output, paths or credentials."""


class GitWriteTimeout(GitError):
    """The protected write may already have changed refs or the worktree."""


@dataclass(frozen=True)
class MergeIntent:
    kind: str
    source_branch: str
    target_branch: str
    source_commit: str
    target_commit: str
    operation_id: str

    def validate_direction(self, registered_target=None) -> None:
        source, target = self.source_branch, self.target_branch
        if self.kind in {"sync_task_with_epic", "sync_epic_with_main"}:
            source, target = target, source
        if self.kind in {"merge_task_to_epic", "sync_task_with_epic"}:
            epic = target.removeprefix("feature/epic-")
            if target.startswith("feature/epic-") and epic and source.startswith(f"task/{epic}-"):
                return
        elif self.kind in {"merge_epic_to_main", "sync_epic_with_main"}:
            if source.startswith("feature/epic-") and target == "main":
                return
        elif self.kind == "merge_epic_to_target":
            if (source.startswith("feature/epic-") and source != target
                    and registered_target == target and not target.startswith("task/")):
                return
        raise GitError("operation does not permit this merge direction")


class GitAdapter:
    DEFAULT_DIFF_BYTES = 1024 * 1024
    MAX_DIFF_BYTES = 64 * 1024 * 1024

    def __init__(self, repository: Path, *, registered_target=None):
        self.registered_target = registered_target
        self.repository = repository
        if Path(self.run("rev-parse", "--show-toplevel").strip()).resolve() != repository:
            raise GitError("configured repository must be its working directory root")
        self.common_dir = Path(
            self.run("rev-parse", "--path-format=absolute", "--git-common-dir").strip()
        ).resolve()

    @staticmethod
    def _environment() -> dict[str, str]:
        env = {key: value for key, value in os.environ.items() if not key.startswith("GIT_")}
        env["GIT_TERMINAL_PROMPT"] = "0"
        env["GIT_OPTIONAL_LOCKS"] = "0"
        return env

    @staticmethod
    def _command(*arguments: str) -> tuple[str, ...]:
        return (
            "git", "--no-replace-objects", "-c", "core.hooksPath=/dev/null",
            "-c", "core.fsmonitor=false", *arguments,
        )

    def run(
        self, *arguments: str, cwd: Path | None = None, missing: bool = False,
        writing: bool = False, merge_intent: MergeIntent | None = None,
    ) -> str | None:
        check_ownership()
        environment = self._environment()
        if merge_intent is not None:
            environment.update(
                HERDR_SOURCE_REF=f"refs/heads/{merge_intent.source_branch}",
                HERDR_TARGET_REF=f"refs/heads/{merge_intent.target_branch}",
                HERDR_SOURCE_COMMIT=merge_intent.source_commit,
                HERDR_TARGET_COMMIT=merge_intent.target_commit,
                HERDR_COMMON_DIR=str(self.common_dir),
                HERDR_MERGE_PATH=str(cwd),
                HERDR_GUARD_PYTHON=sys.executable,
            )
        # A merge may outlive its controller while holding the repository lock.
        # Avoid SIGPIPE when Git flushes progress before the ref transaction.
        output = (
            {"stdout": subprocess.DEVNULL, "stderr": subprocess.DEVNULL}
            if merge_intent is not None else {"capture_output": True}
        )
        try:
            result = run_command(
                self._command(*arguments),
                cwd=cwd or self.repository,
                pass_fds=git_lock_fds() if writing else (),
                env=environment,
                **output,
                encoding="utf-8",
                errors="surrogateescape",
                timeout=30,
                check=False,
            )
        except subprocess.TimeoutExpired:
            if writing:
                raise GitWriteTimeout("GIT_WRITE_OUTCOME_UNKNOWN") from None
            raise GitError("GIT_READ_TIMEOUT") from None
        except OSError:
            raise GitError("Git operation failed; reconcile resources before retry") from None
        if result.returncode:
            if missing and result.returncode == 1:
                return None
            raise GitError("Git operation failed; reconcile resources before retry")
        return result.stdout or ""

    def head(self, branch: str) -> str | None:
        ref = f"refs/heads/{branch}"
        self.run("check-ref-format", ref)
        if self.run("show-ref", "--verify", "--quiet", ref, missing=True) is None:
            return None
        return self.run("rev-parse", "--verify", f"{ref}^{{commit}}").strip()

    def owner(self, branch: str) -> str | None:
        result = self.run("config", "--local", "--get", f"branch.{branch}.herdrOwner", missing=True)
        return result.strip() if result is not None else None

    def set_owner(self, branch: str, owner: str) -> None:
        self.run("config", "--local", f"branch.{branch}.herdrOwner", owner, writing=True)

    def worktrees(self) -> dict[Path, dict[str, str]]:
        trees, entry = {}, {}
        for field in self.run("worktree", "list", "--porcelain", "-z").split("\0"):
            if not field:
                if entry:
                    trees[Path(entry["worktree"]).resolve()] = entry
                    entry = {}
            else:
                key, _, value = field.partition(" ")
                entry[key] = value
        return trees

    def inspect(self, path: Path, branch: str, *, clean: bool) -> str:
        if path != path.resolve():
            raise GitError("worktree path must be canonical")
        entry = self.worktrees().get(path)
        if entry is None or entry.get("branch") != f"refs/heads/{branch}" or "prunable" in entry:
            raise GitError("expected branch and worktree are not registered")
        if not path.is_dir():
            raise GitError("registered worktree is missing")
        common = Path(
            self.run("rev-parse", "--path-format=absolute", "--git-common-dir", cwd=path).strip()
        ).resolve()
        actual_branch = self.run("symbolic-ref", "--quiet", "HEAD", cwd=path).strip()
        head = self.run("rev-parse", "--verify", "HEAD^{commit}", cwd=path).strip()
        if (
            common != self.common_dir
            or actual_branch != f"refs/heads/{branch}"
            or head != self.head(branch)
        ):
            raise GitError("worktree repository, branch or HEAD changed")
        if clean and self.run("status", "--porcelain=v1", "-z", cwd=path):
            raise GitError("source or unfinished worktree must be clean")
        return head

    def descends_from(self, branch: str, commit: str) -> bool:
        return (
            self.run("merge-base", "--is-ancestor", commit, f"refs/heads/{branch}", missing=True)
            is not None
        )

    def add_worktree(self, path: Path, branch: str, base: str, *, branch_exists: bool) -> None:
        if branch_exists:
            self.run("worktree", "add", str(path), branch, writing=True)
        else:
            self.run("worktree", "add", "-b", branch, str(path), base, writing=True)

    def ignored_paths(self, path: Path) -> tuple[str, ...]:
        return tuple(p for p in self.run(
            "ls-files", "--others", "--ignored", "--exclude-standard", "-z", cwd=path
        ).split("\0") if p)

    def remove_worktree(self, path: Path) -> None:
        # No force, recursive filesystem deletion, reset, or global prune.
        self.run("worktree", "remove", str(path), writing=True)

    def require_commit(self, commit: str) -> str:
        # Do not accept revision expressions, abbreviations or caller-controlled options.
        if not re.fullmatch(r"[0-9a-f]{40}", commit):
            raise GitError("commit must be a full SHA-1 object identifier")
        try:
            kind = self.run("cat-file", "-t", commit).strip()
        except GitError:
            raise GitError("commit does not exist in the configured repository") from None
        if kind != "commit":
            raise GitError("object is not a commit in the configured repository")
        return commit

    def contains_commit(self, branch: str, commit: str) -> bool:
        self.require_commit(commit)
        if self.head(branch) is None:
            raise GitError("branch does not exist in the configured repository")
        return self.descends_from(branch, commit)

    def working_changes(self, path: Path) -> tuple[WorktreeChange, ...]:
        fields = iter(self.run(
            "status", "--porcelain=v1", "-z", "--untracked-files=all",
            "--ignore-submodules=none", cwd=path,
        ).split("\0"))
        changes = []
        for field in fields:
            if not field:
                continue
            original = next(fields) if "R" in field[:2] or "C" in field[:2] else None
            changes.append(WorktreeChange(field[3:], field[0], field[1], original))
        return tuple(changes)

    def changed_files(self, base: str, current: str) -> tuple[ChangedFile, ...]:
        self.require_commit(base)
        self.require_commit(current)
        options = ("--no-ext-diff", "--no-textconv", "--no-renames", "--ignore-submodules=none")
        names = self.run("diff", *options, "--name-status", "-z", base, current, "--")
        fields = iter(names.split("\0")[:-1])
        statuses = {path: status for status, path in zip(fields, fields, strict=True)}
        stats = self.run("diff", *options, "--numstat", "-z", base, current, "--")
        files = []
        for field in stats.split("\0"):
            if not field:
                continue
            added, deleted, path = field.split("\t", 2)
            files.append(ChangedFile(
                path, statuses[path], int(added) if added != "-" else None,
                int(deleted) if deleted != "-" else None,
            ))
        return tuple(files)

    def unsafe_index_paths(self, path: Path) -> tuple[str, ...]:
        # assume-unchanged and skip-worktree can make dirty files invisible to status/diff.
        entries = self.run("ls-files", "-v", "-z", cwd=path).split("\0")
        return tuple(entry[2:] for entry in entries if entry and (
            entry[0].islower() or entry[0] == "S"
        ))

    def _diff(self, path: Path, revisions: tuple[str, ...], max_bytes: int) -> GitDiff:
        if type(max_bytes) is not int or not 1 <= max_bytes <= self.MAX_DIFF_BYTES:
            raise GitError("diff byte limit must be a positive integer up to 64 MiB")
        command = self._command(
            "-c", "color.ui=false", "diff", "--no-ext-diff", "--no-textconv",
            "--no-renames", "--binary", "--full-index", "--submodule=short",
            "--ignore-submodules=none",
            "--no-color", "--src-prefix=a/", "--dst-prefix=b/", *revisions, "--",
        )
        # Spool to a private temporary file: a large diff never floods process memory.
        # Hash/count the whole output, then return an explicitly bounded preview.
        with tempfile.TemporaryFile() as output:
            try:
                result = run_command(
                    command, cwd=path, env=self._environment(), stdout=output,
                    stderr=subprocess.DEVNULL, timeout=30, check=False,
                )
            except (OSError, subprocess.TimeoutExpired):
                raise GitError("Git diff failed; no complete review evidence") from None
            if result.returncode:
                raise GitError("Git diff failed; no complete review evidence")
            size = output.tell()
            output.seek(0)
            digest = hashlib.file_digest(output, "sha256").hexdigest()
            output.seek(0)
            return GitDiff(output.read(max_bytes), size, digest, size <= max_bytes, command)

    def snapshot(
        self, path: Path, branch: str, base: str, *, expected_commit: str | None = None,
        max_diff_bytes: int = DEFAULT_DIFF_BYTES,
    ) -> GitSnapshot:
        """Observe a registered worktree and pin the commit diff to full object IDs."""
        self.require_commit(base)
        current = self.inspect(path, branch, clean=False)
        if expected_commit is not None and self.require_commit(expected_commit) != current:
            raise GitError("worktree HEAD differs from the expected review commit")
        before = self.working_changes(path)
        unsafe = self.unsafe_index_paths(path)
        files = self.changed_files(base, current)
        committed = self._diff(path, (base, current), max_diff_bytes)
        staged = self._diff(path, ("--cached", current), max_diff_bytes)
        unstaged = self._diff(path, (), max_diff_bytes)
        contains = self.contains_commit(branch, base)
        # Concurrent changes invalidate this observation; there is no approval here.
        stable = (
            self.inspect(path, branch, clean=False) == current
            and self.working_changes(path) == before
            and self.unsafe_index_paths(path) == unsafe
            and self._diff(path, ("--cached", current), max_diff_bytes).sha256 == staged.sha256
            and self._diff(path, (), max_diff_bytes).sha256 == unstaged.sha256
        )
        return GitSnapshot(
            str(self.repository), str(self.common_dir), str(path), branch, base, current,
            contains, files, before, unsafe, committed, staged, unstaged, stable,
        )

    def in_progress(self, path: Path) -> bool:
        names = ("MERGE_HEAD", "CHERRY_PICK_HEAD", "REVERT_HEAD", "rebase-merge", "rebase-apply")
        for name in names:
            location = self.run(
                "rev-parse", "--path-format=absolute", "--git-path", name, cwd=path,
            ).strip()
            if Path(location).exists():
                return True
        return False

    def parents(self, commit: str) -> tuple[str, ...]:
        self.require_commit(commit)
        return tuple(self.run("rev-list", "--parents", "-n", "1", commit).strip().split()[1:])

    def find_operation_merge(
        self, branch: str, operation_id: str, target: str, source: str,
    ) -> str | None:
        if self.head(branch) is None:
            raise GitError("delivery branch is missing")
        marker = f"herdr-operation:{operation_id}"
        matches = self.run(
            "log", "--first-parent", "--fixed-strings", f"--grep={marker}",
            "--format=%H", f"refs/heads/{branch}", "--",
        ).splitlines()
        valid = []
        for candidate in matches:
            message = self.run("show", "-s", "--format=%B", candidate).strip()
            if marker in message.splitlines() and self.parents(candidate) == (target, source):
                valid.append(candidate)
        if len(valid) > 1:
            raise GitError("multiple merge results require reconciliation")
        return valid[0] if valid else None

    def merge_commit(self, path: Path, intent: MergeIntent) -> None:
        intent.validate_direction(self.registered_target)
        self.require_commit(intent.source_commit)
        if self.head(intent.source_branch) != intent.source_commit or (
            self.inspect(path, intent.target_branch, clean=True) != intent.target_commit
        ):
            raise GitError("reviewed merge inputs changed")
        hooks = Path(__file__).resolve().with_name("merge_hooks")
        if not os.access(hooks / "reference-transaction", os.X_OK):
            raise GitError("protected merge hook unavailable")
        # A configured external merge/filter program must not execute repository-controlled code.
        drivers = self.run(
            "config", "--name-only", "--get-regexp",
            r"^(merge\..*\.driver|filter\..*\.(process|clean|smudge))$", cwd=path, missing=True,
        )
        if drivers:
            raise GitError("external merge or filter drivers require an explicit operator decision")
        self.run(
            "-c", f"core.hooksPath={hooks}",
            "-c", "commit.gpgSign=false", "-c", "merge.autoStash=false",
            "-c", "merge.renormalize=false", "-c", "rerere.enabled=false",
            "merge", "--no-ff", "--no-overwrite-ignore", "--no-edit",
            "-m", f"herdr-operation:{intent.operation_id}", intent.source_commit,
            cwd=path, writing=True, merge_intent=intent,
        )

    def _worker_git(self, path, arguments, *, data=None, environment=None):
        """Fixed broker operations, isolated from inherited Git environment/hooks."""
        try:
            result = run_command(
                self._command(*arguments), cwd=path, pass_fds=git_lock_fds(),
                env=self._environment() | dict(environment or {}), input=data,
                capture_output=True, timeout=30, check=False,
            )
            if result.returncode:
                raise GitError("worker Git operation requires reconciliation")
            return result.stdout.decode("utf-8", errors="surrogateescape").strip()
        except (OSError, subprocess.TimeoutExpired):
            raise GitError("worker Git outcome is unknown; reconcile the saved intent") from None

    def worker_tree(self, path, parent, files, private_index):
        """Build an exact-byte tree in an operator-private index, without filters."""
        self.require_commit(parent)
        environment = {"GIT_INDEX_FILE": str(private_index)}
        self._worker_git(path, ("-c", "core.sparseCheckout=false", "read-tree", parent),
                         environment=environment)
        for name, entry in files.items():
            if entry is None:
                arguments = ("update-index", "--force-remove", "--", name)
            else:
                mode, content = entry
                blob = self._worker_git(path, ("hash-object", "--no-filters", "-w", "--stdin"),
                                        data=content, environment=environment)
                arguments = ("update-index", "--add", "--cacheinfo", f"{mode:o},{blob},{name}")
            self._worker_git(path, arguments, environment=environment)
        return self._worker_git(path, ("write-tree",), environment=environment)

    def worker_commit_object(self, path, tree, parent, message, operation_id, author, timestamp):
        """Frozen identity/time/content make recovery produce the same Git object."""
        self.require_commit(parent)
        environment = {
            "GIT_AUTHOR_NAME": author[0], "GIT_AUTHOR_EMAIL": author[1],
            "GIT_COMMITTER_NAME": author[0], "GIT_COMMITTER_EMAIL": author[1],
            "GIT_AUTHOR_DATE": timestamp, "GIT_COMMITTER_DATE": timestamp,
        }
        return self._worker_git(
            path, ("-c", "commit.gpgSign=false", "commit-tree", tree, "-p", parent,
                   "-m", message, "-m", "herdr-worker-commit:" + operation_id),
            environment=environment,
        )

    def worker_update_ref(self, path, branch, commit, parent):
        self.require_commit(commit)
        self.require_commit(parent)
        self.run("check-ref-format", "refs/heads/" + branch)
        self._worker_git(path, ("update-ref", "refs/heads/" + branch, commit, parent))

    def worker_sync_index(self, path, commit):
        self.require_commit(commit)
        # No -u: never overwrite a Worker's files while reconciling the index.
        self._worker_git(path, ("-c", "core.sparseCheckout=false", "read-tree", commit))
