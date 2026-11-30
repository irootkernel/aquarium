"""Successor wire contracts and the native paired interface."""

import copy
import json
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "plugins/aquarium/shared"))

from adaptive_admission import (
    SUCCESSOR_AUTHORING,
    NativeClient,
    check_content_page,
    check_pair_interface,
    known_source,
    read_pair_package,
    source_records,
)
from adaptive_bundles import BundleError, sha256
from adaptive_definitions import BASE_V3, GROUP_V1, canonical_json, native_document

FIXTURES = ROOT / "tests/fixtures/adaptive/v3"
WORKSPACE = "00000000-0000-4000-8000-000000000001"
SESSION = "00000000-0000-4000-8000-000000000002"
EXECUTION = "00000000-0000-4000-8000-000000000003"
DIGEST = "sha256:" + "1" * 64
TOKEN = DIGEST + ":0000000000000002"


def package(name="aquarium-task-v3"):
    record = next(
        row for _, row in source_records(generation=3) if row["base"]["id"] == name
    )
    return read_pair_package(record)


def documents(name="aquarium-task-v3"):
    source, group_source, binding = package(name)
    return (
        native_document(source, BASE_V3),
        native_document(group_source, GROUP_V1),
        copy.deepcopy(binding),
    )


def interfaces():
    return (
        native_document((FIXTURES / "interface-base.yaml").read_bytes(), BASE_V3),
        native_document((FIXTURES / "interface-group.yaml").read_bytes(), GROUP_V1),
    )


@pytest.mark.parametrize(
    "mutation", ["pass", "order", "constraint", "operation", "missing", "help"]
)
def test_native_interface_projection(mutation):
    base, group = interfaces()
    items = group["node_definitions"]["finish"]["items"]
    if mutation == "order":
        items[1:] = reversed(items[1:])
    elif mutation == "constraint":
        group["plan_inputs"][0]["max_length"] += 1
    elif mutation == "operation":
        items[2]["operation_digest"] = "sha256:" + "2" * 64
    elif mutation == "missing":
        items.pop()
    elif mutation == "help":
        items[1]["help"] = "This changes the contractual explanation."
    if mutation == "pass":
        check_pair_interface(base, group)
    else:
        with pytest.raises(BundleError, match="contract differs"):
            check_pair_interface(base, group)


def test_anchor_accepts_explicit_native_skip_default():
    base, group = interfaces()
    anchor = base["graph"]["nodes"][0]
    assert anchor["id"] == base["execution_group"]["anchor"]
    check_pair_interface(base, group)
    anchor["skip"] = {"allowed": False}
    check_pair_interface(base, group)


def test_current_client_does_not_launch_native_legacy_result_requests(
    tmp_path, monkeypatch
):
    def forbidden(*args, **kwargs):
        pytest.fail("Legacy native request started a subprocess")

    monkeypatch.setattr(subprocess, "Popen", forbidden)
    client = NativeClient(tmp_path, "not-called")
    for schema in (
        "podway.observation-result/v5",
        "podway.observation-result/v6",
        "podway.session-start-result/v4",
    ):
        with pytest.raises(BundleError, match="Legacy native session contracts"):
            client.read(["observe"], "session.observe", {schema})


def test_known_pair_cannot_borrow_binding_from_one_member():
    a, b, _ = package()
    assert (
        known_source(a, group_source=b, generation=3)[0]["base"]["id"]
        == "aquarium-task-v3"
    )
    with pytest.raises(BundleError, match="exact pair"):
        known_source(a, group_source=b + b"\n", generation=3)


def author_response(verb, file, document):
    raw = canonical_json(document)
    fields = {
        "schema": SUCCESSOR_AUTHORING,
        "operation": "procedure." + verb,
        "file": file,
        "document_schema": document["schema"],
        "digest": sha256(raw),
    }
    if verb == "show":
        return fields | {"canonical_json": raw.decode()}
    fields |= {
        "diagnostics": [],
        "diagnostics_total": 0,
        "diagnostics_truncated": False,
    }
    if verb == "check":
        return fields | {"valid": True}
    fields |= {
        "admissible": True,
        "checks": {"validate": True, "vet": True, "lint": True},
        "document_id": document["id"],
        "document_version": document["version"],
        "graph": "{}",
    }
    if document["schema"] == BASE_V3:
        fields["start_argv"] = [
            "podway",
            "start",
            "--procedure",
            file,
            "--expect-procedure-digest",
            fields["digest"],
            "--task",
            "<task>",
        ]
    return fields


