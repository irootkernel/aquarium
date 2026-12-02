"""Read-only report joins for aquarium-status."""

from __future__ import annotations

import http.client
import json
import os
import stat
import subprocess
import unicodedata
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any

from plugin_manifest import ManifestError, resolve_plugin_manifests
from status_contract import DEV_VERSION_RE, VERSION_RE, ContractError, version_tuple

LATEST_RELEASE_URL = "https://api.github.com/repos/irootkernel/aquarium/releases/latest"
MAX_EXTERNAL_BYTES = 1024 * 1024


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, request, file_pointer, code, message, headers, new_url):
        return None


def _open_release_request(request: urllib.request.Request, timeout: int):
    return urllib.request.build_opener(_NoRedirect()).open(request, timeout=timeout)


def version(
    value: str | None, source: str, status: str | None = None
) -> dict[str, Any]:
    selected = status or ("observed" if value is not None else "unknown")
    return {"value": value, "source": source, "status": selected}


def freshness(left: dict[str, Any], right: dict[str, Any]) -> str:
    if left["status"] == "not_checked" or right["status"] == "not_checked":
        return "not_checked"
    if left["status"] != "observed" or right["status"] != "observed":
        return "unknown"
    if DEV_VERSION_RE.fullmatch(left["value"]) or DEV_VERSION_RE.fullmatch(
        right["value"]
    ):
        return "current" if left["value"] == right["value"] else "unknown"
    current = version_tuple(left["value"])
    target = version_tuple(right["value"])
    return (
        "current" if current == target else ("behind" if current < target else "ahead")
    )


def _git_identity(root: Path) -> tuple[str, str]:
    environment = {
        key: value for key, value in os.environ.items() if not key.startswith("GIT_")
    }
    top = subprocess.run(
        ["git", "-C", str(root), "rev-parse", "--show-toplevel"],
        check=True,
        capture_output=True,
        text=True,
        env=environment,
    ).stdout.strip()
    common = subprocess.run(
        ["git", "-C", str(root), "rev-parse", "--git-common-dir"],
        check=True,
        capture_output=True,
        text=True,
        env=environment,
    ).stdout.strip()
    common_path = Path(common)
    if not common_path.is_absolute():
        common_path = root / common_path
    return (
        unicodedata.normalize("NFC", str(Path(top).resolve(strict=True))),
        unicodedata.normalize("NFC", str(common_path.resolve(strict=True))),
    )


def root_state(row: dict[str, Any]) -> str:
    path = Path(row["git_root"])
    try:
        if not path.exists():
            return "missing"
        top, common = _git_identity(path)
        return (
            "present"
            if top == row["git_root"] and common == row["git_common_dir"]
            else "identity_mismatch"
        )
    except (OSError, subprocess.SubprocessError):
        return "unreadable"


def release_version(refresh: bool) -> tuple[dict[str, Any], str | None]:
    if not refresh:
        return version(None, "not_requested", "not_checked"), None
    try:
        request = urllib.request.Request(
            LATEST_RELEASE_URL,
            headers={
                "Accept": "application/vnd.github+json",
                "User-Agent": "aquarium-status",
            },
        )
        with _open_release_request(request, timeout=10) as response:
            payload = response.read(MAX_EXTERNAL_BYTES + 1)
        if len(payload) > MAX_EXTERNAL_BYTES:
            raise ValueError("release response is too large")
        tag = json.loads(payload).get("tag_name")
        if not isinstance(tag, str) or VERSION_RE.fullmatch(tag) is None:
            raise ValueError("release tag is invalid")
        return version(tag, "official_github_release"), None
    except (
        OSError,
        ValueError,
        AttributeError,
        http.client.HTTPException,
        json.JSONDecodeError,
        urllib.error.URLError,
    ):
        return version(None, "unavailable", "unknown"), "release_refresh_failed"


def _safe_source_file(root: Path, relative: str) -> Path:
    current = root
    for part in Path(relative).parts:
        current = current / part
        info = current.lstat()
        if stat.S_ISLNK(info.st_mode):
            raise ContractError(
                "invalid_source_root", "source root contains a symbolic link"
            )
    info = current.lstat()
    if not stat.S_ISREG(info.st_mode) or info.st_size > MAX_EXTERNAL_BYTES:
        raise ContractError("invalid_source_root", "source file is invalid")
    if root not in current.parents:
        raise ContractError(
            "invalid_source_root", "source file escapes the source root"
        )
    return current


def _safe_source_dir(root: Path, relative: str) -> Path:
    current = root
    for part in Path(relative).parts:
        current = current / part
        info = current.lstat()
        if stat.S_ISLNK(info.st_mode):
            raise ContractError(
                "invalid_source_root", "source root contains a symbolic link"
            )
    info = current.lstat()
    if not stat.S_ISDIR(info.st_mode):
        raise ContractError("invalid_source_root", "source directory is invalid")
    if root not in current.parents:
        raise ContractError(
            "invalid_source_root", "source directory escapes the source root"
        )
    return current


def source_versions(
    source_root: str | None,
) -> tuple[dict[str, Any], dict[str, Any], str | None]:
    if source_root is None:
        missing = version(None, "not_requested", "not_checked")
        return missing, dict(missing), None
    try:
        root = Path(source_root)
        if not root.is_absolute() or root.is_symlink():
            raise ContractError("invalid_source_root", "source root must be canonical")
        resolved = root.resolve(strict=True)
        if str(resolved) != source_root:
            raise ContractError("invalid_source_root", "source root must be canonical")
        root = resolved
        top, _ = _git_identity(root)
        if top != str(root):
            raise ContractError(
                "invalid_source_root", "source root must be an exact Git worktree root"
            )
        plugin_dir = _safe_source_dir(root, "plugins/aquarium")
        try:
            manifest = resolve_plugin_manifests(plugin_dir)
        except ManifestError as error:
            raise ContractError(
                "invalid_source_root", "source manifest is not Aquarium"
            ) from error
        changelog = _safe_source_file(root, "CHANGELOG.md").read_text(encoding="utf-8")
        if (
            manifest.name != "aquarium"
            or VERSION_RE.fullmatch(f"v{manifest.version}") is None
        ):
            raise ContractError(
                "invalid_source_root", "source manifest is not Aquarium"
            )
        candidates = [
            line.split()[1]
            for line in changelog.splitlines()
            if line.startswith("## v") and line.endswith(" - Unreleased")
        ]
        plugin = version(f"v{manifest.version}", "source_root_manifest")
        unreleased = (
            version(candidates[0], "source_root_changelog")
            if len(candidates) == 1 and VERSION_RE.fullmatch(candidates[0])
            else version(None, "unavailable", "unknown")
        )
        return (
            plugin,
            unreleased,
            None
            if unreleased["status"] == "observed"
            else "source_observation_unavailable",
        )
    except ContractError:
        raise
    except (
        OSError,
        UnicodeError,
        json.JSONDecodeError,
        AttributeError,
        subprocess.SubprocessError,
    ) as error:
        raise ContractError(
            "invalid_source_root", "source root cannot be inspected"
        ) from error
