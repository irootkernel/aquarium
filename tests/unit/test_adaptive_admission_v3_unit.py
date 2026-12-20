"""Successor wire contracts and the native paired interface."""

import copy
import json
import subprocess
import sys
from pathlib import Path

import pytest

pytestmark = pytest.mark.legacy_v01_adaptive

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
                            "version": "v0.2.20",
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


@pytest.mark.parametrize(
    "version",
    ["v0.2.17", "v0.2.18", "v0.2.19", "v0.2.20-rc.1", "v0.3.0", "v1.0.0"],
)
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
    with pytest.raises(BundleError, match="v0.2.20"):
        client.health()
    assert seen == ["version"]


def test_directory_workspace_guards_refuse_symlink_leaf_root_and_enclosing_git(
    tmp_path,
):
    from adaptive_bundles import (
        publication_lock,
        resolve_workspace_target,
        validate_directory_workspace_path,
    )

    # Standalone non-Git directory outside any Git repo succeeds.
    standalone = tmp_path / "standalone-init"
    standalone.mkdir()
    assert validate_directory_workspace_path(standalone) == standalone.resolve()

    # Symlink leaf is refused pre-canonicalization with WORKSPACE_PATH_UNSAFE.
    link = tmp_path / "symlink-leaf"
    link.symlink_to(standalone)
    with pytest.raises(BundleError) as symlink_err:
        validate_directory_workspace_path(link)
    assert symlink_err.value.code == "WORKSPACE_PATH_UNSAFE"
    with pytest.raises(BundleError) as client_link_err:
        NativeClient(link, "podway", workspace_kind="directory")
    assert client_link_err.value.code == "WORKSPACE_PATH_UNSAFE"

    # Filesystem root / is refused.
    with pytest.raises(BundleError) as root_err:
        validate_directory_workspace_path("/")
    assert root_err.value.code == "WORKSPACE_PATH_UNSAFE"

    # Enclosing Git repository (root, nested dir, bare repo) is refused.
    git_repo = tmp_path / "git-repo"
    git_repo.mkdir()
    subprocess.run(["git", "init", "-q", str(git_repo)], check=True)
    nested = git_repo / "nested"
    nested.mkdir()
    for bad in (git_repo, nested):
        with pytest.raises(BundleError) as git_err:
            validate_directory_workspace_path(bad)
        assert git_err.value.code == "WORKSPACE_PATH_UNSAFE"

    bare_repo = tmp_path / "bare.git"
    bare_repo.mkdir()
    subprocess.run(["git", "init", "--bare", "-q", str(bare_repo)], check=True)
    with pytest.raises(BundleError) as bare_err:
        validate_directory_workspace_path(bare_repo)
    assert bare_err.value.code == "WORKSPACE_PATH_UNSAFE"

    # --workspace and --worktree mutual exclusivity and directory --worktree refusal.
    with pytest.raises(BundleError) as conflict_err:
        resolve_workspace_target(workspace=str(standalone), worktree=str(standalone))
    assert conflict_err.value.code == "invalid-arguments"

    with pytest.raises(BundleError) as dir_wt_err:
        resolve_workspace_target(worktree=str(standalone), workspace_kind="directory")
    assert dir_wt_err.value.code == "invalid-arguments"

    with pytest.raises(BundleError) as client_wt_err:
        NativeClient(
            standalone,
            "podway",
            workspace_kind="directory",
            selector_flag="--worktree",
        )
    assert client_wt_err.value.code == "invalid-input"

    # Git-only publication_lock safety remains intact on standalone non-Git directory.
    with pytest.raises(BundleError) as lock_err, publication_lock(standalone):
        pass
    assert lock_err.value.code == "git-error"


