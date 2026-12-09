"""Private operator source cannot silently import an unpinned implementation."""

import hashlib
import json

import pytest
from native_f45_coordinator_session import operator_configuration


@pytest.fixture
def pinned(tmp_path):
    implementation = tmp_path / "source"
    files = ["src/orchestrator/application/coordinator_session_service.py",
             "src/orchestrator/application/coordinator_runtime_service.py",
             "src/orchestrator/persistence/store.py", "tests/native_f45_coordinator_session.py"]
    pins = {}
    for name in files:
        file = implementation / name
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_text("# Controlled pin fixture, never executed\n")
        pins[name] = hashlib.sha256(file.read_bytes()).hexdigest()
    config = tmp_path / "operator.json"
    config.write_text(json.dumps(dict(implementation=str(implementation), source_pins=pins,
        runtime_configuration=str(tmp_path / "config.json"),
        observations=str(tmp_path / "operator-observations"))))
    config.chmod(0o600)
    return config, implementation


def test_complete_protected_source_set_is_accepted_without_importing_it(pinned):
    config, _ = pinned
    assert len(operator_configuration(config)["source_pins"]) == 4


@pytest.mark.parametrize("fault", ["mode", "changed", "extra", "missing", "runtime"])
def test_untrusted_or_changed_source_configuration_is_rejected(pinned, fault):
    config, implementation = pinned
    if fault == "mode":
        config.chmod(0o644)
    elif fault == "changed":
        (implementation / "src/orchestrator/persistence/store.py").write_text("changed\n")
    elif fault == "extra":
        (implementation / "unreviewed.py").write_text("unreviewed\n")
    else:
        data = json.loads(config.read_text())
        if fault == "missing":
            data["source_pins"] = {}
        else:
            data["runtime_configuration"] = "/foreign/config.json"
        config.write_text(json.dumps(data))
    with pytest.raises(RuntimeError):
        operator_configuration(config)
