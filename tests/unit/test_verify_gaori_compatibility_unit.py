"""Regression checks for Gaori evidence-consumer assertions."""

from __future__ import annotations

import importlib.util
import json
import subprocess
import sys
from pathlib import Path

import pytest

pytestmark = pytest.mark.legacy_v01_adaptive

SPEC = importlib.util.spec_from_file_location(
    "gaori_compatibility", Path(__file__).parents[1] / "verify_gaori_compatibility.py"
)
assert SPEC and SPEC.loader
compatibility = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(compatibility)


def test_signature_hashes_preserve_duplicate_records():
    records = [{"signature": "same"}, {"signature": "other"}, {"signature": "same"}]
    expected = sorted(
        [
            compatibility.digest(b"same"),
            compatibility.digest(b"other"),
            compatibility.digest(b"same"),
        ]
    )
    assert compatibility.signature_hashes(records) == expected


@pytest.mark.parametrize(
    "excerpt",
    [
        b"TypeError: another failure\n",
        b"TypeError: late\n",
        b"TypeError: late token=secret\n",
        b"TypeError: late token=<redacted>\ncontext token=secret\n",
    ],
)
def test_excerpt_rejects_wrong_missing_or_unredacted_content(excerpt):
    with pytest.raises(RuntimeError):
        compatibility.require_excerpt(
            excerpt, b"TypeError: late token=secret\nsrc/late.ts:3:4\n"
        )


def test_excerpt_accepts_corresponding_redacted_header():
    compatibility.require_excerpt(
        b"context\nTypeError: late token=<redacted>\nsrc/late.ts:3:4\n",
        b"TypeError: late token=secret\nsrc/late.ts:3:4\n",
    )


def test_fixture_git_setup_failure_is_reported(monkeypatch, capsys):
    monkeypatch.setenv("GAORI_BIN", str(Path(sys.executable).resolve()))

    called = []

    def fail_setup(binary):
        called.append(binary)
        raise subprocess.CalledProcessError(1, ["git", "init"])

    monkeypatch.setattr(compatibility, "verify", fail_setup)
    assert compatibility.main() == 1
    assert called == [Path(sys.executable).resolve()]
    assert capsys.readouterr().err


