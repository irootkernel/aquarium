"""Verify Haeryong v0.1.0 + stack-diagram v0.8.0 adoption inside one held Job."""

from __future__ import annotations

import hashlib
import io
import json
import os
import posixpath
import re
import signal
import socket
import stat
import subprocess
import tarfile
import time
import uuid
from pathlib import Path
from typing import Any

SUITE = "haeryong-adoption"
AUTHORIZATION_REFERENCE = "epic-054-task263-explicit-vm-test-authority"
INPUT_ENV_VAR = "AQUARIUM_VM_HAERYONG_ADOPTION_INPUT"
PAYLOAD_ROOT = "dependencies/haeryong-adoption"

HAERYONG_VERSION = "v0.1.0"
HAERYONG_ARCHIVE_NAME = "haeryong-0.1.0-darwin-arm64.tar.gz"
HAERYONG_ARCHIVE_SHA256 = (
    "133bdb782e93041b5b9a1a994674806e3794b7156a43f1c3d622cd1f03b761c2"
)
HAERYONG_OUTER_SHA256SUMS_SHA256 = (
    "e84b85482c0a55208b0ff4dccd25f560f4c10b4c3745cc26def638a639081108"
)
HAERYONG_COMPAT_SCHEMA = "haeryong-macos-distribution/v1"
HAERYONG_SKILL_VERSION = "1.2.0"
HAERYONG_SKILL_SHA256 = (
    "d978260a241dbaa7eea5b4d84ac5d4f9911e5a5db0205fbfac46b72ca859aec6"
)

STACK_DIAGRAM_VERSION = "v0.8.0"
STACK_DIAGRAM_FILES = (
    "SKILL.md",
    "LICENSE",
    "assets/fonts/Geist.woff2",
    "assets/fonts/JetBrainsMono.woff2",
    "assets/fonts/OFL-Geist.txt",
    "assets/fonts/OFL-JetBrainsMono.txt",
    "assets/fonts/README.md",
    "assets/generic/browser.svg",
    "assets/generic/device.svg",
    "assets/generic/internet.svg",
    "assets/generic/server.svg",
    "assets/generic/user.svg",
    "assets/template.html",
    "references/geometry.md",
    "references/tsx.md",
    "scripts/build.py",
    "scripts/fetch_icons.py",
    "scripts/render_png.py",
    "scripts/share.py",
)

CASE_IDS = (
    "archive-and-skill-install",
    "global-and-version-inspection",
    "status-runtime-and-repo-setup",
    "headless-daemon-and-pairing",
    "local-non-ai-drafts-smoke",
    "zero-drift-restoration",
)
REQUIRED_FIXTURE_FILES = frozenset({"docs/roadmap/README.md", "checks.json"})

_SHA256_LINE_RE = re.compile(r"^([0-9a-f]{64}) [ *](.+)$")
_ENVELOPE_ALLOWED_KEYS = frozenset({"data", "error", "request_id", "warnings"})


def expected_input_files() -> set[str]:
    """Exact relative files required inside AQUARIUM_VM_HAERYONG_ADOPTION_INPUT."""
    return {
        "SHA256SUMS",
        HAERYONG_ARCHIVE_NAME,
        *(f"skills/stack-diagram/{rel}" for rel in STACK_DIAGRAM_FILES),
    }


def _clean_relative(path: str) -> str:
    raw = path.removeprefix("./")
    if (
        not raw
        or raw.startswith("/")
        or raw in {".", ".."}
        or "\\" in raw
        or "\x00" in raw
    ):
        raise ValueError(f"unsafe relative path: {path!r}")
    normalized = posixpath.normpath(raw)
    if normalized.startswith("../") or normalized in {".", ".."}:
        raise ValueError(f"unsafe relative path: {path!r}")
    return normalized


def parse_sha256sums(raw: bytes) -> dict[str, str]:
    """Parse a standard SHA256SUMS sheet into {relative_path: hex_digest}."""
    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError as error:
        raise ValueError("SHA256SUMS is not valid UTF-8") from error
    entries: dict[str, str] = {}
    for line in text.splitlines():
        stripped = line.strip()
        if not stripped:
            continue
        match = _SHA256_LINE_RE.fullmatch(stripped)
        if match is None:
            raise ValueError(f"malformed SHA256SUMS line: {stripped!r}")
        digest, raw_path = match.group(1), match.group(2).strip()
        relative = _clean_relative(raw_path)
        if relative in entries:
            raise ValueError(f"duplicate SHA256SUMS entry: {relative}")
        entries[relative] = digest
    if not entries:
        raise ValueError("SHA256SUMS is empty")
    return entries


