"""Run an approved test command with mise after non-installing preparation checks."""

from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path


def repository_member(path: Path, root: Path) -> bool:
    if path.is_relative_to(root):
        return True
    for ancestor in (path.parent, *path.parent.parents):
        if ancestor.exists() and ancestor.samefile(root):
            return True
    return False


def main(arguments=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repository", default=".")
    parser.add_argument("command", nargs=argparse.REMAINDER)
    args = parser.parse_args(arguments)
    command = args.command[1:] if args.command[:1] == ["--"] else args.command
    if not command:
        parser.error("an approved command is required after --")
    root = Path(args.repository).expanduser().absolute()
    try:
        if (
            any(path.is_symlink() for path in (root, *root.parents))
            or not root.is_dir()
        ):
            raise ValueError
        root = root.resolve()
        selected = shutil.which("mise")
        if selected is None or not Path(selected).is_absolute():
            raise ValueError
        mise_path = Path(selected)
        containing_path = mise_path.parent.resolve() / mise_path.name
        mise = mise_path.resolve()
        if (
            repository_member(mise_path, root)
            or repository_member(containing_path, root)
            or repository_member(mise, root)
        ):
            raise ValueError
    except (OSError, RuntimeError, ValueError):
        print(
            "error: a prepared mise outside the repository and a regular project directory are required; run scoped dev-setup mise diagnosis before retrying",
            file=sys.stderr,
        )
        return 2
    environment = os.environ.copy()
    environment.update(
        MISE_AUTO_INSTALL="0",
        MISE_EXEC_AUTO_INSTALL="0",
        GOTOOLCHAIN="local",
        RUSTUP_AUTO_INSTALL="0",
    )
    try:
        result = subprocess.run(
            [str(mise), "ls", "--current", "--missing", "--json"],
            cwd=root,
            env=environment,
            capture_output=True,
            text=True,
            check=False,
        )
        missing = json.loads(result.stdout) if result.returncode == 0 else None
    except (OSError, ValueError, RecursionError):
        missing = None
    if not isinstance(missing, dict) or missing:
        print(
            "error: mise preparation is missing or unverifiable; test command was not run. Run dev-setup for mise, inspect selected versions, and separately approve preparing missing runtimes before retrying.",
            file=sys.stderr,
        )
        return 2
    os.chdir(root)
    try:
        os.execvpe(str(mise), [str(mise), "exec", "--", *command], environment)
    except OSError:
        print(
            "error: prepared test command could not start; verify the approved command and its prepared dependencies before retrying",
            file=sys.stderr,
        )
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
