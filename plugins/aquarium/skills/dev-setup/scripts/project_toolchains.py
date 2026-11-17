"""Static project toolchain declarations and bounded inherited-PATH observations."""

from __future__ import annotations

import json
import re
import shutil
from pathlib import Path

import tomllib

TOOLS = {
    "go": ("go", "version"),
    "rust": ("rustc", "--version"),
    "python": ("python3", "--version"),
    "bun": ("bun", "--version"),
    "node": ("node", "--version"),
}
ALIASES = {"golang": "go", "nodejs": "node"}
EXACT_VERSION = re.compile(r"\d+\.\d+\.\d+(?:(?:a|b|rc)\d+)?(?:[-+][0-9A-Za-z.-]+)?\Z")
VERSION = re.compile(
    r"(?:^|[ v])(?:go)?(\d+\.\d+\.\d+(?:(?:a|b|rc)\d+)?(?:[-+][0-9A-Za-z.-]+)?)(?=$|[\s(])"
)
SENSITIVE = re.compile(
    r"(?:^|[._-])(?:secret|secrets|credential|credentials|auth|token|password|key)(?:$|[._-])",
    re.IGNORECASE,
)
NO_INSTALL = {"MISE_AUTO_INSTALL": "0", "MISE_EXEC_AUTO_INSTALL": "0"}


def file_state(root, relative, safe_file):
    path = root / relative
    try:
        present, symlinked = safe_file(path, root)
        if symlinked:
            return "unsafe"
        if present:
            return (
                "excluded-sensitive"
                if any(
                    part.lower().startswith(".env") or SENSITIVE.search(part)
                    for part in Path(relative).parts
                )
                else "read"
            )
        return "unsafe" if path.exists() else "missing"
    except OSError:
        return "unreadable"


def read_text(root, relative, safe_file):
    state = file_state(root, relative, safe_file)
    if state != "read":
        return None, state
    try:
        return (root / relative).read_text(encoding="utf-8"), "read"
    except (OSError, UnicodeError):
        return None, "unreadable"


def read_config(root, relative, safe_file):
    text, state = read_text(root, relative, safe_file)
    if text is None:
        return None, state
    try:
        return tomllib.loads(text), "read"
    except (tomllib.TOMLDecodeError, RecursionError):
        return None, "unreadable"


def canonical_tool(key):
    if not isinstance(key, str):
        return None
    name = key.split(":")[-1]
    name = ALIASES.get(name, name)
    return name if name in TOOLS else None


def config_paths(root):
    paths = {
        "mise.toml",
        ".mise.toml",
        "mise.local.toml",
        ".mise.local.toml",
        ".config/mise.toml",
        ".config/mise/config.toml",
        ".mise/config.toml",
        "mise/config.toml",
    }
    directories = {
        ".": ("mise.*.toml", ".mise.*.toml"),
        ".config": ("mise.*.toml",),
        ".config/mise": ("config.*.toml",),
        ".mise": ("config.*.toml",),
        "mise": ("config.*.toml",),
        ".config/mise/conf.d": ("*.toml",),
        ".mise/conf.d": ("*.toml",),
        "mise/conf.d": ("*.toml",),
    }
    states = []
    for relative, patterns in directories.items():
        directory = root / relative
        try:
            current = root
            unsafe = False
            for part in Path(relative).parts:
                current /= part
                if current.is_symlink():
                    unsafe = True
                    break
            if unsafe:
                states.append({"path": relative, "state": "unsafe"})
                continue
            if directory.exists() and not directory.is_dir():
                states.append({"path": relative, "state": "unsafe"})
                continue
            if directory.is_dir():
                for pattern in patterns:
                    paths.update(
                        str(path.relative_to(root)) for path in directory.glob(pattern)
                    )
        except OSError:
            states.append({"path": relative, "state": "unreadable"})
    return sorted(paths), states


def repository_member(path, root):
    if path.is_relative_to(root):
        return True
    for ancestor in (path.parent, *path.parent.parents):
        if ancestor.exists() and ancestor.samefile(root):
            return True
    return False


def executable_selection(command, root=None):
    selected = shutil.which(command)
    if selected is None:
        return None, "missing"
    path = Path(selected)
    if not path.is_absolute():
        return None, "unsafe-relative-path"
    try:
        containing_path = path.parent.resolve() / path.name
        resolved = path.resolve()
        if root is not None and any(
            repository_member(candidate, root)
            for candidate in (path, containing_path, resolved)
        ):
            return None, "unsafe-repository-executable"
    except (OSError, RuntimeError):
        return None, "unverifiable-executable"
    return str(containing_path), "selected"


