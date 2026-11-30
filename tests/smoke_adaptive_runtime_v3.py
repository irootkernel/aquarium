"""Opt-in, disposable Store 16 smoke for the Aquarium v3 public runtime."""

import argparse
import json
import sqlite3
import subprocess
import sys
from hashlib import sha1
from pathlib import Path
from uuid import uuid4

ROOT = Path(__file__).resolve().parents[1]
SHARED = ROOT / "plugins/aquarium/shared"
sys.path.insert(0, str(SHARED))

from adaptive_admission import NativeClient, read_pair_package, source_records
from adaptive_bundles import sha256
from adaptive_definitions import canonical_json, definition_id, pair_key
from adaptive_execution import scoped_store_journal
from adaptive_finalization import apply_owner_effect, scoped_git_images

ORACLE = "sha256:f28ab86d469643797c95f66a8f0148884435374237b6f89409f0b9f682f98615"
MANIFEST = "sha256:5adf1b330eadafaf6f5e72f3741d0289c76a6d1753fb39a88ee0fd3ccae0c5ea"
SOURCE = "669c6f86866df4141af54970b24a59c0f1ea3f55"
LOCAL = Path(".podway/procedures/.local")
GOAL = {
    "goal": "Exercise the approved runtime fixture.",
    "criteria": [
        {"id": "first", "statement": "Return approved work."},
        {"id": "second", "statement": "Keep closeout authority exact."},
    ],
}


