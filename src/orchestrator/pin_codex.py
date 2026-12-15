"""Provision a private Linux runtime for one named Herdr server, outside the repo."""

import argparse
import json
import shlex
import shutil
import subprocess
from pathlib import Path

from orchestrator.domain.codex_execution import CodexExecutionPolicy


def provision(source: Path, destination: Path, sha256: str, version: str) -> Path:
    root = destination.absolute()
    if any(c in str(root) for c in ":\r\n") or root.resolve() != root:
        raise ValueError("use a canonical deployment path")
    binary = root / "bin" / "codex"
    helper = root / "tools" / "codex-linux-sandbox"
    policy = CodexExecutionPolicy(
        workspace_access="write", binary=binary, helper=helper, binary_sha256=sha256,
    )
    root.mkdir(mode=0o700)  # Exclusive. Never replace a live runtime, even on retry.
    binary.parent.mkdir(mode=0o700)
    helper.parent.mkdir(mode=0o700)
    shutil.copyfile(source, binary)
    binary.chmod(0o500)
    helper.symlink_to(binary)
    policy.verify_files(Path.cwd())
    output = subprocess.run(
        [str(binary), "--version"], check=True, capture_output=True, timeout=15, text=True,
    )
    if output.stdout.strip() != f"codex-cli {version}":
        raise ValueError("unexpected Codex version")

    # Herdr starts canonical 'codex' in an interactive shell. Login files may
    # prepend a user-managed CLI, so pin the server AND each new pane.
    config = root / "herdr.toml"
    shell = root / "shell"
    common = (
        "#!/bin/sh\nset -eu\n"
        f"bin={shlex.quote(str(binary.parent))}\n"
        f"export HERDR_CONFIG_PATH={shlex.quote(str(config))}\n"
        'export PATH="$bin:$PATH"\n'
        'test -x "$bin/codex"\n'
        f'test "$(/usr/bin/sha256sum < "$bin/codex")" = "{sha256}  -"\n'
    )
    shell.write_text(common + "exec /bin/bash --noprofile --norc -i\n")
    shell.chmod(0o500)
    config.write_text(
        f'[terminal]\ndefault_shell = {json.dumps(str(shell))}\nshell_mode = "non_login"\n'
    )
    for access in ("write", "read"):
        profile = policy.model_copy(update={"workspace_access": access})
        (root / f"{access}.json").write_text(profile.model_dump_json(indent=2) + "\n")
    run = root / "run"
    run.write_text(common + 'exec "$@"\n')
    run.chmod(0o500)
    return run


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("destination", type=Path)
    parser.add_argument("--sha256", required=True)
    parser.add_argument("--version", required=True)
    print(provision(**vars(parser.parse_args())))


if __name__ == "__main__":
    main()
