"""Probe rejection checks; these are not evidence of a real SSH interruption."""

import copy
import hashlib
import json
import signal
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
