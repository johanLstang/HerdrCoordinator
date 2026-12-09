"""Independent native Coordinator probe. No TeamPlayer writes or delivery tools."""

import argparse
import json
from pathlib import Path

from orchestrator.adapters.herdr import HerdrAdapter
from orchestrator.application.coordinator_runtime_service import CoordinatorRuntimeService
from orchestrator.application.coordinator_session_service import CoordinatorSessionService
from orchestrator.config import Settings
from orchestrator.domain.codex_execution import CodexExecutionPolicy
from orchestrator.domain.codex_mcp_launch import CodexMCPLaunch
from orchestrator.domain.policy import Actor, Role
from orchestrator.persistence.store import StateStore


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("original_config", type=Path)
    parser.add_argument("action", choices=["start", "prepare", "restore", "finish"])
    parser.add_argument("--attempt", type=int, choices=range(1, 100), default=1)
    parser.add_argument("--binary-sha256", help="Installed Codex pin for this independent run")
    args = parser.parse_args()
    suffix = "" if args.attempt == 1 else f"-{args.attempt}"
    config = json.loads(args.original_config.read_text())
    root = args.original_config.parent.parent / ("terminal-generation-probe" + suffix)
    root.mkdir(exist_ok=True, mode=0o700)
    settings = Settings.model_validate(
        config["settings"] | dict(sqlite_path=root / "state.db", worktree_root=root / "worktrees")
    )
    project = "f45-terminal-probe"
    spec = json.loads(json.dumps(config["spec"]).replace(config["spec"]["project_id"], project))
    actor = Actor(actor_id="terminal-probe-coordinator", role=Role.COORDINATOR, project_id=project)
    # A read-only native trial with an empty MCP catalog; no test/board mutations.
    mcp = CodexMCPLaunch(
        command=config["python"],
        args=(str(Path(__file__).resolve()), "stdio"),
        disabled_servers=tuple(config["disabled_servers"]),
        disabled_plugins=tuple(config["disabled_plugins"]),
    )
    profile = dict(config["profiles"]["coordinator"])
    if args.binary_sha256:
        profile["binary_sha256"] = args.binary_sha256
    herdr = HerdrAdapter(
        "hc-f45-terminal-probe" + suffix,
        mcp=mcp,
        execution_policy=CodexExecutionPolicy.model_validate(profile),
    )
    with StateStore(settings.sqlite_path) as store:
        runtime = CoordinatorRuntimeService(
            settings, store, herdr, spec, actor, "terminal-generation-probe" + suffix
        )
        sessions = CoordinatorSessionService(runtime)
        if args.action == "start":
            run = runtime.start(actor)
        elif args.action == "prepare":
            sessions.park(actor, key="planned-stop")
            sessions.prepare_terminal_restart(actor, park_key="planned-stop")
            run = store.get_coordinator(runtime.run_id)
        elif args.action == "restore":
            existing = store.get_project_operation(project, sessions.RESUME, "post-restart")
            if existing is None:
                sessions.restore_terminal(actor, park_key="planned-stop")
            sessions.resume(actor, key="post-restart", park_key="planned-stop")
            runtime.connection_principal(actor)
            run = store.get_coordinator(runtime.run_id)
        else:
            run = runtime.stop(actor, "final-stop")
        print(json.dumps(dict(run=run.id, session=run.codex_session_id, state=run.status)))


if __name__ == "__main__":
    import sys

    if sys.argv[1:] == ["stdio"]:
        from mcp.server.fastmcp import FastMCP

        FastMCP("read-only-terminal-probe").run()
    else:
        main()
