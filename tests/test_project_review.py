from uuid import uuid4

import pytest
from test_project_delivery import pilot  # noqa: F401
from test_project_start import git, repo  # noqa: F401
from test_project_team import host, team  # noqa: F401

from orchestrator.application import project_delivery as delivery
from orchestrator.application import project_review as review
from orchestrator.application.project_host import database
from orchestrator.application.project_order import OrderError


@pytest.fixture
def ready(pilot, monkeypatch):  # noqa: F811
    owner, board, line = pilot
    controller = delivery.Delivery(owner)

    def commit(member, instruction, bind, invoke):
        turn = str(uuid4())
        bind(turn)
        item = owner.queue.work(board.task["taskId"])
        invoke(turn, "working", {"correlation": item["correlation"]})
        invoke(turn, "write_file", dict(path="a.py", content="x = 1\n"))
        invoke(turn, "request_commit", {"key": item["key"]})

    monkeypatch.setattr(delivery, "run_turn", commit)
    monkeypatch.setattr(review, "verify", lambda *args: None)

    async def current(*args):
        return board.task

    monkeypatch.setattr(review, "fresh_task", current)
    result = controller.start(line)
    item = owner.queue.work(result["task"])
    member = owner.team.members["Worker-1"]
    report = dict(id=item["report_id"], status=review.READY, summary="Created a",
                  commit=item["commit"], files="a.py", tests="PASS")
    return owner, board, item, member, report


def test_receipt_reopened_after_lost_reply_and_review_once(ready, monkeypatch):
    owner, board, item, member, report = ready
    original = review.accept(owner, item, member, item["turn"], report)
    # Simulate closing the connection immediately before replying to the sender.
    owner.queue.close()
    with database(owner.project) as new:
        owner.queue = owner.team.slots.queue = new
        item = new.work(item["task"])
        assert review.accept(owner, item, member, item["turn"], report) == original
        with pytest.raises(OrderError, match="CONFLICT"):
            review.accept(owner, item, member, item["turn"], dict(report, summary="different"))
        event = new.next_event()
        calls = []

        def approve(coordinator, prompt, *args, **kwargs):
            assert coordinator is owner.team.members["Coordinator"]
            assert "+x = 1" in prompt
            calls.append(1)
            return dict(decision="APPROVED", criterion="0", note="Matches acceptance")

        monkeypatch.setattr(review, "run_turn", approve)
        result = review.review(owner, event, pytest.fail)
        assert review.review(owner, event, pytest.fail) == result
        assert calls == [1] and result["commit"] == item["commit"]
        assert owner.step(owner.stop).phase == "acked"
        assert owner.step(owner.stop) is None
        assert board.task["status"] == "InProgress"


@pytest.mark.parametrize("attack", ["sender", "turn", "file", "commit", "test", "revision"])
def test_untrusted_completion_cannot_trigger_review(ready, attack):
    owner, board, item, member, report = ready
    turn = item["turn"]
    if attack == "sender":
        member = owner.team.members["Worker-2"]
    if attack == "turn":
        turn = str(uuid4())
    if attack == "file":
        report["files"] = "elsewhere.py"
    if attack == "commit":
        report["commit"] = "1"*40
    if attack == "test":
        report["tests"] = "untested"
    if attack == "revision":
        item["revision"] += 1
    with pytest.raises(OrderError):
        review.accept(owner, item, member, turn, report)
    assert owner.queue.next_event() is None
    assert board.task["status"] == "InProgress"


@pytest.mark.parametrize("status", ["PROGRESS", "BLOCKED", "NEEDS_INPUT"])
def test_non_completion_does_not_start_review(ready, status):
    owner, board, item, member, report = ready
    report.update(status=status, commit="", files="", tests="")
    receipt = review.accept(owner, item, member, item["turn"], report)
    assert receipt == review.accept(owner, item, member, item["turn"], report)
    assert owner.queue.next_event() is None
    assert owner.queue.work(item["task"])["phase"] == (
        "COMMITTED" if status == "PROGRESS" else status
    )


def test_change_during_review_never_gets_approval(ready, monkeypatch):
    owner, board, item, member, report = ready
    review.accept(owner, item, member, item["turn"], report)

    def move(*args, **kwargs):
        git(review.checkout(owner, item).epic, "commit", "--allow-empty", "-m", "move")
        return dict(decision="APPROVED", criterion="0", note="stale")

    monkeypatch.setattr(review, "run_turn", move)
    with pytest.raises(OrderError, match="STALE_EPIC"):
        review.review(owner, owner.queue.next_event(), pytest.fail)
    assert owner.queue.work(item["task"])["phase"] == "REPORTED"


def test_report_failure_before_receipt_rolls_back_event(ready, monkeypatch):
    owner, _, item, member, report = ready
    queue = owner.queue

    def fail(_):
        raise ConnectionError

    with monkeypatch.context() as patch:
        patch.setattr(queue, "save_work", fail)
        with pytest.raises(ConnectionError):
            review.accept(owner, item, member, item["turn"], report)
    assert queue.next_event() is None
    assert queue.db.execute("SELECT COUNT(*) FROM reports").fetchone() == (0,)
    fresh = queue.work(item["task"])
    assert fresh["phase"] == "COMMITTED"
    receipt = review.accept(owner, fresh, member, fresh["turn"], report)
    assert review.accept(owner, fresh, member, fresh["turn"], report) == receipt
    assert queue.next_event().key == receipt["id"]
    assert queue.db.execute("SELECT COUNT(*) FROM reports").fetchone() == (1,)
