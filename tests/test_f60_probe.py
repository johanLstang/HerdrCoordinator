"""Assignment/transport checks independent of the opt-in four-agent Pi run."""

from types import SimpleNamespace
from uuid import uuid4

import pytest
from native_f60_probe import Slot


def test_f60_rejects_stale_session_transport_turn_and_misrouted_writes(tmp_path):
    slot = Slot()
    worker = SimpleNamespace(session=str(uuid4()))
    other = SimpleNamespace(session=worker.session)
    first, second = str(uuid4()), str(uuid4())
    call = dict(threadId=worker.session, turnId=first, tool="probe_event", arguments={"code": "A"})
    assert not slot.accept(worker, call)
    slot.assign(worker, first, "A", tmp_path)
    with pytest.raises(RuntimeError, match="busy"):
        slot.assign(other, second, "B", tmp_path)
    assert not slot.accept(other, call)
    for invalid in [
        {"threadId": str(uuid4())}, {"turnId": second}, {"tool": "other"},
        {"arguments": {"code": "A", "path": "../B"}}, {"arguments": {"code": "B"}},
    ]:
        assert not slot.accept(worker, call | invalid)
    assert not list(tmp_path.iterdir())
    assert slot.accept(worker, call)
    assert not slot.accept(worker, call)
    slot.assign(worker, second, "A", tmp_path)
    assert not slot.accept(worker, call)
    assert slot.accept(worker, call | {"turnId": second})
    assert sorted(p.stem for p in tmp_path.iterdir()) == sorted([first, second])


def test_f60_does_not_follow_existing_link(tmp_path):
    worker = SimpleNamespace(session=str(uuid4()))
    slot = Slot()
    turn = str(uuid4())
    other = tmp_path / "existing"
    other.write_text("unchanged")
    (tmp_path / f"{turn}.txt").symlink_to(other)
    slot.assign(worker, turn, "A", tmp_path)
    call = dict(threadId=worker.session, turnId=turn, tool="probe_event", arguments={"code": "A"})
    with pytest.raises(FileExistsError):
        slot.accept(worker, call)
    assert other.read_text() == "unchanged"
    assert not slot.accept(worker, call)
