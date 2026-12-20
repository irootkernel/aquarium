"""Initiative v3 family/schema, non-Git DIRWS bundles, and archived Validation start proofs."""

import copy
import fcntl
import json
import os
import stat
import subprocess
import sys
from contextlib import nullcontext
from pathlib import Path
from types import SimpleNamespace
from uuid import uuid4

import pytest

pytestmark = pytest.mark.legacy_v01_adaptive

ROOT = Path(__file__).resolve().parents[2]
PLUGIN = ROOT / "plugins/aquarium"
sys.path.insert(0, str(PLUGIN / "shared"))

import adaptive_bundles
import adaptive_execution as execution
import adaptive_squad
import manage_adaptive_procedure
from adaptive_admission import (
    installed_package,
    read_pair_package,
    selected_pair_review,
)
from adaptive_bundles import (
    MULTI_REPO_PROVENANCE_SCHEMA,
    BundleError,
    normalize_repository_provenance,
    publication_lock,
    publish_bundle,
    resolve_bundle,
    sha256,
)
from adaptive_definitions import (
    BASE_V3,
    FAMILY_ENTRYPOINTS,
    GROUP_V1,
    DefinitionError,
    canonical_json,
    definition_id,
    native_document,
    pair_key,
    validate_definition,
)
from adaptive_entrypoint import ENTRYPOINTS, branch
from adaptive_execution import (
    ACTIVATED,
    scoped_apply,
    scoped_build_request,
    scoped_execution_context,
    scoped_retain,
)
from adaptive_native_runtime import NativeRuntimeClient, disposition_request
from adaptive_preparation import prepare_pair
from adaptive_qualification import qualify


def initiative_pair():
    record = installed_package("adaptive/reusable/initiative-v3.yaml", generation=3)
    base_raw, group_raw, binding = read_pair_package(record)
    return base_raw, group_raw, binding, record


def test_initiative_schema_family_qualification_and_opt_out(
    tmp_path, monkeypatch, capsys
):
    assert FAMILY_ENTRYPOINTS["initiative"] == {"initiative-commander"}
    assert ACTIVATED["initiative-commander"] == {"initiative"}
    assert "initiative-commander" in ENTRYPOINTS

    base_raw, group_raw, binding, _ = initiative_pair()
    base = native_document(base_raw, BASE_V3)
    group = native_document(group_raw, GROUP_V1)
    validate_definition(binding)

    # Adaptive ID pattern enforcement for initiative family under v3 schema.
    adapted = copy.deepcopy(binding)
    adapted["base"]["id"] = "aquarium-adapt-initiative-sample"
    validate_definition(adapted)
    adapted["base"]["id"] = "aquarium-adapt-goal-sample"
    with pytest.raises(DefinitionError):
        validate_definition(adapted)

    # Wrong entrypoint for initiative family is refused by schema.
    wrong_ep = copy.deepcopy(binding)
    wrong_ep["entrypoints"] = ["epic-handler"]
    with pytest.raises(DefinitionError):
        validate_definition(wrong_ep)

    # Qualification succeeds and proves owned governance without single-repo review budget.
    result = qualify(base, binding, group=group)
    assert result["status"] == "compatible", result["issues"]
    assert result["analysis"]["live_trace_states"] > len(group["graph"]["nodes"])
    assert len(result["operations"]) == sum(map(len, binding["nodes"].values()))

    # Review route is not-applicable for initiative family.
    assert selected_pair_review(binding, "initiative-commander", None) == {
        "route": "not-applicable",
        "binding_check": None,
    }
    assert selected_pair_review(binding, "initiative-commander", "not-applicable") == {
        "route": "not-applicable",
        "binding_check": None,
    }
    with pytest.raises(BundleError) as review_err:
        selected_pair_review(binding, "initiative-commander", "mulgae")
    assert review_err.value.code == "route-unavailable"

    # Explicit Podway opt-out returns podway-inapplicable without creating DIRWS directory.
    nonexistent_dirws = tmp_path / "never-created-dirws" / "INIT-001"
    skipped = branch(nonexistent_dirws, "initiative-commander", opt_out=True)
    assert skipped is not None
    assert skipped["status"] == "podway-inapplicable"
    assert skipped["reason"] == "explicit-opt-out"
    assert skipped["entrypoint"] == "initiative-commander"
    assert not nonexistent_dirws.exists()
    assert not nonexistent_dirws.parent.exists()
    assert branch(nonexistent_dirws, "initiative-commander", opt_out=False) is None

    # CLI opt-out parity via manage_adaptive_procedure without touching nonexistent DIRWS.
    monkeypatch.setattr(
        sys,
        "argv",
        [
            "manage_adaptive_procedure.py",
            "inspect",
            "--workspace",
            str(nonexistent_dirws),
            "--workspace-kind",
            "directory",
            "--entrypoint",
            "initiative-commander",
            "--generation",
            "3",
            "--podway-opt-out",
        ],
    )
    assert manage_adaptive_procedure.main() == 0
    cli_out = json.loads(capsys.readouterr().out)
    assert cli_out["status"] == "podway-inapplicable"
    assert cli_out["entrypoint"] == "initiative-commander"
    assert not nonexistent_dirws.exists()