ALL_ENVELOPE_CASES = [
    (
        "config check",
        "gaori.config-check/v1",
        {
            "schema": "gaori.config-check/v1",
            "tool_version": "v0.2.0",
            "source": {"revision": "sha256:cfg01"},
            "data": {"schema_version": 2, "commands": [{"id": "unit"}]},
        },
        {"schema_version": 2, "commands": [{"id": "unit"}]},
        "sha256:cfg01",
        None,
    ),
    (
        "excerpt",
        "gaori.excerpt/v1",
        {
            "schema": "gaori.excerpt/v1",
            "tool_version": "v0.1.21",
            "source": {"revision": "sha256:exc01"},
            "data": {
                "native_id": "20261207T075914",
                "failure_id": "F001",
                "digest_status": "verified",
                "content": "TypeError: boom\n",
            },
        },
        {
            "native_id": "20261207T075914",
            "failure_id": "F001",
            "digest_status": "verified",
            "content": "TypeError: boom\n",
        },
        "sha256:exc01",
        None,
    ),
    (
        "parsers catalog",
        "gaori.parsers-catalog/v1",
        {
            "schema": "gaori.parsers-catalog/v1",
            "tool_version": "v0.2.0",
            "data": {
                "schema_version": "gaori-parser-catalog.v1",
                "parsers": [{"label": "generic", "tier": "supported"}],
            },
        },
        {
            "schema_version": "gaori-parser-catalog.v1",
            "parsers": [{"label": "generic", "tier": "supported"}],
        },
        None,
        None,
    ),
    (
        "parsers detect",
        "gaori.parsers-detect/v1",
        {
            "schema": "gaori.parsers-detect/v1",
            "tool_version": "v0.2.0",
            "source": {"revision": "sha256:det01"},
            "data": {"scanned_bytes": 128, "total_bytes": 128, "truncated": False},
        },
        {"scanned_bytes": 128, "total_bytes": 128, "truncated": False},
        "sha256:det01",
        None,
    ),
    (
        "parsers list",
        "gaori.parsers-list/v1",
        {
            "schema": "gaori.parsers-list/v1",
            "tool_version": "v0.2.0",
            "data": {"parsers": ["generic", "pytest"]},
        },
        {"parsers": ["generic", "pytest"]},
        None,
        None,
    ),
    (
        "runs estimate",
        "gaori.runs-estimate/v1",
        {
            "schema": "gaori.runs-estimate/v1",
            "tool_version": "v0.2.0",
            "source": {"revision": "sha256:est01"},
            "data": {
                "schema": "gaori-command-estimate.v1",
                "command_id": "unit",
                "elapsed_ms": 500,
            },
        },
        {
            "schema": "gaori-command-estimate.v1",
            "command_id": "unit",
            "elapsed_ms": 500,
        },
        "sha256:est01",
        None,
    ),
    (
        "runs list",
        "gaori.runs-list/v1",
        {
            "schema": "gaori.runs-list/v1",
            "tool_version": "v0.2.0",
            "source": {"revision": "sha256:lst01"},
            "page": {"next_cursor": "opaque-cursor-1"},
            "data": {
                "runs": [{"run_dir": ".gaori/runs/standalone/1"}],
                "skipped_runs": 0,
            },
        },
        {"runs": [{"run_dir": ".gaori/runs/standalone/1"}], "skipped_runs": 0},
        "sha256:lst01",
        "opaque-cursor-1",
    ),
    (
        "runs show",
        "gaori.runs-show/v1",
        {
            "schema": "gaori.runs-show/v1",
            "tool_version": "v0.1.21",
            "source": {"revision": "sha256:shw01"},
            "data": {
                "native_id": "20261207T075914",
                "command_id": "unit",
                "status": "failed",
            },
        },
        {
            "native_id": "20261207T075914",
            "command_id": "unit",
            "status": "failed",
        },
        "sha256:shw01",
        None,
    ),
    (
        "runs stats",
        "gaori.runs-stats/v1",
        {
            "schema": "gaori.runs-stats/v1",
            "tool_version": "v0.2.0",
            "source": {"revision": "sha256:sts01"},
            "data": {
                "schema": "gaori-command-stats.v1",
                "command_id": "unit",
                "observed_terminal_count": 2,
                "skipped_runs": 0,
            },
        },
        {
            "schema": "gaori-command-stats.v1",
            "command_id": "unit",
            "observed_terminal_count": 2,
            "skipped_runs": 0,
        },
        "sha256:sts01",
        None,
    ),
]


def test_locked_read_schemas_cover_all_nine_commands():
    assert len(compatibility.GAORI_READ_SCHEMAS) == 9
    assert {case[0] for case in ALL_ENVELOPE_CASES} == set(
        compatibility.GAORI_READ_SCHEMAS
    )


@pytest.mark.parametrize(
    "command,schema,payload,expected_data,expected_revision,expected_cursor",
    ALL_ENVELOPE_CASES,
)
def test_dual_read_decodes_all_nine_locked_envelopes(
    command,
    schema,
    payload,
    expected_data,
    expected_revision,
    expected_cursor,
):
    data, envelope = compatibility.decode_read_payload(
        command, payload, require_envelope=True
    )
    assert data == expected_data
    assert envelope is not None
    assert envelope["schema"] == schema
    assert envelope["tool_version"] == payload["tool_version"]
    if expected_revision is not None:
        assert envelope["source"]["revision"] == expected_revision
    if expected_cursor is not None:
        assert envelope["page"]["next_cursor"] == expected_cursor
    if command == "config check":
        assert type(data["schema_version"]) is int
    if command == "parsers catalog":
        assert data["schema_version"] == "gaori-parser-catalog.v1"
    if command == "runs stats":
        assert data["schema"] == "gaori-command-stats.v1"
    if command == "runs estimate":
        assert data["schema"] == "gaori-command-estimate.v1"


