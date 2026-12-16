
"""An idle team belongs to a verified host, never to a user-provided role or pane."""

import json
from subprocess import TimeoutExpired
from typing import Annotated
from uuid import UUID

from pydantic import Field

from orchestrator.adapters import team_agent as transport
from orchestrator.adapters.herdr import HerdrError
from orchestrator.adapters.project_memory import MEMORY
from orchestrator.adapters.team_turn import COORDINATOR, WORKER
from orchestrator.application.assignment_authority import AssignmentAuthority
from orchestrator.application.git_guide import save
from orchestrator.application.project_slots import ProjectSlots
from orchestrator.application.project_start import DiscoveryError, discover, private
from orchestrator.application.worker_slots import SlotError
from orchestrator.domain.codex_execution import ExecutionPolicyError
from orchestrator.domain.policy import Role
from orchestrator.domain.worker_contracts import ID, Contract, ContractError, object_from_json

ROLES = ("Coordinator", "Worker-1", "Worker-2", "Worker-3")


class RuntimeBinding(Contract):
    project_id: UUID
    server: ID
    role: ID
    pane_id: ID
    terminal_id: ID
    workspace_id: ID
    tab_id: ID
    pid: Annotated[int, Field(gt=1)]
    stamp: Annotated[str, Field(pattern=r"^[a-f0-9-]{36}/[0-9]+$")]
    cwd: str
    profile: Annotated[str, Field(pattern=r"^[a-f0-9]{64}$")]
    session: UUID | None


class ProjectTeam:
    def __init__(self, host):
        self.host = host
        self.members = {}
        self.slots = ProjectSlots(host.queue, self)
        self.identity = str(host.project.registration.project_id)
        self.authority = AssignmentAuthority(self.identity)
        self.runtime = host.root / MEMORY / "runtime"
        try:
            self.policy = transport.profile(host.root)
        except (OSError, ValueError, ExecutionPolicyError):
            raise HerdrError("PRIVATE_CODEX_RUNTIME_REQUIRED") from None

    def close_member(self, name):
        channel, _, conn = self.members.pop(name)
        self.authority.disconnect(conn)
        channel.close()

    def close(self):
        for name in list(self.members):
            self.close_member(name)

    def available(self, slot):
        self.host.owner.check()
        member = self.members.get(ROLES[slot.number])
        if not member:
            return False
        channel, record, conn = member
        if not self.authority.idle(conn) or record["session"] != str(slot.session):
            return False
        transport.verify(self.host.herdr, self.policy, record, channel)
        return True

    def confirm_inactive(self, binding):
        if not self.available(binding):
            return False
        channel = self.members[ROLES[binding.number]][0]
        thread = channel.call("thread/read", {
            "threadId": str(binding.session), "includeTurns": True
        })["thread"]
        return (thread["id"] == str(binding.session) and thread["status"]["type"] == "idle"
                and all(turn["status"] in {"completed", "interrupted", "failed"}
                        for turn in thread["turns"]))

    def ensure(self, name):
        host = self.host
        workspace = host.panel["workspace_id"]
        private(self.runtime, directory=True)
        path = self.runtime / (name + ".json")
        record, options = None, {}
        if path.exists() or path.is_symlink():
            private(path)
            raw = path.read_text()
            record = object_from_json(raw)
            RuntimeBinding.model_validate_json(raw)
            transport.require(record["project_id"] == self.identity and record["role"] == name)
            if name in self.members:
                channel, current, _ = self.members[name]
                transport.require(current == record, "BINDING_CHANGED")
            observed = transport.stamp(record["pid"])
            if observed is not None:
                transport.require(observed == record["stamp"], "PROCESS_CHANGED")
                transport.require(name in self.members, "LIVE_AGENT_WITHOUT_TRANSPORT")
                transport.verify(host.herdr, self.policy, record, channel)
                return record
            if name in self.members:
                self.close_member(name)
        else:
            transport.require(name not in self.members, "REGISTRATION_MISSING")

        if record and record["session"] and (name == ROLES[0] or
                self.slots.get(ROLES.index(name))):
            options = {"resume": record}
        if name != ROLES[0]:
            slot = self.slots.get(ROLES.index(name))
            if slot and slot.run:
                work = host.queue.work(slot.task)
                transport.require(work and record and work["phase"] in {
                    "ANALYSIS_REPORTED", "ANALYSIS_APPROVED",
                    "COMMITTED", "REPORTED", "APPROVED", "CHANGES_REQUESTED",
                    "NEEDS_INPUT", "ANSWERED", "PAUSED", "RESUMING",
                    "CLAIMING", "CLAIMED", "DISPATCHING", "STARTING", "WORKING", "COMMITTING",
                } and work["worker"] == name and work["run"] == str(slot.run)
                    and work["session"] == record["session"] == str(slot.session)
                    and work["revision"] == slot.revision, "BOUND_WORKER_REQUIRES_RECOVERY")
                options = {"resume": record}

        def persist(value):
            value.update(project_id=self.identity, version=1)
            RuntimeBinding.model_validate_json(json.dumps(value))
            save(path, value)

        channel, record = transport.launch(
            host.herdr, workspace, name, host.root, self.policy, persist,
            COORDINATOR if name == ROLES[0] else WORKER, **options
        )
        try:
            for _, other, _ in self.members.values():
                transport.require(all(record[k] != other[k] for k in
                                      ("pid", "pane_id", "terminal_id", "session")))
            role = Role.COORDINATOR if name == ROLES[0] else Role.WORKER
            conn = self.authority.register(channel, record["session"], role)
            self.members[name] = channel, record, conn
        except BaseException:
            channel.close()
            raise
        return record

    def reconcile(self, stop):
        self.host.owner.check()
        if discover(self.host.project.directory) != self.host.project:
            raise DiscoveryError("PROJECT_CHANGED")
        from orchestrator.application.project_inventory import bindings

        _, problems = bindings(self)
        results = []
        for name in ROLES:
            if stop.is_set():
                break
            try:
                if name in problems:
                    raise HerdrError(problems[name])
                record = self.ensure(name)
                item = dict(role=name, status="Ready", pane=record["pane_id"],
                            session=record["session"])
                if name != ROLES[0]:
                    slot = self.slots.register(ROLES.index(name), UUID(record["session"]))
                    item.update(status="Assigned" if slot.run else "Idle",
                                slot=slot.model_dump(mode="json"))
                results.append(item)
            except (OSError, KeyError, TypeError, ValueError, IndexError, HerdrError,
                    TimeoutExpired, DiscoveryError, ContractError, SlotError) as exc:
                code = exc.code if isinstance(exc, HerdrError) else "AGENT_UNVERIFIED"
                results.append(dict(role=name, status="Attention", reason=code,
                                    next="Verifiera originalsession och privat runtimefil."))
        complete = len(results) == 4 and all(r["status"] != "Attention" for r in results)
        return dict(status="TEAM_READY" if complete else "TEAM_PARTIAL",
                    server=self.host.panel["session"], workspace=self.host.panel["workspace_id"],
                    coordinator_panel=self.host.panel["pane_id"], agents=results)
