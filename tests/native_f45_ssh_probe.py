"""Manual SSH transport evidence only; never stops Herdr, agents or the machine.

Run the frozen copy in an interactive SSH terminal. A genuine SSH process chain
and TTY are required. SIGHUP and reconnect markers are observations; application
state must still be compared independently before any test can pass.
"""

import hashlib
import ipaddress
import json
import os
import signal
import stat
import sys
import tempfile
from datetime import UTC, datetime
from pathlib import Path


def now():
    return datetime.now(UTC).isoformat()


def read_private(path):
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW)
    try:
        info = os.fstat(fd)
        if (not stat.S_ISREG(info.st_mode) or info.st_uid != os.getuid()
                or info.st_mode & 0o077 or info.st_size > 1 << 20):
            raise RuntimeError("SSH_EVIDENCE_FILE_UNSAFE")
        with os.fdopen(os.dup(fd)) as stream:
            try:
                return json.load(stream)
            except json.JSONDecodeError:
                raise RuntimeError("SSH_EVIDENCE_JSON_INVALID") from None
    finally:
        os.close(fd)


def save(path, value):
    # Publish only complete, flushed JSON. A failed/interrupted write must never
    # leave an empty final marker, and an existing marker must remain untouched.
    data = (json.dumps(value, indent=2) + "\n").encode()
    fd, temporary = tempfile.mkstemp(prefix="." + path.name + ".", dir=path.parent)
    try:
        with os.fdopen(fd, "wb") as stream:
            stream.write(data)
            stream.flush()
            os.fsync(stream.fileno())
        os.link(temporary, path, follow_symlinks=False)
    finally:
        os.unlink(temporary)
    parent = os.open(path.parent, os.O_RDONLY | os.O_DIRECTORY)
    try:
        os.fsync(parent)
    finally:
        os.close(parent)


def process(pid):
    root = Path("/proc") / str(pid)
    fields = (root / "stat").read_text().rsplit(")", 1)[1].split()
    return dict(pid=pid, parent=int(fields[1]), start_time=fields[19],
                name=(root / "comm").read_text().strip(), uid=root.stat().st_uid)


def validate_context(connection, tty, actual_tty, chain, master):
    parts = connection.split()
    if (len(parts) != 4 or not tty or actual_tty != tty
            or not tty.startswith("/dev/pts/")):
        raise RuntimeError("INTERACTIVE_SSH_REQUIRED")
    try:
        ipaddress.ip_address(parts[0])
        ipaddress.ip_address(parts[2])
        if any(not 1 <= int(parts[i]) <= 65535 for i in (1, 3)):
            raise ValueError
    except ValueError:
        raise RuntimeError("SSH_CONNECTION_INVALID") from None
    roots = [p for p in chain if p["pid"] == master and p["uid"] == 0
             and p["name"] in {"sshd", "sshd-session"}]
    connections = [p for p in chain if p["pid"] != master
                   and p["name"] in {"sshd", "sshd-session"}]
    if len(roots) != 1 or not connections:
        raise RuntimeError("SSH_PROCESS_CHAIN_UNVERIFIED")
    return dict(connection=parts, tty=tty, ssh_process=connections[0],
                ssh_master=roots[0], process_chain=chain)


def ssh_context():
    path = Path("/run/sshd.pid")
    info = path.stat()
    if info.st_uid != 0 or info.st_mode & 0o022 or path.is_symlink():
        raise RuntimeError("SSH_MASTER_UNVERIFIED")
    master = int(path.read_text().strip())
    chain, pid = [], os.getpid()
    for _ in range(64):
        if pid <= 1:
            break
        item = process(pid)
        chain.append(item)
        if pid == master:
            break
        pid = item["parent"]
    try:
        tty = os.ttyname(sys.stdin.fileno())
    except OSError:
        raise RuntimeError("INTERACTIVE_SSH_REQUIRED") from None
    return validate_context(os.environ.get("SSH_CONNECTION", ""),
                            os.environ.get("SSH_TTY", ""), tty, chain, master)


def load_plan(path):
    plan = read_private(path)
    if hashlib.sha256(Path(__file__).read_bytes()).hexdigest() != plan["source_sha256"]:
        raise RuntimeError("SSH_PROBE_SOURCE_CHANGED")
    if hashlib.sha256(Path(plan["configuration"]).read_bytes()).hexdigest() != plan[
        "configuration_sha256"
    ]:
        raise RuntimeError("SSH_TEST_CONFIGURATION_CHANGED")
    if Path("/proc/sys/kernel/random/boot_id").read_text().strip() != plan["boot_id"]:
        raise RuntimeError("SSH_TEST_BOOT_CHANGED")
    target = Path(plan["evidence_directory"])
    if target.parent != path.parent / "ssh-evidence" or target.is_symlink():
        raise RuntimeError("SSH_EVIDENCE_PATH_INVALID")
    return plan, target