def parse_compatibility_document(raw: bytes) -> dict[str, Any]:
    """Validate Haeryong compatibility.json, tolerating additive v0.1.1+ fields."""
    try:
        doc = json.loads(raw.decode("utf-8"))
    except (UnicodeDecodeError, ValueError) as error:
        raise ValueError("compatibility.json is unreadable JSON") from error
    if not isinstance(doc, dict):
        raise TypeError("compatibility.json must be a JSON object")
    if doc.get("schema") != HAERYONG_COMPAT_SCHEMA:
        raise ValueError(
            f"compatibility.json schema must be {HAERYONG_COMPAT_SCHEMA!r}"
        )
    companion_skills: list[dict[str, Any]] | None = None
    if "companion_skills" in doc and doc["companion_skills"] is not None:
        raw_companions = doc["companion_skills"]
        if not isinstance(raw_companions, list):
            raise ValueError("compatibility.json companion_skills must be a list")
        parsed_companions: list[dict[str, Any]] = []
        for item in raw_companions:
            if isinstance(item, str) and item.strip():
                parsed_companions.append({"name": item.strip()})
            elif isinstance(item, dict) and isinstance(item.get("name"), str):
                parsed_companions.append(dict(item))
            else:
                raise ValueError("compatibility.json companion_skills item is invalid")
        companion_skills = parsed_companions
    return {
        "schema": doc["schema"],
        "companion_skills": companion_skills,
        "raw": doc,
    }


def _normalize_archive_members(
    members: dict[str, bytes],
) -> tuple[str | None, dict[str, bytes]]:
    """Strip an optional single shared top-level directory prefix."""
    if not members:
        raise ValueError("Haeryong archive contains no regular files")
    prefixes = {name.split("/", 1)[0] for name in members if "/" in name}
    if len(prefixes) == 1 and all("/" in name for name in members):
        prefix = next(iter(prefixes))
        stripped = {name.split("/", 1)[1]: body for name, body in members.items()}
        if "SHA256SUMS" in stripped and "compatibility.json" in stripped:
            return prefix, stripped
    return None, members


_PIN_DEFAULT: Any = object()


