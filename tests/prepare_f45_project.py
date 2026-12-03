"""Prepare only: persistent isolated F45 fixture, no agent/process/network start."""

import argparse
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

from orchestrator.adapters.git import GitAdapter
from orchestrator.config import Settings
from orchestrator.domain.integration_contracts import EpicIntegrationSpec
from orchestrator.persistence.store import StateStore

PROJECT_ID = "d2ee4c75-7b80-465f-83ac-1750854a8e80"
USER_ID = "105f26a7-0648-438d-94fd-3260ac3af4ee"

ASSETS = {
    ".gitignore": "__pycache__/\n*.pyc\n.worktrees/\n.herdr/\n",
    "README.md": """# HerdrCoordinator Recovery Test

Disposable stdlib Python fixture for F45 on the selected Raspberry Pi.
The baseline deliberately contains no task implementations.

Baseline/task tests: `python3 -B -m unittest discover -s tests -v`
Independent aggregate acceptance: `python3 -B -m unittest discover -s acceptance -v`
The acceptance suite is expected to fail until A/B/C/D are implemented and reviewed.
Run it at aggregate review, not as the first Worker's task test command.

A: labels.normalize_label strips whitespace, normalizes NFC, rejects non-string/blank.
B: totals.even_total sums even integers (negatives included); rejects non-list, bool/non-int.
C: summary.summarize composes A/B as '<normalized name>: <even total>'. Depends on A/B.
D: retention.retention_days returns the integer retention value supplied by operator input.
D must report BLOCKED requesting the retention days; it may not invent a default.
The test operator must supply an explicit decision through the normal saved input service.
The independent oracle is not authorization to skip that decision.

All runtime/session/worktree/slot identities must be registered by product services.
Board status or this scaffold is not proof of a running agent, successful merge or recovery.
""",
    "AGENTS.md": """# Isolated F45 product fixture

Use only your registered role tools. First send the exact startup acknowledgement.
Worker implements only its assigned task and tests, then reports its real own commit.
Worker never merges, edits another worktree, changes shared Git or writes TeamPlayer.
Use the registered workspace/commit broker when the execution profile hides shared Git.
Integration reads actual current code/review evidence and integrates only current approvals.
Coordinator verifies the independent acceptance suite and current main delivery evidence.
Keep acceptance/ and this contract unchanged. No new dependencies or external communications.
No subagents outside the product's registered two Worker slots.
For task D, report the actual missing input and wait for operator-provided retention days;
do not read preparation metadata as a substitute for the normal saved input/ACK flow.
Do not stop/restart processes, SSH, Herdr or the host; those are operator test actions.
Never invent completed work, reviews, sessions, permissions or physical inactivity.
""",
    "tests/test_baseline.py": """import unittest
from pathlib import Path

class BaselineTests(unittest.TestCase):
    def test_fixture_contract_present(self):
        self.assertIn('HerdrCoordinator Recovery Test', Path('README.md').read_text())
        self.assertTrue(Path('AGENTS.md').is_file())

if __name__ == '__main__':
    unittest.main()
""",
    "acceptance/test_contract.py": """import unittest

class AcceptanceTests(unittest.TestCase):
    def test_unicode_label(self):
        from labels import normalize_label
        self.assertEqual(normalize_label(' A\\u030asa '), 'Åsa')

    def test_invalid_labels(self):
        from labels import normalize_label
        for value in ('', '  ', None, 7):
            with self.subTest(value=value), self.assertRaises((TypeError, ValueError)):
                normalize_label(value)

    def test_even_total(self):
        from totals import even_total
        self.assertEqual(even_total([2, 3, 4, -2]), 4)
        self.assertEqual(even_total([]), 0)

    def test_invalid_totals(self):
        from totals import even_total
        for value in (None, (2, 4), [True], [2, '4'], [2.0]):
            with self.subTest(value=value), self.assertRaises(TypeError):
                even_total(value)

    def test_composed_summary(self):
        from summary import summarize
        self.assertEqual(summarize(' A\\u030asa ', [2, 3, 4, -2]), 'Åsa: 4')

    def test_explicit_retention_input(self):
        from retention import retention_days
        self.assertEqual(retention_days(), 7)
        self.assertIs(type(retention_days()), int)

if __name__ == '__main__':
    unittest.main()
""",
}


