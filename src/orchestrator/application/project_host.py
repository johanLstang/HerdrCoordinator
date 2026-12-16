"""Foreground single-owner V2 service and idempotent project observations."""

import hashlib
import json
import os
import select
import signal
import sys
import time
from contextlib import contextmanager
from dataclasses import asdict
from pathlib import Path
from threading import Event
from uuid import uuid4

from orchestrator.adapters.herdr import HerdrAdapter
from orchestrator.adapters.project_memory import MEMORY, ensure_untracked
from orchestrator.application.project_delivery import Delivery, respond
from orchestrator.application.project_review import review
from orchestrator.application.project_start import DiscoveryError, discover
from orchestrator.application.project_team import ProjectTeam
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
        self.team = None
        self.observed = {}
        self.emit = None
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
        if event.kind == "review" and self.team:
            return json.dumps(review(self, event, Delivery(self).correct))
        if event.kind == "team":
            if self.team is None:
                return json.dumps({"status": "HOST_ONLY"})
            return json.dumps(self.team.reconcile(self.stop))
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

    def poll_operator(self):
        # A broken terminal must not strand transports waiting for a tool reply.
        try:
            self._read_during_work()
        except (OSError, ValueError):
            self.stop.set()

    def _read_during_work(self):
        from orchestrator.application.conversation import is_overview

        if not self.emit or not sys.stdin.isatty() or not select.select([sys.stdin], [], [], 0)[0]:
            return
        line = sys.stdin.readline()
        if not line:
            self.stop.set()
        elif is_overview(line.strip()) or line.casefold().startswith("pausa "):
            self.emit(respond(self, line.strip()))
        else:
            self.emit(dict(status="BUSY", message="Använd status eller pausa under arbete."))

    def run(self, stop, emit, *, team=False):
        with self.owned():
            self.stop = stop
            self.emit = emit
            try:
                if team:
                    from orchestrator.application.project_control import export

                    self.team = ProjectTeam(self)
                    export(self)
                    from orchestrator.application.project_inventory import audit

                    emit(self.team.reconcile(stop))
                    emit(audit(self))
                    emit({"inventering": "stäm av"})
                    emit({"samtal": "status, planera <mål>, ändra <krav>, kör planen <revision>"})
                    emit({"frågor": "status, svara <fråge-ID> <svar>"})
                    emit({"beställ": "kör <epic-ID> <task-ID> <version> <bas-SHA> <filer...>",
                          "leverans": "leverera <task-ID> <GitHub-ägare/repo>",
                          "rapport": "granska <task-ID> [kriterium återkoppling]"})
                emit(dict(status="HOST_READY", project_id=str(self.project.registration.project_id),
                          pid=os.getpid(), panel=self.panel))
                while not stop.is_set():
                    if (team and sys.stdin.isatty() and select.select([sys.stdin], [], [], 0)[0]):
                        line = sys.stdin.readline()
                        if not line:
                            stop.set()
                            break
                        result = respond(self, line.rstrip("\r\n") if line.casefold().startswith(
                            "svara ") else line.strip())
                        emit(result)
                        if line.casefold().startswith(("svara ", "kör ", "pausa ", "återuppta ",
                                                        "omplanera ")):
                            export(self)
                    try:
                        event = self.step(stop)
                    except Exception as exc:
                        # Keep the durable entry unacknowledged, never loop a failed effect.
                        emit(dict(status="RECONCILIATION_REQUIRED", error=type(exc).__name__))
                        return False
                    if event:
                        emit(asdict(event))
                    else:
                        stop.wait(0.2)
            finally:
                if self.team:
                    self.team.close()
            emit(dict(status="HOST_STOPPED"))


def reconnect(project):
    with database(project) as queue:
        event = queue.enqueue(uuid4(), "team")
        deadline = time.monotonic() + 90
        while time.monotonic() < deadline:
            reply = queue.get(event.key)
            if reply.phase == "acked":
                return json.loads(reply.result)
            time.sleep(.2)
        raise DiscoveryError("HOST_NOT_RESPONDING")


def execute(project, panel, key, *, team=False):
    def emit(message):
        print(json.dumps(message, ensure_ascii=False), flush=True)

    if key is not None:
        with database(project) as queue:
            emit(asdict(queue.enqueue(key, "observe")))
    else:
        with stopping() as stop:
            try:
                if ProjectHost(project, panel).run(stop, emit, team=team) is False:
                    return 2
            except DiscoveryError as exc:
                if not team or str(exc) != "HOST_ACTIVE":
                    raise
                report = reconnect(project)
                emit(report)
                return 0 if report["status"] == "TEAM_READY" else 1
    return 0