class Fixture:
    def __init__(self, directory, binary, trace):
        self.directory = directory
        self.directory.mkdir()
        self.binary = binary
        self.trace = trace
        self.calls = 0
        self.git("-c", "init.defaultBranch=main", "init", "-q")
        self.git(
            "-c",
            "user.name=Aquarium Fixture",
            "-c",
            "user.email=fixture@example.invalid",
            "-c",
            "core.hooksPath=/dev/null",
            "commit",
            "--allow-empty",
            "-qm",
            "Fixture baseline",
        )
        self.initialization_key = f"fixture-init-{uuid4()}"
        self.native("init", "--idempotency-key", self.initialization_key)
        self.client = NativeClient(directory, binary, generation=3)
        self.workspace = self.native("workspace", "show")["workspace"]["uuid"]
        record = next(
            row
            for _, row in source_records(generation=3)
            if row["base"]["id"] == "aquarium-goal-v3"
        )
        base, group, self.binding = read_pair_package(record)
        (directory / LOCAL).mkdir(exist_ok=True)
        self.base = self.write("base.yaml", base)
        self.group = self.write("group.yaml", group)
        self.binding_file = self.write("binding.json", canonical_json(self.binding))
        self.fixture_evidence = self.write(
            "fixture-evidence.json", b'{"kind":"synthetic-store-16-smoke-evidence"}'
        )
        self.candidate = sha256(self.fixture_evidence.read_bytes())
        pair = definition_id(self.binding)
        keys = pair_key(self.binding)
        self.packet = {
            "workspace": self.workspace,
            "bundle_id": pair,
            "pairs": {pair: {"base_key": list(keys[0]), "group_key": list(keys[1])}},
            "journal_root": str(LOCAL / "requests"),
            "pending_operations": [],
            "reservations": {},
            "writers": [],
            "review_receipts": [],
            "working_copy_basis": {
                "descriptor": "Fixture candidate",
                "digest": self.candidate,
            },
            "remaining_review_authority": "work-unit",
            "candidate": self.candidate,
            "workflow_owner": "aquarium:epic-handler",
            "consumed_grants": [],
        }
        self.assignment = {
            "schema": "aquarium.assignment/v3",
            "role": "executor",
            "purpose": "Store 16 fixture",
            "instructions": "Operate one disposable fixture.",
            "checkpoint": "fixture",
            "work": {
                "repository": str(directory),
                "workflow_owner": "aquarium:epic-handler",
            },
            "target": {
                "procedure_plan": {
                    "generation": 3,
                    "family": "goal",
                    "entrypoint": "epic-handler",
                }
            },
            "authority": {
                "allowed": ["fixture runtime operations"],
                "excluded": ["external operations"],
                "review": {"route": "mulgae"},
                "preparation": {
                    "native_authoring": True,
                    "roots": [".podway/procedures"],
                    "write_root": ".podway/procedures",
                },
            },
            "native": {"harness": "fixture"},
            "procedure": None,
            "evidence": [],
            "gaps": [],
            "deliverables": ["Smoke evidence"],
            "success_criteria": ["Current fenced native state"],
        }
        self.manage(
            "inspect",
            "--graph",
            "--source",
            str(self.base),
            "--group",
            str(self.group),
            "--binding",
            str(self.binding_file),
        )
        retained = self.manage(
            "retain",
            "--source",
            str(self.base),
            "--group",
            str(self.group),
            "--binding",
            str(self.binding_file),
            "--write-root",
            ".podway/procedures",
        )
        assert retained["bundle_id"] == pair
        self.database = next(
            path
            for path in (directory / ".podway/runtime").rglob("*")
            if path.is_file() and path.read_bytes()[:16] == b"SQLite format 3\x00"
        )
        with sqlite3.connect(self.database.as_uri() + "?mode=ro", uri=True) as database:
            assert database.execute("pragma user_version").fetchone() == (16,)

    def write(self, name, data):
        path = self.directory / LOCAL / name
        path.write_bytes(data)
        return path

    def pin(self, name, value):
        raw = canonical_json(value)
        file = self.write(name, raw)
        return {
            "path": file.relative_to(self.directory).as_posix(),
            "bytes": len(raw),
            "sha256": sha256(raw),
            "media_type": "application/json",
        }

    def git(self, *args):
        return subprocess.run(
            ["git", *args],
            cwd=self.directory,
            check=True,
            capture_output=True,
            timeout=15,
        ).stdout

    def native(self, *args):
        result = subprocess.run(
            [
                str(self.binary),
                "--contract-generation",
                "2",
                "--worktree",
                str(self.directory),
                "--json",
                *args,
            ],
            cwd=self.directory,
            capture_output=True,
            timeout=15,
            check=False,
        )
        value = json.loads(result.stdout)
        if result.returncode:
            raise RuntimeError((args, value))
        return value

    def manage(
        self,
        action,
        *args,
        failure=None,
        lose_response=False,
        native_refusal=None,
        external_start_race=False,
    ):
        self.calls += 1
        qualification = self.write(
            "qualification.json",
            canonical_json({"assignment": self.assignment, "v3_runtime": self.packet}),
        )
        launcher = [str(SHARED / "manage_adaptive_procedure.py")]
        if lose_response:
            launcher = [
                "-c",
                """
import sys
from pathlib import Path
sys.path.insert(0, sys.argv.pop(1))
from adaptive_native_runtime import NativeRuntimeClient, BundleError
from manage_adaptive_procedure import main
execute = NativeRuntimeClient.execute
def drop(self, request):
    execute(self, request)
    Path('.podway/procedures/.local/lost-native-stdout').write_text(request.digest)
    raise BundleError('runtime-failure', 'Injected response loss after real Podway success')
NativeRuntimeClient.execute = drop
raise SystemExit(main())
""",
                str(SHARED),
            ]
        if native_refusal:
            launcher = [
                "-c",
                """
import json, sys
from dataclasses import replace
sys.path.insert(0, sys.argv.pop(1))
code = sys.argv.pop(1)
import adaptive_execution as execution
from adaptive_definitions import canonical_json
from manage_adaptive_procedure import main
build = execution.scoped_build_request
def refused_request(*args):
    request, metadata = build(*args)
    value = json.loads(request.stdin)
    identity = json.loads(request.identity)
    if code == 'SESSION_REVISION_CONFLICT':
        value['context']['cursor']['session_revision'] += 1
        identity['fences']['session_revision'] += 1
    elif code == 'ITEM_REVISION_CONFLICT':
        value['operations'][0]['expected_item_revision'] += 1
        identity['body'][0]['expected_item_revision'] += 1
    elif code == 'REQUEST_INVALID':
        value['unexpected_field'] = True
    else:
        raise AssertionError(code)
    return replace(request, stdin=canonical_json(value), identity=canonical_json(identity)), metadata
execution.scoped_build_request = refused_request
raise SystemExit(main())
""",
                str(SHARED),
                native_refusal,
            ]
        if external_start_race:
            launcher = [
                "-c",
                """
import sys
sys.path.insert(0, sys.argv.pop(1))
from adaptive_native_runtime import NativeRuntimeClient
from manage_adaptive_procedure import main

execute = NativeRuntimeClient.execute
def race(self, request):
    args = list(request.argv)
    args.remove("--with-observation")
    args[args.index("--idempotency-key") + 1] = "external-start"
    self.client.read(args, "session.start", None)
    self.client.read(
        ["begin", "--goal", "External race", "--criterion", "one=Close fixture",
         "--idempotency-key", "external-begin"], "session.begin", None,
    )
    self.client.read(
        ["cancel", "--reason", "External terminal change", "--idempotency-key",
         "external-cancel"], "session.cancel", None,
    )
    self.client.read(
        ["disposition", "not-required", "--reason", "External owner disposition",
         "--idempotency-key", "external-disposition"], "session.terminal_disposition", None,
    )
    return execute(self, request)

NativeRuntimeClient.execute = race
raise SystemExit(main())
""",
                str(SHARED),
            ]
        result = subprocess.run(
            [
                sys.executable,
                "-E",
                "-s",
                "-B",
                *launcher,
                action,
                "--generation",
                "3",
                "--repository",
                str(self.directory),
                "--root",
                ".podway/procedures",
                "--entrypoint",
                "epic-handler",
                "--qualification",
                str(qualification),
                "--podway",
                str(self.binary),
                *args,
            ],
            cwd=self.directory,
            capture_output=True,
            timeout=40,
            check=False,
        )
        try:
            value = json.loads(result.stdout)
        except ValueError as error:
            raise RuntimeError((action, result.stderr.decode())) from error
        if failure:
            assert result.returncode == 2 and value["status"] == failure, value
        elif result.returncode:
            raise RuntimeError((self.directory.name, action, self.calls, value))
        return value

    def observation(self):
        return self.client.observe(if_workspace_uuid=self.workspace)

    def settle(self, cursor):
        basis = self.packet["working_copy_basis"]
        records = {
            "admission": {"surfaces": []},
            "dispatch": {"operations": {}},
            "channel": {"operations": {}, "pending": []},
            "continuation": {
                "operations": {},
                "pending": [],
                "active_writer": None,
                "candidate": self.candidate,
                "working_copy_basis": basis,
                "cursor": cursor,
            },
        }
        self.assignment["native"]["settlement_ledgers"] = {
            key: self.pin(
                f"settlement-{key}.json",
                {
                    "work": self.assignment["work"],
                    "workspace": self.workspace,
                    **record,
                },
            )
            for key, record in records.items()
        }
        self.packet["settlement"] = {
            "cursor": cursor,
            "workspace": self.workspace,
            "inventory": {
                surface: {
                    "state": "unused",
                    "reference": "Fixture dispatch ledger",
                    "reservations": [],
                }
                for surface in ("native", "herdr-tui", "herdr-core", "herdr-zcode")
            },
            "pending_operations": [],
            "active_writer": None,
            "candidate": self.candidate,
            "working_copy_basis": basis,
            "operations": {},
        }

    def record_role_original(self, expected, operation, body, key):
        frame = {
            "repository": str(self.directory),
            "workspace": self.workspace,
            "attempt": expected["cursor"]["attempt"],
            "goal_revision": expected["cursor"]["goal_revision"],
            "operation_digest": operation["digest"],
            "role": operation["role"],
            "candidate": self.candidate,
        }
        actor = {
            "route": "native",
            "runtime_session": "fixture-runtime",
            "public_handle": f"fixture-{operation['role']}",
        }
        issued = {
            "assignment": self.assignment | {"native": {"harness": "fixture"}},
            "frame": frame,
            "actor": actor,
            "operation": key,
        }
        request = {"reference": key, "bytes": canonical_json(issued).decode()}
        report = canonical_json(
            {"issued": issued, "records": body["operations"]}
        ).decode()
        reservation = {
            "assignment": issued["assignment"],
            "instance": actor,
            "scoped_frame": frame,
            "request": request,
            "original": {
                "body": report,
                "receipt": {"reference": key, "body_sha256": sha256(report.encode())},
                "instance": actor,
                "request": request,
                "media_type": "application/json",
                "status": "complete",
            },
            "settlement": {
                "request": request,
                "instance": actor,
                "ready": True,
                "basis": "current-observation",
                "operation": {"reference": key, "settled": True, "status": "completed"},
                "outputs": [],
                "modifying_descendants": [],
            },
        }
        self.assignment["native"]["scoped_role_ledger"] = self.pin(
            "scoped-role-ledger.json",
            {"workspace": self.workspace, "reservations": {key: reservation}},
        )
        self.packet["recording_assignment"] = {
            "reservation": key,
            "attempt": frame["attempt"],
            "operation_digest": operation["digest"],
            "role": operation["role"],
        }

    def apply(
        self,
        command,
        data=None,
        *,
        source="coordinator",
        check_lookup=False,
        failure=None,
        stale=None,
        lose_response=False,
        native_refusal=None,
        external_start_race=False,
        **extra,
    ):
        context = self.manage("context")
        assert "mutation_templates" not in json.dumps(context)
        expected = context["expected"]
        if (
            command
            in {
                "session.start",
                "session.start_replace",
                "session.begin",
                "session.terminal_disposition",
            }
            or command == "goal.revise"
            and data.get("reactivate")
        ):
            expected["operation"] = None
        if stale:
            expected["cursor"] = stale
        body = data or {}
        key = f"fixture-{self.calls}-{command}"
        application = {
            "schema": "aquarium.adaptive-apply-input/v1",
            "command": command,
            "expected": expected,
            "input": body,
            "idempotency_key": key,
        }
        authorization = {
            "command": command,
            "expected": expected,
            "input_digest": sha256(canonical_json(body)),
            "source": source,
            "reference": "Fixture authorization of this exact request",
            "consumed": False,
            "scope": "in-scope",
            **extra,
        }
        self.packet["authorizations"] = [authorization]
        self.settle(expected["cursor"])
        if (
            context.get("operation")
            and command == "item.record_many"
            and context["operation"]["role"] != "coordinator"
        ):
            operation = context["operation"]
            self.record_role_original(expected, operation, body, key)
        path = self.write("apply.json", canonical_json(application))
        args = ["--operation-input", str(path)]
        if (
            command == "session.start_replace"
            or command == "session.start"
            and expected["cursor"]
        ):
            consent = self.write(
                "consent.json",
                canonical_json(
                    {
                        name: authorization[name]
                        for name in ("reference", "expected", "input_digest", "source")
                    }
                ),
            )
            args.extend(("--consent", str(consent)))
        value = self.manage(
            "apply",
            *args,
            failure=failure,
            lose_response=lose_response,
            native_refusal=native_refusal,
            external_start_race=external_start_race,
        )
        if lose_response:
            marker = self.directory / LOCAL / "lost-native-stdout"
            assert marker.read_text() == value["request_digest"]
            assert (
                value["cursor"]["session_revision"]
                == expected["cursor"]["session_revision"] + 1
            )
            marker.unlink()
        if failure:
            refusal = {}
            if native_refusal:
                journal = scoped_store_journal(self.directory, self.workspace)
                name = sha256(key.encode()).split(":")[1] + ".json.state"
                state = json.loads((journal / name).read_bytes())
                assert state["status"] == "refused" and state["code"] == failure
                assert not self.native("outcome", "lookup", "--idempotency-key", key)[
                    "result"
                ]["found"]
                assert self.observation()["cursor"] == expected["cursor"]
                refusal = {
                    "journal_state": state["status"],
                    "native_exit_status": state["details"]["native_exit_status"],
                }
            if external_start_race:
                journal = scoped_store_journal(self.directory, self.workspace)
                name = sha256(key.encode()).split(":")[1] + ".json.state"
                state = json.loads((journal / name).read_bytes())
                assert state["status"] == "incident" and state["code"] == failure
                details = state["details"]
                assert details["pre_start"]["archive_ids"] == []
                assert details["post_start"]["archive_ids"] == [
                    details["archived_predecessor"]["session_id"]
                ]
                assert (
                    self.observation()["cursor"]["session"]
                    == details["prepared_session"]
                )
                refusal = {
                    "journal_state": "incident",
                    "external_auto_archive_verified": True,
                }
            self.trace.append(
                {
                    "fixture": self.directory.name,
                    "command": command,
                    "refusal": value["status"],
                    **refusal,
                }
            )
            return value
        if check_lookup:
            lookup = self.native("outcome", "lookup", "--idempotency-key", key)[
                "result"
            ]
            assert lookup["outcome"]["request_digest"] == value["request_digest"], (
                command,
                key,
                lookup["outcome"]["request_digest"],
                value["request_digest"],
            )
            assert lookup["outcome"]["scope"] == value["outcome_scope"]
            # Discard the calling-process response and recover with the original input.
            recovered = self.manage("apply", *args)
            assert recovered == {**value, "status": "recovered"}, (value, recovered)
        self.trace.append(
            {
                "fixture": self.directory.name,
                "command": command,
                "session": value["cursor"]["session"],
                "revision": value["cursor"]["session_revision"],
                "goal_revision": value["cursor"]["goal_revision"],
                "group": value["cursor"]["selected_group"],
                "node": (value["cursor"]["attempt"] or {}).get("node"),
                "lifecycle": value["lifecycle"],
                "request_digest": value["request_digest"],
                "outcome_scope": value["outcome_scope"],
                "lookup_verified": check_lookup,
                **({"response_loss_injected": True} if lose_response else {}),
                **(
                    {"execution_status": value["execution_status"]}
                    if "execution_status" in value
                    else {}
                ),
            }
        )
        return value

    def start(self):
        self.apply(
            "session.start",
            {"title": "Disposable Goal", "existing": "absent"},
            source="user",
            check_lookup=True,
        )
        self.apply("session.begin", GOAL, check_lookup=True)

    def record(self, values=None, *, check_lookup=False, native_refusal=None):
        view = self.observation()
        index = {item["id"]: item for item in view["guidance"]["definition"]["items"]}
        current = {item["item"]: item["revision"] for item in view["items"]}
        rows = []
        for name, value in (
            values or {name: None for name, spec in index.items() if spec["required"]}
        ).items():
            kind = index[name]["type"]
            if kind == "artifact":
                record = {
                    "type": kind,
                    "path": (
                        value if isinstance(value, Path) else self.fixture_evidence
                    )
                    .relative_to(self.directory)
                    .as_posix(),
                    "media_type": "application/json",
                }
            elif kind == "check_result":
                basis = {
                    "descriptor": "Fixture candidate and scope",
                    "digest": self.candidate,
                }
                record = {
                    "type": kind,
                    "operation_id": index[name]["operation_id"],
                    "operation_digest": index[name]["operation_digest"],
                    "input_basis": basis,
                    "executor": {"name": "aquarium-fixture", "version": "1"},
                    "outcome": value.get("outcome", "pass")
                    if isinstance(value, dict)
                    else value or "pass",
                    "summary": "Disposable fixture evidence",
                    "output_digest": value["output_digest"]
                    if isinstance(value, dict)
                    else self.candidate,
                }
                if name.endswith("plan-assessment-check"):
                    self.packet.setdefault("plan_assessments", {})[name] = {
                        "design_attempt": view["cursor"]["attempt"]["attempt"],
                        "input_basis": basis,
                        "output_digest": self.candidate,
                        "evaluator": "fixture-independent-plan-evaluator",
                    }
            else:
                record = {"type": kind, "value": value}
            rows.append(
                {
                    "item_id": name,
                    "expected_item_revision": current[name],
                    "record": record,
                }
            )
        return self.apply(
            "item.record_many",
            {"operations": rows},
            check_lookup=check_lookup,
            failure=native_refusal,
            native_refusal=native_refusal,
        )

    def action(self, values=None):
        self.record(values)
        return self.apply("session.complete")

    def decide(self, option, *, source="coordinator"):
        return self.apply(
            "session.decide",
            {
                "option": option,
                "reason": "The current fixture evidence admits this route.",
            },
            source=source,
        )

    def activate(self, count, predecessor=None):
        self.record(
            {
                "scope-evidence": None,
                "team-roster": None,
                "consumed-review-ordinals": count,
                "remaining-review-authority": "work-unit",
                "plan-assessment-check": None,
            },
            check_lookup=True,
        )
        return self.apply(
            "group.activate",
            {
                "group_bundle_id": self.packet["bundle_id"],
                "predecessor": predecessor,
                "prior_work": []
                if predecessor is None
                else [
                    {
                        "group_execution_id": predecessor,
                        "choice": "revalidate",
                        "rationale": "Confirm the original candidate against the revised plan.",
                    }
                ],
            },
            check_lookup=True,
        )

    def work(self, *, stop=False):
        self.action()
        self.action()
        self.action(
            {
                "assessment-verdict": "incomplete" if stop else "success",
                "assessment-stage": "not-scored",
                "assessment-score": 0,
            }
        )
        self.decide("request-direction" if stop else "acceptable")

    def review(self, ordinal, *, fail=False):
        review_attempt = self.observation()["cursor"]["attempt"]
        original = {
            "provider": "mulgae",
            "ordinal": ordinal,
            "candidate": self.candidate,
            "operation": f"fixture-review-{ordinal}",
            "status": "completed",
        }
        original["publication_receipt"] = f"fixture-mulgae-publication-{ordinal}"
        original["settlement_receipt"] = self.pin(
            f"review-{ordinal}-settlement.json",
            {
                "schema": "aquarium.technical-review-settlement/v1",
                "status": "settled",
                "publication": "committed",
                "attempt": review_attempt,
                "publication_receipt": original["publication_receipt"],
                "findings_digest": sha256(canonical_json([])),
                **{
                    field: original[field]
                    for field in ("candidate", "provider", "operation", "ordinal")
                },
            },
        )
        pin = self.pin(f"review-{ordinal}-original.json", original)
        review = self.write(
            f"review-{ordinal}.json",
            canonical_json(original | {"attempt": review_attempt, "original": pin}),
        )
        self.action(
            {
                "review-evidence": review,
                "review-summary": "Synthetic settled technical review",
                "review-ordinal": ordinal,
                "review-route-binding-check": {"output_digest": pin["sha256"]},
                "review-direction": "standard",
            }
        )
        self.packet["review_receipts"].append(
            {
                "attempt": review_attempt,
                "ordinal": ordinal,
                "operation": original["operation"],
                "provider": "mulgae",
                "candidate": self.candidate,
            }
        )
        producer = self.observation()["cursor"]["attempt"]
        self.record(
            {
                "assessment-verdict": "failure" if fail else "success",
                "assessment-stage": "scored" if fail else "not-scored",
                "assessment-score": 85 if fail else 0,
            }
        )
        before = self.observation()
        self.apply("session.complete")
        if not fail:
            return self.decide("reviewed")
        self.packet["phase_assessment"] = {
            "producer": producer,
            "candidate": self.candidate,
            "original_digest": self.candidate,
            "components": {"structural": 45, "correction": 25, "progress": 15},
            "structural_defect": "Fixture work is bound to the wrong execution order.",
        }
        self.packet["decision_entry"] = {
            "next_decision_entry": before["next_decision_entry"],
            "node": "decide-review",
            "scope": producer["scope"],
            "session": producer["session"],
            "goal_revision": before["cursor"]["goal_revision"],
        }
        return self.apply(
            "group.replan",
            {"option": "replan", "reason": "Replace the fixture Group in scope."},
            check_lookup=True,
        )

    def finish_group(self, status):
        values = {
            "execution-status": status,
            "completion-boundary": "pass" if status == "completed" else "fail",
            "review-route-binding-check": "pass"
            if status == "completed"
            else "inconclusive",
            "candidate-evidence": None,
            "hardening-disposition": "none",
        }
        if status == "completed":
            values.update(
                {
                    "candidate-digest": self.candidate,
                    "verification-evidence": None,
                    "review-evidence": None,
                }
            )
        else:
            values["stop-evidence"] = None
        self.record(values)
        return self.apply("group.return", check_lookup=True)

    def proof(self, *, direction="approved"):
        self.action()
        self.action(
            {
                "evaluator-assessment": None,
                "evaluator-applicability": None,
                "evaluator-unmet-criteria": 0,
                "evaluator-unverified-criteria": 0,
                "evaluator-final-outcome": "achieved",
            }
        )
        self.decide("verify-achieved")
        self.action()
        for criterion in GOAL["criteria"]:
            row = {
                "criterion": criterion["id"],
                "status": "satisfied",
                "reason": "Applicable original fixture proof.",
                "citations": [{"kind": "local", "node": "goal-commit-proof"}],
            }
            self.apply(
                "goal.assess_criteria",
                {"assessments": [row]},
                source="evaluator",
                check_lookup=True,
            )
        self.decide("achieved")
        self.action(
            {
                "verify-achieved-status": "passed",
                "current-goal-outcome": "achieved",
                "closeout-candidate-binding": None,
                "closeout-direction": direction,
                "closeout-basis": None,
                "acceptance-source": "user",
                "scope-unchanged": "in-scope",
                "accepted-target": self.candidate,
            }
        )

    def owner_effect(self, cursor, grant, kind, perform):
        self.settle(cursor)
        self.assignment["native"]["scoped_effect_grants"] = self.pin(
            "owner-grants.json",
            {
                "workspace": self.workspace,
                "work": self.assignment["work"],
                "grants": {grant["id"]: grant} if "id" in grant else {},
            },
        )
        return apply_owner_effect(
            self.client,
            roots=[".podway/procedures"],
            entrypoint="epic-handler",
            qualification={"assignment": self.assignment, "v3_runtime": self.packet},
            expected=cursor,
            grant_id=grant.get("id"),
            kind=kind,
            perform=perform,
        )

    def closeout(self):
        decision = self.observation()["cursor"]["attempt"]
        self.decide("approved", source="user")
        self.record()
        cursor = self.observation()["cursor"]
        approval = {
            "decision_attempt": decision,
            "active_attempt": cursor["attempt"],
            "option": "approved",
            "candidate": self.candidate,
            "trace": [decision, cursor["attempt"]],
        }
        self.packet["effect_approval"] = approval
        postimage = self.directory / "approved-closeout.txt"
        paths = [postimage.name]
        raw = b"Approved fixture record\n"

        def git_object(kind, contents):
            return sha1(f"{kind} {len(contents)}\0".encode() + contents).digest()

        target_tree = git_object(
            "tree",
            b"100644 " + postimage.name.encode() + b"\0" + git_object("blob", raw),
        ).hex()
        baseline = scoped_git_images(self.directory, paths)
        scope = {"target": self.candidate, "paths": paths, "attempt": cursor["attempt"]}
        stage = scope | {
            "id": "fixture-stage",
            "kind": "stage",
            "before": baseline,
            "operation": "fixture-owner-stage",
        }
        retry_cursor = cursor | {
            "attempt": cursor["attempt"] | {"attempt": decision["attempt"]}
        }

        def forbidden(*_):
            raise AssertionError("Stale effect owner executed a write")

        try:
            self.owner_effect(retry_cursor, stage, "stage", forbidden)
        except ValueError:
            assert scoped_git_images(self.directory, paths) == baseline
        else:
            raise AssertionError("Stale effect owner was accepted")
        records = scope | {
            "id": "fixture-records",
            "kind": "records",
            "before": baseline,
            "after": {postimage.name: sha256(raw)},
            "operation": "fixture-owner-records",
        }
        self.owner_effect(
            cursor, records, "records", lambda: postimage.write_bytes(raw)
        )
        stage["before"] = scoped_git_images(self.directory, paths)
        self.owner_effect(
            cursor, stage, "stage", lambda selected: self.git("add", "--", *selected)
        )
        trailers = {
            "Aquarium-Workflow": "aquarium:epic-handler",
            "Aquarium-Epic": "EPIC-050",
            "Aquarium-Task": "none",
        }
        commit_grant = scope | {
            "id": "fixture-closeout",
            "kind": "commit",
            "parent": baseline["head"],
            "tree": target_tree,
            "before": scoped_git_images(self.directory, paths),
            "trailers": trailers,
            "operation": "fixture-owner-commit",
        }

        def task_commit():
            self.git(
                "-c",
                "user.name=Aquarium Fixture",
                "-c",
                "user.email=fixture@example.invalid",
                "-c",
                "core.hooksPath=/dev/null",
                "commit",
                "-qm",
                "Fixture closeout",
                "-m",
                "\n".join(f"{key}: {value}" for key, value in trailers.items()),
            )

        verified, receipt = self.owner_effect(
            cursor, commit_grant, "commit", task_commit
        )
        self.packet["effect_grants"] = {"fixture-closeout": verified}
        self.packet["effect_receipts"] = [receipt]
        commit = receipt["commit"]
        self.packet["consumed_grants"] = [
            "fixture-records",
            "fixture-stage",
            "fixture-closeout",
        ]
        assert self.apply("session.complete")["lifecycle"] == "completed"
        return commit

    def stopped_base_closeout(self):
        paths = ["approved-closeout.txt"]
        baseline = scoped_git_images(self.directory, paths)
        self.action()
        self.action(
            {
                "evaluator-assessment": None,
                "evaluator-applicability": "fail",
                "evaluator-unmet-criteria": 2,
                "evaluator-unverified-criteria": 0,
                "evaluator-final-outcome": "not-achieved",
            }
        )
        self.apply(
            "session.decide",
            {"option": "verify-achieved", "reason": "Deliberate incorrect proof"},
            failure="authority-required",
        )
        self.decide("record-nonachievement")
        self.action()
        self.apply(
            "goal.assess_criteria",
            {
                "assessments": [
                    {
                        "criterion": row["id"],
                        "status": "unsatisfied",
                        "reason": "Stopped before delivery.",
                        "citations": [],
                    }
                    for row in GOAL["criteria"]
                ]
            },
            source="evaluator",
            check_lookup=True,
        )
        self.decide("not-achieved")
        self.action(
            {
                "verify-achieved-status": "not-passed",
                "current-goal-outcome": "not-achieved",
                "closeout-candidate-binding": "fail",
                "closeout-direction": "stopped",
                "closeout-basis": None,
                "acceptance-source": "user",
                "scope-unchanged": "in-scope",
            }
        )
        self.decide("stopped", source="user")
        context = self.manage("context")
        assert all("effect" not in affordance for affordance in context["affordances"])
        cursor = self.observation()["cursor"]

        def forbidden(*_):
            raise AssertionError("Stopped closeout granted a Writer")

        try:
            self.owner_effect(
                cursor,
                {"paths": paths, "operation": "stopped-test"},
                "stage",
                forbidden,
            )
        except ValueError:
            pass
        else:
            raise AssertionError("Stopped closeout authorized an effect")
        self.record()
        assert self.apply("session.complete")["lifecycle"] == "completed"
        assert scoped_git_images(self.directory, paths) == baseline


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--podway", type=Path, required=True)
    arguments = parser.parse_args()
    assert (
        Path.cwd() == ROOT
        and ROOT.is_relative_to(Path("/tmp").resolve())
        and (ROOT / ".git").exists()
    ), "Use a physical disposable candidate checkout"
    assert not (ROOT / ".podway/runtime").exists(), (
        "Candidate checkout must exclude all native runtime state"
    )
    binary = arguments.podway.resolve(strict=True)
    assert arguments.podway == binary and sha256(binary.read_bytes()) == ORACLE
    trace = []
    try:
        main_case = Fixture(ROOT / "runtime-goal", binary, trace)
        identity = main_case.client.successor_identity()
        assert (
            identity["version"] == "v0.2.19"
            and identity["source_commit"] == SOURCE
            and identity["contract_manifest_digest"] == MANIFEST
        )
        raced = Fixture(ROOT / "runtime-start-race", binary, trace)
        raced.apply(
            "session.start",
            {"title": "Raced first start", "existing": "absent"},
            source="user",
            failure="stale-observation",
            external_start_race=True,
        )
        raced.apply("session.begin", GOAL, failure="stale-observation")

        disposed = Fixture(ROOT / "runtime-disposed-start", binary, trace)
        disposed.start()
        disposed.apply("session.cancel", {"reason": "End this fixture"}, source="user")
        disposed.apply(
            "session.terminal_disposition",
            {"kind": "not_required", "reason": "No additional effects"},
            source="user",
        )
        old_terminal = disposed.observation()["cursor"]
        fenced = disposed.apply(
            "session.start",
            {"title": "Fenced successor", "existing": "archive-disposed"},
            source="user",
            check_lookup=True,
        )
        assert fenced["cursor"]["session"] != old_terminal["session"]
        main_case.start()
        first = main_case.activate(0)["cursor"]["selected_group"]
        main_case.work()
        replan = main_case.review(1, fail=True)
        assert replan["consumed"] == 1
        main_case.activate(1, first)
        main_case.work()
        main_case.review(2)
        assert main_case.finish_group("completed")["execution_status"] == "completed"
        main_case.proof()
        commit = main_case.closeout()
        revised_goal = {
            "goal": "Verify historical authority remains consumed.",
            "criteria": GOAL["criteria"],
            "reason": "Start a bounded follow-up.",
            "reactivate": True,
        }
        reactivated = main_case.apply(
            "goal.revise",
            revised_goal,
            source="user",
            historical_effects_reconciled=True,
            no_new_commit_effect=True,
            check_lookup=True,
        )
        assert (
            reactivated["cursor"]["goal_revision"] == 2
            and main_case.git("rev-parse", "HEAD").decode().strip() == commit
        )

        stopped = Fixture(ROOT / "runtime-stopped", binary, trace)
        stopped.start()
        stopped.activate(0)
        stopped.work(stop=True)
        stopped.action(
            {
                "user-direction": "stop",
                "scope-unchanged": "in-scope",
                "direction-evidence": None,
            }
        )
        stopped.decide("stop", source="user")
        assert stopped.finish_group("stopped")["execution_status"] == "stopped"
        stopped.stopped_base_closeout()

        replaced = Fixture(ROOT / "runtime-supersede", binary, trace)
        replaced.start()
        old = replaced.observation()
        assert not any(
            row["command"] == "session.start_replace"
            for row in old["mutation_templates"]
        )
        successor = replaced.apply(
            "session.start_replace",
            {
                "title": "Prepared successor",
                "reason": "Preserve the running fixture.",
                "successor_bundle_id": replaced.packet["bundle_id"],
            },
            source="user",
            check_lookup=True,
        )
        assert (
            successor["lifecycle"] == "prepared"
            and successor["cursor"]["session"] != old["cursor"]["session"]
        )

        base = Fixture(ROOT / "runtime-base-replan", binary, trace)
        base.start()
        original = base.activate(0)["cursor"]["selected_group"]
        base.work()
        base.review(1)
        base.finish_group("completed")
        base.proof(direction="replan-requested")
        active = base.observation()
        base.packet["decision_entry"] = {
            "next_decision_entry": active["decision_entry"],
            "node": "approve-closeout",
            "scope": {"kind": "base"},
            "session": active["cursor"]["session"],
            "goal_revision": active["cursor"]["goal_revision"],
        }
        assert (
            base.apply(
                "group.replan",
                {
                    "option": "replan-requested",
                    "reason": "Change the plan within scope.",
                },
                source="user",
                check_lookup=True,
            )["receipt"]["execution_id"]
            == original
        )

        running = Fixture(ROOT / "runtime-running-revise", binary, trace)
        running.start()
        for refusal in (
            "SESSION_REVISION_CONFLICT",
            "ITEM_REVISION_CONFLICT",
            "REQUEST_INVALID",
        ):
            running.record({"scope-evidence": None}, native_refusal=refusal)
            assert (
                running.record({"scope-evidence": None}, check_lookup=True)["status"]
                == "applied"
            )
        prior = running.observation()["cursor"]
        running.activate(0)
        running.apply(
            "session.block",
            {"reason": "Old cursor"},
            stale=prior,
            failure="GROUP_SELECTION_STALE",
        )
        current = running.observation()["cursor"]
        running.apply(
            "session.block",
            {"reason": "Old revision in the current Group"},
            stale=current | {"session_revision": current["session_revision"] - 1},
            failure="stale-observation",
        )
        running.apply(
            "goal.revise",
            {**revised_goal, "reactivate": False},
            source="user",
            check_lookup=True,
            lose_response=True,
        )
    except (
        AssertionError,
        RuntimeError,
        ValueError,
        OSError,
        subprocess.SubprocessError,
    ) as error:
        print(
            json.dumps(
                {
                    "schema": "aquarium.task-236-runtime-smoke/v1",
                    "status": "failed",
                    "error": f"{type(error).__name__}: {error}",
                    "trace": trace,
                },
                ensure_ascii=False,
            )
        )
        return 1
    print(
        json.dumps(
            {
                "schema": "aquarium.task-236-runtime-smoke/v1",
                "status": "passed",
                "store_generation": 16,
                "podway_identity": identity,
                "binary_sha256": ORACLE,
                "candidate_sha256": {
                    str(path.relative_to(ROOT)): sha256(path.read_bytes())
                    for path in (
                        Path(__file__).resolve(),
                        SHARED / "manage_adaptive_procedure.py",
                        *(
                            SHARED / f"adaptive_{part}.py"
                            for part in (
                                "admission",
                                "native_runtime",
                                "execution",
                                "roles",
                                "channel",
                                "finalization",
                                "supersede",
                                "design",
                                "diagnosis",
                                "squad",
                            )
                        ),
                    )
                },
                "trace": trace,
                "cases": [
                    "first-start-external-auto-archive-incident",
                    "explicit-disposed-archive-fenced-start",
                    "native-definitive-refusals-allow-fresh-requests",
                    "response-loss-after-native-commit",
                    "stopped-base-zero-effect-closeout",
                    "group-replan-and-carryover",
                    "completed-conditional-return",
                    "fixture-owner-closeout",
                    "goal-reactivation",
                    "stopped-conditional-return",
                    "preserve-start",
                    "base-replan",
                    "stale-cursor",
                    "running-goal-revision",
                    "same-key-outcome-recovery",
                ],
            },
            ensure_ascii=False,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
