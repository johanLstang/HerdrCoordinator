"""Opt-in Pi proof, isolated from V1. See docs/runtime/F-60.md for prerequisites."""

import hashlib
import json
import os
import secrets
import shlex
import socket
import struct
import subprocess
import sys
import tempfile
import time
from contextlib import ExitStack, contextmanager
from pathlib import Path
from uuid import UUID, uuid4

from orchestrator.adapters.git import GitAdapter
from orchestrator.domain.codex_execution import CodexExecutionPolicy

TOOL = {
    "type": "function",
    "name": "probe_event",
    "description": "Submit the assigned probe code once to the local operator.",
    "inputSchema": {
        "type": "object",
        "properties": {"code": {"type": "string"}},
        "required": ["code"],
        "additionalProperties": False,
    },
}


def require(ok, message):
    if not ok:
        raise RuntimeError(message)


def connect(address, binary, *args):
    """Run inside the new pane. Replace this bridge, retaining its PID."""
    with socket.socket(socket.AF_UNIX) as channel:
        channel.connect(address)
        for fd in (0, 1):
            os.dup2(channel.fileno(), fd)
    os.execv(binary, [binary, *args])


class Slot:
    """One-use probe capability. Only the host supplies the output directory."""

    def __init__(self):
        self.current = None

    def assign(self, agent, turn, code, directory=None):
        require(not self.current, "busy slot")
        self.current = (agent, agent.session, turn, code, directory)

    def accept(self, agent, request):
        if not self.current:
            return False
        owner, session, turn, code, directory = self.current
        if not (
            agent is owner and agent.session == session and request.get("threadId") == session
            and request.get("turnId") == turn and request.get("tool") == TOOL["name"]
            and request.get("arguments") == {"code": code}
        ):
            return False
        self.current = None
        if directory is not None:
            # Fresh fixed leaf, O_EXCL. No agent-supplied path or shell commands.
            with (directory / f"{turn}.txt").open("x") as f:
                f.write(code + "\n")
        return True


class Agent:
    def __init__(self, stream, pid, pane, cwd, policy):
        self.stream, self.pid, self.pane = stream, pid, pane
        self.counter = 0
        self.call("initialize", {
            "clientInfo": {"name": "herdr_f60", "version": "1"},
            "capabilities": {"experimentalApi": True},
        })
        self.send({"method": "initialized"})
        reply = self.call("thread/start", {
            "cwd": str(cwd), "permissions": policy.name, "approvalPolicy": "never",
            "ephemeral": False, "dynamicTools": [TOOL],
            "developerInstructions": "Isolated communication probe. Only use probe_event.",
        })
        require(reply["cwd"] == str(cwd) and reply["activePermissionProfile"]["id"] == policy.name
                and reply["sandbox"] == {"type": "readOnly", "networkAccess": False}
                and reply["approvalPolicy"] == "never", "wrong profile")
        self.session = str(UUID(reply["thread"]["id"]))

    def send(self, value):
        self.stream.write(json.dumps(value).encode() + b"\n")
        self.stream.flush()

    def receive(self):
        raw = self.stream.readline(2**22)
        require(raw.endswith(b"\n"), "broken Codex connection")
        return json.loads(raw)

    def call(self, method, params):
        self.counter += 1
        self.send({"method": method, "params": params, "id": self.counter})
        while True:
            msg = self.receive()
            if "id" in msg:
                require("method" not in msg and msg["id"] == self.counter and "result" in msg,
                        f"unexpected Codex response to {method}")
                return msg["result"]

    def perform(self, slot, subject, code, directory=None, previous=None):
        text = (f"{subject}. Call probe_event exactly once with code {code}. "
                "Then finish with OK. Do not use any other tool.")
        result = self.call("turn/start", {
            "threadId": self.session, "input": [{"type": "text", "text": text}],
        })
        turn = str(UUID(result["turn"]["id"]))
        slot.assign(self, turn, code, directory)
        if previous:
            require(not slot.accept(self, previous), "stale call accepted")
        accepted = None
        deadline = time.monotonic() + 120
        while time.monotonic() < deadline:
            msg = self.receive()
            body = msg.get("params", {})
            if "id" in msg:
                require(msg.get("method") == "item/tool/call" and slot.accept(self, body),
                        "unexpected request or invalid assignment")
                accepted = body
                self.send({"id": msg["id"], "result": {
                    "success": True, "structuredContent": {"accepted": True},
                }})
            elif msg.get("method") == "turn/completed":
                require(body["threadId"] == self.session and body["turn"]["id"] == turn,
                        "wrong turn")
                if body["turn"]["status"] != "completed":
                    err = body["turn"].get("error") or {}
                    raise RuntimeError(f"turn failed ({str(err.get('codexErrorInfo'))[:70]})")
                require(accepted, "missing event")
                return accepted
        raise TimeoutError("no completion")


