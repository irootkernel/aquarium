"""Cross-family recovery with existing adapters; native records are synthetic."""

import copy
import shutil
import subprocess
import sys
import uuid
from pathlib import Path

import pytest

pytestmark = pytest.mark.legacy_v01_adaptive

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "plugins/aquarium/shared"))
from adaptive_bundles import BundleError, sha256
from adaptive_definitions import canonical_json, definition_id
from adaptive_execution import execution_context
from test_adaptive_preparation_unit import assignment

CASES = [
    ("task", "task", "task-handler"),
    ("goal", "goal", "epic-handler"),
    ("validation", "validation", "epic-validator"),
    ("design", "design", "new-feature"),
    ("design", "design", "new-project"),
    ("design", "design", "refactor"),
    ("diagnosis", "war-room", "war-room"),
]


def retained_pair_case(repository, family, name, entrypoint):
    from adaptive_bundles import publish_bundle
    from adaptive_definitions import BASE_V3, GROUP_V1, native_document, pair_key
    from adaptive_native_runtime import MANIFEST
    from test_adaptive_admission_v3_unit import observation, package

    subprocess.run(["git", "init", "-q", str(repository)], check=True)
    source, group, binding = package(f"aquarium-{name}-v3")
    keys = pair_key(binding)
    state = observation()
    state["base"] = dict(zip(("id", "version", "digest"), keys[0], strict=True))
    state["cursor"].update(selected_group=None, goal_revision=None)
    state.update(goal=None, selection=None, items=[], mutation_templates=[])

    class ReadOnlyClient:
        generation = 3
        executable = sys.executable
        health_calls = 0

        def successor_identity(self):
            return {"version": "v0.2.20", "contract_manifest_digest": MANIFEST}

        def read(self, arguments, command, schemas, **kwargs):
            assert arguments == ["workspace", "show"] and command == "workspace.show"
            return {
                "workspace": {"uuid": state["workspace"], "root": str(repository)},
                "result": {
                    "initialized": True,
                    "schema_generation": 18,
                    "workspace_kind": "git_worktree",
                    "root_rebind_required": False,
                    "contract_manifest_digest": MANIFEST,
                },
            }

        def health(self):
            self.health_calls += 1
            return copy.deepcopy(state)

        def pair_identity(self, base_path, group_path):
            assert base_path.read_bytes() == source
            assert group_path.read_bytes() == group
            return keys

        def preview_pair(self, base_path, group_path, *, installed=False):
            self.pair_identity(base_path, group_path)
            return {
                "base_key": keys[0],
                "group_key": keys[1],
                "base": {
                    "source_sha256": sha256(source),
                    "preview": {},
                    "document": native_document(source, BASE_V3),
                },
                "group": {
                    "source_sha256": sha256(group),
                    "preview": {},
                    "document": native_document(group, GROUP_V1),
                },
            }

    client = ReadOnlyClient()
    client.repository = repository
    result = publish_bundle(
        repository,
        ["definitions", "alternate"],
        "definitions",
        source,
        binding,
        group_source=group,
        qualify=lambda *args, **kwargs: None,
        native_identity=client.pair_identity,
    )
    identifier = result["bundle_id"]
    route = "not-applicable" if family in {"design", "diagnosis"} else "herdr"
    value = assignment(repository)
    work = value["work"]
    work.pop("requirement_sources", None)
    work.update(repository=str(repository), workflow_owner=f"aquarium:{entrypoint}")
    value["target"] = {
        "procedure_plan": {"generation": 3, "family": family, "entrypoint": entrypoint}
    }
    value["authority"]["review"]["route"] = route
    value["authority"].pop("preparation", None)
    qualification = {
        "assignment": value,
        "v3_runtime": {
            "workspace": state["workspace"],
            "bundle_id": identifier,
            "pairs": {identifier: {"base_key": keys[0], "group_key": keys[1]}},
        },
    }
    return client, qualification, state, result


