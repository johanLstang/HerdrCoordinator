"""Bounded Herdr CLI calls; no implicit server selection."""

import hashlib
import json
import os
import re
import shutil
import subprocess
from pathlib import Path
from uuid import UUID

from orchestrator.adapters.bounded_process import run_command
from orchestrator.adapters.codex import CodexAdapter, CodexError
from orchestrator.domain.codex_execution import CodexExecutionPolicy, ExecutionPolicyError
from orchestrator.domain.codex_mcp_launch import CodexMCPLaunch
from orchestrator.process_lock import check_ownership


class HerdrError(RuntimeError):
    def __init__(self, code: str = "RUNTIME_UNAVAILABLE"):
        self.code = code
        super().__init__(code)


def identity(value: object) -> str:
    if not isinstance(value, str) or not re.fullmatch(r"[A-Za-z0-9:_-]{1,128}", value):
        raise HerdrError("INVALID_RUNTIME_RESPONSE")
    return value


def process_stamp(pid: int, argv: list[str], cwd: str) -> str:
    try:
        proc = Path(f"/proc/{pid}")
        actual = proc.joinpath("cmdline").read_bytes().rstrip(b"\0").split(b"\0")
        if [os.fsdecode(a) for a in actual] != argv or str(proc.joinpath("cwd").resolve()) != cwd:
            raise HerdrError("PROCESS_UNVERIFIED")
        # comm can contain spaces/parentheses. Field 22 follows the final ')'.
        return Path(f"/proc/{pid}/stat").read_text().rsplit(")", 1)[1].split()[19]
    except (OSError, IndexError):
        raise HerdrError("PROCESS_UNVERIFIED") from None