@pytest.mark.parametrize(
    "command,payload",
    [
        ("config check", {"schema_version": 2, "commands": [{"id": "unit"}]}),
        ("excerpt", {"content": "TypeError\n", "failure_id": "F001"}),
        (
            "parsers catalog",
            {
                "schema_version": "gaori-parser-catalog.v1",
                "parsers": [{"label": "generic"}],
            },
        ),
        (
            "parsers detect",
            {"scanned_bytes": 10, "total_bytes": 10, "truncated": False},
        ),
        ("parsers list", {"parsers": ["generic"]}),
        (
            "runs estimate",
            {
                "schema": "gaori-command-estimate.v1",
                "command_id": "unit",
                "elapsed_ms": 500,
            },
        ),
        ("runs list", {"runs": [], "skipped_runs": 0}),
        (
            "runs stats",
            {
                "schema": "gaori-command-stats.v1",
                "command_id": "unit",
                "observed_terminal_count": 2,
                "skipped_runs": 0,
            },
        ),
    ],
)
def test_dual_read_keeps_released_flat_shapes_on_flat_path(command, payload):
    decoded = compatibility.inspect_tools.decode_gaori_read_payload(command, payload)
    assert decoded["ok"] is True
    assert decoded["mode"] == "flat"
    assert decoded["envelope"] is None
    assert decoded["data"] == payload
    data, envelope = compatibility.decode_read_payload(command, payload)
    assert data == payload
    assert envelope is None
    with pytest.raises(RuntimeError, match="expected envelope"):
        compatibility.decode_read_payload(command, payload, require_envelope=True)


@pytest.mark.parametrize(
    "code,retryable",
    [
        ("publish_in_progress", True),
        ("run_not_found", False),
        ("config_invalid", False),
        ("cursor_invalid", False),
    ],
)
def test_dual_read_fails_closed_on_gaori_error_envelope(code, retryable):
    payload = {
        "schema": "gaori.error/v1",
        "tool_version": "v0.2.0",
        "error": {"code": code, "retryable": retryable},
    }
    parsed = compatibility.decode_error_payload(payload)
    assert parsed == {
        "schema": "gaori.error/v1",
        "tool_version": "v0.2.0",
        "code": code,
        "retryable": retryable,
    }
    decoded = compatibility.inspect_tools.decode_gaori_read_payload(
        "runs show", payload
    )
    assert decoded["ok"] is False
    assert decoded["mode"] == "error"
    assert decoded["error"] == parsed
    assert decoded["error_code"] == code
    with pytest.raises(RuntimeError, match=code):
        compatibility.decode_read_payload("runs show", payload)


