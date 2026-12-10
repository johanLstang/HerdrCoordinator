"""Bound the local CLI or test process group. External services have separate lifetimes."""

import math
import os
import signal
import subprocess
import time
from contextlib import suppress


def kill_group(process):
    # Call before reaping the leader: its PID cannot have been recycled.
    if process.returncode is None:
        with suppress(ProcessLookupError):
            os.killpg(process.pid, signal.SIGKILL)


def wait_for_exit(process, timeout):
    """Observe the group leader without releasing its PID before group cleanup."""
    deadline = time.monotonic() + timeout
    flags = os.WEXITED | os.WNOHANG | os.WNOWAIT
    while os.waitid(os.P_PID, process.pid, flags) is None:
        left = deadline - time.monotonic()
        if left <= 0:
            return False
        time.sleep(min(left, 0.02))
    return time.monotonic() <= deadline


def test_deadline_failure(operation, seconds):
    return {"failure": dict(
        code="TEST_DEADLINE_EXCEEDED", category="unknown_outcome",
        operation=operation.kind, run_id=operation.task_run_id or operation.epic_run_id,
        timeout_seconds=seconds, attempts=1,
        next_action="Inspect the worktree and test effects before requesting fresh verification.",
    )}


def run_command(
    argv, *, timeout, capture_output=False, check=False, input=None,
    finish_group=False, **options,
):
    if not math.isfinite(timeout) or timeout <= 0:
        raise ValueError("a finite positive process timeout is required")
    if capture_output:
        options.update(stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    if input is not None:
        options["stdin"] = subprocess.PIPE
    with subprocess.Popen(argv, start_new_session=True, **options) as process:
        try:
            if finish_group:
                # Test commands have no pipes. Observe exit without reaping, then
                # remove helpers left running even by a successful test leader.
                if not wait_for_exit(process, timeout):
                    raise subprocess.TimeoutExpired(argv, timeout)
                kill_group(process)
                process.wait()
                stdout = stderr = None
            else:
                stdout, stderr = process.communicate(input, timeout=timeout)
        except BaseException:
            kill_group(process)
            raise
        result = subprocess.CompletedProcess(argv, process.returncode, stdout, stderr)
        if check:
            result.check_returncode()
        return result
