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
    monkeypatch.setattr(herdr_restart.subprocess, "check_output", observe)
    server = SimpleNamespace(server_session="probe")
    if other == "independent":
        herdr_restart._check_sessions(server, sid)
    else:
        with pytest.raises(HerdrError, match="RESTORE_SESSION_OWNERSHIP_UNCERTAIN"):
            herdr_restart._check_sessions(server, sid)