def verify_and_extract_archive(
    archive_path: Path,
    outer_sha256sums_path: Path,
    dest_dir: Path | None = None,
    *,
    expected_outer_sha256: str | None = _PIN_DEFAULT,
    expected_archive_sha256: str | None = _PIN_DEFAULT,
    expected_skill_sha256: str | None = _PIN_DEFAULT,
) -> dict[str, Any]:
    """Perform double-checksum verification of a Haeryong macOS ARM64 archive."""
    if expected_outer_sha256 is _PIN_DEFAULT:
        expected_outer_sha256 = HAERYONG_OUTER_SHA256SUMS_SHA256
    if expected_archive_sha256 is _PIN_DEFAULT:
        expected_archive_sha256 = HAERYONG_ARCHIVE_SHA256
    if expected_skill_sha256 is _PIN_DEFAULT:
        expected_skill_sha256 = HAERYONG_SKILL_SHA256
    for label, path in (
        ("outer SHA256SUMS", outer_sha256sums_path),
        ("Haeryong archive", archive_path),
    ):
        if path.is_symlink() or not path.is_file():
            raise ValueError(f"{label} must be a regular non-symlink file: {path}")
    outer_bytes = outer_sha256sums_path.read_bytes()
    outer_digest = hashlib.sha256(outer_bytes).hexdigest()
    if expected_outer_sha256 is not None and outer_digest != expected_outer_sha256:
        raise ValueError("outer SHA256SUMS digest differs from pinned release")
    outer_entries = parse_sha256sums(outer_bytes)
    listed_archive_digest = outer_entries.get(archive_path.name)
    if listed_archive_digest is None:
        raise ValueError(f"outer SHA256SUMS does not list {archive_path.name}")
    archive_bytes = archive_path.read_bytes()
    archive_digest = hashlib.sha256(archive_bytes).hexdigest()
    if archive_digest != listed_archive_digest:
        raise ValueError("Haeryong archive digest differs from outer SHA256SUMS")
    if (
        expected_archive_sha256 is not None
        and archive_digest != expected_archive_sha256
    ):
        raise ValueError("Haeryong archive digest differs from pinned release")

    raw_members: dict[str, bytes] = {}
    try:
        with tarfile.open(fileobj=io.BytesIO(archive_bytes), mode="r:gz") as archive:
            for member in archive.getmembers():
                if member.isdir():
                    continue
                if not member.isfile() or member.issym() or member.islnk():
                    raise ValueError(
                        f"Haeryong archive contains unsafe entry: {member.name!r}"
                    )
                relative = _clean_relative(member.name)
                if relative in raw_members:
                    raise ValueError(f"Haeryong archive duplicates entry: {relative}")
                extracted = archive.extractfile(member)
                if extracted is None:
                    raise ValueError(f"cannot read archive entry: {relative}")
                raw_members[relative] = extracted.read()
    except tarfile.TarError as error:
        raise ValueError(f"Haeryong archive is unreadable: {error}") from error

    top_prefix, members = _normalize_archive_members(raw_members)
    required_inner = {
        "SHA256SUMS",
        "compatibility.json",
        "haeryong",
        "skills/use-haeryong/SKILL.md",
    }
    missing_inner = sorted(required_inner - set(members))
    if missing_inner:
        raise ValueError(
            "Haeryong archive is missing required files: " + ", ".join(missing_inner)
        )

    inner_sums_bytes = members["SHA256SUMS"]
    inner_entries = parse_sha256sums(inner_sums_bytes)
    for required_checked in (
        "compatibility.json",
        "haeryong",
        "skills/use-haeryong/SKILL.md",
    ):
        if required_checked not in inner_entries:
            raise ValueError(
                f"inner SHA256SUMS does not cover required file: {required_checked}"
            )
    for rel, expected_digest in inner_entries.items():
        if rel not in members:
            raise ValueError(f"inner SHA256SUMS lists missing file: {rel}")
        actual = hashlib.sha256(members[rel]).hexdigest()
        if actual != expected_digest:
            raise ValueError(f"inner SHA256SUMS mismatch for {rel}")

    compat = parse_compatibility_document(members["compatibility.json"])
    binary_digest = hashlib.sha256(members["haeryong"]).hexdigest()
    skill_digest = hashlib.sha256(members["skills/use-haeryong/SKILL.md"]).hexdigest()
    if expected_skill_sha256 is not None and skill_digest != expected_skill_sha256:
        raise ValueError(
            "bundled skills/use-haeryong/SKILL.md digest differs from pinned release"
        )

    if dest_dir is not None:
        if dest_dir.is_symlink():
            raise ValueError(f"unsafe extraction destination: {dest_dir}")
        dest_dir.mkdir(parents=True, exist_ok=True)
        for rel, body in sorted(members.items()):
            target = dest_dir / rel
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(body)
            target.chmod(0o755 if rel == "haeryong" else 0o644)
            if (
                hashlib.sha256(target.read_bytes()).hexdigest()
                != hashlib.sha256(body).hexdigest()
            ):
                raise ValueError(f"extracted file changed on disk: {rel}")

    return {
        "outer_sha256sums_sha256": outer_digest,
        "archive_sha256": archive_digest,
        "inner_sha256sums_sha256": hashlib.sha256(inner_sums_bytes).hexdigest(),
        "top_level_prefix": top_prefix,
        "binary_sha256": binary_digest,
        "skill_sha256": skill_digest,
        "compatibility_schema": compat["schema"],
        "companion_skills": compat["companion_skills"],
        "verified_inner_files": sorted(inner_entries),
    }


