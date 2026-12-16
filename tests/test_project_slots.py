from concurrent.futures import ThreadPoolExecutor
from threading import Barrier, Event
from uuid import uuid4

import pytest
from pydantic import ValidationError
from test_project_start import repo  # noqa: F401
from test_project_team import host, team  # noqa: F401
from test_startup import configuration  # noqa: F401

from orchestrator.application.project_slots import ProjectSlots
from orchestrator.application.worker_slots import SlotError
from orchestrator.config import ConfigurationError, V2Capacity, load_settings
from orchestrator.persistence.project_queue import ProjectQueue
from orchestrator.persistence.store import StoreError


class Probe:
    idle = True

    def available(self, slot):
        return self.idle

    def confirm_inactive(self, binding):
        return self.idle


def test_separate_profiles(configuration):  # noqa: F811
    assert V2Capacity().workers == 3 and V2Capacity().active_limit == 1
    for changes in (dict(version=1), dict(workers=4), dict(workers=2), dict(active_limit=2)):
        with pytest.raises(ValidationError):
            V2Capacity(**changes)
    assert load_settings(configuration).max_workers == 2
    configuration.write_text(configuration.read_text().replace("workers = 2", "workers = 3"))
    with pytest.raises(ConfigurationError):
        load_settings(configuration)


def test_persistent_empty_slots_and_no_fourth(tmp_path):
    with ProjectQueue(tmp_path/"db", "one") as db:
        slots = ProjectSlots(db, Probe())
        for n in range(1, 4):
            assert slots.register(n, uuid4()).run is None
        assert db.db.execute("SELECT COUNT(*) FROM assignments").fetchone() == (0,)
        initial = slots.overview()
        for bad in (0, 4, True, 2.0):
            with pytest.raises(SlotError):
                slots.register(bad, uuid4())
        with pytest.raises(StoreError):
            slots.register(2, initial[0].session)
    with ProjectQueue(tmp_path/"db", "one") as db:
        slots = ProjectSlots(db, Probe())
        assert initial == slots.overview()
        replaced = slots.register(1, uuid4())
        assert replaced.worker == initial[0].worker and replaced.revision == 1
        with pytest.raises(SlotError):
            slots.reserve(initial[0], uuid4(), uuid4())


@pytest.mark.parametrize("collision", ["same_worker", "same_task", "limit"])
def test_racing_reservations(tmp_path, collision):
    path = tmp_path / "queue"
    with ProjectQueue(path, "one") as db:
        slots = ProjectSlots(db, Probe())
        workers = [slots.register(n, uuid4()) for n in (1, 2, 3)]
    gate = Barrier(3)
    task = uuid4()

    def attempt(index):
        with ProjectQueue(path, "one") as queue:
            service = ProjectSlots(queue, Probe())
            chosen = workers[0 if collision == "same_worker" else index]
            gate.wait(timeout=5)
            try:
                return service.reserve(chosen, task if collision == "same_task" else uuid4(),
                                       uuid4())
            except SlotError as exc:
                return str(exc)

    with ThreadPoolExecutor(3) as pool:
        results = list(pool.map(attempt, range(3)))
    reason = {"same_worker": "WORKER_OCCUPIED_OR_STALE", "same_task": "DUPLICATE_ASSIGNMENT",
              "limit": "PILOT_LIMIT"}[collision]
    assert results.count(reason) == 2
    with ProjectQueue(path, "one") as db:
        active = [s for s in ProjectSlots(db, Probe()).overview() if s.run]
        assert len(active) == 1 and active[0] in results


def test_release_needs_verified_idle_and_current_revision(tmp_path):
    probe = Probe()
    with ProjectQueue(tmp_path/"db", "one") as db:
        slots = ProjectSlots(db, probe)
        idle = slots.register(3, uuid4())
        first = slots.reserve(idle, uuid4(), uuid4())
        assert slots.reserve(idle, first.task, first.run) == first
        with pytest.raises(SlotError):
            slots.register(3, uuid4())
    with ProjectQueue(tmp_path/"db", "one") as db:
        slots = ProjectSlots(db, probe)
        probe.idle = False
        with pytest.raises(SlotError, match="INACTIVITY"):
            slots.release(first)
        assert slots.get(3) == first
        probe.idle = True
        free = slots.release(first)
        assert free.run is None and slots.release(first) == free
        second = slots.reserve(free, uuid4(), uuid4())
        with pytest.raises(SlotError):
            slots.release(first)
        assert slots.get(3) == second


def test_reconcile_cannot_replace_worker_with_live_reservation(team):  # noqa: F811
    instance, launched, live = team
    instance.reconcile(Event())
    slots = instance.slots
    binding = slots.reserve(slots.get(1), uuid4(), uuid4())
    result = instance.reconcile(Event())
    assert result["agents"][1]["status"] == "Assigned"
    del live[12]
    result = instance.reconcile(Event())
    assert result["agents"][1]["reason"] == "BOUND_WORKER_REQUIRES_RECOVERY"
    assert slots.get(1) == binding and len(launched) == 4


def test_queue_upgrade_preserves_unfinished_event(tmp_path):
    with ProjectQueue(tmp_path/"db", "one") as db:
        event = db.enqueue(uuid4(), "observe")
        with db.transaction() as con:
            con.execute("DROP TABLE decisions")
            con.execute("DROP TABLE reservations")
            con.execute("DROP TABLE scheduling")
            con.execute("DROP TABLE plan_cards")
            con.execute("DROP TABLE plans")
            con.execute("DROP TABLE reports")
            con.execute("DROP TABLE work")
            con.execute("DROP TABLE assignments")
            con.execute("DROP TABLE workers")
            con.execute("PRAGMA user_version=1")
    with ProjectQueue(tmp_path/"db", "one") as db:
        assert db.db.execute("PRAGMA user_version").fetchone() == (8,)
        assert db.next_event() == event
        assert ProjectSlots(db, Probe()).overview() == (None, None, None)
