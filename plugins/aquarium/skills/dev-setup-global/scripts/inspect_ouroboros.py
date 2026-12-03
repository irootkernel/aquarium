"""Read-only Ouroboros package and per-Codex-home inspection."""

from __future__ import annotations

import hashlib
import http.client
import json
import os
import re
import stat
import tempfile
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

PYPI_URL = "https://pypi.org/pypi/ouroboros-ai/json"
SUPPORTED_RANGE = ">=0.51.1"

# Use the selected CLI's native asset resolver, not an Aquarium-owned skill list.
ASSET_PROBE = """
import hashlib, json, sys
from pathlib import Path
from importlib.metadata import version
from ouroboros.codex.artifacts import resolve_packaged_codex_assets, install_codex_artifacts
result = {"version": version("ouroboros-ai"), "artifacts": {}, "raw_artifacts": {}}
with resolve_packaged_codex_assets() as assets:
    for artifact in assets.managed_artifacts:
        source = artifact.source_path
        if source.is_symlink():
            raise ValueError("symlinked package asset")
        target = artifact.relative_install_path.as_posix()
        files = sorted(source.rglob("*")) if source.is_dir() else [source]
        for path in files:
            if path.is_symlink():
                raise ValueError("symlinked package asset")
            if path.is_file():
                relative = target + "/" + path.relative_to(source).as_posix() if source.is_dir() else target
                result["raw_artifacts"][relative] = hashlib.sha256(path.read_bytes()).hexdigest()
home = Path(sys.argv[1]).resolve(strict=True)
install_codex_artifacts(codex_dir=home)
for path in sorted(home.rglob("*")):
    if path.is_symlink():
        raise ValueError("symlinked installed asset")
    if path.is_file():
        result["artifacts"][path.relative_to(home).as_posix()] = hashlib.sha256(path.read_bytes()).hexdigest()
print(json.dumps(result))
"""


class PackageAssets(dict):
    """Native installed digests with separate package-source provenance."""

    def __init__(self, installed, raw):
        super().__init__(installed)
        self.raw = raw


class InvalidCodexHome(ValueError):
    """An explicitly supplied home cannot be used as an installation target."""


def directory_entries(root: Path) -> list[Path]:
    with os.scandir(root) as entries:
        return sorted(Path(entry.path) for entry in entries)


def artifact_targets(root: Path, kind: str) -> list[Path]:
    try:
        entries = directory_entries(root)
    except FileNotFoundError:
        return []
    prefix = "ouroboros-" if kind == "skills" else "ouroboros"
    return [path for path in entries if path.name.startswith(prefix)]


def artifact_paths(target: Path):
    yield target
    if stat.S_ISDIR(target.lstat().st_mode):
        for child in directory_entries(target):
            yield from artifact_paths(child)


def discover_homes(
    explicit: tuple[str, ...] = (),
) -> tuple[Path, list[Path], dict[Path, str]]:
    requested = []
    for value in explicit:
        if not value.strip():
            raise InvalidCodexHome("Codex home must not be blank")
        try:
            path = Path(value).expanduser().resolve()
            not_directory = path.exists() and not path.is_dir()
        except (OSError, ValueError, RuntimeError) as error:
            raise InvalidCodexHome("Codex home is unavailable or invalid") from error
        if not_directory:
            raise InvalidCodexHome("Codex home must be a directory")
        requested.append(path)

    failures: dict[Path, str] = {}
    homes: list[Path] = []
    identities: dict[tuple[int, int], Path] = {}

    def include(path: Path) -> Path:
        try:
            path = path.expanduser().resolve()
        except (OSError, ValueError, RuntimeError):
            # Keep the original spelling for diagnosis; never probe an unresolved home.
            failures[path] = "home_resolution_failed"
        if path not in failures:
            try:
                info = path.stat()
                if stat.S_ISDIR(info.st_mode):
                    identity = (info.st_dev, info.st_ino)
                    if identity in identities:
                        return identities[identity]
                    identities[identity] = path
            except FileNotFoundError:
                pass
            except OSError:
                failures[path] = "home_inspection_failed"
        if path not in homes:
            homes.append(path)
        return path

    current = include(Path(os.environ.get("CODEX_HOME") or Path.home() / ".codex"))
    default = Path.home() / ".codex"
    try:
        if default.is_dir():
            include(default)
    except OSError:
        failures[include(default)] = "home_inspection_failed"
    try:
        candidates = [
            path
            for path in directory_entries(Path.home())
            if path.name.startswith(".codex-")
        ]
    except OSError:
        candidates = []
    for path in candidates:
        try:
            if not path.is_dir():
                continue
            try:
                has_config = stat.S_ISREG((path / "config.toml").stat().st_mode)
            except FileNotFoundError:
                has_config = False
            if (
                has_config
                or artifact_targets(path / "rules", "rules")
                or artifact_targets(path / "skills", "skills")
            ):
                include(path)
        except OSError:
            failures[include(path)] = "home_inspection_failed"
    for path in requested:
        include(path)
    return current, homes, failures


