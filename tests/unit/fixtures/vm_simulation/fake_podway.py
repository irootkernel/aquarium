#!/usr/bin/env python3
"""Facts-shaped historical and Store 16 Podway profiles for guest simulation.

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
import sys
import uuid
from pathlib import Path

arguments = sys.argv[1:]
generation_arg = (
    arguments.index("--contract-generation") + 1
    if "--contract-generation" in arguments
    else None
)
GENERATION = (
    int(arguments[generation_arg])
    if generation_arg is not None
    and generation_arg < len(arguments)
    and arguments[generation_arg] in {"1", "2"}
    else 1
)
PROFILE = os.environ.get("FAKE_PODWAY_PROFILE", "historical")
VERSION = {
    "legacy-v0.2.14": "v0.2.14",
    "legacy-v0.2.17": "v0.2.17",
    "candidate-v0.2.19": "v0.2.19",
    "candidate-v0.2.20": "v0.2.20",
}.get(PROFILE, "v0.2.17" if GENERATION == 2 else "v0.2.14")
CURRENT_MANIFEST = os.environ.get(
    "FAKE_PODWAY_MANIFEST",
    "sha256:5adf1b330eadafaf6f5e72f3741d0289c76a6d1753fb39a88ee0fd3ccae0c5ea",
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


def worktree_argument() -> str | None:
    for index, value in enumerate(arguments):
        if value == "--worktree" and index + 1 < len(arguments):
            return arguments[index + 1]
    return None


def json_flag() -> bool:
    return "--json" in arguments


def candidate():
    """Successor machine contracts for isolated candidate fixture worktrees."""
    if generation_arg is None or GENERATION != 2:
        return fail("REQUEST_INVALID", "Aquarium requires explicit Gen2")
    root = str(Path(worktree_argument() or os.getcwd()).resolve())
    argv = list(arguments)
    for flag in ("--contract-generation", "--worktree"):
        if flag in argv:
            index = argv.index(flag)
            del argv[index : index + 2]
    if "--json" in argv:
        argv.remove("--json")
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
                "source_commit": "669c6f86866df4141af54970b24a59c0f1ea3f55",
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

    if store.get("generation", 16) < 16 or store.get("writer") == "v0.2.18":
        old = store.get("generation", 16) < 16
        code = (
            "LEGACY_RUNTIME_STATE_UNSUPPORTED" if old else "WORKSPACE_CONTRACT_MISMATCH"
        )
        details = (
            {
                "schema": "podway.legacy-runtime-state-unsupported-details/v2",
                "store_schema_version": store["generation"],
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
                "actual_product_version": "v0.2.18",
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
            json.dumps({"schema": "podway.error/v2", "code": code, "details": details})
        )
        return 5
    if argv == ["doctor"]:
        return output("workspace.doctor", {"healthy": True})
    if argv == ["workspace", "show"]:
        return output(
            "workspace.show",
            {
                "initialized": True,
                "schema_generation": 16,
                "root_rebind_required": False,
                "contract_manifest_digest": CURRENT_MANIFEST,
            },
        )
    if argv[:1] == ["start"]:
        options = dict(zip(argv[1::2], argv[2::2]))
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
            generation=16,
            writer=VERSION,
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
        return output(
            "session.start",
            {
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
            },
        )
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
    if PROFILE in {"candidate-v0.2.19", "candidate-v0.2.20"}:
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
