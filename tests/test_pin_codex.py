import hashlib
import subprocess
import tomllib
from pathlib import Path

import pytest

from orchestrator.domain.codex_execution import CodexExecutionPolicy, ExecutionPolicyError
from orchestrator.pin_codex import provision


def test_pin_survives_global_replacement_and_checks_each_shell(tmp_path, monkeypatch):
    src = tmp_path / "codex"
    src.write_bytes(b"#!/bin/sh\necho 'codex-cli 1.2.3'\n")
    sha = hashlib.sha256(src.read_bytes()).hexdigest()
    root = tmp_path / "private 'env"
    run = provision(src, root, sha, "1.2.3")
    src.write_bytes(b"#!/bin/sh\nexit 12\n")
    src.chmod(0o755)
    monkeypatch.setenv("PATH", str(tmp_path) + ":/usr/bin")
    assert subprocess.check_output([run, "codex", "--version"]) == b"codex-cli 1.2.3\n"
    shell = Path(tomllib.loads((root / "herdr.toml").read_text())["terminal"]["default_shell"])
    assert subprocess.check_output(
        [shell], input=b"codex --version\nexit\n", stderr=subprocess.DEVNULL,
    ) == b"codex-cli 1.2.3\n"
    for access in ("read", "write"):
        policy = CodexExecutionPolicy.model_validate_json((root / f"{access}.json").read_bytes())
        assert policy.workspace_access == access
        policy.verify_files(tmp_path / "work")
    with pytest.raises(FileExistsError):
        provision(src, root, sha, "1.2.3")
    policy.helper.unlink()
    policy.helper.symlink_to(src)
    with pytest.raises(ExecutionPolicyError):
        policy.verify_files(tmp_path / "work")
    src.replace(policy.binary)
    assert subprocess.run([run, "true"]).returncode != 0
    assert subprocess.run([shell], stdin=subprocess.DEVNULL).returncode != 0


def test_reject_before_execution_or_publication(tmp_path):
    src = tmp_path / "codex"
    flag = tmp_path / "executed"
    src.write_text(f"#!/bin/sh\ntouch {flag}\necho 'codex-cli wrong'\n")
    with pytest.raises(ExecutionPolicyError):
        provision(src, tmp_path / "bad", "0" * 64, "1")
    assert not flag.exists()
    with pytest.raises(ValueError, match="unexpected Codex"):
        provision(src, tmp_path / "version", hashlib.sha256(src.read_bytes()).hexdigest(), "1")
    assert not (tmp_path / "version/run").exists()
