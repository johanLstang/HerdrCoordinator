"""Bounded real stdio responses and connection/consumer failure separation."""

import asyncio
import subprocess
import sys

import pytest

from orchestrator.adapters import teamplayer_mcp
from orchestrator.adapters.codex import CodexAdapter, CodexError
from orchestrator.adapters.teamplayer_mcp import TeamPlayerError, teamplayer_connection


@pytest.mark.parametrize("size,bad", [(2 << 20, ""), (9 << 20, ""),
                                      (2 << 20, "session"), (2 << 20, "cwd")])
def test_real_stdio_large_history_is_bounded_and_still_identity_checked(tmp_path, monkeypatch,
                                                                      size, bad):
    peer = tmp_path / "peer.py"
    peer.write_text('''import json,sys,os
for line in sys.stdin:
 r=json.loads(line)
 if 'id' not in r:continue
 value={}
 if r['method']=='thread/read':
  sid=r['params']['threadId']
  value={'thread':{'id':sid,'sessionId':'foreign' if sys.argv[2]=='session' else sid,
   'cwd':'/foreign' if sys.argv[2]=='cwd' else os.getcwd(),
   'turns':[{'id':'original-turn','status':'completed','items':[
    {'id':'original-item','type':'agentMessage','text':'x'*int(sys.argv[1])}]}]}}
 print(json.dumps({'id':r['id'],'result':value}),flush=True)
''')
    popen = subprocess.Popen

    def launch(_argv, **kwargs):
        return popen([sys.executable, "-u", str(peer), str(size), bad], **kwargs)

    monkeypatch.setattr("orchestrator.adapters.codex.subprocess.Popen", launch)
    adapter = CodexAdapter()
    if size > adapter.MAX_METADATA_BYTES:
        with pytest.raises(CodexError, match="CODEX_METADATA_TOO_LARGE"):
            adapter.read_thread("owned", str(tmp_path))
    elif bad:
        with pytest.raises(CodexError, match="CODEX_SESSION_MISMATCH"):
            adapter.read_thread("owned", str(tmp_path))
    else:
        thread = adapter.read_thread("owned", str(tmp_path))
        assert thread["id"] == "owned"
        assert len(thread["turns"][0]["items"][0]["text"]) == size


@pytest.mark.parametrize("failure", ["consumer", "consumer_private", "connect", "cleanup"])
def test_teamplayer_transport_preserves_consumer_error_but_sanitizes_its_own(monkeypatch, failure):
    class Context:
        async def __aenter__(self):
            if failure == "connect":
                raise OSError("private-auth-fixture")
            return self

        async def __aexit__(self, *_):
            if failure == "cleanup":
                raise OSError("private-auth-fixture")

    class Adapter:
        def __init__(self, *_args, **_kwargs):
            pass

        async def verify_catalog(self):
            pass

    monkeypatch.setattr(teamplayer_mcp.httpx2, "AsyncClient", lambda **_: Context())
    monkeypatch.setattr(teamplayer_mcp, "streamable_http_client", lambda *a, **k: None)
    monkeypatch.setattr(teamplayer_mcp, "Client", lambda *a, **k: Context())
    monkeypatch.setattr(teamplayer_mcp, "TeamPlayerMCPAdapter", Adapter)

    async def consume():
        async with teamplayer_connection("https://example.invalid/mcp", lambda: {
            "Authorization": "Bearer private-auth-fixture",
        }):
            if failure == "consumer":
                raise CodexError("CODEX_METADATA_TOO_LARGE")
            if failure == "consumer_private":
                raise RuntimeError("private-auth-fixture")

    expected = CodexError if failure == "consumer" else TeamPlayerError
    with pytest.raises(expected) as caught:
        asyncio.run(consume())
    expected_code = {"consumer": "CODEX_METADATA_TOO_LARGE",
                     "consumer_private": "TEAMPLAYER_CONSUMER_FAILED"}.get(
                         failure, "TEAMPLAYER_CONNECTION_FAILED")
    assert str(caught.value) == expected_code
    assert "private-auth-fixture" not in str(caught.value)