@pytest.mark.parametrize(
    "command,payload,expected_error_code",
    [
        (
            "config check",
            {
                "schema": "gaori.config-check/v2",
                "tool_version": "v0.3.0",
                "data": {"schema_version": 2},
            },
            "unsupported_schema",
        ),
        (
            "config check",
            {
                "schema": "gaori.runs-list/v1",
                "tool_version": "v0.2.0",
                "data": {"runs": []},
            },
            "wrong_command_schema",
        ),
        (
            "runs show",
            {
                "schema": "gaori.excerpt/v1",
                "tool_version": "v0.2.0",
                "data": {"content": "x"},
            },
            "wrong_command_schema",
        ),
        (
            "config check",
            {"schema": "gaori-command-stats.v1", "command_id": "unit"},
            "unsupported_schema",
        ),
        (
            "runs estimate",
            {"schema": "gaori-command-stats.v1", "command_id": "unit"},
            "unsupported_schema",
        ),
        (
            "config check",
            {"schema": "gaori.config-check/v1", "tool_version": "v0.2.0"},
            "invalid_envelope",
        ),
        (
            "config check",
            {
                "schema": "gaori.config-check/v1",
                "tool_version": "v0.2.0",
                "data": ["not-a-dict"],
            },
            "invalid_envelope",
        ),
        (
            "runs list",
            {
                "schema": "gaori.runs-list/v1",
                "tool_version": "v0.2.0",
                "page": {"next_cursor": 123},
                "data": {"runs": []},
            },
            "invalid_envelope",
        ),
        (
            "runs stats",
            {
                "schema": "gaori.runs-stats/v1",
                "tool_version": "v0.2.0",
                "data": {"schema": "gaori-command-stats.v2"},
            },
            "invalid_envelope",
        ),
        (
            "config check",
            {"schema": None, "schema_version": 2},
            "invalid_schema",
        ),
        (
            "config check",
            {"schema": "", "schema_version": 2},
            "invalid_schema",
        ),
        (
            "config check",
            ["not-an-object"],
            "invalid_payload",
        ),
        (
            "unknown command",
            {"schema_version": 2},
            "unknown_command",
        ),
        (
            "runs show",
            {
                "schema": "gaori.error/v1",
                "tool_version": "v0.2.0",
                "error": {"code": "BAD SECRET CODE", "retryable": False},
            },
            "invalid_error_envelope",
        ),
        (
            "runs show",
            {
                "schema": "gaori.error/v1",
                "tool_version": "v0.2.0",
                "error": {"code": "run_not_found", "retryable": 1},
            },
            "invalid_error_envelope",
        ),
        (
            "runs show",
            {
                "schema": "gaori.error/v1",
                "tool_version": "not-semver",
                "error": {"code": "run_not_found", "retryable": False},
            },
            "invalid_error_envelope",
        ),
        (
            "runs show",
            {
                "schema": "gaori.runs-show/v1",
                "tool_version": "v0.2.0",
                "source": {"revision": 123},
                "data": {"native_id": "20261207T000000"},
            },
            "invalid_envelope",
        ),
        (
            "runs show",
            {
                "schema": "gaori.runs-show/v1",
                "tool_version": "not-semver",
                "source": {"revision": "abc"},
                "data": {"native_id": "20261207T000000"},
            },
            "invalid_envelope",
        ),
    ],
)
def test_dual_read_fails_closed_on_unknown_wrong_or_malformed_schema(
    command, payload, expected_error_code
):
    decoded = compatibility.inspect_tools.decode_gaori_read_payload(command, payload)
    assert decoded["ok"] is False
    assert decoded["error_code"] == expected_error_code
    with pytest.raises(RuntimeError, match=expected_error_code):
        compatibility.decode_read_payload(command, payload)


@pytest.mark.parametrize(
    "payload,expected_version,expected_commands",
    [
        ({"name": "gaori", "version": "v0.1.20"}, "v0.1.20", set()),
        (
            {
                "name": "gaori",
                "version": "v0.1.21",
                "read_schemas": [
                    {"command": "runs show", "schema": "gaori.runs-show/v1"},
                    {"command": "excerpt", "schema": "gaori.excerpt/v1"},
                ],
                "errors": [
                    {"code": "run_not_found", "retryable": False},
                    {"code": "publish_in_progress", "retryable": True},
                ],
            },
            "v0.1.21",
            {"runs show", "excerpt"},
        ),
        (
            {
                "name": "gaori",
                "version": "v0.2.0",
                "read_schemas": [
                    {"command": command, "schema": schema}
                    for command, schema in compatibility.GAORI_READ_SCHEMAS.items()
                ],
                "errors": [{"code": "publish_in_progress", "retryable": True}],
            },
            "v0.2.0",
            set(compatibility.GAORI_READ_SCHEMAS),
        ),
        ({"name": "gaori", "version": "v0.2.9"}, "v0.2.9", set()),
    ],
)
def test_parse_version_handshake_accepts_supported_versions_and_additive_fields(
    payload, expected_version, expected_commands
):
    version, advertised, errors_table = compatibility.parse_version_handshake(payload)
    assert version == expected_version
    assert set(advertised) == expected_commands
    assert len(errors_table) == len(payload.get("errors", []))