def release_freshness(
    inspector: Any, cli: dict[str, Any], timeout: float
) -> dict[str, Any]:
    result: dict[str, Any] = {"status": "freshness_unverifiable", "source": PYPI_URL}
    try:
        with urllib.request.urlopen(PYPI_URL, timeout=timeout) as response:
            if response.geturl() != PYPI_URL:
                raise ValueError("unexpected metadata source")
            payload = response.read(8 * 1024 * 1024 + 1)
        if len(payload) > 8 * 1024 * 1024:
            raise ValueError("metadata too large")
        metadata = json.loads(payload)
        if metadata["info"]["name"] != "ouroboros-ai":
            raise ValueError("unexpected package")
        releases = [
            version
            for version, files in metadata["releases"].items()
            if re.fullmatch(r"(0|[1-9]\d*)\.(0|[1-9]\d*)\.(0|[1-9]\d*)", version)
            and any(file.get("yanked") is False for file in files)
        ]
        key = lambda version: tuple(map(int, version.split(".")))
        latest = max(releases, key=key)
        supported = max(
            filter(inspector.supported_ouroboros_version, releases),
            key=key,
            default=None,
        )
        result.update(
            latest_stable=latest,
            latest_supported=supported,
            checked_at=datetime.now(timezone.utc).isoformat(),
        )
        installed = cli["version"]
        if not cli["installed"]:
            result["status"] = "missing"
        elif not cli["probes"]["version"]["ok"] or installed is None:
            result["reason"] = "cli_version_unverifiable"
        elif not inspector.supported_ouroboros_version(installed):
            result["status"] = "incompatible"
        elif supported is not None and key(installed) < key(supported):
            result["status"] = "update_available"
        else:
            result["status"] = "current" if installed in releases else "different"
    except (
        OSError,
        http.client.HTTPException,
        ValueError,
        KeyError,
        TypeError,
        AttributeError,
    ):
        result["reason"] = "release_metadata_unverifiable"
    return result


def packaged_assets(
    inspector: Any, cli: dict[str, Any], cwd: Path, timeout: float
) -> dict[str, str] | None:
    if not cli.get("installed") or not cli.get("version_supported"):
        return None
    # uv tool installations keep the package interpreter beside the CLI entrypoint.
    interpreter = Path(cli["executable"]).parent / "python"
    if not interpreter.is_file():
        return None
    # The parent owns cleanup even when the isolated probe times out.
    try:
        with tempfile.TemporaryDirectory(
            prefix="aquarium-ouroboros-", dir="/tmp"
        ) as scratch:
            probe = inspector.json_probe(
                [
                    str(interpreter),
                    "-I",
                    "-B",
                    "-c",
                    ASSET_PROBE,
                    str(Path(scratch).resolve()),
                ],
                cwd,
                timeout,
            )
    except OSError:
        return None
    result = probe.get("result")
    if (
        not probe["ok"]
        or not isinstance(result, dict)
        or result.get("version") != cli["version"]
    ):
        return None
    artifacts = result.get("artifacts")
    raw = result.get("raw_artifacts")
    if not isinstance(raw, dict) or not raw:
        return None
    for manifest in (artifacts, raw):
        if not valid_manifest(manifest):
            return None
    return PackageAssets(artifacts, raw)


