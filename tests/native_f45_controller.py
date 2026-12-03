"""Bounded original-service monitor for the real F45 controller-interruption case.

This process is disposable; registered native agents are owned by named Herdr.
It never invents starts or input, schedules tasks or makes review decisions.
"""

import asyncio
import hashlib
import json
import os
import re
import sys
from pathlib import Path

if __name__ == "__main__":
    frozen = json.loads(Path(sys.argv[1]).read_text())["implementation"]
    sys.path.insert(0, str(Path(frozen) / "src"))
    sys.path.insert(0, str(Path(frozen) / "tests"))

from native_f45_host import composition
from native_f45_ssh_probe import now, process, save

from orchestrator.application.session_recovery_service import SessionRecoveryService


async def main():
    config, label = Path(sys.argv[1]).resolve(), sys.argv[2]
    if not re.fullmatch(r"[a-z0-9][a-z0-9-]{0,63}", label):
        raise RuntimeError("F45_CONTROLLER_LABEL_INVALID")
    async with composition(config) as env:
        if not env.config["server"].startswith("hc-f45-"):
            raise RuntimeError("F45_CONTROLLER_TEST_SERVER_REQUIRED")
        parent = config.parent / "controllers"
        parent.mkdir(mode=0o700, exist_ok=True)
        target = parent / label
        target.mkdir(mode=0o700)
        controls = {key: subject.context()[0] for key, subject in env.subjects.items()}
        if not controls:
            raise RuntimeError("F45_REGISTERED_INTEGRATION_REQUIRED")
        recovery = SessionRecoveryService(
            env.settings, env.store, env.claims.reader,
            project_id=env.runtime.spec.project_id, coordinator=env.runtime,
            integrations=[c.epic_start for c in controls.values()],
            resumers={key: c.scheduler.resume for key, c in controls.items()},
        )
        start = dict(
            version=1, recorded_at=now(), process=process(os.getpid()),
            boot_id=Path("/proc/sys/kernel/random/boot_id").read_text().strip(),
            script=str(Path(__file__).resolve()),
            script_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
            configuration=str(config),
            configuration_sha256=hashlib.sha256(config.read_bytes()).hexdigest(),
            runtime_source_commit=env.config["source_commit"],
            project_id=env.runtime.spec.project_id, server=env.config["server"],
            controller_identity_is_not_product_run_identity=True,
        )
        save(target / "started.json", start)
        print(json.dumps(dict(stage="CONTROLLER_STARTED", pid=os.getpid(), label=label)),
              flush=True)
        index = 0
        previous_wait = None
        while True:
            # This interruption case targets durable parked work. Do not turn a
            # normal in-flight review/merge into a recovery hold just to test a
            # controller process. Native services continue their own task loop.
            tasks = env.store.get_tasks(next(iter(controls)))
            waiting = [(t.id, t.internal_status.value) for t in tasks
                       if t.internal_status.value not in {"DONE", "PARKED"}]
            if waiting:
                if waiting != previous_wait:
                    print(json.dumps(dict(stage="WAITING_FOR_PARKED_PHASE", tasks=waiting)),
                          flush=True)
                    previous_wait = waiting
                await asyncio.sleep(2)
                continue
            index += 1
            try:
                result = await recovery.poll()
            except Exception as error:
                save(target / f"poll-{index:04}-error.json", dict(
                    recorded_at=now(), stage="POLL_FAILED_NOT_SUCCESS",
                    error_type=type(error).__name__,
                    code=str(error) if type(error).__name__ == "SessionRecoveryError" else None,
                ))
                print(json.dumps(dict(stage="POLL_FAILED", error_type=type(error).__name__)),
                      flush=True)
            else:
                save(target / f"poll-{index:04}.json", dict(recorded_at=now(), result=result))
                rows = result["sessions"]
                ready = rows and all(r["stage"] in {"CONNECTED", "WAITING_INPUT"} for r in rows)
                if ready and not (target / "ready.json").exists():
                    inventory = env.store.project_inventory(env.runtime.spec.project_id)
                    save(target / "ready.json", dict(
                        recorded_at=now(), result=result,
                        runs={key: [run.model_dump(mode="json") for run in inventory[key]]
                              for key in ("coordinators", "epics", "tasks")},
                    ))
                    print(json.dumps(dict(stage="CONTROLLER_READY", pid=os.getpid(), label=label)),
                          flush=True)
            await asyncio.sleep(2)


if __name__ == "__main__":
    asyncio.run(main())