def parse_haeryong_json_envelope(raw_stdout: str) -> Any:
    """Parse Haeryong's closed --json envelope and return its `data` payload."""
    try:
        payload = json.loads(raw_stdout)
    except ValueError as error:
        raise ValueError("Haeryong output is not valid JSON") from error
    if not isinstance(payload, dict):
        raise TypeError("Haeryong JSON envelope must be an object")
    if set(payload) - _ENVELOPE_ALLOWED_KEYS or not {
        "data",
        "error",
        "request_id",
    }.issubset(payload):
        raise ValueError("Haeryong JSON envelope keys are invalid")
    if not isinstance(payload["request_id"], str) or not payload["request_id"].strip():
        raise ValueError("Haeryong JSON envelope request_id is missing")
    error = payload["error"]
    if error is not None:
        if isinstance(error, dict):
            code = error.get("code", "UNKNOWN")
            message = error.get("message", "")
            raise ValueError(f"Haeryong error ({code}): {message}")
        raise ValueError("Haeryong error field is malformed")
    return payload["data"]


def build_pairing_approval_intent(
    pairing: dict[str, Any],
    *,
    code: str | None = None,
    operation_id: str | None = None,
) -> dict[str, str]:
    """Construct the exact 4-field stdin JSON intent for `haeryong auth approve`."""
    resolved_op = operation_id or str(uuid.uuid4())
    resolved_code = code if code is not None else pairing.get("code")
    if not isinstance(resolved_code, str) or not resolved_code.strip():
        raise ValueError("pairing approval requires non-empty code")
    intent: dict[str, str] = {"code": resolved_code}
    for field in ("origin", "etag"):
        value = pairing.get(field)
        if not isinstance(value, str) or not value.strip():
            raise ValueError(f"pairing row lacks non-empty {field}")
        intent[field] = value
    if not isinstance(resolved_op, str) or not resolved_op.strip():
        raise ValueError("operation_id must be a non-empty string")
    intent["operation_id"] = resolved_op
    return intent


def encode_pairing_approval_intent(
    pairing: dict[str, Any],
    *,
    code: str | None = None,
    operation_id: str | None = None,
) -> str:
    """Encode the exact 4-field stdin JSON intent accepted by `auth approve`."""
    intent = build_pairing_approval_intent(
        pairing, code=code, operation_id=operation_id
    )
    return json.dumps(intent, separators=(",", ":"), ensure_ascii=False)


def allocate_ephemeral_port() -> int:
    """Allocate an available localhost TCP port for foreground `daemon run`."""
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.bind(("127.0.0.1", 0))
        return int(sock.getsockname()[1])


def _terminate_process_group(process: subprocess.Popen[str]) -> int | None:
    if process.poll() is not None:
        return process.returncode
    try:
        os.killpg(process.pid, signal.SIGTERM)
    except (ProcessLookupError, OSError):
        pass
    try:
        return process.wait(timeout=5.0)
    except subprocess.TimeoutExpired:
        try:
            os.killpg(process.pid, signal.SIGKILL)
        except (ProcessLookupError, OSError):
            pass
        try:
            return process.wait(timeout=5.0)
        except (subprocess.TimeoutExpired, OSError):
            return process.poll()
    except OSError:
        return process.poll()


