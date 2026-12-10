"""Cross-server ownership checks before a terminal can be reassigned."""

import json
from types import SimpleNamespace
from uuid import uuid4

import pytest

from orchestrator.adapters import herdr_restart
from orchestrator.adapters.herdr import HerdrError


@pytest.mark.parametrize("other", ["unknown", "malformed", "unverified", "same", "independent"])
def test_restart_requires_positive_session_identity_on_other_live_server(monkeypatch, other):
    sid = str(uuid4())
    native = {"agent": "codex", "kind": "id", "source": "herdr:codex", "value": str(uuid4())}
    if other == "same":
        native["value"] = sid.upper()
    if other == "unverified":
        native["source"] = "guess"
    if other == "malformed":
        native["value"] = "invalid"
    if other == "unknown":
        native = None

    def observe(argv, **kwargs):
        if argv[1] == "session":
            return json.dumps(
                {
                    "sessions": [
                        {"name": "probe", "running": True},
                        {"name": "default", "running": True},
                    ]
                }
            )
        agents = [{"agent": "codex", "agent_session": native}] if argv[2] == "default" else []
        return json.dumps({"result": {"agents": agents}})

    monkeypatch.setattr(herdr_restart, "_check_local_codex", lambda _: None)
    monkeypatch.setattr(herdr_restart, "run_command",
                        lambda *a, **k: SimpleNamespace(stdout=observe(*a, **k)))
    server = SimpleNamespace(server_session="probe")
    if other == "independent":
        herdr_restart._check_sessions(server, sid)
    else:
        with pytest.raises(HerdrError, match="RESTORE_SESSION_OWNERSHIP_UNCERTAIN"):
            herdr_restart._check_sessions(server, sid)


@pytest.mark.parametrize("conflict", [
    None, "no_history", "unknown_boot", "missing_shell", "wrong_original_terminal",
    "same_terminal", "other_machine", "original_server", "original_shell",
    "surviving_process", "returned_agent", "session_elsewhere", "worktree_in_use",
])
def test_read_only_delivered_terminal_observation(monkeypatch, conflict):
    before = dict(terminal_id="old", machine_sha256="machine", boot_id=str(uuid4()),
                  shell=[11, "100"], server=[10, "90"])
    after = before | dict(terminal_id="new", shell=[21, "200"], server=[20, "190"])
    binding = {"terminal_id": "old"}
    if conflict == "wrong_original_terminal":
        binding["terminal_id"] = "other"
    if conflict == "same_terminal":
        after["terminal_id"] = "old"
    if conflict == "other_machine":
        after["machine_sha256"] = "other"
    if conflict == "original_shell":
        after["shell"] = before["shell"]
    if conflict == "original_server":
        after["server"] = before["server"]
    if conflict == "missing_shell":
        del before["shell"]
    if conflict == "unknown_boot":
        before["boot_id"] = ""
    if conflict == "no_history":
        before = None

    def observe(herdr, expected_binding, label, cwd, sid):
        assert (expected_binding, label, cwd, sid) == (binding, "task", "/work", "sid")
        if conflict == "session_elsewhere":
            raise HerdrError("RESTORE_SESSION_OWNERSHIP_UNCERTAIN")
        return after

    def check_cwd(cwd, *, active_code, uncertain_code):
        assert cwd == "/work"
        if conflict == "worktree_in_use":
            raise HerdrError(active_code)

    monkeypatch.setattr(herdr_restart, "empty_terminal", observe)
    monkeypatch.setattr(herdr_restart, "process_exists", lambda _: conflict == "surviving_process")
    monkeypatch.setattr(herdr_restart, "verify_no_codex_in_worktree", check_cwd)
    herdr = SimpleNamespace(get_agent=lambda name: {} if conflict == "returned_agent" else None)
    if conflict:
        with pytest.raises(HerdrError):
            herdr_restart.verify_retired_terminal(herdr, binding, "task", "/work", "worker", "sid",
                                                  before)
    else:
        herdr_restart.verify_retired_terminal(herdr, binding, "task", "/work", "worker", "sid",
                                              before)