def test_preview_pair_checks_identity_before_six_single_file_native_calls(
    tmp_path, monkeypatch
):
    base, group = interfaces()
    names = {"procedure.yaml": base, "group.yaml": group}
    for name, doc in names.items():
        (tmp_path / name).write_bytes(canonical_json(doc))
    calls = []

    def run(args, **options):
        assert options["cwd"] == tmp_path
        if args[-2:] == ["version", "--identity"]:
            calls.append(("version", "identity"))
            return subprocess.CompletedProcess(
                args,
                0,
                stdout=json.dumps(
                    {
                        "schema": "podway.output/v4",
                        "command": "version",
                        "result": {
                            "schema": "podway.version-result/v2",
                            "product": "podway",
                            "version": "v0.2.19",
                            "target": "aarch64-apple-darwin",
                            "contract_manifest_schema": "podway.contract-manifest/v2",
                            "build_identity": DIGEST,
                            "contract_manifest_digest": DIGEST,
                        },
                    }
                ),
            )
        assert args[1:5] == ["--contract-generation", "2", "--json", "procedure"]
        assert "--group" not in args and len(set(args) & names.keys()) == 1
        verb, name = args[5], args[-1]
        calls.append((verb, name))
        if verb == "check":
            assert "--warnings-as-errors" in args
        response = author_response(verb, name, names[name])
        return subprocess.CompletedProcess(
            args,
            0,
            stdout=json.dumps(
                {
                    "schema": "podway.output/v4",
                    "command": "procedure." + verb,
                    "result": response,
                }
            ),
        )

    monkeypatch.setattr("adaptive_admission.subprocess.run", run)
    client = NativeClient(tmp_path, "podway", generation=3)
    result = client.preview_pair("procedure.yaml", "group.yaml")
    assert result["base"]["preview"]["admissible"] is True
    assert result["group_key"][0] == group["id"]
    assert calls == [("version", "identity")] + [
        (verb, name) for name in names for verb in ("check", "preview", "show")
    ]


@pytest.mark.parametrize(
    "mutation", ["operation", "check", "file", "show", "start", "exit", "source"]
)
def test_preview_refuses_malformed_native_authority(tmp_path, monkeypatch, mutation):
    base, _ = interfaces()
    path = tmp_path / "procedure.yaml"
    path.write_bytes(canonical_json(base))

    def run(args, **options):
        verb, name = args[5], args[-1]
        record = author_response(verb, name, base)
        exit_status = 0
        if mutation == "operation" and verb == "check":
            record["operation"] = "procedure.vet"
        if mutation == "check" and verb == "check":
            record["diagnostics_truncated"] = True
        if mutation == "file" and verb == "preview":
            record["file"] = "other.yaml"
        if mutation == "show" and verb == "show":
            record["canonical_json"] += " "
        if mutation == "start" and verb == "preview":
            record["start_argv"][-2] = "--group"
        if mutation == "exit" and verb == "preview":
            exit_status = 2
        if mutation == "source" and verb == "show":
            path.write_bytes(b"changed")
        return subprocess.CompletedProcess(
            args,
            exit_status,
            stdout=json.dumps(
                {
                    "schema": "podway.output/v4",
                    "command": "procedure." + verb,
                    "result": record,
                }
            ),
        )

    monkeypatch.setattr("adaptive_admission.subprocess.run", run)
    with pytest.raises(BundleError):
        NativeClient(tmp_path, "podway", generation=3).preview_member(path)


def observation(schema="v8"):
    return {
        "schema": "podway.observation-result/" + schema,
        "workspace": WORKSPACE,
        "workspace_sequence": 1,
        "lifecycle": "prepared",
        "base": {"id": "base", "version": "1", "digest": DIGEST},
        "cursor": {"session": SESSION, "session_revision": 0, "attempt": None},
        "decision_entry": None,
        "next_decision_entry": None,
    }


def attempt(node):
    return {
        "session": SESSION,
        "attempt": EXECUTION,
        "scope": {"kind": "base"},
        "node": node,
        "base_digest": DIGEST,
    }


def page():
    return {
        "workspace": WORKSPACE,
        "session": SESSION,
        "session_revision": 8,
        "session_location": "current",
        "truncated": False,
        "next_page_token": None,
        "rows": [],
        "total": 0,
    }


def evidence(data="한글", offset=0, next_token=TOKEN):
    record = page() | {
        "schema": "podway.scoped-evidence-read-result/v1",
        "detail": {
            "consumer": attempt("decide"),
            "source_attempt": attempt("review"),
            "source": {"scope": "local", "node": "review"},
            "item": "notes",
            "item_revision": 1,
            "item_type": "text",
            "value_digest": DIGEST,
        },
        "data": data,
        "offset": offset,
        "size": len(data),
        "total": 3,
        "unit": "unicode_scalar",
        "truncated": next_token is not None,
        "next_page_token": next_token,
    }
    return record


