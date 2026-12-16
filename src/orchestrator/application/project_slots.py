"""Internal calls only. Runtime observations come from the owning team."""

import json
from datetime import UTC, datetime
from uuid import UUID, uuid4

from orchestrator.application.worker_slots import SlotError
from orchestrator.config import V2Capacity
from orchestrator.domain.project_resources import Claim, Scope
from orchestrator.domain.project_slots import Slot


def require(ok, code="SLOT_STALE"):
    if not ok:
        raise SlotError(code)


class ProjectSlots:
    def __init__(self, queue, team):
        self.queue = queue
        self.team = team
        self.config = V2Capacity()

    def get(self, number):
        require(type(number) is int and 1 <= number <= self.config.workers, "INVALID_SLOT")
        row = self.queue.db.execute(
            """SELECT w.worker,w.session,w.revision,
            a.task,a.run,a.revision,a.session FROM workers w
            LEFT JOIN assignments a ON a.worker=w.worker AND a.released=0 WHERE w.slot=?""",
            (number,),
        ).fetchone()
        if not row:
            return None
        worker, session, revision, task, run, claimed, assigned = row
        require(run is None or (revision, session) == (claimed, assigned), "AMBIGUOUS_SLOT")
        return Slot(
            version=1,
            number=number,
            worker=UUID(worker),
            session=UUID(session),
            revision=revision,
            task=UUID(task) if task else None,
            run=UUID(run) if run else None,
        )

    def overview(self):
        with self.queue.transaction(read_only=True):
            return tuple(self.get(n) for n in range(1, self.config.workers + 1))

    def register(self, number, session):
        require(isinstance(session, UUID))
        with self.queue.transaction() as db:
            prior = self.get(number)
            if not prior:
                db.execute(
                    "INSERT INTO workers VALUES (?,?,?,0)", (number, str(uuid4()), str(session))
                )
            elif prior.session != session:
                require(prior.run is None, "BOUND_WORKER_REQUIRES_RECOVERY")
                db.execute(
                    "UPDATE workers SET session=?,revision=revision+1 WHERE slot=?",
                    (str(session), number),
                )
            return self.get(number)

    def blockers(self, scope, *, skip=None):
        require(isinstance(scope, Scope) and scope.claims, "SCOPE_REQUIRED")
        require(scope.project == getattr(self.team, "identity", scope.project), "FOREIGN_SCOPE")
        rows = self.queue.db.execute("""
            SELECT a.task,a.run,r.scope,r.ended FROM assignments a
            LEFT JOIN reservations r ON a.run=r.run WHERE a.released=0 ORDER BY a.rowid""")
        for task, run, raw, ended in rows:
            if run == skip:
                continue
            if raw is None:
                return dict(resource="project:*", owner=task)
            doc = json.loads(raw)
            require(doc["project"] == scope.project and doc["claims"] and not ended,
                    "RESERVATION_CHANGED")
            held = Scope(doc["project"], tuple(Claim(**row) for row in doc["claims"]))
            conflict = scope.conflict(held)
            if conflict:
                return dict(resource=conflict, owner=task)
        return None

    def reserve(self, slot, task, run, *, scope=None):
        require(isinstance(slot, Slot) and isinstance(task, UUID) and isinstance(run, UUID))
        with self.queue.transaction() as db:
            current = self.get(slot.number)
            require(current and (current.worker, current.session) == (slot.worker, slot.session))
            if current.run == run and current.task == task:
                require(current.revision in {slot.revision, slot.revision + 1})
                saved = db.execute("SELECT scope FROM reservations WHERE run=?",
                                   (str(run),)).fetchone()
                require((not saved and scope is None) or (
                    scope and saved and json.loads(saved[0]) == scope.fields()), "SCOPE_CHANGED")
                return current
            require(current == slot and current.run is None, "WORKER_OCCUPIED_OR_STALE")
            require(
                not db.execute(
                    "SELECT 1 FROM assignments WHERE run=? OR (task=? AND released=0)",
                    (str(run), str(task)),
                ).fetchone(),
                "DUPLICATE_ASSIGNMENT",
            )
            active = db.execute("SELECT COUNT(*) FROM assignments WHERE released=0").fetchone()[0]
            if scope is None:
                require(active < self.config.active_limit, "PILOT_LIMIT")
            else:
                require(not self.blockers(scope), "RESOURCE_BUSY")
                require(active < self.config.scoped_limit, "WORKER_LIMIT")
            require(self.team.available(current), "SESSION_NOT_IDLE")
            db.execute("UPDATE workers SET revision=revision+1 WHERE slot=?", (slot.number,))
            db.execute(
                """INSERT INTO assignments(run,task,worker,session,revision)
                VALUES (?,?,?,?,?)""",
                (str(run), str(task), str(slot.worker), str(slot.session), slot.revision + 1),
            )
            if scope is not None:
                db.execute("INSERT INTO reservations VALUES (?,?,?,NULL)",
                           (str(run), json.dumps(scope.fields(), sort_keys=True),
                            datetime.now(UTC).isoformat()))
            db.execute("DELETE FROM scheduling WHERE task=?", (str(task),))
            return self.get(slot.number)

    def release(self, binding):
        require(isinstance(binding, Slot) and binding.run is not None)
        with self.queue.transaction() as db:
            current = self.get(binding.number)
            if current != binding:
                # A retry may observe the same released revision, never a later occupant.
                require(
                    current
                    and current == binding.model_copy(update={"task": None, "run": None})
                    and db.execute(
                        """SELECT 1 FROM assignments WHERE run=? AND task=?
                            AND worker=? AND revision=? AND session=? AND released=1""",
                        (
                            str(binding.run),
                            str(binding.task),
                            str(binding.worker),
                            binding.revision,
                            str(binding.session),
                        ),
                    ).fetchone()
                )
                return current
            work = self.queue.work(binding.task)
            if work and work["run"] == str(binding.run):
                require(work["phase"] in {"APPROVED", "ANALYSIS_APPROVED"},
                        "RECONCILIATION_REQUIRED")
            require(self.team.confirm_inactive(binding), "INACTIVITY_UNVERIFIED")
            require(
                db.execute(
                    "UPDATE assignments SET released=1 WHERE run=? AND released=0",
                    (str(binding.run),),
                ).rowcount
                == 1
            )
            db.execute("UPDATE reservations SET ended=? WHERE run=? AND ended IS NULL",
                       (datetime.now(UTC).isoformat(), str(binding.run)))
            return self.get(binding.number)
