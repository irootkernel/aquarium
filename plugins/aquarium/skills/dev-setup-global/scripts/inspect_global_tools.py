#!/usr/bin/env python3
"""Inspect Aquarium user-global tool state without changing it."""

from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import math
import os
import re
import stat
import sys
from pathlib import Path
from typing import Any


def _load_inspect_ouroboros():
    module = sys.modules.get("inspect_ouroboros")
    if module is not None:
        return module
    target = Path(__file__).resolve().with_name("inspect_ouroboros.py")
    spec = importlib.util.spec_from_file_location("inspect_ouroboros", target)
    if spec is None or spec.loader is None:
        raise ImportError(f"cannot load {target}")
    module = importlib.util.module_from_spec(spec)
    sys.modules["inspect_ouroboros"] = module
    previous_bytecode = sys.dont_write_bytecode
    sys.dont_write_bytecode = True
    try:
        spec.loader.exec_module(module)
    except Exception:
        sys.modules.pop("inspect_ouroboros", None)
        raise
    finally:
        sys.dont_write_bytecode = previous_bytecode
    return module


_inspect_ouroboros_module = _load_inspect_ouroboros()
InvalidCodexHome = _inspect_ouroboros_module.InvalidCodexHome
inspect_ouroboros = _inspect_ouroboros_module.inspect_ouroboros

SCHEMA_VERSION = "aquarium-dev-setup-global-inspection.v13"
SUPPORTED_HOSTS = ("agy", "claude", "codex", "zcode")
EXTERNAL_SKILL_BODY_ADVISORY_BYTES = 24_000
EXTERNAL_SKILL_APPROACHING_BYTES = 18_000
ZCODE_DESCRIPTION_DROP_CHARS = 1_024
ZCODE_METADATA_BUDGET_CHARS = 20_000
AGY_FAST_SOURCE = "https://github.com/INK-Q/agy-fast"
GEMINI_FRONTEND_DESIGN_SOURCE = (
    "https://github.com/google-gemini/demolab/tree/main/skills/gemini-frontend-design"
)
AGY_FAST_LOCAL_RULES_RELPATH = "rules/AGENTS.local.md"
GLOBAL_COMPONENTS = (
    "mise",
    "sanho",
    "dolgorae",
    "mulgae",
    "herdr-zcode",
    "gaori",
    "sorage",
    "lora",
    "deslop",
    "humanizer",
    "im-not-ai",
    "podway",
    "haepari",
    "haeryong",
    "stack-diagram",
    "codegraph",
    "ouroboros",
    "aquarium-status",
    "aquarium-python",
)
PROJECT_INSPECTOR = (
    Path(__file__).resolve().parents[2] / "dev-setup/scripts/inspect_tools.py"
)
HERDR_ZCODE_CAPABILITIES = {
    "core",
    "osc7501",
    "catalogFile",
    "prepareIsolated",
    "checkDesktop",
}
HERDR_ZCODE_DESKTOP_MINIMUM = (4, 2, 1)
HERDR_ZCODE_NODE_MINIMUM = (20, 0, 0)
HERDR_ZCODE_DESKTOP_REFUSALS = {
    "invalid_arguments",
    "app_bundle_missing",
    "app_bundle_invalid",
    "app_version_below_minimum",
    "embedded_runtime_invalid",
}


class InspectionError(Exception):
    def __init__(self, code: str, message: str, exit_code: int = 2) -> None:
        super().__init__(message)
        self.code = code
        self.exit_code = exit_code


class JsonArgumentParser(argparse.ArgumentParser):
    def error(self, message: str) -> None:
        raise InspectionError("invalid_arguments", "invalid command arguments")


def load_inspector() -> Any:
    if not PROJECT_INSPECTOR.is_file():
        raise InspectionError(
            "inspector_unavailable", "project inspector is unavailable"
        )
    spec = importlib.util.spec_from_file_location(
        "aquarium_project_tool_inspector", PROJECT_INSPECTOR
    )
    if spec is None or spec.loader is None:
        raise InspectionError(
            "inspector_unavailable", "project inspector is unavailable"
        )
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    previous_bytecode = sys.dont_write_bytecode
    sys.dont_write_bytecode = True
    try:
        spec.loader.exec_module(module)
    except Exception:
        sys.modules.pop(spec.name, None)
        raise
    finally:
        sys.dont_write_bytecode = previous_bytecode
    return module


def inspect_aquarium_status() -> dict[str, Any]:
    script = Path(__file__).resolve().parents[3] / "tools/aquarium-status/install.py"
    spec = importlib.util.spec_from_file_location("aquarium_status_installer", script)
    if spec is None or spec.loader is None:
        raise InspectionError(
            "inspector_unavailable", "aquarium-status inspector is unavailable"
        )
    module = importlib.util.module_from_spec(spec)
    previous_bytecode = sys.dont_write_bytecode
    sys.dont_write_bytecode = True
    try:
        spec.loader.exec_module(module)
    finally:
        sys.dont_write_bytecode = previous_bytecode
    payload = module.diagnose(script.parent)
    required = {
        "schema",
        "status",
        "bundled",
        "installed",
        "launcher",
        "runtime_root",
        "action",
    }
    if (
        not isinstance(payload, dict)
        or set(payload) != required
        or payload.get("schema") != "aquarium-status-runtime-inspection/v1"
    ):
        raise InspectionError(
            "inspection_failed", "aquarium-status inspection contract is invalid", 1
        )
    return payload


def cli_component(tool: dict[str, Any]) -> dict[str, Any]:
    keys = (
        "status",
        "catalog_status",
        "setup_supported",
        "executable",
        "installed",
        "version",
        "version_supported",
        "native_capabilities_verified",
        "selection_state",
        "platform",
    )
    component = {key: tool[key] for key in keys if key in tool}
    version_probe = tool.get("probes", {}).get("version")
    if version_probe is not None:
        component["version_probe"] = version_probe
    capabilities_probe = tool.get("probes", {}).get("capabilities")
    if capabilities_probe is not None:
        component["capabilities_probe"] = capabilities_probe
    return component


def inspect_canonical_agent_skill(
    inspector: Any, name: str, required_files: tuple[str, ...]
) -> dict[str, Any]:
    skill = inspector.inspect_agent_skill(name, required_files)
    canonical_path = Path.home() / ".agents/skills" / name
    canonical_installation = next(
        (
            installation
            for installation in skill.get("installations", [])
            if installation.get("path") == str(canonical_path)
        ),
        None,
    )
    skill["canonical_path"] = str(canonical_path)
    skill["canonical_present"] = canonical_installation is not None
    if skill.get("status") == "configured" and canonical_installation is None:
        skill["status"] = "degraded"
    return skill


def inspect_versioned_cli(
    inspector: Any,
    name: str,
    root: Path,
    timeout_seconds: float,
    version_arguments: list[str],
    supported: Any,
    *,
    platform_required: bool = False,
    normalizer: Any | None = None,
    version_parser: Any | None = None,
) -> dict[str, Any]:
    neutral_cwd = Path(root.anchor)
    tool = inspector.base_tool(name)
    tool["version_supported"] = False
    if platform_required:
        tool["platform"] = {
            "system": inspector.platform.system(),
            "machine": inspector.platform.machine(),
            "supported": inspector.platform.system() == "Darwin"
            and inspector.platform.machine() in {"arm64", "aarch64"},
        }
    if not tool["installed"]:
        tool["probes"]["version"] = inspector.skipped_probe("executable_missing")
        return tool
    probe = inspector.json_probe(
        [tool["executable"], *version_arguments], neutral_cwd, timeout_seconds
    )
    tool["probes"]["version"] = (
        normalizer(probe) if normalizer else inspector.normalized_probe(probe)
    )
    tool["version"] = (version_parser or inspector.version_from_probe)(probe)
    tool["version_supported"] = supported(tool["version"])
    platform_ok = not platform_required or tool["platform"]["supported"]
    tool["status"] = (
        "installed"
        if probe["ok"] and tool["version_supported"] and platform_ok
        else "degraded"
    )
    return tool


def inspect_global_mcp(
    inspector: Any,
    name: str,
    executable: str | None,
    root: Path,
    timeout_seconds: float,
    *,
    host: str = "codex",
) -> dict[str, Any]:
    if host == "codex":
        return inspector.inspect_global_mcp_scope(
            name, executable, root, timeout_seconds
        )
    return inspector.inspect_global_mcp_scope(
        name, executable, root, timeout_seconds, host=host
    )


PODWAY_SKILL_COMMIT = "d323777460080b2a31f52cf3cbf589067d5f7b78"
PODWAY_SKILL_PINS = {
    "use-podway": {
        "SKILL.md": "ee0c13feb6096a9ab6779f202956e1cd132a189b18093f39e14da6490760ba94",
        "references/delegation.md": "6bcfbf6d6e0da2a3981075a0f2ac97570a480bc7a959f6611de9d958c800c403",
        "references/goal.md": "fc8bcad7a5dee087ce886168df6f1efbb74391651058147a0631898b6c94ad9d",
        "references/lifecycle.md": "142b3be1a836443f7fb25011fd099784eae02fd793e476b71e77f349f9930719",
        "references/recovery.md": "9a3f313dc57ee462180f8552f4e879087abe0d7a119b44970e487ffd4e7c0e70",
    },
    "create-podway-procedure": {
        "SKILL.md": "24343cd8d36066c0415ad6574bff7b03f06b7fdf8aebdbdd606813ea4c63963b",
        "agents/openai.yaml": "7d7bd2181f662e5911b3f55af74dd31c039a8a0b1b0fa0569ad6e92bafb96167",
        "references/authoring.md": "4226db83b75a652e9029e30dd627f25f717d38649e7e3298d3d294d4ea901deb",
        "references/capabilities.md": "710db08243baf91ffbf1251188c812a91cc5c7d9d310e4bceac7bfc5562e8b97",
        "references/delegation.md": "db3c25d4f57927fff4a8990214f0c1bf42ecb88e3589a26dbc8f9c0c599391cb",
        "references/distribution.md": "e00865cabc7a292eac73e886f93665d87d1f7407f1b243aafffebea451ac3ea0",
    },
}


