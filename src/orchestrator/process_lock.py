"""Ordered single-host ownership. Lock files are stable inodes, never expiring leases."""

import asyncio
import fcntl
import hashlib
import json
import os
import threading
import time
from contextlib import contextmanager
from contextvars import ContextVar
from dataclasses import dataclass
from enum import IntEnum


class Level(IntEnum):
    RECOVERY = 1
    PROJECT = 2
    SCHEDULER = 3
    TASK = 4
    ATTENTION = 5
    REPOSITORY = 6
    EPIC_REGISTRATION = 7
    BOARD = 8


class OwnershipError(RuntimeError):
    """The calling execution context no longer owns this operation."""


_stack = ContextVar("process_lock_stack", default=())
# Map each open descriptor to its unique acquisition, including pending contenders.
_open = {}
_registry = threading.Lock()


def _after_fork():
    # Drop only the child's copies. LOCK_UN would also unlock the parent's description.
    for fd in _open:
        os.close(fd)
    _open.clear()
    _registry.release()


os.register_at_fork(before=_registry.acquire, after_in_parent=_registry.release,
                    after_in_child=_after_fork)


def _current_task():
    try:
        return asyncio.current_task()
    except RuntimeError:  # Ordinary synchronous caller, no running event loop.
        return None


@dataclass(eq=False, frozen=True)
class Owner:
    level: Level
    fd: int
    pid: int
    thread: int
    task: object

    def check(self):
        if (self not in _stack.get() or _open.get(self.fd) is not self
                or self.pid != os.getpid() or self.thread != threading.get_ident()
                or (self.task is not None and self.task is not _current_task())):
            raise OwnershipError("PROCESS_LOCK_OWNER_EXPIRED")


def check_ownership():
    for owner in _stack.get():
        owner.check()


def git_lock_fds():
    """An in-flight Git command keeps the repository excluded if its caller is killed."""
    check_ownership()
    return tuple(owner.fd for owner in _stack.get() if owner.level == Level.REPOSITORY)


def task_lock(sqlite_path, project_id, task_id, *, busy, unavailable):
    identity = json.dumps([project_id, task_id], separators=(",", ":")).encode()
    key = hashlib.sha256(identity).hexdigest()
    return process_lock(f"{sqlite_path}.task-start-{key}.lock", Level.TASK,
                        busy=busy, unavailable=unavailable)


@contextmanager
def process_lock(path, level, *, busy, unavailable, wait=0):
    check_ownership()
    stack = _stack.get()
    if stack and level <= stack[-1].level:
        # Keep the existing public busy contract, including recursive acquisition.
        raise busy
    try:
        with _registry:
            fd = os.open(path, os.O_CREAT | os.O_RDWR | os.O_NOFOLLOW, 0o600)
            _open[fd] = None
    except OSError:
        raise unavailable from None
    pid = os.getpid()
    try:
        deadline = time.monotonic() + wait
        while True:
            try:
                fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
                break
            except BlockingIOError:
                remaining = deadline - time.monotonic()
                if remaining <= 0:
                    raise busy from None
                time.sleep(min(remaining, 0.05))
            except OSError:
                raise unavailable from None
        owner = Owner(level, fd, pid, threading.get_ident(), _current_task())
        _open[fd] = owner
        reset = _stack.set((*stack, owner))
        try:
            yield owner
        finally:
            _stack.reset(reset)
    finally:
        if os.getpid() == pid:
            with _registry:
                del _open[fd]
                os.close(fd)
