"""Materialize disposable project inputs; never executes their implementation."""

from __future__ import annotations

import json
import os
import shutil
import subprocess
from pathlib import Path

INVENTORY = "tests/vm/fixtures/project-setup/projects.json"


def projects(checkout: Path) -> dict:
    value = json.loads((checkout / INVENTORY).read_text())["projects"]
    if not isinstance(value, dict) or not value:
        raise ValueError("project fixture inventory is empty or invalid")
    for name, specification in value.items():
        if (
            Path(name).name != name
            or name in {".", ".."}
            or not isinstance(specification, dict)
        ):
            raise ValueError("invalid project fixture identity")
        if specification.get("template") not in {None, "greeting"} or not isinstance(
            specification.get("files"), dict
        ):
            raise ValueError("invalid project fixture inputs")
        for relative, content in specification["files"].items():
            path = Path(relative)
            if (
                path.is_absolute()
                or ".." in path.parts
                or ".git" in path.parts
                or not isinstance(content, str)
            ):
                raise ValueError("invalid project fixture file")
    template = checkout / "tests/vm/fixtures/greeting"
    if any(path.is_symlink() for path in (template, *template.rglob("*"))):
        raise ValueError("fixture template must not contain symlinks")
    return value


def git_environment() -> dict[str, str]:
    env = {
        key: value for key, value in os.environ.items() if not key.startswith("GIT_")
    }
    env.update(GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM="1")
    return env


def seed(checkout: Path, destination: Path, name: str) -> dict:
    specification = projects(checkout)[name]
    if destination.exists() or destination.is_symlink():
        raise ValueError("preserve the existing fixture")
    if destination.parent != destination.parent.resolve():
        raise ValueError("fixture parent must be physical")
    if specification["template"] == "greeting":
        shutil.copytree(checkout / "tests/vm/fixtures/greeting", destination)
    else:
        destination.mkdir()
    for relative, content in specification["files"].items():
        path = destination / relative
        if not path.resolve().is_relative_to(destination):
            raise ValueError("fixture file escapes its root")
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")
    env = git_environment()
    prefix = [
        "git",
        "-C",
        str(destination),
        "-c",
        "core.hooksPath=/dev/null",
        "-c",
        "commit.gpgsign=false",
        "-c",
        "user.name=Setup Fixture",
        "-c",
        "user.email=setup@example.invalid",
    ]
    for command in (
        ["init", "-q"],
        ["add", "."],
        ["commit", "-qm", "[TEST] Seed project setup fixture"],
    ):
        subprocess.run(prefix + command, env=env, check=True, capture_output=True)
    head = subprocess.run(
        prefix + ["rev-parse", "HEAD"],
        env=env,
        check=True,
        capture_output=True,
        text=True,
    ).stdout.strip()
    return {"project": name, "root": str(destination), "head": head}


def seed_variants(checkout: Path, destination: Path) -> list[dict]:
    groups = {
        "main": list(projects(checkout)),
        "standalone-dev": ["existing"],
        "standalone-docs": ["existing"],
        "standalone-tests": ["existing"],
        "bundle": ["existing", "polyglot"],
        "migration": ["existing"],
    }
    records = []
    for group, names in groups.items():
        directory = destination / group
        directory.mkdir()
        for name in names:
            records.append({"variant": group, **seed(checkout, directory / name, name)})
    shutil.copyfile(
        checkout / "tests/vm/fixtures/project-setup/development-bundle.json",
        destination / "bundle/development-bundle.json",
    )
    return records