class HerdrAdapter:
    def __init__(
        self, server_session: str, *, sandbox: str = "read-only", mcp: CodexMCPLaunch | None = None,
        execution_policy: CodexExecutionPolicy | None = None,
    ):
        if not re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9_-]{0,63}", server_session):
            raise HerdrError("INVALID_RUNTIME_CONFIGURATION")
        if sandbox not in {"read-only", "workspace-write"}:
            raise HerdrError("INVALID_RUNTIME_CONFIGURATION")
        if os.environ.get("HERDR_ENV") != "1":
            raise HerdrError("HERDR_CONTEXT_REQUIRED")
        self.server_session, self.sandbox = server_session, sandbox
        self.mcp = CodexMCPLaunch.model_validate(mcp) if mcp is not None else None
        self.execution_policy = (CodexExecutionPolicy.model_validate(execution_policy)
                                 if execution_policy is not None else None)
        if self.execution_policy is not None and (
            self.mcp is None or self.execution_policy.workspace_access
            != ("write" if sandbox == "workspace-write" else "read")
        ):
            raise HerdrError("INVALID_EXECUTION_POLICY_CONFIGURATION")

    @property
    def mcp_fingerprint(self):
        original = self.mcp.fingerprint if self.mcp else None
        if self.execution_policy is None:
            return original
        value = json.dumps(dict(mcp=original, execution=self.execution_policy.fingerprint),
                           sort_keys=True, separators=(",", ":"))
        return hashlib.sha256(value.encode()).hexdigest()

    def _launch_args(self, cwd):
        if self.execution_policy is not None:
            try:
                self.execution_policy.verify_files(cwd)
            except ExecutionPolicyError:
                raise HerdrError("EXECUTION_POLICY_FILES_UNVERIFIED") from None
        return self._configured_args(cwd)

    def _configured_args(self, cwd):
        """Original operator argv, without asserting current launch-file safety."""
        return [
            "--no-daemon",
            *(["--sandbox", self.sandbox] if self.execution_policy is None else []),
            "--ask-for-approval", "on-request" if self.execution_policy is None else "never",
            "--cd", cwd,
            *(self.mcp.cli_args() if self.mcp else []),
            *(self.execution_policy.cli_args() if self.execution_policy else []),
        ]

    def call(self, *args: str, timeout: int = 15) -> dict:
        check_ownership()
        try:
            p = run_command(
                ["herdr", "--session", self.server_session, *args],
                capture_output=True,
                text=True,
                timeout=timeout,
                check=False,
            )
            data = json.loads(p.stdout if p.returncode == 0 else p.stderr)
            if not isinstance(data, dict):
                raise ValueError
        except (OSError, ValueError, subprocess.TimeoutExpired):
            raise HerdrError("UNKNOWN_RUNTIME_OUTCOME") from None
        error = data.get("error")
        if error is not None:
            known = {
                "agent_not_found",
                "agent_not_ready",
                "agent_blocked",
                "pane_not_found",
                "workspace_not_found",
                "timeout",
            }
            code = error.get("code") if isinstance(error, dict) else None
            raise HerdrError(code.upper() if code in known else "RUNTIME_REJECTED")
        if p.returncode or not isinstance(data.get("result"), dict):
            raise HerdrError("INVALID_RUNTIME_RESPONSE")
        return data["result"]

    def create_workspace(self, cwd: str, label: str) -> dict:
        result = self.call("workspace", "create", "--cwd", cwd, "--label", label, "--no-focus")
        try:
            workspace, tab, pane = result["workspace"], result["tab"], result["root_pane"]
            binding = {
                "workspace_id": identity(workspace["workspace_id"]),
                "tab_id": identity(tab["tab_id"]),
                "pane_id": identity(pane["pane_id"]),
                "terminal_id": identity(pane["terminal_id"]),
            }
            if (
                tab["workspace_id"] != binding["workspace_id"]
                or pane["workspace_id"] != binding["workspace_id"]
                or pane["tab_id"] != binding["tab_id"]
            ):
                raise ValueError
            return binding
        except (KeyError, TypeError, ValueError):
            raise HerdrError("INVALID_RUNTIME_RESPONSE") from None

    def get_agent(self, name: str) -> dict | None:
        try:
            value = self.call("agent", "get", name)["agent"]
            if not isinstance(value, dict):
                raise HerdrError("INVALID_RUNTIME_RESPONSE")
            return value
        except HerdrError as e:
            if e.code == "AGENT_NOT_FOUND":
                return None
            raise
        except (KeyError, TypeError):
            raise HerdrError("INVALID_RUNTIME_RESPONSE") from None

    def observe_stopped_terminal(self, binding, label, cwd):
        from orchestrator.adapters.herdr_restart import empty_start_terminal

        return empty_start_terminal(self, binding, label, cwd)

    def pane(self, pane_id: str) -> dict:
        try:
            value = self.call("pane", "get", pane_id)["pane"]
            if not isinstance(value, dict):
                raise HerdrError("INVALID_RUNTIME_RESPONSE")
            return value
        except (KeyError, TypeError):
            raise HerdrError("INVALID_RUNTIME_RESPONSE") from None

    @staticmethod
    def _prepare_worker_mounts(cwd: str) -> None:
        # Keep all operations relative to the verified directory. Never chmod,
        # follow or replace entries supplied by the repository.
        flags = os.O_DIRECTORY | os.O_NOFOLLOW | os.O_RDONLY
        try:
            if not Path(cwd).is_absolute() or Path(cwd).resolve(strict=True) != Path(cwd):
                raise ValueError
            root = os.open(cwd, flags)
            try:
                for name in (".agents", ".codex", ".aws"):
                    try:
                        os.mkdir(name, mode=0o700, dir_fd=root)
                    except FileExistsError:
                        pass
                    os.close(os.open(name, flags, dir_fd=root))
            finally:
                os.close(root)
        except (ValueError, RuntimeError, OSError):
            raise HerdrError("WORKER_MOUNT_UNVERIFIED") from None

    def start_agent(self, name: str, pane_id: str, cwd: str, *, resume_session_id=None) -> None:
        resume = ["resume", str(UUID(resume_session_id))] if resume_session_id else []
        args = self._launch_args(cwd)
        if self.execution_policy is not None and self.execution_policy.workspace_access == "write":
            check_ownership()
            self._prepare_worker_mounts(cwd)
        self.call(
            "agent",
            "start",
            name,
            "--kind",
            "codex",
            "--pane",
            pane_id,
            "--timeout",
            "30000",
            "--",
            *resume,
            *args,
            timeout=35,
        )

    def resume_agent(self, name: str, pane_id: str, cwd: str, session_id: str) -> None:
        self.start_agent(name, pane_id, cwd, resume_session_id=session_id)

    def interrupt(self, name: str) -> None:
        self.call("agent", "send-keys", identity(name), "esc")
        self.call(
            "agent", "wait", identity(name), "--until", "idle", "--timeout", "30000", timeout=35
        )

    def exit_agent(self, name: str) -> None:
        self.call("agent", "send-keys", identity(name), "ctrl+d")

    def prompt(self, name: str, text: str, *, timeout_ms: int) -> None:
        self.call(
            "agent",
            "prompt",
            identity(name),
            text,
            "--wait",
            "--until",
            "working",
            "--timeout",
            str(timeout_ms),
            timeout=timeout_ms / 1000 + 5,
        )

    def process_info(self, pane_id: str) -> dict:
        try:
            value = self.call("pane", "process-info", "--pane", pane_id)["process_info"]
            if not isinstance(value, dict):
                raise HerdrError("INVALID_RUNTIME_RESPONSE")
            return value
        except (KeyError, TypeError):
            raise HerdrError("INVALID_RUNTIME_RESPONSE") from None

    def verify_agent(self, agent: dict, binding: dict, cwd: str, name: str) -> dict:
        return self._verify_agent(agent, binding, cwd, name, stopping=False)

    def verify_agent_for_stop(self, agent: dict, binding: dict, cwd: str, name: str) -> dict:
        """Only a lifecycle stop may use the pinned running image after package drift."""
        return self._verify_agent(agent, binding, cwd, name, stopping=True)

    def _verify_agent(self, agent, binding, cwd, name, *, stopping):
        try:
            if (
                agent["name"] != name
                or agent["agent"] != "codex"
                or agent["cwd"] != cwd
                or agent.get("foreground_cwd") != cwd
                or any(agent[key] != binding[key] for key in binding)
            ):
                raise ValueError
            info = self.process_info(binding["pane_id"])
            required = (self._configured_args(cwd) if stopping and self.execution_policy
                        else self._launch_args(cwd))
            cli = shutil.which("codex")
            if cli is None:
                raise HerdrError("CODEX_EXECUTABLE_UNVERIFIED")
            installed = Path(cli).resolve()
            processes = []
            resumed_sessions = set()
            pinned_native = False
            for process in info["foreground_processes"]:
                args = process["argv"]
                executable = Path(shutil.which(args[0]) or args[0]).resolve()
                launcher = (
                    len(args) > 1
                    and Path(args[0]).name == "node"
                    and (Path(args[1]).resolve() == installed)
                )
                native = executable == installed or (
                    installed.suffix == ".js"
                    and installed.parent.parent in executable.parents
                    and executable.name == "codex"
                )
                if (launcher or native) and any(
                    args[i : i + len(required)] == required
                    for i in range(len(args) - len(required) + 1)
                ):
                    if process["cwd"] != cwd:
                        raise ValueError
                    position = 2 if launcher else 1
                    if self.execution_policy is not None:
                        offset = position + (2 if args[position:position + 1] == ["resume"] else 0)
                        if args[offset:] != required or (
                            native and executable != self.execution_policy.binary.resolve()
                        ):
                            raise ValueError
                        pinned_native = pinned_native or native
                    if len(args) > position and args[position] == "resume":
                        resumed_sessions.add(str(UUID(args[position + 1])))
                    pid = process["pid"]
                    if type(pid) is not int or pid <= 0:
                        raise ValueError
                    stamp = process_stamp(pid, args, cwd)
                    if stopping and self.execution_policy is not None and native:
                        try:
                            self.execution_policy.verify_running_binary(pid)
                        except ExecutionPolicyError:
                            raise HerdrError("EXECUTION_POLICY_PROCESS_UNVERIFIED") from None
                        if process_stamp(pid, args, cwd) != stamp:
                            raise ValueError
                    processes.append({"pid": pid, "start_time": stamp})
            if info["pane_id"] != binding["pane_id"] or not processes or (
                self.execution_policy is not None and not pinned_native
            ):
                raise ValueError
            session = agent.get("agent_session")
            session_id = None
            if session is not None:
                if session.get("source") != "herdr:codex" or session.get("kind") != "id":
                    raise ValueError
                session_id = str(UUID(session["value"]))
            if len(resumed_sessions) > 1:
                raise ValueError
            if resumed_sessions:
                resumed = next(iter(resumed_sessions))
                if session_id not in {None, resumed}:
                    raise ValueError
                session_id = resumed
            if session_id:
                try:
                    metadata = CodexAdapter().read_session(session_id, cwd)
                except CodexError:
                    raise HerdrError("CODEX_SESSION_UNVERIFIED") from None
                if metadata["session_id"] != session_id:
                    raise ValueError
            return {
                "ready": agent.get("interactive_ready") is True
                and not agent.get("launch_pending", False)
                and agent.get("agent_status") in {"idle", "done"},
                "status": agent.get("agent_status")
                if agent.get("agent_status") in {"idle", "working", "blocked", "done", "unknown"}
                else "unknown",
                "session_id": session_id,
                "processes": processes,
            }
        except (KeyError, IndexError, TypeError, ValueError, AttributeError):
            raise HerdrError("RUNTIME_IDENTITY_MISMATCH") from None