def valid_manifest(artifacts):
    if not isinstance(artifacts, dict) or not artifacts:
        return None
    for relative, digest in artifacts.items():
        if not isinstance(relative, str) or not isinstance(digest, str):
            return None
        path = Path(relative)
        if path.is_absolute() or ".." in path.parts or len(path.parts) < 2:
            return None
        if path.parts[0] not in {"rules", "skills"} or not path.parts[1].startswith(
            "ouroboros"
        ):
            return None
        if re.fullmatch(r"[a-f0-9]{64}", digest) is None:
            return None
    if not all(
        any(name.startswith(kind + "/") for name in artifacts)
        for kind in ("rules", "skills")
    ):
        return None
    return True


def inspect_artifacts(
    home: Path, kind: str, expected: dict[str, str] | None
) -> dict[str, Any]:
    try:
        root = home / kind
        if home.exists() and not home.is_dir():
            return {"status": "unverifiable", "reason": "home_not_a_directory"}
        if any(path.is_symlink() for path in (root, *root.parents)):
            return {"status": "unsafe", "reason": "artifact_root_symlinked"}
        if expected is None:
            return {"status": "unverifiable", "reason": "package_assets_unverifiable"}
        wanted = {
            name: digest
            for name, digest in expected.items()
            if name.startswith(kind + "/")
        }
        observed: dict[str, str] = {}
        extra_directories: list[str] = []
        for target in artifact_targets(root, kind):
            if target.is_symlink():
                return {"status": "unsafe", "reason": "artifact_symlinked"}
            if stat.S_ISDIR(target.lstat().st_mode) and not any(
                name.startswith(target.relative_to(home).as_posix() + "/")
                for name in wanted
            ):
                extra_directories.append(target.relative_to(home).as_posix())
            for path in artifact_paths(target):
                if path.is_symlink():
                    return {"status": "unsafe", "reason": "artifact_symlinked"}
                if stat.S_ISREG(path.lstat().st_mode):
                    observed[path.relative_to(home).as_posix()] = hashlib.sha256(
                        path.read_bytes()
                    ).hexdigest()
        missing = sorted(wanted.keys() - observed.keys())
        extra = sorted((observed.keys() - wanted.keys()) | set(extra_directories))
        different = sorted(
            name
            for name in wanted.keys() & observed.keys()
            if wanted[name] != observed[name]
        )
        return {
            "status": "missing"
            if not observed
            else "different"
            if missing or extra or different
            else "configured",
            "missing": missing,
            "extra": extra,
            "different": different,
        }
    except OSError:
        return {"status": "unverifiable", "reason": "artifact_read_failed"}


def legacy_skills(expected: dict[str, str] | None) -> list[str]:
    root = Path.home() / ".agents" / "skills"
    candidates: set[Path] = set()
    if expected:
        for relative, digest in expected.items():
            parts = Path(relative).parts
            if len(parts) == 3 and parts[0] == "skills" and parts[2] == "SKILL.md":
                prefixed = root / parts[1]
                if prefixed.exists() or prefixed.is_symlink():
                    candidates.add(prefixed)
                # Recognize unprefixed legacy copies only by exact upstream bytes.
                candidate = root / parts[1].removeprefix("ouroboros-")
                try:
                    if (
                        hashlib.sha256(
                            (candidate / "SKILL.md").read_bytes()
                        ).hexdigest()
                        == digest
                    ):
                        candidates.add(candidate)
                except OSError:
                    pass
    return sorted(str(path) for path in candidates)


def shared_skill_conflicts(
    inspector: Any, expected: dict[str, str] | None, legacy: list[str]
) -> list[str]:
    if expected is None:
        return []
    root = Path.home() / ".agents" / "skills"
    conflicts: set[str] = set()
    for relative in expected:
        parts = Path(relative).parts
        if len(parts) != 3 or parts[0] != "skills" or parts[2] != "SKILL.md":
            continue
        name = parts[1].removeprefix("ouroboros-")
        candidate = root / name
        if str(candidate) in legacy:
            continue
        try:
            skill = candidate / "SKILL.md"
            if (
                candidate.is_symlink()
                or skill.is_symlink()
                or (skill.is_file() and inspector.frontmatter_name(skill) == name)
            ):
                conflicts.add(str(candidate))
        except OSError:
            conflicts.add(str(candidate))
    return sorted(conflicts)