def run_isolated_daemon_smoke(
    haeryong_bin: Path,
    work_dir: Path,
    repo_dir: Path,
    *,
    profile_name: str = "aquarium-vm-smoke",
    port: int | None = None,
    timeout: float = 30.0,
    env: dict[str, str] | None = None,
) -> dict[str, Any]:
    """Run an isolated SSH-safe foreground daemon + headless pairing + draft smoke."""
    if not haeryong_bin.is_file() or haeryong_bin.is_symlink():
        raise ValueError(
            f"regular non-symlink haeryong binary required: {haeryong_bin}"
        )
    work_dir.mkdir(parents=True, exist_ok=True)
    data_dir = work_dir / "data"
    client_dir = work_dir / "client"
    data_dir.mkdir(parents=True, mode=0o700, exist_ok=True)
    os.chmod(data_dir, 0o700)
    client_dir.mkdir(parents=True, mode=0o700, exist_ok=True)
    os.chmod(client_dir, 0o700)
    selected_port = port if port is not None else allocate_ephemeral_port()
    run_env = dict(os.environ if env is None else env)
    binary = str(haeryong_bin)
    profile_data_args = ["--profile", profile_name, "--data-dir", str(data_dir)]
    client_args = [*profile_data_args, "--client-dir", str(client_dir)]

    def invoke(
        args: list[str], *, cwd: Path = repo_dir, stdin_text: str | None = None
    ) -> Any:
        completed = subprocess.run(
            [binary, *args],
            cwd=cwd,
            env=run_env,
            input=stdin_text,
            capture_output=True,
            text=True,
            timeout=timeout,
            check=False,
        )
        if completed.returncode != 0:
            raise RuntimeError(
                f"haeryong {' '.join(args)} failed (rc={completed.returncode}): "
                f"{(completed.stderr or completed.stdout).strip()[:400]}"
            )
        return parse_haeryong_json_envelope(completed.stdout)

    invoke(["init", *profile_data_args, "--json"], cwd=work_dir)

    daemon_log = (work_dir / "daemon.log").open("w", encoding="utf-8")
    daemon: subprocess.Popen[str] | None = None
    try:
        daemon = subprocess.Popen(
            [
                binary,
                "daemon",
                "run",
                *profile_data_args,
                "--port",
                str(selected_port),
            ],
            cwd=work_dir,
            env=run_env,
            stdin=subprocess.DEVNULL,
            stdout=daemon_log,
            stderr=daemon_log,
            text=True,
            start_new_session=True,
        )
        deadline = time.monotonic() + timeout
        ready = False
        while time.monotonic() < deadline:
            if daemon.poll() is not None:
                raise RuntimeError(
                    f"foreground haeryong daemon exited early (rc={daemon.returncode})"
                )
            probe = subprocess.run(
                [binary, "service", "status", *profile_data_args, "--json"],
                cwd=work_dir,
                env=run_env,
                capture_output=True,
                text=True,
                timeout=min(timeout, 5.0),
                check=False,
            )
            if probe.returncode == 0:
                try:
                    state = parse_haeryong_json_envelope(probe.stdout)
                except (ValueError, TypeError):
                    state = None
                if isinstance(state, dict) and (
                    (
                        state.get("control_ready") is True
                        and isinstance(state.get("storage"), dict)
                        and state["storage"].get("ready") is True
                    )
                    or state.get("running") is True
                ):
                    ready = True
                    break
            time.sleep(0.1)
        if not ready:
            raise RuntimeError("foreground haeryong daemon did not report ready")

        connect1 = invoke(["auth", "connect", *client_args, "--json"], cwd=work_dir)
        if (
            not isinstance(connect1, dict)
            or connect1.get("connected") is not False
            or connect1.get("state") != "pending"
            or not isinstance(connect1.get("pairing_id"), str)
            or not connect1["pairing_id"].strip()
            or not isinstance(connect1.get("code"), str)
            or not connect1["code"].strip()
        ):
            raise RuntimeError(
                f"initial haeryong auth connect did not return pending pairing: {connect1!r}"
            )
        pairing_id = connect1["pairing_id"].strip()
        pairing_code = connect1["code"].strip()

        pairings_data = invoke(
            ["auth", "pairings", *profile_data_args, "--json"],
            cwd=work_dir,
        )
        rows = (
            pairings_data
            if isinstance(pairings_data, list)
            else pairings_data.get("pairings", [])
            if isinstance(pairings_data, dict)
            and isinstance(pairings_data.get("pairings"), list)
            else pairings_data.get("items", [])
            if isinstance(pairings_data, dict)
            and isinstance(pairings_data.get("items"), list)
            else []
        )
        pairing_row: dict[str, Any] | None = None
        for row in rows:
            if isinstance(row, dict) and row.get("pairing_id") == pairing_id:
                pairing_row = row
                break
        if pairing_row is None:
            raise RuntimeError(
                f"pending pairing {pairing_id!r} not observed in haeryong auth pairings"
            )

        intent_json = encode_pairing_approval_intent(
            {
                "origin": pairing_row.get("origin") or connect1.get("origin"),
                "etag": pairing_row.get("etag") or connect1.get("etag"),
            },
            code=pairing_code,
        )
        invoke(
            [
                "auth",
                "approve",
                pairing_id,
                *profile_data_args,
                "--json",
            ],
            cwd=work_dir,
            stdin_text=intent_json,
        )
        connect2 = invoke(["auth", "connect", *client_args, "--json"], cwd=work_dir)
        if not isinstance(connect2, dict) or connect2.get("connected") is not True:
            raise RuntimeError(
                f"second haeryong auth connect did not complete pairing: {connect2!r}"
            )

        status_data = invoke(["status", *client_args, "--json"], cwd=repo_dir)
        if not isinstance(status_data, dict):
            raise TypeError(f"expected status object, got {status_data!r}")
        provider = status_data.get("provider")
        scheduler = status_data.get("scheduler")
        if not isinstance(provider, dict):
            raise TypeError(f"expected status.provider object, got {status_data!r}")
        ai_enabled = provider.get("enabled")
        raw_reason = provider.get("reason")
        provider_reason = raw_reason if isinstance(raw_reason, str) else None
        if ai_enabled is not False:
            raise RuntimeError(f"expected provider.enabled=false, got {ai_enabled!r}")
        if provider_reason != "ai_disabled":
            raise RuntimeError(
                f"expected provider.reason='ai_disabled', got {provider_reason!r}"
            )
        if not isinstance(scheduler, dict):
            raise TypeError(f"expected status.scheduler object, got {status_data!r}")
        if scheduler.get("available") is not False:
            raise RuntimeError(f"expected scheduler.available=false, got {scheduler!r}")
        features = (
            status_data.get("features")
            if isinstance(status_data.get("features"), dict)
            else None
        )
        if features is not None and features.get("drafts") is not True:
            raise RuntimeError(f"expected features.drafts=true, got {features!r}")

        projects_reg = invoke(
            [
                "projects",
                "register",
                *client_args,
                "--name",
                "Aquarium VM Smoke",
                "--json",
            ],
            cwd=repo_dir,
        )
        project_id = None
        if isinstance(projects_reg, dict):
            reg_result = projects_reg.get("result")
            if isinstance(reg_result, dict) and isinstance(
                reg_result.get("project_id"), str
            ):
                project_id = reg_result["project_id"].strip()
            elif isinstance(projects_reg.get("project_id"), str):
                project_id = projects_reg["project_id"].strip()
        if not project_id:
            raise RuntimeError(
                f"projects register returned no project_id: {projects_reg!r}"
            )

        open_data = invoke(
            [
                "authoring",
                "open",
                *client_args,
                "--project",
                project_id,
                "--json",
            ],
            cwd=repo_dir,
        )
        open_file = work_dir / "saved-open.json"
        open_file.write_text(
            json.dumps(open_data, indent=2, ensure_ascii=False) + "\n",
            encoding="utf-8",
        )
        if isinstance(open_data, dict) and isinstance(
            open_data.get("absolute_path"), str
        ):
            working_tree = Path(open_data["absolute_path"])
            if working_tree.is_dir() and not working_tree.is_symlink():
                (working_tree / "report.html").write_text(
                    "<!doctype html><html><body><h1>Aquarium VM Smoke Draft</h1></body></html>\n",
                    encoding="utf-8",
                )
        submit_data = invoke(
            [
                "authoring",
                "submit",
                *client_args,
                "--input",
                str(open_file),
                "--name",
                "Aquarium VM Smoke Draft",
                "--document-purpose",
                "plan",
                "--json",
            ],
            cwd=repo_dir,
        )
        draft_id: str | None = None
        submit_work: Any = open_data
        if isinstance(submit_data, dict):
            draft_obj = submit_data.get("draft")
            if (
                isinstance(draft_obj, dict)
                and isinstance(draft_obj.get("draft_id"), str)
                and draft_obj["draft_id"].strip()
            ):
                draft_id = draft_obj["draft_id"].strip()
            if isinstance(submit_data.get("work"), dict):
                submit_work = submit_data["work"]
        if not draft_id:
            raise RuntimeError(
                f"authoring submit returned no draft.draft_id: {submit_data!r}"
            )
        submit_file = work_dir / "saved-submit.json"
        submit_file.write_text(
            json.dumps(submit_work, indent=2, ensure_ascii=False) + "\n",
            encoding="utf-8",
        )

        drafts_data = invoke(["drafts", "list", *client_args, "--json"], cwd=repo_dir)
        draft_rows = (
            drafts_data
            if isinstance(drafts_data, list)
            else drafts_data.get("drafts")
            if isinstance(drafts_data, dict)
            and isinstance(drafts_data.get("drafts"), list)
            else drafts_data.get("items")
            if isinstance(drafts_data, dict)
            and isinstance(drafts_data.get("items"), list)
            else []
        )
        drafts_matched = any(
            isinstance(row, dict) and row.get("draft_id") == draft_id
            for row in draft_rows
        )
        if not drafts_matched:
            raise RuntimeError(
                f"submitted draft {draft_id!r} not observed in drafts list"
            )

        invoke(
            [
                "authoring",
                "release",
                *client_args,
                "--input",
                str(submit_file),
                "--json",
            ],
            cwd=repo_dir,
        )
    finally:
        if daemon is not None:
            _terminate_process_group(daemon)
        daemon_log.close()

    return {
        "profile": profile_name,
        "port": selected_port,
        "project_id": project_id,
        "pairing_id": pairing_id,
        "ai_enabled": ai_enabled,
        "provider_reason": provider_reason,
        "features": features,
        "draft_id": draft_id,
        "submit_observed": submit_data is not None,
        "drafts_observed": drafts_matched,
        "daemon_terminated": daemon is not None and daemon.poll() is not None,
    }