def current_panel() -> dict[str, str]:
    """Resolve the caller, never the focused pane or a new server."""
    if os.environ.get("HERDR_ENV") != "1":
        raise HerdrError("HERDR_CONTEXT_REQUIRED")
    try:
        session = os.environ.get("HERDR_SESSION") or "default"
        adapter = HerdrAdapter(session)
        pane = adapter.call("pane", "current", "--current")["pane"]
        ids = {key: identity(pane[key]) for key in
               ("pane_id", "tab_id", "workspace_id", "terminal_id")}
        if any(ids[k] != os.environ["HERDR_" + k.upper()]
               for k in ("pane_id", "workspace_id", "tab_id")):
            raise HerdrError("HERDR_PANEL_MISMATCH")
        proc = adapter.process_info(ids["pane_id"])
        # Server-local pane IDs can coincide across sessions. Verify ancestry as well.
        pid = os.getpid()
        while pid > 1 and pid != proc["shell_pid"]:
            pid = int(Path(f"/proc/{pid}/stat").read_text().rsplit(")", 1)[1].split()[1])
        if pid <= 1 or proc["pane_id"] != ids["pane_id"]:
            raise HerdrError("HERDR_PROCESS_MISMATCH")
        return {"session": session, **ids}
    except (OSError, KeyError, TypeError, IndexError, ValueError):
        raise HerdrError("HERDR_PANEL_UNVERIFIED") from None
