"""Read-only operator check of a native F45 handoff with the current verifier."""

import asyncio
import json
import sys
from pathlib import Path

from native_f37_host import protected_config
from native_f45_host import composition, fingerprint_files

from orchestrator.application.epic_completion_service import EpicCompletionError


async def inspect(config_path):
    config = protected_config(config_path)
    fingerprint_files(config)
    async with composition(config_path) as env:
        subject, = env.subjects.values()
        control = subject.context()[0]
        actor = control.actor
        service = control.epic_completion
        writes = env.store.db.total_changes
        try:
            with control.scheduler._lock(actor.project_id), service.git_manager._lock():
                snapshot = await service._snapshot(actor, actor.epic_run_id)
        except EpicCompletionError as error:
            result = dict(verified=False, reason=str(error))
        else:
            result = dict(verified=True, task_count=len(snapshot["manifest"]),
                          source_commit=snapshot["source_commit"],
                          target_commit=snapshot["target_commit"],
                          manifest_hash=snapshot["manifest_hash"])
        if env.store.db.total_changes != writes:
            raise RuntimeError("F45_READ_ONLY_VERIFICATION_CHANGED_STATE")
        return result


if __name__ == "__main__":
    result = asyncio.run(inspect(Path(sys.argv[1]).resolve()))
    print(json.dumps(result))
    sys.exit(0 if result["verified"] else 1)