def inspect_podway_skill(inspector, name, expected):
    skill = inspect_canonical_agent_skill(inspector, name, tuple(expected))
    skill["source_commit"] = PODWAY_SKILL_COMMIT
    if skill["status"] != "configured":
        skill["provenance_status"] = (
            "missing" if skill["status"] == "missing" else "unverifiable"
        )
        return skill
    canonical = Path(skill["canonical_path"])
    installation = next(
        (row for row in skill["installations"] if row["path"] == str(canonical)), None
    )
    if installation is None:
        skill.update(status="degraded", provenance_status="unverifiable")
        return skill
    allowed_directories = {
        str(Path(path).parent) for path in expected if Path(path).parent != Path(".")
    }
    inventory = set()
    try:
        if inspector.skill_root_symlinked(canonical.parent) or canonical.is_symlink():
            raise OSError("unsafe Podway skill root")

        def refuse_scan_error(error):
            raise error

        for root, dirs, files, fd in os.fwalk(
            canonical, onerror=refuse_scan_error, follow_symlinks=False
        ):
            parent = Path(root).relative_to(canonical)
            for entry_name in dirs + files:
                relative = str(parent / entry_name)
                mode = os.stat(entry_name, dir_fd=fd, follow_symlinks=False).st_mode
                if entry_name in dirs and not (
                    relative in allowed_directories and stat.S_ISDIR(mode)
                ):
                    raise OSError("unexpected Podway skill directory")
                if entry_name in files and not stat.S_ISREG(mode):
                    raise OSError("unsafe Podway skill file")
                if entry_name in files:
                    inventory.add(relative)
    except OSError:
        skill.update(status="degraded", provenance_status="unverifiable")
        return skill
    observed = {entry["path"]: entry["sha256"] for entry in installation["files"]}
    verified = inventory == set(expected) and observed == expected
    skill.update(
        status="configured" if verified else "degraded",
        provenance_status="verified" if verified else "drifted",
    )
    return skill


def inspect_global_podway(
    inspector: Any, root: Path, timeout_seconds: float
) -> dict[str, Any]:
    neutral_cwd = Path(root.anchor)
    tool = inspect_versioned_cli(
        inspector,
        "podway",
        neutral_cwd,
        timeout_seconds,
        ["--contract-generation", "2", "version", "--json"],
        inspector.supported_podway_version,
        platform_required=True,
        version_parser=inspector.podway_version_from_probe,
    )
    tool["paired_skills"] = {
        name: inspect_podway_skill(inspector, name, files)
        for name, files in PODWAY_SKILL_PINS.items()
    }
    tool["agent_skill"] = tool["paired_skills"]["use-podway"]
    tool["identity"] = None
    if not tool["installed"]:
        tool["probes"]["identity"] = inspector.skipped_probe("executable_missing")
        return tool
    probe = (
        inspector.json_probe(
            [
                tool["executable"],
                "--contract-generation",
                "2",
                "--json",
                "version",
                "--identity",
            ],
            neutral_cwd,
            timeout_seconds,
        )
        if tool["version_supported"]
        else inspector.skipped_probe("unsupported_version")
    )
    normalized, identity = inspector.normalize_podway_identity(probe)
    tool["probes"]["identity"] = normalized
    tool["identity"] = identity
    if not (
        normalized["ok"]
        and identity is not None
        and inspector.normalized_version(identity["version"])
        == inspector.normalized_version(tool["version"])
    ):
        tool["status"] = "degraded"
    return tool


def inspect_global_sorage(
    inspector: Any,
    root: Path,
    timeout_seconds: float,
    include_initialization: bool,
    upgrade_preflight_complete: bool = False,
) -> dict[str, Any]:
    neutral_cwd = Path(root.anchor)
    tool = inspect_versioned_cli(
        inspector,
        "sorage",
        neutral_cwd,
        timeout_seconds,
        ["version", "--json"],
        inspector.supported_sorage_version,
        platform_required=True,
        normalizer=inspector.normalize_sorage_version,
    )
    if tool["installed"] and not tool["probes"]["version"].get("contract_valid"):
        tool["version"] = None
        tool["version_supported"] = False
        tool["status"] = "degraded"
    tool["initialization_status"] = "not_applicable"
    if not tool["installed"] or tool["status"] == "degraded":
        tool["probes"]["doctor"] = inspector.skipped_probe(
            "executable_missing" if not tool["installed"] else "unsupported_runtime"
        )
        return tool
    if not include_initialization:
        tool["initialization_status"] = "not_inspected"
        tool["probes"]["doctor"] = inspector.skipped_probe("not_requested")
        return tool
    preflight_probe, upgrade_state = inspector.sorage_preflight(
        tool["executable"], neutral_cwd, timeout_seconds
    )
    tool["probes"]["preflight"] = preflight_probe
    reason = inspector.sorage_upgrade_skip_reason(
        upgrade_state, upgrade_preflight_complete
    )
    if reason is not None:
        tool["initialization_status"] = "not_inspected"
        tool["probes"]["doctor"] = inspector.skipped_probe(reason)
        if upgrade_state == "fresh":
            tool["initialization_status"] = "not_initialized"
        elif upgrade_state in {"unsupported", "unverifiable"}:
            tool["status"] = "degraded"
        return tool
    doctor_probe = inspector.json_probe(
        [tool["executable"], "doctor", "--json"],
        neutral_cwd,
        timeout_seconds,
        error_json_on_stderr=True,
    )
    normalized, initialized, blocking_count = inspector.normalize_sorage_doctor(
        doctor_probe
    )
    tool["probes"]["doctor"] = normalized
    if initialized is False:
        tool["initialization_status"] = "not_initialized"
    elif initialized is True and blocking_count == 0:
        tool["initialization_status"] = "initialized"
    else:
        tool["initialization_status"] = "unverifiable"
        tool["status"] = "degraded"
    return tool


def herdr_zcode_selection(
    inspector: Any, environment: dict[str, str]
) -> tuple[Path | None, str]:
    canonical = inspector.herdr_zcode_canonical_launcher()
    selected, reason = inspector.herdr_zcode_find_on_path(
        "herdr-zcode", environment, canonical
    )
    if reason == "unsafe_executable":
        return None, "unsafe_path"
    unsafe = "unsafe_canonical" if selected is None else "path_with_unsafe_canonical"
    if canonical is None:
        return selected, unsafe
    try:
        canonical.lstat()
    except FileNotFoundError:
        return selected, "missing" if selected is None else "path_only"
    except OSError:
        return selected, unsafe
    verified, _ = inspector.herdr_zcode_executable(canonical, canonical)
    if verified is None:
        return selected, unsafe
    if selected is None:
        return verified, "canonical_only"
    try:
        matches = selected.samefile(verified)
    except OSError:
        return selected, unsafe
    return selected, "path_matches_canonical" if matches else "path_shadows_canonical"


def herdr_zcode_cli(
    inspector: Any,
    selected: Path | None,
    selection: str,
    probe: dict[str, Any],
    payload: Any,
) -> dict[str, Any]:
    version = (
        inspector.herdr_zcode_version_from_payload(payload) if probe["ok"] else None
    )
    supported = inspector.supported_herdr_zcode_version(version)
    minimum = None
    capabilities_verified = False
    if version is not None:
        candidate = inspector.herdr_zcode_numeric_version(
            payload.get("minZcodeAppVersion")
        )
        if inspector.herdr_zcode_version_at_least(
            candidate, HERDR_ZCODE_DESKTOP_MINIMUM
        ):
            minimum = candidate
        runtimes = payload.get("runtimes")
        capabilities = payload.get("capabilities")
        osc = payload.get("osc7501")
        well_typed = (
            minimum is not None
            and type(osc) is bool
            and isinstance(runtimes, list)
            and all(isinstance(runtime, str) for runtime in runtimes)
            and isinstance(capabilities, list)
            and all(isinstance(capability, str) for capability in capabilities)
        )
        capabilities_verified = (
            well_typed
            and osc
            and {"core"}.issubset(runtimes)
            and "tui" not in runtimes
            and HERDR_ZCODE_CAPABILITIES.issubset(capabilities)
        )
        if not capabilities_verified:
            probe = {
                **probe,
                "ok": False,
                "reason": "missing_capabilities" if well_typed else "invalid_response",
            }
    elif probe["ok"]:
        probe = {**probe, "ok": False, "reason": "invalid_response"}
    status = "missing" if selection == "missing" else "degraded"
    if supported and capabilities_verified:
        status = "installed"
    return {
        "catalog_status": "active",
        "setup_supported": True,
        "installed": selected is not None,
        "status": status,
        "version": version,
        "version_supported": supported,
        "native_capabilities_verified": capabilities_verified,
        "min_zcode_app_version": minimum,
        "version_probe": probe,
    }


