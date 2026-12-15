"""Real local ELF/image evidence; these processes are not native Codex acceptance."""

import hashlib
import os
import select
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

from orchestrator.adapters.herdr import HerdrAdapter, HerdrError
from orchestrator.domain.codex_execution import CodexExecutionPolicy
from orchestrator.domain.codex_mcp_launch import CodexMCPLaunch


@pytest.fixture
def running_image(tmp_path, monkeypatch):
    compiler = shutil.which("cc")
    if sys.platform != "linux" or compiler is None:
        pytest.skip("Linux /proc and a local C compiler required")
    operator, work = tmp_path / "operator", tmp_path / "work"
    operator.mkdir()
    work.mkdir()
    source, binary = operator / "wait.c", operator / "codex"
    source.write_text(
        '#include <unistd.h>\nint main(void) { write(1, "R", 1); for (;;) pause(); }\n'
    )
    subprocess.run([compiler, str(source), "-o", str(binary)], check=True, capture_output=True)
    tools = operator / "tools"
    tools.mkdir(mode=0o700)
    helper = tools / "codex-linux-sandbox"
    helper.symlink_to(binary)
    policy = CodexExecutionPolicy(workspace_access="write", helper=helper, binary=binary,
                                  binary_sha256=hashlib.sha256(binary.read_bytes()).hexdigest())
    monkeypatch.setenv("HERDR_ENV", "1")
    adapter = HerdrAdapter("own", sandbox="workspace-write", execution_policy=policy,
                           mcp=CodexMCPLaunch(command=sys.executable, args=("/operator/host.py",)))
    argv = [str(binary), *adapter._launch_args(str(work))]
    proc = subprocess.Popen(argv, cwd=work, stdin=subprocess.DEVNULL,
                            stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
    binding = dict(workspace_id="w1", tab_id="w1:t1", pane_id="w1:p1", terminal_id="term1")
    agent = binding | dict(name="own", agent="codex", cwd=str(work), foreground_cwd=str(work),
                           interactive_ready=True, agent_status="done")
    info = dict(pane_id="w1:p1", foreground_processes=[
        dict(pid=proc.pid, argv=argv, cwd=str(work)),
    ])
    which = shutil.which
    monkeypatch.setattr("orchestrator.adapters.herdr.shutil.which",
                        lambda name: str(binary) if name == "codex" else which(name))
    monkeypatch.setattr(adapter, "process_info", lambda _: info)
    try:
        # Do not sample /proc during exec. Wait until the test ELF enters main.
        assert select.select([proc.stdout], [], [], 5)[0]
        assert proc.stdout.read(1) == b"R"
        before = adapter.verify_agent(agent, binding, str(work), "own")
        replacement = operator / "replacement"
        shutil.copyfile("/usr/bin/true", replacement)
        replacement.chmod(0o755)
        os.replace(replacement, binary)
        assert Path(f"/proc/{proc.pid}/exe").readlink().name.endswith("(deleted)")
        yield adapter, agent, binding, work, info, before
    finally:
        proc.stdout.close()
        proc.terminate()
        proc.wait(timeout=5)


def test_original_running_elf_remains_stop_verifiable_but_launch_resume_and_normal_reads_deny(
    running_image, monkeypatch,
):
    adapter, agent, binding, work, _, before = running_image
    with pytest.raises(HerdrError, match="FILES_UNVERIFIED"):
        adapter.verify_agent(agent, binding, str(work), "own")
    stopped = adapter.verify_agent_for_stop(agent, binding, str(work), "own")
    assert stopped == before
    calls = []
    monkeypatch.setattr(adapter, "call", lambda *a, **k: calls.append(a))
    for action in [lambda: adapter.start_agent("own", "w1:p1", str(work)),
                   lambda: adapter.resume_agent("own", "w1:p1", str(work),
                                                 "00000000-0000-4000-8000-000000000001")]:
        with pytest.raises(HerdrError, match="FILES_UNVERIFIED"):
            action()
    assert calls == []


@pytest.mark.parametrize("fault", ["image", "pid", "argv", "cwd", "pane", "session"])
def test_stop_image_does_not_replace_original_runtime_identity(running_image, fault):
    adapter, agent, binding, work, info, _ = running_image
    if fault == "image":
        adapter.execution_policy = adapter.execution_policy.model_copy(update={
            "binary_sha256": "0" * 64,
        })
    elif fault == "pid":
        info["foreground_processes"][0]["pid"] = os.getpid()
    elif fault == "argv":
        info["foreground_processes"][0]["argv"] = [
            *info["foreground_processes"][0]["argv"], "--unregistered",
        ]
    elif fault == "cwd":
        agent["foreground_cwd"] = "/foreign"
    elif fault == "pane":
        binding = binding | dict(pane_id="w2:p1")
    else:
        agent["agent_session"] = dict(source="herdr:codex", kind="id", value="invalid")
    with pytest.raises(HerdrError):
        adapter.verify_agent_for_stop(agent, binding, str(work), "own")