@pytest.mark.parametrize(
    "deviation", ["none", "workspace", "session", "consumer", "bytes", "gap", "digest"]
)
def test_evidence_korean_continuation_uses_scalar_offsets_and_fences(
    tmp_path, monkeypatch, deviation
):
    first = evidence()
    second = evidence("값", 2, None)
    if deviation == "workspace":
        second["workspace"] = EXECUTION
    if deviation == "session":
        second["session"] = EXECUTION
    if deviation == "consumer":
        second["detail"]["consumer"] = attempt("replacement")
    if deviation == "bytes":
        first["size"] = len(first["data"].encode())
    if deviation == "gap":
        second.update(offset=1, size=2, data="한값")
    if deviation == "digest":
        second["detail"]["value_digest"] = "sha256:" + "2" * 64
    responses = iter((first, second))
    client = NativeClient(tmp_path, "podway", generation=3)

    def read(args, command, schemas):
        assert command == "evidence.read"
        assert args[-4:] == [
            "--if-workspace-uuid",
            WORKSPACE,
            "--if-session-id",
            SESSION,
        ]
        return next(responses)

    monkeypatch.setattr(client, "read", read)
    args = {
        "expected_consumer": attempt("decide"),
        "if_workspace_uuid": WORKSPACE,
        "if_session_id": SESSION,
        "expected_session_revision": 8,
    }
    if deviation == "bytes":
        with pytest.raises(BundleError):
            client.evidence_read("review", "notes", **args)
    else:
        original = client.evidence_read("review", "notes", **args)
        if deviation == "none":
            latest = client.evidence_read(
                "review", "notes", previous=original, page_token=TOKEN, **args
            )
            assert original["data"] + latest["data"] == "한글값"
        else:
            with pytest.raises(BundleError):
                client.evidence_read(
                    "review", "notes", previous=original, page_token=TOKEN, **args
                )


@pytest.mark.parametrize(
    ("unit", "value", "count"),
    [
        ("unicode_scalar", "한글", 2),
        ("list_entry", ["한", "글"], 2),
        ("value", {"kind": "confirm"}, 1),
    ],
)
def test_content_units_count_values(unit, value, count):
    check_content_page(
        {
            "unit": unit,
            "data": value,
            "detail": {"item_type": "confirm"},
            "offset": 0,
            "size": count,
            "total": count,
            "truncated": False,
        }
    )


@pytest.mark.parametrize(
    ("item_type", "data", "history", "recorded", "valid"),
    [
        ("confirm", 1, False, None, False),
        ("confirm", {"unexpected": True}, False, None, False),
        ("confirm", {"kind": "confirm", "value": True}, False, None, False),
        ("confirm", {"kind": "integer", "value": 1}, False, None, False),
        ("integer", {"kind": "integer", "value": True}, False, None, False),
        ("integer", {"kind": "integer", "value": -(2**63)}, True, True, True),
        ("integer", {"kind": "integer", "value": 2**63}, True, True, False),
        ("confirm", None, False, None, False),
        ("confirm", None, True, True, False),
        ("confirm", None, True, False, True),
        ("confirm", {"kind": "confirm"}, True, False, False),
        ("confirm", {"kind": "confirm"}, True, True, True),
    ],
)
def test_value_pages_bind_scalar_shape_to_item_type(
    item_type, data, history, recorded, valid
):
    count = int(data is not None)
    page = {
        "schema": "podway.successor-history-item-result/v1"
        if history
        else "podway.scoped-evidence-read-result/v1",
        "unit": "value",
        "offset": 0,
        "size": count,
        "total": count,
        "truncated": False,
        "data": data,
        "detail": {"item_type": item_type, "recorded": recorded},
    }
    if valid:
        check_content_page(page)
    else:
        with pytest.raises(BundleError, match="Invalid scalar"):
            check_content_page(page)


@pytest.mark.parametrize("bad", ["missing-data", "missing-type", "bad-type"])
def test_unrecorded_history_requires_explicit_null_and_known_item_type(bad):
    page = {
        "schema": "podway.successor-history-item-result/v1",
        "unit": "value",
        "offset": 0,
        "size": 0,
        "total": 0,
        "truncated": False,
        "data": None,
        "detail": {"item_type": "text", "recorded": False},
    }
    check_content_page(page)
    if bad == "missing-data":
        page.pop("data")
    elif bad == "missing-type":
        page["detail"].pop("item_type")
    else:
        page["detail"]["item_type"] = "unknown"
    with pytest.raises(BundleError, match="Invalid scalar"):
        check_content_page(page)


