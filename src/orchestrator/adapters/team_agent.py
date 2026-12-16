"""Private Linux stdio transport for one pinned Codex app-server per Herdr tab."""

import hashlib
import json
import os
import shlex
import socket
import struct
import sys
import tempfile
import time
from pathlib import Path
from uuid import UUID, uuid4

from orchestrator.adapters.bounded_process import run_command
from orchestrator.adapters.herdr import HerdrError, identity
from orchestrator.domain.codex_execution import CodexExecutionPolicy

CODEX = "33a9518a5c8a23bb9e6706f57dae81db0dd48c2f7defd024edb3e060411806f7"
CODE_MODE = "a3b6ddf0fd15f6d67ece389ff59d3f68813f7bb6d699c76c99cf9e297d6f7f03"
BRIDGE = (
    "import os,socket,sys;"
    "s=socket.socket(socket.AF_UNIX);s.connect(bytes.fromhex(sys.argv[1]));"
    "os.dup2(s.fileno(),0);os.dup2(s.fileno(),1);os.execv(sys.argv[2],sys.argv[2:])"
)


def require(ok, code="AGENT_UNVERIFIED"):
    if not ok:
        raise HerdrError(code)


def profile(root):
    runtime = Path(os.environ.get(
        "HERDR_COORDINATOR_RUNTIME", Path.home() / ".local/share/herdr-coordinator/runtime"
    )).resolve(strict=True)
    require(not runtime.is_relative_to(root), "RUNTIME_INSIDE_REPOSITORY")
    policy = CodexExecutionPolicy.model_validate_json((runtime / "read.json").read_text())
    require(policy.binary == runtime / "bin/codex" and policy.binary_sha256 == CODEX
            and policy.workspace_access == "read", "READ_PROFILE_REQUIRED")
    policy.verify_files(root)
    with (runtime / "bin/codex-code-mode-host").open("rb") as stream:
        require(hashlib.file_digest(stream, "sha256").hexdigest() == CODE_MODE,
                "CODE_MODE_UNVERIFIED")
    return policy


def stamp(pid):
    require(type(pid) is int and pid > 1)
    proc = Path("/proc") / str(pid)
    boot = Path("/proc/sys/kernel/random/boot_id").read_text().strip()
    try:
        fields = (proc / "stat").read_text().rsplit(")", 1)[1].split()
    except FileNotFoundError:
        require(Path("/proc/self/stat").is_file())
        return None
    return boot + "/" + fields[19]


class Channel:
    def __init__(self, sock):
        self.socket = sock
        self.stream = sock.makefile("rwb")
        self.counter = 0

    def close(self):
        self.stream.close()
        self.socket.close()

    def send(self, message):
        self.stream.write(json.dumps(message).encode() + b"\n")
        self.stream.flush()

    def receive(self):
        raw = self.stream.readline(2**22)
        require(raw.endswith(b"\n"), "CODEX_DISCONNECTED")
        message = json.loads(raw)
        require(isinstance(message, dict))
        return message

    def call(self, method, params):
        self.counter += 1
        self.send(dict(method=method, params=params, id=self.counter))
        for _ in range(256):
            msg = self.receive()
            if "id" in msg:
                require("method" not in msg and msg["id"] == self.counter
                        and isinstance(msg.get("result"), dict), "CODEX_REPLY_UNVERIFIED")
                return msg["result"]
        raise HerdrError("CODEX_REPLY_MISSING")

    def initialize(self, role, cwd, policy, tools, resume=None):
        self.call("initialize", {
            "clientInfo": {"name": "herdr_coordinator", "version": "2"},
            "capabilities": {"experimentalApi": True},
        })
        self.send({"method": "initialized"})
        params = {
            "cwd": cwd, "permissions": policy.name, "approvalPolicy": "never",
            "developerInstructions": f"You are {role}. Await host instructions. "
                                     "Only use host-provided tools for assigned work.",
        }
        if resume:
            try:
                reply = self.call("thread/resume", {**params, "threadId": resume["session"]})
            except HerdrError as exc:
                if exc.code != "CODEX_REPLY_UNVERIFIED":
                    raise
                raise HerdrError("ORIGINAL_SESSION_UNVERIFIED") from None
            require(reply["thread"]["id"] == resume["session"], "WRONG_RESUMED_SESSION")
        else:
            reply = self.call("thread/start", {**params, "ephemeral": False, "dynamicTools": tools})
        require(reply["cwd"] == cwd and reply["activePermissionProfile"]["id"] == policy.name
                and reply["sandbox"] == {"type": "readOnly", "networkAccess": False}
                and reply["approvalPolicy"] == "never", "CODEX_PROFILE_MISMATCH")
        return str(UUID(reply["thread"]["id"]))


