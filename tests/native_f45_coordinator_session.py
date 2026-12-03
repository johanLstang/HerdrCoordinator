"""Separately pinned operator code; the registered native gateway stays unchanged."""

import asyncio
import hashlib
import json
import os
import stat
import sys
from pathlib import Path


def operator_configuration(path):
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW)
    with os.fdopen(fd) as stream:
        info = os.fstat(stream.fileno())
        if (not stat.S_ISREG(info.st_mode) or info.st_uid != os.getuid()
                or info.st_mode & 0o077 or info.st_size > 1 << 20):
            raise RuntimeError("F45_OPERATOR_CONFIGURATION_UNSAFE")
        value = json.load(stream)
    implementation = Path(value["implementation"])
    if not implementation.is_absolute() or implementation.is_symlink():
        raise RuntimeError("F45_OPERATOR_SOURCE_SCOPE_INVALID")
    required = {"src/orchestrator/application/coordinator_session_service.py",
                "src/orchestrator/application/coordinator_runtime_service.py",
                "src/orchestrator/persistence/store.py",
                "tests/native_f45_coordinator_session.py"}
    actual = {str(f.relative_to(implementation)) for f in implementation.rglob("*.py")}
    actual |= {str(f.relative_to(implementation))
               for f in (implementation / "prompts").glob("*.md")}
    if not required <= actual or set(value["source_pins"]) != actual:
        raise RuntimeError("F45_OPERATOR_SOURCE_SET_CHANGED")
    if (Path(value["runtime_configuration"]) != path.parent / "config.json"
            or Path(value["observations"]) != path.parent / "operator-observations"):
        raise RuntimeError("F45_OPERATOR_RUNTIME_SCOPE_CHANGED")
    for name, digest in value["source_pins"].items():
        source = implementation / name
        if not source.resolve().is_relative_to(implementation) or (
            hashlib.sha256(source.read_bytes()).hexdigest() != digest
        ):
            raise RuntimeError("F45_OPERATOR_SOURCE_CHANGED")
    return value


async def main():
    path, action, key = Path(sys.argv[1]).resolve(), sys.argv[2], sys.argv[3]
    c = operator_configuration(path)
    sys.path.insert(0, str(Path(c["implementation"]) / "src"))
    sys.path.insert(0, str(Path(c["implementation"]) / "tests"))
    from native_f45_host import composition
    from native_f45_ssh_probe import now, save

    from orchestrator.application.coordinator_session_service import CoordinatorSessionService

    if action not in {"park", "resume"} or (action == "resume" and len(sys.argv) != 5):
        raise RuntimeError("F45_COORDINATOR_SESSION_COMMAND_INVALID")
    if not key.replace("-", "").isalnum():
        raise RuntimeError("F45_COORDINATOR_SESSION_KEY_INVALID")
    async with composition(Path(c["runtime_configuration"])) as env:
        if env.config["server"] != "hc-f45-r2":
            raise RuntimeError("F45_R2_TEST_SERVER_REQUIRED")
        service = CoordinatorSessionService(env.runtime)
        outcome = (service.park(env.runtime.principal, key=key) if action == "park" else
                   service.resume(env.runtime.principal, key=key, park_key=sys.argv[4]))
        record = dict(recorded_at=now(), action=action, operation=outcome.model_dump(mode="json"),
                      coordinator=env.store.get_coordinator(env.runtime.run_id).model_dump(
                          mode="json"), operator_source_commit=c["source_commit"],
                      runtime_source_commit=env.config["source_commit"],
                      runtime_configuration_sha256=hashlib.sha256(
                          Path(c["runtime_configuration"]).read_bytes()).hexdigest())
        # A retry appends a receipt instead of replacing its earlier observation.
        target = Path(c["observations"]) / (action + "-" + key + "-" + str(os.getpid()) + ".json")
        save(target, record)
        print(json.dumps(dict(stage=outcome.result["stage"], operation_id=outcome.id,
                              run_id=env.runtime.run_id,
                              session_id=record["coordinator"]["codex_session_id"])), flush=True)


if __name__ == "__main__":
    asyncio.run(main())
