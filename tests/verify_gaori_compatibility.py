"""Exercise supported Gaori releases (v0.2.1+ within v0.2.x) with disposable Aquarium fixtures."""

from __future__ import annotations

import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any
from unittest import mock

import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "plugins/aquarium/skills/dev-setup/scripts"))
import inspect_tools

GAORI_READ_SCHEMAS = inspect_tools.GAORI_READ_SCHEMAS
GAORI_FLAT_SCHEMAS = inspect_tools.GAORI_FLAT_SCHEMAS
GAORI_ERROR_SCHEMA = inspect_tools.GAORI_ERROR_SCHEMA
GAORI_V021_ERROR_CODES = frozenset(
    {
        "artifact_integrity_error",
        "attempt_mismatch",
        "config_invalid",
        "config_not_found",
        "config_path_not_found",
        "cursor_invalid",
        "excerpt_unverified_legacy",
        "failure_not_found",
        "input_unreadable",
        "internal_error",
        "invalid_arguments",
        "publish_in_progress",
        "run_not_finished",
        "run_not_found",
    }
)


def require(condition: bool, message: str) -> None:
    if not condition:
        raise RuntimeError(message)


def decode_read_payload(
    command: str,
    payload: Any,
    *,
    require_envelope: bool = False,
) -> tuple[dict[str, Any], dict[str, Any] | None]:
    decoded = inspect_tools.decode_gaori_read_payload(command, payload)
    require(
        decoded["ok"] and isinstance(decoded["data"], dict),
        f"{command}: dual-read decode failed ({decoded['error_code']})",
    )
    if require_envelope:
        require(
            decoded["mode"] == "envelope",
            f"{command}: expected envelope {GAORI_READ_SCHEMAS[command]}, got {decoded['mode']}",
        )
    return decoded["data"], decoded["envelope"]


def decode_error_payload(payload: Any) -> dict[str, Any]:
    parsed = inspect_tools.parse_gaori_error_envelope(payload)
    require(parsed is not None, "invalid gaori.error/v1 payload")
    assert parsed is not None
    return parsed


def parse_version_handshake(
    payload: Any,
) -> tuple[str, dict[str, str], list[dict[str, Any]]]:
    require(isinstance(payload, dict), "version --json did not return an object")
    require(payload.get("name") == "gaori", "version --json name mismatch")
    version = payload.get("version")
    require(
        isinstance(version, str) and inspect_tools.supported_gaori_version(version),
        f"unsupported Gaori version: {version!r}",
    )
    capabilities = payload.get("capabilities")
    require(
        isinstance(capabilities, list)
        and all(isinstance(entry, str) for entry in capabilities)
        and "context_refs" in capabilities,
        "version --json capabilities must include 'context_refs'",
    )
    read_schemas = payload.get("read_schemas")
    require(isinstance(read_schemas, list), "read_schemas must be a list")
    advertised_read_schemas: dict[str, str] = {}
    for entry in read_schemas:
        require(isinstance(entry, dict), "read_schemas entry must be an object")
        command = entry.get("command")
        schema = entry.get("schema")
        require(
            isinstance(command, str)
            and command in GAORI_READ_SCHEMAS
            and command not in advertised_read_schemas
            and schema == GAORI_READ_SCHEMAS[command],
            f"unexpected read_schemas entry: {entry!r}",
        )
        advertised_read_schemas[command] = schema
    require(
        set(advertised_read_schemas) == set(GAORI_READ_SCHEMAS),
        f"read_schemas must advertise all 9 observation commands, got {sorted(advertised_read_schemas)}",
    )
    errors = payload.get("errors")
    require(
        isinstance(errors, list) and bool(errors), "errors must be a non-empty list"
    )
    errors_table: list[dict[str, Any]] = []
    error_codes: set[str] = set()
    for entry in errors:
        require(
            isinstance(entry, dict)
            and isinstance(entry.get("code"), str)
            and bool(inspect_tools.GAORI_ERROR_CODE_RE.fullmatch(entry["code"]))
            and type(entry.get("retryable")) is bool,
            f"invalid errors table entry: {entry!r}",
        )
        if entry["code"] == "publish_in_progress":
            require(
                entry["retryable"] is True,
                "publish_in_progress must be retryable",
            )
        else:
            require(
                entry["retryable"] is False,
                f"{entry['code']} must not be retryable",
            )
        error_codes.add(entry["code"])
        errors_table.append(entry)
    missing_errors = sorted(GAORI_V021_ERROR_CODES - error_codes)
    require(
        not missing_errors,
        f"errors table missing v0.2.1 codes: {missing_errors}",
    )
    assert isinstance(version, str)
    return version, advertised_read_schemas, errors_table


