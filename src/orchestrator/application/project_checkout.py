"""Private V2 worktrees and the sole Worker file/test/commit boundary."""

import hashlib
import os
import stat
import subprocess
import tempfile
from datetime import UTC, datetime
from pathlib import Path

from orchestrator.adapters.bounded_process import run_command
from orchestrator.adapters.git import GitAdapter
from orchestrator.adapters.project_memory import MEMORY, verification_argv
from orchestrator.application.project_order import OrderError, require
from orchestrator.application.project_start import discover, private
from orchestrator.application.registration import Verification, _load
from orchestrator.application.worker_commit_service import WorkerCommitService
from orchestrator.process_lock import Level, process_lock


class Checkout:
    def __init__(self, host, order):
        self.host, self.order = host, order
        self.git = GitAdapter(host.root, registered_target=host.project.registration.target_branch)
        self.root = host.root.parent / (".herdr-" + order.project)
        self.epic = self.root / ("epic-" + order.epic)
        self.path = self.root / ("task-" + order.task)
        self.target = host.project.registration.target_branch
        self.branch = "feature/epic-" + order.epic
        self.task_branch = "task/" + order.epic + "-" + order.task

    def lock(self):
        return process_lock(self.git.common_dir / "herdr-integration.lock", Level.REPOSITORY,
                            busy=OrderError("GIT_BUSY"), unavailable=OrderError("GIT_LOCK_FAILED"))

    def check_base(self):
        g = self.git
        require(discover(self.host.root).registration == self.host.project.registration,
                "PROJECT_CHANGED")
        target = g.inspect(self.host.root, self.target, clean=True)
        require(not g.in_progress(self.host.root) and not g.unsafe_index_paths(self.host.root),
                "UNSAFE_TARGET")
        if g.head(self.branch):
            require(g.inspect(self.epic, self.branch, clean=True) == self.order.base
                    and not g.in_progress(self.epic) and g.contains_commit(self.branch, target)
                    and g.owner(self.branch) == self.order.project, "STALE_EPIC")
        else:
            require(target == self.order.base and not os.path.lexists(self.epic), "STALE_BASE")
        require(not os.path.lexists(self.path) and not g.head(self.task_branch), "TASK_EXISTS")
        if os.path.lexists(self.root):
            private(self.root, directory=True)
        return target

    def create(self, item):
        with self.lock():
            require(self.check_base() == item["target_sha"], "TARGET_CHANGED")
            self.root.mkdir(mode=0o700, exist_ok=True)
            private(self.root, directory=True)
            if not self.git.head(self.branch):
                self.git.add_worktree(self.epic, self.branch, self.order.base, branch_exists=False)
                self.git.set_owner(self.branch, self.order.project)
            require(self.git.inspect(self.epic, self.branch, clean=True) == self.order.base,
                    "EPIC_CHANGED")
            self.git.add_worktree(self.path, self.task_branch, self.order.base, branch_exists=False)
            self.git.set_owner(self.task_branch, item["run"])
            self.guard(item, clean=True)

    def guard(self, item, *, clean=False):
        g = self.git
        private(self.root, directory=True)
        expected = item.get("commit") or item["base"]
        require(g.owner(self.task_branch) == item["run"]
                and g.inspect(self.path, self.task_branch, clean=clean) == expected
                and not g.in_progress(self.path) and not g.unsafe_index_paths(self.path)
                and not g.ignored_paths(self.path), "TASK_CHECKOUT_CHANGED")
        return expected

    def write(self, name, content):
        require(isinstance(content, str) and len(content.encode()) <= 131072, "FILE_SIZE_LIMIT")
        path = self.path / name
        require(path.parent.resolve(strict=True) == path.parent, "UNSAFE_PARENT")
        if os.path.lexists(path):
            meta = path.lstat()
            require(stat.S_ISREG(meta.st_mode) and meta.st_nlink == 1, "UNSAFE_FILE")
        with tempfile.NamedTemporaryFile(dir=path.parent, mode="w", delete=False) as out:
            out.write(content)
            out.flush()
            os.fsync(out.fileno())
        os.replace(out.name, path)
        return {"written": name}

    def allowed(self, item):
        return (*self.order.files, *item.get("extra", []))

    def verify_scope(self, item, paths):
        require(all(p in self.allowed(item) for p in paths), "OUT_OF_SCOPE_OR_EMPTY")
        if isinstance(item.get("scope"), dict):
            from orchestrator.application.project_guard import check_scope

            check_scope(self, item)

    def snapshot(self, item):
        changes = self.git.working_changes(self.path)
        require(changes and all(not c.original_path
                and c.index_status in {" ", "?"} for c in changes), "OUT_OF_SCOPE_OR_EMPTY")
        self.verify_scope(item, [c.path for c in changes])
        entries = {c.path: WorkerCommitService._read_file(self.path, c.path) for c in changes}
        require(all(len(data) <= 131072 for _, data in entries.values()), "FILE_SIZE_LIMIT")
        return entries

    def test(self, path):
        cmd = _load(self.host.root / MEMORY / "verification.json", Verification)
        with tempfile.TemporaryFile() as output:
            result = run_command(verification_argv(path, cmd.argv), cwd=path, timeout=60,
                                 stdin=subprocess.DEVNULL, stdout=output, stderr=output,
                                 finish_group=True)
            output.seek(0)
            log = output.read(4096)
        return dict(exit_code=result.returncode, output=log.decode(errors="replace"))

    def commit(self, item):
        parent = self.guard(item)
        require(self.git.head(self.branch) == item.get("isolated_head", item["base"]),
                "STALE_EPIC")
        files = self.snapshot(item)
        verified = self.test(self.path)
        if verified["exit_code"] != 0:
            return dict(error="TEST_FAILED", **verified)
        require(self.snapshot(item) == files and self.guard(item) == parent, "FILES_CHANGED")
        with tempfile.TemporaryDirectory(dir=self.root) as tmp:
            tree = self.git.worker_tree(self.path, parent, files, Path(tmp)/"index")
        author = [self.git.run("config", "user."+k).strip() for k in ("name", "email")]
        require(all(v and "\n" not in v for v in author), "AUTHOR_UNKNOWN")
        timestamp = datetime.now(UTC).isoformat(timespec="seconds")
        item.update(parent=parent, tree=tree, phase="COMMITTING",
                    commit_intent=dict(author=author, timestamp=timestamp, key=item["key"],
                                       paths=sorted(files)),
                    test_digest=hashlib.sha256(verified["output"].encode()).hexdigest())
        item.pop("candidate", None)
        self.host.queue.save_work(item)
        return self.complete_commit(item)

    def complete_commit(self, item):
        """Under the repo lock, settle only the saved object, ref and index."""
        g = self.git
        parent, tree = item["parent"], item["tree"]
        intent = item.get("commit_intent")
        require(item["phase"] == "COMMITTING" and intent and intent["key"] == item["key"]
                and self.host.queue.work(item["task"]) == item
                and parent == (item.get("commit") or item["base"])
                and g.head(self.branch) == item.get("isolated_head", item["base"])
                and g.owner(self.branch) == self.order.project, "COMMIT_INTENT_CHANGED")
        candidate = item.get("candidate")
        head = g.head(self.task_branch)
        require(head == parent or candidate and head == candidate, "COMMIT_REF_CHANGED")
        self.guard(dict(item, commit=head))
        paths = intent["paths"]
        self.verify_scope(item, paths)
        require(paths and all(c.path in paths and not c.original_path
                for c in g.working_changes(self.path)), "FILES_CHANGED")
        files = {f: WorkerCommitService._read_file(self.path, f) for f in paths}
        with tempfile.TemporaryDirectory(dir=self.root) as tmp:
            actual = g.worker_tree(self.path, parent, files, Path(tmp)/"index")
        require(actual == tree, "FILES_CHANGED")
        previous = g.run("rev-parse", parent+"^{tree}").strip()
        index = g.run("write-tree", cwd=self.path, writing=True).strip()
        require(index == previous or head == candidate and index == tree, "INDEX_CHANGED")
        if not candidate:
            candidate = g.worker_commit_object(self.path, tree, parent,
                "Implement "+self.order.task, intent["key"], intent["author"], intent["timestamp"])
            item.update(candidate=candidate)
            self.host.queue.save_work(item)
        require(g.parents(candidate) == (parent,) and
                g.run("rev-parse", candidate+"^{tree}").strip() == tree and
                "herdr-worker-commit:"+intent["key"] in g.run(
                    "show", "-s", "--format=%B", candidate).splitlines(), "COMMIT_UNVERIFIED")
        if head == parent:
            g.worker_update_ref(self.path, self.task_branch, candidate, parent)
        if index != tree:
            g.worker_sync_index(self.path, candidate)
        self.guard(dict(item, commit=candidate), clean=True)
        item.update(commit=candidate, phase="COMMITTED")
        self.host.queue.save_work(item)
        return {"commit": candidate}