def verify_process(herdr, policy, record):
    pid, pane = record["pid"], record["pane_id"]
    require(stamp(pid) == record["stamp"] and record["server"] == herdr.server_session
            and record["profile"] == policy.fingerprint)
    actual = herdr.pane(pane)
    require(all(actual[k] == record[k] for k in
                ("pane_id", "terminal_id", "workspace_id", "tab_id")), "PANEL_CHANGED")
    info = herdr.process_info(pane)
    require(info["pane_id"] == pane and pid in {p["pid"] for p in info["foreground_processes"]})
    require(os.readlink(f"/proc/{pid}/exe") == str(policy.binary))
    require(os.readlink(f"/proc/{pid}/cwd") == record["cwd"])


def verify(herdr, policy, record, channel):
    verify_process(herdr, policy, record)
    pid = record["pid"]
    loaded = channel.call("thread/loaded/list", {})
    require(loaded["data"] == [record["session"]] and not loaded.get("nextCursor")
            and stamp(pid) == record["stamp"], "SESSION_CHANGED")


def launch(herdr, workspace, role, root, policy, persist, tools, *, resume=None):
    auth = Path(os.environ.get("CODEX_HOME", Path.home() / ".codex")) / "auth.json"
    require(auth.is_file(), "LOGIN_REQUIRED")
    base = Path.home() / ".local/state/herdr-coordinator/agents"
    require(not base.resolve().is_relative_to(root), "HOME_INSIDE_REPOSITORY")
    base.mkdir(exist_ok=True, mode=0o700, parents=True)
    if resume:
        cwd = Path(resume["cwd"])
        home = cwd.parent
        require(home.parent == base.resolve() and home.name.startswith(role+"-")
                and cwd.name == "neutral" and cwd.resolve(strict=True) == cwd
                and home.stat().st_uid == os.getuid() and not home.stat().st_mode & 0o077
                and (home / "auth.json").resolve(strict=True) == auth.resolve(strict=True)
                and resume["profile"] == policy.fingerprint
                and not (home / "config.toml").exists(), "RESUME_HOME_CHANGED")
    else:
        home = Path(tempfile.mkdtemp(dir=base, prefix=role+"-")).resolve()
        (home / "auth.json").symlink_to(auth.resolve(strict=True))
        cwd = home / "neutral"
        cwd.mkdir(mode=0o700)
    require(not any(c in str(home) for c in "\r\n"))
    pane = herdr.call("tab", "create", "--workspace", workspace, "--label", role,
                      "--cwd", str(cwd), "--no-focus")["root_pane"]
    record = {k: identity(pane[k]) for k in ("pane_id", "terminal_id", "workspace_id", "tab_id")}
    require(record["workspace_id"] == workspace and pane["cwd"] == str(cwd))
    deadline = time.monotonic() + 12
    while True:
        info = herdr.process_info(record["pane_id"])
        foreground = info["foreground_processes"]
        if (len(foreground) == 1 and foreground[0]["pid"] == info["shell_pid"]
                and foreground[0]["name"] in {"bash", "zsh", "dash", "sh"}):
            break
        require(time.monotonic() < deadline, "FRESH_SHELL_REQUIRED")
        time.sleep(.1)
    pid = info["shell_pid"]
    started = stamp(pid)
    require(started and info["pane_id"] == record["pane_id"]
            and [p["pid"] for p in info["foreground_processes"]] == [pid]
            and os.readlink(f"/proc/{pid}/cwd") == str(cwd), "FRESH_SHELL_REQUIRED")
    record.update(role=role, server=herdr.server_session, pid=pid, stamp=started,
                  cwd=str(cwd), profile=policy.fingerprint,
                  session=resume["session"] if resume else None)
    persist(record)
    address = b"\0hc-" + uuid4().bytes
    argv = [
        "/usr/bin/env", "-i", f"HOME={home}", f"CODEX_HOME={home}",
        f"PATH={policy.helper.parent}:/usr/bin:/bin", "LANG=C.UTF-8",
        sys.executable, "-I", "-c", BRIDGE, address.hex(), str(policy.binary), "app-server",
        *policy.cli_args(), "-c", "features.shell_tool=false", "-c", "features.multi_agent=false",
    ]
    command = "exec " + shlex.join(argv)
    require(not any(c in command for c in "\r\n"))
    with socket.socket(socket.AF_UNIX) as listener:
        listener.bind(address)
        listener.listen(1)
        listener.settimeout(15)
        require(herdr.pane(record["pane_id"])["terminal_id"] == record["terminal_id"]
                and stamp(pid) == started)
        # pane run returns empty stdout, unlike ordinary JSON queries.
        result = run_command(["herdr", "--session", herdr.server_session, "pane", "run",
                              record["pane_id"], command], timeout=15, capture_output=True)
        require(not result.returncode, "PANE_COMMAND_UNKNOWN")
        sock, _ = listener.accept()
    sock.settimeout(15)
    channel = Channel(sock)
    try:
        peer = sock.getsockopt(socket.SOL_SOCKET, socket.SO_PEERCRED, 12)
        require(struct.unpack("3i", peer)[:2] == (pid, os.getuid()), "WRONG_PEER")
        record["session"] = channel.initialize(role, str(cwd), policy, tools, resume)
        verify(herdr, policy, record, channel)
        persist(record)
        return channel, record
    except BaseException:
        channel.close()
        raise