def unavailable_home(home: Path, current: Path, reason: str) -> dict[str, Any]:
    row = {
        key: {"status": "unverifiable", "reason": reason}
        for key in (
            "rules",
            "skills",
            "codex_integration",
            "mcp_registration",
            "mcp_runtime",
            "home_binding",
            "runtime_package",
        )
    }
    row.update(
        home=str(home), current=home == current, status="degraded", reason=reason
    )
    row["live_runtime"] = {"status": "not_observed", "reason": "configuration_only"}
    return row


def inspect_home(
    inspector: Any,
    cwd: Path,
    timeout: float,
    home: Path,
    current: Path,
    cli: dict[str, Any],
    assets: dict[str, str] | None,
) -> dict[str, Any]:
    raw = inspector.inspect_ouroboros(
        cwd, timeout, codex_home=home, cli_observation=cli
    )
    row = {
        key: raw[key]
        for key in (
            "codex_integration",
            "mcp_registration",
            "mcp_runtime",
            "home_binding",
            "runtime_package",
        )
    }
    row.update(home=str(home), current=home == current)
    if home.exists() and not home.is_dir():
        row["reason"] = "home_not_a_directory"
    row["rules"] = inspect_artifacts(home, "rules", assets)
    row["skills"] = inspect_artifacts(home, "skills", assets)
    row["live_runtime"] = {"status": "not_observed", "reason": "configuration_only"}
    row["status"] = (
        "configured"
        if (
            raw["version_supported"]
            and all(
                row[key]["status"] == "configured"
                for key in (
                    "rules",
                    "skills",
                    "codex_integration",
                    "mcp_registration",
                    "mcp_runtime",
                    "home_binding",
                )
            )
            and row["runtime_package"]["status"] in {"pinned", "selected_cli"}
        )
        else "degraded"
    )
    return row


def _ouroboros_uvx_command_matches(
    command: Any, args: Any
) -> tuple[bool, str | None, str]:
    """Match uvx [--isolated] [--python ...] [--offline] --from ouroboros-ai[mcp][==ver] ouroboros mcp serve."""
    if not isinstance(command, str) or not command.strip():
        return False, None, "invalid_command"
    base = Path(command).name
    if base != "uvx":
        return False, None, "not_uvx"
    if not isinstance(args, list) or not all(isinstance(item, str) for item in args):
        return False, None, "invalid_args"
    if len(args) < 5:
        return False, None, "args_too_short"
    # Locate `--from <pkg>` and trailing `ouroboros mcp serve`
    try:
        from_index = args.index("--from")
    except ValueError:
        return False, None, "missing_from_flag"
    if from_index + 1 >= len(args):
        return False, None, "missing_package"
    package_spec = args[from_index + 1]
    match = re.fullmatch(
        r"ouroboros-ai\[mcp\](?:==([0-9]+\.[0-9]+\.[0-9]+))?", package_spec
    )
    if not match:
        return False, None, "missing_mcp_extra"
    pinned_version = match.group(1)
    remainder = args[from_index + 2 :]
    if remainder[:3] != ["ouroboros", "mcp", "serve"]:
        return False, None, "missing_mcp_serve"
    return True, pinned_version, "uvx_isolated"


def _ouroboros_direct_command_matches(
    command: Any, args: Any, cli_executable: str | None
) -> bool:
    if not isinstance(command, str) or not command.strip():
        return False
    if not isinstance(args, list) or args[:2] != ["mcp", "serve"]:
        return False
    base = Path(command).name
    if base in {"ooo", "ouroboros"}:
        if cli_executable:
            try:
                if Path(command).is_absolute():
                    return Path(command).resolve() == Path(cli_executable).resolve()
            except OSError:
                return False
        return True
    return False


def _server_is_disabled(server: Any) -> bool:
    if not isinstance(server, dict):
        return False
    return (
        server.get("disabled") is True
        or server.get("enabled") is False
        or server.get("enable") is False
    )


def _is_ouroboros_mcp_signature(server: Any) -> bool:
    if not isinstance(server, dict) or _server_is_disabled(server):
        return False
    command = server.get("command")
    args = server.get("args")
    uvx_ok, _, _ = _ouroboros_uvx_command_matches(command, args)
    if uvx_ok:
        return True
    return _ouroboros_direct_command_matches(command, args, None)


