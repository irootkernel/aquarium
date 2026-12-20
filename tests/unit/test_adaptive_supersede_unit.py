"""Scoped retain, consent and atomic replacement against a synthetic Store 18."""

import copy
import json
import shutil
import sys
from pathlib import Path
from uuid import uuid4

import pytest

pytestmark = pytest.mark.legacy_v01_adaptive

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "plugins/aquarium/shared"))

import manage_adaptive_procedure as cli
from adaptive_bundles import BundleError, sha256
from adaptive_definitions import canonical_json, definition_id
from adaptive_execution import scoped_apply
from adaptive_native_runtime import START_RESULT, start_request
from test_adaptive_recovery_matrix_unit import retained_pair_case


class Transition:
    entrypoint = "war-room"

    def __init__(self, repository):
        self.repository = repository
        self.client, self.qualification, self.original, self.retained = (
            retained_pair_case(repository, "diagnosis", "war-room", self.entrypoint)
        )
        self.root = "definitions"
        self.roots = [self.root]
        self.calls = []
        self.envelope = None
        self.archive = None
        self.damage = None
        self.lose_response = self.lookup_miss = False
        self.current = self.original
        self.original["lifecycle"] = "running"
        self.original["cursor"]["session_revision"] = 3
        self.workspace = self.original["workspace"]
        self.successor = str(uuid4())
        self.key = "original-replacement"
        self.input = {
            "title": "Admitted diagnostic successor",
            "reason": "The predecessor cannot represent an isolated counterexample.",
            "successor_bundle_id": self.retained["bundle_id"],
        }
        self.request = {
            "schema": "aquarium.adaptive-apply-input/v1",
            "command": "session.start_replace",
            "idempotency_key": self.key,
            "expected": {
                "workspace_uuid": self.workspace,
                "cursor": copy.deepcopy(self.current["cursor"]),
                "bundle_id": self.retained["bundle_id"],
                "operation": None,
            },
            "input": self.input,
        }
        self.consent = {
            "expected": copy.deepcopy(self.request["expected"]),
            "input_digest": sha256(canonical_json(self.input)),
            "source": "user",
            "reference": "fixture-user-consent",
        }
        packet = self.qualification["v3_runtime"]
        packet["authorizations"] = [
            self.consent | {"command": "session.start_replace", "consumed": False}
        ]
        packet.update(pending_operations=[], reservations={})
        packet["settlement"] = {
            "workspace": self.workspace,
            "cursor": copy.deepcopy(self.current["cursor"]),
            "inventory": {
                surface: {
                    "state": "unused",
                    "reference": f"empty-{surface}",
                    "reservations": [],
                }
                for surface in ("native", "herdr-tui", "herdr-core", "herdr-zcode")
            },
            "active_writer": None,
            "pending_operations": [],
            "operations": {},
        }
        assignment = self.qualification["assignment"]
        assignment["authority"]["preparation"] = {
            "roots": self.roots,
            "write_root": self.root,
        }
        ledgers = {
            "admission": {"surfaces": []},
            "dispatch": {"operations": {}},
            "channel": {"operations": {}, "pending": []},
            "continuation": {
                "operations": {},
                "pending": [],
                "cursor": copy.deepcopy(self.current["cursor"]),
                "active_writer": None,
            },
        }
        assignment["native"]["settlement_ledgers"] = {}
        for name, ledger in ledgers.items():
            raw = canonical_json(
                ledger | {"workspace": self.workspace, "work": assignment["work"]}
            )
            path = repository / (name + ".json")
            path.write_bytes(raw)
            assignment["native"]["settlement_ledgers"][name] = {
                "path": path.name,
                "bytes": len(raw),
                "sha256": sha256(raw),
                "media_type": "application/json",
            }
        (repository / ".gitignore").write_text("/.podway/procedures/.local/\n")
        self.original_read = self.client.read
        self.client.read = self.read
        self.client.observe = self.observe
        self.client.health = lambda: copy.deepcopy(self.current)

    def native(self, source=None):
        if source is None:
            source = (
                (Path(self.retained["path"]) / "procedure.yaml")
                .relative_to(self.repository)
                .as_posix()
            )
        return start_request(
            self.request["command"],
            self.workspace,
            self.key,
            self.request["expected"]["cursor"],
            source,
            self.original["base"]["digest"],
            self.input,
        )

    def observe(self, *, if_workspace_uuid, if_session_id=None):
        assert if_workspace_uuid == self.workspace
        if if_session_id is not None:
            assert if_session_id == self.current["cursor"]["session"]
        return copy.deepcopy(self.current)

    def read(self, argv, command, schemas, **kwargs):
        if command == "workspace.show":
            return self.original_read(argv, command, schemas, **kwargs)
        self.calls.append((list(argv), command))
        if command == "session.start_replace":
            assert self.envelope is None
            source = argv[argv.index("--procedure") + 1]
            native = self.native(source)
            assert tuple(argv) == native.argv
            assert (self.repository / source).read_bytes() == self.retained["source"]
            self.digest = native.digest
            prior = self.current["cursor"]
            self.current = copy.deepcopy(self.original)
            self.current["lifecycle"] = "prepared"
            self.current["cursor"].update(session=self.successor, session_revision=0)
            self.archive = {
                "archive": {"session_id": prior["session"]},
                "observation": copy.deepcopy(self.original),
                "disposition": {
                    "kind": "superseded",
                    "successor_session_id": self.successor,
                    "reason": self.input["reason"],
                },
            }
            archive = self.archive["observation"]
            archive.update(
                lifecycle="cancelled", lifecycle_guidance={"activity": "archived"}
            )
            archive["cursor"]["session_revision"] += 1
            result = {
                "schema": START_RESULT,
                "operation": command,
                "procedure_schema": "podway.procedure/v3",
                "procedure_digest": self.current["base"]["digest"],
                "default_group_digest": None,
                "session_state": "prepared",
                "revision": 0,
                "session_id": self.successor,
                "dry_run": False,
                "goal_defined": False,
                "existing_session": {
                    "session_id": prior["session"],
                    "session_revision": prior["session_revision"],
                    "lifecycle": "running",
                    "action": "supersede_archive",
                },
            }
            self.envelope = {
                "schema": "podway.output/v4",
                "command": command,
                "request_id": "replacement",
                "workspace": {"uuid": self.workspace},
                "result": result,
            }
            if self.damage == "lineage":
                self.archive["disposition"]["successor_session_id"] = str(uuid4())
            elif self.damage == "disposition":
                self.archive["disposition"]["kind"] = "not_required"
            elif self.damage == "procedure":
                archive["base"]["digest"] = "sha256:" + "f" * 64
            elif self.damage == "current":
                self.current["cursor"]["session_revision"] = 1
            if self.lose_response:
                raise BundleError(
                    "outcome-unknown", "Fixture lost the mutation response"
                )
            return copy.deepcopy(self.envelope)
        if command == "outcome.lookup":
            assert argv == [
                "outcome",
                "lookup",
                "--idempotency-key",
                self.key,
                "--if-workspace-uuid",
                self.workspace,
            ]
            found = self.envelope is not None and not self.lookup_miss
            return {
                "idempotency_key": self.key,
                "found": found,
                "outcome": {
                    "scope": "session",
                    "request_digest": self.digest,
                    "response": copy.deepcopy(self.envelope),
                }
                if found
                else None,
            }
        assert command == "session.archive_show" and self.archive is not None
        return copy.deepcopy(self.archive)

    def apply(self, **options):
        arguments = {"consent": self.consent} | options
        return scoped_apply(
            self.repository,
            self.roots,
            self.entrypoint,
            self.qualification,
            self.client,
            self.request,
            **arguments,
        )

    def disclose(self, monkeypatch, capsys, **options):
        return self.command("transition-plan", monkeypatch, capsys, **options)

    def command(self, action, monkeypatch, capsys, *, payload=None, extra=()):
        qualification = self.repository / "qualification.json"
        request = self.repository / "request.json"
        qualification.write_bytes(canonical_json(self.qualification))
        request.write_text(payload if payload is not None else json.dumps(self.request))
        monkeypatch.setattr(
            "adaptive_admission.NativeClient", lambda *args, **kwargs: self.client
        )
        monkeypatch.setattr(
            sys,
            "argv",
            [
                "manage_adaptive_procedure.py",
                action,
                "--repository",
                str(self.repository),
                "--entrypoint",
                self.entrypoint,
                "--podway",
                "synthetic",
                "--qualification",
                str(qualification),
                "--transition-input",
                str(request),
                *(arg for root in self.roots for arg in ("--root", root)),
                *extra,
            ],
        )
        status = cli.main()
        return status, json.loads(capsys.readouterr().out)

    def alias(self, root, *, conflict=False):
        original = Path(self.retained["path"])
        binding = copy.deepcopy(self.retained["binding"])
        if conflict:
            binding["parameters"]["alternative"] = {
                "type": "text",
                "required": False,
                "description": "Conflicting mapping",
            }
        parent = self.repository / root / ".local"
        parent.mkdir(parents=True)
        (parent / ".gitignore").write_text("*\n")
        target = parent / definition_id(binding)
        shutil.copytree(original, target)
        (target / "binding.json").write_bytes(canonical_json(binding))
        return target