def digest(data: bytes) -> str:
    return "sha256:" + hashlib.sha256(data).hexdigest()


def signature_hashes(records: list[dict]) -> list[str]:
    return sorted(digest(row["signature"].encode()) for row in records)


def require_excerpt(excerpt: bytes, block: bytes) -> None:
    header = block.splitlines()[0].replace(b"token=secret", b"token=<redacted>")
    require(
        header in excerpt and b"token=secret" not in excerpt,
        "excerpt missing its redacted failure header",
    )


def verify(binary: Path) -> None:
    with tempfile.TemporaryDirectory(prefix="aquarium-gaori-", dir="/tmp") as temporary:
        root = Path(temporary).resolve()
        repo, home, bin_dir = root / "repo", root / "home", root / "bin"
        for directory in (repo, home, bin_dir):
            directory.mkdir()
        executable = bin_dir / "gaori"
        shutil.copy2(binary, executable)
        binary_digest = digest(executable.read_bytes())
        env = {
            "HOME": str(home),
            "PATH": str(bin_dir) + os.pathsep + os.defpath,
            "CODEX_HOME": str(home / ".codex"),
            "GIT_CONFIG_NOSYSTEM": "1",
            "GIT_CONFIG_GLOBAL": os.devnull,
            "GIT_CONFIG_SYSTEM": os.devnull,
            "GIT_TERMINAL_PROMPT": "0",
            "GIT_CEILING_DIRECTORIES": str(root),
            "GIT_OPTIONAL_LOCKS": "0",
            "TMPDIR": str(root),
        }
        # An enclosing repository makes accidental upward Git discovery observable.
        (root / "sentinel").write_text("enclosing repository fixture\n")
        for args in (
            ("init", "-q"),
            ("add", "sentinel"),
            (
                "-c",
                "user.name=Compatibility Fixture",
                "-c",
                "user.email=fixture@example.test",
                "-c",
                "core.hooksPath=/dev/null",
                "commit",
                "--allow-empty",
                "-qm",
                "fixture",
            ),
        ):
            subprocess.run(
                ["git", "-C", str(root), *args],
                cwd=root,
                env=env,
                capture_output=True,
                check=True,
                timeout=30,
            )
        parent_index = root / ".git/index"
        index_before = parent_index.read_bytes()
        passed = []

        def run(
            *args: str,
            code: int = 0,
            extra_env: dict[str, str] | None = None,
        ) -> dict:
            call_env = env if extra_env is None else {**env, **extra_env}
            result = subprocess.run(
                [str(executable), "--json", "--repo", str(repo), *args],
                cwd=repo,
                env=call_env,
                capture_output=True,
                text=True,
                timeout=30,
                check=False,
            )
            require(
                result.returncode == code,
                f"{args[:2]}: expected exit {code}, got {result.returncode}: "
                f"{result.stderr[:1000]}",
            )
            return json.loads(result.stdout) if result.stdout.strip() else {}

        def record(name: str) -> None:
            passed.append(name)
            print(f"PASS {name}", flush=True)

        detected_version, advertised_read_schemas, _ = parse_version_handshake(
            run("version")
        )

        def run_read(
            command: str,
            *args: str,
            code: int = 0,
            require_envelope: bool = False,
        ) -> tuple[dict[str, Any], dict[str, Any] | None]:
            data, envelope = decode_read_payload(
                command,
                run(*args, code=code),
                require_envelope=require_envelope,
            )
            if envelope is not None:
                require(
                    envelope["tool_version"] == detected_version,
                    f"{command}: envelope tool_version {envelope['tool_version']!r} != {detected_version!r}",
                )
            return data, envelope

        config = repo / ".gaori/tester.yaml"
        config.parent.mkdir()
        argv = [
            sys.executable,
            "-c",
            "import pathlib,sys; sys.stdout.buffer.write(pathlib.Path('input.log').read_bytes()); sys.exit(7)",
        ]
        # JSON is valid YAML; use it to preserve the exact fixture child argv.
        config.write_text(
            json.dumps(
                {
                    "version": 2,
                    "commands": {
                        "unit": {
                            "command": argv,
                            "tags": ["unit"],
                            "parser": "generic",
                            "timeout_sec": 30,
                        }
                    },
                    "redaction": {
                        "patterns": [
                            {
                                "name": "token",
                                "regex": "token=secret",
                                "replace": "token=<redacted>",
                            }
                        ]
                    },
                }
            )
        )
        with mock.patch.dict(os.environ, env, clear=True):
            tool = inspect_tools.inspect_gaori(repo, 5.0)
        require(
            tool["version"] == detected_version
            and tool["version_supported"]
            and tool["status"] == "configured"
            and tool["probes"]["config_check"]["ok"],
            "Aquarium adapter rejected the release/config",
        )
        record("release-version-and-aquarium-adapter")

        noise = b"neutral filler\n" * 25000
        blocks = [
            b"TypeError: early\nsrc/early.ts:1:2\n\n",
            b"TypeError: middle\nsrc/middle.ts:2:3\n\n",
            b"TypeError: late token=secret\nsrc/late.ts:3:4\n",
        ]
        raw = noise.join(blocks)
        source = repo / "input.log"
        source.write_bytes(raw)

        def artifacts(result: dict, expected: bytes) -> tuple[dict, dict, Path]:
            summary_path = repo / result["summary_json"]
            summary_bytes = summary_path.read_bytes()
            summary = json.loads(summary_bytes)
            status = json.loads((repo / result["status_json"]).read_bytes())
            copied = repo / summary["raw_log"]
            require(copied.read_bytes() == expected, "raw bytes changed")
            require(
                summary["raw_log_sha256"] == digest(expected), "raw digest mismatch"
            )
            require(
                status["summary_sha256"] == digest(summary_bytes),
                "summary digest mismatch",
            )
            require(
                status.get("schema") == "gaori-status.v1",
                f"status schema mismatch: {status.get('schema')!r}",
            )
            require(
                isinstance(status.get("attempt_id"), str)
                and bool(status["attempt_id"])
                and summary.get("attempt_id") == status["attempt_id"],
                "status/summary attempt_id missing or mismatched",
            )
            require(
                "context_refs" not in summary,
                "summary must omit context_refs",
            )
            for failure in summary["failures"] or []:
                excerpt_bytes = (summary_path.parent / failure["excerpt"]).read_bytes()
                require(
                    failure.get("excerpt_sha256") == digest(excerpt_bytes),
                    f"excerpt_sha256 mismatch for {failure.get('id')}",
                )
            for kind in ("failure", "warning"):
                hashes = signature_hashes(summary[kind + "s"] or [])
                require(
                    status[kind + "_signatures"] == hashes, "decoded signature mismatch"
                )
            require(
                not summary.get("git_revision") and summary.get("git_dirty") is None,
                "fixture inherited enclosing Git provenance",
            )
            require(
                parent_index.read_bytes() == index_before, "enclosing Git index changed"
            )
            return summary, status, summary_path

        configured_summary_rel = ""
        for name, args, code in (
            ("configured", ("run", "unit"), 7),
            ("ad-hoc", ("run", "--parser", "generic", "--tag", "unit", "--", *argv), 7),
            ("summarize", ("summarize", "input.log"), 0),
        ):
            run_result = run(*args, code=code)
            if name == "configured":
                configured_summary_rel = run_result["summary_json"]
            summary, _, path = artifacts(run_result, raw)
            require(
                summary["status"] == "failed"
                and summary["exit_code"] == (7 if name != "summarize" else 1),
                "child/inferred result mismatch",
            )
            require(
                summary["extractor_status"] != "degraded"
                and summary["failure_count"] == 3,
                "complete-log extraction lost a failure",
            )
            for failure, block in zip(summary["failures"], blocks, strict=True):
                span = failure["raw_span"]
                start, end = span["start_byte"], span["end_byte"]
                require(
                    0 <= start <= raw.index(block) < end <= len(raw)
                    and block.splitlines()[0] in raw[start:end]
                    and span["start_line"] == raw[:start].count(b"\n") + 1,
                    "incorrect absolute span",
                )
                excerpt = (path.parent / failure["excerpt"]).read_bytes()
                require_excerpt(excerpt, block)
            record(name + "-complete-log-evidence")

        before = sorted(p.relative_to(repo) for p in repo.rglob("*"))
        parsers_list, _ = run_read(
            "parsers list",
            "parsers",
            "list",
            require_envelope=True,
        )
        require(
            isinstance(parsers_list.get("parsers"), list)
            and "generic" in parsers_list["parsers"],
            "parsers list missing generic parser",
        )
        parsers_catalog, _ = run_read(
            "parsers catalog",
            "parsers",
            "catalog",
            require_envelope=True,
        )
        require(
            parsers_catalog.get("schema_version") == "gaori-parser-catalog.v1"
            and isinstance(parsers_catalog.get("parsers"), list)
            and any(
                isinstance(row, dict) and row.get("label") == "generic"
                for row in parsers_catalog["parsers"]
            ),
            "parsers catalog contract mismatch",
        )
        detected, _ = run_read(
            "parsers detect",
            "parsers",
            "detect",
            "input.log",
            require_envelope=True,
        )
        require(
            detected["scanned_bytes"] == len(raw) == detected["total_bytes"]
            and not detected["truncated"],
            "parser detection did not read complete log",
        )
        config_checked, _ = run_read(
            "config check",
            "config",
            "check",
            "--sample",
            "input.log",
            require_envelope=True,
        )
        require(
            type(config_checked.get("schema_version")) is int,
            "config check schema_version must remain an integer",
        )
        sample = config_checked["redaction_sample"]
        require(
            sample["sample_bytes"] == len(raw) and sample["total_matches"] == 1,
            "redaction sample count mismatch",
        )
        require(
            before == sorted(p.relative_to(repo) for p in repo.rglob("*")),
            "read-only diagnosis created artifacts",
        )
        record("full-log-detection-and-redaction-sample")

        source.write_bytes(noise)
        summary, _, _ = artifacts(run("summarize", "input.log"), noise)
        require(
            summary["status"] == "passed" and summary["extractor_status"] == "no_match",
            "size degraded a passing log",
        )
        dense = b"".join(
            f"TypeError: failure {i}\nsrc/a.ts:{i + 1}:2\n\n".encode()
            for i in range(60)
        )
        source.write_bytes(dense)
        summary, _, _ = artifacts(run("summarize", "input.log"), dense)
        require(
            summary["failures_truncated"]
            and summary["failure_count"] <= 50
            and summary["extractor_status"] == "degraded",
            "record cap lost its degradation",
        )
        record("size-only-no-match-and-record-truncation")

        malformed = (
            b"neutral\nneutral\nneutral\nTypeError: bad \xff\xfe\nsrc/bad.ts:1:2\n\nwarning: bad \xff\n"
            + noise
        )
        source.write_bytes(malformed)
        result = run("run", "unit", code=7)
        summary, _, _ = artifacts(result, malformed)
        require(
            summary["failure_count"] == 1 and summary["warning_count"] == 1,
            "malformed signature fixture did not extract both kinds",
        )
        run(
            "rules", "propose", "--summary", result["summary_json"], "--failure", "F001"
        )
        stats, _ = run_read(
            "runs stats",
            "runs",
            "stats",
            "unit",
            require_envelope=True,
        )
        require(
            stats.get("schema") == "gaori-command-stats.v1"
            and stats["observed_terminal_count"] == 2
            and stats["skipped_runs"] == 0,
            "insights rejected a configured run",
        )
        estimate, _ = run_read(
            "runs estimate",
            "runs",
            "estimate",
            "unit",
            "--elapsed-ms",
            "500",
            require_envelope=True,
        )
        require(
            estimate.get("schema") == "gaori-command-estimate.v1"
            and estimate.get("command_id") == "unit",
            "runs estimate contract mismatch",
        )
        runs_listed, _ = run_read(
            "runs list",
            "runs",
            "list",
            require_envelope=True,
        )
        require(
            runs_listed.get("skipped_runs") == 0
            and isinstance(runs_listed.get("runs"), list)
            and len(runs_listed["runs"]) >= 2,
            "runs list did not return configured runs",
        )
        summary_excerpt, _ = run_read(
            "excerpt",
            "excerpt",
            "--summary",
            configured_summary_rel,
            "F003",
            require_envelope=True,
        )
        require(
            summary_excerpt.get("failure_id") == "F003",
            "summary excerpt failure_id mismatch",
        )
        require_excerpt(summary_excerpt["content"].encode(), blocks[2])
        record("malformed-utf8-hashes-proposal-and-insights")

        if (
            "runs show" in advertised_read_schemas
            or "excerpt" in advertised_read_schemas
        ):
            configured_entry = next(
                (
                    row
                    for row in runs_listed["runs"]
                    if row.get("summary_json") == configured_summary_rel
                ),
                None,
            )
            require(
                configured_entry is not None,
                "runs list missing configured unit run for I4 observation checks",
            )
            assert configured_entry is not None
            native_id = (
                configured_entry.get("native_id")
                or Path(configured_entry["run_dir"]).name
            )
            if "runs show" in advertised_read_schemas:
                shown, show_env = run_read(
                    "runs show",
                    "runs",
                    "show",
                    native_id,
                    require_envelope=True,
                )
                require(
                    show_env is not None
                    and isinstance((show_env.get("source") or {}).get("revision"), str)
                    and shown.get("native_id") == native_id
                    and shown.get("command_id") == "unit"
                    and shown.get("status") == "failed"
                    and shown.get("failure_count") == 3,
                    "runs show I4 envelope contract mismatch",
                )
                missing_payload = run("runs", "show", "20200101T000000", code=3)
                missing_error = decode_error_payload(missing_payload)
                require(
                    missing_error["code"] == "run_not_found"
                    and missing_error["retryable"] is False
                    and missing_error["tool_version"] == detected_version,
                    "unexpected gaori.error/v1 payload for missing run",
                )
                failed_decode = inspect_tools.decode_gaori_read_payload(
                    "runs show", missing_payload
                )
                require(
                    not failed_decode["ok"]
                    and failed_decode["mode"] == "error"
                    and failed_decode["error_code"] == "run_not_found",
                    "dual-read decoder did not fail closed on gaori.error/v1",
                )
            if "excerpt" in advertised_read_schemas:
                enveloped_excerpt, excerpt_env = run_read(
                    "excerpt",
                    "excerpt",
                    native_id,
                    "F003",
                    require_envelope=True,
                )
                require(
                    excerpt_env is not None
                    and isinstance(
                        (excerpt_env.get("source") or {}).get("revision"), str
                    )
                    and enveloped_excerpt.get("native_id") == native_id
                    and enveloped_excerpt.get("failure_id") == "F003"
                    and enveloped_excerpt.get("digest_status") == "verified",
                    "run-addressed excerpt I4 envelope contract mismatch",
                )
                require_excerpt(enveloped_excerpt["content"].encode(), blocks[2])
            record("i4-observation-envelope-and-error-contract")

        # v0.2.1 correlation context_refs, bounded run_ref, --attempt-id, pagination,
        # scoped --run-id excerpt namespacing, and clean --scope contracts.
        source.write_bytes(raw)
        explicit_ref = "aq:aquarium:task:TASK-355"
        ambient_ref = "aq:podway:session:compat-1"
        ctx_result = run(
            "run",
            "unit",
            "--context-ref",
            explicit_ref,
            code=7,
            extra_env={"AQUARIUM_CONTEXT": json.dumps({"v": 1, "refs": [ambient_ref]})},
        )
        ctx_summary, ctx_status, _ = artifacts(ctx_result, raw)
        expected_refs = [explicit_ref, ambient_ref]
        require(
            ctx_status.get("context_refs") == expected_refs,
            f"status context_refs mismatch: {ctx_status.get('context_refs')!r}",
        )
        ctx_attempt_id = ctx_status["attempt_id"]
        ctx_listed, _ = run_read(
            "runs list",
            "runs",
            "list",
            "--context-ref",
            explicit_ref,
            require_envelope=True,
        )
        ctx_rows = ctx_listed.get("runs") or []
        require(
            len(ctx_rows) == 1
            and ctx_rows[0].get("context_refs") == expected_refs
            and ctx_rows[0].get("run_ref")
            == f"aq:gaori:run:{ctx_rows[0]['native_id']}",
            f"runs list --context-ref mismatch: {ctx_rows!r}",
        )
        ctx_native_id = ctx_rows[0]["native_id"]
        ctx_shown, _ = run_read(
            "runs show",
            "runs",
            "show",
            "--attempt-id",
            ctx_attempt_id,
            ctx_native_id,
            require_envelope=True,
        )
        require(
            ctx_shown.get("context_refs") == expected_refs
            and ctx_shown.get("run_ref") == f"aq:gaori:run:{ctx_native_id}"
            and ctx_shown.get("attempt_id") == ctx_attempt_id,
            "runs show --attempt-id or context_refs/run_ref mismatch",
        )
        bound_excerpt, _ = run_read(
            "excerpt",
            "excerpt",
            "--attempt-id",
            ctx_attempt_id,
            ctx_native_id,
            "F003",
            require_envelope=True,
        )
        f003 = next(row for row in ctx_summary["failures"] if row["id"] == "F003")
        require(
            bound_excerpt.get("digest_status") == "verified"
            and bound_excerpt.get("excerpt_sha256") == f003["excerpt_sha256"],
            "excerpt --attempt-id digest mismatch",
        )
        mismatch_error = decode_error_payload(
            run(
                "excerpt",
                "--attempt-id",
                "00000000-0000-0000-0000-000000000000",
                ctx_native_id,
                "F003",
                code=3,
            )
        )
        require(
            mismatch_error["code"] == "attempt_mismatch"
            and mismatch_error["retryable"] is False,
            f"unexpected attempt_mismatch error: {mismatch_error!r}",
        )
        limit_zero_error = decode_error_payload(
            run("runs", "list", "--limit", "0", code=2)
        )
        require(
            limit_zero_error["code"] == "invalid_arguments"
            and limit_zero_error["retryable"] is False,
            f"unexpected --limit 0 error: {limit_zero_error!r}",
        )
        page1, page1_env = run_read(
            "runs list", "runs", "list", "--limit", "1", require_envelope=True
        )
        cursor = ((page1_env or {}).get("page") or {}).get("next_cursor")
        require(
            len(page1.get("runs") or []) == 1
            and isinstance(cursor, str)
            and bool(cursor),
            "runs list --limit 1 did not return next_cursor",
        )
        page2, _ = run_read(
            "runs list",
            "runs",
            "list",
            "--limit",
            "1",
            "--cursor",
            cursor,
            require_envelope=True,
        )
        require(
            len(page2.get("runs") or []) == 1
            and page2["runs"][0]["native_id"] != page1["runs"][0]["native_id"],
            "runs list --cursor did not advance",
        )
        scoped_result = run("--run-id", "compat-scope-1", "run", "unit", code=7)
        scoped_summary, _, scoped_summary_path = artifacts(scoped_result, raw)
        scoped_f001 = next(
            row for row in scoped_summary["failures"] if row["id"] == "F001"
        )
        require(
            scoped_f001.get("excerpt") == "excerpts/unit-F001.log"
            and (scoped_summary_path.parent / scoped_f001["excerpt"]).is_file(),
            f"scoped excerpt not namespaced: {scoped_f001.get('excerpt')!r}",
        )
        scoped_listed, _ = run_read(
            "runs list",
            "runs",
            "list",
            "--scope",
            "scoped",
            "--run-id",
            "compat-scope-1",
            require_envelope=True,
        )
        require(
            len(scoped_listed.get("runs") or []) == 1
            and scoped_listed["runs"][0].get("run_id") == "compat-scope-1",
            "runs list --scope scoped did not return compat-scope-1",
        )
        clean_dry = run(
            "clean",
            "--scope",
            "scoped",
            "--run-id",
            "compat-scope-1",
            "--all",
            "--dry-run",
        )
        expected_clean_keys = {
            "dry_run",
            "selected_runs",
            "selected_bytes",
            "removed_runs",
            "removed_bytes",
            "skipped_runs",
        }
        require(
            isinstance(clean_dry, dict)
            and set(clean_dry) == expected_clean_keys
            and clean_dry.get("dry_run") is True
            and type(clean_dry.get("selected_runs")) is int
            and clean_dry["selected_runs"] >= 1
            and type(clean_dry.get("selected_bytes")) is int
            and clean_dry["selected_bytes"] >= 0
            and type(clean_dry.get("removed_runs")) is int
            and clean_dry["removed_runs"] == 0
            and type(clean_dry.get("removed_bytes")) is int
            and clean_dry["removed_bytes"] == 0
            and type(clean_dry.get("skipped_runs")) is int
            and clean_dry["skipped_runs"] >= 0,
            f"clean --scope --dry-run CleanupResult mismatch: {clean_dry!r}",
        )
        run("clean", "--scope", "scoped", "--older-than", "1d", "--dry-run", code=2)
        record("v021-context-refs-attempt-paging-scoped-and-clean")

        source.write_bytes(raw)
        proposal = run(
            "rules",
            "propose",
            "--parser",
            "generic",
            "--tag",
            "unit",
            "--raw-log",
            "input.log",
            "--span",
            "1:2",
        )
        rule = yaml.safe_load((repo / proposal["path"]).read_text())
        rule_id = rule["id"]
        rule["match"]["start"]["regex"] = "^TypeError:"
        rule_file = repo / "overmatch-rule.json"
        rule_file.write_text(json.dumps(rule))
        run("rules", "create", "--file", str(rule_file))
        matched = run(
            "rules",
            "test",
            "--rule",
            rule_id,
            "--log",
            "input.log",
            "--expect-span",
            "1:2",
            code=4,
        )
        require(
            matched["failure_count"] == 3 and not matched["passed"],
            "rule test missed late overmatches",
        )
        proposals = sorted((repo / ".gaori/rule-proposals").rglob("*"))
        source.write_bytes(b"x" * (256 * 1024 + 1) + b"\n")
        run(
            "rules",
            "propose",
            "--parser",
            "generic",
            "--tag",
            "unit",
            "--raw-log",
            "input.log",
            "--span",
            "1:1",
            code=2,
        )
        require(
            proposals == sorted((repo / ".gaori/rule-proposals").rglob("*")),
            "oversized selection wrote a proposal",
        )
        record("large-rule-source-overmatch-and-selection-limit")
        record("enclosing-git-repository-isolation")
        print(
            json.dumps(
                {
                    "version": detected_version,
                    "binary_sha256": binary_digest,
                    "passed": passed,
                }
            )
        )


def main() -> int:
    value = os.environ.get("GAORI_BIN", "")
    binary = Path(value)
    if (
        not value
        or not binary.is_absolute()
        or binary.resolve() != binary
        or not binary.is_file()
        or not os.access(binary, os.X_OK)
    ):
        print(
            "GAORI_BIN must be an absolute physical path to a regular executable",
            file=sys.stderr,
        )
        return 1
    try:
        verify(binary)
    except (
        OSError,
        ValueError,
        KeyError,
        RuntimeError,
        subprocess.TimeoutExpired,
        subprocess.CalledProcessError,
    ) as error:
        print(f"Gaori compatibility failed: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