def _surface_digest(path: Path) -> dict[str, Any]:
    if not os.path.lexists(path):
        return {"present": False}
    info = os.lstat(path)
    if stat.S_ISLNK(info.st_mode):
        return {"present": True, "kind": "symlink", "target": os.readlink(path)}
    if stat.S_ISREG(info.st_mode):
        return {
            "present": True,
            "kind": "file",
            "mode": oct(stat.S_IMODE(info.st_mode)),
            "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
        }
    if stat.S_ISDIR(info.st_mode):
        entries = []
        for child in sorted(path.rglob("*")):
            rel = child.relative_to(path).as_posix()
            cinfo = os.lstat(child)
            if stat.S_ISLNK(cinfo.st_mode):
                entries.append(
                    {"path": rel, "kind": "symlink", "target": os.readlink(child)}
                )
            elif stat.S_ISREG(cinfo.st_mode):
                entries.append(
                    {
                        "path": rel,
                        "kind": "file",
                        "mode": oct(stat.S_IMODE(cinfo.st_mode)),
                        "sha256": hashlib.sha256(child.read_bytes()).hexdigest(),
                    }
                )
        digest = hashlib.sha256(
            json.dumps(entries, sort_keys=True, separators=(",", ":")).encode("utf-8")
        ).hexdigest()
        return {
            "present": True,
            "kind": "dir",
            "entries_sha256": digest,
            "count": len(entries),
        }
    return {"present": True, "kind": "other"}


