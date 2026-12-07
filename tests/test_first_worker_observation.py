"""A kernel sample alone cannot settle an unacknowledged transport request."""

from types import SimpleNamespace

import pytest

from orchestrator.adapters import worker_start_observation as observation
from orchestrator.adapters.herdr import HerdrError


@pytest.mark.parametrize("code", ["TIMEOUT", "UNKNOWN_RUNTIME_OUTCOME"])
def test_witness_requires_completed_server_request(monkeypatch, code):
    op = SimpleNamespace(
        id="op",
        result={
            "binding": {"pane_id": "p", "terminal_id": "term"},
            "label": "work",
            "name": "worker",
        },
    )
    terminal = {"terminal_id": "term", "shell": [42, "100"]}
    proof = {"identities": [{"pid": 43, "start_time": "101"}], "groups": [43]}
    monkeypatch.setattr(observation, "empty_start_terminal", lambda *args: terminal)
    monkeypatch.setattr(observation, "_watch", lambda *args: proof)

    def rejected(*args):
        raise HerdrError(code)

    herdr = SimpleNamespace(start_agent=rejected)
    if code == "TIMEOUT":
        assert observation.observed_worker_start(herdr, op, "/test") == {
            "operation": "op",
            "terminal": terminal,
            "processes": proof,
        }
    else:
        with pytest.raises(HerdrError, match=code):
            observation.observed_worker_start(herdr, op, "/test")


def test_empty_process_snapshot_is_not_exit_evidence():
    op = SimpleNamespace(
        id="op",
        result={
            "first_launch": {
                "operation": "op",
                "processes": {"identities": [], "groups": []},
            }
        },
    )
    with pytest.raises(HerdrError, match="FIRST_WORKER_EXIT_UNVERIFIED"):
        observation.verify_worker_exit(None, op, "/test")


def test_changed_shell_rejects_retry_even_when_original_group_exited(monkeypatch):
    op = SimpleNamespace(
        id="op",
        result={
            "binding": {},
            "label": "work",
            "first_launch": {
                "operation": "op",
                "terminal": {"shell": [42, "100"]},
                "processes": {"identities": [{"pid": 43, "start_time": "101"}], "groups": [43]},
            },
        },
    )
    monkeypatch.setattr(observation.ProcessObserver, "inactive", lambda self, proof: True)
    monkeypatch.setattr(observation, "empty_start_terminal", lambda *args: {"shell": [42, "999"]})
    with pytest.raises(HerdrError, match="FIRST_WORKER_TERMINAL_CHANGED"):
        observation.verify_worker_exit(None, op, "/test")
