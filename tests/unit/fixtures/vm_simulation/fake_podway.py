#!/usr/bin/env python3
"""Facts-shaped historical, Store 16, and Store 18 Podway profiles for guest simulation.

Shapes follow the guest facts: `--version` is invalid syntax (the version
route is `podway version [--json] [--identity]`), observe returns
`podway.observation-result/v5` only for a worktree with an admitted session,
and a missing session fails with a top-level error code and a failure exit —
native Error v2, never a nested code inside an exit-0 envelope.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import stat
import sys
import uuid
from pathlib import Path

_PODWAY_BOOLEAN_FLAGS = frozenset(
    {
        "--dry-run",
        "--with-observation",
        "--json",
        "--no-color",
        "--quiet",
        "--verbose",
        "--identity",
        "--read-schemas",
        "--stdin",
        "--archived",
        "--all",
        "--repair",
        "--clear",
        "--pass",
        "--fail",
        "--inconclusive",
        "--compact",
        "--no-compact",
        "--active",
        "--archived-only",
        "--include-archived",
        "--force",
        "--yes",
        "--check",
        "--help",
        "--version",
    }
)


def _parse_global_options(
    arg_list: list[str],
) -> tuple[str | None, str | None, str | None, bool, list[str]]:
    """Scan global Podway flags in option position only, ignoring flag values and '--' args."""
    generation_val: str | None = None
    workspace: str | None = None
    worktree: str | None = None
    has_json = False
    stripped: list[str] = []
    index = 0
    while index < len(arg_list):
        token = arg_list[index]
        if token == "--":
            stripped.extend(arg_list[index:])
            break
        if token == "--contract-generation" and index + 1 < len(arg_list):
            generation_val = arg_list[index + 1]
            index += 2
            continue
        if token.startswith("--contract-generation="):
            generation_val = token.split("=", 1)[1]
            index += 1
            continue
        if token == "--workspace" and index + 1 < len(arg_list):
            workspace = arg_list[index + 1]
            index += 2
            continue
        if token.startswith("--workspace="):
            workspace = token.split("=", 1)[1]
            index += 1
            continue
        if token == "--worktree" and index + 1 < len(arg_list):
            worktree = arg_list[index + 1]
            index += 2
            continue
        if token.startswith("--worktree="):
            worktree = token.split("=", 1)[1]
            index += 1
            continue
        if token == "--json":
            has_json = True
            index += 1
            continue
        if (
            token.startswith("--")
            and "=" not in token
            and token not in _PODWAY_BOOLEAN_FLAGS
        ):
            stripped.append(token)
            if index + 1 < len(arg_list):
                stripped.append(arg_list[index + 1])
                index += 2
            else:
                index += 1
            continue
        stripped.append(token)
        index += 1
    return generation_val, workspace, worktree, has_json, stripped


arguments = sys.argv[1:]
_GEN_RAW, _INIT_WORKSPACE, _INIT_WORKTREE, _INIT_JSON, _STRIPPED_ARGS = (
    _parse_global_options(arguments)
)
GENERATION = int(_GEN_RAW) if _GEN_RAW in {"1", "2"} else 1
PROFILE = os.environ.get("FAKE_PODWAY_PROFILE", "historical")
VERSION = {
    "legacy-v0.2.14": "v0.2.14",
    "legacy-v0.2.17": "v0.2.17",
    "candidate-v0.2.19": "v0.2.19",
    "candidate-v0.2.20": "v0.2.20",
    "candidate-v0.2.21": "v0.2.21",
}.get(PROFILE, "v0.2.17" if GENERATION == 2 else "v0.2.14")
CURRENT_MANIFEST = os.environ.get(
    "FAKE_PODWAY_MANIFEST",
    "sha256:313a71b0c85195731a364ec61b7ebc2477d6a6568a439cc8391633e979d22804",
)
CONTEXT_REF_RE = re.compile(
    r"^aq:[a-z][a-z0-9]{0,31}:[a-z][a-z0-9-]{0,31}:[A-Za-z0-9][A-Za-z0-9._-]{0,186}$"
)


def state_path() -> str:
    value = os.environ.get("FAKE_PODWAY_STATE", "")
    if not value or not os.path.isabs(value):
        raise SystemExit("FAKE_PODWAY_STATE must be a non-empty absolute path")
    return value


def load_sessions() -> dict:
    if os.path.isfile(state_path()):
        with open(state_path()) as stream:
            return json.load(stream)
    return {}


def save_sessions(sessions: dict) -> None:
    with open(state_path(), "w") as stream:
        json.dump(sessions, stream)


def envelope(result):
    return {"schema": "podway.output/v4", "result": result}


def fail(code: str, message: str) -> int:
    # Native Error v2: top-level code with a failure exit.
    print(json.dumps({"code": code, "message": message}))
    return 2


def fail_v2(
    code: str, message: str, exit_code: int = 2, details: dict | None = None
) -> int:
    payload = {"schema": "podway.error/v2", "code": code, "message": message}
    if details is not None:
        payload["details"] = details
    print(json.dumps(payload))
    return exit_code


def _selector_arguments() -> tuple[str | None, str | None]:
    _, workspace, worktree, _, _ = _parse_global_options(arguments)
    return workspace, worktree


def worktree_argument() -> str | None:
    workspace, worktree = _selector_arguments()
    return worktree if worktree is not None else workspace


def _has_enclosing_git(resolved: Path) -> bool:
    for parent in (resolved, *resolved.parents):
        git_entry = parent / ".git"
        if git_entry.exists() or git_entry.is_symlink():
            return True
        if (
            (parent / "HEAD").is_file()
            and (parent / "objects").is_dir()
            and (parent / "refs").is_dir()
        ):
            return True
    return False


def _validate_directory_target(raw_path: str) -> Path | None:
    candidate = Path(raw_path).expanduser()
    try:
        metadata = os.lstat(candidate)
    except OSError:
        return None
    if stat.S_ISLNK(metadata.st_mode) or not stat.S_ISDIR(metadata.st_mode):
        return None
    try:
        resolved = candidate.resolve(strict=True)
    except OSError:
        return None
    if resolved == resolved.parent or _has_enclosing_git(resolved):
        return None
    return resolved


def _podway_paths_safe(validated: Path) -> bool:
    """Reject symlinked or escaping .podway paths before directory init/repair writes."""
    checks = (
        (validated / ".podway", True),
        (validated / ".podway/procedures", True),
        (validated / ".podway/config.yaml", False),
    )
    for path, expect_dir in checks:
        try:
            metadata = os.lstat(path)
        except FileNotFoundError:
            continue
        except OSError:
            return False
        if stat.S_ISLNK(metadata.st_mode):
            return False
        if expect_dir and not stat.S_ISDIR(metadata.st_mode):
            return False
        if not expect_dir and not stat.S_ISREG(metadata.st_mode):
            return False
        try:
            resolved = path.resolve(strict=True)
        except OSError:
            return False
        if not resolved.is_relative_to(validated):
            return False
    return True


def json_flag() -> bool:
    return _INIT_JSON


def candidate():
    """Successor machine contracts for isolated candidate fixture workspaces."""
    if _GEN_RAW is None or GENERATION != 2:
        return fail_v2("REQUEST_INVALID", "Aquarium requires explicit Gen2", 2)
    workspace_arg, worktree_arg = _INIT_WORKSPACE, _INIT_WORKTREE
    if workspace_arg is not None and worktree_arg is not None:
        return fail_v2(
            "REQUEST_INVALID", "--workspace and --worktree are mutually exclusive", 2
        )
    raw_target = workspace_arg if workspace_arg is not None else worktree_arg
    store_gen = 16 if PROFILE == "candidate-v0.2.19" else 18
    source_commit = (
        "669c6f86866df4141af54970b24a59c0f1ea3f55"
        if PROFILE == "candidate-v0.2.19"
        else "d323777460080b2a31f52cf3cbf589067d5f7b78"
    )
    argv = list(_STRIPPED_ARGS)
    static_route = argv[:1] == ["version"] or argv[:1] == ["procedure"]
    if static_route and raw_target is not None:
        return fail_v2(
            "REQUEST_INVALID", "Static routes reject --workspace and --worktree", 2
        )
    if not static_route and raw_target is not None:
        candidate_path = Path(raw_target).expanduser()
        if candidate_path.is_symlink():
            try:
                resolved_link = candidate_path.resolve(strict=True)
            except OSError:
                return fail_v2(
                    "WORKSPACE_PATH_UNSAFE", "Symlink workspace path is unsafe", 5
                )
            if not _has_enclosing_git(resolved_link):
                return fail_v2(
                    "WORKSPACE_PATH_UNSAFE",
                    "Symlink selector to non-Git directory is unsafe",
                    5,
                )
    root = str(Path(raw_target or os.getcwd()).resolve())
    sessions = load_sessions()
    store = sessions.get(root, {})
    workspace = store.get("uuid", "00000000-0000-4000-8000-000000000001")

    def output(command, result):
        value = {"schema": "podway.output/v4", "command": command, "result": result}
        if command != "version" and not command.startswith("procedure."):
            value["workspace"] = {
                "uuid": workspace,
                "root": root,
                "latest_workspace_sequence": 1,
            }
            if "observation" in store:
                cursor = store["observation"]["cursor"]
                value["session"] = {
                    "id": cursor["session"],
                    "revision": cursor["session_revision"],
                }
        print(json.dumps(value))
        return 0

    def source(path):
        raw = Path(path).read_bytes()
        sources_path = os.environ.get("FAKE_PODWAY_AUTHORING")
        known = json.loads(Path(sources_path).read_text()) if sources_path else {}
        document = known.get("sha256:" + hashlib.sha256(raw).hexdigest())
        if document is None:
            return None, None, None
        canonical = json.dumps(
            document, ensure_ascii=False, sort_keys=True, separators=(",", ":")
        )
        return (
            document,
            canonical,
            "sha256:" + hashlib.sha256(canonical.encode()).hexdigest(),
        )

    if argv[:1] == ["version"]:
        if "--read-schemas" in argv:
            return output(
                "version",
                {
                    "schema": "podway.read-profile-result/v1",
                    "product": "podway",
                    "version": VERSION,
                    "contract_manifest_schema": "podway.contract-manifest/v2",
                    "contract_manifest_digest": CURRENT_MANIFEST,
                    "envelopes": {
                        "success": "podway.output/v4",
                        "error": "podway.error/v2",
                    },
                    "default_contract_generation": 1,
                    "read_schemas": [
                        {
                            "command": "context show",
                            "route": "session.context",
                            "target": "worktree",
                            "remote": True,
                            "local_effects": ["lock"],
                            "selector": "contract_generation",
                            "variants": [
                                {
                                    "schema": "podway.session-context-result/v1",
                                    "selector_value": None,
                                }
                            ],
                        }
                    ],
                    "errors": [
                        {
                            "action_class": "refresh",
                            "code": "ARTIFACT_CHANGED",
                            "exit_code": 1,
                            "retryable": False,
                        }
                    ],
                },
            )
        if "--identity" not in argv:
            print(json.dumps({"name": "podway", "version": VERSION}))
            return 0
        return output(
            "version",
            {
                "schema": "podway.version-result/v2",
                "product": "podway",
                "version": VERSION,
                "target": "aarch64-apple-darwin",
                "build_identity": "sha256:" + "a" * 64,
                "source_commit": source_commit,
                "contract_manifest_schema": "podway.contract-manifest/v2",
                "contract_manifest_digest": CURRENT_MANIFEST,
            },
        )
    if (
        len(argv) >= 3
        and argv[0] == "procedure"
        and argv[1] in {"check", "preview", "show"}
    ):
        path = argv[-1]
        document, canonical, digest = source(path)
        if document is None:
            return fail("REQUEST_INVALID", "Fixture has no canonical authoring source")
        result = {
            "schema": "podway.successor-authoring-result/v1",
            "operation": f"procedure.{argv[1]}",
            "file": path,
            "document_schema": document["schema"],
            "document_id": document["id"],
            "document_version": document["version"],
            "digest": digest,
            "admissible": True,
            "valid": True,
            "diagnostics": [],
            "diagnostics_total": 0,
            "diagnostics_truncated": False,
            "checks": {"validate": True, "vet": True, "lint": True},
            "canonical_json": canonical,
            "graph": json.dumps(document["graph"]),
        }
        if document["schema"] == "podway.procedure/v3":
            result["start_argv"] = [
                "podway",
                "start",
                "--procedure",
                path,
                "--expect-procedure-digest",
                digest,
                "--task",
                "<task>",
            ]
        return output(f"procedure.{argv[1]}", result)

    def check_legacy_store(existing_store):
        if existing_store.get("generation", store_gen) < store_gen or (
            (store_gen == 16 and existing_store.get("writer") == "v0.2.18")
            or (store_gen == 18 and existing_store.get("writer") == "v0.2.19")
        ):
            old = existing_store.get("generation", store_gen) < store_gen
            code = (
                "LEGACY_RUNTIME_STATE_UNSUPPORTED"
                if old
                else "WORKSPACE_CONTRACT_MISMATCH"
            )
            legacy_schema = (
                "podway.legacy-runtime-state-unsupported-details/v2"
                if store_gen == 16
                else "podway.legacy-runtime-state-unsupported-details/v4"
            )
            details = (
                {
                    "schema": legacy_schema,
                    "store_schema_version": existing_store["generation"],
                    "markers": [],
                    "recovery": {
                        "action": "reset_legacy_state",
                        "command": "workspace.reset_all",
                        "argv": [
                            "podway",
                            "--json",
                            "reset",
                            "--all",
                            "--yes",
                            "--idempotency-key",
                            "<new-idempotency-key>",
                        ],
                        "reason": "Replace <new-idempotency-key> with a fresh caller-owned key, then explicitly reset unsupported older runtime state.",
                        "requires_explicit_authorization": True,
                    },
                }
                if old
                else {
                    "schema": "podway.workspace-contract-mismatch-details/v2",
                    "actual_product_version": existing_store.get("writer", "v0.2.18"),
                    "actual_contract_manifest_digest": "sha256:" + "c" * 64,
                    "expected_contract_manifest_digest": CURRENT_MANIFEST,
                    "recovery": {
                        "action": "diagnose_writer",
                        "command": "version",
                        "argv": ["podway", "--json", "version", "--identity"],
                        "reason": "Inspect writer identity. Restore access or use the original writer. To discard invalid state, retire other writers and confirm an unfenced reset --all with a new key; unfenced removal needs a terminal and exact path. Newer generations stay refused.",
                        "requires_explicit_authorization": False,
                    },
                }
            )
            print(
                json.dumps(
                    {"schema": "podway.error/v2", "code": code, "details": details}
                )
            )
            return 5
        return None

    if argv[:1] == ["init"]:
        kind = "git_worktree"
        if "--workspace-kind" in argv:
            idx = argv.index("--workspace-kind")
            if idx + 1 >= len(argv):
                return fail_v2("REQUEST_INVALID", "Missing --workspace-kind value", 2)
            kind = argv[idx + 1]
        if kind == "directory":
            if workspace_arg is None or worktree_arg is not None:
                return fail_v2(
                    "REQUEST_INVALID",
                    "Directory init requires explicit --workspace and rejects --worktree",
                    2,
                )
            validated = _validate_directory_target(workspace_arg)
            if validated is None:
                return fail_v2(
                    "WORKSPACE_PATH_UNSAFE",
                    "Directory workspace must be an existing non-symlink directory outside Git",
                    5,
                )
            root = str(validated)
            existing_status = check_legacy_store(sessions.get(root, {}))
            if existing_status is not None:
                return existing_status
            if not _podway_paths_safe(validated):
                return fail_v2(
                    "WORKSPACE_PATH_UNSAFE",
                    "Directory workspace .podway path is unsafe",
                    5,
                )
            podway_dir = validated / ".podway"
            config_path = podway_dir / "config.yaml"
            already_initialized = root in sessions or config_path.exists()
            repair_mode = "--repair" in argv
            if already_initialized and not repair_mode:
                return fail_v2(
                    "WORKSPACE_ALREADY_INITIALIZED",
                    "Workspace is already initialized",
                    1,
                )
            (podway_dir / "procedures").mkdir(parents=True, exist_ok=True)
            if not (repair_mode and config_path.exists()):
                config_path.write_text(
                    "schema: podway.workspace/v4\nworkspace_kind: directory\n"
                )
            if repair_mode and root in sessions:
                store = sessions[root]
            else:
                store = {
                    "uuid": str(uuid.uuid4()),
                    "generation": store_gen,
                    "writer": VERSION,
                    "workspace_kind": "directory",
                }
            workspace = store["uuid"]
            sessions[root] = store
            save_sessions(sessions)
            return output(
                "workspace.init",
                {
                    "schema": "podway.workspace-init-result/v2",
                    "initialized": True,
                    "revision": 0,
                },
            )
        existing_status = check_legacy_store(store)
        if existing_status is not None:
            return existing_status
        return fail_v2("REQUEST_INVALID", "Unsupported init kind in fixture", 2)

    legacy_status = check_legacy_store(store)
    if legacy_status is not None:
        return legacy_status
    if argv == ["doctor"]:
        return output("workspace.doctor", {"healthy": True})
    if argv == ["workspace", "show"]:
        ws_kind = store.get("workspace_kind", "git_worktree")
        payload = {
            "initialized": True,
            "schema_generation": store_gen,
            "root_rebind_required": False,
            "contract_manifest_digest": CURRENT_MANIFEST,
        }
        if store_gen >= 18:
            payload["workspace_kind"] = ws_kind
            if ws_kind == "directory":
                payload["directory_root_fingerprint"] = (
                    "sha256:" + hashlib.sha256(root.encode()).hexdigest()
                )
            else:
                payload["git_common_fingerprint"] = (
                    "sha256:" + hashlib.sha256(f"common:{root}".encode()).hexdigest()
                )
                payload["git_worktree_fingerprint"] = (
                    "sha256:" + hashlib.sha256(f"wt:{root}".encode()).hexdigest()
                )
        return output("workspace.show", payload)
    if argv[:2] == ["context", "show"]:
        if "observation" not in store:
            return fail_v2("SESSION_NOT_FOUND", "No current task session exists", 1)
        req_session = None
        archived = False
        idx = 2
        while idx < len(argv):
            flag = argv[idx]
            if flag == "--archived":
                archived = True
                idx += 1
            elif flag in (
                "--session",
                "--if-workspace-uuid",
                "--if-session-id",
            ) and idx + 1 < len(argv):
                if flag == "--session":
                    req_session = argv[idx + 1]
                elif flag == "--if-workspace-uuid" and argv[idx + 1] != workspace:
                    return fail_v2(
                        "WORKSPACE_UUID_MISMATCH", "Workspace UUID differs", 4
                    )
                elif (
                    flag == "--if-session-id"
                    and argv[idx + 1] != store["observation"]["cursor"]["session"]
                ):
                    return fail_v2("SESSION_ID_MISMATCH", "Session ID differs", 4)
                idx += 2
            else:
                return fail_v2(
                    "REQUEST_INVALID", f"Unsupported context show arg: {flag}", 2
                )
        if archived and req_session is None:
            return fail_v2("REQUEST_INVALID", "--archived requires --session", 2)
        current_session = store["observation"]["cursor"]["session"]
        if archived:
            archived_entry = store.get("archived_context", {}).get(req_session)
            if archived_entry is None:
                return fail_v2(
                    "SESSION_ARCHIVE_NOT_FOUND", "Archived session not found", 1
                )
            session_id = req_session
            refs = archived_entry
            location = "archived"
        else:
            if req_session is not None and req_session != current_session:
                return fail_v2("SESSION_ID_MISMATCH", "Session ID differs", 4)
            session_id = current_session
            refs = store.get("context_refs", [])
            location = "current"
        return output(
            "session.context",
            {
                "schema": "podway.session-context-result/v1",
                "workspace": workspace,
                "session": session_id,
                "session_location": location,
                "session_ref": f"aq:podway:session:{session_id}",
                "context_refs": refs,
            },
        )
    if argv[:1] == ["start"]:
        options = {}
        context_refs = []
        with_observation = False
        idx = 1
        while idx < len(argv):
            flag = argv[idx]
            if flag == "--with-observation":
                with_observation = True
                idx += 1
            elif flag == "--context-ref" and idx + 1 < len(argv):
                ref = argv[idx + 1]
                if (
                    not (8 <= len(ref.encode("utf-8")) <= 256)
                    or not CONTEXT_REF_RE.fullmatch(ref)
                    or ref in context_refs
                ):
                    return fail_v2("REQUEST_INVALID", f"Invalid context ref: {ref}", 2)
                context_refs.append(ref)
                idx += 2
            elif idx + 1 < len(argv) and flag.startswith("--"):
                options[flag] = argv[idx + 1]
                idx += 2
            else:
                return fail_v2("REQUEST_INVALID", f"Unexpected start arg: {flag}", 2)
        if len(context_refs) > 16:
            return fail_v2("REQUEST_INVALID", "At most 16 context refs allowed", 2)
        if not all(
            options.get(flag)
            for flag in (
                "--procedure",
                "--expect-procedure-digest",
                "--task",
                "--idempotency-key",
            )
        ):
            return fail(
                "REQUEST_INVALID",
                "Candidate start requires an exact source and request key",
            )
        document, _, digest = source(options["--procedure"])
        if (
            document is None
            or document["schema"] != "podway.procedure/v3"
            or digest != options["--expect-procedure-digest"]
        ):
            return fail(
                "REQUEST_INVALID", "Candidate start requires the exact Base digest"
            )
        if (
            options.get("--if-workspace-uuid", workspace) != workspace
            or "observation" in store
        ):
            return fail(
                "SESSION_START_STATE_CONFLICT",
                "Candidate start requires an empty workspace",
            )
        session = str(uuid.uuid4())
        store.update(
            uuid=workspace,
            generation=store_gen,
            writer=VERSION,
            workspace_kind=store.get("workspace_kind", "git_worktree"),
            context_refs=context_refs,
            observation={
                "workspace_sequence": 1,
                "lifecycle": "prepared",
                "base": {
                    "id": document["id"],
                    "version": document["version"],
                    "digest": digest,
                },
                "cursor": {
                    "session": session,
                    "session_revision": 0,
                    "attempt": None,
                    "selected_group": None,
                    "goal_revision": None,
                },
                "selection": None,
                "decision_entry": None,
                "next_decision_entry": None,
                "goal": None,
                "items": [],
                "retained_group_count": 0,
                "mutation_templates": [],
            },
        )
        sessions[root] = store
        save_sessions(sessions)
        start_payload = {
            "schema": "podway.successor-session-start-result/v1",
            "operation": "session.start",
            "procedure_schema": document["schema"],
            "procedure_digest": digest,
            "default_group_digest": None,
            "dry_run": False,
            "session_state": "prepared",
            "goal_tracking": True,
            "goal_defined": False,
            "active_attempt": None,
            "goal_revision": None,
            "entry_graph_node_id": document["graph"]["entry"],
            "session_id": session,
            "revision": 0,
        }
        if with_observation:
            return output(
                "session.start",
                {
                    "schema": "podway.mutation-observation-result/v2",
                    "workspace_sequence": 1,
                    "mutation_result": start_payload,
                    "observation": {
                        "schema": "podway.observation-result/v8",
                        "workspace": workspace,
                        **store["observation"],
                    },
                },
            )
        return output("session.start", start_payload)
    if argv[:1] in (["status"], ["observe"]):
        if "observation" not in store:
            print(
                json.dumps(
                    {
                        "schema": "podway.error/v2",
                        "code": "SESSION_NOT_FOUND",
                        "details": {},
                    }
                )
            )
            return 1
        observation = {**store["observation"], "workspace": workspace}
        if argv[0] == "status":
            projection = {
                key: observation[key]
                for key in (
                    "workspace",
                    "workspace_sequence",
                    "lifecycle",
                    "cursor",
                    "base",
                    "items",
                    "retained_group_count",
                )
            }
            return output(
                "session.status",
                {
                    **projection,
                    "schema": "podway.scoped-compact-status-result/v1",
                    "trace_length": 0,
                },
            )
        return output(
            "session.observe", {"schema": "podway.observation-result/v8", **observation}
        )
    return fail("COMMAND_RETIRED", "Unsupported candidate fixture operation")


def main() -> int:
    if PROFILE in {"candidate-v0.2.19", "candidate-v0.2.20", "candidate-v0.2.21"}:
        return candidate()
    if arguments[:1] == ["--version"] or arguments[:2] == ["version", "--help"]:
        print("invalid command syntax", file=sys.stderr)
        return 2
    if arguments[:1] == ["help"]:
        print("podway help [<route>]")
        print("podway version [--json] [--identity]")
        print("podway start --preset sw-dev-v2 --task '<task>' --idempotency-key <key>")
        return 0
    if "version" in arguments:
        # The global `--json` flag before the route yields the envelope the
        # driver's versions() reads; `podway version --json` prints the bare
        # reported shape.
        if arguments[0] == "--json" or (GENERATION == 2 and "--json" in arguments):
            identity = {
                "schema": "podway.version-identity/v1",
                "version": VERSION,
                "commit": "fa29dba929777b020377bc9803cb0a3954d219b1",
            }
            result = {
                "schema": "podway.version-result/v2",
                "version": VERSION,
                "source_commit": "sim-podway-16",
                "contract_manifest_digest": "sim-manifest-16",
            }
            if "--identity" in arguments:
                result["identity"] = identity
            print(json.dumps(envelope(result)))
        else:
            print(json.dumps({"name": "podway", "version": VERSION}))
        return 0
    if "procedure" in arguments and "check" in arguments:
        path = next(
            (value for value in arguments if value.endswith((".yaml", ".yml"))),
            None,
        )
        if path is None or not os.path.isfile(path):
            return fail("INVALID_REQUEST", "procedure file is unavailable")
        print(
            json.dumps(
                envelope(
                    {
                        "schema": "podway.procedure-check-result/v1",
                        "ok": True,
                        "warnings": [],
                    }
                )
            )
        )
        return 0
    if "start" in arguments:
        worktree = worktree_argument()
        if worktree is None:
            return fail("INVALID_REQUEST", "start needs --worktree")
        preset = (
            arguments[arguments.index("--preset") + 1]
            if "--preset" in arguments
            else None
        )
        task = (
            arguments[arguments.index("--task") + 1] if "--task" in arguments else None
        )
        key = (
            arguments[arguments.index("--idempotency-key") + 1]
            if "--idempotency-key" in arguments
            else None
        )
        if preset != "sw-dev-v2" or not task or not key:
            return fail("INVALID_REQUEST", "start needs preset, task and key")
        sessions = load_sessions()
        existing = sessions.get(worktree)
        if existing is not None:
            print(
                json.dumps(
                    {
                        "schema": "podway.session-start-result/v4",
                        "session_id": existing["session_id"],
                        "idempotent_reuse": True,
                    }
                )
            )
            return 0
        session = {
            "session_id": "session-" + uuid.uuid4().hex[:12],
            "procedure": "aquarium-task-v2",
            "node": "intake",
            "revision": 1,
            "lifecycle": "admitted",
        }
        sessions[worktree] = session
        save_sessions(sessions)
        print(
            json.dumps(
                {
                    "schema": "podway.session-start-result/v4",
                    "session_id": session["session_id"],
                    "idempotent_reuse": False,
                }
            )
        )
        return 0
    if "observe" in arguments:
        worktree = worktree_argument()
        if worktree is None:
            return fail("INVALID_REQUEST", "observe needs --worktree")
        session = load_sessions().get(worktree)
        if session is None:
            return fail("SESSION_NOT_FOUND", f"no admitted session for {worktree}")
        print(
            json.dumps(
                envelope(
                    {
                        "schema": "podway.observation-result/v6"
                        if GENERATION == 2
                        else "podway.observation-result/v5",
                        "status": {
                            "session": {
                                "id": session["session_id"],
                                "revision": session.get("revision", 1),
                                "lifecycle": session.get("lifecycle", "admitted"),
                            },
                            "procedure": {
                                "id": session.get("procedure", "aquarium-task-v2"),
                                "digest": "0" * 64,
                            },
                        },
                        "guidance": {
                            "node": {"graph_node_id": session.get("node", "intake")}
                        },
                    }
                )
            )
        )
        return 0
    print(f"unsupported: {arguments}", file=sys.stderr)
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