@pytest.mark.parametrize(
    ("name", "positionals", "addon"),
    [
        ("group_list", (SESSION,), {}),
        (
            "group_show",
            (SESSION, EXECUTION),
            {"group": {"summary": {"execution": EXECUTION}}},
        ),
        (
            "group_prior_work",
            (SESSION, EXECUTION, DIGEST),
            {"group": {"execution": EXECUTION, "definition_digest": DIGEST}},
        ),
        ("history_attempts", (SESSION, DIGEST), {}),
        (
            "history_dag",
            (SESSION, DIGEST),
            {
                "detail": {"definition_digest": DIGEST, "scope": {"kind": "base"}},
                "unit": "unicode_scalar",
                "offset": 0,
                "size": 2,
                "total": 2,
                "data": "{}",
            },
        ),
        (
            "history_blockers",
            (SESSION, attempt("review")),
            {"attempt": attempt("review")},
        ),
        (
            "history_item",
            (SESSION, attempt("review"), "notes"),
            {
                "detail": {
                    "item": "notes",
                    "item_type": "integer",
                    "recorded": True,
                    "source_attempt": {"attempt": attempt("review")},
                },
                "unit": "value",
                "offset": 0,
                "size": 1,
                "total": 1,
                "data": {"kind": "integer", "value": 7},
            },
        ),
        ("history_goal_revisions", (SESSION,), {}),
    ],
)
def test_retained_query_flag_matrix(tmp_path, monkeypatch, name, positionals, addon):
    client = NativeClient(tmp_path, "podway", generation=3)
    call = getattr(client, name)

    def read(args, command, schemas):
        assert command == name.replace("_", ".", 1)
        assert "--archived" in args and args[-2:] == ["--if-workspace-uuid", WORKSPACE]
        assert args[args.index("--limit") + 1] == "3"
        assert args[args.index("--session") + 1] == SESSION
        return (
            page()
            | {"schema": next(iter(schemas)), "session_location": "archived"}
            | addon
        )

    monkeypatch.setattr(client, "read", read)
    assert (
        call(*positionals, if_workspace_uuid=WORKSPACE, archived=True, limit=3)[
            "session"
        ]
        == SESSION
    )
    with pytest.raises(BundleError, match="limit"):
        call(*positionals, if_workspace_uuid=WORKSPACE, limit=65)
    with pytest.raises(TypeError):
        call(*positionals, if_session_id=SESSION)


def test_observation_and_verbose_have_distinct_wire_projections(tmp_path, monkeypatch):
    client = NativeClient(tmp_path, "podway", generation=3)

    def read(args, command, schemas):
        assert args[-4:] == [
            "--if-workspace-uuid",
            WORKSPACE,
            "--if-session-id",
            SESSION,
        ]
        if command == "session.observe":
            assert schemas == {"podway.observation-result/v8"}
            return observation()
        assert "--verbose" in args and "--history-before" in args
        assert schemas == {"podway.scoped-verbose-status-result/v1"}
        return {
            "observation": observation("v7"),
            "attempts": [],
            "trace_length": 0,
            "history_before": None,
        }

    monkeypatch.setattr(client, "read", read)
    fences = {"if_workspace_uuid": WORKSPACE, "if_session_id": SESSION}
    assert client.observe(**fences)["decision_entry"] is None
    assert client.verbose_status(history_before=2, **fences)["attempts"] == []
    with pytest.raises(TypeError):
        client.observe(history_before=2, **fences)
    with pytest.raises(TypeError):
        client.evidence_read(
            "review", "notes", expected_consumer=attempt("decide"), limit=2, **fences
        )


@pytest.mark.parametrize("version", ["v0.2.17", "v0.2.18", "v0.2.19-rc.1"])
def test_active_runtime_refuses_below_floor_before_worktree_probes(
    tmp_path, monkeypatch, version
):
    client = NativeClient(tmp_path, "podway")
    seen = []

    def read(args, command, schemas):
        seen.append(command)
        assert args == ["version", "--identity"]
        return {
            "schema": "podway.version-result/v2",
            "product": "podway",
            "version": version,
            "target": "aarch64-apple-darwin",
            "contract_manifest_schema": "podway.contract-manifest/v2",
            "build_identity": DIGEST,
            "contract_manifest_digest": DIGEST,
        }

    monkeypatch.setattr(client, "read", read)
    with pytest.raises(BundleError, match="v0.2.19"):
        client.health()
    assert seen == ["version"]