def test_dirws_bundle_publication_lock_and_retention_without_git(tmp_path, monkeypatch):
    base_raw, group_raw, binding, _ = initiative_pair()
    key = pair_key(binding)

    dirws = tmp_path / "initiative_podways" / "INIT-060"
    dirws.mkdir(parents=True, mode=0o700)
    os.chmod(dirws, 0o700)

    def forbid_git(*_args, **_kwargs):
        raise AssertionError("git must never run on a non-Git DIRWS workspace")

    monkeypatch.setattr(adaptive_bundles, "git", forbid_git)

    def identity(base_path, group_path):
        assert base_path.read_bytes() == base_raw
        assert group_path.read_bytes() == group_raw
        return key

    def check(raw, actual_binding, *, group_source):
        assert (raw, group_source, actual_binding) == (base_raw, group_raw, binding)

    published = publish_bundle(
        dirws,
        [".podway/procedures"],
        ".podway/procedures",
        base_raw,
        binding,
        qualify=check,
        native_identity=identity,
        generation=3,
        group_source=group_raw,
        workspace_kind="directory",
    )
    assert published["status"] == "resolved"
    assert published["bundle_id"] == definition_id(binding)

    # Zero .gitignore or extra lock files created inside DIRWS retention root.
    local_root = dirws / ".podway/procedures/.local"
    assert local_root.is_dir()
    assert not (local_root / ".gitignore").exists()
    assert stat.S_IMODE(local_root.stat().st_mode) == 0o700
    assert sorted(p.name for p in local_root.iterdir()) == [definition_id(binding)]

    # Idempotent re-publication succeeds without calling git.
    reused = publish_bundle(
        dirws,
        [".podway/procedures"],
        ".podway/procedures",
        base_raw,
        binding,
        qualify=check,
        native_identity=identity,
        generation=3,
        group_source=group_raw,
        workspace_kind="directory",
    )
    assert reused["path"] == published["path"]

    # Resolve bundle on DIRWS works without calling git.
    resolved = resolve_bundle(
        dirws,
        [".podway/procedures"],
        key,
        native_identity=identity,
        generation=3,
        workspace_kind="directory",
    )
    assert resolved["status"] == "resolved"

    # Symlink leaf and enclosing Git repo are refused on DIRWS publication_lock / publish_bundle.
    link = tmp_path / "dirws-link"
    link.symlink_to(dirws)
    with (
        pytest.raises(BundleError) as link_err,
        publication_lock(link, workspace_kind="directory"),
    ):
        pass
    assert link_err.value.code == "WORKSPACE_PATH_UNSAFE"

    # Strict 0700 directory mode enforced on DIRWS root (0755 and 0775 both refused).
    for bad_mode in (0o755, 0o775):
        lax_dirws = tmp_path / f"lax-dirws-{oct(bad_mode)}"
        lax_dirws.mkdir()
        os.chmod(lax_dirws, bad_mode)
        try:
            with (
                pytest.raises(BundleError) as mode_err,
                publication_lock(lax_dirws, workspace_kind="directory"),
            ):
                pass
            assert mode_err.value.code == "unsafe"
        finally:
            os.chmod(lax_dirws, 0o700)

    # Strict 0700 dir / 0600 file modes enforced on DIRWS reuse and resolve_bundle (M1).
    bundle_dir = local_root / definition_id(binding)
    os.chmod(bundle_dir / "procedure.yaml", 0o644)
    try:
        bad_file = resolve_bundle(
            dirws,
            [".podway/procedures"],
            key,
            native_identity=identity,
            generation=3,
            workspace_kind="directory",
        )
        assert bad_file["status"] == "unsafe"
        with pytest.raises(BundleError) as reuse_file_err:
            publish_bundle(
                dirws,
                [".podway/procedures"],
                ".podway/procedures",
                base_raw,
                binding,
                qualify=check,
                native_identity=identity,
                generation=3,
                group_source=group_raw,
                workspace_kind="directory",
            )
        assert reuse_file_err.value.code == "unsafe"
    finally:
        os.chmod(bundle_dir / "procedure.yaml", 0o600)

    os.chmod(bundle_dir, 0o755)
    try:
        bad_dir = resolve_bundle(
            dirws,
            [".podway/procedures"],
            key,
            native_identity=identity,
            generation=3,
            workspace_kind="directory",
        )
        assert bad_dir["status"] == "unsafe"
    finally:
        os.chmod(bundle_dir, 0o700)

    # DIRWS root chmod'd to 0755 after publish is refused by resolve_bundle (M1).
    os.chmod(dirws, 0o755)
    try:
        with pytest.raises(BundleError, match="strict 0700") as root_mode_err:
            resolve_bundle(
                dirws,
                [".podway/procedures"],
                key,
                native_identity=identity,
                generation=3,
                workspace_kind="directory",
            )
        assert root_mode_err.value.code == "unsafe"
    finally:
        os.chmod(dirws, 0o700)

    # Bounded non-blocking flock contention returns typed workspace-busy error (M1).
    holder_fd = os.open(dirws, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        fcntl.flock(holder_fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        with (
            pytest.raises(BundleError) as busy_err,
            publication_lock(dirws, workspace_kind="directory", lock_timeout=0.05),
        ):
            pass
        assert busy_err.value.code == "workspace-busy"
    finally:
        os.close(holder_fd)

    # Inside an enclosing .git directory is refused fail-closed.
    git_repo = tmp_path / "git-repo"
    git_repo.mkdir()
    (git_repo / ".git").mkdir()
    nested = git_repo / "sub"
    nested.mkdir()
    with (
        pytest.raises(BundleError) as git_err,
        publication_lock(nested, workspace_kind="directory"),
    ):
        pass
    assert git_err.value.code == "WORKSPACE_PATH_UNSAFE"


def test_multi_repo_provenance_separation_and_fail_closed_guards(tmp_path):
    dirws = tmp_path / "dirws" / "INIT-060"
    dirws.mkdir(parents=True, mode=0o700)
    repo_a = tmp_path / "repo-server"
    repo_b = tmp_path / "repo-client"
    repo_a.mkdir()
    repo_b.mkdir()
    sha_a = "a" * 40
    sha_b = "b" * 40
    ev_digest = "sha256:" + "1" * 64

    provenance = normalize_repository_provenance(
        [
            {
                "repository": str(repo_b),
                "head_sha": sha_b,
                "epic_id": "EPIC-012",
                "evidence": [
                    {
                        "repository": str(repo_b),
                        "path": "evidence/aquarium/tier1.json",
                        "sha256": ev_digest,
                    }
                ],
            },
            {
                "repository": str(repo_a),
                "head_sha": sha_a,
                "epic_id": "EPIC-011",
                "commits": ["c" * 40, sha_a],
                "evidence": [
                    {
                        "path": "evidence/aquarium/server-tier1.json",
                        "sha256": ev_digest,
                    }
                ],
            },
        ],
        dirws_workspace=dirws,
    )
    assert provenance["schema"] == MULTI_REPO_PROVENANCE_SCHEMA
    assert list(provenance["repositories"].keys()) == sorted(
        [str(repo_a.resolve()), str(repo_b.resolve())]
    )
    assert provenance["repositories"][str(repo_a.resolve())]["epic_id"] == "EPIC-011"
    assert provenance["repositories"][str(repo_b.resolve())]["head_sha"] == sha_b

    # Rejects cross-repo evidence mixing.
    with pytest.raises(BundleError) as mix_err:
        normalize_repository_provenance(
            [
                {
                    "repository": str(repo_a),
                    "head_sha": sha_a,
                    "epic_id": "EPIC-011",
                    "evidence": [{"repository": str(repo_b), "path": "notes.json"}],
                }
            ],
            dirws_workspace=dirws,
        )
    assert mix_err.value.code == "unsafe"

    # Rejects path escaping repository root, raw '..' symlink-collapse bypass, and .aquarium references (M2).
    repo_b_sub = repo_b / "sub"
    repo_b_sub.mkdir()
    (repo_b / "tier1.json").write_text('{"repo": "b"}\n')
    (repo_a / "link").symlink_to(repo_b_sub)
    for bad_path in (
        "../repo-client/leak.json",
        "link/../tier1.json",
        ".aquarium/state.json",
    ):
        with pytest.raises(BundleError) as path_err:
            normalize_repository_provenance(
                [
                    {
                        "repository": str(repo_a),
                        "head_sha": sha_a,
                        "epic_id": "EPIC-011",
                        "evidence": [{"path": bad_path}],
                    }
                ],
                dirws_workspace=dirws,
            )
        assert path_err.value.code == "unsafe"

    # Rejects duplicate repository entries.
    with pytest.raises(BundleError) as dup_err:
        normalize_repository_provenance(
            [
                {
                    "repository": str(repo_a),
                    "head_sha": sha_a,
                    "epic_id": "EPIC-011",
                    "evidence": [],
                },
                {
                    "repository": str(repo_a),
                    "head_sha": sha_b,
                    "epic_id": "EPIC-013",
                    "evidence": [],
                },
            ]
        )
    assert dup_err.value.code == "ambiguous"

    # Rejects overlapping DIRWS workspace and participating Git repository.
    with pytest.raises(BundleError) as overlap_err:
        normalize_repository_provenance(
            [
                {
                    "repository": str(dirws),
                    "head_sha": sha_a,
                    "epic_id": "EPIC-011",
                    "evidence": [],
                }
            ],
            dirws_workspace=dirws,
        )
    assert overlap_err.value.code == "unsafe"

    # Rejects nested/overlapping participating repositories (M2).
    nested_repo = repo_a / "sub-repo"
    nested_repo.mkdir()
    with pytest.raises(BundleError, match="overlap or nest") as nest_err:
        normalize_repository_provenance(
            [
                {
                    "repository": str(repo_a),
                    "head_sha": sha_a,
                    "epic_id": "EPIC-011",
                    "evidence": [],
                },
                {
                    "repository": str(nested_repo),
                    "head_sha": sha_b,
                    "epic_id": "EPIC-012",
                    "evidence": [],
                },
            ]
        )
    assert nest_err.value.code == "unsafe"

    # Rejects symlink escape from repo A into repo B or outside repo A (M2).
    secret_b = repo_b / "secret.json"
    secret_b.write_text("{}")
    escape_link = repo_a / "ev-link.json"
    escape_link.symlink_to(secret_b)
    with pytest.raises(BundleError, match="symlink") as sym_err:
        normalize_repository_provenance(
            [
                {
                    "repository": str(repo_a),
                    "head_sha": sha_a,
                    "epic_id": "EPIC-011",
                    "evidence": [{"path": "ev-link.json"}],
                }
            ]
        )
    assert sym_err.value.code == "unsafe"

    # Rejects symlink leaf for repository root (M2).
    repo_link = tmp_path / "repo-link"
    repo_link.symlink_to(repo_a)
    with pytest.raises(BundleError, match="symlink") as rlink_err:
        normalize_repository_provenance(
            [
                {
                    "repository": str(repo_link),
                    "head_sha": sha_a,
                    "epic_id": "EPIC-011",
                    "evidence": [],
                }
            ]
        )
    assert rlink_err.value.code == "unsafe"


def _setup_archived_validation_scenario(
    tmp_path,
    monkeypatch,
    *,
    owner="epic-handler",
    active_state="absent",
    mutation=None,
):
    from test_adaptive_recovery_matrix_unit import retained_pair_case

    client, qualification, observed, retained = retained_pair_case(
        tmp_path, "validation", f"{owner}-validation", owner
    )
    assignment, packet = qualification["assignment"], qualification["v3_runtime"]
    work = assignment["work"]
    epic_id = "EPIC-010"
    work.update(epic=epic_id, task=None)
    plan = "Approved Epic A member plan"
    assignment["target"]["plan"] = plan

    goal_record = installed_package(f"adaptive/reusable/{owner}-goal-v3.yaml")
    _, _, goal_binding = read_pair_package(goal_record)
    goal_base_key, goal_group_key = pair_key(goal_binding)

    archived_session = str(uuid4())
    other_epic_session = str(uuid4())
    group_execution = str(uuid4())
    member_task = "TASK-101"
    members = [{"task": member_task, "scope": "substantive"}]
    scoped_work = execution.work_identity(assignment)
    approval = {
        "source": "user",
        "decision": "approved",
        "plan": plan,
        "work": scoped_work,
        "members": members,
    }
    assignment["authority"]["user_directions"] = [approval]

    def pin(name, body):
        raw = canonical_json(body)
        target = tmp_path / name
        target.write_bytes(raw)
        return {
            "path": name,
            "media_type": "application/json",
            "sha256": sha256(raw),
            "bytes": len(raw),
        }

    workspace = observed["workspace"]
    archived_terminal_obs = copy.deepcopy(observed)
    archived_terminal_obs.update(
        base=dict(zip(("id", "version", "digest"), goal_base_key, strict=True)),
        lifecycle="completed",
        goal={"outcome": "achieved"},
        lifecycle_guidance={"current_terminal_disposition": True},
    )
    archived_terminal_obs["cursor"]["session"] = archived_session
    archived_terminal_obs["cursor"]["session_revision"] = 5
    archived_terminal_obs["cursor"]["goal_revision"] = 1
    archived_terminal_obs["cursor"]["selected_group"] = None
    archived_terminal_obs["selection"] = None
    archived_cursor = copy.deepcopy(archived_terminal_obs["cursor"])
    roster_group_execution = (
        str(uuid4())
        if mutation == "roster-group-execution-mismatch"
        else group_execution
    )

    commit_sha = "1" * 40
    receipt = {
        "task": member_task,
        "epic": "EPIC-999" if mutation == "wrong-epic" else epic_id,
        "workflow": work["workflow_owner"],
        "reconciled_diff": True,
        "reconciled_identity": True,
        "commit": commit_sha,
        "parent": "2" * 40,
        "tree": "3" * 40,
    }
    commit_pin = pin("commit.json", receipt)
    native_workspace = {"uuid": workspace}
    if mutation == "bad-disposition":
        disposition_payload = {
            "kind": "abandoned",
            "reason": "Abandoned without handoff",
        }
    else:
        disposition_payload = {
            "kind": "handed_off",
            "reference": "other-commit.json"
            if mutation == "bad-reference"
            else commit_pin["path"],
            "summary": "Verified Epic A final member",
        }
    handoff = {
        "schema": "podway.output/v4",
        "command": "session.terminal_disposition",
        "workspace": native_workspace,
        "result": {
            "schema": "podway.terminal-disposition-result/v2",
            "session_id": archived_session,
            "session_revision": archived_cursor["session_revision"] + 1,
            "disposition": disposition_payload,
        },
    }
    packet["handler_member_roster"] = pin(
        "roster.json",
        {
            "plan": plan,
            "work": scoped_work,
            "members": [
                {
                    **members[0],
                    "group_execution": roster_group_execution,
                    "terminal": pin(
                        "terminal.json",
                        {
                            "schema": "podway.output/v4",
                            "command": "session.observe",
                            "workspace": native_workspace,
                            "result": archived_terminal_obs,
                        },
                    ),
                    "disposition": pin("disposition.json", handoff),
                    "commit": commit_pin,
                }
            ],
        },
    )
    packet["validation_predecessor"] = {
        "archived": True,
        "cursor": archived_cursor,
        "approval": "approved-start",
        "task": "TASK-999" if mutation == "wrong-task" else member_task,
        "disposition_request": disposition_request(
            "session.terminal_disposition",
            workspace,
            "handed-off",
            archived_cursor,
            disposition_payload,
        ).pending(),
    }

    if active_state == "absent":
        active_obs = None
        expected_cursor = None
        start_data = {"title": "Epic A Validation", "existing": "absent"}
        consent = None
    elif active_state == "other-epic-disposed":
        active_obs = copy.deepcopy(archived_terminal_obs)
        active_obs["cursor"]["session"] = other_epic_session
        active_obs["cursor"]["session_revision"] = 4
        active_obs["mutation_templates"] = [
            {
                "command": "session.start",
                "authority": "optimistic_concurrency_only",
                "preconditions": {
                    key: value
                    for key, value in active_obs["cursor"].items()
                    if key != "session"
                },
            }
        ]
        expected_cursor = copy.deepcopy(active_obs["cursor"])
        start_data = {"title": "Epic A Validation", "existing": "archive-disposed"}
        consent = {
            "source": "user",
            "reference": "approved-start",
            "expected": {
                "workspace_uuid": workspace,
                "cursor": expected_cursor,
                "bundle_id": retained["bundle_id"],
                "operation": None,
            },
            "input_digest": sha256(canonical_json(start_data)),
        }
    elif active_state == "other-epic-cancelled":
        active_obs = copy.deepcopy(archived_terminal_obs)
        active_obs["lifecycle"] = "cancelled"
        active_obs["cursor"]["session"] = other_epic_session
        active_obs["cursor"]["session_revision"] = 4
        active_obs["mutation_templates"] = [
            {
                "command": "session.start",
                "authority": "optimistic_concurrency_only",
                "preconditions": {
                    key: value
                    for key, value in active_obs["cursor"].items()
                    if key != "session"
                },
            }
        ]
        expected_cursor = copy.deepcopy(active_obs["cursor"])
        start_data = {"title": "Epic A Validation", "existing": "archive-disposed"}
        consent = {
            "source": "user",
            "reference": "approved-start",
            "expected": {
                "workspace_uuid": workspace,
                "cursor": expected_cursor,
                "bundle_id": retained["bundle_id"],
                "operation": None,
            },
            "input_digest": sha256(canonical_json(start_data)),
        }
    elif active_state == "running-replace":
        active_obs = copy.deepcopy(archived_terminal_obs)
        active_obs["base"] = dict(
            zip(("id", "version", "digest"), retained["base_key"], strict=True)
        )
        active_obs["selection"] = {
            "execution": group_execution,
            "definition_digest": retained["group_key"][2],
        }
        active_obs["lifecycle"] = "running"
        active_obs["cursor"]["session"] = other_epic_session
        active_obs["cursor"]["session_revision"] = 4
        active_obs["cursor"]["selected_group"] = group_execution
        if active_obs["cursor"].get("attempt") is not None:
            active_obs["cursor"]["attempt"]["session"] = other_epic_session
            active_obs["cursor"]["attempt"]["base_digest"] = retained["base_key"][2]
        expected_cursor = copy.deepcopy(active_obs["cursor"])
        start_data = {
            "title": "Epic A Validation",
            "successor_bundle_id": retained["bundle_id"],
            "reason": "Attempt illegal start_replace on Validation",
        }
        consent = {
            "source": "user",
            "reference": "approved-start",
            "expected": {
                "workspace_uuid": workspace,
                "cursor": expected_cursor,
                "bundle_id": retained["bundle_id"],
                "operation": None,
            },
            "input_digest": sha256(canonical_json(start_data)),
        }
    elif active_state == "same-session-active":
        active_obs = copy.deepcopy(archived_terminal_obs)
        active_obs["mutation_templates"] = [
            {
                "command": "session.start",
                "authority": "optimistic_concurrency_only",
                "preconditions": {
                    key: value
                    for key, value in active_obs["cursor"].items()
                    if key != "session"
                },
            }
        ]
        expected_cursor = copy.deepcopy(active_obs["cursor"])
        start_data = {"title": "Epic A Validation", "existing": "archive-disposed"}
        consent = {
            "source": "user",
            "reference": "approved-start",
            "expected": {
                "workspace_uuid": workspace,
                "cursor": expected_cursor,
                "bundle_id": retained["bundle_id"],
                "operation": None,
            },
            "input_digest": sha256(canonical_json(start_data)),
        }
    else:
        raise AssertionError(active_state)

    expected = {
        "workspace_uuid": workspace,
        "cursor": expected_cursor,
        "bundle_id": retained["bundle_id"],
        "operation": None,
    }
    operation_command = (
        "session.start_replace"
        if active_state == "running-replace"
        else "session.start"
    )
    operation = {
        "schema": "aquarium.adaptive-apply-input/v1",
        "command": operation_command,
        "input": start_data,
        "idempotency_key": "start-validation-archived",
        "expected": expected,
    }
    packet["authorizations"] = [
        {
            "source": "user",
            "reference": "approved-start",
            "expected": expected,
            "input_digest": sha256(canonical_json(start_data)),
            "command": operation_command,
            "consumed": False,
            "members": [member_task],
        }
    ]

    if active_obs is None:

        def observe_absent(**_):
            raise BundleError("SESSION_NOT_FOUND", "No active session")

        client.observe = observe_absent
    else:
        client.observe = lambda **_: copy.deepcopy(active_obs)

    def group_show(session, group, **fence):
        assert session == archived_session
        assert group == roster_group_execution
        assert fence == {"if_workspace_uuid": workspace, "archived": True}
        closure_cause = "replan" if mutation == "closure-replan" else "completion"
        group_goal_revision = (
            True
            if mutation == "goal-revision-bool"
            else archived_cursor["goal_revision"] + 1
            if mutation == "group-goal-revision-mismatch"
            else archived_cursor["goal_revision"]
        )
        return {
            "workspace": workspace,
            "session": session,
            "session_revision": archived_cursor["session_revision"] + 2,
            "truncated": False,
            "next_page_token": None,
            "group": {
                "base_digest": goal_base_key[2],
                "goal_revision": group_goal_revision,
                "closure": {"cause": closure_cause},
                "summary": {
                    "execution": group_execution,
                    "outcome": "completed",
                    "closure_cause": closure_cause,
                    "definition_digest": goal_group_key[2],
                },
            },
        }

    client.group_show = group_show

    def archive_show(self, ws, session, *, history_before=None):
        assert ws == workspace and session == archived_session
        if mutation == "missing-archive":
            raise BundleError("SESSION_NOT_FOUND", "Archived session not found")
        obs = copy.deepcopy(archived_terminal_obs)
        obs["cursor"]["session_revision"] = archived_cursor["session_revision"] + 2
        obs["lifecycle_guidance"]["activity"] = "archived"
        if mutation == "archived-not-achieved":
            obs["goal"]["outcome"] = "not_achieved"
        if mutation == "archived-cancelled":
            obs["lifecycle"] = "cancelled"
        if mutation == "goal-revision-mismatch":
            obs["cursor"]["goal_revision"] = archived_cursor["goal_revision"] + 1
        if mutation == "selected-group-mismatch":
            other_group = str(uuid4())
            obs["cursor"]["selected_group"] = other_group
            obs["selection"] = {"execution": other_group}
        return {
            "archive": {"session_id": archived_session},
            "observation": obs,
            "disposition": disposition_payload,
        }

    monkeypatch.setattr(NativeRuntimeClient, "archive_show", archive_show)
    monkeypatch.setattr(NativeRuntimeClient, "outcome", lambda self, native: handoff)
    monkeypatch.setattr(
        NativeRuntimeClient,
        "first_start_snapshot",
        lambda self, ws, prepared_session=None: {
            "workspace": ws,
            "sequence": 7,
            "archive_count": 1,
            "archive_truncated": False,
            "archive_ids": [archived_session],
        },
    )
    if owner == "epic-squad":
        monkeypatch.setattr(
            adaptive_squad, "scoped_squad_planning_approval", lambda *_: approval
        )
        monkeypatch.setattr(
            execution,
            "handler_early_ee",
            lambda *args, **kwargs: {"approval": approval},
        )
    monkeypatch.setattr(execution, "scoped_settlement", lambda *args: "settled")
    monkeypatch.setattr(
        execution,
        "scoped_journal_location",
        lambda *args, **kwargs: (tmp_path / "pending", "request.json"),
    )
    monkeypatch.setattr(
        execution,
        "scoped_store_lock",
        lambda *args, **kwargs: nullcontext(lambda: None),
    )
    monkeypatch.setattr(
        execution,
        "handler_git",
        lambda repo, command, *args: (commit_sha + "\n").encode(),
    )
    if mutation == "unverified-commit":

        def bad_git_identity(*_args, **_kwargs):
            raise BundleError("not-established", "Commit identity mismatch")

        monkeypatch.setattr(execution, "handler_member_git_identity", bad_git_identity)
    else:
        monkeypatch.setattr(
            execution, "handler_member_git_identity", lambda *args, **kwargs: None
        )

    sent = []

    class ReachedNativeMutation(Exception):
        pass

    def submit(self, native):
        sent.append(native)
        raise ReachedNativeMutation

    monkeypatch.setattr(NativeRuntimeClient, "execute", submit)
    return owner, qualification, client, operation, consent, sent, ReachedNativeMutation


@pytest.mark.parametrize("owner", ["epic-handler", "epic-squad"])
@pytest.mark.parametrize("active_state", ["absent", "other-epic-disposed"])
def test_archived_predecessor_validation_start_admits_verified_proof(
    tmp_path, monkeypatch, owner, active_state
):
    owner, qualification, client, operation, consent, sent, reached = (
        _setup_archived_validation_scenario(
            tmp_path, monkeypatch, owner=owner, active_state=active_state
        )
    )
    with pytest.raises(reached):
        scoped_apply(
            tmp_path,
            ["definitions"],
            owner,
            qualification,
            client,
            operation,
            consent=consent,
        )
    assert len(sent) == 1 and sent[0].command == "session.start"


@pytest.mark.parametrize(
    ("active_state", "mutation", "expected_match"),
    [
        ("absent", "missing-archive", "Archived session not found"),
        ("absent", "bad-disposition", "substantive member is unfinished"),
        ("absent", "bad-reference", "substantive member is unfinished"),
        ("absent", "wrong-epic", "substantive member is unfinished"),
        ("absent", "wrong-task", "Archived Validation predecessor lacks exact pinned"),
        (
            "absent",
            "archived-not-achieved",
            "Archived Validation predecessor lacks verified completed handed_off proof",
        ),
        (
            "absent",
            "archived-cancelled",
            "Archived Validation predecessor lacks verified completed handed_off proof",
        ),
        (
            "absent",
            "goal-revision-mismatch",
            "Archived Validation predecessor lacks verified completed handed_off proof",
        ),
        (
            "absent",
            "group-goal-revision-mismatch",
            "Member roster Group differs from the registered v3 Goal pair",
        ),
        (
            "absent",
            "goal-revision-bool",
            "Member roster Group differs from the registered v3 Goal pair",
        ),
        (
            "absent",
            "closure-replan",
            "Member roster Group differs from the registered v3 Goal pair",
        ),
        (
            "absent",
            "selected-group-mismatch",
            "Archived Validation predecessor lacks verified completed handed_off proof",
        ),
        (
            "absent",
            "roster-group-execution-mismatch",
            "Member roster Group differs from the registered v3 Goal pair",
        ),
        ("absent", "unverified-commit", "Commit identity mismatch"),
        (
            "other-epic-cancelled",
            None,
            "Archived Validation predecessor lacks exact pinned",
        ),
        (
            "running-replace",
            None,
            "Validation start cannot replace a running session via start_replace",
        ),
        (
            "same-session-active",
            None,
            "Archived Validation predecessor lacks exact pinned",
        ),
    ],
)
def test_archived_predecessor_validation_start_fails_closed_on_invalid_proof(
    tmp_path, monkeypatch, active_state, mutation, expected_match
):
    owner, qualification, client, operation, consent, sent, _ = (
        _setup_archived_validation_scenario(
            tmp_path,
            monkeypatch,
            owner="epic-handler",
            active_state=active_state,
            mutation=mutation,
        )
    )
    with pytest.raises(BundleError, match=expected_match):
        scoped_apply(
            tmp_path,
            ["definitions"],
            owner,
            qualification,
            client,
            operation,
            consent=consent,
        )
    assert sent == []


def _initiative_pair_payload(tmp_path):
    base_raw, group_raw, binding, _ = initiative_pair()
    base = native_document(base_raw, BASE_V3)
    group = native_document(group_raw, GROUP_V1)
    structural = qualify(base, binding, group=group)
    assert structural["status"] == "compatible", structural["issues"]
    base_key, group_key = pair_key(binding)
    bundle_id = definition_id(binding)
    return {
        "bundle_id": bundle_id,
        "binding": binding,
        "base_key": base_key,
        "group_key": group_key,
        "base_path": tmp_path
        / ".podway/procedures/.local"
        / bundle_id
        / "procedure.yaml",
        "graph": {
            "documents": {"base": base, "group": group},
            "structural": structural,
        },
    }


def _make_evidence_row(scope, node, item, value):
    detail = {
        "item": item,
        "source": {"scope": scope, **({"node": node} if node else {})},
    }
    return {"detail": detail, "value": value}


def test_initiative_master_final_acceptance_requires_user_authority_and_closeout_flow(
    tmp_path, monkeypatch
):
    """H1 + H2: master-final-acceptance enforces user authority; achieved -> closeout succeeds."""
    pair = _initiative_pair_payload(tmp_path)
    workspace = str(uuid4())
    session_id = str(uuid4())
    group_exec = str(uuid4())
    base_digest = pair["base_key"][2]

    mfa_attempt = {
        "session": session_id,
        "base_digest": base_digest,
        "scope": {"kind": "base"},
        "node": "master-final-acceptance",
        "attempt_id": "mfa-1",
    }
    mfa_cursor = {
        "session": session_id,
        "session_revision": 8,
        "selected_group": group_exec,
        "attempt": mfa_attempt,
    }
    mfa_obs = {
        "workspace": workspace,
        "workspace_sequence": 10,
        "base": dict(zip(("id", "version", "digest"), pair["base_key"], strict=True)),
        "lifecycle": "running",
        "cursor": mfa_cursor,
        "goal": {"outcome": None, "revision": 1},
        "selection": {
            "group_execution_id": group_exec,
            "definition_digest": pair["group_key"][2],
        },
        "guidance": {
            "placement": {
                "id": "master-final-acceptance",
                "use": "master-final-acceptance",
            },
            "definition": pair["graph"]["documents"]["base"]["node_definitions"][
                "master-final-acceptance"
            ],
            "allowed_option_ids": ["approved", "stopped"],
            "replan_option_ids": ["changes-requested", "replan-requested"],
        },
        "mutation_templates": [
            {
                "command": "session.decide",
                "authority": "optimistic_concurrency_only",
                "preconditions": {
                    k: v for k, v in mfa_cursor.items() if k != "session"
                },
            },
            {
                "command": "group.replan",
                "authority": "optimistic_concurrency_only",
                "preconditions": {
                    k: v for k, v in mfa_cursor.items() if k != "session"
                },
            },
        ],
    }
    mfa_op_digest = pair["graph"]["structural"]["operations"][
        "base/master-final-acceptance"
    ]["digest"]
    mfa_expected = {
        "workspace_uuid": workspace,
        "cursor": mfa_cursor,
        "bundle_id": pair["bundle_id"],
        "operation": {"node": "base/master-final-acceptance", "digest": mfa_op_digest},
    }
    decide_input = {
        "option": "approved",
        "reason": "Master accepted Initiative outcomes",
    }
    decide_request = {
        "schema": "aquarium.adaptive-apply-input/v1",
        "command": "session.decide",
        "expected": mfa_expected,
        "idempotency_key": "decide-mfa",
        "input": decide_input,
    }
    valid_artifact = {
        "kind": "artifact",
        "location_kind": "local_path",
        "location": "acceptance.json",
        "digest": "sha256:" + "a" * 64,
        "size_bytes": 32,
        "media_type": "application/json",
    }
    full_evidence = [
        _make_evidence_row(
            "local",
            "initiative-result-basis",
            "master-acceptance-direction",
            {"kind": "choice", "value": "approved"},
        ),
        _make_evidence_row(
            "local",
            "initiative-result-basis",
            "acceptance-binding",
            {"kind": "choice", "value": "exact"},
        ),
        _make_evidence_row(
            "local", "initiative-result-basis", "acceptance-evidence", valid_artifact
        ),
    ]
    client = SimpleNamespace(repository=tmp_path, workspace_kind="directory")
    monkeypatch.setattr(execution, "scoped_settlement", lambda *args: "settled")
    monkeypatch.setattr(execution, "scoped_evidence", lambda *args: list(full_evidence))

    # H1 negative: Coordinator-only authorization on master-final-acceptance (approved) is rejected.
    coord_packet = {
        "candidate": "init-candidate-sha",
        "authorizations": [
            {
                "command": "session.decide",
                "expected": mfa_expected,
                "input_digest": sha256(canonical_json(decide_input)),
                "source": "coordinator",
                "reference": "coord-only",
                "consumed": False,
            }
        ],
    }
    with pytest.raises(BundleError) as coord_err:
        scoped_build_request(
            client, mfa_obs, pair, None, {}, coord_packet, decide_request, None
        )
    assert coord_err.value.code == "authority-required"

    # H1 negative: Coordinator-only replan on master-final-acceptance is also rejected.
    replan_input = {"option": "replan-requested", "reason": "Replan Initiative"}
    replan_req = {
        "schema": "aquarium.adaptive-apply-input/v1",
        "command": "group.replan",
        "expected": mfa_expected,
        "idempotency_key": "replan-mfa",
        "input": replan_input,
    }
    mfa_obs["remaining_activations"] = 1
    coord_replan_packet = {
        "candidate": "init-candidate-sha",
        "working_copy_basis": {
            "descriptor": "dirws",
            "digest": "sha256:" + "b" * 64,
        },
        "authorizations": [
            {
                "command": "group.replan",
                "expected": mfa_expected,
                "input_digest": sha256(canonical_json(replan_input)),
                "source": "coordinator",
                "scope": "in-scope",
                "reference": "coord-replan",
                "consumed": False,
            }
        ],
    }
    with pytest.raises(BundleError) as replan_err:
        scoped_build_request(
            client, mfa_obs, pair, None, {}, coord_replan_packet, replan_req, None
        )
    assert replan_err.value.code == "authority-required"

    # H1 negative: source == "user" without recorded acceptance-evidence artifact is rejected.
    user_packet = {
        "candidate": "init-candidate-sha",
        "authorizations": [
            {
                "command": "session.decide",
                "expected": mfa_expected,
                "input_digest": sha256(canonical_json(decide_input)),
                "source": "user",
                "reference": "master-final-ok",
                "consumed": False,
            }
        ],
    }
    monkeypatch.setattr(
        execution, "scoped_evidence", lambda *args: list(full_evidence[:-1])
    )
    with pytest.raises(BundleError, match="user approval evidence"):
        scoped_build_request(
            client, mfa_obs, pair, None, {}, user_packet, decide_request, None
        )

    # H1 positive: source == "user" + exact acceptance-evidence passes master-final-acceptance.
    monkeypatch.setattr(execution, "scoped_evidence", lambda *args: list(full_evidence))
    built_mfa, _ = scoped_build_request(
        client, mfa_obs, pair, None, {}, user_packet, decide_request, None
    )
    assert built_mfa.command == "session.decide"

    # H2: Full master-final-acceptance -> assess-goal (achieved) -> closeout (session.complete).
    assess_attempt = {
        "session": session_id,
        "base_digest": base_digest,
        "scope": {"kind": "base"},
        "node": "assess-goal",
        "attempt_id": "ag-1",
    }
    assess_cursor = {
        "session": session_id,
        "session_revision": 9,
        "selected_group": group_exec,
        "attempt": assess_attempt,
    }
    assess_obs = {
        **mfa_obs,
        "cursor": assess_cursor,
        "guidance": {
            "placement": {"id": "assess-goal", "use": "assess-goal"},
            "definition": pair["graph"]["documents"]["base"]["node_definitions"][
                "assess-goal"
            ],
            "allowed_option_ids": ["achieved", "not-achieved", "superseded"],
        },
        "mutation_templates": [
            {
                "command": "session.decide",
                "authority": "optimistic_concurrency_only",
                "preconditions": {
                    k: v for k, v in assess_cursor.items() if k != "session"
                },
            }
        ],
    }
    assess_op_digest = pair["graph"]["structural"]["operations"]["base/assess-goal"][
        "digest"
    ]
    assess_expected = {
        "workspace_uuid": workspace,
        "cursor": assess_cursor,
        "bundle_id": pair["bundle_id"],
        "operation": {"node": "base/assess-goal", "digest": assess_op_digest},
    }
    assess_input = {"option": "achieved", "reason": "Initiative goal achieved"}
    assess_req = {
        "schema": "aquarium.adaptive-apply-input/v1",
        "command": "session.decide",
        "expected": assess_expected,
        "idempotency_key": "decide-assess-goal",
        "input": assess_input,
    }
    assess_packet = {
        "candidate": "init-candidate-sha",
        "authorizations": [
            {
                "command": "session.decide",
                "expected": assess_expected,
                "input_digest": sha256(canonical_json(assess_input)),
                "source": "coordinator",
                "reference": "assess-achieved",
                "consumed": False,
            }
        ],
    }
    built_ag, _ = scoped_build_request(
        client, assess_obs, pair, None, {}, assess_packet, assess_req, None
    )
    assert built_ag.command == "session.decide"

    # Now closeout (record-only, achieved) recognizes master-final-acceptance approval.
    closeout_attempt = {
        "session": session_id,
        "base_digest": base_digest,
        "scope": {"kind": "base"},
        "node": "closeout",
        "attempt_id": "cl-1",
    }
    closeout_cursor = {
        "session": session_id,
        "session_revision": 10,
        "selected_group": group_exec,
        "attempt": closeout_attempt,
    }
    closeout_obs = {
        **mfa_obs,
        "cursor": closeout_cursor,
        "goal": {"outcome": "achieved", "revision": 1},
        "guidance": {
            "placement": {"id": "closeout", "use": "closeout"},
            "definition": pair["graph"]["documents"]["base"]["node_definitions"][
                "closeout"
            ],
            "ready": True,
        },
        "mutation_templates": [
            {
                "command": "session.complete",
                "authority": "optimistic_concurrency_only",
                "preconditions": {
                    k: v for k, v in closeout_cursor.items() if k != "session"
                },
            }
        ],
    }
    closeout_op_digest = pair["graph"]["structural"]["operations"]["base/closeout"][
        "digest"
    ]
    closeout_expected = {
        "workspace_uuid": workspace,
        "cursor": closeout_cursor,
        "bundle_id": pair["bundle_id"],
        "operation": {"node": "base/closeout", "digest": closeout_op_digest},
    }
    closeout_req = {
        "schema": "aquarium.adaptive-apply-input/v1",
        "command": "session.complete",
        "expected": closeout_expected,
        "idempotency_key": "complete-closeout",
        "input": {},
    }
    effect_approval = {
        "decision_attempt": mfa_attempt,
        "active_attempt": closeout_attempt,
        "option": "approved",
        "trace": [mfa_attempt, assess_attempt, closeout_attempt],
    }
    closeout_packet = {
        "candidate": "init-candidate-sha",
        "effect_receipts": [],
        "effect_approval": effect_approval,
        "no_effect": {
            "approval": effect_approval,
            "candidate": "init-candidate-sha",
            "reference": "master-final-ok",
            "outstanding": [],
        },
        "authorizations": [
            {
                "command": "session.complete",
                "expected": closeout_expected,
                "input_digest": sha256(canonical_json({})),
                "source": "coordinator",
                "reference": "closeout-record-only",
                "consumed": False,
            }
        ],
    }

    def verbose_status(**_kwargs):
        return {"observation": copy.deepcopy(closeout_obs)}

    def history_attempts(session, digest, **_kwargs):
        assert session == session_id and digest == base_digest
        return {
            "workspace": workspace,
            "session": session,
            "session_revision": closeout_cursor["session_revision"],
            "truncated": False,
            "next_page_token": None,
            "rows": [
                {
                    "attempt": mfa_attempt,
                    "validity": "valid",
                    "lifecycle": "completed",
                    "trace_sequence": 5,
                    "selected_group": group_exec,
                    "decision": {"option": "approved"},
                },
                {
                    "attempt": assess_attempt,
                    "validity": "valid",
                    "lifecycle": "completed",
                    "trace_sequence": 6,
                    "selected_group": group_exec,
                    "decision": {"option": "achieved"},
                },
                {
                    "attempt": closeout_attempt,
                    "validity": "valid",
                    "lifecycle": "running",
                    "trace_sequence": 7,
                    "selected_group": group_exec,
                },
            ],
        }

    client.verbose_status = verbose_status
    client.history_attempts = history_attempts
    built_cl, _ = scoped_build_request(
        client, closeout_obs, pair, None, {}, closeout_packet, closeout_req, None
    )
    assert built_cl.command == "session.complete"

    # H2 negative: missing effect_approval on achieved Initiative closeout is refused.
    bad_closeout_packet = copy.deepcopy(closeout_packet)
    bad_closeout_packet.pop("effect_approval")
    with pytest.raises(BundleError, match="Original Base effect approval is missing"):
        scoped_build_request(
            client,
            closeout_obs,
            pair,
            None,
            {},
            bad_closeout_packet,
            closeout_req,
            None,
        )


@pytest.mark.parametrize(
    ("decision_node", "chosen_option", "e2e_outcome", "execution_status", "allowed"),
    [
        ("decide-stage-completion", "stop-with-direction", None, "completed", False),
        ("decide-e2e-outcome", "stop-with-direction", "stopped", "completed", False),
        ("decide-e2e-outcome", "ready", "remediation-required", "completed", False),
        ("decide-stage-completion", "stop-with-direction", None, "stopped", True),
        ("decide-e2e-outcome", "stop-with-direction", "stopped", "stopped", True),
        ("decide-e2e-outcome", "ready", "pass", "completed", True),
    ],
)
def test_initiative_group_return_blocks_completed_after_stop_with_direction(
    tmp_path,
    monkeypatch,
    decision_node,
    chosen_option,
    e2e_outcome,
    execution_status,
    allowed,
):
    """H6: stopped Initiative Group cannot submit execution-status: completed."""
    pair = _initiative_pair_payload(tmp_path)
    workspace = str(uuid4())
    session_id = str(uuid4())
    group_exec = str(uuid4())
    base_digest = pair["base_key"][2]
    group_digest = pair["group_key"][2]

    terminal_attempt = {
        "session": session_id,
        "base_digest": base_digest,
        "scope": {
            "kind": "group",
            "group_execution_id": group_exec,
            "definition_digest": group_digest,
        },
        "node": "return-group-result",
        "attempt_id": "rgr-1",
    }
    cursor = {
        "session": session_id,
        "session_revision": 6,
        "selected_group": group_exec,
        "attempt": terminal_attempt,
    }
    obs = {
        "workspace": workspace,
        "workspace_sequence": 7,
        "base": dict(zip(("id", "version", "digest"), pair["base_key"], strict=True)),
        "lifecycle": "running",
        "cursor": cursor,
        "goal": {"outcome": None, "revision": 1},
        "guidance": {
            "placement": {"id": "return-group-result", "use": "return-group-result"},
            "definition": pair["graph"]["documents"]["group"]["node_definitions"][
                "return-group-result"
            ],
            "ready": True,
            "items": [
                {"item": "execution-status", "required": True, "satisfied": True},
                {"item": "repo-evidence", "required": True, "satisfied": True},
                {
                    "item": "e2e-verification",
                    "required": execution_status == "completed",
                    "satisfied": execution_status == "completed",
                },
                {"item": "unverified-carryover", "required": True, "satisfied": True},
                {
                    "item": "stop-evidence",
                    "required": execution_status == "stopped",
                    "satisfied": execution_status == "stopped",
                },
            ],
        },
        "mutation_templates": [
            {
                "command": "group.return",
                "authority": "optimistic_concurrency_only",
                "preconditions": {k: v for k, v in cursor.items() if k != "session"},
            }
        ],
    }
    op_digest = pair["graph"]["structural"]["operations"]["group/return-group-result"][
        "digest"
    ]
    expected = {
        "workspace_uuid": workspace,
        "cursor": cursor,
        "bundle_id": pair["bundle_id"],
        "operation": {"node": "group/return-group-result", "digest": op_digest},
    }
    request = {
        "schema": "aquarium.adaptive-apply-input/v1",
        "command": "group.return",
        "expected": expected,
        "idempotency_key": "return-init-group",
        "input": {},
    }
    packet = {
        "authorizations": [
            {
                "command": "group.return",
                "expected": expected,
                "input_digest": sha256(canonical_json({})),
                "source": "coordinator",
                "reference": "group-return-ok",
                "consumed": False,
            }
        ]
    }
    evidence_rows = []
    if e2e_outcome is not None:
        evidence_rows.append(
            _make_evidence_row(
                "local",
                "cross-project-e2e-and-remediation",
                "e2e-outcome",
                {"kind": "choice", "value": e2e_outcome},
            )
        )

    def history_attempts(session, digest, group_execution=None, **_kwargs):
        assert session == session_id
        assert digest == group_digest
        assert group_execution == group_exec
        return {
            "workspace": workspace,
            "session": session,
            "session_revision": cursor["session_revision"],
            "truncated": False,
            "next_page_token": None,
            "rows": [
                {
                    "attempt": {
                        "session": session_id,
                        "base_digest": base_digest,
                        "scope": terminal_attempt["scope"],
                        "node": decision_node,
                        "attempt_id": "dec-1",
                    },
                    "validity": "valid",
                    "lifecycle": "completed",
                    "trace_sequence": 4,
                    "decision": {"option": chosen_option},
                }
            ],
        }

    client = SimpleNamespace(
        repository=tmp_path,
        workspace_kind="directory",
        history_attempts=history_attempts,
    )
    monkeypatch.setattr(execution, "scoped_settlement", lambda *args: "settled")
    monkeypatch.setattr(execution, "scoped_evidence", lambda *args: evidence_rows)
    monkeypatch.setattr(
        execution,
        "scoped_current_values",
        lambda *_args: {"execution-status": execution_status},
    )

    if allowed:
        built, meta = scoped_build_request(
            client, obs, pair, None, {}, packet, request, None
        )
        assert built.command == "group.return"
        assert meta["execution_status"] == execution_status
    else:
        with pytest.raises(
            BundleError, match="Initiative Group cannot return completed"
        ):
            scoped_build_request(client, obs, pair, None, {}, packet, request, None)


def test_dirws_prepare_pair_and_retention_never_invoke_git(tmp_path, monkeypatch):
    """H4: prepare_pair + publish_bundle on DIRWS skips git and enforces 0700/0600."""
    base_raw, group_raw, binding, _ = initiative_pair()
    key = pair_key(binding)
    dirws = tmp_path / "dirws-prep"
    dirws.mkdir(mode=0o700)
    os.chmod(dirws, 0o700)
    req_file = dirws / "INIT-060.md"
    req_file.write_text("Complete Initiative verification\n")

    def forbid_git(*_args, **_kwargs):
        raise AssertionError("git must never run during DIRWS preparation/retention")

    monkeypatch.setattr(adaptive_bundles, "git", forbid_git)

    # First retain the known initiative pair under DIRWS so select() can reuse it.
    def identity(base_path, group_path):
        assert base_path.read_bytes() == base_raw
        assert group_path.read_bytes() == group_raw
        return key

    retained = publish_bundle(
        dirws,
        [".podway/procedures"],
        ".podway/procedures",
        base_raw,
        binding,
        qualify=lambda *_a, **_kw: None,
        native_identity=identity,
        generation=3,
        group_source=group_raw,
        workspace_kind="directory",
    )

    assignment = {
        "schema": "aquarium.assignment/v3",
        "role": "executor",
        "purpose": "Prepare Initiative procedure pair in DIRWS",
        "instructions": "Prepare verified Initiative pair without Git",
        "checkpoint": "plan",
        "procedure": None,
        "native": {"workspace_kind": "directory"},
        "evidence": [],
        "gaps": [],
        "deliverables": ["Prepared Initiative pair"],
        "work": {
            "repository": str(dirws),
            "roadmap": "docs/roadmap/README.md",
            "epic": "EPIC-060",
            "task": None,
            "workflow_owner": "aquarium:initiative-commander",
            "requirement_sources": [
                {
                    "id": "init-sot",
                    "path": "INIT-060.md",
                    "sha256": sha256(req_file.read_bytes()),
                }
            ],
        },
        "target": {
            "procedure_plan": {
                "generation": 3,
                "family": "initiative",
                "entrypoint": "initiative-commander",
                "mode": "prepare",
                "review": {"route": "not-applicable"},
                "discovery_roots": [".podway/procedures"],
                "effects": [
                    "work",
                    "evidence",
                    "assessment",
                    "control",
                    "finalization",
                ],
                "source_dispositions": {
                    "adaptive/reusable/initiative-v3.yaml": "Use exact retained DIRWS bundle.",
                },
                "candidates": [
                    {
                        "bundle": str(Path(retained["path"]).relative_to(dirws)),
                        "coverage": [
                            {
                                "criterion": "init-sot:whole",
                                "part": "whole",
                                "obligation": "base-initiative-assessment-proof",
                                "reason": "Covered by independent Initiative assessment and Master final acceptance",
                            }
                        ],
                        "reason": "Reuse verified initiative-v3 pair in DIRWS",
                    }
                ],
            }
        },
        "authority": {
            "allowed": ["prepare"],
            "excluded": ["commit"],
            "effects": ["work", "evidence", "assessment", "control", "finalization"],
            "review": {"route": "not-applicable"},
            "preparation": {
                "native_authoring": True,
                "roots": [".podway/procedures"],
                "write_root": ".podway/procedures",
            },
        },
        "success_criteria": ["Complete Initiative verification"],
    }

    class FakeDirwsPrepClient:
        generation = 3
        workspace_kind = "directory"
        repository = dirws

        def successor_identity(self):
            return {"version": "v0.2.20"}

        def preview_pair(self, base_path, group_path, *, installed=False):
            b_raw = Path(base_path).read_bytes()
            g_raw = Path(group_path).read_bytes()
            assert b_raw == base_raw and g_raw == group_raw
            return {
                "base": {
                    "key": key[0],
                    "source_sha256": sha256(b_raw),
                    "document": native_document(b_raw, BASE_V3),
                },
                "group": {
                    "key": key[1],
                    "source_sha256": sha256(g_raw),
                    "document": native_document(g_raw, GROUP_V1),
                },
            }

        def pair_identity(self, base_path, group_path):
            return identity(base_path, group_path)

    result = prepare_pair(
        dirws, assignment, FakeDirwsPrepClient(), workspace_kind="directory"
    )
    assert result["status"] == "prepared"
    cand_dir = Path(result["assignment"]["target"]["prepared_definition"]["path"])
    assert cand_dir.is_dir()
    assert not (cand_dir.parent / ".gitignore").exists()
    assert stat.S_IMODE(cand_dir.parent.stat().st_mode) == 0o700
    assert stat.S_IMODE(cand_dir.stat().st_mode) == 0o700
    for member in ("procedure.yaml", "group.yaml", "binding.json"):
        assert stat.S_IMODE((cand_dir / member).stat().st_mode) == 0o600

    # Reused .local bundle file chmod'd to 0644 is refused by prepare_pair on DIRWS (M1).
    reused_proc = Path(retained["path"]) / "procedure.yaml"
    os.chmod(reused_proc, 0o644)
    try:
        with pytest.raises(BundleError, match="strict 0600") as prep_mode_err:
            prepare_pair(
                dirws, assignment, FakeDirwsPrepClient(), workspace_kind="directory"
            )
        assert prep_mode_err.value.code == "unsafe"
    finally:
        os.chmod(reused_proc, 0o600)


@pytest.mark.parametrize(
    ("eval_outcome", "expect_approved", "expect_eval_not_achieved"),
    [
        ("achieved", True, False),
        ("not-achieved", False, True),
        ("superseded", False, True),
    ],
)
def test_initiative_v3_master_final_acceptance_guards_avoid_deadlock_on_negative_evaluation(
    eval_outcome, expect_approved, expect_eval_not_achieved
):
    """H8: master-final-acceptance never deadlocks when evaluator-final-outcome != achieved."""
    base_raw, _, _, _ = initiative_pair()
    base = native_document(base_raw, BASE_V3)
    mfa_def = base["node_definitions"]["master-final-acceptance"]
    mfa_graph = next(
        node
        for node in base["graph"]["nodes"]
        if node["id"] == "master-final-acceptance"
    )
    assert mfa_graph["routes"]["evaluation-not-achieved"] == {
        "to": "record-nonachievement",
        "effect": "advance",
    }

    evidence = {
        ("execution_result", None, "execution-status"): "completed",
        ("local", "initiative-result-basis", "master-acceptance-direction"): "approved",
        ("local", "initiative-result-basis", "acceptance-binding"): "exact",
        ("local", "initiative-result-basis", "scope-unchanged"): "in-scope",
        ("local", "initiative-assessment", "evaluator-final-outcome"): eval_outcome,
    }

    def option_enabled(option):
        for guard in option.get("guards", []):
            ev = guard["evidence"]
            actual = evidence[(ev["scope"], ev.get("node"), ev["item"])]
            if "equals" in guard and actual != guard["equals"]:
                return False
            if "not_equals" in guard and actual == guard["not_equals"]:
                return False
        return True

    enabled = {opt["id"] for opt in mfa_def["options"] if option_enabled(opt)}
    assert ("approved" in enabled) is expect_approved
    assert ("evaluation-not-achieved" in enabled) is expect_eval_not_achieved
    assert enabled, (
        "master-final-acceptance must always have at least one enabled route"
    )


def test_initiative_runtime_and_retention_refuse_git_worktree_targets(
    tmp_path, monkeypatch, capsys
):
    """H5: Initiative retention/runtime mutations refuse git_worktree fail-closed."""
    git_repo = tmp_path / "git-target"
    git_repo.mkdir()
    subprocess.run(["git", "init", "-q", str(git_repo)], check=True)
    req_file = git_repo / "INIT.md"
    req_file.write_text("Initiative\n")
    base_raw, group_raw, binding, _ = initiative_pair()
    proc_dir = git_repo / ".podway/procedures"
    proc_dir.mkdir(parents=True)
    (proc_dir / "base.yaml").write_bytes(base_raw)
    (proc_dir / "group.yaml").write_bytes(group_raw)
    (proc_dir / "binding.json").write_bytes(canonical_json(binding))

    workspace = str(uuid4())
    bundle_id = definition_id(binding)
    local_bundle = proc_dir / ".local" / bundle_id
    local_bundle.mkdir(parents=True)
    (local_bundle / "procedure.yaml").write_bytes(base_raw)
    (local_bundle / "group.yaml").write_bytes(group_raw)
    (local_bundle / "binding.json").write_bytes(canonical_json(binding))
    base_key, group_key = pair_key(binding)
    assignment = {
        "schema": "aquarium.assignment/v3",
        "role": "executor",
        "purpose": "Verify git_worktree refusal for Initiative runtime",
        "instructions": "Fail closed on git_worktree targets",
        "checkpoint": "plan",
        "procedure": None,
        "native": {"workspace": workspace},
        "evidence": [],
        "gaps": [],
        "deliverables": ["Initiative runtime refusal"],
        "work": {
            "repository": str(git_repo),
            "roadmap": "docs/roadmap/README.md",
            "epic": "EPIC-060",
            "task": None,
            "workflow_owner": "aquarium:initiative-commander",
            "requirement_sources": [
                {
                    "id": "init",
                    "path": "INIT.md",
                    "sha256": sha256(req_file.read_bytes()),
                }
            ],
        },
        "target": {
            "procedure_plan": {
                "generation": 3,
                "family": "initiative",
                "entrypoint": "initiative-commander",
                "mode": "prepare",
                "review": {"route": "not-applicable"},
                "discovery_roots": [".podway/procedures"],
            }
        },
        "authority": {
            "allowed": ["prepare"],
            "excluded": ["commit"],
            "review": {"route": "not-applicable"},
            "preparation": {
                "native_authoring": True,
                "roots": [".podway/procedures"],
                "write_root": ".podway/procedures",
            },
        },
        "success_criteria": ["Deliver Initiative"],
    }
    qualification = {
        "assignment": assignment,
        "v3_runtime": {
            "workspace": workspace,
            "bundle_id": bundle_id,
            "pairs": {
                bundle_id: {
                    "base_key": list(base_key),
                    "group_key": list(group_key),
                }
            },
        },
    }
    git_client = SimpleNamespace(
        generation=3, repository=git_repo, workspace_kind="git_worktree"
    )

    # scoped_retain refuses git_worktree client for initiative-commander.
    with pytest.raises(BundleError, match="DIRWS") as retain_err:
        scoped_retain(
            git_repo,
            [".podway/procedures"],
            "initiative-commander",
            git_client,
            qualification,
            source=".podway/procedures/base.yaml",
            group=".podway/procedures/group.yaml",
            binding=".podway/procedures/binding.json",
            write_root=".podway/procedures",
        )
    assert retain_err.value.code == "incompatible"

    # scoped_execution_context refuses git_worktree client for initiative-commander.
    with pytest.raises(BundleError, match="DIRWS") as ctx_err:
        scoped_execution_context(
            git_repo,
            roots=[".podway/procedures"],
            entrypoint="initiative-commander",
            qualification=qualification,
            client=git_client,
        )
    assert ctx_err.value.code == "incompatible"

    # scoped_apply refuses git_worktree client for initiative-commander.
    start_op = {
        "schema": "aquarium.adaptive-apply-input/v1",
        "command": "session.start",
        "expected": {
            "workspace_uuid": workspace,
            "cursor": None,
            "bundle_id": bundle_id,
            "operation": None,
        },
        "idempotency_key": "start-init",
        "input": {"title": "Init", "existing": "absent"},
    }
    with pytest.raises(BundleError, match="DIRWS") as apply_err:
        scoped_apply(
            git_repo,
            [".podway/procedures"],
            "initiative-commander",
            qualification,
            git_client,
            start_op,
        )
    assert apply_err.value.code == "incompatible"

    # CLI manage_adaptive_procedure.py context on a git_worktree fails closed before Podway.
    qual_file = tmp_path / "qual.json"
    qual_file.write_text(json.dumps(qualification))
    monkeypatch.setattr(
        sys,
        "argv",
        [
            "manage_adaptive_procedure.py",
            "context",
            "--repository",
            str(git_repo),
            "--root",
            ".podway/procedures",
            "--entrypoint",
            "initiative-commander",
            "--qualification",
            str(qual_file),
            "--generation",
            "3",
        ],
    )
    assert manage_adaptive_procedure.main() == 2
    cli_err = json.loads(capsys.readouterr().out)
    assert cli_err["status"] == "incompatible"
    assert "DIRWS" in cli_err["message"]


def test_existing_single_repo_v3_assets_remain_byte_identical_to_head():
    """H7: verify every pre-existing single-repo v3 asset is byte-identical even when new files are staged."""
    new_initiative_assets = {
        "plugins/aquarium/assets/adaptive/reusable/initiative-v3.yaml",
        "plugins/aquarium/assets/adaptive/reusable/initiative-default-v3.yaml",
        "plugins/aquarium/assets/adaptive/reusable/initiative-v3.binding.json",
    }
    preserved_dirs = (
        ".podway/procedures",
        "plugins/aquarium/assets/podway/procedures",
        "plugins/aquarium/assets/adaptive/reusable",
    )
    listing = subprocess.run(
        [
            "git",
            "-C",
            str(ROOT),
            "ls-tree",
            "-r",
            "--name-only",
            "HEAD",
            "--",
            *preserved_dirs,
        ],
        capture_output=True,
        text=True,
        check=True,
    )
    existing_paths = [
        line
        for line in listing.stdout.splitlines()
        if line and line not in new_initiative_assets
    ]
    assert existing_paths, "Expected pre-existing v3 procedure assets in HEAD"
    for rel in existing_paths:
        head_bytes = subprocess.run(
            ["git", "-C", str(ROOT), "show", f"HEAD:{rel}"],
            capture_output=True,
            check=True,
        ).stdout
        working_bytes = (ROOT / rel).read_bytes()
        assert working_bytes == head_bytes, (
            f"Existing single-repo v3 asset drifted from HEAD: {rel}"
        )


def test_squad_direct_validation_start_queries_earlier_members_archived_and_last_live(
    tmp_path, monkeypatch
):
    """F1: Multi-Task epic-squad direct Validation start queries archived T1 with --archived and live T2 directly."""
    from test_adaptive_recovery_matrix_unit import retained_pair_case

    client, qualification, observed, retained = retained_pair_case(
        tmp_path, "validation", "epic-squad-validation", "epic-squad"
    )
    assignment, packet = qualification["assignment"], qualification["v3_runtime"]
    work = assignment["work"]
    epic_id = "EPIC-020"
    work.update(epic=epic_id, task=None)
    plan = "Approved multi-Task Squad member plan"
    assignment["target"]["plan"] = plan

    goal_record = installed_package("adaptive/reusable/epic-squad-goal-v3.yaml")
    _, _, goal_binding = read_pair_package(goal_record)
    goal_base_key, goal_group_key = pair_key(goal_binding)

    t1_session, t2_session = str(uuid4()), str(uuid4())
    t1_group_exec, t2_group_exec = str(uuid4()), str(uuid4())
    t1_sha, t2_sha = "1" * 40, "2" * 40
    members = [
        {"task": "TASK-201", "scope": "substantive"},
        {"task": "TASK-202", "scope": "substantive"},
    ]
    scoped_work = execution.work_identity(assignment)
    approval = {
        "source": "user",
        "decision": "approved",
        "plan": plan,
        "work": scoped_work,
        "members": members,
    }
    assignment["authority"]["user_directions"] = [approval]

    def pin(name, body):
        raw = canonical_json(body)
        target = tmp_path / name
        target.write_bytes(raw)
        return {
            "path": name,
            "media_type": "application/json",
            "sha256": sha256(raw),
            "bytes": len(raw),
        }

    workspace = observed["workspace"]
    native_workspace = {"uuid": workspace}

    def make_member_artifacts(prefix, task_id, session_id, group_exec, commit_sha):
        obs = copy.deepcopy(observed)
        obs.update(
            base=dict(zip(("id", "version", "digest"), goal_base_key, strict=True)),
            lifecycle="completed",
            goal={"outcome": "achieved"},
            lifecycle_guidance={"current_terminal_disposition": True},
        )
        obs["cursor"]["session"] = session_id
        obs["cursor"]["session_revision"] = 5
        obs["cursor"]["goal_revision"] = 1
        obs["cursor"]["selected_group"] = None
        obs["selection"] = None
        obs["mutation_templates"] = [
            {
                "command": "session.start",
                "authority": "optimistic_concurrency_only",
                "preconditions": {
                    k: v for k, v in obs["cursor"].items() if k != "session"
                },
            }
        ]
        receipt = {
            "task": task_id,
            "epic": epic_id,
            "workflow": work["workflow_owner"],
            "reconciled_diff": True,
            "reconciled_identity": True,
            "commit": commit_sha,
            "parent": "a" * 40,
            "tree": "b" * 40,
        }
        commit_pin = pin(f"{prefix}-commit.json", receipt)
        disp_payload = {
            "kind": "handed_off",
            "reference": commit_pin["path"],
            "summary": f"Verified {task_id}",
        }
        handoff = {
            "schema": "podway.output/v4",
            "command": "session.terminal_disposition",
            "workspace": native_workspace,
            "result": {
                "schema": "podway.terminal-disposition-result/v2",
                "session_id": session_id,
                "session_revision": obs["cursor"]["session_revision"],
                "disposition": disp_payload,
            },
        }
        entry = {
            "task": task_id,
            "scope": "substantive",
            "group_execution": group_exec,
            "terminal": pin(
                f"{prefix}-terminal.json",
                {
                    "schema": "podway.output/v4",
                    "command": "session.observe",
                    "workspace": native_workspace,
                    "result": obs,
                },
            ),
            "disposition": pin(f"{prefix}-disposition.json", handoff),
            "commit": commit_pin,
        }
        return obs, disp_payload, handoff, entry

    _, _, _, t1_entry = make_member_artifacts(
        "t1", "TASK-201", t1_session, t1_group_exec, t1_sha
    )
    t2_obs, t2_disp_payload, t2_handoff, t2_entry = make_member_artifacts(
        "t2", "TASK-202", t2_session, t2_group_exec, t2_sha
    )
    t2_cursor = copy.deepcopy(t2_obs["cursor"])

    packet["handler_member_roster"] = pin(
        "squad-roster.json",
        {
            "plan": plan,
            "work": scoped_work,
            "members": [t1_entry, t2_entry],
        },
    )
    packet["validation_predecessor"] = {
        "cursor": t2_cursor,
        "approval": "approved-start",
        "task": "TASK-202",
        "disposition_request": disposition_request(
            "session.terminal_disposition",
            workspace,
            "handed-off",
            t2_cursor,
            t2_disp_payload,
        ).pending(),
    }
    expected = {
        "workspace_uuid": workspace,
        "cursor": t2_cursor,
        "bundle_id": retained["bundle_id"],
        "operation": None,
    }
    start_data = {"title": "Epic Squad Validation", "existing": "archive-disposed"}
    operation = {
        "schema": "aquarium.adaptive-apply-input/v1",
        "command": "session.start",
        "input": start_data,
        "idempotency_key": "start-squad-validation-multi-member",
        "expected": expected,
    }
    consent = {
        "source": "user",
        "reference": "approved-start",
        "expected": expected,
        "input_digest": sha256(canonical_json(start_data)),
    }
    packet["authorizations"] = [
        {
            **consent,
            "command": "session.start",
            "consumed": False,
            "members": ["TASK-201", "TASK-202"],
        }
    ]

    client.observe = lambda **_: copy.deepcopy(t2_obs)
    group_calls = []
    t1_closure_cause = {"value": "completion"}

    def group_show(session, group, **fence):
        group_calls.append((session, group, dict(fence)))
        if session == t1_session:
            if fence.get("archived") is not True:
                raise BundleError(
                    "SESSION_ID_MISMATCH",
                    "Archived earlier member session requires --archived",
                )
            assert fence == {"if_workspace_uuid": workspace, "archived": True}
            assert group == t1_group_exec
            return {
                "workspace": workspace,
                "session": session,
                "session_revision": 6,
                "truncated": False,
                "next_page_token": None,
                "group": {
                    "base_digest": goal_base_key[2],
                    "goal_revision": 1,
                    "closure": {"cause": t1_closure_cause["value"]},
                    "summary": {
                        "execution": t1_group_exec,
                        "outcome": "completed",
                        "closure_cause": t1_closure_cause["value"],
                        "definition_digest": goal_group_key[2],
                    },
                },
            }
        assert session == t2_session and group == t2_group_exec
        if fence.get("archived") is True:
            raise BundleError(
                "SESSION_ID_MISMATCH",
                "Current active session must not be queried with --archived",
            )
        assert fence == {"if_workspace_uuid": workspace}
        return {
            "workspace": workspace,
            "session": session,
            "session_revision": t2_cursor["session_revision"],
            "truncated": False,
            "next_page_token": None,
            "group": {
                "base_digest": goal_base_key[2],
                "closure": {"cause": "returned"},
                "summary": {
                    "execution": t2_group_exec,
                    "outcome": "completed",
                    "definition_digest": goal_group_key[2],
                },
            },
        }

    client.group_show = group_show
    monkeypatch.setattr(
        adaptive_squad, "scoped_squad_planning_approval", lambda *_: approval
    )
    monkeypatch.setattr(
        execution, "handler_early_ee", lambda *args, **kwargs: {"approval": approval}
    )
    monkeypatch.setattr(execution, "scoped_settlement", lambda *args: "settled")
    monkeypatch.setattr(
        execution,
        "scoped_journal_location",
        lambda *args, **kwargs: (tmp_path / "pending", "request.json"),
    )
    monkeypatch.setattr(
        execution,
        "scoped_store_lock",
        lambda *args, **kwargs: nullcontext(lambda: None),
    )
    monkeypatch.setattr(
        execution,
        "handler_git",
        lambda repo, command, *args: (t2_sha + "\n").encode(),
    )
    monkeypatch.setattr(
        execution, "handler_member_git_identity", lambda *args, **kwargs: None
    )
    monkeypatch.setattr(NativeRuntimeClient, "outcome", lambda self, native: t2_handoff)
    sent = []

    class ReachedNativeMutation(Exception):
        pass

    def submit(self, native):
        sent.append(native)
        raise ReachedNativeMutation

    monkeypatch.setattr(NativeRuntimeClient, "execute", submit)

    with pytest.raises(ReachedNativeMutation):
        scoped_apply(
            tmp_path,
            ["definitions"],
            "epic-squad",
            qualification,
            client,
            operation,
            consent=consent,
        )
    assert len(sent) == 1 and sent[0].command == "session.start"
    assert group_calls == [
        (t1_session, t1_group_exec, {"if_workspace_uuid": workspace, "archived": True}),
        (t2_session, t2_group_exec, {"if_workspace_uuid": workspace}),
    ]

    # Negative check: archived earlier member with replan closure still fails closed.
    (tmp_path / "pending" / "request.json").unlink()
    t1_closure_cause["value"] = "replan"
    sent.clear()
    with pytest.raises(
        BundleError,
        match="Member roster Group differs from the registered v3 Goal pair",
    ) as replan_err:
        scoped_apply(
            tmp_path,
            ["definitions"],
            "epic-squad",
            qualification,
            client,
            operation,
            consent=consent,
        )
    assert replan_err.value.code == "source-drift"
    assert sent == []


def test_dirws_recovery_journal_enforces_strict_0700_under_0022_umask(tmp_path):
    """F3: DIRWS recovery journal directories are created with 0700 under umask 0022 and reject lax reuse."""
    old_umask = os.umask(0o022)
    try:
        dirws = tmp_path / "dirws-journal" / "INIT-060"
        dirws.mkdir(parents=True, mode=0o700)
        os.chmod(dirws, 0o700)
        workspace = str(uuid4())
        folder = execution.scoped_store_journal(dirws, workspace)

        with execution.scoped_store_lock(
            dirws, workspace, workspace_kind="directory"
        ) as verify_lock:
            verify_lock()
            assert stat.S_IMODE(folder.stat().st_mode) == 0o700
            assert stat.S_IMODE(folder.parent.stat().st_mode) == 0o700
            assert stat.S_IMODE(folder.parent.parent.stat().st_mode) == 0o700
            assert stat.S_IMODE((folder / ".lock").stat().st_mode) == 0o600

            pending_record = {"request": "init-start"}
            execution.scoped_save_pending(
                dirws,
                folder,
                "request.json",
                pending_record,
                workspace_kind="directory",
            )
            execution.scoped_journal_state(
                dirws,
                folder,
                "request.json",
                pending_record,
                status="verified",
                workspace_kind="directory",
            )
            assert stat.S_IMODE((folder / "request.json").stat().st_mode) == 0o600
            assert stat.S_IMODE((folder / "request.json.state").stat().st_mode) == 0o600
            saved_state = json.loads((folder / "request.json.state").read_text())
            assert saved_state["status"] == "verified"
            assert "workspace_kind" not in saved_state

        # Reuse with insecure group/other permissions on journal folder is rejected fail-closed.
        os.chmod(folder, 0o755)
        try:
            with (
                pytest.raises(BundleError, match="strict 0700") as lock_err,
                execution.scoped_store_lock(
                    dirws, workspace, workspace_kind="directory"
                ),
            ):
                pass
            assert lock_err.value.code == "unsafe"
            with pytest.raises(BundleError, match="strict 0700") as save_err:
                execution.scoped_save_pending(
                    dirws,
                    folder,
                    "second.json",
                    {"request": "second"},
                    workspace_kind="directory",
                )
            assert save_err.value.code == "unsafe"
        finally:
            os.chmod(folder, 0o700)

        # Reuse with insecure group/other permissions on journal parent is rejected fail-closed.
        os.chmod(folder.parent, 0o755)
        try:
            with (
                pytest.raises(BundleError, match="strict 0700") as parent_err,
                execution.scoped_store_lock(
                    dirws, workspace, workspace_kind="directory"
                ),
            ):
                pass
            assert parent_err.value.code == "unsafe"
        finally:
            os.chmod(folder.parent, 0o700)

        # Lax DIRWS root is also refused by scoped_store_lock.
        os.chmod(dirws, 0o755)
        try:
            with (
                pytest.raises(BundleError, match="strict 0700") as root_err,
                execution.scoped_store_lock(
                    dirws, workspace, workspace_kind="directory"
                ),
            ):
                pass
            assert root_err.value.code == "unsafe"
        finally:
            os.chmod(dirws, 0o700)
    finally:
        os.umask(old_umask)
