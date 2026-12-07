"""Linux process evidence collected during the original, profile-pinned Worker launch."""

import os
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from threading import Event

from orchestrator.adapters.herdr import HerdrError, process_stamp
from orchestrator.adapters.herdr_restart import empty_start_terminal
from orchestrator.adapters.processes import ProcessError, ProcessObserver


def _foreground_proof(herdr, cwd, shell):
    # The kernel records the controlling tty's foreground process group on the shell.
    proc = Path("/proc")
    stat = (proc / str(shell[0]) / "stat").read_text().rsplit(")", 1)[1].split()
    if stat[19] != shell[1] or stat[4] == "0" or stat[2] == stat[5]:
        return None
    group = int(stat[5])
    if group <= 0:
        return None
    policy = herdr.execution_policy
    args = herdr._configured_args(cwd)
    processes = ProcessObserver()
    records = processes.scan()
    for pid, row in records.items():
        if row["group"] != group:
            continue
        ancestor = row["parent"]
        while ancestor in records and ancestor != shell[0]:
            ancestor = records[ancestor]["parent"]
        if ancestor != shell[0]:
            continue
        path = proc / str(pid)
        if not (path / "exe").samefile(policy.binary):
            continue
        argv = [os.fsdecode(a) for a in (path / "cmdline").read_bytes().rstrip(b"\0").split(b"\0")]
        if argv[1:] != args or path.stat().st_uid != os.getuid():
            continue
        stamp = process_stamp(pid, argv, cwd)
        return processes.capture([{"pid": pid, "start_time": stamp}], shell[0])
    return None


def _watch(herdr, cwd, shell, finished):
    while not finished.is_set():
        try:
            proof = _foreground_proof(herdr, cwd, shell)
            if proof:
                return proof
        except (OSError, ValueError, IndexError, ProcessError, HerdrError):
            pass  # The foreground may change during a sample.
        finished.wait(0.04)
    return None


def observed_worker_start(herdr, operation, cwd):
    data = operation.result
    binding = data["binding"]
    try:
        before = empty_start_terminal(herdr, binding, data["label"], cwd)
    except HerdrError as exc:
        # A server outside the supported local Linux layout can still use the
        # ordinary launch; conflicting pane/ownership observations must fail closed.
        if exc.code not in {"RESTORE_SERVER_UNVERIFIED", "RESTORE_OBSERVATION_UNVERIFIED"}:
            raise
        herdr.start_agent(data["name"], binding["pane_id"], cwd)
        return None
    if before["terminal_id"] != binding["terminal_id"]:
        raise HerdrError("RUNTIME_PANE_CHANGED")
    stop = Event()
    with ThreadPoolExecutor(max_workers=1) as pool:
        observed = pool.submit(_watch, herdr, cwd, before["shell"], stop)
        try:
            herdr.start_agent(data["name"], binding["pane_id"], cwd)
        except HerdrError as exc:
            # Only a response from the server ends its launch request. A lost
            # transport could still have a delayed launch pending.
            if exc.code not in {"TIMEOUT", "AGENT_NOT_READY", "AGENT_BLOCKED"}:
                raise
        finally:
            stop.set()
        proof = observed.result()
    if proof:
        return dict(operation=operation.id, terminal=before, processes=proof)
    return None


def verify_worker_exit(herdr, operation, cwd):
    data = operation.result
    witness = data["first_launch"]
    proof = witness["processes"]
    try:
        inactive = (
            witness["operation"] == operation.id
            and proof["identities"]
            and proof["groups"]
            and ProcessObserver().inactive(proof)
        )
    except (OSError, KeyError, TypeError, ProcessError):
        inactive = False
    if not inactive:
        raise HerdrError("FIRST_WORKER_EXIT_UNVERIFIED")
    actual = empty_start_terminal(herdr, data["binding"], data["label"], cwd)
    if actual != witness["terminal"] or herdr.get_agent(data["name"]) is not None:
        raise HerdrError("FIRST_WORKER_TERMINAL_CHANGED")
    # Also reject an independently launched Codex in this worktree.
    root = Path(cwd)
    for path in Path("/proc").iterdir():
        if not path.name.isdigit():
            continue
        try:
            if path.stat().st_uid != os.getuid() or (path / "comm").read_text().strip() != "codex":
                continue
            argv = (path / "cmdline").read_bytes().split(b"\0")
            if os.fsencode(cwd) in argv:
                raise HerdrError("FIRST_WORKER_STILL_ACTIVE")
            current = Path(os.readlink(path / "cwd").removesuffix(" (deleted)"))
            if current.is_relative_to(root):
                raise HerdrError("FIRST_WORKER_STILL_ACTIVE")
        except (FileNotFoundError, ProcessLookupError):
            continue
        except OSError:
            raise HerdrError("FIRST_WORKER_EXIT_UNVERIFIED") from None
