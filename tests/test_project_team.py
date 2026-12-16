import json
from threading import Event
from uuid import uuid4

import pytest
from test_project_start import repo  # noqa: F401
from test_registration import Board, enroll

from orchestrator.adapters import team_agent as transport
from orchestrator.adapters.herdr import HerdrError
from orchestrator.application.assignment_authority import AccessDenied
from orchestrator.application.project_host import ProjectHost
from orchestrator.application.project_team import ROLES, ProjectTeam


class Channel:
    closed = False

    def close(self):
        self.closed = True


@pytest.fixture
def host(repo, monkeypatch):  # noqa: F811
    project = enroll(repo, Board())
    monkeypatch.setenv("HERDR_ENV", "1")
    panel = dict(session="test", workspace_id="w1", pane_id="w1:p1")
    with ProjectHost(project, panel).owned() as owner:
        yield owner


@pytest.fixture
def team(host, monkeypatch):
    launched = []
    live = {}
    monkeypatch.setattr(transport, "profile", lambda root: object())
    monkeypatch.setattr(transport, "stamp", live.get)

    def verify(adapter, policy, record, channel):
        assert record["stamp"] == live[record["pid"]]
        assert not channel.closed

    def launch(adapter, workspace, role, root, policy, persist, tools):
        assert root == host.root and tools
        assert ("select_task" in [t["name"] for t in tools]) == (role == ROLES[0])
        launched.append(role)
        pid = len(launched) + 10
        live[pid] = f"{uuid4()}/{pid}"
        data = dict(role=role, server="test", workspace_id=workspace, session=None,
                    pane_id=f"w1:p{pid}", terminal_id=str(pid), pid=pid, stamp=live[pid],
                    tab_id=f"w1:t{pid}", cwd=str(root.parent / "neutral"), profile="1"*64)
        persist(data)
        data["session"] = str(uuid4())
        persist(data)
        return Channel(), data

    monkeypatch.setattr(transport, "launch", launch)
    monkeypatch.setattr(transport, "verify", verify)
    instance = ProjectTeam(host)
    try:
        yield instance, launched, live
    finally:
        instance.close()


def test_four_distinct_idle_agents_and_no_authority(team):
    instance, launched, live = team
    first = instance.reconcile(Event())
    assert first["status"] == "TEAM_READY"
    assert [r["status"] for r in first["agents"]] == ["Ready", "Idle", "Idle", "Idle"]
    assert instance.reconcile(Event()) == first
    assert launched == list(ROLES) and len(live) == 4
    for name in ROLES[1:]:
        conn = instance.members[name][2]
        with pytest.raises(AccessDenied):
            instance.authority.execute(conn, None, "write", pytest.fail)


def test_failed_third_worker_retries_only_after_proven_absence(team, monkeypatch):
    instance, launched, live = team
    original = transport.launch

    def fail_after_spawn(*args):
        channel, record = original(*args)
        if record["role"] == "Worker-3":
            raise HerdrError("INTERRUPTED")
        return channel, record

    monkeypatch.setattr(transport, "launch", fail_after_spawn)
    first = instance.reconcile(Event())
    assert first["status"] == "TEAM_PARTIAL"
    assert first["agents"][3]["reason"] == "INTERRUPTED"
    monkeypatch.setattr(transport, "launch", original)
    assert instance.reconcile(Event())["agents"][3]["reason"] == "LIVE_AGENT_WITHOUT_TRANSPORT"
    assert launched == list(ROLES)
    del live[14]
    retry = instance.reconcile(Event())
    assert retry["status"] == "TEAM_READY"
    assert retry["agents"][:3] == first["agents"][:3] and launched == [*ROLES, "Worker-3"]


@pytest.mark.parametrize("issue", ["label", "profile", "unreadable", "pid", "missing", "foreign"])
def test_uncertain_identity_never_authorizes_replacement(team, issue):
    instance, launched, live = team
    instance.reconcile(Event())
    path = instance.runtime / "Worker-2.json"
    data = json.loads(path.read_text())
    if issue == "missing":
        path.unlink()
    elif issue == "unreadable":
        path.write_text("{}")
    elif issue == "pid":
        live[13] = f"{uuid4()}/10"
    else:
        data.update({"label": {"role": "Coordinator"}, "profile": {"profile": "0"*64},
                     "foreign": {"project_id": str(uuid4())}}[issue])
        path.write_text(json.dumps(data))
    result = instance.reconcile(Event())
    assert result["agents"][2]["status"] == "Attention" and launched == list(ROLES)


def test_stop_prevents_new_launches_and_closes_channels(team):
    instance, launched, _ = team
    stop = Event()
    stop.set()
    assert instance.reconcile(stop)["status"] == "TEAM_PARTIAL" and not launched
    instance.reconcile(Event())
    channels = [v[0] for v in instance.members.values()]
    instance.close()
    assert all(c.closed for c in channels)


def test_duplicate_request_reconciles_through_owner_queue(host, team):
    host.team, launched, _ = team
    host.stop = Event()
    host.team.reconcile(host.stop)
    event = host.queue.enqueue(uuid4(), "team")
    assert host.step(host.stop).phase == "acked"
    result = json.loads(host.queue.get(event.key).result)
    assert result["coordinator_panel"] == "w1:p1"
    assert result["status"] == "TEAM_READY" and len(launched) == 4