def test_manage_cli_refuses_workspace_worktree_conflict_and_symlink_directory(tmp_path):
    manage = (
        Path(__file__).resolve().parents[2]
        / "plugins/aquarium/shared/manage_adaptive_procedure.py"
    )
    standalone = tmp_path / "standalone-cli"
    standalone.mkdir()
    link = tmp_path / "standalone-link"
    link.symlink_to(standalone)

    conflict = subprocess.run(
        [
            sys.executable,
            "-E",
            "-s",
            "-B",
            str(manage),
            "context",
            "--workspace",
            str(standalone),
            "--worktree",
            str(standalone),
            "--entrypoint",
            "epic-handler",
            "--root",
            ".podway/procedures",
        ],
        capture_output=True,
        text=True,
        check=False,
    )
    assert conflict.returncode == 2
    assert json.loads(conflict.stdout)["status"] == "invalid-arguments"

    symlink_res = subprocess.run(
        [
            sys.executable,
            "-E",
            "-s",
            "-B",
            str(manage),
            "context",
            "--workspace",
            str(link),
            "--workspace-kind",
            "directory",
            "--entrypoint",
            "epic-handler",
            "--root",
            ".podway/procedures",
        ],
        capture_output=True,
        text=True,
        check=False,
    )
    assert symlink_res.returncode == 2
    assert json.loads(symlink_res.stdout)["status"] == "WORKSPACE_PATH_UNSAFE"


def test_native_client_workspace_flag_exclusivity_and_directory_health(
    tmp_path, monkeypatch
):
    standalone = tmp_path / "standalone-ws"
    standalone.mkdir()
    (standalone / ".podway").mkdir()
    (standalone / ".podway/config.yaml").write_text(
        "schema: podway.workspace/v4\nworkspace_kind: directory\n"
    )
    seen = []

    def fake_run(argv, **kwargs):
        seen.append(argv)
        cmd = argv[argv.index("--json") + 1 :]
        if cmd == ["version", "--identity"]:
            payload = {
                "schema": "podway.output/v4",
                "command": "version",
                "result": {
                    "schema": "podway.version-result/v2",
                    "product": "podway",
                    "version": "v0.2.20",
                    "target": "aarch64-apple-darwin",
                    "contract_manifest_schema": "podway.contract-manifest/v2",
                    "build_identity": DIGEST,
                    "contract_manifest_digest": DIGEST,
                },
            }
        elif cmd == ["doctor"]:
            payload = {
                "schema": "podway.output/v4",
                "command": "workspace.doctor",
                "result": {"healthy": True},
            }
        elif cmd == ["observe"]:
            payload = {
                "schema": "podway.error/v2",
                "code": "SESSION_NOT_FOUND",
                "details": {},
            }
            return subprocess.CompletedProcess(argv, 1, stdout=json.dumps(payload))
        else:
            raise AssertionError(f"Unexpected command: {cmd}")
        return subprocess.CompletedProcess(argv, 0, stdout=json.dumps(payload))

    monkeypatch.setattr("adaptive_admission.subprocess.run", fake_run)
    client = NativeClient(standalone, "podway", workspace_kind="directory")
    assert client.selector_flag == "--workspace"
    assert client.health() is None
    assert "--workspace" not in seen[0] and "--worktree" not in seen[0]
    assert seen[1][3:5] == ["--workspace", str(standalone.resolve())]
    assert seen[2][3:5] == ["--workspace", str(standalone.resolve())]

    # Passing conflicting --worktree in arguments to a --workspace client fails closed.
    with pytest.raises(BundleError) as conflict_err:
        client.read(["--worktree", str(standalone), "observe"], "session.observe", None)
    assert conflict_err.value.code == "REQUEST_INVALID"

    # Directory workspace with non-v4 config fails closed on health().
    (standalone / ".podway/config.yaml").write_text("schema: podway.workspace/v1\n")
    with pytest.raises(BundleError) as cfg_err:
        client.health()
    assert cfg_err.value.code == "WORKSPACE_CONFIG_INVALID"