def herdr_zcode_desktop(
    inspector: Any, probe: dict[str, Any], payload: Any, cli_minimum: str | None
) -> dict[str, Any]:
    result = {
        "status": "unverifiable" if probe["attempted"] else "not_checked",
        "compatible": None,
        "app_version": None,
        "min_zcode_app_version": None,
        "node_version": None,
        "electron_version": None,
        "probe": probe,
    }
    if payload is None:
        return result

    invalid = {**probe, "ok": False, "reason": "invalid_response"}
    if not inspector.herdr_zcode_absolute_path(payload.get("appBundle")):
        return {**result, "probe": invalid}
    app = inspector.herdr_zcode_numeric_version(payload.get("appVersion"))
    minimum = inspector.herdr_zcode_numeric_version(payload.get("minZcodeAppVersion"))
    minimum_supported = inspector.herdr_zcode_version_at_least(
        minimum, HERDR_ZCODE_DESKTOP_MINIMUM
    )
    compatible = payload.get("compatible")
    reason = payload.get("reason")
    node = None
    electron = None
    if compatible is True and probe["exit_code"] == 0:
        node = inspector.herdr_zcode_numeric_version(payload.get("nodeVersion"))
        electron = inspector.herdr_zcode_numeric_version(payload.get("electronVersion"))
        build = payload.get("build")
        if not (
            app is not None
            and minimum is not None
            and minimum_supported
            and inspector.canonical_numeric_components_at_least(
                tuple(app.split(".")), tuple(minimum.split("."))
            )
            and inspector.herdr_zcode_version_at_least(node, HERDR_ZCODE_NODE_MINIMUM)
            and electron is not None
            and isinstance(build, str)
            and build.strip()
        ):
            return {**result, "probe": invalid}
    elif (
        compatible is False
        and probe["exit_code"] == 1
        and isinstance(reason, str)
        and reason in HERDR_ZCODE_DESKTOP_REFUSALS
        and isinstance(payload.get("message"), str)
        and "appVersion" in payload
        and (app is not None or payload["appVersion"] is None)
        and "minZcodeAppVersion" in payload
        and (minimum_supported or payload["minZcodeAppVersion"] is None)
    ):
        probe = {**probe, "reason": reason}
    else:
        return {**result, "probe": invalid}

    if cli_minimum is not None and minimum is not None and cli_minimum != minimum:
        return {
            **result,
            "probe": {**probe, "ok": False, "reason": "desktop_minimum_mismatch"},
        }
    return {
        "status": "compatible" if compatible else "incompatible",
        "compatible": compatible,
        "app_version": app,
        "min_zcode_app_version": minimum,
        "node_version": node,
        "electron_version": electron,
        "probe": probe,
    }


def inspect_herdr_zcode_prerequisites(
    inspector: Any, environment: dict[str, str], timeout: float
) -> dict[str, Any]:
    result = {}
    for name in ("node", "npm"):
        selected, reason = inspector.herdr_zcode_find_on_path(name, environment)
        probe, output = inspector.herdr_zcode_probe(
            selected,
            ("--version",),
            timeout,
            environment,
            skip_reason=reason,
            json_output=False,
        )
        version = inspector.herdr_zcode_semver(output)
        if probe["ok"] and version is None:
            probe = {**probe, "ok": False, "reason": "invalid_response"}
        result[name] = {
            "installed": selected is not None,
            "version": version,
            "supported": (
                inspector.herdr_zcode_version_at_least(
                    version, HERDR_ZCODE_NODE_MINIMUM
                )
                if name == "node"
                else version is not None
            ),
            "minimum": "20.0.0" if name == "node" else None,
            "probe": probe,
        }
    return result


def herdr_zcode_frontmatter_scalar_valid(value: str) -> bool:
    if not value or re.search(r"[\x00-\x08\x0a-\x1f\x7f-\x9f]", value):
        return False
    if value.startswith('"'):
        try:
            return isinstance(json.loads(value), str)
        except ValueError:
            return False
    if value.startswith("'"):
        return re.fullmatch(r"'(?:[^']|'')*'", value) is not None
    # Plain one-line scalars cannot start a collection, tag, anchor, or block.
    return not re.search(
        r"\A(?:[,\[\]{}#&*!|>%@`]|[-?:](?:[ \t]|$))|:(?:[ \t]|$)", value
    )


def herdr_zcode_frontmatter_valid(content: bytes) -> bool:
    try:
        text = content.decode("utf-8")
    except UnicodeError:
        return False
    match = re.match(r"\A---\r?\n(.*?)^---(?:\r?\n|\Z)", text, re.DOTALL | re.MULTILINE)
    if not match:
        return False
    block = match[1]
    if re.search(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f-\x9f\u2028\u2029]", block):
        return False
    fields = {}
    for line in block.splitlines():
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        field = re.fullmatch(r"([A-Za-z][A-Za-z0-9_-]*):[ \t]+(.+)", line)
        if field is None or field[1] in fields:
            return False
        value = field[2].strip()
        if not herdr_zcode_frontmatter_scalar_valid(value):
            return False
        fields[field[1]] = value
    return fields.get("name") in {
        "use-herdr-zcode",
        "'use-herdr-zcode'",
        '"use-herdr-zcode"',
    }


def read_herdr_zcode_skill_file(name: str, directory_fd: int) -> bytes | None:
    flags = os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK
    try:
        with os.fdopen(os.open(name, flags, dir_fd=directory_fd), "rb") as stream:
            if stat.S_ISREG(os.fstat(stream.fileno()).st_mode):
                return stream.read()
    except OSError:
        return None
    return None


def scan_herdr_zcode_skill(
    directory: Path | str,
    result: dict[str, Any],
    files: dict[str, Any],
    parent_fd: int | None = None,
) -> None:
    try:
        fd = os.open(
            directory, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW, dir_fd=parent_fd
        )
        try:
            with os.scandir(fd) as entries:
                for entry in entries:
                    relative = (
                        f"references/{entry.name}"
                        if parent_fd is not None
                        else entry.name
                    )
                    mode = entry.stat(follow_symlinks=False).st_mode
                    if (
                        parent_fd is None
                        and relative == "references"
                        and stat.S_ISDIR(mode)
                    ):
                        scan_herdr_zcode_skill(entry.name, result, files, fd)
                    elif relative in files and stat.S_ISREG(mode):
                        files[relative]["present"] = True
                        content = read_herdr_zcode_skill_file(entry.name, fd)
                        if content is None:
                            result["unsafe_tree"] = True
                            continue
                        files[relative]["sha256"] = hashlib.sha256(content).hexdigest()
                        if relative == "SKILL.md":
                            result["frontmatter_valid"] = herdr_zcode_frontmatter_valid(
                                content
                            )
                    else:
                        result["unexpected_entries"] = True
                        if (
                            not (stat.S_ISDIR(mode) or stat.S_ISREG(mode))
                            or relative in files
                            or relative == "references"
                        ):
                            result["unsafe_tree"] = True
        finally:
            os.close(fd)
    except OSError:
        result["unsafe_tree"] = True


def inspect_herdr_zcode_skill(inspector: Any) -> dict[str, Any]:
    files = {
        name: {"path": name, "present": False, "sha256": None}
        for name in inspector.HERDR_ZCODE_SKILL_FILES
    }
    result = {
        "status": "missing",
        "canonical_present": False,
        "duplicate": False,
        "unsafe_tree": False,
        "unexpected_entries": False,
        "frontmatter_valid": False,
        "files": list(files.values()),
        "shadowed_by_sibling_dirs": [],
    }
    try:
        canonical = Path.home() / ".agents/skills"
        roots = dict.fromkeys((inspector.effective_codex_skill_root(), canonical))
    except (OSError, RuntimeError, ValueError):
        return {**result, "status": "degraded", "unsafe_tree": True}
    copies = 0
    shadowed: list[str] = []
    for root in roots:
        for collision in inspector.detect_sibling_dir_shadowing(
            root, "use-herdr-zcode"
        ):
            if collision["path"] not in shadowed:
                shadowed.append(collision["path"])
        directory = root / "use-herdr-zcode"
        try:
            if inspector.skill_root_symlinked(root):
                result["unsafe_tree"] = True
                continue
            mode = directory.lstat().st_mode
        except FileNotFoundError:
            continue
        except (OSError, RuntimeError, ValueError):
            result["unsafe_tree"] = True
            continue
        copies += 1
        if root == canonical:
            result["canonical_present"] = True
        if not stat.S_ISDIR(mode):
            result["unsafe_tree"] = True
        elif root == canonical:
            scan_herdr_zcode_skill(directory, result, files)
    result["duplicate"] = copies > 1
    result["shadowed_by_sibling_dirs"] = sorted(shadowed)
    if shadowed:
        result["status"] = "degraded"
        result["reason"] = "shadowed_by_sibling_dir"
    elif copies or result["unsafe_tree"]:
        result["status"] = (
            "configured"
            if result["canonical_present"]
            and not result["duplicate"]
            and not result["unsafe_tree"]
            and not result["unexpected_entries"]
            and result["frontmatter_valid"]
            and all(file["sha256"] is not None for file in files.values())
            else "degraded"
        )
    return result


def inspect_global_herdr_zcode(inspector: Any, timeout: float) -> dict[str, Any]:
    environment = inspector.herdr_zcode_probe_environment()
    selected, selection = herdr_zcode_selection(inspector, environment)
    skip_reason = None
    if selected is None:
        skip_reason = (
            "executable_missing" if selection == "missing" else "unsafe_executable"
        )
    version_probe, version_payload = inspector.herdr_zcode_probe(
        selected, ("--version", "--json"), timeout, environment, skip_reason=skip_reason
    )
    desktop_probe, desktop_payload = inspector.herdr_zcode_probe(
        selected,
        ("--check-desktop", "--json"),
        timeout,
        environment,
        skip_reason=skip_reason,
        desktop_refusal=True,
    )
    cli = herdr_zcode_cli(
        inspector, selected, selection, version_probe, version_payload
    )
    return {
        "selection_state": selection,
        "cli": cli,
        "desktop": herdr_zcode_desktop(
            inspector, desktop_probe, desktop_payload, cli["min_zcode_app_version"]
        ),
        "installation_prerequisites": inspect_herdr_zcode_prerequisites(
            inspector, environment, timeout
        ),
        "paired_skill": inspect_herdr_zcode_skill(inspector),
    }