def inspect_mise(base_tool, run_command, timeout_seconds, root=None):
    tool = base_tool("mise")
    executable, state = executable_selection("mise", root)
    tool["native_capabilities_verified"] = False
    if state != "selected":
        tool["status"] = "missing" if state == "missing" else "unverifiable"
        tool["selection_state"] = state
        return tool
    probe = run_command(
        [executable, "--version"],
        Path("/"),
        timeout_seconds,
        environment_overrides=NO_INSTALL,
    )
    match = re.match(
        r"(\d{4}\.\d+\.\d+(?:[-+][0-9A-Za-z.-]+)?)(?=$|[\s(])", probe.get("stdout", "")
    )
    tool["version"] = match[1] if probe["ok"] and match else None
    tool["status"] = "installed" if tool["version"] else "degraded"
    tool["probes"]["version"] = {
        key: probe[key]
        for key in (
            "attempted",
            "ok",
            "exit_code",
            "timed_out",
            "error_code",
            "reason",
        )
        if key in probe
    }
    return tool


def selected_literal(value):
    if not isinstance(value, str):
        return None
    if EXACT_VERSION.fullmatch(value.removeprefix("v")):
        return value
    if re.fullmatch(
        r"(?:stable|beta|nightly)(?:-\d{4}-\d{2}-\d{2})?|lts/[A-Za-z0-9*._-]+|system",
        value,
    ):
        return value
    return None


