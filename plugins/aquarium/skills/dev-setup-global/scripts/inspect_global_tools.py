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

SCHEMA_VERSION = "aquarium-dev-setup-global-inspection.v11"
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
HERDR_ZCODE_DESKTOP_MINIMUM = (3, 18, 2)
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
    try:
        spec.loader.exec_module(module)
    except Exception:
        sys.modules.pop(spec.name, None)
        raise
    return module


def inspect_aquarium_status() -> dict[str, Any]:
    script = Path(__file__).resolve().parents[3] / "tools/aquarium-status/install.py"
    spec = importlib.util.spec_from_file_location("aquarium_status_installer", script)
    if spec is None or spec.loader is None:
        raise InspectionError(
            "inspector_unavailable", "aquarium-status inspector is unavailable"
        )
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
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
) -> dict[str, Any]:
    return inspector.inspect_global_mcp_scope(name, executable, root, timeout_seconds)


PODWAY_SKILL_COMMIT = "669c6f86866df4141af54970b24a59c0f1ea3f55"
PODWAY_SKILL_PINS = {
    "use-podway": {
        "SKILL.md": "a285a12d4ad5e854d1510ec434c2d029a06d7ad719d4ed7e6ffeea9996a5915c",
        "references/delegation.md": "4a306bdcc0c5639ed604d9d894281cf7552112f11f6355e5c713d65ad8e3870d",
        "references/goal.md": "fc8bcad7a5dee087ce886168df6f1efbb74391651058147a0631898b6c94ad9d",
        "references/lifecycle.md": "b80f8614bfc3349494cc965e53cf4de2c78b05f986e62d710e9081f06349a980",
        "references/recovery.md": "fa7e3c83683c8a4596ecc00cd739e76e527e0546a54562f050f00c5ca6be0997",
    },
    "create-podway-procedure": {
        "SKILL.md": "c659abab74849b8fec4947de20b4c089432ed3ac69f6712bf61c42ea2941e6f4",
        "agents/openai.yaml": "7d7bd2181f662e5911b3f55af74dd31c039a8a0b1b0fa0569ad6e92bafb96167",
        "references/authoring.md": "4226db83b75a652e9029e30dd627f25f717d38649e7e3298d3d294d4ea901deb",
        "references/capabilities.md": "3fd3d4c8803c0f80e64664c971e1e97ed3b01fb7e390ffa59db9235f051fa605",
        "references/delegation.md": "db3c25d4f57927fff4a8990214f0c1bf42ecb88e3589a26dbc8f9c0c599391cb",
        "references/distribution.md": "7391323f895447ddab1178f3391b5271e8fdccf2c95c887edc062b2babd37d18",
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
    supported = inspector.herdr_zcode_version_at_least(version, (0, 2, 0))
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
            and {"tui", "core"}.issubset(runtimes)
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
    }
    try:
        canonical = Path.home() / ".agents/skills"
        roots = dict.fromkeys((inspector.effective_codex_skill_root(), canonical))
    except (OSError, RuntimeError, ValueError):
        return {**result, "status": "degraded", "unsafe_tree": True}
    copies = 0
    for root in roots:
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
    if copies or result["unsafe_tree"]:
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


def inspect_global(
    repository: str | None,
    timeout_seconds: float,
    include_sorage_initialization: bool = False,
    components: tuple[str, ...] | None = None,
    codex_homes: tuple[str, ...] = (),
    verify_ouroboros_release: bool = False,
    sorage_upgrade_preflight_complete: bool = False,
) -> dict[str, Any]:
    inspector = load_inspector()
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
        )
    tools: dict[str, Any] = {}
    if "herdr-zcode" in requested_components:
        tools["herdr-zcode"] = inspect_global_herdr_zcode(inspector, timeout_seconds)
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
            tools["ouroboros"] = inspect_ouroboros(
                inspector,
                neutral_cwd,
                timeout_seconds,
                codex_homes,
                verify_ouroboros_release,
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
        spec.loader.exec_module(module)
        tools["aquarium-python"] = module.inspect()
    tools = {name: tools[name] for name in selected_components}
    return {
        "schema_version": SCHEMA_VERSION,
        "inspection_scope": "user_global",
        "tools": tools,
    }


def parse_arguments() -> argparse.Namespace:
    max_command_timeout_seconds = load_inspector().MAX_COMMAND_TIMEOUT_SECONDS
    parser = JsonArgumentParser(description=__doc__)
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
        emit(
            inspect_global(
                arguments.repository,
                arguments.timeout_seconds,
                arguments.include_sorage_initialization,
                arguments.component,
                tuple(arguments.codex_home),
                arguments.verify_ouroboros_release,
                arguments.sorage_upgrade_preflight_complete,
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
