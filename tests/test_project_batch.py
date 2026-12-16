import multiprocessing
import time
from threading import Barrier
from uuid import uuid4

import pytest
from test_conversation import host, planning, repo, team  # noqa: F401
from test_plan_cards import scenario  # noqa: F401
from test_plan_execution import program  # noqa: F401
from test_project_slots import Probe
from test_project_start import git

from orchestrator.application import project_batch as batch
from orchestrator.application.project_delivery import respond
from orchestrator.application.project_host import database
from orchestrator.application.project_order import OrderError
from orchestrator.application.project_slots import ProjectSlots
from orchestrator.application.worker_slots import SlotError
from orchestrator.domain.project_resources import Claim, Scope
from orchestrator.persistence.project_queue import ProjectQueue


def attempt(path, project, gate, output, worker, task, shared):
    with ProjectQueue(path, "one") as db:
        slots = ProjectSlots(db, Probe())
        prior = slots.get(worker)
        run = uuid4()
        names = ("dir" if shared else str(task), f"extra{worker}")
        scope = Scope(project, tuple(Claim("path", name, True) for name in names))
        gate.wait(timeout=10)
        try:
            slots.reserve(prior, task, run, scope=scope)
            output.put("reserved")
        except SlotError as exc:
            output.put(str(exc))


@pytest.mark.parametrize("collision", ["resource", "task", "worker", "none"])
def test_competing_processes_atomic_scope_after_reopen(tmp_path, collision):
    ctx = multiprocessing.get_context("spawn")
    gate, output = ctx.Barrier(3), ctx.Queue()
    path = tmp_path / "queue"
    with ProjectQueue(path, "one") as db:
        slots = ProjectSlots(db, Probe())
        for n in range(1, 4):
            slots.register(n, uuid4())
    project, task = str(uuid4()), uuid4()
    procs = [ctx.Process(target=attempt, args=(
        path, project, gate, output, 1 if collision == "worker" else n,
        task if collision == "task" else uuid4(), collision == "resource"))
        for n in range(1, 4)]
    for p in procs:
        p.start()
    for p in procs:
        p.join(30)
        assert p.exitcode == 0
    size = 3 if collision == "none" else 1
    assert [output.get(timeout=1) for _ in procs].count("reserved") == size
    with ProjectQueue(path, "one") as db:
        rows = db.db.execute("""SELECT a.task,a.worker,r.scope FROM assignments a
            JOIN reservations r ON a.run=r.run WHERE a.released=0""").fetchall()
        assert len(rows) == len({row[0] for row in rows}) == len({row[1] for row in rows}) == size
        assert all("extra" in row[2] for row in rows)
        assert db.db.execute("SELECT COUNT(*) FROM reservations").fetchone() == (size,)


@pytest.fixture
def prepared(program, monkeypatch):  # noqa: F811
    h, board, draft, remote = program
    (h.root/"kept.py").write_text("unchanged = True\n")
    git(h.root, "add", "kept.py")
    git(h.root, "commit", "-m", "Seed a file outside reservations")
    remote.target = git(h.root, "rev-parse", "HEAD").stdout.strip()
    for i, t in enumerate(draft["tasks"]):
        t.update(kind="code", files=["abc"[i%3]+".py"], depends_on=[],
                 exclusive=False, resources=[])
    draft["tasks"][0]["resources"] = [dict(kind="path", name=name, access="extend",
                                          destination="") for name in ("extra.py", "b.py")]
    monkeypatch.setattr("orchestrator.application.plan_execution.execute", lambda *a: None)
    monkeypatch.setattr(batch, "repository", lambda _: "org/test")
    monkeypatch.setattr(batch, "PullRequest", lambda *_: remote)
    proposal = respond(h, "planera fyra uppdrag")
    ordered = respond(h, "kör planen "+proposal["revision"])
    return h, board, h.queue.current_plan(), ordered["cards"]


def test_three_simultaneous_turns_and_wait_reason(prepared, monkeypatch):
    h, _, plan, cards = prepared
    jobs = batch.prepare_batch(h, plan, cards, plan["sha"])
    assert len(jobs) == 3
    assert h.queue.waiting(plan["revision"]) == {
        cards["D"]["remote"]: dict(reason="conflict", resource="path:a.py",
                                   owner=cards["A"]["remote"])}
    bounds = {}
    gate = Barrier(3)

    def act(member, prompt, bind, invoke):
        co, item, _ = next(j for j in jobs if h.team.members[j[1]["worker"]] is member)
        turn = str(uuid4())
        bind(turn)
        invoke(turn, "working", {"correlation": item["correlation"]})
        start = time.monotonic()
        gate.wait(timeout=5)
        invoke(turn, "write_file", dict(path=co.order.files[0], content="x = 1\n"))
        invoke(turn, "request_commit", {"key": item["key"]})
        bounds[item["worker"]] = (start, time.monotonic())

    monkeypatch.setattr(batch, "run_turn", act)
    batch.run_batch(h, jobs)
    assert len(bounds) == 3
    assert max(a for a, _ in bounds.values()) < min(b for _, b in bounds.values())
    assert all(item["phase"] == "COMMITTED" for _, item, _ in jobs)
    with database(h.project) as reopened:
        assert reopened.waiting(plan["revision"]) == h.queue.waiting(plan["revision"])
        assert all(slot.run for slot in ProjectSlots(reopened, Probe()).overview())


def test_changed_owner_after_reservation_stops_all_turns(prepared, monkeypatch):
    h, board, plan, cards = prepared
    jobs = batch.prepare_batch(h, plan, cards, plan["sha"])
    board.tasks[1]["responsibleUserId"] = str(uuid4())
    monkeypatch.setattr(batch, "run_turn", lambda *a: pytest.fail("unexpected start"))
    with pytest.raises(OrderError, match="TASK_NOT_OWNED"):
        batch.run_batch(h, jobs)
    with database(h.project) as db:
        slots = ProjectSlots(db, Probe())
        assert all(db.work(s.task)["phase"] == "CLAIMED" for s in slots.overview())
        with pytest.raises(SlotError, match="RECONCILIATION_REQUIRED"):
            slots.release(slots.get(1))


def test_rollback_all_resources_and_reject_other_project(tmp_path):
    with ProjectQueue(tmp_path/"db", "one") as db:
        slots = ProjectSlots(db, Probe())
        idle = slots.register(1, uuid4())
        project = str(uuid4())
        slots.team.identity = project
        area = Scope(project, (Claim("schema", "db", True),))
        with pytest.raises(RuntimeError, match="crash"):
            with db.transaction():
                slots.reserve(idle, uuid4(), uuid4(), scope=area)
                raise RuntimeError("crash")
        assert slots.get(1) == idle
        assert not db.db.execute("SELECT 1 FROM reservations").fetchone()
        with pytest.raises(SlotError, match="FOREIGN_SCOPE"):
            slots.reserve(idle, uuid4(), uuid4(), scope=Scope(str(uuid4()), area.claims))