def signal_record(armed, signum):
    return dict(version=1, recorded_at=now(), signal=int(signum),
                signal_name=signal.Signals(signum).name, pid=armed["probe"]["pid"],
                start_time=armed["probe"]["start_time"], boot_id=armed["boot_id"],
                stage="SIGNAL_OBSERVED" if signum == signal.SIGHUP else "ABORTED",
                transport_verified=False, application_verified=False)


def finish_signal(armed, target, signum):
    # Disconnect can signal both the process group and its shell. Block repeated
    # terminal signals before file I/O so another handler cannot interrupt it.
    terminal_signals = (signal.SIGHUP, signal.SIGTERM, signal.SIGINT, signal.SIGALRM)
    signal.pthread_sigmask(signal.SIG_BLOCK, terminal_signals)
    for terminal_signal in terminal_signals:
        signal.signal(terminal_signal, signal.SIG_IGN)
    save(target / "signal.json", signal_record(armed, signum))
    raise SystemExit(128 + signum)


def arm(path):
    plan, target = load_plan(path)
    context = ssh_context()  # No evidence directory if this is not genuine SSH.
    target.mkdir(mode=0o700)
    armed = dict(version=1, stage="ARMED_OBSERVATION_ONLY", recorded_at=now(),
                 boot_id=plan["boot_id"], plan_sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
                 probe=process(os.getpid()), context=context)
    save(target / "armed.json", armed)

    def finish(signum, _frame):
        finish_signal(armed, target, signum)

    for signum in (signal.SIGHUP, signal.SIGTERM, signal.SIGINT, signal.SIGALRM):
        signal.signal(signum, finish)
    signal.alarm(1800)
    print("ARMED. Keep this SSH terminal open. Tell Codex: armed.", flush=True)
    print("Wait for the disconnect instruction; do not reboot.", flush=True)
    while True:
        signal.pause()


def same_identity(before, current):
    return before["pid"] == current["pid"] and before["start_time"] == current["start_time"]


def verify_reconnect(armed, observed, context, boot_id):
    if observed["stage"] != "SIGNAL_OBSERVED" or observed["signal"] != signal.SIGHUP:
        raise RuntimeError("SSH_HANGUP_NOT_OBSERVED")
    if (boot_id != armed["boot_id"] or observed["boot_id"] != boot_id
            or not same_identity(armed["probe"], observed)):
        raise RuntimeError("SSH_EVIDENCE_IDENTITY_CHANGED")
    if same_identity(armed["context"]["ssh_process"], context["ssh_process"]):
        raise RuntimeError("NEW_SSH_CONNECTION_REQUIRED")


def after(path):
    plan, target = load_plan(path)
    context = ssh_context()
    armed, observed = read_private(target / "armed.json"), read_private(target / "signal.json")
    if armed["plan_sha256"] != hashlib.sha256(path.read_bytes()).hexdigest():
        raise RuntimeError("SSH_PLAN_CHANGED")
    verify_reconnect(armed, observed, context, plan["boot_id"])
    for identity in (armed["probe"], armed["context"]["ssh_process"]):
        try:
            current = process(identity["pid"])
        except FileNotFoundError:
            continue
        if same_identity(identity, current):
            raise RuntimeError("ORIGINAL_SSH_PROCESS_STILL_PRESENT")
    save(target / "reconnected.json", dict(
        version=1, stage="RECONNECTED_APPLICATION_COMPARISON_REQUIRED", recorded_at=now(),
        boot_id=plan["boot_id"], context=context, transport_verified=True,
        application_verified=False,
    ))
    print("RECONNECTED. Tell Codex: reconnected. Application checks still remain.", flush=True)


if __name__ == "__main__":
    if len(sys.argv) not in {2, 3} or len(sys.argv) == 3 and sys.argv[2] != "--after":
        raise SystemExit("Usage: ssh-probe PLAN [--after]")
    path = Path(sys.argv[1]).absolute()
    try:
        after(path) if len(sys.argv) == 3 else arm(path)
    except (OSError, ValueError, RuntimeError) as error:
        code = str(error) if isinstance(error, RuntimeError) else "SSH_PROBE_OBSERVATION_FAILED"
        raise SystemExit(code) from None
