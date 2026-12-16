"""Publish only the selected GitHub repository and the two exact local refs."""

import json
import re
import subprocess
import time

from orchestrator.adapters.bounded_process import run_command
from orchestrator.adapters.git import GitError


def require(ok):
    if not ok:
        raise GitError("PR_OR_REMOTE_UNVERIFIED")


class PullRequest:
    def __init__(self, checkout, repository):
        require(re.fullmatch(r"[a-zA-Z0-9_-]+/[a-zA-Z0-9_-][a-zA-Z0-9_.-]*", repository))
        self.co, self.repo = checkout, repository
        self.check_remote()

    def check_remote(self):
        for args in ((), ("--push",)):
            urls = self.co.git.run("remote", "get-url", *args, "--all", "origin").splitlines()
            require(
                len(urls) == 1
                and urls[0].removesuffix(".git")
                in {
                    "https://github.com/" + self.repo,
                    "git@github.com:" + self.repo,
                }
            )

    def gh(self, *args):
        p = run_command(
            ["gh", "pr", *args, "--repo", self.repo],
            timeout=35,
            cwd=self.co.host.root,
            stdin=subprocess.DEVNULL,
            capture_output=True,
        )
        require(not p.returncode)
        return p.stdout.decode().strip()

    def remote(self, branch):
        self.check_remote()
        ref = "refs/heads/" + branch
        row = self.co.git.run("ls-remote", "--refs", "origin", ref).split()
        if not row:
            return None
        require(len(row) == 2 and row[1] == ref)
        return row[0]

    def publish(self, branch, before, sha):
        require(branch in {self.co.branch, self.co.target} and self.co.git.head(branch) == sha)
        remote = self.remote(branch)
        if remote == sha:
            return
        require(remote == before)
        self.co.git.run("push", "origin", sha + ":refs/heads/" + branch, writing=True)
        require(self.remote(branch) == sha)

    def lookup(self):
        rows = json.loads(
            self.gh(
                "list",
                "--state",
                "all",
                "--head",
                self.co.branch,
                "--base",
                self.co.target,
                "--json",
                "number,url,state,headRefOid,isCrossRepository",
            )
        )
        require(len(rows) <= 1)
        return rows[0] if rows else None

    def open(self, item):
        require(self.remote(self.co.target) == item["target_sha"])
        self.publish(self.co.branch, None, item["merge"])
        pr = self.lookup()
        if not pr:
            self.gh(
                "create",
                "--head",
                self.co.branch,
                "--base",
                self.co.target,
                "--title",
                "Herdr V2 pilot " + self.co.order.epic,
                "--body",
                "Verified task " + item["task"] + " at " + item["commit"],
            )
            pr = self.lookup()
        require(
            pr
            and pr["state"] == "OPEN"
            and not pr["isCrossRepository"]
            and pr["headRefOid"] == item["merge"]
        )
        return dict(number=pr["number"], url=pr["url"])

    def verify(self, item, *, merged=False):
        for _ in range(10):
            data = json.loads(
                self.gh(
                    "view",
                    str(item["pr"]["number"]),
                    "--json",
                    "state,isDraft,baseRefName,headRefName,headRefOid,mergeCommit,"
                    "isCrossRepository,mergeStateStatus,url,reviewDecision",
                )
            )
            require(
                data["url"] == item["pr"]["url"]
                and not data["isCrossRepository"]
                and data["headRefOid"] == item["merge"]
                and data["headRefName"] == self.co.branch
                and data["baseRefName"] == self.co.target
                and not data["isDraft"]
            )
            if merged:
                if data["state"] == "MERGED":
                    require(data["mergeCommit"]["oid"] == item["delivery"])
                    return
            elif data["mergeStateStatus"] != "UNKNOWN":
                require(
                    data["state"] == "OPEN"
                    and data["mergeStateStatus"] == "CLEAN"
                    and data["reviewDecision"] in {"", None, "APPROVED"}
                    and self.remote(self.co.target) == item["target_sha"]
                    and self.remote(self.co.branch) == item["merge"]
                )
                return
            time.sleep(1)
        raise GitError("PR_PENDING")
