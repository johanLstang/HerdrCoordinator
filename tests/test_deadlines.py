"""F47. Controlled transport and backoff, actual Linux process groups and Git writes."""

import asyncio
import json
import subprocess
import sys
import time
from pathlib import Path
from threading import Event
from unittest.mock import AsyncMock, Mock

import pytest
from mcp.shared.exceptions import MCPError
from mcp.types import REQUEST_TIMEOUT

from orchestrator.adapters.bounded_process import run_command
from orchestrator.adapters.review_transport import ReviewTransport
from orchestrator.adapters.teamplayer_mcp import TeamPlayerError, TeamPlayerMCPAdapter


def response(payload):
    return Mock(content=[Mock(text=json.dumps(payload), type="text")], is_error=False)


@pytest.mark.parametrize("permanent", [False, True])
def test_read_backoff_only_for_transient_failures(monkeypatch, permanent):
    client = Mock()
    first = (response({"success": False, "error": {"errorCode": "permission_denied"}})
             if permanent else MCPError(REQUEST_TIMEOUT, "private fixture"))
    client.call_tool = AsyncMock(side_effect=[first, TimeoutError(),
                                              response({"success": True, "data": {"version": 4}})])
    delays = AsyncMock()
    monkeypatch.setattr(asyncio, "sleep", delays)
    read = TeamPlayerMCPAdapter(client).read("get_task", {})
    if permanent:
        with pytest.raises(TeamPlayerError, match="PERMISSION_DENIED"):
            asyncio.run(read)
        assert client.call_tool.await_count == 1
        delays.assert_not_awaited()
    else:
        assert asyncio.run(read) == {"version": 4}
        assert [c.args for c in delays.await_args_list] == [(0.25,), (0.75,)]
        assert client.call_tool.await_count == 3


@pytest.mark.parametrize("writing", [False, True])
def test_hung_transport_has_finite_budget_and_classification(monkeypatch, writing):
    async def hang(*_):
        await asyncio.Event().wait()

    client = Mock(call_tool=AsyncMock(side_effect=hang))
    monkeypatch.setattr(asyncio, "sleep", AsyncMock())
    adapter = TeamPlayerMCPAdapter(client, timeout_seconds=0.02)
    name = "update_task_status" if writing else "get_task"
    with pytest.raises(TeamPlayerError) as caught:
        asyncio.run(adapter._invoke(name, {}, writing=writing))
    detail = caught.value.diagnostic("board_sync", "owned-run")
    assert detail["attempts"] == client.call_tool.await_count == (1 if writing else 3)
    assert detail["category"] == ("unknown_outcome" if writing else "transient")
    assert detail["run_id"] == "owned-run" and detail["operation"] == "board_sync"
    assert detail["next_action"] and detail["tool"] == name


@pytest.mark.parametrize("mode", ["timeout", "normal", "cli"])
def test_local_group_cannot_write_after_exit_or_timeout(tmp_path, mode):
    marker = tmp_path / "late-output"
    child = ("import time,pathlib; time.sleep(.6); "
             f"pathlib.Path({str(marker)!r}).touch()")
    command = [sys.executable, "-c",
               "import subprocess,sys,time; "
               "p=subprocess.Popen([sys.executable, '-c', sys.argv[1]]); "
               "open(sys.argv[2], 'w').write(str(p.pid)); "
               + ("time.sleep(10)" if mode != "normal" else ""), child, str(tmp_path / "child")]
    if mode == "normal":
        assert run_command(command, timeout=3, finish_group=True,
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL).returncode == 0
    else:
        with pytest.raises(subprocess.TimeoutExpired):
            run_command(command, timeout=0.3, finish_group=mode != "cli")
    pid = int((tmp_path / "child").read_text())
    end = time.monotonic() + 2
    stat = Path(f"/proc/{pid}/stat")
    while True:
        try:
            if stat.read_text().rsplit(")", 1)[1].split()[0] == "Z":
                break
        except FileNotFoundError:
            break
        assert time.monotonic() < end, "helper survived command teardown"
        time.sleep(0.01)
    assert not marker.exists()


@pytest.mark.parametrize("blocking", [True, False])
def test_review_deadline_discards_late_decision(blocking):
    entered, finish = Event(), Event()

    def sync(context):
        entered.set()
        finish.wait(3)
        return context

    async def asynchronous(context):
        entered.set()
        await asyncio.Event().wait()

    async def exercise():
        transport = ReviewTransport()
        try:
            with pytest.raises(TimeoutError):
                await transport.request(sync if blocking else asynchronous, {}, timeout=0.1)
            assert entered.is_set()
            if blocking:
                # A timed-out, still-running callback cannot multiply in the background.
                with pytest.raises(TimeoutError):
                    await transport.request(sync, {}, timeout=0.1)
        finally:
            finish.set()

    asyncio.run(exercise())
