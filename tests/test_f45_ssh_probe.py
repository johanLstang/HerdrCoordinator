"""Probe rejection checks; these are not evidence of a real SSH interruption."""

import copy
import hashlib
import json
import signal
import subprocess
import sys
from pathlib import Path

import native_f45_ssh_probe as probe
import pytest


def contexts():
    master = dict(pid=100, uid=0, name="sshd", start_time="1")
    child = dict(pid=200, uid=1000, name="sshd", start_time="2")
    return master, child


@pytest.mark.parametrize("fault", ["tty", "environment", "master", "connection"])
def test_unverified_ssh_is_rejected(fault):
    master, child = contexts()
    chain = [child, master]
    connection, tty, actual = "192.0.2.1 1234 192.0.2.2 22", "/dev/pts/4", "/dev/pts/4"
    if fault == "tty":
        actual = "/dev/pts/5"
    elif fault == "environment":
        connection = ""
    elif fault == "master":
        master["uid"] = 1000
    else:
        chain = [master]
    with pytest.raises(RuntimeError):
        probe.validate_context(connection, tty, actual, chain, 100)


@pytest.mark.parametrize("fault", ["abort", "boot", "pid", "connection"])
def test_reconnect_cannot_reuse_or_replace_original_evidence(fault):
    _, child = contexts()
    armed = dict(boot_id="boot", probe=dict(pid=300, start_time="3"),
                 context=dict(ssh_process=child))
    observed = probe.signal_record(armed, signal.SIGHUP)
    context = dict(ssh_process=dict(pid=201, start_time="4"))
    if fault == "abort":
        observed = probe.signal_record(armed, signal.SIGINT)
    elif fault == "boot":
        observed["boot_id"] = "other"
    elif fault == "pid":
        observed["start_time"] = "other"
    else:
        context = copy.deepcopy(armed["context"])
    with pytest.raises(RuntimeError):
        probe.verify_reconnect(armed, observed, context, "boot")
    assert observed["application_verified"] is False
    assert observed["transport_verified"] is False


def test_exclusive_evidence_preserves_existing_bytes(tmp_path):
    target = tmp_path / "evidence.json"
    probe.save(target, {"original": True})
    original = target.read_bytes()
    with pytest.raises(FileExistsError):
        probe.save(target, {"replacement": True})
    assert target.read_bytes() == original
    assert target.stat().st_mode & 0o777 == 0o600
    assert sorted(p.name for p in tmp_path.iterdir()) == ["evidence.json"]


def test_failed_flush_publishes_no_marker(tmp_path, monkeypatch):
    def failed_flush(_fd):
        raise OSError("controlled flush failure")

    monkeypatch.setattr(probe.os, "fsync", failed_flush)
    with pytest.raises(OSError, match="controlled flush failure"):
        probe.save(tmp_path / "signal.json", {"complete": True})
    assert not list(tmp_path.iterdir())


def test_empty_marker_is_reported_as_invalid_evidence(tmp_path):
    target = tmp_path / "signal.json"
    target.touch(mode=0o600)
    with pytest.raises(RuntimeError, match="SSH_EVIDENCE_JSON_INVALID"):
        probe.read_private(target)
    assert target.read_bytes() == b""


def test_repeated_real_signals_during_flush_preserve_first_observation(tmp_path):
    # Controlled local child only. It has no SSH/native acceptance authority.
    code = r'''
import importlib.util, os, signal, sys
from pathlib import Path
spec = importlib.util.spec_from_file_location("probe", sys.argv[1])
p = importlib.util.module_from_spec(spec)
spec.loader.exec_module(p)
target = Path(sys.argv[2])
armed = dict(probe=p.process(os.getpid()), boot_id="controlled-test-boot")
original = os.fsync
def interrupted_flush(fd):
    os.kill(os.getpid(), signal.SIGHUP)
    os.kill(os.getpid(), signal.SIGTERM)
    original(fd)
p.os.fsync = interrupted_flush
def finish(signum, _frame):
    p.finish_signal(armed, target, signum)
for signum in (signal.SIGHUP, signal.SIGTERM):
    signal.signal(signum, finish)
os.kill(os.getpid(), signal.SIGHUP)
raise RuntimeError("signal handler failed to exit")
'''
    result = subprocess.run([sys.executable, "-B", "-c", code, probe.__file__, str(tmp_path)],
                            capture_output=True, text=True, timeout=10)
    assert result.returncode == 128 + signal.SIGHUP, result.stderr
    observed = probe.read_private(tmp_path / "signal.json")
    assert observed["signal_name"] == "SIGHUP"
    assert observed["stage"] == "SIGNAL_OBSERVED"
    assert observed["application_verified"] is False
    assert observed["transport_verified"] is False
    assert sorted(p.name for p in tmp_path.iterdir()) == ["signal.json"]


def test_failed_ssh_check_creates_no_arm_evidence(tmp_path, monkeypatch):
    config = tmp_path / "config.json"
    config.write_text("{}")
    target = tmp_path / "ssh-evidence" / "trial"
    plan = tmp_path / "plan.json"
    probe.save(plan, dict(
        source_sha256=hashlib.sha256(Path(probe.__file__).read_bytes()).hexdigest(),
        configuration=str(config), configuration_sha256=hashlib.sha256(b"{}").hexdigest(),
        boot_id=Path("/proc/sys/kernel/random/boot_id").read_text().strip(),
        evidence_directory=str(target),
    ))

    def reject():
        raise RuntimeError("SSH_PROCESS_CHAIN_UNVERIFIED")

    monkeypatch.setattr(probe, "ssh_context", reject)
    with pytest.raises(RuntimeError, match="SSH_PROCESS_CHAIN_UNVERIFIED"):
        probe.arm(plan)
    assert not target.exists()
    assert json.loads(plan.read_text())["evidence_directory"] == str(target)