def _read_ouroboros_global_config() -> dict[str, Any]:
    config_path = Path.home() / ".ouroboros" / "config.yaml"
    if config_path.is_symlink() or not config_path.is_file():
        return {"present": False, "runtime_backend": None, "supports_llm": None}
    try:
        text = config_path.read_text(encoding="utf-8")[:65_536]
    except (OSError, UnicodeError):
        return {"present": False, "runtime_backend": None, "supports_llm": None}
    backend_match = re.search(
        r"^\s*runtime_backend\s*:\s*[\"']?([A-Za-z0-9_.-]+)[\"']?\s*$",
        text,
        re.MULTILINE,
    )
    supports_match = re.search(
        r"^\s*supports_llm\s*:\s*(true|false)\s*$",
        text,
        re.MULTILINE | re.IGNORECASE,
    )
    return {
        "present": True,
        "runtime_backend": backend_match.group(1) if backend_match else None,
        "supports_llm": (
            supports_match.group(1).lower() == "true" if supports_match else None
        ),
    }


def _inspect_non_codex_ouroboros_mcp(
    inspector: Any, host: str, cli: dict[str, Any]
) -> tuple[dict[str, Any], dict[str, Any], list[dict[str, str]]]:
    runtime_package: dict[str, Any] = {"status": "unverifiable", "version": None}
    duplicates: list[dict[str, str]] = []
    candidate_entries: list[tuple[str, str, dict[str, Any]]] = []

    if host == "agy":
        config_path = Path.home() / ".gemini" / "config" / "mcp_config.json"
        servers, error_reason, _ = inspector.load_agy_mcp_config(config_path)
        if error_reason is not None:
            status = (
                "missing"
                if error_reason == "registration_not_found"
                else "unverifiable"
                if error_reason == "configuration_symlinked"
                else "degraded"
            )
            return (
                {
                    "status": status,
                    "host": host,
                    "config_path": str(config_path),
                    "reason": error_reason,
                },
                runtime_package,
                duplicates,
            )
        assert servers is not None
        for key, server in servers.items():
            if key == "ouroboros" or _is_ouroboros_mcp_signature(server):
                candidate_entries.append((str(config_path), key, server))
    elif host == "claude":
        claude_dir = inspector.effective_claude_config_dir()
        claude_json = inspector.effective_claude_json_path()
        json_paths = (
            claude_json,
            claude_dir / "settings.json",
            claude_dir / ".mcp.json",
        )
        for path in json_paths:
            if path.is_symlink() or not path.is_file():
                continue
            try:
                doc = json.loads(path.read_text(encoding="utf-8"))
            except (OSError, UnicodeError, ValueError):
                continue
            if not isinstance(doc, dict):
                continue
            servers = doc.get("mcpServers")
            if isinstance(servers, dict):
                for key, server in servers.items():
                    if (
                        key == "ouroboros"
                        or key == "plugin:ouroboros:ouroboros"
                        or _is_ouroboros_mcp_signature(server)
                    ):
                        candidate_entries.append((str(path), key, server))
            # Check enabled Ouroboros plugin declaration alongside user MCP
            enabled_plugins = doc.get("enabledPlugins")
            if isinstance(enabled_plugins, dict):
                for plugin_key, enabled in enabled_plugins.items():
                    if enabled is True and (
                        plugin_key == "ouroboros" or plugin_key.startswith("ouroboros@")
                    ):
                        candidate_entries.append(
                            (
                                str(path),
                                f"plugin:{plugin_key}",
                                {"plugin": plugin_key, "enabled": True},
                            )
                        )
    elif host == "zcode":
        config_path = inspector.effective_zcode_config_path()
        servers, error_reason = inspector.load_zcode_mcp_config(config_path)
        if error_reason is not None:
            status = (
                "missing"
                if error_reason == "registration_not_found"
                else "unverifiable"
                if error_reason == "configuration_symlinked"
                else "degraded"
            )
            return (
                {
                    "status": status,
                    "host": host,
                    "config_path": str(config_path),
                    "reason": error_reason,
                },
                runtime_package,
                duplicates,
            )
        assert servers is not None
        for key, server in servers.items():
            if key == "ouroboros" or _is_ouroboros_mcp_signature(server):
                candidate_entries.append((str(config_path), key, server))

    if not candidate_entries:
        return (
            {
                "status": "missing",
                "host": host,
                "reason": "registration_not_found",
            },
            runtime_package,
            duplicates,
        )

    if len(candidate_entries) > 1:
        duplicates = [
            {"source": source, "key": key} for source, key, _ in candidate_entries
        ]
        return (
            {
                "status": "degraded",
                "host": host,
                "reason": "duplicate_mcp_registration",
                "duplicates": duplicates,
            },
            runtime_package,
            duplicates,
        )

    source, key, server = candidate_entries[0]
    if key.startswith("plugin:"):
        return (
            {
                "status": "configured",
                "host": host,
                "config_path": source,
                "launcher_kind": "plugin",
                "entry_key": key,
            },
            {"status": "plugin_managed", "version": None},
            duplicates,
        )
    if not isinstance(server, dict):
        return (
            {
                "status": "degraded",
                "host": host,
                "config_path": source,
                "reason": "registration_result_invalid",
            },
            runtime_package,
            duplicates,
        )
    if host == "zcode":
        if server.get("enabled") is False or server.get("enable") is False:
            return (
                {
                    "status": "degraded",
                    "host": host,
                    "config_path": source,
                    "reason": "registration_disabled",
                },
                runtime_package,
                duplicates,
            )
        unknown_keys = sorted(set(server.keys()) - inspector.ZCODE_MCP_ALLOWED_KEYS)
        if unknown_keys:
            stripped_keys = sorted(
                set(server.keys()) & inspector.ZCODE_MCP_STRIPPED_OR_INVALID_KEYS
            )
            return (
                {
                    "status": "degraded",
                    "host": host,
                    "config_path": source,
                    "reason": "invalid_strict_mcp_keys",
                    "invalid_keys": unknown_keys,
                    **({"stripped_keys": stripped_keys} if stripped_keys else {}),
                },
                runtime_package,
                duplicates,
            )
    elif _server_is_disabled(server):
        return (
            {
                "status": "degraded",
                "host": host,
                "config_path": source,
                "reason": "registration_disabled",
            },
            runtime_package,
            duplicates,
        )
    uvx_ok, pinned_version, _ = _ouroboros_uvx_command_matches(
        server.get("command"), server.get("args")
    )
    if uvx_ok:
        if pinned_version is not None:
            if not inspector.supported_ouroboros_version(pinned_version):
                return (
                    {
                        "status": "degraded",
                        "host": host,
                        "config_path": source,
                        "launcher_kind": "uvx_isolated",
                        "reason": "unsupported_pinned_version",
                    },
                    {"status": "incompatible", "version": pinned_version},
                    duplicates,
                )
            pkg_status = (
                "different"
                if cli.get("version") and pinned_version != cli.get("version")
                else "pinned"
            )
            runtime_package = {"status": pkg_status, "version": pinned_version}
        else:
            runtime_package = {"status": "unverifiable", "version": None}
        return (
            {
                "status": "configured",
                "host": host,
                "config_path": source,
                "launcher_kind": "uvx_isolated",
                "entry_key": key,
            },
            runtime_package,
            duplicates,
        )
    if _ouroboros_direct_command_matches(
        server.get("command"), server.get("args"), cli.get("executable")
    ):
        runtime_package = {
            "status": "selected_cli",
            "version": cli.get("version"),
        }
        return (
            {
                "status": "configured",
                "host": host,
                "config_path": source,
                "launcher_kind": "direct_cli",
                "entry_key": key,
            },
            runtime_package,
            duplicates,
        )
    return (
        {
            "status": "degraded",
            "host": host,
            "config_path": source,
            "reason": "registration_mismatch",
        },
        runtime_package,
        duplicates,
    )