def _metadata_only_directory_surface(path: Path) -> dict[str, Any]:
    """Record presence and entry names/kinds/sizes only (never reads file bytes)."""
    if not os.path.lexists(path):
        return {"present": False}
    info = os.lstat(path)
    if stat.S_ISLNK(info.st_mode):
        return {"present": True, "kind": "symlink", "target": os.readlink(path)}
    if stat.S_ISREG(info.st_mode):
        return {"present": True, "kind": "file", "size": info.st_size}
    if stat.S_ISDIR(info.st_mode):
        entries = []
        for child in sorted(path.rglob("*")):
            rel = child.relative_to(path).as_posix()
            cinfo = os.lstat(child)
            if stat.S_ISLNK(cinfo.st_mode):
                entries.append(
                    {"path": rel, "kind": "symlink", "target": os.readlink(child)}
                )
            elif stat.S_ISREG(cinfo.st_mode):
                entries.append({"path": rel, "kind": "file", "size": cinfo.st_size})
            elif stat.S_ISDIR(cinfo.st_mode):
                entries.append({"path": rel, "kind": "dir"})
            else:
                entries.append({"path": rel, "kind": "other"})
        return {"present": True, "kind": "dir", "entries": entries}
    return {"present": True, "kind": "other"}


def _launch_agents_haeryong_surface(home: Path) -> dict[str, Any]:
    """Record presence/names/metadata of `*haeryong*` LaunchAgents without reading bytes."""
    agents_dir = home / "Library/LaunchAgents"
    if (
        not os.path.lexists(agents_dir)
        or agents_dir.is_symlink()
        or not agents_dir.is_dir()
    ):
        return {"present": False, "entries": []}
    matched = []
    for child in sorted(agents_dir.iterdir(), key=lambda p: p.name):
        if "haeryong" not in child.name.lower():
            continue
        cinfo = os.lstat(child)
        if stat.S_ISLNK(cinfo.st_mode):
            matched.append(
                {"name": child.name, "kind": "symlink", "target": os.readlink(child)}
            )
        elif stat.S_ISREG(cinfo.st_mode):
            matched.append({"name": child.name, "kind": "file", "size": cinfo.st_size})
        elif stat.S_ISDIR(cinfo.st_mode):
            matched.append({"name": child.name, "kind": "dir"})
        else:
            matched.append({"name": child.name, "kind": "other"})
    return {"present": bool(matched), "entries": matched}