def inspect_project(root, safe_file, run_command, base_tool, timeout_seconds):
    paths, configurations = config_paths(root)
    declarations = []
    for relative in paths:
        config, state = read_config(root, relative, safe_file)
        configurations.append({"path": relative, "state": state})
        if config is None:
            continue
        tools = config.get("tools", {})
        if not isinstance(tools, dict):
            configurations[-1]["state"] = "unresolved"
            continue
        for key, selected in tools.items():
            name = canonical_tool(key)
            if name is None:
                configurations[-1]["unresolved_tools"] = True
                continue
            values = selected if isinstance(selected, list) else [selected]
            pins = []
            for value in values:
                version = value.get("version") if isinstance(value, dict) else value
                pins.append(
                    version
                    if isinstance(version, str) and EXACT_VERSION.fullmatch(version)
                    else None
                )
            declarations.append(
                {
                    "path": relative,
                    "tool": name,
                    "versions": pins,
                    "state": "exact" if pins and all(pins) else "unresolved",
                    "multiple": len(values) > 1,
                }
            )
    for relative in ("mise.lock",):
        state = file_state(root, relative, safe_file)
        if state != "missing":
            configurations.append(
                {"path": relative, "state": "preserved" if state == "read" else state}
            )

    constraints, native_inputs = [], []
    selected_authorities = []

    def selection(relative, tool, value):
        selected_authorities.append(relative)
        literal = selected_literal(value)
        constraints.append(
            {
                "path": relative,
                "tool": tool,
                "role": "native-selection",
                "version": literal,
                "state": "observed" if literal else "unresolved",
            }
        )

    for relative, name in (
        (".python-version", "python"),
        (".go-version", "go"),
        (".nvmrc", "node"),
        (".node-version", "node"),
        ("rust-toolchain", "rust"),
    ):
        text, state = read_text(root, relative, safe_file)
        if state != "missing":
            native_inputs.append({"path": relative, "state": state})
            selected_authorities.append(relative)
        if text is not None:
            if name == "rust" and text.lstrip().startswith("["):
                config, state = read_config(root, relative, safe_file)
                table = config.get("toolchain") if config else None
                selection(
                    relative,
                    name,
                    table.get("channel") if isinstance(table, dict) else None,
                )
            else:
                selection(relative, name, text.strip())
    text, state = read_text(root, ".tool-versions", safe_file)
    if state != "missing":
        selected_authorities.append(".tool-versions")
        native_inputs.append({"path": ".tool-versions", "state": state})
    if text is not None:
        for line in text.splitlines():
            words = line.split("#", 1)[0].split()
            if words and canonical_tool(words[0]):
                for value in words[1:]:
                    selection(".tool-versions", canonical_tool(words[0]), value)

    content, state = read_text(root, "go.mod", safe_file)
    if state != "missing":
        native_inputs.append({"path": "go.mod", "state": state})
    if content is not None:
        for directive, role in (
            ("go", "minimum"),
            ("toolchain", "preferred-toolchain"),
        ):
            match = re.search(
                r"(?m)^[ \t]*"
                + directive
                + r"[ \t]+(?:go)?(\d+\.\d+(?:\.\d+)?(?:(?:alpha|beta|rc)\d+)?)[ \t]*(?://[^\n]*)?$",
                content,
            )
            if match:
                constraints.append(
                    {"tool": "go", "role": role, "version": match[1], "path": "go.mod"}
                )

    for relative, table_path, key, tool, role in (
        ("Cargo.toml", ("package",), "rust-version", "rust", "msrv"),
        ("Cargo.toml", ("workspace", "package"), "rust-version", "rust", "msrv"),
        ("pyproject.toml", ("project",), "requires-python", "python", "support-range"),
        ("rust-toolchain.toml", ("toolchain",), "channel", "rust", "native-selection"),
    ):
        config, state = read_config(root, relative, safe_file)
        row = {"path": relative, "state": state}
        if state != "missing" and row not in native_inputs:
            native_inputs.append(row)
        if role == "native-selection" and state != "missing":
            selected_authorities.append(relative)
        table = config
        for part in table_path:
            table = table.get(part) if isinstance(table, dict) else None
        value = table.get(key) if isinstance(table, dict) else None
        if value is not None:
            if role == "native-selection":
                selection(relative, tool, value)
            else:
                valid = isinstance(value, str) and re.fullmatch(
                    r"[0-9A-Za-z.*<>=!~^, +|-]{1,128}", value
                )
                constraints.append(
                    {
                        "tool": tool,
                        "role": role,
                        "version": value if valid else None,
                        "path": relative,
                    }
                )

    text, state = read_text(root, "package.json", safe_file)
    if state != "missing":
        native_inputs.append({"path": "package.json", "state": state})
    if text is not None:
        try:
            package = json.loads(text)
        except (ValueError, RecursionError):
            package = None
            native_inputs[-1]["state"] = "unreadable"
        if isinstance(package, dict):
            manager = package.get("packageManager")
            if isinstance(manager, str) and manager.startswith("bun@"):
                selection("package.json", "bun", manager.removeprefix("bun@"))
            engines = package.get("engines")
            value = engines.get("node") if isinstance(engines, dict) else None
            if value is not None:
                valid = isinstance(value, str) and re.fullmatch(
                    r"[0-9A-Za-z.*<>=!~^, +|/-]{1,128}", value
                )
                constraints.append(
                    {
                        "path": "package.json",
                        "tool": "node",
                        "role": "support-range",
                        "version": value if valid else None,
                    }
                )

    observations = []
    for name, argv in TOOLS.items():
        executable, state = executable_selection(argv[0], root)
        row = {
            "tool": name,
            "basis": "inherited PATH; neutral working directory /",
            "version": None,
            "state": state if state != "selected" else "unverified",
        }
        if executable:
            probe = run_command(
                [executable, *argv[1:]],
                Path("/"),
                timeout_seconds,
                environment_overrides={
                    **NO_INSTALL,
                    "GOTOOLCHAIN": "local",
                    "RUSTUP_AUTO_INSTALL": "0",
                },
            )
            match = VERSION.search(probe.get("stdout", ""))
            row.update(
                state="observed" if probe["ok"] and match else "unverified",
                version=match[1] if probe["ok"] and match else None,
            )
        pins = [
            v
            for item in declarations
            if item["tool"] == name
            for v in item["versions"]
            if v
        ]
        pins.extend(
            row["version"].removeprefix("v")
            for row in constraints
            if row["tool"] == name
            and row["role"] == "native-selection"
            and row["version"]
            and EXACT_VERSION.fullmatch(row["version"].removeprefix("v"))
        )
        row["declaration_comparison"] = "not-established"
        if pins and row["version"]:
            row["declaration_comparison"] = (
                "matches-one-pin" if row["version"] in pins else "differs-from-pins"
            )
        observations.append(row)
    mise = inspect_mise(base_tool, run_command, timeout_seconds, root)
    return {
        "configurations": configurations,
        "declarations": declarations,
        "native_inputs": native_inputs,
        "native_declarations": constraints,
        "path_observations": observations,
        "mise": mise,
        "selection_verified": False,
        "local_action": "reconcile-existing"
        if selected_authorities or any(c["state"] != "missing" for c in configurations)
        else "propose-mise.toml",
        "global_prerequisite": None
        if mise["status"] in {"installed", "unverifiable"}
        else "aquarium:dev-setup-global mise",
    }
