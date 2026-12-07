"""Read-only Linux observations for planned restarts of a named local Herdr server."""

import hashlib
import json
import os
import shutil
import subprocess
from pathlib import Path
from uuid import UUID

from orchestrator.adapters.herdr import HerdrError, identity, process_stamp


def machine_identity():
    machine = Path("/etc/machine-id").read_text().strip()
    if len(machine) != 32 or not all(c in "0123456789abcdef" for c in machine):
        raise HerdrError("MACHINE_ID_UNVERIFIED")
    return dict(
        machine_sha256=hashlib.sha256(machine.encode()).hexdigest(),
        boot_id=str(UUID(Path("/proc/sys/kernel/random/boot_id").read_text().strip())),
    )


def process_exists(identity_pair):
    pid, stamp = identity_pair
    try:
        return Path(f"/proc/{int(pid)}/stat").read_text().rsplit(")", 1)[1].split()[19] == stamp
    except (FileNotFoundError, ProcessLookupError):
        return False


def _check_local_codex(session_id):
    # A directly resumed Codex may live outside a named Herdr pane. Check its
    # resume argv and open rollout journal, including interactively selected SIDs.
    suffix = "-" + str(UUID(session_id)) + ".jsonl"
    for proc in Path("/proc").iterdir():
        if not proc.name.isdigit():
            continue
        try:
            if proc.stat().st_uid != os.getuid() or (proc / "comm").read_text().strip() != "codex":
                continue
            if os.fsencode(session_id) in (proc / "cmdline").read_bytes().split(b"\0"):
                raise HerdrError("RESTORE_SESSION_OWNERSHIP_UNCERTAIN")
            for fd in (proc / "fd").iterdir():
                try:
                    if os.readlink(fd).removesuffix(" (deleted)").endswith(suffix):
                        raise HerdrError("RESTORE_SESSION_OWNERSHIP_UNCERTAIN")
                except FileNotFoundError:
                    continue
        except (FileNotFoundError, ProcessLookupError):
            continue


def _check_sessions(herdr, session_id):
    _check_local_codex(session_id)
    raw = subprocess.check_output(
        ["herdr", "session", "list", "--json"], timeout=10, stderr=subprocess.DEVNULL
    )
    sessions = json.loads(raw)["sessions"]
    running = {s["name"] for s in sessions if s["running"]}
    if herdr.server_session not in running:
        raise HerdrError("RESTORE_SERVER_MISSING")
    for server in running:
        raw = subprocess.check_output(
            ["herdr", "--session", identity(server), "agent", "list"],
            timeout=10,
            stderr=subprocess.DEVNULL,
        )
        for agent in json.loads(raw)["result"]["agents"]:
            if agent["agent"] == "codex":
                native = agent.get("agent_session") or {}
                try:
                    other_sid = UUID(native["value"])
                except (KeyError, AttributeError, TypeError, ValueError):
                    raise HerdrError("RESTORE_SESSION_OWNERSHIP_UNCERTAIN") from None
                if (
                    native.get("agent") != "codex"
                    or native.get("kind") != "id"
                    or native.get("source") != "herdr:codex"
                    or other_sid == UUID(session_id)
                ):
                    raise HerdrError("RESTORE_SESSION_OWNERSHIP_UNCERTAIN")


def empty_terminal(herdr, binding, label, cwd, session_id):
    if not session_id:
        raise HerdrError("RESTORE_SESSION_OWNERSHIP_UNCERTAIN")
    return _empty_terminal(herdr, binding, label, cwd, session_id)


def empty_start_terminal(herdr, binding, label, cwd):
    """For an initial launch that has no registered Codex session yet."""
    return _empty_terminal(herdr, binding, label, cwd, None)


def _empty_terminal(herdr, binding, label, cwd, session_id):
    """Match saved layout, kernel shell and the actual server supervising that shell."""
    try:
        panes = herdr.call("pane", "list", "--workspace", binding["workspace_id"])["panes"]
        workspaces = herdr.call("workspace", "list")["workspaces"]
        matches = [w["workspace_id"] for w in workspaces if w["label"] == label]
        if matches != [binding["workspace_id"]]:
            raise HerdrError("RESTORE_WORKSPACE_CHANGED")
        (pane,) = [p for p in panes if p["pane_id"] == binding["pane_id"]]
        if any(pane[k] != binding[k] for k in ("workspace_id", "tab_id", "pane_id")) or (
            pane["cwd"] != cwd or pane["foreground_cwd"] != cwd or pane.get("agent")
        ):
            raise HerdrError("RESTORE_PANE_CHANGED")
        info = herdr.process_info(binding["pane_id"])
        (foreground,) = info["foreground_processes"]
        pid = info["shell_pid"]
        if (
            info["pane_id"] != binding["pane_id"]
            or foreground["pid"] != pid
            or foreground["cwd"] != cwd
        ):
            raise HerdrError("RESTORE_PANE_OCCUPIED")
        shell_stamp = process_stamp(pid, foreground["argv"], cwd)
        fields = Path(f"/proc/{pid}/stat").read_text().rsplit(")", 1)[1].split()
        server = Path("/proc") / fields[1]
        argv = (server / "cmdline").read_bytes().rstrip(b"\0").split(b"\0")
        if (
            server.stat().st_uid != os.getuid()
            or not (server / "exe").samefile(shutil.which("herdr"))
            or argv[1:] != [b"--session", os.fsencode(herdr.server_session), b"server"]
        ):
            raise HerdrError("RESTORE_SERVER_UNVERIFIED")
        stamp = (server / "stat").read_text().rsplit(")", 1)[1].split()[19]
        if session_id is not None:
            _check_sessions(herdr, session_id)
        final_pane = herdr.pane(binding["pane_id"])
        final_info = herdr.process_info(binding["pane_id"])
        if (
            any(
                final_pane.get(k) != pane.get(k)
                for k in (
                    "workspace_id",
                    "tab_id",
                    "pane_id",
                    "terminal_id",
                    "cwd",
                    "foreground_cwd",
                    "agent",
                )
            )
            or final_info["pane_id"] != binding["pane_id"]
            or final_info["shell_pid"] != pid
            or [p["pid"] for p in final_info["foreground_processes"]] != [pid]
            or process_stamp(pid, foreground["argv"], cwd) != shell_stamp
        ):
            raise HerdrError("RESTORE_OBSERVATION_CHANGED")
        return dict(
            terminal_id=identity(pane["terminal_id"]),
            shell=[pid, shell_stamp],
            server=[int(server.name), stamp],
            **machine_identity(),
        )
    except (OSError, KeyError, TypeError, ValueError, IndexError, subprocess.SubprocessError):
        raise HerdrError("RESTORE_OBSERVATION_UNVERIFIED") from None