@pytest.fixture
def transition(tmp_path):
    return Transition(tmp_path)


def test_plan_is_read_only_and_preserves_authority_disclosure(
    transition, monkeypatch, capsys
):
    before = copy.deepcopy(transition.qualification)
    status, disclosure = transition.disclose(monkeypatch, capsys)
    assert status == 0
    assert disclosure == {
        "status": "consent-required",
        "expected": transition.request["expected"],
        "successor_bundle_id": transition.retained["bundle_id"],
        "reason": transition.input["reason"],
        "input_digest": transition.consent["input_digest"],
    }
    assert transition.qualification == before
    assert not transition.calls
    assert not (transition.repository / ".podway").exists()


@pytest.mark.parametrize("change", ["absent", "wrong-source", "changed-disclosure"])
def test_exact_user_consent_before_mutation(transition, change):
    consent = copy.deepcopy(transition.consent)
    if change == "absent":
        consent = None
    elif change == "wrong-source":
        consent["source"] = "evaluator"
    else:
        consent["input_digest"] = "sha256:" + "f" * 64
    with pytest.raises(BundleError) as error:
        transition.apply(consent=consent)
    assert error.value.code == "authority-required"
    assert transition.client.health_calls == 0 and not transition.calls


def test_stale_observation_stops_without_replacing(transition):
    transition.current["cursor"]["session_revision"] += 1
    with pytest.raises(BundleError) as error:
        transition.apply()
    assert error.value.code == "stale-observation" and not transition.calls