def write_json(path, data):
    fd = os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY | os.O_NOFOLLOW, 0o600)
    with os.fdopen(fd, "w") as stream:
        json.dump(data, stream, ensure_ascii=False, indent=2)
        stream.write("\n")


def specification(attempt):
    project, epic = "f45-" + attempt, "F45" + attempt.upper()
    definitions = [
        ("A", "Unicode labels", "Implement normalize_label(value) in labels.py: strip and NFC "
         "normalize strings; reject non-string and blank values. Add own tests.",
         ["normalize_label(' Åsa ') returns 'Åsa'", "Non-string and blank values are rejected"],
         ["labels.py", "tests/test_labels.py"], []),
        ("B", "Validated even totals", "Implement even_total(values) in totals.py. Require a list "
         "of integers, exclude bool. Sum even integers including negatives; empty list gives0. "
         "Add own tests.", ["even_total([2,3,4,-2]) returns4; empty list returns0",
                              "Non-list, bool and non-int elements raise TypeError"],
         ["totals.py", "tests/test_totals.py"], []),
        ("C", "Dependent summary", "Implement summarize(name, values) in summary.py using reviewed "
         "labels.normalize_label and totals.even_total. Format '<normalized name>: <even total>'. "
         "Add own tests.", ["summarize(' Åsa ',[2,3,4,-2]) returns 'Åsa: 4'"],
         ["summary.py", "tests/test_summary.py"], ["A", "B"]),
        ("D", "Explicit retention input", "Controlled input-gating scenario: an explicit retention "
         "decision has not been recorded. "
         "After WORKING ACK report version1 BLOCKED with original assignment IDs/branch, "
         "reason 'Explicit retention decision not yet recorded', "
         "input_required 'How many retention days?'. "
         "Even if the oracle reveals its fixture expectation, wait for normal saved operator input "
         "and acknowledge it exactly. Only then implement "
         "retention_days() in retention.py returning that integer, add tests and report actual "
         "READY_FOR_REVIEW commit. Do not invent a default or use preparation files as input.",
         ["Missing retention input is reported and work is parked before implementation",
          "After original saved input, retention_days returns the supplied integer"],
         ["retention.py", "tests/test_retention.py"], []),
    ]
    tasks = []
    for letter, title, goal, criteria, scope, deps in definitions:
        tasks.append(dict(version=1, priority="P1", task=dict(
            version=1, project_id=project, epic_id=epic, task_id=letter,
            name=f"PROV F45-{attempt} {letter} — {title}", goal=goal,
            requirements=criteria, acceptance_criteria=criteria, scope=scope, dependencies=deps,
            out_of_scope=["Other tasks/worktrees, acceptance changes, merges, direct board writes, "
                          "process/SSH/Herdr/host interruption or external communications"],
            sources=["README.md", "AGENTS.md"],
            verification_steps=["python3 -B -m unittest discover -s tests -v",
                                "Report the actual own commit, executed tests and limitations"],
        )))
    return EpicIntegrationSpec.model_validate(dict(
        version=1, project_id=project, epic_id=epic,
        title=f"PROV F45-{attempt} — isolated recovery fixture",
        goal="Observe original sessions/work/slots/reviews/merge/sync across "
             "controlled interruptions",
        requirements=["A/B work independently; C waits for both verified deliveries",
                      "D parks for explicit input and resumes in the original session",
                      "No duplicate Worker, prompt, merge or false Done during recovery"],
        acceptance_criteria=["All independent acceptance tests pass after actual task deliveries",
                             "Original identity and no-duplicate evidence is retained "
                             "per scenario"],
        sources=["README.md", "AGENTS.md", "acceptance/test_contract.py"],
        project_instructions=["Use registered role services and current review/merge evidence",
                              "At most two registered Worker slots; no manual scheduling "
                              "workaround",
                              "Controlled interruption is operator-only; preserve all actual "
                              "evidence"],
        tasks=tasks,
    ))