def test_adaptive_roles_batch_argv_accepts_workspace_and_rejects_both(tmp_path):
    from adaptive_roles import _batch_argv

    repo = str(tmp_path.resolve())
    for flag in ("--workspace", "--worktree"):
        req = {
            "response_mode": "plain",
            "argv": [
                "podway",
                "--contract-generation",
                "2",
                flag,
                repo,
                "--json",
                "record",
                "--stdin",
            ],
        }
        assert _batch_argv(req, repo, False) is True
    both = {
        "response_mode": "plain",
        "argv": [
            "podway",
            "--contract-generation",
            "2",
            "--workspace",
            repo,
            "--worktree",
            repo,
            "--json",
            "record",
            "--stdin",
        ],
    }
    assert _batch_argv(both, repo, False) is False


def test_fake_podway_v0220_dirws_xrefs_and_store16_17_refusal(tmp_path):
    from adaptive_bundles import sha256
    from adaptive_definitions import BASE_V3, GROUP_V1, native_document
    from adaptive_native_runtime import MANIFEST, NativeRuntimeClient

    fake_podway = (
        Path(__file__).resolve().parent / "fixtures/vm_simulation/fake_podway.py"
    )
    state_file = tmp_path / "fake-state.json"
    state_file.write_text("{}")
    dirws = tmp_path / "initiative-dir"
    dirws.mkdir()

    base_bytes, group_bytes, binding = package("aquarium-goal-v3")
    proc_path = dirws / "procedure.yaml"
    proc_path.write_bytes(base_bytes)
    authoring = tmp_path / "sources.json"
    authoring.write_bytes(
        canonical_json(
            {
                sha256(base_bytes): native_document(base_bytes, BASE_V3),
                sha256(group_bytes): native_document(group_bytes, GROUP_V1),
            }
        )
    )
    env = {
        "PATH": "/usr/bin:/bin",
        "FAKE_PODWAY_PROFILE": "candidate-v0.2.20",
        "FAKE_PODWAY_STATE": str(state_file),
        "FAKE_PODWAY_AUTHORING": str(authoring),
        "AQUARIUM_CONTEXT": "aq:ambient:ignored:should-not-leak-in-context-show",
    }

    # 1. Init standalone directory workspace via --workspace.
    init_proc = subprocess.run(
        [
            sys.executable,
            str(fake_podway),
            "--contract-generation",
            "2",
            "--workspace",
            str(dirws),
            "--json",
            "init",
            "--workspace-kind",
            "directory",
            "--idempotency-key",
            "init-dir-1",
        ],
        capture_output=True,
        text=True,
        env=env,
        check=False,
    )
    assert init_proc.returncode == 0, init_proc.stdout + init_proc.stderr
    assert not (dirws / ".podway/.gitignore").exists()
    init_envelope = json.loads(init_proc.stdout)
    assert init_envelope["result"] == {
        "schema": "podway.workspace-init-result/v2",
        "initialized": True,
        "revision": 0,
    }
    ws_uuid = init_envelope["workspace"]["uuid"]

    # 2. Validate NativeClient + NativeRuntimeClient on directory workspace & read_profile.
    client = NativeClient(
        dirws, str(fake_podway), environment=env, workspace_kind="directory"
    )
    profile = client.read_profile()
    assert profile["errors"]
    assert any(
        entry["route"] == "session.context"
        and entry["command"] == "context show"
        and entry.get("remote") is True
        for entry in profile["read_schemas"]
    )
    assert client.supports_context_refs() is True
    runtime = NativeRuntimeClient(client)
    assert runtime.workspace(ws_uuid) == ws_uuid

    # Re-initializing an already-initialized Store 18 directory must fail closed without overwriting.
    config_before = (dirws / ".podway/config.yaml").read_bytes()
    state_before_reinit = state_file.read_bytes()
    reinit_proc = subprocess.run(
        [
            sys.executable,
            str(fake_podway),
            "--contract-generation",
            "2",
            "--workspace",
            str(dirws),
            "--json",
            "init",
            "--workspace-kind",
            "directory",
            "--idempotency-key",
            "init-dir-again",
        ],
        capture_output=True,
        text=True,
        env=env,
        check=False,
    )
    assert reinit_proc.returncode == 1
    assert json.loads(reinit_proc.stdout)["code"] == "WORKSPACE_ALREADY_INITIALIZED"
    assert (dirws / ".podway/config.yaml").read_bytes() == config_before
    assert state_file.read_bytes() == state_before_reinit

    # 3. Start with --context-ref and read back via write-free context_show.
    refs = [
        "aq:podway:session:00000000-0000-4000-8000-000000000042",
        "aq:gul:initiative:INIT-07",
    ]
    start_proc = subprocess.run(
        [
            sys.executable,
            str(fake_podway),
            "--contract-generation",
            "2",
            "--workspace",
            str(dirws),
            "--json",
            "start",
            "--procedure",
            str(proc_path),
            "--expect-procedure-digest",
            binding["base"]["digest"],
            "--task",
            "DIRWS XREFS test",
            "--if-workspace-uuid",
            ws_uuid,
            "--idempotency-key",
            "start-dir-1",
            "--context-ref",
            refs[0],
            "--context-ref",
            refs[1],
        ],
        capture_output=True,
        text=True,
        env=env,
        check=False,
    )
    assert start_proc.returncode == 0, start_proc.stdout + start_proc.stderr
    session_id = json.loads(start_proc.stdout)["result"]["session_id"]

    state_before = state_file.read_bytes()
    ctx = client.context_show(if_workspace_uuid=ws_uuid)
    assert state_file.read_bytes() == state_before
    assert ctx == {
        "schema": "podway.session-context-result/v1",
        "workspace": ws_uuid,
        "session": session_id,
        "session_location": "current",
        "session_ref": f"aq:podway:session:{session_id}",
        "context_refs": refs,
    }
    with pytest.raises(BundleError):
        client.context_show(archived=True)

    # 4. Store 16 and Store 17 refusal returns LEGACY_RUNTIME_STATE_UNSUPPORTED (v4, exit 5).
    for legacy_gen in (16, 17):
        legacy_dir = tmp_path / f"legacy-{legacy_gen}"
        legacy_dir.mkdir()
        sessions = json.loads(state_file.read_text())
        sessions[str(legacy_dir.resolve())] = {
            "uuid": ws_uuid,
            "generation": legacy_gen,
            "writer": "v0.2.19",
            "workspace_kind": "git_worktree",
        }
        state_file.write_text(json.dumps(sessions))
        res = subprocess.run(
            [
                sys.executable,
                str(fake_podway),
                "--contract-generation",
                "2",
                "--workspace",
                str(legacy_dir),
                "--json",
                "workspace",
                "show",
            ],
            capture_output=True,
            text=True,
            env=env,
            check=False,
        )
        assert res.returncode == 5
        err = json.loads(res.stdout)
        assert err["code"] == "LEGACY_RUNTIME_STATE_UNSUPPORTED"
        assert (
            err["details"]["schema"]
            == "podway.legacy-runtime-state-unsupported-details/v4"
        )
        assert err["details"]["store_schema_version"] == legacy_gen
        # Legacy Store 16/17 must also refuse directory init without mutating config/state.
        before_sessions = state_file.read_bytes()
        init_legacy = subprocess.run(
            [
                sys.executable,
                str(fake_podway),
                "--contract-generation",
                "2",
                "--workspace",
                str(legacy_dir),
                "--json",
                "init",
                "--workspace-kind",
                "directory",
                "--idempotency-key",
                f"init-legacy-{legacy_gen}",
            ],
            capture_output=True,
            text=True,
            env=env,
            check=False,
        )
        assert init_legacy.returncode == 5
        init_err = json.loads(init_legacy.stdout)
        assert init_err["code"] == "LEGACY_RUNTIME_STATE_UNSUPPORTED"
        assert not (legacy_dir / ".podway/config.yaml").exists()
        assert state_file.read_bytes() == before_sessions
        assert (
            MANIFEST
            == "sha256:313a71b0c85195731a364ec61b7ebc2477d6a6568a439cc8391633e979d22804"
        )


