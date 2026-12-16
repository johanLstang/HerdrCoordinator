"""Private V2 project database. Never migrate or adopt a V1 database."""

import json
import os
from dataclasses import dataclass
from datetime import UTC, datetime
from uuid import UUID, uuid4

from orchestrator.persistence.store import StateStore, StoreError

APPLICATION = 0x48435632


@dataclass(frozen=True)
class Event:
    key: str
    operation: str
    kind: str
    phase: str
    result: str | None


class ProjectQueue(StateStore):
    def __init__(self, path, identity):
        self.identity = identity
        try:
            fd = os.open(path, os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
        except FileExistsError:
            pass
        else:
            os.close(fd)
        super().__init__(path)

    def initialize(self):
        self.db.execute("PRAGMA trusted_schema = OFF")
        self.db.execute("PRAGMA synchronous = FULL")
        with self.transaction() as db:
            app = db.execute("PRAGMA application_id").fetchone()[0]
            version = db.execute("PRAGMA user_version").fetchone()[0]
            empty = not db.execute("SELECT 1 FROM sqlite_master").fetchone()
            if (app, version) == (0, 0) and empty:
                db.execute("CREATE TABLE registration (identity TEXT NOT NULL)")
                db.execute("INSERT INTO registration VALUES (?)", (self.identity,))
                db.execute("""CREATE TABLE events (
                    seq INTEGER PRIMARY KEY,
                    key TEXT UNIQUE NOT NULL, operation TEXT UNIQUE NOT NULL,
                    kind TEXT NOT NULL, phase TEXT NOT NULL,
                    result TEXT,
                    CHECK ((phase IN ('pending','running') AND result IS NULL)
                        OR (phase IN ('recorded','acked') AND result IS NOT NULL))
                )""")
                db.execute("""CREATE INDEX outstanding ON events(seq) WHERE phase != 'acked'""")
                db.execute(f"PRAGMA application_id = {APPLICATION}")
                db.execute("PRAGMA user_version = 1")
            elif app != APPLICATION or version not in {1, 2, 3, 4, 5, 6, 7, 8}:
                raise StoreError("UNKNOWN_PROJECT_DATABASE")
            if db.execute("SELECT identity FROM registration").fetchall() != [(self.identity,)]:
                raise StoreError("PROJECT_DATABASE_MISMATCH")
            db.execute("SELECT key,operation,kind,phase,result FROM events LIMIT 0")

            if version < 2:
                db.execute("""CREATE TABLE workers (
                    slot INTEGER PRIMARY KEY CHECK(slot BETWEEN 1 AND 3),
                    worker TEXT UNIQUE NOT NULL, session TEXT UNIQUE NOT NULL,
                    revision INTEGER NOT NULL CHECK(revision >= 0)
                )""")
                db.execute("""CREATE TABLE assignments (
                    run TEXT PRIMARY KEY NOT NULL, task TEXT NOT NULL,
                    worker TEXT NOT NULL REFERENCES workers(worker),
                    session TEXT NOT NULL, revision INTEGER NOT NULL CHECK(revision > 0),
                    released INTEGER NOT NULL DEFAULT 0 CHECK(released IN (0,1)),
                    UNIQUE(worker, revision)
                )""")
                for column in ("worker", "task"):
                    db.execute(f"""CREATE UNIQUE INDEX owner_{column} ON assignments({column})
                        WHERE released=0""")
                db.execute("PRAGMA user_version = 2")
            db.execute("SELECT slot,worker,session,revision FROM workers LIMIT 0")
            db.execute("SELECT task,worker,session,revision,released,run FROM assignments LIMIT 0")
            if not {"owner_task", "owner_worker"} <= {
                row[1] for row in db.execute("PRAGMA index_list(assignments)") if row[2] and row[4]
            }:
                raise StoreError("ASSIGNMENT_INDEX_MISSING")

            if version < 3:
                db.execute("""CREATE TABLE work (
                    task TEXT PRIMARY KEY NOT NULL, run TEXT NOT NULL UNIQUE
                    REFERENCES assignments(run), state TEXT NOT NULL
                )""")
                db.execute("PRAGMA user_version=3")
            db.execute("SELECT task,run,state FROM work LIMIT 0")

            if version < 4:
                db.execute("""CREATE TABLE reports (
                    id TEXT PRIMARY KEY NOT NULL, run TEXT NOT NULL REFERENCES work(run),
                    digest TEXT NOT NULL, payload TEXT NOT NULL
                )""")
                db.execute("PRAGMA user_version=4")
            db.execute("SELECT id,run,digest,payload FROM reports LIMIT 0")

            if version < 5:
                db.execute("""CREATE TABLE plans (
                    number INTEGER PRIMARY KEY, revision TEXT NOT NULL UNIQUE,
                    document TEXT NOT NULL, decision TEXT
                )""")
                db.execute("PRAGMA user_version=5")
            db.execute("SELECT number,revision,document,decision FROM plans LIMIT 0")

            if version < 6:
                db.execute("""CREATE TABLE plan_cards (
                    revision TEXT NOT NULL REFERENCES plans(revision),
                    item TEXT NOT NULL, operation TEXT NOT NULL UNIQUE,
                    fingerprint TEXT NOT NULL, remote TEXT UNIQUE, version INTEGER,
                    PRIMARY KEY(revision,item)
                )""")
                db.execute("PRAGMA user_version=6")
            db.execute("SELECT revision,item,operation,fingerprint,remote,version "
                       "FROM plan_cards LIMIT 0")

            if version < 7:
                db.execute("""CREATE TABLE reservations(
                    run TEXT PRIMARY KEY NOT NULL REFERENCES assignments(run),
                    scope TEXT NOT NULL, started TEXT NOT NULL, ended TEXT
                )""")
                db.execute("""CREATE TABLE scheduling(
                    revision TEXT NOT NULL REFERENCES plans(revision),
                    task TEXT NOT NULL, reason TEXT NOT NULL,
                    PRIMARY KEY(revision,task)
                )""")
                db.execute("PRAGMA user_version=7")
            db.execute("SELECT run,scope,started,ended FROM reservations LIMIT 0")
            db.execute("SELECT revision,task,reason FROM scheduling LIMIT 0")

            if version < 8:
                db.execute("""CREATE TABLE decisions(
                    seq INTEGER PRIMARY KEY, revision TEXT NOT NULL, kind TEXT NOT NULL,
                    actor TEXT NOT NULL, utc TEXT NOT NULL, task TEXT, details TEXT NOT NULL
                )""")
                db.execute("PRAGMA user_version=8")
            db.execute("SELECT seq,revision,kind,actor,utc,task,details FROM decisions LIMIT 0")

    def decide(self, revision, kind, actor, details, task=None):
        with self.transaction() as db:
            db.execute("""INSERT INTO decisions(revision,kind,actor,utc,task,details)
                VALUES (?,?,?,?,?,?)""", (revision, kind, actor, datetime.now(UTC).isoformat(),
                                           task, json.dumps(details, sort_keys=True)))

    def schedule(self, revision):
        row = self.db.execute("""SELECT details FROM decisions WHERE revision=?
            AND kind='REORDER' ORDER BY seq DESC LIMIT 1""", (revision,)).fetchone()
        return json.loads(row[0]) if row else dict(generation=0, order=[])

    def history(self):
        return [dict(seq=seq, revision=rev, kind=kind, actor=actor, utc=utc, task=task,
                     details=json.loads(data)) for seq, rev, kind, actor, utc, task, data
                in self.db.execute("SELECT * FROM decisions ORDER BY seq")]

    def waiting(self, revision):
        return {key: json.loads(reason) for key, reason in self.db.execute(
            "SELECT task,reason FROM scheduling WHERE revision=?", (revision,))}

    def defer(self, revision, task, reason):
        with self.transaction() as db:
            db.execute("""INSERT INTO scheduling VALUES (?,?,?)
                ON CONFLICT(revision,task) DO UPDATE SET reason=excluded.reason""",
                       (revision, task, json.dumps(reason, sort_keys=True)))

    def cards(self, revision):
        return {k: dict(operation=op, fingerprint=f, remote=r, version=v)
                for k, op, f, r, v in self.db.execute(
                    "SELECT item,operation,fingerprint,remote,version "
                    "FROM plan_cards WHERE revision=?", (revision,))}

    def current_plan(self):
        row = self.db.execute("""SELECT number,revision,document,decision FROM plans
            ORDER BY number DESC LIMIT 1""").fetchone()
        if row:
            return dict(number=row[0], revision=row[1], **json.loads(row[2]),
                        decision=json.loads(row[3]) if row[3] else None)

    def work(self, task):
        row = self.db.execute("SELECT state FROM work WHERE task=?", (str(task),)).fetchone()
        return json.loads(row[0]) if row else None

    def save_work(self, item, *, create=False):
        with self.transaction() as db:
            task, run = item["task"], item["run"]
            previous = self.work(task) or {}
            if item.get("planned") and isinstance(item.get("scope"), dict):
                self._record_change(previous, item)
            item["updated_at"] = datetime.now(UTC).isoformat()
            raw = json.dumps(item, sort_keys=True)
            if create:
                db.execute("INSERT INTO work(task,run,state) VALUES (?,?,?)", (task, run, raw))
            elif db.execute("UPDATE work SET state=? WHERE task=? AND run=?",
                            (raw, task, run)).rowcount != 1:
                raise StoreError("WORK_MISSING")

    def _record_change(self, old, work):
        phase = work["phase"]
        question = (work.get("questions") or [{}])[-1]
        previous = (old.get("questions") or [{}])[-1]
        if old.get("phase") == phase:
            if "reply" in question and "reply" not in previous:
                phase = "ANSWER_SENT_INTENT"
            elif old["scope"] != work["scope"]:
                phase = "EXTENDED"
            else:
                return
        actor = work["worker"] if phase in {"WORKING", "NEEDS_INPUT", "REPORTED"} else "host"
        if phase in {"RESUMING", "ANSWER_SENT_INTENT"} or (
                phase == "PAUSED" and not work.get("interrupted")):
            actor = self.current_plan()["decision"]["user"]
        if phase in {"APPROVED", "CHANGES_REQUESTED"}:
            actor = "Coordinator"
        self.decide(work["planned"]["revision"], phase, actor,
                    dict(run=work["run"], worker=work["worker"], resources=work["scope"]["claims"],
                         question=question.get("id"), event=question.get("reply", {}).get("event"),
                         commit=work.get("commit"), merge=work.get("merge")), task=work["task"])

    def get(self, key):
        row = self.db.execute(
            "SELECT key,operation,kind,phase,result FROM events WHERE key=?", (str(key),)
        ).fetchone()
        return Event(*row) if row else None

    def enqueue(self, key: UUID, kind: str):
        if not isinstance(key, UUID) or kind not in {"observe", "team", "review"}:
            raise StoreError("UNKNOWN_EVENT")
        with self.transaction() as db:
            db.execute("""INSERT INTO events(key,operation,kind,phase) VALUES (?,?,?,'pending')
                ON CONFLICT(key) DO NOTHING""", (str(key), str(uuid4()), kind))
            event = self.get(key)
            if event.kind != kind:
                raise StoreError("EVENT_KEY_CONFLICT")
            return event

    def next_event(self):
        with self.transaction() as db:
            row = db.execute(
                "SELECT key FROM events WHERE phase != 'acked' ORDER BY seq LIMIT 1"
            ).fetchone()
            if not row:
                return None
            event = self.get(row[0])
            if event.phase == "pending":
                db.execute("UPDATE events SET phase='running' WHERE key=?", row)
            return event

    def transition(self, event, result=None):
        expected, target = ("running", "recorded") if result is not None else ("recorded", "acked")
        with self.transaction() as db:
            changed = db.execute("""UPDATE events SET phase=?,result=COALESCE(?,result)
                WHERE key=? AND operation=? AND phase=?""",
                (target, result, event.key, event.operation, expected))
            if changed.rowcount != 1:
                raise StoreError("STALE_EVENT")
            return self.get(event.key)