def inspect_external_skill_size_diagnostics(skill_dir: Path) -> dict[str, Any]:
    """Report-only size and ZCode metadataBudget observations for an external skill."""
    skill_md = skill_dir / "SKILL.md"
    result: dict[str, Any] = {
        "advisory_only": True,
        "present": False,
        "total_bytes": None,
        "body_bytes": None,
        "description_chars": None,
        "description_exceeds_1024_chars": None,
        "approaching_24000_bytes": None,
        "exceeds_24000_bytes": None,
        "zcode_metadata_budget_20000_chars": ZCODE_METADATA_BUDGET_CHARS,
        "within_zcode_metadata_budget": None,
    }
    try:
        if (
            skill_dir.is_symlink()
            or not skill_md.exists()
            or skill_md.is_symlink()
            or not skill_md.is_file()
        ):
            return result
        raw = skill_md.read_bytes()
    except OSError:
        return result
    total_bytes = len(raw)
    raw_front = re.match(rb"\A---\r?\n(.*?)\r?\n---(?:\r?\n|\Z)", raw, re.DOTALL)
    body_bytes = len(raw[raw_front.end() :]) if raw_front else total_bytes
    desc_chars: int | None = None
    if raw_front:
        front_lines = raw_front.group(1).decode("utf-8", errors="replace").splitlines()
        for idx, line in enumerate(front_lines):
            match = re.match(r"^description:\s*(.*)$", line)
            if match:
                val = match.group(1).strip()
                if not val or re.fullmatch(r"[|>](?:[+-]?[1-9]?|[1-9]?[+-]?)", val):
                    collected: list[str] = []
                    for cont in front_lines[idx + 1 :]:
                        if cont and not cont[0].isspace():
                            break
                        collected.append(cont.strip())
                    desc_text = " ".join(part for part in collected if part)
                else:
                    parts = [val]
                    for cont in front_lines[idx + 1 :]:
                        if not cont or not cont[0].isspace():
                            break
                        parts.append(cont.strip())
                    desc_text = " ".join(part for part in parts if part)
                    if (
                        len(desc_text) >= 2
                        and desc_text[0] == desc_text[-1]
                        and desc_text[0] in {"'", '"'}
                    ):
                        desc_text = desc_text[1:-1]
                desc_chars = len(desc_text)
                break
    result.update(
        present=True,
        total_bytes=total_bytes,
        body_bytes=body_bytes,
        description_chars=desc_chars,
        description_exceeds_1024_chars=(
            desc_chars > ZCODE_DESCRIPTION_DROP_CHARS
            if desc_chars is not None
            else None
        ),
        approaching_24000_bytes=(
            total_bytes >= EXTERNAL_SKILL_APPROACHING_BYTES
            or body_bytes >= EXTERNAL_SKILL_APPROACHING_BYTES
        ),
        exceeds_24000_bytes=(
            total_bytes > EXTERNAL_SKILL_BODY_ADVISORY_BYTES
            or body_bytes > EXTERNAL_SKILL_BODY_ADVISORY_BYTES
        ),
        within_zcode_metadata_budget=(
            desc_chars <= ZCODE_METADATA_BUDGET_CHARS
            if desc_chars is not None
            else None
        ),
    )
    return result


def _haeryong_service_status(
    inspector: Any,
    cli_raw: dict[str, Any],
    neutral_cwd: Path,
    timeout_seconds: float,
) -> dict[str, Any]:
    if not cli_raw.get("installed"):
        return {
            "status": "executable_missing",
            "running": None,
            "installed": None,
            "probe": inspector.skipped_probe("executable_missing"),
        }
    validated = cli_raw.get("validated_executable")
    if (
        not isinstance(validated, str)
        or not validated
        or cli_raw.get("identity_stable") is False
        or not cli_raw.get("arm64_macho")
    ):
        return {
            "status": "executable_unsafe",
            "running": None,
            "installed": None,
            "probe": inspector.skipped_probe("executable_unsafe"),
        }
    if not cli_raw.get("version_supported"):
        return {
            "status": "unsupported_version",
            "running": None,
            "installed": None,
            "probe": inspector.skipped_probe("unsupported_version"),
        }
    probe = inspector.json_probe(
        [validated, "service", "status", "--json"], neutral_cwd, timeout_seconds
    )
    normalized = inspector.normalized_probe(probe)
    raw_result = probe.get("result")
    if raw_result is None:
        if (
            not probe.get("timed_out")
            and normalized.get("error_code") == "invalid_json"
        ):
            normalized["ok"] = False
            return {
                "status": "invalid_response",
                "running": None,
                "installed": None,
                "error_code": "invalid_json",
                "probe": normalized,
            }
        return {
            "status": "unavailable",
            "running": None,
            "installed": None,
            "probe": normalized,
        }
    ok, data, env_error = inspector.parse_haeryong_envelope(raw_result)
    if probe.get("ok") and ok and data is not None:
        raw_running = data.get("running")
        storage = data.get("storage")
        if isinstance(raw_running, bool):
            running: bool | None = raw_running
        elif (
            data.get("control_ready") is True
            and isinstance(storage, dict)
            and storage.get("ready") is True
        ):
            running = True
        else:
            running = None
        installed = (
            data.get("installed") if isinstance(data.get("installed"), bool) else None
        )
        if running is True:
            status = "running"
        elif running is False:
            status = "stopped"
        else:
            status = "observed"
        return {
            "status": status,
            "running": running,
            "installed": installed,
            "probe": normalized,
        }
    normalized["ok"] = False
    if env_error:
        normalized.setdefault("error_code", env_error)
    if probe.get("timed_out"):
        status = "unavailable"
    elif env_error in inspector.HAERYONG_PROTOCOL_ERRORS:
        status = "invalid_response"
    else:
        status = "not_configured"
    result: dict[str, Any] = {
        "status": status,
        "running": None,
        "installed": None,
        "probe": normalized,
    }
    if env_error:
        result["error_code"] = env_error
    return result


def _haeryong_skill_pairing(
    cli_raw: dict[str, Any], paired_skill: dict[str, Any]
) -> dict[str, Any]:
    reported_version = cli_raw.get("reported_skill_version")
    reported_sha = cli_raw.get("reported_skill_sha256")
    canonical_path = paired_skill.get("canonical_path")
    observed_sha: str | None = None
    for installation in paired_skill.get("installations", []):
        if installation.get("path") == canonical_path:
            for file_entry in installation.get("files", []):
                if file_entry.get("path") == "SKILL.md":
                    sha = file_entry.get("sha256")
                    if isinstance(sha, str) and sha:
                        observed_sha = sha
                    break
            break
    if not isinstance(reported_sha, str) or not reported_sha:
        status = "cli_unobserved"
        matches: bool | None = None
    elif observed_sha is None:
        status = "skill_missing"
        matches = None
    elif observed_sha == reported_sha:
        status = "matched"
        matches = True
    else:
        status = "mismatch"
        matches = False
    return {
        "status": status,
        "reported_skill_version": reported_version
        if isinstance(reported_version, str)
        else None,
        "reported_skill_sha256": reported_sha
        if isinstance(reported_sha, str)
        else None,
        "observed_skill_sha256": observed_sha,
        "matches": matches,
    }


def _load_codegraph_probe() -> Any:
    module = sys.modules.get("aquarium_codegraph_probe")
    if module is not None:
        return module
    target = Path(__file__).resolve().parents[3] / "shared/probe_codegraph.py"
    spec = importlib.util.spec_from_file_location("aquarium_codegraph_probe", target)
    if spec is None or spec.loader is None:
        raise InspectionError("inspector_unavailable", "codegraph probe is unavailable")
    module = importlib.util.module_from_spec(spec)
    sys.modules["aquarium_codegraph_probe"] = module
    previous_bytecode = sys.dont_write_bytecode
    sys.dont_write_bytecode = True
    try:
        spec.loader.exec_module(module)
    except Exception:
        sys.modules.pop("aquarium_codegraph_probe", None)
        raise
    finally:
        sys.dont_write_bytecode = previous_bytecode
    return module


def inspect_global_haeryong(
    inspector: Any, neutral_cwd: Path, timeout_seconds: float
) -> dict[str, Any]:
    raw = inspector.inspect_haeryong_cli(neutral_cwd, timeout_seconds)
    paired_skill = inspect_canonical_agent_skill(
        inspector, "use-haeryong", inspector.HAERYONG_SKILL_FILES
    )
    service = _haeryong_service_status(inspector, raw, neutral_cwd, timeout_seconds)
    skill_pairing = _haeryong_skill_pairing(raw, paired_skill)
    size_diag = inspect_external_skill_size_diagnostics(
        Path(paired_skill["canonical_path"])
    )
    entry: dict[str, Any] = {"cli": cli_component(raw)}
    for key in (
        "status",
        "arm64_macho",
        "executable_sha256",
        "file_identity",
        "identity_stable",
        "regular_file",
        "safe_location",
        "symlinked",
        "reported_skill_version",
        "reported_skill_sha256",
    ):
        if key in raw:
            entry[key] = raw[key]
    entry["paired_skill"] = paired_skill
    entry["skill_pairing"] = skill_pairing
    entry["service"] = service
    entry["skill_size_diagnostics"] = size_diag
    return entry


def _playwright_chromium_cache_present() -> bool | None:
    override = os.environ.get("PLAYWRIGHT_BROWSERS_PATH", "").strip()
    if override == "0":
        return None
    if override:
        candidates = [Path(override).expanduser()]
    else:
        home = Path.home()
        candidates = [
            home / "Library/Caches/ms-playwright",
            home / ".cache/ms-playwright",
        ]
    for root in candidates:
        try:
            if not root.is_dir() or root.is_symlink():
                continue
            for child in root.iterdir():
                if child.name.startswith("chromium") and child.is_dir():
                    return True
        except OSError:
            continue
    return False