def test_native_client_read_ignores_flag_like_values_as_global_selectors(
    monkeypatch, tmp_path
):
    captured = []

    def fake_run(cmd, **_kwargs):
        captured.append(cmd)

        class Result:
            returncode = 0
            stdout = json.dumps(
                {
                    "schema": "podway.output/v4",
                    "command": "session.start",
                    "result": {"schema": "podway.successor-session-start-result/v1"},
                }
            )

        return Result()

    monkeypatch.setattr(subprocess, "run", fake_run)
    client = NativeClient(tmp_path, "/bin/podway", generation=3)
    client.read(
        [
            "start",
            "--procedure",
            "p.yaml",
            "--expect-procedure-digest",
            "sha256:" + "1" * 64,
            "--task",
            "--workspace=demo",
            "--actor",
            "--worktree",
            "--idempotency-key",
            "k1",
        ],
        "session.start",
        {"podway.successor-session-start-result/v1"},
    )
    assert captured[-1][:5] == [
        "/bin/podway",
        "--contract-generation",
        "2",
        "--worktree",
        str(tmp_path.resolve()),
    ]
    # Genuine --workspace option conflict in option position still fails closed.
    with pytest.raises(BundleError, match="mutually exclusive"):
        client.read(
            ["--workspace", str(tmp_path), "workspace", "show"],
            "workspace.show",
            set(),
        )