@pytest.mark.parametrize(
    "payload",
    [
        {"name": "gaori", "version": "v0.1.19"},
        {"name": "gaori", "version": "v0.2.0-rc.1"},
        {"name": "gaori", "version": "v0.3.0"},
        {"name": "gaori", "version": "v1.0.0"},
        {"name": "other", "version": "v0.2.0"},
        {
            "name": "gaori",
            "version": "v0.2.0",
            "read_schemas": "not-a-list",
        },
        {
            "name": "gaori",
            "version": "v0.2.0",
            "read_schemas": [
                {"command": "unknown cmd", "schema": "gaori.config-check/v1"}
            ],
        },
        {
            "name": "gaori",
            "version": "v0.2.0",
            "read_schemas": [
                {"command": "config check", "schema": "gaori.config-check/v2"}
            ],
        },
        {
            "name": "gaori",
            "version": "v0.2.0",
            "errors": [],
        },
        {
            "name": "gaori",
            "version": "v0.2.0",
            "errors": [{"code": "", "retryable": False}],
        },
        {
            "name": "gaori",
            "version": "v0.2.0",
            "errors": [{"code": "INVALID CODE", "retryable": False}],
        },
        {
            "name": "gaori",
            "version": "v0.2.0",
            "errors": [{"code": "run_not_found", "retryable": 0}],
        },
        {
            "name": "gaori",
            "version": "v0.2.0",
            "errors": [{"code": "publish_in_progress", "retryable": False}],
        },
        {
            "name": "gaori",
            "version": "v0.2.0",
            "errors": [{"code": "run_not_found", "retryable": True}],
        },
    ],
)
def test_parse_version_handshake_rejects_unsupported_versions_or_contracts(payload):
    with pytest.raises(RuntimeError):
        compatibility.parse_version_handshake(payload)