def _stack_diagram_runtime_prerequisites(
    inspector: Any, neutral_cwd: Path, timeout_seconds: float
) -> dict[str, Any]:
    discovered = inspector.shutil.which("python3")
    python_bin = discovered if isinstance(discovered, str) and discovered else None
    if python_bin is None:
        return {
            "python": {
                "installed": False,
                "executable": None,
                "version": None,
                "minimum": "3.9.0",
                "supported": False,
                "probe": inspector.skipped_probe("executable_missing"),
            },
            "playwright": {
                "optional": True,
                "installed": False,
                "chromium_available": None,
                "status": "unverifiable",
                "probe": inspector.skipped_probe("python_missing"),
            },
        }
    py_probe = inspector.json_probe(
        [
            python_bin,
            "-I",
            "-c",
            (
                "import json, sys; "
                "v = sys.version_info; "
                "print(json.dumps({'version': f'{v[0]}.{v[1]}.{v[2]}', "
                "'major': v[0], 'minor': v[1], 'micro': v[2]}))"
            ),
        ],
        neutral_cwd,
        timeout_seconds,
    )
    py_norm = inspector.normalized_probe(py_probe)
    py_result = py_probe.get("result") if py_probe.get("ok") else None
    py_version: str | None = None
    py_supported = False
    if (
        isinstance(py_result, dict)
        and isinstance(py_result.get("version"), str)
        and isinstance(py_result.get("major"), int)
        and isinstance(py_result.get("minor"), int)
    ):
        py_version = py_result["version"]
        py_supported = (py_result["major"], py_result["minor"]) >= (3, 9)
    python_info = {
        "installed": True,
        "executable": python_bin,
        "version": py_version,
        "minimum": "3.9.0",
        "supported": py_supported,
        "probe": py_norm,
    }
    if not py_supported:
        return {
            "python": python_info,
            "playwright": {
                "optional": True,
                "installed": False,
                "chromium_available": None,
                "status": "unverifiable",
                "probe": inspector.skipped_probe("python_unsupported"),
            },
        }
    pw_probe = inspector.json_probe(
        [
            python_bin,
            "-I",
            "-c",
            (
                "import importlib.util, json; "
                "print(json.dumps({'installed': "
                "importlib.util.find_spec('playwright') is not None}))"
            ),
        ],
        neutral_cwd,
        timeout_seconds,
    )
    pw_norm = inspector.normalized_probe(pw_probe)
    pw_result = pw_probe.get("result") if pw_probe.get("ok") else None
    if isinstance(pw_result, dict) and isinstance(pw_result.get("installed"), bool):
        pw_installed = pw_result["installed"]
        if pw_installed:
            chromium_ok = _playwright_chromium_cache_present()
            if chromium_ok is True:
                pw_status = "available"
            elif chromium_ok is False:
                pw_status = "playwright_only"
            else:
                pw_status = "unverifiable"
        else:
            chromium_ok = False
            pw_status = "not_installed"
    else:
        pw_installed = False
        chromium_ok = None
        pw_status = "unverifiable"
    return {
        "python": python_info,
        "playwright": {
            "optional": True,
            "installed": pw_installed,
            "chromium_available": chromium_ok,
            "status": pw_status,
            "probe": pw_norm,
        },
    }


def inspect_global_stack_diagram(
    inspector: Any,
    neutral_cwd: Path,
    timeout_seconds: float,
    *,
    explicitly_selected: bool = False,
) -> dict[str, Any]:
    agent_skill = inspect_canonical_agent_skill(
        inspector, "stack-diagram", inspector.STACK_DIAGRAM_SKILL_FILES
    )
    status = agent_skill.get("status", "missing")
    if (
        not explicitly_selected
        and status == "missing"
        and not agent_skill.get("installations")
    ):
        runtime_prerequisites = {
            "python": {
                "installed": None,
                "executable": None,
                "version": None,
                "minimum": "3.9.0",
                "supported": None,
                "probe": inspector.skipped_probe("skill_not_installed"),
            },
            "playwright": {
                "optional": True,
                "installed": None,
                "chromium_available": None,
                "status": "not_checked",
                "probe": inspector.skipped_probe("skill_not_installed"),
            },
        }
    else:
        runtime_prerequisites = _stack_diagram_runtime_prerequisites(
            inspector, neutral_cwd, timeout_seconds
        )
    size_diag = inspect_external_skill_size_diagnostics(
        Path(agent_skill["canonical_path"])
    )
    return {
        "catalog_status": "active",
        "setup_supported": True,
        "optional": True,
        "supported_range": ">=0.8.0",
        "installed": status == "configured",
        "complete_tree_verified": False,
        "verification_scope": "structure_only",
        "status": status,
        "agent_skill": agent_skill,
        "runtime_prerequisites": runtime_prerequisites,
        "skill_size_diagnostics": size_diag,
    }


def resolve_working_directory(requested_path: str | None) -> Path:
    try:
        working_directory = (
            Path(requested_path).expanduser() if requested_path else Path.cwd()
        ).resolve(strict=True)
    except (OSError, RuntimeError) as error:
        raise InspectionError(
            "invalid_working_directory", "working directory is unavailable"
        ) from error
    if not working_directory.is_dir():
        raise InspectionError(
            "invalid_working_directory", "working directory must be a directory"
        )
    return working_directory


def _inspect_agy_plugin_list(
    inspector: Any, neutral_cwd: Path, timeout_seconds: float
) -> tuple[dict[str, Any], dict[str, dict[str, Any]] | None]:
    agy_bin = inspector.shutil.which("agy")
    if not agy_bin:
        return (
            {
                "status": "unverifiable",
                "reason": "agy_executable_missing",
                "probe": inspector.skipped_probe("executable_missing"),
            },
            None,
        )
    probe = inspector.json_probe(
        [agy_bin, "plugin", "list", "--json"], neutral_cwd, timeout_seconds
    )
    normalized = inspector.normalized_probe(probe)
    if not probe["ok"]:
        return (
            {
                "status": "unverifiable",
                "reason": "plugin_list_probe_failed",
                "probe": normalized,
            },
            None,
        )
    payload = probe.get("result")
    raw_items: Any = None
    if isinstance(payload, list):
        raw_items = payload
    elif isinstance(payload, dict):
        if isinstance(payload.get("plugins"), list):
            raw_items = payload["plugins"]
        elif isinstance(payload.get("installed"), list):
            raw_items = payload["installed"]
    if not isinstance(raw_items, list):
        return (
            {
                "status": "unverifiable",
                "reason": "plugin_list_invalid",
                "probe": normalized,
            },
            None,
        )
    plugins: dict[str, dict[str, Any]] = {}
    for item in raw_items:
        if not isinstance(item, dict):
            continue
        plugin_id = item.get("name") or item.get("id")
        if isinstance(plugin_id, str) and plugin_id.strip():
            plugins[plugin_id.strip()] = item
    return {"status": "observed", "probe": normalized}, plugins


def _hash_directory_tree(
    root: Path, *, exclude: set[str] | None = None
) -> tuple[str | None, bool]:
    """Compute deterministic tree SHA-256 over regular files; fail closed on symlinks."""
    excluded = exclude or set()
    if root.is_symlink() or not root.is_dir():
        return None, True
    rows: list[tuple[str, str]] = []
    try:
        for current, dirs, files, fd in os.fwalk(root, follow_symlinks=False):
            rel_parent = Path(current).relative_to(root)
            for name in list(dirs):
                mode = os.stat(name, dir_fd=fd, follow_symlinks=False).st_mode
                if not stat.S_ISDIR(mode):
                    return None, True
            for name in files:
                rel = (
                    (rel_parent / name).as_posix() if rel_parent != Path(".") else name
                )
                if rel in excluded:
                    continue
                mode = os.stat(name, dir_fd=fd, follow_symlinks=False).st_mode
                if not stat.S_ISREG(mode):
                    return None, True
                file_fd = os.open(
                    name, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK, dir_fd=fd
                )
                with os.fdopen(file_fd, "rb") as stream:
                    digest = hashlib.sha256(stream.read()).hexdigest()
                rows.append((rel, digest))
    except OSError:
        return None, True
    rows.sort(key=lambda pair: pair[0])
    combined = hashlib.sha256()
    for rel, digest in rows:
        combined.update(f"{digest}  {rel}\n".encode())
    return combined.hexdigest(), False