def test_fake_podway_r3_option_values_symlink_containment_and_repair_preservation(
    tmp_path,
):
    """Cover R3-02, R3-03, and R3-04 against the real fake_podway.py fixture subprocess."""
    import os

    fake_podway = (ROOT / "tests/unit/fixtures/vm_simulation/fake_podway.py").resolve()
    base, _, binding = package()
    proc_path = tmp_path / "base.yaml"
    proc_path.write_bytes(base)
    authoring = tmp_path / "authoring.json"
    authoring.write_bytes(
        canonical_json({sha256(base): native_document(base, BASE_V3)})
    )
    state_file = tmp_path / "podway-state.json"
    env = {
        **os.environ,
        "FAKE_PODWAY_PROFILE": "candidate-v0.2.20",
        "FAKE_PODWAY_STATE": str(state_file),
        "FAKE_PODWAY_AUTHORING": str(authoring),
    }

    # R3-02: Option value '--workspace=demo' after '--task' on a --worktree Git command must not conflict.
    git_dir = tmp_path / "git-wt"
    (git_dir / ".git").mkdir(parents=True)
    start_flag_val = subprocess.run(
        [
            sys.executable,
            str(fake_podway),
            "--contract-generation",
            "2",
            "--worktree",
            str(git_dir),
            "--json",
            "start",
            "--procedure",
            str(proc_path),
            "--expect-procedure-digest",
            binding["base"]["digest"],
            "--task",
            "--workspace=demo",
            "--idempotency-key",
            "start-r3-02",
        ],
        capture_output=True,
        text=True,
        env=env,
        check=False,
    )
    assert start_flag_val.returncode == 0, start_flag_val.stdout + start_flag_val.stderr
    assert (
        json.loads(start_flag_val.stdout)["result"]["schema"]
        == "podway.successor-session-start-result/v1"
    )

    # R3-03: Directory init must fail closed without touching external directory when .podway is a symlink.
    outside = tmp_path / "outside-target"
    outside.mkdir()
    symlink_ws = tmp_path / "symlink-podway-ws"
    symlink_ws.mkdir()
    (symlink_ws / ".podway").symlink_to(outside)
    unsafe_init = subprocess.run(
        [
            sys.executable,
            str(fake_podway),
            "--contract-generation",
            "2",
            "--workspace",
            str(symlink_ws),
            "--json",
            "init",
            "--workspace-kind",
            "directory",
            "--idempotency-key",
            "init-r3-03",
        ],
        capture_output=True,
        text=True,
        env=env,
        check=False,
    )
    assert unsafe_init.returncode == 5
    assert json.loads(unsafe_init.stdout)["code"] == "WORKSPACE_PATH_UNSAFE"
    assert list(outside.iterdir()) == []

    # R3-04: init --repair preserves Store 18 UUID, custom config.yaml, session, and context_refs.
    import shutil

    repair_ws = tmp_path / "repair-ws"
    repair_ws.mkdir()
    init_res = subprocess.run(
        [
            sys.executable,
            str(fake_podway),
            "--contract-generation",
            "2",
            "--workspace",
            str(repair_ws),
            "--json",
            "init",
            "--workspace-kind",
            "directory",
            "--idempotency-key",
            "init-r3-04",
        ],
        capture_output=True,
        text=True,
        env=env,
        check=True,
    )
    assert (
        json.loads(init_res.stdout)["result"]["schema"]
        == "podway.workspace-init-result/v2"
    )
    sessions_before = json.loads(state_file.read_text())
    orig_uuid = sessions_before[str(repair_ws.resolve())]["uuid"]
    custom_cfg = (
        "schema: podway.workspace/v4\nworkspace_kind: directory\n# custom note\n"
    )
    (repair_ws / ".podway/config.yaml").write_text(custom_cfg)
    ref = "aq:podway:session:00000000-0000-4000-8000-000000000099"
    subprocess.run(
        [
            sys.executable,
            str(fake_podway),
            "--contract-generation",
            "2",
            "--workspace",
            str(repair_ws),
            "--json",
            "start",
            "--procedure",
            str(proc_path),
            "--expect-procedure-digest",
            binding["base"]["digest"],
            "--task",
            "Repair preserve",
            "--if-workspace-uuid",
            orig_uuid,
            "--context-ref",
            ref,
            "--idempotency-key",
            "start-r3-04",
        ],
        capture_output=True,
        text=True,
        env=env,
        check=True,
    )
    shutil.rmtree(repair_ws / ".podway/procedures")
    repair_res = subprocess.run(
        [
            sys.executable,
            str(fake_podway),
            "--contract-generation",
            "2",
            "--workspace",
            str(repair_ws),
            "--json",
            "init",
            "--workspace-kind",
            "directory",
            "--repair",
            "--idempotency-key",
            "repair-r3-04",
        ],
        capture_output=True,
        text=True,
        env=env,
        check=True,
    )
    assert (
        json.loads(repair_res.stdout)["result"]["schema"]
        == "podway.workspace-init-result/v2"
    )
    assert (repair_ws / ".podway/procedures").is_dir()
    assert (repair_ws / ".podway/config.yaml").read_text() == custom_cfg
    repaired_store = json.loads(state_file.read_text())[str(repair_ws.resolve())]
    assert repaired_store["uuid"] == orig_uuid
    assert repaired_store["context_refs"] == [ref]
    assert "observation" in repaired_store


def test_supports_context_refs_rejects_malformed_non_list_variants(
    monkeypatch, tmp_path
):
    """Cover R3-05: malformed non-list variants raises BundleError instead of TypeError."""
    client = NativeClient(tmp_path, "/bin/podway", generation=3)
    monkeypatch.setattr(
        client,
        "read_profile",
        lambda: {
            "product": "podway",
            "contract_manifest_schema": "podway.contract-manifest/v2",
            "contract_manifest_digest": DIGEST,
            "read_schemas": [
                {
                    "route": "session.context",
                    "command": "context show",
                    "variants": 123,
                }
            ],
        },
    )
    with pytest.raises(BundleError, match="variants contract differs"):
        client.supports_context_refs()