def test_verify_exercises_synthetic_v020_full_envelope_cutover(tmp_path, capsys):
    fake_gaori = tmp_path / "gaori-v0.2.0"
    fake_gaori.write_text(
        f"""#!{sys.executable}
import hashlib, json, pathlib, re, sys

args = sys.argv[1:]
repo = pathlib.Path.cwd()
filtered = []
i = 0
while i < len(args):
    if args[i] == "--json":
        i += 1
    elif args[i] == "--repo":
        repo = pathlib.Path(args[i + 1])
        i += 2
    else:
        filtered.append(args[i])
        i += 1

def sha(data: bytes) -> str:
    return "sha256:" + hashlib.sha256(data).hexdigest()

def env(schema: str, data: dict, page: dict | None = None) -> dict:
    out = {{
        "schema": schema,
        "tool_version": "v0.2.0",
        "source": {{"revision": "rev-synth-020"}},
        "data": data,
    }}
    if page is not None:
        out["page"] = page
    return out

def write_run(run_name: str, command_id: str, raw: bytes, exit_code: int, is_summarize: bool = False) -> dict:
    run_dir = repo / ".gaori" / "runs" / run_name
    run_dir.mkdir(parents=True, exist_ok=True)
    raw_rel = f".gaori/runs/{{run_name}}/raw.log"
    (repo / raw_rel).write_bytes(raw)
    failures = []
    warnings = []
    pos = 0
    for idx, line in enumerate(raw.splitlines(keepends=True), 1):
        end = pos + len(line)
        if line.startswith(b"TypeError:"):
            block_end = end
            rest = raw[end:]
            nl = rest.find(b"\\n")
            if nl != -1:
                block_end = end + nl + 1
            block = raw[pos:block_end].replace(b"token=secret", b"token=<redacted>")
            fid = f"F{{len(failures) + 1:03d}}"
            ex_name = f"excerpt-{{fid}}.txt"
            (run_dir / ex_name).write_bytes(block)
            failures.append({{
                "id": fid,
                "signature": block.decode("utf-8", errors="replace"),
                "raw_span": {{"start_byte": pos, "end_byte": block_end, "start_line": idx}},
                "excerpt": ex_name,
            }})
        elif line.startswith(b"warning:"):
            warnings.append({{"signature": line.decode("utf-8", errors="replace")}})
        pos = end
    truncated = len(failures) > 50
    if truncated:
        failures = failures[:50]
    if not failures:
        status_val = "passed"
        ext_status = "no_match"
        eff_exit = 0
    else:
        status_val = "failed"
        ext_status = "degraded" if truncated else "ok"
        eff_exit = 1 if is_summarize else exit_code
    summary = {{
        "command_id": command_id,
        "status": status_val,
        "exit_code": eff_exit,
        "extractor_status": ext_status,
        "failure_count": len(failures),
        "failures_truncated": truncated,
        "failures": failures,
        "warning_count": len(warnings),
        "warnings": warnings,
        "raw_log": raw_rel,
        "raw_log_sha256": sha(raw),
    }}
    summary_rel = f".gaori/runs/{{run_name}}/summary.json"
    summary_bytes = json.dumps(summary).encode()
    (repo / summary_rel).write_bytes(summary_bytes)
    status = {{
        "summary_sha256": sha(summary_bytes),
        "failure_signatures": sorted(sha(f["signature"].encode()) for f in failures),
        "warning_signatures": sorted(sha(w["signature"].encode()) for w in warnings),
    }}
    status_rel = f".gaori/runs/{{run_name}}/status.json"
    (repo / status_rel).write_bytes(json.dumps(status).encode())
    return {{"summary_json": summary_rel, "status_json": status_rel, "run_dir": f".gaori/runs/{{run_name}}"}}

cmd = filtered[0] if filtered else ""
if cmd == "version":
    print(json.dumps({{
        "name": "gaori",
        "version": "v0.2.0",
        "read_schemas": [
            {{"command": c, "schema": s}}
            for c, s in {compatibility.GAORI_READ_SCHEMAS!r}.items()
        ],
        "errors": [
            {{"code": "run_not_found", "retryable": False}},
            {{"code": "publish_in_progress", "retryable": True}},
        ],
    }}))
    raise SystemExit(0)
if filtered[:2] == ["config", "check"]:
    data = {{"schema_version": 2, "commands": ["unit"], "rules": {{"active": 0}}}}
    if "--sample" in filtered:
        sample_path = repo / filtered[filtered.index("--sample") + 1]
        raw = sample_path.read_bytes()
        data["redaction_sample"] = {{
            "sample_bytes": len(raw),
            "total_matches": raw.count(b"token=secret"),
        }}
    print(json.dumps(env("gaori.config-check/v1", data)))
    raise SystemExit(0)
if filtered[:2] == ["parsers", "list"]:
    print(json.dumps(env("gaori.parsers-list/v1", {{"parsers": ["generic", "pytest"]}})))
    raise SystemExit(0)
if filtered[:2] == ["parsers", "catalog"]:
    print(json.dumps(env("gaori.parsers-catalog/v1", {{
        "schema_version": "gaori-parser-catalog.v1",
        "parsers": [{{"label": "generic"}}],
    }})))
    raise SystemExit(0)
if filtered[:2] == ["parsers", "detect"]:
    raw = (repo / filtered[2]).read_bytes()
    print(json.dumps(env("gaori.parsers-detect/v1", {{
        "scanned_bytes": len(raw),
        "total_bytes": len(raw),
        "truncated": False,
        "candidates": [{{"parser": "generic"}}],
    }})))
    raise SystemExit(0)
if cmd in ("run", "summarize"):
    runs_dir = repo / ".gaori" / "runs"
    existing = sorted(runs_dir.iterdir()) if runs_dir.exists() else []
    run_name = f"20261207T0000{{len(existing) + 1:02d}}"
    raw = (repo / "input.log").read_bytes()
    if cmd == "summarize":
        out = write_run(run_name, "summarize", raw, 0, is_summarize=True)
        print(json.dumps(out))
        raise SystemExit(0)
    cmd_id = filtered[1] if len(filtered) > 1 and not filtered[1].startswith("-") else "ad-hoc"
    out = write_run(run_name, cmd_id, raw, 7)
    print(json.dumps(out))
    raise SystemExit(7)
if filtered[:2] == ["runs", "stats"]:
    print(json.dumps(env("gaori.runs-stats/v1", {{
        "schema": "gaori-command-stats.v1",
        "observed_terminal_count": 2,
        "skipped_runs": 0,
    }})))
    raise SystemExit(0)
if filtered[:2] == ["runs", "estimate"]:
    print(json.dumps(env("gaori.runs-estimate/v1", {{
        "schema": "gaori-command-estimate.v1",
        "command_id": filtered[2],
    }})))
    raise SystemExit(0)
if filtered[:2] == ["runs", "list"]:
    runs = []
    for d in sorted((repo / ".gaori" / "runs").iterdir()):
        summary = json.loads((d / "summary.json").read_text())
        if summary["command_id"] == "unit":
            runs.append({{
                "native_id": d.name,
                "run_dir": f".gaori/runs/{{d.name}}",
                "summary_json": f".gaori/runs/{{d.name}}/summary.json",
            }})
    print(json.dumps(env("gaori.runs-list/v1", {{"skipped_runs": 0, "runs": runs}}, page={{"next_cursor": None}})))
    raise SystemExit(0)
if filtered[:2] == ["runs", "show"]:
    nid = filtered[2]
    summary_path = repo / ".gaori" / "runs" / nid / "summary.json"
    if not summary_path.exists():
        print(json.dumps({{
            "schema": "gaori.error/v1",
            "tool_version": "v0.2.0",
            "error": {{"code": "run_not_found", "retryable": False}},
        }}))
        raise SystemExit(3)
    s = json.loads(summary_path.read_text())
    print(json.dumps(env("gaori.runs-show/v1", {{
        "native_id": nid,
        "command_id": s["command_id"],
        "status": s["status"],
        "failure_count": s["failure_count"],
    }})))
    raise SystemExit(0)
if cmd == "excerpt":
    if "--summary" in filtered:
        srel = filtered[filtered.index("--summary") + 1]
        fid = filtered[-1]
        run_dir = (repo / srel).parent
        content = (run_dir / f"excerpt-{{fid}}.txt").read_text()
        print(json.dumps(env("gaori.excerpt/v1", {{"failure_id": fid, "content": content}})))
        raise SystemExit(0)
    nid, fid = filtered[1], filtered[2]
    content = (repo / ".gaori" / "runs" / nid / f"excerpt-{{fid}}.txt").read_text()
    print(json.dumps(env("gaori.excerpt/v1", {{
        "native_id": nid,
        "failure_id": fid,
        "digest_status": "verified",
        "content": content,
    }})))
    raise SystemExit(0)
if filtered[:2] == ["rules", "propose"]:
    if "--raw-log" in filtered:
        raw = (repo / filtered[filtered.index("--raw-log") + 1]).read_bytes()
        if raw.splitlines() and len(raw.splitlines()[0]) > 256 * 1024:
            raise SystemExit(2)
    prop_dir = repo / ".gaori" / "rule-proposals"
    prop_dir.mkdir(parents=True, exist_ok=True)
    p = prop_dir / "proposal-1.yaml"
    p.write_text("id: synth-rule\\nmatch:\\n  start:\\n    regex: '^TypeError:'\\n")
    print(json.dumps({{"path": ".gaori/rule-proposals/proposal-1.yaml"}}))
    raise SystemExit(0)
if filtered[:2] == ["rules", "create"]:
    print(json.dumps({{"created": True}}))
    raise SystemExit(0)
if filtered[:2] == ["rules", "test"]:
    print(json.dumps({{"failure_count": 3, "passed": False}}))
    raise SystemExit(4)
raise SystemExit(2)
""",
        encoding="utf-8",
    )
    fake_gaori.chmod(0o755)
    compatibility.verify(fake_gaori.resolve())
    lines = [line for line in capsys.readouterr().out.splitlines() if line.strip()]
    summary = json.loads(lines[-1])
    assert summary["version"] == "v0.2.0"
    assert "i4-observation-envelope-and-error-contract" in summary["passed"]
    assert len(summary["passed"]) == 10
