import pytest
from test_project_delivery import pilot  # noqa: F401
from test_project_review import ready  # noqa: F401
from test_project_start import git, repo  # noqa: F401
from test_project_team import host, team  # noqa: F401

from orchestrator.adapters.git import GitError, MergeIntent
from orchestrator.application import project_delivery as delivery
from orchestrator.application import project_integration as integration
from orchestrator.application import project_review as review
from orchestrator.application.project_order import OrderError


class Remote:
    def __init__(self, base):
        self.target, self.count = base, 0

    def remote(self, branch):
        return self.target

    def open(self, item):
        self.count += 1
        assert item["merge"] == item["merge_tested"]
        return {"number": 1, "url": "local:1"}

    def publish(self, target, base, merged):
        assert self.target in {base, merged}
        self.target = merged

    def verify(self, item, *, merged=False):
        assert self.target == (item["delivery"] if merged else item["target_sha"])


@pytest.fixture
def approved(ready, monkeypatch):  # noqa: F811
    owner, board, item, member, report = ready
    review.accept(owner, item, member, item["turn"], report)
    remote = Remote(item["base"])

    def approve(coordinator, prompt, *args, **kwargs):
        assert coordinator is owner.team.members["Coordinator"]
        assert "+x = 1" in prompt
        return dict(decision="APPROVED", criterion="0", note="Matches acceptance")

    monkeypatch.setattr(review, "run_turn", approve)
    monkeypatch.setattr(integration, "run_turn", approve)
    monkeypatch.setattr(integration, "verify", lambda *args: None)
    monkeypatch.setattr(integration, "PullRequest", lambda *_: remote)
    monkeypatch.setattr(integration, "operator_connection", delivery.operator_connection)
    monkeypatch.setattr(owner.team, "confirm_inactive", lambda slot: True)
    owner.step(owner.stop)
    return owner, board, item["task"], remote


@pytest.mark.parametrize("cut", ["before_git", "after_git", "before_task_write",
                                 "after_task_write", "before_final_write", "after_final_write",
                                 "none"])
def test_real_main_two_merges_and_recovery(approved, monkeypatch, cut):
    owner, board, task, remote = approved
    service = integration.Integration(owner, task, "org/project")
    actual_merge = service.git.merge_commit
    actual_write = board.write

    def interrupt(path, intent):
        if cut == "after_git":
            actual_merge(path, intent)
        raise ConnectionError

    async def lose_reply(kind, request):
        if ((cut == "before_task_write" and kind == "update_task_status")
                or (cut == "before_final_write" and kind == "update_epic_status")):
            raise ConnectionError
        await actual_write(kind, request)
        if ((cut == "after_task_write" and kind == "update_task_status")
                or (cut == "after_final_write" and kind == "update_epic_status")):
            raise ConnectionError

    if cut != "none":
        if cut.endswith("_git"):
            monkeypatch.setattr(service.git, "merge_commit", interrupt)
        else:
            monkeypatch.setattr(board, "write", lose_reply)
        with pytest.raises(ConnectionError):
            service.deliver()
        monkeypatch.setattr(board, "write", actual_write)
        service = integration.Integration(owner, task, "org/project")
    result = service.deliver()
    assert result["phase"] == "DONE"
    assert integration.Integration(owner, task, "org/project").deliver() == result
    assert board.task["status"] == board.epic["status"] == "Done"
    assert board.writes.count("update_task_status") == board.writes.count("update_epic_status") == 2
    assert remote.count == 1
    assert owner.team.slots.get(1).run is None
    item = owner.queue.work(task)
    assert service.git.parents(result["merge"]) == (item["base"], item["commit"])
    assert service.git.parents(result["delivery"]) == (item["target_sha"], result["merge"])
    assert service.git.head("main") == item["delivery_tested"] == remote.target
    assert git(owner.root, "rev-list", "--merges", "--count", "HEAD").stdout.strip() == "2"


@pytest.mark.parametrize("attack", ["task", "epic", "target", "worker"])
def test_stale_or_self_approval_never_merges(approved, attack):
    owner, board, task, remote = approved
    service = integration.Integration(owner, task, "org/project")
    if attack == "worker":
        item = service.item
        item["reviews"][item["report_id"]]["reviewer"] = item["session"]
    else:
        path = {"task": service.co.path, "epic": service.co.epic, "target": owner.root}[attack]
        git(path, "commit", "--allow-empty", "-m", "stale")
    with pytest.raises((GitError, OrderError)):
        service.deliver()
    assert board.task["status"] == "InProgress"
    assert remote.count == 0


def test_v2_target_requires_registration_and_never_weakens_v1():
    params = ("feature/epic-id", "pilot/version", "a"*40, "b"*40, "operation")
    intent = MergeIntent("merge_epic_to_target", *params)
    intent.validate_direction("pilot/version")
    for target in (None, "main", "other"):
        with pytest.raises(GitError):
            intent.validate_direction(target)
    with pytest.raises(GitError):
        MergeIntent("merge_epic_to_main", *params).validate_direction("pilot/version")
