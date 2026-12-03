"""Record the user's authorized F45 test scope; never an execution attestation."""

import hashlib
from pathlib import Path

from native_f37_host import protected_config

from orchestrator.domain.worker_contracts import canonical_json


def with_tool_scope(config, root, preflight_repository, revision):
    from native_f45_host import INTEGRATION_TOOLS, ROOT_TOOLS, WORKER_TOOLS

    grants = dict(coordinator=list(ROOT_TOOLS), integration=list(INTEGRATION_TOOLS),
                  worker=list(WORKER_TOOLS))
    scope = dict(version=1, revision=revision, server=config["server"],
                 native_project=config["native_project"], user=config["user"],
                 native_epics=[p["native_epic_id"] for p in config["policies"]],
                 native_tasks=[t for p in config["policies"] for t in p["native_task_ids"]],
                 repositories=[config["settings"]["repository"], str(preflight_repository)],
                 max_workers=config["settings"]["max_workers"], tools=grants,
                 effects=["Native test-role startup in the two approved repositories",
                          "Own Worker commits through the registered broker",
                          "Review, Task-to-Epic-to-local-test-main merges and PROV board sync",
                          "Original registered lifecycle/recovery; preserve failed attempts"])
    return config | dict(tool_grants=grants, tool_approval_scope=scope,
                         tool_approval=str(root / "tool-approval.json"))


def approved_tools(config, role, catalog):
    if "tool_grants" not in config and "tool_approval_scope" not in config:
        return ()  # Historical first revision; do not rewrite its launch fingerprint.
    scope = config["tool_approval_scope"]
    if (scope["tools"] != config["tool_grants"]
            or tuple(config["tool_grants"][role]) != catalog
            or scope["server"] != config["server"]
            or scope["native_project"] != config["native_project"]
            or scope["user"] != config["user"]
            or scope["native_epics"] != [p["native_epic_id"] for p in config["policies"]]
            or scope["native_tasks"] != [t for p in config["policies"]
                                         for t in p["native_task_ids"]]
            or scope["max_workers"] != config["settings"]["max_workers"]
            or config["settings"]["repository"] not in scope["repositories"]):
        raise RuntimeError("F45_TOOL_SCOPE_CHANGED")
    decision = protected_config(Path(config["tool_approval"]))
    expected = hashlib.sha256(canonical_json(scope).encode()).hexdigest()
    if (decision.get("source") != "USER_AUTHORIZED_F45_TEST_RUN"
            or decision.get("scope_sha256") != expected
            or not decision.get("user_instruction") or not decision.get("authorization_basis")
            or not decision.get("recorded_at")):
        raise RuntimeError("F45_USER_AUTHORIZATION_REQUIRED")
    return catalog
