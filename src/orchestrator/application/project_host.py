"""Foreground single-owner V2 service and idempotent project observations."""

import hashlib
import json
import os
import signal
from contextlib import contextmanager
from dataclasses import asdict
from pathlib import Path
from threading import Event

from orchestrator.adapters.herdr import HerdrAdapter
from orchestrator.adapters.project_memory import MEMORY, ensure_untracked
from orchestrator.application.project_start import DiscoveryError, discover
from orchestrator.application.registration import _validate_tree
from orchestrator.persistence.project_queue import ProjectQueue
from orchestrator.persistence.store import StoreError
from orchestrator.process_lock import Level, process_lock


def database(project):
    record = project.registration
    if not record or discover(project.directory) != project:
        raise DiscoveryError("PROJECT_CHANGED")
    memory = Path(record.repository.root) / MEMORY
    _validate_tree(memory)
    ensure_untracked(memory.parent, record.target_branch)
    signature = hashlib.sha256(record.model_dump_json().encode()).hexdigest()
    return ProjectQueue(memory / "state.sqlite3", signature)


@contextmanager
def stopping():
    stop = Event()
    previous = {}
    try:
        for sig in (signal.SIGINT, signal.SIGTERM, signal.SIGHUP):
            previous[sig] = signal.signal(sig, lambda *_: stop.set())
        yield stop
    finally:
        for sig, handler in previous.items():
            signal.signal(sig, handler)


class ProjectHost:
    def __init__(self, project, panel):
        self.project = project
        self.panel = panel
        self.herdr = HerdrAdapter(panel["session"])
        self.root = Path(project.repository.root)
        self.lock = Path(project.repository.common) / "herdr-host.lock"

    @contextmanager
    def owned(self):
        with process_lock(self.lock, Level.RECOVERY, busy=DiscoveryError("HOST_ACTIVE"),
                          unavailable=DiscoveryError("HOST_LOCK_UNAVAILABLE")) as owner:
            with database(self.project) as queue:
                self.queue, self.owner = queue, owner
                yield self

    def observe(self):
        if discover(self.project.directory) != self.project:
            raise DiscoveryError("PROJECT_CHANGED")
        record = self.project.registration
        git = ensure_untracked(self.root, record.target_branch)
        sha = git.head(record.target_branch)
        if not sha:
            raise DiscoveryError("TARGET_BRANCH_MISSING")
        return json.dumps(dict(project_id=str(record.project_id), target=record.target_branch,
                               head=sha, panel=self.panel), sort_keys=True)

    def dispatch(self, event):
        # A read has no external effect. Unknown writes must have their own reconciler.
        if event.kind == "observe" and event.phase in {"pending", "running"}:
            return self.observe()
        raise StoreError("EVENT_RECONCILIATION_REQUIRED")

    def step(self, stop):
        self.owner.check()
        if stop.is_set() or not (event := self.queue.next_event()):
            return None
        if event.phase != "recorded":
            if stop.is_set():
                return None
            event = self.queue.transition(event, self.dispatch(event))
        if stop.is_set():
            return None
        return self.queue.transition(event)

    def run(self, stop, emit):
        with self.owned():
            emit(dict(status="HOST_READY", project_id=str(self.project.registration.project_id),
                      pid=os.getpid(), panel=self.panel))
            while not stop.is_set():
                event = self.step(stop)
                if event:
                    emit(asdict(event))
                else:
                    stop.wait(0.2)
            emit(dict(status="HOST_STOPPED"))


def execute(project, panel, key):
    def emit(message):
        print(json.dumps(message), flush=True)

    if key is not None:
        with database(project) as queue:
            emit(asdict(queue.enqueue(key, "observe")))
    else:
        with stopping() as stop:
            ProjectHost(project, panel).run(stop, emit)
    return 0