def test_atomic_positive_preserves_records_and_stops_before_begin(transition):
    before = copy.deepcopy(transition.qualification)
    answer = transition.apply()
    assert answer["status"] == "applied" and answer["lifecycle"] == "prepared"
    assert (answer["admission_scope"], answer["outcome_scope"]) == (
        "workspace",
        "session",
    )
    assert transition.qualification == before
    assert transition.calls[0] == (
        list(transition.native().argv),
        "session.start_replace",
    )
    assert [name for _, name in transition.calls] == [
        "session.start_replace",
        "session.archive_show",
    ]


def test_unknown_effect_looks_up_same_operation_and_never_starts_again(transition):
    transition.lose_response = transition.lookup_miss = True
    with pytest.raises(BundleError, match="original outcome"):
        transition.apply()
    transition.lookup_miss = False
    answer = transition.apply(readback_only=True, consent=None)
    assert answer["status"] == "recovered"
    assert answer["request_digest"] == transition.digest
    assert [name for _, name in transition.calls].count("session.start_replace") == 1


@pytest.mark.parametrize("damage", ["lineage", "disposition", "procedure", "current"])
def test_lineage_or_current_state_mismatch_never_claims_ready(transition, damage):
    transition.damage = damage
    with pytest.raises(BundleError) as error:
        transition.apply()
    assert error.value.code == "outcome-unknown"


@pytest.mark.parametrize("changed", [False, True])
def test_lookup_miss_requires_same_request_and_unchanged_predecessor(
    transition, changed
):
    transition.lose_response = transition.lookup_miss = True
    with pytest.raises(BundleError):
        transition.apply()
    if changed:
        transition.current["cursor"]["session"] = str(uuid4())
    with pytest.raises(BundleError, match="No retained outcome"):
        transition.apply(readback_only=True, consent=None)
    assert [name for _, name in transition.calls].count("session.start_replace") == 1


def test_unresolved_effects_preserve_running_session(transition):
    transition.qualification["v3_runtime"]["pending_operations"] = [
        {"reference": "pending"}
    ]
    with pytest.raises(BundleError, match="settlement is incomplete"):
        transition.apply()
    assert transition.current["lifecycle"] == "running" and not transition.calls


@pytest.mark.parametrize("action", ["transition-plan", "transition"])
def test_public_cli_forwards_exact_plan_or_stops_without_consent(
    transition, monkeypatch, capsys, action
):
    status, output = transition.command(action, monkeypatch, capsys)
    assert (status, output["status"]) == (
        (0, "consent-required")
        if action == "transition-plan"
        else (2, "authority-required")
    )
    assert not transition.calls