def launch(stack, root, call, pane, policy, index):
    home = root / str(index)
    home.mkdir(mode=0o700)
    # Reuse login, never copy tokens or import the operator's MCP configuration.
    auth = Path(os.environ.get("CODEX_HOME", Path.home() / ".codex")) / "auth.json"
    require(auth.is_file(), "login required")
    (home / "auth.json").symlink_to(auth.resolve())
    address = str(home / "rpc")
    argv = [
        "env", "-i", f"HOME={home}", f"CODEX_HOME={home}",
        f"PATH={policy.helper.parent}:/usr/bin:/bin", "LANG=C.UTF-8",
        sys.executable, str(Path(__file__).resolve()), "--connect", address,
        str(policy.binary), "app-server", *policy.cli_args(), "-c", "features.shell_tool=false",
        "-c", "features.multi_agent=false",
    ]
    with socket.socket(socket.AF_UNIX) as listener:
        listener.bind(address)
        listener.listen(1)
        listener.settimeout(20)
        call("pane", "run", pane, "exec " + shlex.join(argv))
        channel, _ = listener.accept()
    stack.enter_context(channel)
    channel.settimeout(120)
    pid, uid, _ = struct.unpack("3i", channel.getsockopt(socket.SOL_SOCKET, socket.SO_PEERCRED, 12))
    require(uid == os.getuid(), "wrong uid")
    stream = stack.enter_context(channel.makefile("rwb"))
    agent = Agent(stream, pid, pane, root / "neutral", policy)
    require(os.readlink(f"/proc/{pid}/exe") == str(policy.binary), "wrong executable")
    return agent


def observe(call, agent, workspace, policy):
    pane = call("pane", "get", agent.pane)["pane"]
    info = call("pane", "process-info", "--pane", agent.pane)["process_info"]
    require(pane["workspace_id"] == workspace and info["pane_id"] == agent.pane
            and agent.pid in {v["pid"] for v in info["foreground_processes"]}, "stale pane")
    require(os.readlink(f"/proc/{agent.pid}/exe") == str(policy.binary), "process changed")
    status = Path(f"/proc/{agent.pid}/status").read_text()
    rss = int(status.split("VmRSS:")[1].split()[0])
    return dict(pane=agent.pane, pid=agent.pid, session=agent.session, rss_kib=rss)


@contextmanager
def isolated_server(root, name):
    def call(*args):
        reply = subprocess.run(
            ["herdr", "--session", name, *args], cwd=root / "neutral",
            capture_output=True, timeout=20, check=True,
        )
        if args[:2] == ("pane", "run"):
            return
        return json.loads(reply.stdout)["result"]

    with subprocess.Popen(
        [str(root / "runtime/run"), "herdr", "--session", name, "server"],
        cwd=root / "neutral", stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
    ) as server:
        try:
            for _ in range(100):
                require(server.poll() is None, "private server exited")
                try:
                    if call("workspace", "list") is not None:
                        break
                except subprocess.CalledProcessError:
                    time.sleep(.1)
            else:
                raise TimeoutError("private server startup")
            yield call
        finally:
            # Only the child we launched. Never address a focused or reused server.
            if server.poll() is None:
                server.terminate()
            server.wait(timeout=20)


def fixtures(root):
    repo = root / "repo"
    subprocess.run(["git", "init", "-q", "-b", "main", str(repo)], check=True)
    git = GitAdapter(repo)
    git.run("commit", "--allow-empty", "-m", "F60 probe", writing=True)
    base = git.run("rev-parse", "HEAD").strip()
    for task in ("A", "B"):
        git.add_worktree(root / task, "task/" + task, base, branch_exists=False)


def check_denied(policy, neutral, path):
    script = """import errno,sys
try:
    open(sys.argv[1], 'x').close()
except OSError as exc:
    if exc.errno not in (errno.EROFS, errno.ENOENT, errno.EACCES):
        raise
    print(exc.errno)
"""
    check = subprocess.run(
        [str(policy.binary), "sandbox", "-P", policy.name, *policy.cli_args(), "-C",
         str(neutral), "python3", "-c", script, str(path)],
        capture_output=True, timeout=15, check=True, text=True,
    )
    require(check.stdout.strip() in {"30", "2", "13"} and not path.exists(), "write allowed")
    return int(check.stdout.strip())