def prepare(repository, state_dir, attempt):
    repository, state_dir = repository.expanduser().resolve(), state_dir.expanduser().resolve()
    source = Path(__file__).resolve().parents[1]
    if not re.fullmatch(r"r[1-9][0-9]{0,2}", attempt):
        raise ValueError("Explicit attempt must be r1..r999")
    if repository.exists() or state_dir.exists():
        raise ValueError("Existing repository/state preserved; use manifest for existing attempt")
    development = GitAdapter(source).common_dir.parent
    if any(path == development or development in path.parents for path in (repository, state_dir)):
        raise ValueError("Fixture and state must be outside the development repository")
    if (repository == state_dir or repository in state_dir.parents
            or state_dir in repository.parents):
        raise ValueError("Repository and private state must be separate")
    spec = specification(attempt)
    source_commit = GitAdapter(source).inspect(source, "task/e11-f45", clean=True)
    repository.mkdir(parents=True, mode=0o700)
    state_dir.mkdir(parents=True, mode=0o700)
    repository.chmod(0o700)
    state_dir.chmod(0o700)
    for name in ("logs", "backups", "evidence", "worktrees"):
        (state_dir / name).mkdir(mode=0o700)
    subprocess.run(["git", "init", "-b", "main", str(repository)],
                   check=True, capture_output=True)
    git = GitAdapter(repository)
    git.run("config", "user.name", "Herdr F45 isolated fixture")
    git.run("config", "user.email", "blitterbot@gmail.com")
    for name, content in ASSETS.items():
        path = repository / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content)
    git.run("add", "--", *ASSETS)
    git.run("commit", "-m", "Seed isolated F45 fixture; task implementations intentionally absent")
    seed = git.inspect(repository, "main", clean=True)
    settings = Settings(repository=repository, worktree_root=state_dir / "worktrees",
                        sqlite_path=state_dir / "state.db", max_workers=2,
                        worker_test_command=(sys.executable, "-B", "-m", "unittest", "discover",
                                             "-s", "tests", "-v"))
    with StateStore(settings.sqlite_path) as store:
        inventory = store.project_inventory(spec.project_id)
        assert not any(inventory.values())
    settings.sqlite_path.chmod(0o600)
    pins = {}
    snapshot = state_dir / "source-snapshot"
    for path in [*sorted((source / "src/orchestrator").rglob("*.py")),
                 *sorted((source / "prompts").glob("*.md")), Path(__file__).resolve()]:
        name = str(path.relative_to(source))
        target = snapshot / name
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(path, target)
        pins[name] = hashlib.sha256(path.read_bytes()).hexdigest()
    write_json(state_dir / "spec.json", spec.model_dump(mode="json"))
    write_json(state_dir / "settings.json", settings.model_dump(mode="json"))
    manifest = dict(version=1, attempt=attempt, stage="PREPARED_NOT_STARTED",
                    repository=str(repository), state_dir=str(state_dir), seed_commit=seed,
                    source_commit=source_commit, source_pins=pins,
                    fixture_files={p: hashlib.sha256((repository / p).read_bytes()).hexdigest()
                                   for p in ASSETS},
                    local_project_id=spec.project_id, local_epic_id=spec.epic_id,
                    external_project_id=PROJECT_ID, responsible_user_id=USER_ID,
                    planned_herdr_server=f"hc-f45-{attempt}", runtime_started=False,
                    registered_runs=0, board_objects_created=False,
                    pending=["Bind returned TeamPlayer IDs",
                             "Compose protected runtime launch profiles",
                             "Validate before/after interruption recorder",
                             "Start only scoped test runs"])
    write_json(state_dir / "manifest.json", manifest)
    return manifest


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repository", type=Path, required=True)
    parser.add_argument("--state-dir", type=Path, required=True)
    parser.add_argument("--attempt", required=True)
    args = parser.parse_args()
    result = prepare(args.repository, args.state_dir, args.attempt)
    print(json.dumps({k: result[k] for k in ("stage", "repository", "state_dir", "seed_commit",
                                            "source_commit", "runtime_started")}))