def test_intact_original_alias_is_retained_when_another_alias_sorts_first(transition):
    alias = transition.alias("a-definitions")
    transition.roots.append("a-definitions")
    assert transition.apply()["status"] == "applied"
    args = transition.calls[0][0]
    source = transition.repository / args[args.index("--procedure") + 1]
    assert source.parent in {Path(transition.retained["path"]), alias}
    assert source.read_bytes() == transition.retained["source"]


def test_joined_native_source_operand_preserves_dash_and_unicode_roots(transition):
    source = "-native root 한글/procedure.yaml"
    argv = transition.native(source).argv
    assert argv[argv.index("--procedure") + 1] == source
    assert argv[argv.index("--on-existing") + 1] == "preserve"
    assert argv[argv.index("--if-session-revision") + 1] == "3"


def test_explicit_replay_after_lookup_miss_is_refused_without_resubmission(
    transition, monkeypatch, capsys
):
    transition.lose_response = transition.lookup_miss = True
    with pytest.raises(BundleError):
        transition.apply()
    status, output = transition.command(
        "transition-recover", monkeypatch, capsys, extra=["--replay"]
    )
    assert (status, output["status"]) == (2, "invalid-arguments")
    assert [name for _, name in transition.calls].count("session.start_replace") == 1


@pytest.mark.parametrize(
    "extra",
    [
        {"pending_operations": [{"operation": "legacy-note", "state": "delivered"}]},
        {
            "retain": True,
            "in_session": True,
            "source_path": "/unapproved/source.yaml",
            "binding_path": "/unapproved/binding.json",
        },
    ],
)
def test_ordinary_context_metadata_does_not_override_successor_qualification(
    transition, monkeypatch, capsys, extra
):
    transition.qualification.update(copy.deepcopy(extra))
    before = copy.deepcopy(transition.qualification)
    status, disclosure = transition.disclose(monkeypatch, capsys)
    assert (
        status == 0
        and disclosure["successor_bundle_id"] == transition.retained["bundle_id"]
    )
    assert transition.qualification == before and not transition.calls


@pytest.mark.parametrize(
    "case",
    [
        "malformed-json",
        "missing-plan-key",
        "conflicting-root",
        "missing-checkpoint-key",
        "bookkeeping",
    ],
)
def test_public_transition_input_classification_before_effects(
    transition, monkeypatch, capsys, case
):
    value = copy.deepcopy(transition.request)
    if case == "missing-plan-key":
        value.pop("idempotency_key")
    elif case == "conflicting-root":
        value["roots"] = ["other"]
    elif case == "missing-checkpoint-key":
        value["expected"].pop("workspace_uuid")
    elif case == "bookkeeping":
        value["operator_note"] = {"settled": True}
    raw = "{invalid" if case == "malformed-json" else json.dumps(value)
    status, output = transition.disclose(monkeypatch, capsys, payload=raw)
    expected = "runtime-failure" if case == "malformed-json" else "invalid-input"
    assert status == 2 and output["status"] == expected
    assert transition.client.health_calls == 0 and not transition.calls


@pytest.mark.parametrize("phase", ["prepare", "execute"])
@pytest.mark.parametrize("full_domain", [False, True])
def test_supersede_resolves_full_disclosed_domain_before_native_effect(
    transition, monkeypatch, capsys, phase, full_domain
):
    custom = "-other flows 한글"
    transition.alias(custom, conflict=True)
    approved = transition.qualification["assignment"]["authority"]["preparation"][
        "roots"
    ]
    approved.append(custom)
    if not full_domain:
        transition.roots = ["definitions"]
    expected = "ambiguous" if full_domain else "not-established"
    if phase == "prepare":
        status, output = transition.disclose(monkeypatch, capsys)
        assert (status, output["status"]) == (2, expected)
    else:
        with pytest.raises(BundleError) as error:
            transition.apply()
        assert error.value.code == expected
    assert not transition.calls


def test_supersede_accepts_identical_aliases_in_full_disclosed_custom_domain(
    transition, monkeypatch, capsys
):
    custom = "-other flows 한글"
    transition.alias(custom)
    transition.roots.append(custom)
    status, disclosure = transition.disclose(monkeypatch, capsys)
    assert (
        status == 0
        and disclosure["successor_bundle_id"] == transition.retained["bundle_id"]
    )