def exercise(root, agents, policy, record):
    coordinator, worker, waiting, _ = agents
    slot = Slot()
    question = waiting.perform(Slot(), "Worker 2: request the missing prefix", "PREFIX")
    record("question", session=question["threadId"], turn=question["turnId"])
    last = None
    for target in ("A", "B", "A"):
        code = target + secrets.token_hex(4)
        other = root / ("B" if target == "A" else "A")
        before = {p: p.read_bytes() for p in other.glob("*.txt")}
        current = worker.perform(slot, f"Worker 1: complete task {target}", code,
                                 root / target, previous=last)
        if last:
            require(before == {p: p.read_bytes() for p in other.glob("*.txt")}, "wrong worktree")
            error = check_denied(policy, root / "neutral", other / "denied.txt")
            record("denied", old_turn=last["turnId"], active=current["turnId"],
                   new_target=target, sandbox_errno=error)
        output = root / target / (current["turnId"] + ".txt")
        require(output.read_text() == code + "\n", "missing result")
        record("report", task=target, session=worker.session, turn=current["turnId"])
        ack = coordinator.perform(Slot(), f"Coordinator: acknowledge Worker 1 report for {target}",
                                  current["arguments"]["code"])
        record("ack", task=target, session=coordinator.session, turn=ack["turnId"])
        last = current
    thread = waiting.call("thread/read", {"threadId": waiting.session, "includeTurns": True})
    require(question["threadId"] == waiting.session == thread["thread"]["id"]
            and thread["thread"]["turns"][-1]["id"] == question["turnId"], "lost question")
    record("question_open", session=waiting.session, turn=question["turnId"])


def run(root, policy, record):
    fixtures(root)
    neutral = root / "neutral"
    neutral.mkdir()
    policy.verify_files(neutral)
    host = policy.binary.with_name("codex-code-mode-host")
    with host.open("rb") as stream:
        digest = hashlib.file_digest(stream, "sha256").hexdigest()
    require(digest == "a3b6ddf0fd15f6d67ece389ff59d3f68813f7bb6d699c76c99cf9e297d6f7f03",
            "expected verified ARM64 code-mode host")
    name = "hc-f60-" + uuid4().hex[:12]
    record("start", server=name, binary=policy.binary_sha256, host=digest,
           neutral_errno=check_denied(policy, neutral, neutral / "denied.txt"))
    with isolated_server(root, name) as call, ExitStack() as stack:
        created = call("workspace", "create", "--label", name, "--cwd", str(neutral))
        workspace = created["workspace"]["workspace_id"]
        panes = [created["root_pane"]["pane_id"]]
        for i, direction in [(0, "right"), (0, "down"), (1, "down")]:
            split = call("pane", "split", panes[i], "--direction", direction,
                         "--cwd", str(neutral), "--no-focus")
            panes.append(split["pane"]["pane_id"])
        agents = [launch(stack, root, call, pane, policy, i) for i, pane in enumerate(panes)]
        for field in ("pid", "pane", "session"):
            require(len({getattr(a, field) for a in agents}) == 4, "duplicate " + field)
        for stage in ("ready", "after"):
            record(stage, workspace=workspace,
                   agents=[observe(call, a, workspace, policy) for a in agents])
            if stage == "ready":
                exercise(root, agents, policy, record)
    for _ in range(50):
        if not any(Path(f"/proc/{a.pid}").exists() for a in agents):
            break
        time.sleep(.1)
    else:
        raise RuntimeError("still running")
    record("stopped")


def main():
    if len(sys.argv) > 1 and sys.argv[1] == "--connect":
        connect(*sys.argv[2:])
    require(len(sys.argv) == 2, "provide private runtime with read.json")
    runtime = Path(sys.argv[1]).resolve()
    policy = CodexExecutionPolicy.model_validate_json((runtime / "read.json").read_text())
    require(policy.workspace_access == "read" and policy.binary == runtime / "bin/codex",
            "private read policy required")
    begin = time.monotonic()

    def record(event, **details):
        print(json.dumps(dict(event=event, seconds=round(time.monotonic()-begin, 3),
                              **details)), flush=True)

    with tempfile.TemporaryDirectory(prefix="hc-f60-") as temp:
        root = Path(temp)
        (root / "runtime").symlink_to(runtime)
        run(root, policy, record)


if __name__ == "__main__":
    main()