def snapshot_agy_fast_local_rules(plugin_dir: Path) -> dict[str, Any]:
    """Inspect rules/AGENTS.local.md safely without exposing its contents."""
    local_rules = plugin_dir / AGY_FAST_LOCAL_RULES_RELPATH
    backup_root = str(Path.home() / ".aquarium" / "backups" / "plugins")
    result: dict[str, Any] = {
        "path": str(local_rules),
        "present": False,
        "regular_file": False,
        "symlinked": False,
        "sha256": None,
        "preserved_on_update": True,
        "backup_root": backup_root,
    }
    try:
        # Check ancestors inside plugin_dir for symlinks
        if plugin_dir.is_symlink() or (plugin_dir / "rules").is_symlink():
            result["symlinked"] = True
            return result
        info = local_rules.lstat()
    except FileNotFoundError:
        return result
    except OSError:
        return result
    result["present"] = True
    if stat.S_ISLNK(info.st_mode):
        result["symlinked"] = True
        return result
    if not stat.S_ISREG(info.st_mode):
        return result
    result["regular_file"] = True
    try:
        fd = os.open(local_rules, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
        with os.fdopen(fd, "rb") as stream:
            result["sha256"] = hashlib.sha256(stream.read()).hexdigest()
    except OSError:
        result["regular_file"] = False
    return result


def verify_agy_fast_local_rules_snapshot(
    plugin_dir: Path, expected_sha256: str | None
) -> dict[str, Any]:
    """Fail-closed post-restore check for agy-fast rules/AGENTS.local.md."""
    current = snapshot_agy_fast_local_rules(plugin_dir)
    if expected_sha256 is None:
        ok = not current["present"] and not current["symlinked"]
    else:
        ok = (
            current["present"]
            and current["regular_file"]
            and not current["symlinked"]
            and current["sha256"] == expected_sha256
        )
    return {
        "ok": ok,
        "expected_sha256": expected_sha256,
        "observed": current,
        **({} if ok else {"reason": "local_rules_sha256_mismatch"}),
    }


def inspect_agy_fast_companion(
    inspector: Any,
    neutral_cwd: Path,
    timeout_seconds: float,
    plugin_list_info: dict[str, Any],
    plugins: dict[str, dict[str, Any]] | None,
) -> dict[str, Any]:
    canonical_dir = Path.home() / ".gemini" / "config" / "plugins" / "agy-fast"
    backup_root = str(Path.home() / ".aquarium" / "backups" / "plugins")
    node_env = inspector.herdr_zcode_probe_environment()
    node_selected, node_reason = inspector.herdr_zcode_find_on_path("node", node_env)
    node_probe, node_output = inspector.herdr_zcode_probe(
        node_selected,
        ("--version",),
        timeout_seconds,
        node_env,
        skip_reason=node_reason,
        json_output=False,
    )
    node_version = inspector.herdr_zcode_semver(node_output)
    node_supported = inspector.herdr_zcode_version_at_least(
        node_version, HERDR_ZCODE_NODE_MINIMUM
    )
    node_prereq = {
        "installed": node_selected is not None,
        "version": node_version,
        "supported": node_supported,
        "minimum": "20.0.0",
        "probe": node_probe,
    }
    listed = plugins.get("agy-fast") if plugins is not None else None
    listed_enabled = listed.get("enabled") is not False if listed is not None else None
    dir_symlinked = (
        inspector.skill_root_symlinked(canonical_dir.parent)
        or canonical_dir.is_symlink()
    )
    dir_present = not dir_symlinked and canonical_dir.is_dir()
    local_rules = (
        snapshot_agy_fast_local_rules(canonical_dir)
        if dir_present
        else {
            "path": str(canonical_dir / AGY_FAST_LOCAL_RULES_RELPATH),
            "present": False,
            "regular_file": False,
            "symlinked": dir_symlinked,
            "sha256": None,
            "preserved_on_update": True,
            "backup_root": backup_root,
        }
    )
    tree_sha256 = None
    tree_unsafe = dir_symlinked
    if dir_present:
        tree_sha256, tree_unsafe = _hash_directory_tree(
            canonical_dir, exclude={AGY_FAST_LOCAL_RULES_RELPATH}
        )
    validate_result: dict[str, Any] = {
        "status": "not_checked",
        "probe": inspector.skipped_probe("not_applicable"),
    }
    agy_bin = inspector.shutil.which("agy")
    if dir_present and not tree_unsafe and agy_bin:
        val_probe = inspector.json_probe(
            [agy_bin, "plugin", "validate", "--strict", "--json", str(canonical_dir)],
            neutral_cwd,
            timeout_seconds,
        )
        findings = (
            val_probe.get("result", {}).get("findings")
            if isinstance(val_probe.get("result"), dict)
            else None
        )
        valid_ok = val_probe["ok"] and findings == []
        validate_result = {
            "status": "valid" if valid_ok else "invalid",
            "probe": inspector.normalized_probe(val_probe),
        }
    elif dir_present and not agy_bin:
        validate_result = {
            "status": "unverifiable",
            "probe": inspector.skipped_probe("executable_missing"),
        }

    reason: str | None = None
    if dir_symlinked or tree_unsafe:
        status = "degraded"
        reason = "unsafe_plugin_tree"
    elif local_rules["present"] and (
        local_rules["symlinked"] or not local_rules["regular_file"]
    ):
        status = "degraded"
        reason = "unsafe_user_local_rules"
    elif not dir_present and listed is None:
        status = "missing"
    elif not node_supported:
        status = "degraded"
        reason = "node_prerequisite_unmet"
    elif listed is not None and listed_enabled is False:
        status = "degraded"
        reason = "plugin_disabled"
    elif validate_result["status"] == "invalid":
        status = "degraded"
        reason = "plugin_validation_failed"
    elif (
        not dir_present
        or plugin_list_info["status"] != "observed"
        or validate_result["status"] != "valid"
    ):
        status = "unverifiable"
        reason = (
            "plugin_list_unverifiable"
            if plugin_list_info["status"] != "observed"
            else "plugin_validation_unverifiable"
        )
    else:
        status = "configured"

    entry: dict[str, Any] = {
        "kind": "plugin",
        "id": "agy-fast",
        "source": AGY_FAST_SOURCE,
        "pin": None,
        "required_for": ["agy"],
        "status": status,
        "canonical_path": str(canonical_dir),
        "backup_root": backup_root,
        "installed": dir_present,
        "listed_in_agy": listed is not None,
        "enabled": listed_enabled,
        "node_prerequisite": node_prereq,
        "plugin_list": plugin_list_info,
        "validation": validate_result,
        "tree_sha256_excluding_local_rules": tree_sha256,
        "user_local_rules": local_rules,
        "verification_scope": "offline_local",
    }
    if reason is not None:
        entry["reason"] = reason
    return entry


def inspect_gemini_frontend_design_companion(
    inspector: Any,
    plugin_list_info: dict[str, Any],
    plugins: dict[str, dict[str, Any]] | None,
) -> dict[str, Any]:
    home = Path.home()
    canonical_root = home / ".gemini" / "config" / "skills"
    shared_root = home / ".agents" / "skills"
    legacy_root = home / ".gemini" / "antigravity-cli" / "skills"
    canonical_dir = canonical_root / "gemini-frontend-design"
    demolab_dir = home / ".gemini" / "config" / "plugins" / "demolab"
    backup_root = str(home / ".aquarium" / "backups" / "skills")

    demolab_listed = plugins.get("demolab") if plugins is not None else None
    demolab_dir_present = (
        not inspector.skill_root_symlinked(demolab_dir.parent)
        and not demolab_dir.is_symlink()
        and demolab_dir.is_dir()
    )
    if demolab_listed is not None:
        demolab_state = (
            "disabled" if demolab_listed.get("enabled") is False else "enabled"
        )
    elif demolab_dir_present and plugin_list_info["status"] != "observed":
        demolab_state = "unverifiable"
    else:
        demolab_state = "absent"

    standalone_paths: list[dict[str, Any]] = []
    shadowed: list[str] = []
    for scope_name, root in (
        ("agy_canonical", canonical_root),
        ("cross_host_shared", shared_root),
        ("agy_cli_legacy", legacy_root),
    ):
        for collision in inspector.detect_sibling_dir_shadowing(
            root, "gemini-frontend-design"
        ):
            if collision["path"] not in shadowed:
                shadowed.append(collision["path"])
        target = root / "gemini-frontend-design"
        if inspector.skill_root_symlinked(root):
            standalone_paths.append(
                {
                    "scope": scope_name,
                    "path": str(target),
                    "symlinked": True,
                    "frontmatter_valid": False,
                }
            )
            continue
        if not target.exists() and not target.is_symlink():
            continue
        present, symlinked = inspector.safe_skill_file_state(target, "SKILL.md")
        standalone_paths.append(
            {
                "scope": scope_name,
                "path": str(target),
                "symlinked": symlinked,
                "skill_file_present": present,
                "frontmatter_valid": present
                and inspector.frontmatter_name(target / "SKILL.md")
                == "gemini-frontend-design",
            }
        )

    satisfied_via: str | None = None
    reason: str | None = None
    if shadowed:
        status = "degraded"
        reason = "shadowed_by_sibling_dir"
    elif demolab_state == "disabled":
        status = "degraded"
        reason = "disabled_plugin_conflict"
    elif demolab_state == "enabled":
        satisfied_via = "demolab"
        if standalone_paths:
            status = "degraded"
            reason = "duplicate_with_plugin"
        else:
            status = "satisfied_via_plugin"
    elif demolab_state == "unverifiable":
        status = "unverifiable"
        reason = "plugin_list_unverifiable"
    else:
        if not standalone_paths:
            status = "missing"
        elif any(item["scope"] == "cross_host_shared" for item in standalone_paths):
            status = "degraded"
            reason = "cross_host_skill_leak"
        elif len(standalone_paths) > 1:
            status = "degraded"
            reason = "duplicate_standalone"
        else:
            sole = standalone_paths[0]
            if (
                sole["scope"] == "agy_canonical"
                and not sole["symlinked"]
                and sole.get("skill_file_present")
                and sole["frontmatter_valid"]
            ):
                status = "configured"
            else:
                status = "degraded"
                reason = (
                    "non_canonical_location"
                    if sole["scope"] != "agy_canonical"
                    else "invalid_standalone_skill"
                )

    entry: dict[str, Any] = {
        "kind": "skill",
        "id": "gemini-frontend-design",
        "source": GEMINI_FRONTEND_DESIGN_SOURCE,
        "pin": None,
        "required_for": ["agy"],
        "status": status,
        "canonical_path": str(canonical_dir),
        "backup_root": backup_root,
        "demolab_plugin": {
            "state": demolab_state,
            "path": str(demolab_dir),
            "directory_present": demolab_dir_present,
            "plugin_list": plugin_list_info,
        },
        "standalone_installations": standalone_paths,
        "shadowed_by_sibling_dirs": sorted(shadowed),
        "verification_scope": "offline_local",
    }
    if satisfied_via is not None:
        entry["satisfied_via_plugin"] = satisfied_via
    if reason is not None:
        entry["reason"] = reason
    return entry


def inspect_host_companions(
    inspector: Any,
    host: str,
    neutral_cwd: Path,
    timeout_seconds: float,
    *,
    include_companions: bool,
) -> dict[str, list[dict[str, Any]]]:
    if host != "agy" or not include_companions:
        return {host: []}
    plugin_list_info, plugins = _inspect_agy_plugin_list(
        inspector, neutral_cwd, timeout_seconds
    )
    return {
        "agy": [
            inspect_agy_fast_companion(
                inspector, neutral_cwd, timeout_seconds, plugin_list_info, plugins
            ),
            inspect_gemini_frontend_design_companion(
                inspector, plugin_list_info, plugins
            ),
        ]
    }


def collect_skill_shadowing(
    tools: dict[str, Any], host_companions: dict[str, list[dict[str, Any]]]
) -> dict[str, Any]:
    collisions: list[dict[str, str]] = []
    seen: set[tuple[str, str]] = set()

    def record(skill_name: str, paths: Any) -> None:
        if not isinstance(paths, list):
            return
        for path in paths:
            if isinstance(path, str) and (skill_name, path) not in seen:
                seen.add((skill_name, path))
                collisions.append({"name": skill_name, "path": path})

    paired_names = {
        "sanho": "use-sanho",
        "dolgorae": "use-dolgorae",
        "mulgae": "use-mulgae",
        "herdr-zcode": "use-herdr-zcode",
        "gaori": "use-gaori",
        "haepari": "use-haepari",
        "haeryong": "use-haeryong",
    }
    for tool_name, skill_name in paired_names.items():
        entry = tools.get(tool_name)
        if isinstance(entry, dict) and isinstance(entry.get("paired_skill"), dict):
            record(skill_name, entry["paired_skill"].get("shadowed_by_sibling_dirs"))
    if isinstance(tools.get("gaori"), dict) and isinstance(
        tools["gaori"].get("status_skill"), dict
    ):
        record(
            "use-gaori-status",
            tools["gaori"]["status_skill"].get("shadowed_by_sibling_dirs"),
        )
    for multi_tool in ("podway", "sorage"):
        entry = tools.get(multi_tool)
        if isinstance(entry, dict) and isinstance(entry.get("paired_skills"), dict):
            for skill_name, skill_data in entry["paired_skills"].items():
                if isinstance(skill_data, dict):
                    record(skill_name, skill_data.get("shadowed_by_sibling_dirs"))
    if isinstance(tools.get("lora"), dict) and isinstance(
        tools["lora"].get("skills"), dict
    ):
        for skill_name, skill_data in tools["lora"]["skills"].items():
            if isinstance(skill_data, dict):
                record(skill_name, skill_data.get("shadowed_by_sibling_dirs"))
    for single_tool, skill_name in (
        ("deslop", "deslop"),
        ("humanizer", "humanizer"),
        ("im-not-ai", "humanize-korean"),
        ("stack-diagram", "stack-diagram"),
    ):
        entry = tools.get(single_tool)
        if isinstance(entry, dict) and isinstance(entry.get("agent_skill"), dict):
            record(skill_name, entry["agent_skill"].get("shadowed_by_sibling_dirs"))
    for entries in host_companions.values():
        for companion in entries:
            if isinstance(companion, dict) and isinstance(companion.get("id"), str):
                record(companion["id"], companion.get("shadowed_by_sibling_dirs"))
    collisions.sort(key=lambda item: (item["name"], item["path"]))
    return {
        "status": "degraded" if collisions else "clean",
        "reason": "shadowed_by_sibling_dir" if collisions else None,
        "collisions": collisions,
    }


def _local_backup_roots() -> dict[str, str]:
    base = Path.home() / ".aquarium" / "backups"
    return {
        "skills": str(base / "skills"),
        "plugins": str(base / "plugins"),
    }


def _resolve_host_profile(explicit_host: str | None = None) -> str:
    if explicit_host is not None:
        if explicit_host not in SUPPORTED_HOSTS:
            raise InspectionError(
                "invalid_arguments",
                f"--host must be one of {', '.join(SUPPORTED_HOSTS)}",
            )
        return explicit_host
    env_hosts: list[str] = []
    if os.environ.get("CODEX_HOME", "").strip():
        env_hosts.append("codex")
    if os.environ.get("CLAUDE_CONFIG_DIR", "").strip():
        env_hosts.append("claude")
    if len(env_hosts) == 1:
        return env_hosts[0]
    home = Path.home()
    found_markers: list[str] = []
    for candidate_host, marker in (
        ("agy", home / ".gemini" / "config"),
        ("claude", home / ".claude"),
        ("codex", home / ".codex"),
        ("zcode", home / ".zcode"),
    ):
        try:
            if marker.exists():
                found_markers.append(candidate_host)
        except OSError:
            continue
    if len(found_markers) == 1:
        return found_markers[0]
    return "codex"


def inspect_global(
    repository: str | None,
    timeout_seconds: float,
    include_sorage_initialization: bool = False,
    components: tuple[str, ...] | None = None,
    codex_homes: tuple[str, ...] = (),
    verify_ouroboros_release: bool = False,
    sorage_upgrade_preflight_complete: bool = False,
    host: str | None = None,
    include_host_companions: bool | None = None,
) -> dict[str, Any]:
    inspector = load_inspector()
    active_host = _resolve_host_profile(host)
    unscoped = components is None or set(components) == set(GLOBAL_COMPONENTS)
    probe_companions = (
        include_host_companions if include_host_companions is not None else unscoped
    )
    root = resolve_working_directory(repository)
    neutral_cwd = Path(root.anchor)
    requested_components = set(components or GLOBAL_COMPONENTS)
    selected_components = tuple(
        name for name in GLOBAL_COMPONENTS if name in requested_components
    )
    raw_tools: dict[str, dict[str, Any]] = {}
    if "mise" in requested_components:
        raw_tools["mise"] = inspector.inspect_mise(timeout_seconds)
    if "sanho" in requested_components:
        raw_tools["sanho"] = inspect_versioned_cli(
            inspector,
            "sanho",
            neutral_cwd,
            timeout_seconds,
            ["version", "--json"],
            inspector.supported_sanho_version,
        )
    if "dolgorae" in requested_components:
        raw_tools["dolgorae"] = inspector.inspect_dolgorae(neutral_cwd, timeout_seconds)
    if "mulgae" in requested_components:
        raw_tools["mulgae"] = inspect_versioned_cli(
            inspector,
            "mulgae",
            neutral_cwd,
            timeout_seconds,
            ["version", "--json"],
            inspector.supported_mulgae_version,
            platform_required=True,
        )
    if "gaori" in requested_components:
        raw_tools["gaori"] = inspect_versioned_cli(
            inspector,
            "gaori",
            neutral_cwd,
            timeout_seconds,
            ["version", "--json"],
            inspector.supported_gaori_version,
            normalizer=inspector.normalize_gaori_version_probe,
            version_parser=inspector.gaori_version_from_probe,
        )
    if "sorage" in requested_components:
        raw_tools["sorage"] = inspect_global_sorage(
            inspector,
            root,
            timeout_seconds,
            include_sorage_initialization,
            sorage_upgrade_preflight_complete,
        )
    if "podway" in requested_components:
        raw_tools["podway"] = inspect_global_podway(inspector, root, timeout_seconds)
    if "haepari" in requested_components:
        raw_tools["haepari"] = inspector.inspect_haepari_cli(
            neutral_cwd, timeout_seconds
        )
    skill_specs = {
        "sanho": ("use-sanho", inspector.SANHO_SKILL_FILES),
        "dolgorae": ("use-dolgorae", inspector.DOLGORAE_SKILL_FILES),
        "mulgae": ("use-mulgae", inspector.MULGAE_SKILL_FILES),
        "gaori": ("use-gaori", inspector.GAORI_SKILL_FILES),
        "haepari": ("use-haepari", inspector.HAEPARI_SKILL_FILES),
    }
    for name, (skill_name, files) in skill_specs.items():
        if name not in raw_tools:
            continue
        raw_tools[name]["agent_skill"] = inspect_canonical_agent_skill(
            inspector, skill_name, files
        )
    if "sorage" in raw_tools:
        sorage_skills = {
            "use-sorage": inspect_canonical_agent_skill(
                inspector, "use-sorage", inspector.SORAGE_SKILL_FILES
            ),
            "start-exchange": inspect_canonical_agent_skill(
                inspector,
                "start-exchange",
                inspector.SORAGE_START_EXCHANGE_SKILL_FILES,
            ),
            "join-exchange": inspect_canonical_agent_skill(
                inspector,
                "join-exchange",
                inspector.SORAGE_JOIN_EXCHANGE_SKILL_FILES,
            ),
            "supervise-channel": inspect_canonical_agent_skill(
                inspector,
                "supervise-channel",
                inspector.SORAGE_SUPERVISE_CHANNEL_SKILL_FILES,
            ),
            "report-channel": inspect_canonical_agent_skill(
                inspector,
                "report-channel",
                inspector.SORAGE_REPORT_CHANNEL_SKILL_FILES,
            ),
        }
        raw_tools["sorage"]["paired_skills"] = sorage_skills
        raw_tools["sorage"]["agent_skill"] = sorage_skills["use-sorage"]
    if "gaori" in raw_tools:
        raw_tools["gaori"]["status_skill"] = inspect_canonical_agent_skill(
            inspector, "use-gaori-status", inspector.GAORI_STATUS_SKILL_FILES
        )
    if "haepari" in raw_tools:
        raw_tools["haepari"]["controller"] = inspector.haepari_controller_state(
            raw_tools["haepari"], neutral_cwd, timeout_seconds
        )
    if "mulgae" in raw_tools:
        raw_tools["mulgae"]["installation_prerequisites"] = (
            inspector.inspect_mulgae_installation_prerequisites(
                neutral_cwd,
                timeout_seconds,
                environment_overrides={"GOTOOLCHAIN": "local"},
            )
        )
    for name in ("mulgae", "gaori", "sorage"):
        if name not in raw_tools:
            continue
        raw_tools[name]["global_mcp"] = inspect_global_mcp(
            inspector,
            name,
            raw_tools[name]["executable"],
            root,
            timeout_seconds,
            host=active_host,
        )
    tools: dict[str, Any] = {}
    if "herdr-zcode" in requested_components:
        tools["herdr-zcode"] = inspect_global_herdr_zcode(inspector, timeout_seconds)
    if "haeryong" in requested_components:
        tools["haeryong"] = inspect_global_haeryong(
            inspector, neutral_cwd, timeout_seconds
        )
    if "stack-diagram" in requested_components:
        tools["stack-diagram"] = inspect_global_stack_diagram(
            inspector,
            neutral_cwd,
            timeout_seconds,
            explicitly_selected=not unscoped,
        )
    if "codegraph" in requested_components:
        cg_probe = _load_codegraph_probe().probe_codegraph(
            repository=None,
            host=active_host,
            timeout=timeout_seconds,
        )
        tools["codegraph"] = {
            "cli": cg_probe["cli"],
            "global_mcp": cg_probe["mcp"],
            "status": cg_probe["status"],
            "install_markers": cg_probe["install_markers"],
        }
    for name, raw in raw_tools.items():
        entry: dict[str, Any] = {"cli": cli_component(raw)}
        if "agent_skill" in raw:
            entry["paired_skill"] = raw["agent_skill"]
        if "status_skill" in raw:
            entry["status_skill"] = raw["status_skill"]
        if "global_mcp" in raw:
            entry["global_mcp"] = raw["global_mcp"]
        if "installation_prerequisites" in raw:
            entry["installation_prerequisites"] = raw["installation_prerequisites"]
        if name == "dolgorae":
            for key in (
                "status",
                "arm64_macho",
                "capabilities_compatible",
                "capability_sha256",
                "executable_sha256",
                "file_identity",
                "identity_stable",
                "regular_file",
                "safe_location",
                "symlinked",
            ):
                if key in raw:
                    entry[key] = raw[key]
        if name == "podway":
            entry["identity"] = raw["identity"]
            entry["identity_probe"] = raw["probes"]["identity"]
            entry["paired_skills"] = raw["paired_skills"]
            entry["status"] = (
                "configured"
                if raw["status"] == "installed"
                and all(
                    skill["status"] == "configured"
                    for skill in raw["paired_skills"].values()
                )
                else "degraded"
                if raw["installed"]
                else raw["status"]
            )
        if name == "haepari":
            for key in (
                "status",
                "arm64_macho",
                "capabilities_compatible",
                "backend_capabilities",
                "executable_sha256",
                "reported_executable_sha256",
                "file_identity",
                "identity_stable",
                "regular_file",
                "safe_location",
                "symlinked",
            ):
                if key in raw:
                    entry[key] = raw[key]
            entry["controller"] = raw["controller"]
        if name == "sorage":
            entry["paired_skills"] = raw["paired_skills"]
            entry["preflight_probe"] = raw["probes"].get(
                "preflight", inspector.skipped_probe("not_requested")
            )
            entry["initialization_status"] = raw.get("initialization_status")
            entry["initialization_probe"] = raw["probes"]["doctor"]
        tools[name] = entry

    if "ouroboros" in requested_components:
        try:
            if active_host == "codex":
                tools["ouroboros"] = inspect_ouroboros(
                    inspector,
                    neutral_cwd,
                    timeout_seconds,
                    codex_homes,
                    verify_ouroboros_release,
                )
            else:
                tools["ouroboros"] = inspect_ouroboros(
                    inspector,
                    neutral_cwd,
                    timeout_seconds,
                    codex_homes,
                    verify_ouroboros_release,
                    host=active_host,
                )
        except InvalidCodexHome as error:
            raise InspectionError(
                "invalid_codex_home", "Codex home is unavailable or invalid"
            ) from error
    if "lora" in requested_components:
        tools["lora"] = inspector.inspect_lora()
    if "deslop" in requested_components:
        tools["deslop"] = inspector.inspect_deslop()
    if "humanizer" in requested_components:
        tools["humanizer"] = inspector.inspect_humanizer()
    if "im-not-ai" in requested_components:
        tools["im-not-ai"] = inspector.inspect_im_not_ai()
    if "aquarium-status" in requested_components:
        tools["aquarium-status"] = inspect_aquarium_status()
    if "aquarium-python" in requested_components:
        script = (
            Path(__file__).resolve().parents[3] / "tools/aquarium-python/runtime.py"
        )
        spec = importlib.util.spec_from_file_location("aquarium_python_runtime", script)
        module = importlib.util.module_from_spec(spec)
        previous_bytecode = sys.dont_write_bytecode
        sys.dont_write_bytecode = True
        try:
            spec.loader.exec_module(module)
        finally:
            sys.dont_write_bytecode = previous_bytecode
        tools["aquarium-python"] = module.inspect()
    tools = {name: tools[name] for name in selected_components}
    host_companions = inspect_host_companions(
        inspector,
        active_host,
        neutral_cwd,
        timeout_seconds,
        include_companions=probe_companions,
    )
    host_skill_links = (
        inspector.inspect_claude_skill_links()
        if active_host == "claude" and (probe_companions or host == "claude")
        else None
    )
    host_hooks = (
        inspector.inspect_codex_hooks_feature()
        if active_host == "codex" and (probe_companions or host == "codex")
        else None
    )
    host_legacy_plugins = (
        inspector.inspect_zcode_legacy_orphans()
        if active_host == "zcode" and (probe_companions or host == "zcode")
        else None
    )
    return {
        "schema_version": SCHEMA_VERSION,
        "inspection_scope": "user_global",
        "host": active_host,
        "host_companions": host_companions,
        "skill_shadowing": collect_skill_shadowing(tools, host_companions),
        "host_skill_links": host_skill_links,
        "host_hooks": host_hooks,
        "host_legacy_plugins": host_legacy_plugins,
        "backup_roots": _local_backup_roots(),
        "tools": tools,
    }


def parse_arguments() -> argparse.Namespace:
    max_command_timeout_seconds = load_inspector().MAX_COMMAND_TIMEOUT_SECONDS
    parser = JsonArgumentParser(description=__doc__)
    parser.add_argument(
        "--host",
        choices=SUPPORTED_HOSTS,
        default=None,
        help="Target host profile (agy, claude, codex, zcode); auto-detected when omitted",
    )
    parser.add_argument(
        "--include-host-companions",
        action="store_true",
        default=None,
        help="Force host-scoped companion inspection even when --component filters tools",
    )
    parser.add_argument(
        "--repository",
        help="Existing directory used only as a safe command working directory",
    )
    parser.add_argument(
        "--timeout-seconds",
        type=float,
        default=10.0,
        help="Timeout for each read-only command",
    )
    parser.add_argument(
        "--component",
        action="append",
        choices=GLOBAL_COMPONENTS,
        help="Inspect only this user-global component; repeat to select more",
    )
    parser.add_argument(
        "--include-sorage-initialization",
        action="store_true",
        help="Include the selected local Sorage initialization diagnostic",
    )
    parser.add_argument(
        "--sorage-upgrade-preflight-complete",
        action="store_true",
        help="Confirm that the selected older Sorage installation passed backup and restore preflight",
    )
    parser.add_argument(
        "--codex-home",
        action="append",
        default=[],
        help="Additional Ouroboros Codex home to inspect; repeat for multiple homes",
    )
    parser.add_argument(
        "--verify-ouroboros-release",
        action="store_true",
        help="Compare Ouroboros with official PyPI stable releases",
    )
    arguments = parser.parse_args()
    if (
        not math.isfinite(arguments.timeout_seconds)
        or arguments.timeout_seconds <= 0
        or arguments.timeout_seconds > max_command_timeout_seconds
    ):
        raise InspectionError(
            "invalid_arguments",
            "--timeout-seconds is outside the supported range",
        )
    if any(not value.strip() for value in arguments.codex_home):
        raise InspectionError("invalid_arguments", "--codex-home must not be blank")
    selected_components = set(arguments.component or GLOBAL_COMPONENTS)
    if arguments.include_sorage_initialization and "sorage" not in selected_components:
        raise InspectionError(
            "invalid_arguments",
            "--include-sorage-initialization requires the sorage component",
        )
    if (
        arguments.sorage_upgrade_preflight_complete
        and not arguments.include_sorage_initialization
    ):
        raise InspectionError(
            "invalid_arguments",
            "--sorage-upgrade-preflight-complete requires --include-sorage-initialization",
        )
    if (
        arguments.codex_home or arguments.verify_ouroboros_release
    ) and "ouroboros" not in selected_components:
        raise InspectionError(
            "invalid_arguments", "Ouroboros options require the ouroboros component"
        )
    arguments.component = tuple(
        name for name in GLOBAL_COMPONENTS if name in selected_components
    )
    return arguments


def emit(payload: dict[str, Any]) -> None:
    json.dump(payload, sys.stdout, indent=2)
    sys.stdout.write("\n")


def main() -> int:
    try:
        arguments = parse_arguments()
        extra_kwargs: dict[str, Any] = {}
        if arguments.host is not None:
            extra_kwargs["host"] = arguments.host
        if arguments.include_host_companions is not None:
            extra_kwargs["include_host_companions"] = arguments.include_host_companions
        emit(
            inspect_global(
                arguments.repository,
                arguments.timeout_seconds,
                arguments.include_sorage_initialization,
                arguments.component,
                tuple(arguments.codex_home),
                arguments.verify_ouroboros_release,
                arguments.sorage_upgrade_preflight_complete,
                **extra_kwargs,
            )
        )
        return 0
    except InspectionError as error:
        emit(
            {
                "schema_version": SCHEMA_VERSION,
                "error": {"code": error.code, "message": str(error)},
            }
        )
        return error.exit_code
    except Exception as error:  # noqa: BLE001 - keep the CLI error boundary JSON-only
        emit(
            {
                "schema_version": SCHEMA_VERSION,
                "error": {
                    "code": "inspection_failed",
                    "message": "unexpected global inspection failure",
                    "type": type(error).__name__,
                },
            }
        )
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