def observe_placement(state, retained, part, node):
    from adaptive_definitions import BASE_V3, GROUP_V1, native_document

    schema, member = (
        (BASE_V3, "source") if part == "base" else (GROUP_V1, "group_source")
    )
    document = native_document(retained[member], schema)
    placement = next(row for row in document["graph"]["nodes"] if row["id"] == node)
    scope = {"kind": part}
    if part == "group":
        execution = str(uuid.uuid4())
        digest = retained["binding"]["group"]["digest"]
        scope.update(group_execution_id=execution, definition_digest=digest)
        state["cursor"]["selected_group"] = execution
        state["selection"] = {"execution": execution, "definition_digest": digest}
    state["lifecycle"] = "running"
    state["guidance"] = {
        "placement": placement,
        "definition": document["node_definitions"][placement["use"]],
    }
    state["cursor"].update(
        session_revision=2,
        attempt={
            "node": node,
            "attempt": str(uuid.uuid4()),
            "session": state["cursor"]["session"],
            "base_digest": state["base"]["digest"],
            "scope": scope,
        },
    )


@pytest.mark.parametrize("family,name,entrypoint", CASES)
def test_alias_recovers_prepared_then_scoped_running_without_new_evaluator(
    tmp_path, family, name, entrypoint
):
    from adaptive_definitions import BASE_V3, native_document

    client, qualification, state, retained = retained_pair_case(
        tmp_path, family, name, entrypoint
    )
    original = Path(retained["path"])
    alias = tmp_path / "alternate/.local" / original.name
    alias.parent.mkdir(parents=True)
    (alias.parent / ".gitignore").write_text("*\n")
    shutil.copytree(original, alias)

    def consume():
        return execution_context(
            tmp_path,
            roots=["definitions", "alternate"],
            entrypoint=entrypoint,
            qualification=qualification,
            client=client,
            session=state["cursor"]["session"],
        )

    prepared = consume()
    assert prepared["status"] == "prepared"
    assert prepared["expected"]["cursor"] == state["cursor"]
    assert prepared["expected"]["bundle_id"] == retained["bundle_id"]
    # Only the exact retained alias remains available after the original copy disappears.
    shutil.rmtree(original)
    base = native_document(retained["source"], BASE_V3)
    node = base["graph"]["entry"]
    observe_placement(state, retained, "base", node)
    running = consume()
    assert running["lifecycle"] == "running"
    assert running["expected"]["cursor"] == state["cursor"]
    assert running["expected"]["operation"]["node"] == f"base/{node}"
    assert running["expected"]["bundle_id"] == retained["bundle_id"]
    assert running["operation"]["digest"] == sha256(
        canonical_json(state["guidance"]["definition"])
    )


@pytest.mark.parametrize(
    "family,name,entrypoint", [CASES[index] for index in [0, 1, 2, 3, 6]]
)
def test_cross_root_conflicting_mapping_stops_before_work(
    tmp_path, family, name, entrypoint
):
    client, qualification, state, retained = retained_pair_case(
        tmp_path, family, name, entrypoint
    )
    binding = copy.deepcopy(retained["binding"])
    binding["parameters"]["preservation-purpose"] = {
        "type": "text",
        "required": False,
        "description": "A different binding cannot share these native pair keys.",
    }
    alias = tmp_path / "alternate/.local" / definition_id(binding)
    alias.mkdir(parents=True)
    (alias.parent / ".gitignore").write_text("*\n")
    alias.joinpath("binding.json").write_bytes(canonical_json(binding))
    alias.joinpath("procedure.yaml").write_bytes(retained["source"])
    alias.joinpath("group.yaml").write_bytes(retained["group_source"])
    state["lifecycle"] = "running"
    with pytest.raises(BundleError) as error:
        execution_context(
            tmp_path,
            roots=["definitions", "alternate"],
            entrypoint=entrypoint,
            qualification=qualification,
            client=client,
        )
    assert error.value.code == "ambiguous"
    assert client.health_calls == 1
    assert not (tmp_path / ".podway/runtime").exists()


