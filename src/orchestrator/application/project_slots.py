"""Internal calls only. Runtime observations come from the owning team."""

from uuid import UUID, uuid4

from orchestrator.application.worker_slots import SlotError
from orchestrator.config import V2Capacity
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

    def reserve(self, slot, task, run):
        require(isinstance(slot, Slot) and isinstance(task, UUID) and isinstance(run, UUID))
        with self.queue.transaction() as db:
            current = self.get(slot.number)
            require(current and (current.worker, current.session) == (slot.worker, slot.session))
            if current.run == run and current.task == task:
                require(current.revision in {slot.revision, slot.revision + 1})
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
            require(active < self.config.active_limit, "PILOT_LIMIT")
            require(self.team.available(current), "SESSION_NOT_IDLE")
            db.execute("UPDATE workers SET revision=revision+1 WHERE slot=?", (slot.number,))
            db.execute(
                """INSERT INTO assignments(run,task,worker,session,revision)
                VALUES (?,?,?,?,?)""",
                (str(run), str(task), str(slot.worker), str(slot.session), slot.revision + 1),
            )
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
            require(self.team.confirm_inactive(binding), "INACTIVITY_UNVERIFIED")
            require(
                db.execute(
                    "UPDATE assignments SET released=1 WHERE run=? AND released=0",
                    (str(binding.run),),
                ).rowcount
                == 1
            )
            return self.get(binding.number)