def inspect_ouroboros(
    inspector: Any,
    cwd: Path,
    timeout: float,
    explicit_homes: tuple[str, ...] = (),
    verify_release: bool = False,
    *,
    host: str = "codex",
) -> dict[str, Any]:
    if host != "codex":
        cli = inspector.inspect_ouroboros_cli(cwd, timeout)
        freshness = (
            release_freshness(inspector, cli, timeout)
            if verify_release
            else {"status": "not_checked", "source": PYPI_URL}
        )
        mcp_registration, runtime_package, duplicates = (
            _inspect_non_codex_ouroboros_mcp(inspector, host, cli)
        )
        global_cfg = _read_ouroboros_global_config()
        warnings: list[dict[str, str]] = []
        if host == "agy" or (
            global_cfg["present"]
            and (
                global_cfg["runtime_backend"] == "antigravity"
                or global_cfg["supports_llm"] is False
            )
        ):
            warnings.append(
                {
                    "code": "ouroboros_agy_supports_llm_false",
                    "message": (
                        "Upstream ouroboros-ai antigravity runtime writes only "
                        "runtime_backend/antigravity_cli_path with supports_llm=False "
                        "and installs no AGY skills, rules, or MCP."
                    ),
                }
            )
        if (
            global_cfg["present"]
            and global_cfg["runtime_backend"]
            and (
                (host == "zcode" and global_cfg["runtime_backend"] != "zcode")
                or (
                    host == "claude"
                    and global_cfg["runtime_backend"]
                    not in {"claude", "claude-sdk", "claude-cli"}
                )
            )
        ):
            warnings.append(
                {
                    "code": "ouroboros_global_config_runtime_mismatch",
                    "message": (
                        f"~/.ouroboros/config.yaml runtime_backend is "
                        f"{global_cfg['runtime_backend']!r} while inspecting host {host!r}."
                    ),
                }
            )
        if not cli["installed"] and mcp_registration["status"] == "missing":
            status = "missing"
        elif (
            (
                cli["version_supported"]
                or mcp_registration.get("launcher_kind") == "uvx_isolated"
            )
            and mcp_registration["status"] == "configured"
            and not duplicates
        ):
            status = "configured"
        else:
            status = "degraded"
        return {
            "host": host,
            "status": status,
            "supported_range": SUPPORTED_RANGE,
            "cli": {
                **{
                    key: cli[key]
                    for key in (
                        "installed",
                        "executable",
                        "version",
                        "version_supported",
                    )
                },
                "status": "missing"
                if not cli["installed"]
                else "installed"
                if cli["version_supported"]
                else "degraded",
                "version_probe": cli["probes"]["version"],
            },
            "freshness": freshness,
            "mcp_registration": mcp_registration,
            "runtime_package": runtime_package,
            "duplicate_mcp_registrations": duplicates,
            "global_config": global_cfg,
            "warnings": warnings,
            "homes": [],
        }

    current, homes, failures = discover_homes(explicit_homes)
    rows = []
    cli = inspector.inspect_ouroboros_cli(cwd, timeout)
    assets = packaged_assets(inspector, cli, cwd, timeout)
    shared_skills = legacy_skills(getattr(assets, "raw", assets))
    shared_conflicts = shared_skill_conflicts(inspector, assets, shared_skills)
    for home in homes:
        if home in failures:
            row = unavailable_home(home, current, failures[home])
        else:
            try:
                row = inspect_home(inspector, cwd, timeout, home, current, cli, assets)
            except (OSError, ValueError, RuntimeError):
                row = unavailable_home(home, current, "home_inspection_failed")
        if (shared_skills or shared_conflicts) and row["status"] == "configured":
            row["status"] = "degraded"
            row["reason"] = (
                "legacy_shared_skills_present"
                if shared_skills
                else "shared_skill_conflict"
            )
        rows.append(row)
    freshness = (
        release_freshness(inspector, cli, timeout)
        if verify_release
        else {"status": "not_checked", "source": PYPI_URL}
    )
    return {
        "host": "codex",
        "status": rows[0]["status"],
        "supported_range": SUPPORTED_RANGE,
        "cli": {
            **{
                key: cli[key]
                for key in ("installed", "executable", "version", "version_supported")
            },
            "status": "missing"
            if not cli["installed"]
            else "installed"
            if cli["version_supported"]
            else "degraded",
            "version_probe": cli["probes"]["version"],
        },
        "freshness": freshness,
        "current_home": str(current),
        "current_home_readiness": rows[0]["status"],
        "all_discovered_homes_readiness": "configured"
        if all(row["status"] == "configured" for row in rows)
        else "degraded",
        "homes": rows,
        "legacy_shared_skills": shared_skills,
        "shared_skill_conflicts": shared_conflicts,
    }