@pytest.mark.parametrize(
    "family,name,entrypoint", [CASES[index] for index in [0, 1, 2, 3, 6]]
)
def test_shared_superseded_lineage_recovery_keeps_pending_and_remaining_authority(
    tmp_path, family, name, entrypoint
):
    from adaptive_execution import scoped_readback
    from adaptive_native_runtime import START_RESULT, NativeRuntimeClient, start_request

    _, qualification, before, retained = retained_pair_case(
        tmp_path, family, name, entrypoint
    )
    qualification["v3_runtime"]["pending_operations"] = [
        {"reference": "unresolved original assessment", "ordinal_consumed": False}
    ]
    original_qualification = copy.deepcopy(qualification)
    before["lifecycle"] = "running"
    before["cursor"]["session_revision"] = 3
    old = before["cursor"]["session"]
    workspace = before["workspace"]
    successor = str(uuid.uuid4())
    reason = "Required topology is absent in the predecessor."
    native = start_request(
        "session.start_replace",
        workspace,
        "matrix-original",
        before["cursor"],
        str(Path(retained["path"]) / "procedure.yaml"),
        before["base"]["digest"],
        {"title": "Successor checkout", "reason": reason},
    )
    fresh = copy.deepcopy(before)
    fresh["lifecycle"] = "prepared"
    fresh["cursor"].update(session=successor, session_revision=0)
    receipt = {
        "schema": "podway.output/v4",
        "workspace": {"uuid": workspace},
        "command": "session.start_replace",
        "result": {
            "schema": START_RESULT,
            "operation": "session.start_replace",
            "procedure_schema": "podway.procedure/v3",
            "procedure_digest": fresh["base"]["digest"],
            "default_group_digest": None,
            "session_state": "prepared",
            "revision": 0,
            "session_id": successor,
            "dry_run": False,
            "goal_defined": False,
            "active_attempt": None,
            "goal_revision": None,
            "existing_session": {
                "session_id": old,
                "session_revision": 3,
                "lifecycle": "running",
                "action": "supersede_archive",
            },
        },
    }
    archived = copy.deepcopy(before)
    archived["lifecycle"] = "cancelled"
    archived["cursor"]["session_revision"] = 4
    archived["lifecycle_guidance"] = {"activity": "archived"}

    class Reader:
        generation = 3

        def __init__(self):
            self.calls = []

        def read(self, arguments, command, schemas):
            self.calls.append(command)
            assert workspace in arguments
            if command == "outcome.lookup":
                assert native.key in arguments
                return {
                    "found": True,
                    "idempotency_key": native.key,
                    "outcome": {
                        "scope": "session",
                        "request_digest": native.digest,
                        "response": receipt,
                    },
                }
            assert command == "session.archive_show" and old in arguments
            return {
                "archive": {"session_id": old},
                "observation": archived,
                "disposition": {
                    "kind": "superseded",
                    "successor_session_id": successor,
                    "reason": reason,
                },
            }

        def observe(self, *, if_workspace_uuid, if_session_id):
            self.calls.append("session.observe")
            assert (if_workspace_uuid, if_session_id) == (workspace, successor)
            return fresh

    reader = Reader()
    runtime = NativeRuntimeClient(reader)
    assert native.scope == "workspace" and native.outcome_scope == "session"
    verified, result = scoped_readback(
        runtime,
        native,
        runtime.outcome(native),
        before,
        retained,
        retained,
        {"input": {"reason": reason}},
        {},
    )
    assert verified["cursor"] == fresh["cursor"]
    assert result["session_id"] == successor
    assert qualification == original_qualification
    assert reader.calls == ["outcome.lookup", "session.observe", "session.archive_show"]