def observe_haeryong_surfaces(home: Path) -> dict[str, Any]:
    """Read-only snapshot of Haeryong and stack-diagram install surfaces (zero credentials/SQLite)."""
    raw_claude_dir = os.environ.get("CLAUDE_CONFIG_DIR", "").strip()
    claude_root = (
        Path(raw_claude_dir).expanduser() if raw_claude_dir else home / ".claude"
    )
    claude_skills = claude_root / "skills"
    return {
        "local_bin_haeryong": _surface_digest(home / ".local/bin/haeryong"),
        "shared_use_haeryong": _surface_digest(home / ".agents/skills/use-haeryong"),
        "shared_stack_diagram": _surface_digest(home / ".agents/skills/stack-diagram"),
        "claude_use_haeryong": _surface_digest(claude_skills / "use-haeryong"),
        "claude_stack_diagram": _surface_digest(claude_skills / "stack-diagram"),
        "launch_agents_haeryong": _launch_agents_haeryong_surface(home),
        "app_support_haeryong": _metadata_only_directory_surface(
            home / "Library/Application Support/haeryong"
        ),
    }


def observe_environment(context: Any, phase: str) -> dict[str, Any]:
    """Capture Aquarium, primary host, and Haeryong/stack-diagram surface identity."""
    import recipe_lib as lib

    candidate = phase == "candidate"
    expected = context.dev_version if candidate else context.inputs["prior"]["version"]
    version = context.established_plugin_version()
    if version != expected.removeprefix("v"):
        raise lib.RecipeError(
            f"{phase} needs the sealed Aquarium installation on primary host",
            "incomplete",
        )
    primary_host = getattr(context, "host", "agy")
    if primary_host != "agy":
        raise lib.RecipeError(
            f"haeryong-adoption requires primary host agy, got {primary_host!r}",
            "incomplete",
        )
    host_bin = context.require_host_binary(primary_host)
    host_version = lib.run([host_bin, "--version"], timeout=60)
    result: dict[str, Any] = {
        "aquarium": {
            "primary_host": primary_host,
            "host_version": (host_version.stdout or host_version.stderr).strip(),
            "version": version,
        },
        "haeryong_baseline": observe_haeryong_surfaces(context.home),
    }
    if candidate:
        payload = context.inputs.get("haeryong_adoption")
        if not isinstance(payload, dict) or payload.get("payload_root") != PAYLOAD_ROOT:
            raise lib.RecipeError(
                "sealed haeryong_adoption input metadata is missing", "incomplete"
            )
        payload_dir = context.root / PAYLOAD_ROOT
        for rel, expected_sha in payload.get("files", {}).items():
            file_path = payload_dir / rel
            if (
                file_path.is_symlink()
                or not file_path.is_file()
                or lib.sha256_file(file_path) != expected_sha
            ):
                raise lib.RecipeError(
                    f"sealed Haeryong adoption file differs from manifest: {rel}",
                    "incomplete",
                )
        result["haeryong_payload"] = {
            "haeryong_version": payload["haeryong_version"],
            "archive_sha256": payload["archive_sha256"],
            "skill_sha256": payload["skill_sha256"],
            "stack_diagram_version": payload["stack_diagram_version"],
            "stack_diagram_tree_sha256": payload["stack_diagram_tree_sha256"],
        }
    return result


def run(context: Any, phase: str, case: str | None = None) -> int:
    """Dispatch `haeryong-adoption` manual Job phases via shared `manual_cases`."""
    import manual_cases

    return manual_cases.run(
        context,
        phase,
        case,
        suite=SUITE,
        case_ids=CASE_IDS,
        observe_environment=observe_environment,
        profile_name="candidate",
        require_podway=False,
        baseline_check="haeryong-adoption-baseline",
        required_fixture_files=REQUIRED_FIXTURE_FILES,
        env_identity_keys=("aquarium", "haeryong_baseline"),
    )
