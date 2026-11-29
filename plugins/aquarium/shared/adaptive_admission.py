"""Selected known-source admission alongside existing legacy handler contracts."""

import json
import os
import platform
import re
import shutil
import subprocess
from copy import deepcopy
from pathlib import Path
from uuid import UUID

import yaml
from adaptive_bundles import (
    BundleError,
    contained,
    publish_bundle,
    read_regular,
    resolve_bundle,
    sha256,
)
from adaptive_definitions import (
    ASSETS,
    BASE_V3,
    GROUP_V1,
    DefinitionError,
    canonical_json,
    capability_signatures,
    definition_id,
    native_document,
    native_key,
    pair_key,
    parse_definition,
    validate_definition,
)

SUCCESSOR_AUTHORING = "podway.successor-authoring-result/v1"


def check_pair_interface(base, group):
    """Check the ordered native port declarations after native normalization."""
    if base["schema"] != BASE_V3 or group["schema"] != GROUP_V1:
        raise BundleError("incompatible", "A v3 Base and v1 Group are required")
    boundary = base["execution_group"]
    anchor = next(
        (row for row in base["graph"]["nodes"] if row["id"] == boundary["anchor"]),
        None,
    )
    terminals = [row for row in group["graph"]["nodes"] if row.get("terminal") is True]
    if anchor is not None and anchor.get("skip", {}).get("allowed", False):
        raise BundleError(
            "incompatible",
            "Anchor cannot be skipped",
            {"property": "anchor-skip", "location": anchor["id"]},
        )
    if (
        anchor is None
        or anchor.get("next") != boundary["success_return"]
        or len(terminals) != 1
    ):
        raise BundleError("incompatible", "Invalid Anchor or terminal interface")
    anchor_definition = base["node_definitions"][anchor["use"]]
    terminal_definition = group["node_definitions"][terminals[0]["use"]]
    if anchor_definition["type"] != "action" or terminal_definition["type"] != "action":
        raise BundleError("incompatible", "Pair boundaries require Actions")

    def contract(items):
        return [{k: v for k, v in item.items() if k != "prompt"} for item in items]

    inputs = {row["id"]: row for row in anchor_definition.get("items", [])}
    try:
        selected = [inputs[item] for item in boundary["plan_inputs"]]
    except KeyError as exc:
        raise BundleError("incompatible", "Anchor plan input is absent") from exc
    exported = {row["id"] for row in boundary["result_items"]}
    terminal_items = [
        row for row in terminal_definition.get("items", []) if row["id"] in exported
    ]
    if contract(selected) != contract(group["plan_inputs"]):
        raise BundleError("incompatible", "Group plan input contract differs")
    if contract(terminal_items) != contract(boundary["result_items"]):
        raise BundleError("incompatible", "Group terminal result contract differs")


def valid_digest(value):
    return isinstance(value, str) and re.fullmatch(r"sha256:[0-9a-f]{64}", value)


def uuid_argument(value):
    try:
        if str(UUID(value)) == value:
            return value
    except (ValueError, TypeError, AttributeError):
        pass
    raise BundleError("invalid-input", "Expected a canonical UUID")


def uint(value, *, low=0, high=2**64 - 1):
    return type(value) is int and low <= value <= high


def scalar_item(data, item_type):
    """Match the Gen2 scalar_item union and the declared history item type."""
    if not isinstance(data, dict) or data.get("kind") != item_type:
        return False

    def bounded(value, maximum):
        return isinstance(value, str) and 1 <= len(value) <= maximum

    if item_type == "confirm":
        return data.keys() == {"kind"}
    if item_type == "choice":
        return data.keys() == {"kind", "value"} and bounded(data["value"], 120)
    if item_type == "integer":
        return data.keys() == {"kind", "value"} and uint(
            data["value"], low=-(2**63), high=2**63 - 1
        )
    if item_type == "artifact":
        return (
            data.keys()
            == {
                "kind",
                "location_kind",
                "location",
                "digest",
                "size_bytes",
                "media_type",
            }
            and data["location_kind"] in ("local_path", "external_reference")
            and bounded(data["location"], 4000)
            and valid_digest(data["digest"])
            and uint(data["size_bytes"])
            and bounded(data["media_type"], 255)
        )
    if item_type == "check_result":
        if data.keys() != {
            "kind",
            "operation_id",
            "operation_digest",
            "input_basis",
            "executor",
            "outcome",
            "summary",
            "output_digest",
        }:
            return False
        basis, executor = data["input_basis"], data["executor"]
        return (
            bounded(data["operation_id"], 64)
            and re.fullmatch(r"[a-z][a-z0-9]*(?:-[a-z0-9]+)*", data["operation_id"])
            and all(
                valid_digest(data[field])
                for field in ("operation_digest", "output_digest")
            )
            and isinstance(basis, dict)
            and basis.keys() == {"descriptor", "digest"}
            and bounded(basis["descriptor"], 512)
            and bool(basis["descriptor"].strip())
            and valid_digest(basis["digest"])
            and isinstance(executor, dict)
            and executor.keys() == {"name", "version"}
            and bounded(executor["name"], 128)
            and bounded(executor["version"], 64)
            and data["outcome"] in ("pass", "fail", "inconclusive")
            and bounded(data["summary"], 2000)
        )
    return False


def check_content_page(result):
    offset, size, total = (result.get(key) for key in ("offset", "size", "total"))
    unit, data = result.get("unit"), result.get("data")
    if unit == "unicode_scalar" and isinstance(data, str):
        length = len(data)
        if any(0xD800 <= ord(char) <= 0xDFFF for char in data):
            raise BundleError(
                "unsupported-runtime", "Evidence contains invalid scalars"
            )
    elif (
        unit == "list_entry"
        and isinstance(data, list)
        and all(isinstance(entry, str) for entry in data)
    ):
        length = len(data)
    elif unit == "value":
        length = int(data is not None)
        detail = result.get("detail")
        history = result.get("schema") == "podway.successor-history-item-result/v1"
        if (
            offset != 0
            or total != length
            or "data" not in result
            or not isinstance(detail, dict)
            or detail.get("item_type")
            not in (
                "confirm",
                "text",
                "choice",
                "integer",
                "list",
                "artifact",
                "check_result",
            )
            or (history and detail.get("recorded") is not bool(length))
            or (not length and not history)
            or (length and not scalar_item(data, detail.get("item_type")))
        ):
            raise BundleError("unsupported-runtime", "Invalid scalar value page")
    else:
        raise BundleError("unsupported-runtime", "Invalid content page unit or type")
    if (
        not all(uint(number) for number in (offset, size, total))
        or size != length
        or offset + size > total
        or (offset and offset == total)
        or (not size and offset < total)
        or result.get("truncated") is not (offset + size < total)
    ):
        raise BundleError("unsupported-runtime", "Invalid content page coordinates")


class NativeClient:
    """Read-only native checks, preserving error codes and exact source identity."""

    def __init__(
        self, repository, executable, timeout=30, environment=None, *, generation=2
    ):
        if generation not in {2, 3}:
            raise BundleError("unsupported", "Unsupported Aquarium generation")
        self.generation = generation
        self.repository = Path(repository).resolve()
        self.executable = str(executable)
        self.timeout = timeout
        self.environment = environment

    def read(self, arguments, command, schemas, *, cwd=None, include_envelope=False):
        executable = self.executable
        if cwd is not None and not Path(executable).is_absolute():
            if os.sep in executable:
                executable = str(self.repository / executable)
            else:
                search = os.pathsep.join(
                    str(self.repository / path)
                    for path in os.get_exec_path(self.environment)
                )
                executable = shutil.which(executable, path=search)
            if not executable:
                raise BundleError(
                    "missing-prerequisite", "Selected Podway executable is unavailable"
                )
        try:
            result = subprocess.run(
                [
                    executable,
                    "--contract-generation",
                    "2",
                    *(
                        []
                        if command in {"help", "version", "completions"}
                        or command.startswith(("procedure.", "preset."))
                        else ["--worktree", str(self.repository)]
                    ),
                    "--json",
                    *arguments,
                ],
                capture_output=True,
                timeout=self.timeout,
                check=False,
                env=self.environment,
                cwd=self.repository if cwd is None else cwd,
            )
            envelope = json.loads(result.stdout)
        except (OSError, subprocess.TimeoutExpired, ValueError) as exc:
            raise BundleError(
                "runtime-failure", f"Native {command} result unavailable"
            ) from exc
        if not isinstance(envelope, dict):
            raise BundleError(
                "unsupported-runtime", f"Native {command} envelope is not an object"
            )
        if envelope.get("schema") == "podway.error/v2":
            code = envelope.get("code")
            if not isinstance(code, str) or not code:
                raise BundleError(
                    "unsupported-runtime", f"Native {command} error lacks its code"
                )
            raise BundleError(
                code,
                f"Native {command} refused",
                {
                    "native_exit_status": result.returncode,
                    **{
                        "native_" + field: envelope[field]
                        for field in ("details", "recovery")
                        if isinstance(envelope.get(field), dict)
                    },
                },
            )
        payload = envelope.get("result")
        if (
            envelope.get("schema") != "podway.output/v4"
            or envelope.get("command") != command
            or not isinstance(payload, dict)
            or (
                schemas is not None
                and (
                    not isinstance(payload.get("schema"), str)
                    or payload["schema"] not in schemas
                )
            )
        ):
            raise BundleError(
                "unsupported-runtime", f"Native {command} machine contract differs"
            )
        if payload.get("schema") == SUCCESSOR_AUTHORING:
            if self.generation != 3 or payload.get("operation") != command:
                raise BundleError("unsupported-runtime", "Invalid successor operation")
            if payload.get("valid") is False or result.returncode:
                raise BundleError(
                    "native-invalid",
                    "Successor authoring failed",
                    {"native_exit_status": result.returncode, "native_result": payload},
                )
        if (
            command
            in {
                "procedure.format",
                "procedure.validate",
                "procedure.vet",
                "procedure.lint",
            }
            and payload.get("schema") == "podway.procedure-diagnostics-result/v1"
        ):
            if not isinstance(payload.get("valid"), bool):
                raise BundleError(
                    "unsupported-runtime",
                    "Native authoring diagnostics lack typed validity",
                )
            if result.returncode or payload["valid"] is False:
                raise BundleError(
                    "native-invalid",
                    "Procedure failed its native authoring gate",
                    {"native_exit_status": result.returncode, "native_result": payload},
                )
        if (
            command == "procedure.format"
            and payload.get("schema") == "podway.procedure-source-result/v1"
        ):
            if (
                not isinstance(payload.get("changed"), bool)
                or payload.get("target_schema") != "podway.procedure/v2"
            ):
                raise BundleError(
                    "unsupported-runtime",
                    "Native formatter result lacks typed source status",
                )
            if result.returncode or ("--check" in arguments and payload["changed"]):
                raise BundleError(
                    "native-invalid",
                    "Procedure failed its native format gate",
                    {"native_exit_status": result.returncode, "native_result": payload},
                )
        if command == "procedure.check":
            if not isinstance(payload.get("valid"), bool):
                raise BundleError(
                    "unsupported-runtime", "Native diagnostics lack typed validity"
                )
            if result.returncode or payload["valid"] is False:
                raise BundleError(
                    "native-invalid",
                    "Selected Procedure failed its native check gate",
                    {
                        "native_exit_status": result.returncode,
                        "native_valid": payload["valid"],
                    },
                )
        if result.returncode and not (
            (command == "procedure.check" and payload.get("valid") is False)
            or (command == "workspace.doctor" and payload.get("healthy") is False)
        ):
            raise BundleError("runtime-failure", f"Native {command} did not succeed")
        return envelope if include_envelope else payload

    def health(self):
        if self.generation == 3:
            self.successor_identity()
            read_regular(self.repository, Path(".podway/config.yaml"))
            doctor = self.read(["doctor"], "workspace.doctor", None)
            if doctor.get("healthy") is not True:
                raise BundleError(
                    "runtime-unavailable", "Native workspace is unhealthy"
                )
            try:
                return self.observe()
            except BundleError as exc:
                if exc.code == "SESSION_NOT_FOUND":
                    return None
                raise
        identity = self.read(
            ["version", "--identity"], "version", {"podway.version-result/v2"}
        )
        version = (
            re.fullmatch(
                r"v?(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)",
                identity["version"],
            )
            if isinstance(identity.get("version"), str)
            else None
        )
        if (
            not version
            or len(identity["version"]) > 64
            or set(identity)
            != {
                "schema",
                "product",
                "version",
                "target",
                "build_identity",
                "source_commit",
                "contract_manifest_schema",
                "contract_manifest_digest",
            }
            or tuple(map(int, version.groups())) < (0, 2, 17)
            or identity.get("contract_manifest_schema") != "podway.contract-manifest/v2"
            or identity.get("product") != "podway"
            or identity.get("target") != "aarch64-apple-darwin"
            or platform.system() != "Darwin"
            or platform.machine() not in {"arm64", "aarch64"}
            or not (
                identity.get("source_commit") is None
                or isinstance(identity["source_commit"], str)
                and 1 <= len(identity["source_commit"]) <= 64
            )
            or any(
                not isinstance(identity.get(field), str)
                or not re.fullmatch(r"sha256:[0-9a-f]{64}", identity[field])
                for field in ("build_identity", "contract_manifest_digest")
            )
        ):
            raise BundleError(
                "unsupported-runtime",
                "Installed native identity does not support selected admission",
            )
        read_regular(self.repository, Path(".podway/config.yaml"))
        doctor = self.read(["doctor"], "workspace.doctor", None)
        if not isinstance(doctor.get("healthy"), bool):
            raise BundleError("unsupported-runtime", "Native Doctor lacks typed health")
        if doctor.get("healthy") is not True:
            raise BundleError("runtime-unavailable", "Native workspace is unhealthy")
        try:
            observation = self.read(
                ["observe"], "session.observe", {"podway.observation-result/v6"}
            )
            status = observation.get("status")
            if (
                not isinstance(status, dict)
                or not isinstance(status.get("procedure"), dict)
                or not isinstance(status.get("session"), dict)
            ):
                raise BundleError(
                    "unsupported-runtime", "Native observation lacks session identity"
                )
            procedure, session = status["procedure"], status["session"]
            if (
                not all(
                    isinstance(procedure.get(field), str) and procedure[field]
                    for field in ("id", "version", "digest")
                )
                or not isinstance(session.get("lifecycle"), str)
                or session["lifecycle"]
                not in {"prepared", "running", "completed", "cancelled"}
            ):
                raise BundleError(
                    "unsupported-runtime", "Native observation session contract differs"
                )
            return observation
        except BundleError as exc:
            if exc.code != "SESSION_NOT_FOUND":
                raise
            return None

    def preview(self, path, *, installed=False):
        if self.generation == 3:
            return self.preview_member(path, installed=installed)["preview"]
        root = ASSETS if installed else self.repository
        path = contained(root, path)
        read_regular(root, path)
        relative = str(path.relative_to(root))
        directory = {"cwd": root} if installed else {}
        check = self.read(
            ["procedure", "check", "--warnings-as-errors", "--", relative],
            "procedure.check",
            {"podway.procedure-diagnostics-result/v1"},
            **directory,
        )
        if check.get("valid") is not True:
            raise BundleError(
                "native-invalid", "Selected Procedure failed native checks"
            )
        preview = self.read(
            ["procedure", "preview", "--", relative],
            "procedure.preview",
            {
                "podway.procedure-preview-result/v1",
                "podway.procedure-preview-result/v2",
            },
            **directory,
        )
        if not isinstance(preview.get("admissible"), bool):
            raise BundleError(
                "unsupported-runtime", "Native preview lacks typed admissibility"
            )
        if preview["admissible"] is not True:
            raise BundleError("native-invalid", "Selected Procedure is not admissible")
        key = tuple(
            preview.get(field)
            for field in ("procedure_id", "procedure_version", "procedure_digest")
        )
        if not all(
            isinstance(value, str) and value for value in key
        ) or not re.fullmatch(r"sha256:[0-9a-f]{64}", key[2]):
            raise BundleError(
                "unsupported-runtime", "Native preview lacks its exact Procedure tuple"
            )
        return preview

    def identity(self, path):
        if self.generation == 3:
            return self.preview_member(path)["key"]
        preview = self.preview(path)
        return tuple(
            preview[field]
            for field in ("procedure_id", "procedure_version", "procedure_digest")
        )

    def successor_identity(self):
        identity = self.read(
            ["version", "--identity"], "version", {"podway.version-result/v2"}
        )
        version = re.fullmatch(
            r"v?(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)",
            identity.get("version") if isinstance(identity.get("version"), str) else "",
        )
        if (
            not version
            or tuple(map(int, version.groups())) < (0, 2, 19)
            or identity.get("product") != "podway"
            or identity.get("target") != "aarch64-apple-darwin"
            or identity.get("contract_manifest_schema") != "podway.contract-manifest/v2"
            or not all(
                valid_digest(identity.get(key))
                for key in (
                    "build_identity",
                    "contract_manifest_digest",
                )
            )
        ):
            raise BundleError(
                "unsupported-runtime", "Podway v0.2.19+ identity required"
            )
        return identity

    def author_v3(self, path, verb, *flags, installed=False, schema=None):
        if self.generation != 3:
            raise BundleError("unsupported", "Explicit v3 authoring is required")
        root = ASSETS if installed else self.repository
        location = contained(root, path)
        relative = str(location.relative_to(root))
        read_regular(root, location)
        result = self.read(
            ["procedure", verb, *flags, "--", relative],
            "procedure." + verb,
            {SUCCESSOR_AUTHORING},
            **({"cwd": root} if installed else {}),
        )
        if (
            result.get("file") not in {relative, str(location)}
            or result.get("document_schema") not in (BASE_V3, GROUP_V1)
            or (schema is not None and schema != result["document_schema"])
            or not valid_digest(result.get("digest"))
        ):
            raise BundleError(
                "unsupported-runtime", "Native authoring identity differs"
            )
        if verb in {"check", "lint", "vet", "validate", "preview"} and (
            result.get("diagnostics") != []
            or not uint(result.get("diagnostics_total"), high=0)
            or result.get("diagnostics_truncated") is not False
        ):
            raise BundleError("native-invalid", "Native strict diagnostics are present")
        if (
            verb in {"check", "lint", "vet", "validate"}
            and result.get("valid") is not True
        ):
            raise BundleError("native-invalid", "Native validation did not pass")
        if verb == "format" and (
            result.get("mode") != ("check" if "--check" in flags else "stdout")
            or type(result.get("changed")) is not bool
            or ("--check" in flags and result["changed"])
            or not isinstance(result.get("document"), str)
            or not result["document"]
        ):
            raise BundleError("native-invalid", "Invalid successor format result")
        return result

    def preview_member(self, path, *, installed=False, schema=None):
        root = ASSETS if installed else self.repository
        location = contained(root, path)
        before = read_regular(root, location)
        check = self.author_v3(
            location,
            "check",
            "--warnings-as-errors",
            installed=installed,
            schema=schema,
        )
        schema = check["document_schema"]
        preview = self.author_v3(
            location, "preview", installed=installed, schema=schema
        )
        show = self.author_v3(location, "show", installed=installed, schema=schema)
        content = show.get("canonical_json")
        if (
            not isinstance(content, str)
            or sha256(content.encode()) != check["digest"]
            or check["digest"] != preview["digest"]
            or check["digest"] != show["digest"]
            or preview.get("admissible") is not True
            or preview.get("checks") != {"validate": True, "vet": True, "lint": True}
        ):
            raise BundleError("native-invalid", "Native preview/show proof differs")
        try:
            document = json.loads(content)
            raw = native_document(before, schema)
            key = (
                preview["document_id"],
                preview["document_version"],
                preview["digest"],
            )
            graph = json.loads(preview["graph"])
            if (
                not isinstance(graph, dict)
                or (document["id"], document["version"], document["schema"])
                != (*key[:2], schema)
                or (raw["id"], raw["version"]) != key[:2]
            ):
                raise ValueError("Native source identity differs")
        except (KeyError, ValueError, TypeError) as exc:
            raise BundleError(
                "unsupported-runtime", "Invalid native preview document"
            ) from exc
        if schema == BASE_V3:
            if preview.get("start_argv") != [
                "podway",
                "start",
                "--procedure",
                preview["file"],
                "--expect-procedure-digest",
                key[2],
                "--task",
                "<task>",
            ]:
                raise BundleError("unsupported-runtime", "Invalid Base start template")
        elif "start_argv" in preview:
            raise BundleError("unsupported-runtime", "A Group has no start template")
        if read_regular(root, location) != before:
            raise BundleError("source-drift", "Source changed during native authoring")
        return {
            "key": key,
            "document": document,
            "source_sha256": sha256(before),
            "preview": preview,
            "check": check,
        }

    def preview_pair(self, base, group, *, installed=False):
        base_result = self.preview_member(base, installed=installed, schema=BASE_V3)
        group_result = self.preview_member(group, installed=installed, schema=GROUP_V1)
        check_pair_interface(base_result["document"], group_result["document"])
        root = ASSETS if installed else self.repository
        for path, result in ((base, base_result), (group, group_result)):
            if (
                sha256(read_regular(root, contained(root, path)))
                != result["source_sha256"]
            ):
                raise BundleError("source-drift", "Pair changed during authoring")
        return {
            "base": base_result,
            "group": group_result,
            "base_key": base_result["key"],
            "group_key": group_result["key"],
        }

    def pair_identity(self, base, group):
        checked = self.preview_pair(base, group)
        return checked["base_key"], checked["group_key"]

    def _successor_query(
        self, args, command, schema, *, if_workspace_uuid=None, if_session_id=None
    ):
        if self.generation != 3:
            raise BundleError("unsupported", "Explicit v3 query client is required")
        for flag, value in (
            ("--if-workspace-uuid", if_workspace_uuid),
            ("--if-session-id", if_session_id),
        ):
            if value is not None:
                args.extend((flag, uuid_argument(value)))
        return self.read(args, command, {"podway." + schema})

    @staticmethod
    def _observation(value, workspace, session):
        actual_workspace, cursor = value.get("workspace"), value.get("cursor")
        base = value.get("base")
        if (
            not isinstance(actual_workspace, str)
            or (workspace is not None and actual_workspace != workspace)
            or not isinstance(base, dict)
            or not valid_digest(base.get("digest"))
            or not all(
                isinstance(base.get(k), str) and base[k] for k in ("id", "version")
            )
            or value.get("lifecycle")
            not in {"prepared", "running", "completed", "cancelled"}
            or not isinstance(cursor, dict)
            or not uint(cursor.get("session_revision"))
            or (session is not None and cursor.get("session") != session)
            or not uint(value.get("workspace_sequence"))
        ):
            raise BundleError(
                "stale-observation", "Native observation identity differs"
            )
        try:
            uuid_argument(actual_workspace)
            uuid_argument(cursor.get("session"))
        except BundleError as error:
            raise BundleError(
                "unsupported-runtime", "Malformed observation identity"
            ) from error
        attempt = cursor.get("attempt")
        if attempt is not None and (
            not isinstance(attempt, dict)
            or attempt.get("session") != cursor["session"]
            or attempt.get("base_digest") != base["digest"]
        ):
            raise BundleError("stale-observation", "Native observation attempt differs")

    def observe(self, *, if_workspace_uuid=None, if_session_id=None):
        result = self._successor_query(
            ["observe"],
            "session.observe",
            "observation-result/v8",
            if_workspace_uuid=if_workspace_uuid,
            if_session_id=if_session_id,
        )
        self._observation(result, if_workspace_uuid, if_session_id)
        for key in ("decision_entry", "next_decision_entry"):
            if key not in result or (
                result[key] is not None and not uint(result[key], low=1)
            ):
                raise BundleError(
                    "unsupported-runtime", "Invalid Decision entry ordinal"
                )
        return result

    def verbose_status(
        self, *, history_before=None, if_workspace_uuid=None, if_session_id=None
    ):
        args = ["status", "--verbose"]
        if history_before is not None:
            if not uint(history_before, low=2, high=65536):
                raise BundleError("invalid-input", "Invalid history-before")
            args.extend(("--history-before", str(history_before)))
        value = self._successor_query(
            args,
            "session.status",
            "scoped-verbose-status-result/v1",
            if_workspace_uuid=if_workspace_uuid,
            if_session_id=if_session_id,
        )
        if (
            not isinstance(value.get("observation"), dict)
            or value["observation"].get("schema") != "podway.observation-result/v7"
            or not isinstance(value.get("attempts"), list)
            or len(value["attempts"]) > 16
            or not uint(value.get("trace_length"), high=65536)
            or (
                value.get("history_before") is not None
                and not uint(value["history_before"], low=2, high=65536)
            )
        ):
            raise BundleError("unsupported-runtime", "Invalid verbose status page")
        self._observation(value["observation"], if_workspace_uuid, if_session_id)
        return value

    @staticmethod
    def _page(value, workspace, session, location, token, previous):
        next_token = value.get("next_page_token")
        if (
            (workspace is not None and value.get("workspace") != workspace)
            or (session is not None and value.get("session") != session)
            or value.get("session_location") != location
            or not uint(value.get("session_revision"))
            or type(value.get("truncated")) is not bool
            or (
                value["truncated"]
                and (
                    not isinstance(next_token, str)
                    or not re.fullmatch(r"sha256:[0-9a-f]{64}:[0-9a-f]{16}", next_token)
                )
            )
            or (not value["truncated"] and next_token is not None)
            or (token is not None and next_token == token)
        ):
            raise BundleError("stale-observation", "Invalid or stale native page")
        for key in ("workspace", "session"):
            try:
                uuid_argument(value.get(key))
            except BundleError as exc:
                raise BundleError(
                    "unsupported-runtime", "Invalid native page identity"
                ) from exc
        if "unit" in value:
            check_content_page(value)
            if token is None and value["offset"] != 0:
                raise BundleError("stale-observation", "Invalid initial page offset")
        if previous is not None and (
            token is None
            or previous.get("next_page_token") != token
            or any(
                value.get(k) != previous.get(k)
                for k in (
                    "workspace",
                    "session",
                    "session_location",
                    "session_revision",
                    "schema",
                    "total",
                    "unit",
                )
            )
            or (
                "offset" in value
                and value["offset"] != previous["offset"] + previous["size"]
            )
        ):
            raise BundleError("stale-observation", "Native continuation changed")

    def evidence_read(
        self,
        source,
        item,
        *,
        expected_consumer,
        if_workspace_uuid=None,
        if_session_id=None,
        expected_session_revision=None,
        expected_source_attempt=None,
        page_token=None,
        previous=None,
    ):
        if not isinstance(expected_consumer, dict):
            raise BundleError(
                "invalid-input", "The observed scoped consumer is required"
            )
        if (
            not isinstance(source, str)
            or not re.fullmatch(r"(?:[a-z][a-z0-9-]*|@plan|@execution-result)", source)
            or not isinstance(item, str)
            or not re.fullmatch(r"[a-z][a-z0-9-]*", item)
        ):
            raise BundleError("invalid-input", "Invalid evidence selector")
        session = uuid_argument(expected_consumer.get("session"))
        if if_session_id is not None and if_session_id != session:
            raise BundleError("invalid-input", "Evidence session differs from consumer")
        args = ["evidence", "read", "--source", source, "--item", item]
        if page_token is not None:
            if not isinstance(previous, dict) or not isinstance(page_token, str):
                raise BundleError(
                    "invalid-input", "Evidence continuation needs its prior page"
                )
            args.extend(("--page-token", page_token))
        result = self._successor_query(
            args,
            "evidence.read",
            "scoped-evidence-read-result/v1",
            if_workspace_uuid=if_workspace_uuid,
            if_session_id=if_session_id,
        )
        self._page(result, if_workspace_uuid, session, "current", page_token, previous)
        ref = {"scope": "local", "node": source}
        if source.startswith("@"):
            ref = {"scope": source[1:].replace("-", "_")}
        detail = result.get("detail")
        if not isinstance(detail, dict):
            raise BundleError("unsupported-runtime", "Evidence detail is missing")
        source_attempt = detail.get("source_attempt")
        kind = detail.get("item_type")
        unit = {"text": "unicode_scalar", "list": "list_entry"}.get(kind, "value")
        if (
            expected_session_revision is not None
            and result["session_revision"] != expected_session_revision
            or detail.get("consumer") != expected_consumer
            or detail.get("source") != ref
            or detail.get("item") != item
            or not isinstance(source_attempt, dict)
            or source_attempt.get("session") != session
            or (
                expected_source_attempt is not None
                and source_attempt != expected_source_attempt
            )
            or (
                ref["scope"] == "local"
                and (
                    source_attempt.get("node") != source
                    or source_attempt.get("scope") != expected_consumer.get("scope")
                )
            )
            or kind
            not in {
                "text",
                "list",
                "check_result",
                "artifact",
                "confirm",
                "choice",
                "integer",
            }
            or result.get("unit") != unit
            or not uint(detail.get("item_revision"))
            or not valid_digest(detail.get("value_digest"))
            or (
                previous is not None
                and any(
                    detail.get(k) != previous["detail"].get(k)
                    for k in (
                        "consumer",
                        "source",
                        "source_attempt",
                        "item",
                        "item_revision",
                        "value_digest",
                    )
                )
            )
        ):
            raise BundleError("stale-observation", "Current evidence binding differs")
        return result

    def _history_query(
        self,
        args,
        command,
        schema,
        session,
        *,
        if_workspace_uuid=None,
        archived=False,
        limit=None,
        page_token=None,
        previous=None,
    ):
        args.extend(("--session", uuid_argument(session)))
        if type(archived) is not bool or (
            limit is not None and not uint(limit, low=1, high=64)
        ):
            raise BundleError("invalid-input", "Invalid archived flag or limit")
        if archived:
            args.append("--archived")
        if limit is not None:
            args.extend(("--limit", str(limit)))
        if page_token is not None:
            if not isinstance(previous, dict) or not isinstance(page_token, str):
                raise BundleError(
                    "invalid-input", "Continuation requires the exact previous page"
                )
            args.extend(("--page-token", page_token))
        result = self._successor_query(
            args, command, schema, if_workspace_uuid=if_workspace_uuid
        )
        self._page(
            result,
            if_workspace_uuid,
            session,
            "archived" if archived else "current",
            page_token,
            previous,
        )
        if command not in {"history.dag", "history.item"}:
            rows = result.get("rows")
            if (
                not isinstance(rows, list)
                or any(not isinstance(row, dict) for row in rows)
                or not uint(result.get("total"))
                or len(rows) > min(result["total"], 32 if limit is None else limit)
            ):
                raise BundleError("unsupported-runtime", "Invalid rows page")
        elif "unit" not in result or (
            command == "history.dag" and result["unit"] != "unicode_scalar"
        ):
            raise BundleError("unsupported-runtime", "Invalid history content page")
        return result

    def group_list(self, session, **page):
        return self._history_query(
            ["group", "list"],
            "group.list",
            "successor-group-list-result/v1",
            session,
            **page,
        )

    def group_show(self, session, execution, **page):
        value = self._history_query(
            ["group", "show", "--execution", uuid_argument(execution)],
            "group.show",
            "successor-group-show-result/v1",
            session,
            **page,
        )
        if (value.get("group") or {}).get("summary", {}).get("execution") != execution:
            raise BundleError("stale-observation", "Group execution differs")
        return value

    def group_prior_work(self, session, execution, definition_digest, **page):
        scope = self._definition_args(definition_digest)
        value = self._history_query(
            ["group", "prior-work", "--execution", uuid_argument(execution), *scope],
            "group.prior_work",
            "successor-history-prior-work-result/v1",
            session,
            **page,
        )
        group = value.get("group") or {}
        if (
            group.get("definition_digest") != definition_digest
            or group.get("execution") != execution
        ):
            raise BundleError("stale-observation", "Prior work scope differs")
        return value

    @staticmethod
    def _definition_args(digest, execution=None):
        if not valid_digest(digest):
            raise BundleError("invalid-input", "Invalid definition digest")
        args = ["--definition-digest", digest]
        if execution is not None:
            args.extend(("--group-execution", uuid_argument(execution)))
        return args

    def history_attempts(
        self, session, definition_digest, *, group_execution=None, **page
    ):
        result = self._history_query(
            [
                "history",
                "attempts",
                *self._definition_args(definition_digest, group_execution),
            ],
            "history.attempts",
            "successor-history-attempts-result/v1",
            session,
            **page,
        )
        for row in result["rows"]:
            attempt = row.get("attempt")
            if not isinstance(attempt, dict) or attempt.get("session") != session:
                raise BundleError(
                    "stale-observation", "Historical attempt session differs"
                )
            scope = attempt.get("scope")
            if group_execution is None:
                expected = {"kind": "base"}
                if attempt.get("base_digest") != definition_digest:
                    raise BundleError(
                        "stale-observation", "Historical Base digest differs"
                    )
            else:
                expected = {
                    "kind": "group",
                    "group_execution_id": group_execution,
                    "definition_digest": definition_digest,
                }
            if scope != expected:
                raise BundleError(
                    "stale-observation", "Historical attempt scope differs"
                )
        return result

    def history_dag(self, session, definition_digest, *, group_execution=None, **page):
        value = self._history_query(
            [
                "history",
                "dag",
                *self._definition_args(definition_digest, group_execution),
            ],
            "history.dag",
            "successor-history-dag-result/v1",
            session,
            **page,
        )
        detail = value.get("detail") or {}
        if (
            detail.get("definition_digest") != definition_digest
            or (detail.get("scope") or {}).get("group_execution_id") != group_execution
        ):
            raise BundleError("stale-observation", "Historical graph scope differs")
        return value

    @staticmethod
    def _attempt_args(session, attempt):
        if not isinstance(attempt, dict) or attempt.get("session") != session:
            raise BundleError("invalid-input", "Scoped attempt must match session")
        encoded = canonical_json(attempt)
        if len(encoded) > 4096:
            raise BundleError("invalid-input", "Scoped attempt exceeds native bounds")
        return ["--attempt", encoded.decode()]

    def history_blockers(self, session, attempt, **page):
        value = self._history_query(
            ["history", "blockers", *self._attempt_args(session, attempt)],
            "history.blockers",
            "successor-history-blockers-result/v1",
            session,
            **page,
        )
        if value.get("attempt") != attempt:
            raise BundleError("stale-observation", "Blockers attempt differs")
        return value

    def history_item(self, session, attempt, item, **page):
        value = self._history_query(
            ["history", "item", *self._attempt_args(session, attempt), "--item", item],
            "history.item",
            "successor-history-item-result/v1",
            session,
            **page,
        )
        detail = value.get("detail") or {}
        if (
            detail.get("item") != item
            or (detail.get("source_attempt") or {}).get("attempt") != attempt
        ):
            raise BundleError("stale-observation", "Historical item scope differs")
        return value

    def history_goal_revisions(self, session, **page):
        return self._history_query(
            ["history", "goal-revisions"],
            "history.goal_revisions",
            "successor-goal-revision-history-result/v1",
            session,
            **page,
        )


def source_records(*, generation=2):
    if generation not in {2, 3}:
        raise BundleError("unsupported", "Unsupported catalogue generation")
    for version in (3,) if generation == 3 else (2, 1):
        path = ASSETS / f"adaptive/known-sources-v{version}.json"
        if not path.exists():
            continue
        contract = json.loads(path.read_text())
        if contract.get(
            "schema"
        ) != f"aquarium.known-procedure-sources/v{version}" or contract.get(
            "mapping_version"
        ) != str(version):
            raise BundleError(
                "unsupported", "Known-source mapping contract is unsupported"
            )
        for record in contract["sources"]:
            yield version, record


def explicit_binding(version, record):
    """Validate an explicit package record without borrowing legacy owner policy."""
    if version == 3:
        binding = record.get("binding")
        try:
            pair_key(binding)
        except DefinitionError as error:
            raise BundleError(
                "incompatible", "Invalid explicit pair binding"
            ) from error
        package = record.get("package")
        if (
            not isinstance(package, dict)
            or set(package)
            not in ({"base", "group"}, {"base", "group", "binding", "binding_sha256"})
            or any(
                not isinstance(package[part], str)
                or not re.fullmatch(
                    r"(?:podway/procedures|adaptive/reusable)/[a-z0-9-]+-v3\.yaml",
                    package[part],
                )
                or record.get(part) != binding[part]
                for part in ("base", "group")
            )
            or record.get("family") != binding["family"]
            or (
                "binding" in package
                and (
                    package["binding"]
                    != package["base"].removesuffix(".yaml") + ".binding.json"
                    or not valid_digest(package["binding_sha256"])
                )
            )
        ):
            raise BundleError("incompatible", "Invalid explicit pair package")
        return binding
    if version != 2 or record.keys() != {
        "id",
        "version",
        "family",
        "source_sha256",
        "package",
        "binding",
    }:
        raise BundleError("incompatible", "Invalid explicit known-source record")
    binding = record["binding"]
    try:
        validate_definition(binding)
    except DefinitionError as error:
        raise BundleError(
            "incompatible", "Invalid explicit Procedure binding"
        ) from error
    native = binding.get("procedure", {})
    if (
        binding.get("schema") != "aquarium.procedure-binding/v2"
        or binding["family"] != record["family"]
        or any(
            native.get(key) != record[key] for key in ("id", "version", "source_sha256")
        )
    ):
        raise BundleError("source-drift", "Explicit known source and binding differ")
    package = record["package"]
    if (
        not isinstance(package, dict)
        or package.keys() != {"source", "binding", "binding_sha256"}
        or not isinstance(package["source"], str)
        or not re.fullmatch(r"adaptive/reusable/[a-z0-9-]+\.yaml", package["source"])
        or package["binding"]
        != package["source"].removesuffix(".yaml") + ".binding.json"
        or not isinstance(package["binding_sha256"], str)
        or not re.fullmatch(r"sha256:[a-f0-9]{64}", package["binding_sha256"])
    ):
        raise BundleError("incompatible", "Invalid known-source package locators")
    return binding


def installed_package(name, *, generation=2):
    key = "base" if generation == 3 else "source"
    records = (
        source_records() if generation == 2 else source_records(generation=generation)
    )
    matches = [
        (version, record)
        for version, record in records
        if isinstance(record.get("package"), dict)
        and record["package"].get(key) == name
    ]
    if len(matches) != 1:
        raise BundleError(
            "ambiguous" if matches else "incompatible",
            "Installed package must name one explicit known source",
        )
    version, record = matches[0]
    explicit_binding(version, record)
    return record


def read_package(record, *, with_binding=False):
    expected = explicit_binding(2, record)
    package = record["package"]
    raw = read_regular(ASSETS, Path(package["source"]))
    binding_raw = read_regular(ASSETS, Path(package["binding"]))
    if (
        sha256(raw) != record["source_sha256"]
        or sha256(binding_raw) != package["binding_sha256"]
    ):
        raise BundleError("source-drift", "Known-source package changed")
    try:
        actual = parse_definition(binding_raw)
    except DefinitionError as error:
        raise BundleError(
            "incompatible", "Invalid installed Procedure binding"
        ) from error
    if actual != expected:
        raise BundleError("source-drift", "Known-source package binding changed")
    return (raw, binding_raw) if with_binding else raw


def handler_goal_binding(binding):
    """Recognize only the installed, closed Handler Goal contract."""
    return _handler_package_binding(binding, "goal")


def handler_validation_binding(binding):
    """Recognize only the installed, closed Handler Validation contract."""
    return _handler_package_binding(binding, "validation")


def _handler_package_binding(binding, family):
    return epic_package_binding(binding, "epic-handler", family)


def squad_package_binding(binding):
    family = binding.get("family")
    return family in {"goal", "validation"} and epic_package_binding(
        binding, "epic-squad", family
    )


def epic_package_binding(binding, entrypoint, family):
    if entrypoint not in {"epic-handler", "epic-squad"} or family not in {
        "goal",
        "validation",
    }:
        return False
    procedure = binding.get("procedure", {})
    if (
        procedure.get("id") != f"aquarium-{entrypoint}-{family}"
        or binding.get("family") != family
        or binding.get("entrypoints") != [entrypoint]
    ):
        return False
    matching = [
        record
        for version, record in source_records()
        if version == 2
        and record.get("package")
        and record["source_sha256"] == procedure.get("source_sha256")
    ]
    return (
        len(matching) == 1
        and matching[0]["package"]["source"]
        == f"adaptive/reusable/{entrypoint}-{family}.yaml"
        and explicit_binding(2, matching[0]) == binding
    )


def read_pair_package(record):
    binding = explicit_binding(3, record)
    package = record["package"]
    sources = tuple(
        read_regular(ASSETS, Path(package[part])) for part in ("base", "group")
    )
    if any(
        sha256(raw) != binding[part]["source_sha256"]
        for part, raw in zip(("base", "group"), sources)
    ):
        raise BundleError("source-drift", "Known pair source changed")
    if "binding" in package:
        sidecar = read_regular(ASSETS, Path(package["binding"]))
        if (
            sha256(sidecar) != package["binding_sha256"]
            or parse_definition(sidecar) != binding
        ):
            raise BundleError("source-drift", "Known pair sidecar changed")
    return *sources, binding


def known_source(source, *, group_source=None, generation=2):
    digest = sha256(source)
    if generation == 3:
        if group_source is None:
            raise BundleError("incompatible", "Both pair members are required")
        matches = [
            record
            for _, record in source_records(generation=3)
            if record["base"]["source_sha256"] == digest
            and record["group"]["source_sha256"] == sha256(group_source)
        ]
        if len(matches) != 1:
            raise BundleError(
                "ambiguous" if matches else "not-established",
                "Known-source lookup requires one exact pair",
            )
        record = matches[0]
        read_pair_package(record)
        return record, (
            native_document(source, BASE_V3),
            native_document(group_source, GROUP_V1),
        )
    if group_source is not None or generation != 2:
        raise BundleError("incompatible", "Legacy known sources are single documents")
    matches = [
        (version, row)
        for version, row in source_records()
        if row["source_sha256"] == digest
    ]
    if matches:
        version, record = matches[0]
        if any("binding" in row or "package" in row for _, row in matches):
            if len(matches) != 1:
                raise BundleError(
                    "ambiguous", "Explicit known-source digest is duplicated"
                )
            explicit_binding(version, record)
        document = yaml.safe_load(source)
        if "binding" in record and (
            not isinstance(document, dict)
            or document.get("id") != record["id"]
            or document.get("version") != record["version"]
        ):
            raise BundleError("source-drift", "Known-source native identity changed")
        return record, document
    raise BundleError(
        "not-established",
        "New adaptive sources require exact structural qualification and suitability; existing legacy/custom/formal contracts remain separate",
    )


def reference_mapping(source):
    """Return the supported definition mapping without inventing a native digest."""
    record, document = known_source(source)
    if "binding" in record:
        return {
            key: value for key, value in record["binding"].items() if key != "procedure"
        }
    family = record["family"]
    retained = any(
        value["role"] in {"worker", "judge", "orchestrator"}
        for value in record["definitions"].values()
    )
    version = 1 if retained else 2
    assessor = "judge" if retained else "evaluator"
    placements = {node["id"]: node for node in document["graph"]["nodes"]}
    nodes, obligations, goals, closeout = {}, {}, [], []
    for identifier, placement in placements.items():
        definition = document["node_definitions"][placement["use"]]
        reference = record["definitions"][placement["use"]]
        role = reference["role"]
        nodes[identifier] = {"kind": definition["type"], **reference}
        assessment = definition.get("assessment")
        if assessment is not None:
            goals.append({"node": identifier, "outcomes": assessment["outcomes"]})
        if placement.get("terminal"):
            closeout.append({"node": identifier, "kind": "shared", "requires": []})
        if role == assessor:
            producers = []
            for evidence in placement.get("evidence_from", []):
                if evidence.get("required"):
                    producers.extend(
                        {"node": evidence["node"], "item": item}
                        for item in evidence.get("items", [])
                    )
            decision = placement.get("next")
            if producers and decision in placements:
                obligations[identifier] = {
                    "source": "Aquarium references/ordinary-agent-orchestration.md: roles and assessment boundaries",
                    "applicability": "Due at this known canonical assessment placement; invocation criteria remain in ordinary records.",
                    "producers": producers,
                    "evidence": [
                        {"node": identifier, "item": f"{assessor}-assessment"}
                    ],
                    "assessor": identifier,
                    "decision": decision,
                    "effects": ["covered-work"],
                }
    binding = {
        "schema": f"aquarium.procedure-binding/v{version}",
        "compatibility": f"aquarium.adaptive/v{version}",
        "family": family,
        "entrypoints": {
            "task": ["task-handler"],
            "goal": ["epic-handler"],
            "validation": ["epic-handler", "epic-validator"],
            "design": ["new-feature", "new-project", "refactor"],
            "diagnosis": ["war-room"],
        }[family],
        "nodes": nodes,
        "parameters": {},
        "obligations": obligations,
        "goal_assessments": goals,
        "closeout": closeout,
        "origins": [],
    }
    return binding


def reference_binding(source, preview):
    record, document = known_source(source)
    if (
        preview.get("procedure_id") != document["id"]
        or preview.get("procedure_version") != document["version"]
    ):
        raise BundleError(
            "incompatible", "Native preview identity differs from the known source"
        )
    if "binding" in record:
        if preview.get("procedure_digest") != record["binding"]["procedure"]["digest"]:
            raise BundleError("source-drift", "Known-source native digest changed")
        return record["binding"]
    binding = reference_mapping(source)
    binding["procedure"] = {
        "id": document["id"],
        "version": document["version"],
        "digest": preview["procedure_digest"],
        "source_sha256": sha256(source),
    }
    validate_definition(binding)
    return binding


def qualify_known(source, binding, preview):
    expected = reference_binding(source, preview)
    if canonical_json(binding) != canonical_json(expected):
        raise BundleError(
            "not-established",
            "Binding differs from the verified known-source reference mapping",
        )
    return expected


def selection_contract(
    source, binding, entrypoint, route, qualification, *, document=None
):
    """Validate the selected invocation without changing suitability timing."""
    adaptive = qualification is not None
    retained = binding.get("schema") == "aquarium.procedure-binding/v1"
    if (
        retained
        and adaptive
        and qualification.get("assignment", {}).get("schema")
        == "aquarium.assignment/v3"
    ):
        raise BundleError(
            "retained-contract",
            "Retained definitions require their original execution contract",
        )
    if adaptive:
        approved_route = (
            qualification.get("assignment", {})
            .get("authority", {})
            .get("review", {})
            .get("route")
        )
        if approved_route != (route if route is not None else "not-applicable"):
            raise BundleError(
                "route-unavailable",
                "Selected route differs from the exact suitability authority",
            )
        supported = {"mulgae", "herdr", "subagent-review", "waived"}
        if entrypoint == "epic-squad" and binding["family"] in {"goal", "validation"}:
            supported.add("not-required")
        if binding["family"] in {"design", "diagnosis"}:
            supported.add("not-applicable")
        if approved_route not in supported:
            raise BundleError(
                "route-unavailable",
                "Adaptive admission requires its actual supported selected review route",
            )
    if entrypoint not in binding["entrypoints"]:
        raise BundleError(
            "incompatible", "Selected source does not support this entrypoint"
        )
    if (
        binding["family"] in {"task", "goal", "validation"}
        and not adaptive
        and route not in {"mulgae", "herdr", "subagent-review", "waived"}
        and not (entrypoint == "epic-squad" and route == "not-required")
    ):
        raise BundleError("route-unavailable", "A selected review route is required")
    squad_package = entrypoint == "epic-squad" and squad_package_binding(binding)
    if squad_package or handler_validation_binding(binding):
        if document is None:
            document = yaml.safe_load(source)
        namespace = "task" if binding["family"] == "goal" else "epic"
        items = (
            document["node_definitions"]
            .get(f"{namespace}-review-basis", {})
            .get("items", [])
        )
        choices = [
            item["choices"]
            for item in items
            if item["id"] == "review-route" and item["type"] == "choice"
        ]
        if len(choices) != 1 or route not in choices[0]:
            raise BundleError(
                "route-unavailable", "Selected route is absent from the exact package"
            )
        return
    if route == "not-required":
        if entrypoint != "epic-squad" or binding["entrypoints"] != ["epic-squad"]:
            raise BundleError(
                "route-unavailable", "Only Squad may omit additional technical review"
            )
    elif route is not None and route != "not-applicable":
        if route not in {"mulgae", "herdr", "subagent-review", "waived"}:
            raise BundleError(
                "route-unavailable", "Selected review route is unsupported"
            )
        if document is None:
            document = yaml.safe_load(source)
        signatures = {
            **capability_signatures(1 if retained else 2),
            **binding.get("capability_definitions", {}),
        }
        declarations = []
        for node in document["graph"]["nodes"]:
            names = set()
            for capability in binding["nodes"][node["id"]]["capabilities"]:
                declared = signatures.get(capability["signature"], {}).get("fields", {})
                names.update(
                    capability["fields"].get(logical, logical)
                    for logical in {"review-route", "effective-review-route"}
                    & declared.keys()
                )
            declarations.extend(
                item
                for item in document["node_definitions"][node["use"]].get("items", [])
                if item["id"] in names and item["type"] == "choice"
            )
        required = not adaptive and binding["family"] in {"task", "goal", "validation"}
        if (required and not declarations) or any(
            route not in item["choices"] for item in declarations
        ):
            raise BundleError(
                "route-unavailable", "Selected route is absent from the exact source"
            )


def qualify_squad_package(
    source, binding_bytes, binding, preview, route, *, context=None
):
    """Qualify the same immutable subject from inspection or prepared reuse."""
    from adaptive_composition import graph_document, project_graph
    from adaptive_qualification import qualify

    record, _ = known_source(source)
    if not squad_package_binding(binding):
        raise BundleError("incompatible", "Exact Squad package binding is required")
    qualify_known(source, binding, preview)
    if sha256(binding_bytes) != record["package"]["binding_sha256"]:
        raise BundleError("source-drift", "Squad package binding bytes changed")
    context = {**(context or {}), "review": {"route": route}}
    context.setdefault("workflow_owner", "epic-squad")
    capabilities = context.get("due_capabilities", [])
    endpoints = context.get("required_endpoints", [])
    if (
        not isinstance(capabilities, list)
        or any(not isinstance(name, str) or not name.strip() for name in capabilities)
        or not isinstance(endpoints, list)
        or any(
            not isinstance(endpoint, dict)
            or set(endpoint) != {"node", "item"}
            or any(
                not isinstance(value, str) or not value.strip()
                for value in endpoint.values()
            )
            for endpoint in endpoints
        )
    ):
        raise BundleError(
            "invalid-input",
            "Squad qualification requires typed due capabilities and endpoints",
        )
    document = graph_document(source)
    return {
        **qualify(document, binding, context=context),
        "basis": {
            "entrypoint": "epic-squad",
            "family": binding["family"],
            "source_sha256": sha256(source),
            "binding_sha256": sha256(binding_bytes),
            "bundle_id": definition_id(binding),
            "native": binding["procedure"],
            "graph_sha256": sha256(canonical_json(project_graph(document, binding))),
            "review_route": route,
            "context": context,
        },
    }


def squad_planning_basis(goal, validation, route):
    """Check the exact structural readbacks before presenting the Squad envelope."""
    result = {}
    for family, inspection in (("goal", goal), ("validation", validation)):
        graph = inspection.get("graph", {})
        provenance = graph.get("provenance", {})
        binding = provenance.get("binding", {})
        structural = inspection.get("structural") or {}
        basis = structural.get("basis", {})
        native = basis.get("native")
        if (
            inspection.get("qualification_status") != "qualified-known"
            or inspection.get("status") not in {"ready", "session-conflict"}
            or provenance.get("installed_package")
            != {
                "locator": f"adaptive/reusable/epic-squad-{family}.yaml",
                "status": "pinned",
            }
            or structural.get("status") != "compatible"
            or basis.get("context")
            != {"review": {"route": route}, "workflow_owner": "epic-squad"}
        ):
            raise BundleError(
                "not-established",
                "Squad planning needs both exact structural proofs",
                {"family": family},
            )
        if (
            any(
                not isinstance(basis.get(key), str)
                or re.fullmatch(r"sha256:[0-9a-f]{64}", basis[key]) is None
                for key in ("source_sha256", "binding_sha256")
            )
            or not isinstance(basis.get("bundle_id"), str)
            or re.fullmatch(r"[0-9a-f]{64}", basis["bundle_id"]) is None
            or not isinstance(native, dict)
            or native.get("id") != f"aquarium-epic-squad-{family}"
            or not isinstance(native.get("version"), str)
            or not native["version"].strip()
            or not isinstance(native.get("digest"), str)
            or re.fullmatch(r"sha256:[0-9a-f]{64}", native["digest"]) is None
            or native.get("source_sha256") != basis["source_sha256"]
            or basis.get("review_route")
            not in ("mulgae", "herdr", "subagent-review", "waived", "not-required")
        ):
            raise BundleError(
                "source-drift",
                "Squad planning proof lacks exact identity fields",
                {"family": family},
            )
        if basis != {
            "entrypoint": "epic-squad",
            "family": family,
            "source_sha256": provenance.get("source", {}).get("sha256"),
            "binding_sha256": binding.get("sha256"),
            "bundle_id": binding.get("bundle_id"),
            "native": provenance.get("native"),
            "graph_sha256": sha256(
                canonical_json(
                    {key: value for key, value in graph.items() if key != "provenance"}
                )
            ),
            "review_route": route,
            "context": basis["context"],
        }:
            raise BundleError(
                "source-drift",
                "Squad graph differs from its structural proof",
                {"family": family},
            )
        result[family] = basis
    return result


def selected_source(
    repository,
    source_path,
    *,
    roots,
    entrypoint,
    route=None,
    runtime_ready=None,
    client=None,
    binding_path=None,
    qualification=None,
    graph=False,
    package_locator=None,
    group_path=None,
    generation=2,
):
    if generation == 3:
        if not graph:
            raise BundleError(
                "unsupported", "v3 selected admission is source-only in this generation"
            )
        return selected_pair_graph(
            repository,
            source_path,
            group_path,
            binding_path,
            client=client,
            entrypoint=entrypoint,
            package_locator=package_locator,
            qualification=qualification,
        )
    if generation != 2 or group_path is not None:
        raise BundleError(
            "incompatible", "Legacy selection requires one Procedure source"
        )
    if package_locator is not None and (
        not graph
        or entrypoint not in {"epic-handler", "epic-squad"}
        or any(
            value is not None for value in (source_path, binding_path, qualification)
        )
    ):
        raise BundleError(
            "invalid-arguments",
            "Installed packages require an unmixed Epic Handler or Squad graph",
        )
    if qualification is not None:
        from adaptive_suitability import resolver_scope

        resolver_scope(repository, qualification["assignment"], roots)
    if client is None:
        raise BundleError(
            "missing-prerequisite", "Selected admission needs a native client"
        )
    observation = None
    if runtime_ready is None:
        observation = client.health()
        runtime_ready = True
    if runtime_ready is not True:
        raise BundleError(
            "runtime-unavailable",
            "Selected admission requires healthy compatible native runtime/workspace state",
        )
    source_root = repository
    if package_locator is not None:
        record = installed_package(package_locator)
        family = record["family"]
        if (
            family not in {"goal", "validation"}
            or record["id"] != f"aquarium-{entrypoint}-{family}"
            or record["binding"]["entrypoints"] != [entrypoint]
            or package_locator != f"adaptive/reusable/{entrypoint}-{family}.yaml"
        ):
            raise BundleError(
                "incompatible",
                "Installed graph requires a registered package of the selected owner",
            )
        source_root = ASSETS
        source_path = ASSETS / record["package"]["source"]
        binding_path = ASSETS / record["package"]["binding"]
        source, binding_bytes = read_package(record, with_binding=True)
        preview = client.preview(source_path, installed=True)
    else:
        source_path = (
            contained(repository, Path(source_path)) if graph else Path(source_path)
        )
        source = read_regular(repository, source_path)
        binding_bytes = (
            read_regular(repository, Path(binding_path))
            if graph and binding_path is not None
            else None
        )
        preview = client.preview(source_path)
    document = None
    if graph:
        from adaptive_composition import graph_document

        document = graph_document(source)
    adaptive = qualification is not None
    qualification_status = "qualified-known"
    if adaptive:
        if binding_path is None or not isinstance(qualification, dict):
            raise BundleError(
                "not-established",
                "Adaptive admission needs its exact binding and ordinary suitability context",
            )
        from adaptive_suitability import qualify_prepared

        binding = parse_definition(
            binding_bytes if graph else read_regular(repository, Path(binding_path))
        )
        selection_contract(
            source, binding, entrypoint, route, qualification, document=document
        )
        result = qualify_prepared(
            repository,
            qualification["assignment"],
            client=client,
            assessment=qualification.get("assessment"),
            combined_task_plan=qualification.get("combined_task_plan", False),
            source_path=source_path,
            binding_path=binding_path,
        )
        qualification_status = result["status"]
        if qualification_status not in {"qualified", "qualified-known"} and not (
            graph and qualification_status == "assessment-required"
        ):
            raise BundleError(
                "not-established",
                "Actual pre-start independent suitability remains due",
                result,
            )
        if graph and qualification_status in {"qualified", "qualified-known"}:
            qualified_binding = result.get("binding")
            # The qualifier reads the files independently. Equal native tuples
            # do not establish equal Aquarium bindings or source bytes.
            if (
                not isinstance(qualified_binding, dict)
                or definition_id(qualified_binding) != definition_id(binding)
                or (
                    qualification_status == "qualified"
                    and result.get("target", {}).get("candidate")
                    != {
                        "bundle_id": definition_id(binding),
                        "procedure": binding["procedure"],
                    }
                )
            ):
                raise BundleError(
                    "source-drift",
                    "Successful qualification names a different inspected binding or source",
                )
    else:
        binding = reference_binding(source, preview)
        if binding_path is not None:
            binding = parse_definition(
                binding_bytes if graph else read_regular(repository, Path(binding_path))
            )
            qualify_known(source, binding, preview)
    if not adaptive:
        selection_contract(
            source, binding, entrypoint, route, qualification, document=document
        )
    if read_regular(source_root, source_path) != source:
        raise BundleError("corrupt", "Selected source changed during admission")
    resolved = resolve_bundle(
        repository,
        roots,
        native_key(binding),
        native_identity=client.identity,
        bundle_id=definition_id(binding),
    )
    if resolved["status"] not in {"resolved", "missing"}:
        raise BundleError(
            resolved["status"], "Existing selected-key bundle needs recovery", resolved
        )
    if resolved["status"] == "resolved" and not adaptive and not graph:
        qualify_known(resolved["source"], resolved["binding"], preview)
    selected = {
        "status": "ready",
        "binding": binding,
        "source": source,
        "preview": preview,
        "retention": resolved,
        "session": session_context(observation, binding),
    }
    if graph:
        selected["qualification_status"] = qualification_status
        if qualification_status == "assessment-required":
            if result["target"]["candidate"] != {
                "bundle_id": definition_id(binding),
                "procedure": binding["procedure"],
            }:
                raise BundleError(
                    "source-drift",
                    "Pending suitability has a different inspected subject",
                )
            selected.update(
                status=qualification_status,
                assessment={
                    "status": result["status"],
                    "target": {
                        key: result["target"][key]
                        for key in ("candidate", "timing", "scopes")
                    },
                    "structural": result["structural"],
                    "capacity_proof_due": result["capacity_proof_due"],
                },
            )
        selected["graph"] = selected_graph(
            repository,
            source_root,
            source_path,
            binding_path,
            binding_bytes,
            selected,
            document,
        )
        if package_locator is not None:
            selected["source_path"] = str(source_path)
            selected["graph"]["provenance"]["installed_package"] = {
                "locator": package_locator,
                "status": "pinned",
            }
            if entrypoint == "epic-squad":
                selected["structural"] = qualify_squad_package(
                    source, binding_bytes, binding, preview, route
                )
    return selected


def selected_pair_graph(
    repository,
    base_path,
    group_path,
    binding_path,
    *,
    client,
    entrypoint,
    package_locator=None,
    qualification=None,
):
    """Return exact static pair evidence without a workspace or session probe."""
    from adaptive_qualification import qualify

    repository = Path(repository).resolve()
    if (
        client is None
        or client.generation != 3
        or Path(client.repository) != repository
    ):
        raise BundleError(
            "missing-prerequisite", "Select the exact v3 authoring client"
        )
    if package_locator is not None:
        if any(path is not None for path in (base_path, group_path, binding_path)):
            raise BundleError(
                "invalid-arguments", "Installed pair cannot mix source paths"
            )
        record = installed_package(package_locator, generation=3)
        source, group_source, binding = read_pair_package(record)
        root = ASSETS
        base_path, group_path = (
            root / record["package"][part] for part in ("base", "group")
        )
        binding_bytes = canonical_json(binding)
        if "binding" in record["package"]:
            binding_path = root / record["package"]["binding"]
            binding_bytes = read_regular(root, binding_path)
    else:
        if any(path is None for path in (base_path, group_path, binding_path)):
            raise BundleError(
                "invalid-arguments", "Select both v3 sources and their binding"
            )
        root = repository
        base_path, group_path, binding_path = (
            contained(root, Path(path))
            for path in (base_path, group_path, binding_path)
        )
        source, group_source, binding_bytes = (
            read_regular(root, path) for path in (base_path, group_path, binding_path)
        )
        binding = parse_definition(binding_bytes)
    if entrypoint not in binding["entrypoints"]:
        raise BundleError(
            "incompatible", "Pair binding does not support the selected entrypoint"
        )
    keys = pair_key(binding)
    result = client.preview_pair(
        base_path, group_path, installed=package_locator is not None
    )
    if (result["base_key"], result["group_key"]) != keys or any(
        sha256(raw) != binding[part]["source_sha256"]
        or result[part]["source_sha256"] != binding[part]["source_sha256"]
        for part, raw in (("base", source), ("group", group_source))
    ):
        raise BundleError(
            "source-drift", "Selected pair binding does not match native sources"
        )
    base, group = (
        native_document(source, BASE_V3),
        native_document(group_source, GROUP_V1),
    )
    structural = qualify(
        base,
        binding,
        group=group,
        normalized_pair=(result["base"]["document"], result["group"]["document"]),
        context=(qualification or {}).get("context"),
    )
    if structural["status"] != "compatible":
        raise BundleError(
            structural["status"],
            "Selected pair lacks compatible governance",
            structural,
        )
    for location, raw in (
        (base_path, source),
        (group_path, group_source),
        (binding_path, binding_bytes),
    ):
        if location is not None and raw != read_regular(root, location):
            raise BundleError(
                "source-drift", "Selected source changed during qualification"
            )
    return {
        "status": "qualified-graph",
        "generation": 3,
        "entrypoint": entrypoint,
        "bundle_id": definition_id(binding),
        "binding": binding,
        "base_key": keys[0],
        "group_key": keys[1],
        "structural": structural,
        "native": {part: result[part]["preview"] for part in ("base", "group")},
        "documents": {"base": base, "group": group},
        "artifacts": {
            part: {"path": str(path), "sha256": sha256(raw), "byte_size": len(raw)}
            for part, path, raw in (
                ("base", base_path, source),
                ("group", group_path, group_source),
                ("binding", binding_path, binding_bytes),
            )
            if path is not None
        },
        "activation": "not-performed",
    }


def selected_graph(
    repository,
    source_root,
    source_path,
    binding_path,
    binding_bytes,
    selected,
    document,
):
    from adaptive_composition import project_graph

    source, binding, preview = (
        selected[key] for key in ("source", "binding", "preview")
    )

    def artifact(path, raw):
        return {"path": str(path), "byte_size": len(raw), "sha256": sha256(raw)}

    bundle_id = definition_id(binding)
    native = binding["procedure"]
    key = tuple(
        preview.get(field)
        for field in ("procedure_id", "procedure_version", "procedure_digest")
    )
    if (
        sha256(source) != native["source_sha256"]
        or key != native_key(binding)
        or document.get("schema") != "podway.procedure/v2"
        or (document.get("id"), document.get("version")) != key[:2]
    ):
        raise BundleError(
            "source-drift",
            "Selected source, binding and native preview identities differ",
        )
    if preview.get("admissible") is not True or (
        "checks" in preview
        and (
            not isinstance(preview["checks"], dict)
            or any(
                preview["checks"].get(name) is not True
                for name in ("validate", "vet", "lint")
            )
        )
    ):
        raise BundleError(
            "native-invalid",
            "Selected Procedure preview did not verify admission checks",
        )
    if "file" in preview and preview["file"] != str(
        source_path.relative_to(Path(source_root).resolve())
    ):
        raise BundleError(
            "source-drift", "Native preview names a different source file"
        )

    resolved = selected["retention"]
    retention = {"status": resolved["status"]}
    if resolved["status"] == "resolved":
        if (
            bundle_id != resolved["bundle_id"]
            or binding != resolved["binding"]
            or source != resolved["source"]
        ):
            raise BundleError(
                "source-drift",
                "Selected canonical binding differs from the resolved retained bundle",
            )
        for alias in resolved["aliases"]:
            directory = Path(alias)
            if read_regular(
                repository, directory / "procedure.yaml"
            ) != source or read_regular(
                repository, directory / "binding.json"
            ) != canonical_json(binding):
                raise BundleError(
                    "source-drift", "Resolved retained bundle changed during inspection"
                )
        retention.update(bundle_id=bundle_id, aliases=resolved["aliases"])

    graph = project_graph(document, binding)
    binding_identity = {"bundle_id": bundle_id, "schema": binding["schema"]}
    if binding_path is None:
        binding_identity["basis"] = "known-source-reference"
    else:
        path = contained(source_root, Path(binding_path))
        if read_regular(source_root, path) != binding_bytes:
            raise BundleError(
                "source-drift", "Selected binding changed during inspection"
            )
        binding_identity.update(artifact(path, binding_bytes))
    if read_regular(source_root, source_path) != source:
        raise BundleError("source-drift", "Selected source changed during inspection")
    graph["provenance"] = {
        "source": artifact(source_path, source),
        "binding": binding_identity,
        "native": dict(native),
        "retention": retention,
        "origins": binding.get("origins", []),
    }
    return graph


def session_context(observation, binding):
    if observation is None:
        return {"state": "none", "work_identity_reconciliation_required": False}
    status = observation["status"]
    procedure = {
        field: status["procedure"][field] for field in ("id", "version", "digest")
    }
    return {
        "state": status["session"]["lifecycle"],
        "procedure": procedure,
        "definition_conflict": procedure
        != {field: binding["procedure"][field] for field in procedure},
        "work_identity_reconciliation_required": True,
    }


def recover_squad_start(client, binding, checkpoint, original, *, predecessor=None):
    """Reconcile a pending plain start before offering the separate Squad begin."""
    hold = {"status": "hold-start", "checkpoint": checkpoint}
    pending = checkpoint.get("pending_operations", [])
    identity = original.get("canonical_identity", {})
    key = original.get("idempotency_key")
    digest = original.get("request_digest")
    workspace = identity.get("workspace_id")
    preconditions = identity.get("preconditions", {})
    with_observation = identity.get("return_observation", False)
    native = dict(zip(("id", "version", "digest"), native_key(binding)))
    previous = checkpoint.get("procedure")
    previous_id = previous.get("session") if isinstance(previous, dict) else None
    if previous is None:
        if (
            binding.get("family") != "goal"
            or predecessor is not None
            or {"session_id", "session_revision"} & preconditions.keys()
        ):
            return hold
        archived = None
    else:
        if (
            not previous_id
            or not isinstance(predecessor, dict)
            or predecessor.get("workspace_uuid") != workspace
            or predecessor.get("session_id") != previous_id
            or type(predecessor.get("session_revision")) is not int
            or preconditions.get("session_id") != previous_id
            or preconditions.get("session_revision") != predecessor["session_revision"]
        ):
            return hold
        archived = {
            "action": "archive",
            "lifecycle": "completed",
            "session_id": previous_id,
            "session_revision": predecessor["session_revision"],
        }
    if (
        not squad_package_binding(binding)
        or pending.count(original) != 1
        or not isinstance(key, str)
        or not key.strip()
        or not isinstance(workspace, str)
        or not workspace.strip()
        or identity.get("command") != "session.start"
        or identity.get("protocol_major") != 1
        or type(with_observation) is not bool
        or preconditions.get("expected_procedure_digest") != native["digest"]
        or preconditions.get("procedure_digest") != native["digest"]
        or digest != sha256(canonical_json(identity))
    ):
        return hold

    lookup = client.read(
        [
            "outcome",
            "lookup",
            "--idempotency-key",
            key,
            "--if-workspace-uuid",
            workspace,
        ],
        "outcome.lookup",
        {"podway.outcome-lookup-result/v1"},
    )
    outcome = lookup.get("outcome") or {}
    if (
        lookup.get("found") is not True
        or lookup.get("idempotency_key") != key
        or outcome.get("request_digest") != digest
    ):
        return hold
    receipt = outcome.get("response") or {}
    started = receipt.get("result")
    if with_observation:
        if (
            not isinstance(started, dict)
            or started.get("schema") != "podway.mutation-observation-result/v1"
        ):
            return hold
        started = started.get("mutation_result")
    if not isinstance(started, dict):
        return hold
    session_id = started.get("session_id")
    if (
        receipt.get("schema") != "podway.output/v4"
        or receipt.get("command") != "session.start"
        or (receipt.get("workspace") or {}).get("uuid") != workspace
        or started.get("schema") != "podway.session-start-result/v4"
        or started.get("session_state") != "prepared"
        or type(started.get("revision")) is not int
        or started["revision"] != 0
        or started.get("goal_defined") is not False
        or started.get("existing_session") != archived
        or session_id == previous_id
        or started.get("procedure_digest") != native["digest"]
        or not isinstance(session_id, str)
        or not session_id.strip()
    ):
        return hold

    try:
        observed = client.read(
            ["observe"],
            "session.observe",
            {"podway.observation-result/v6"},
            include_envelope=True,
        )
    except BundleError as error:
        if error.code == "SESSION_NOT_FOUND":
            return hold
        raise
    status = observed["result"].get("status") or {}
    session = status.get("session") or {}
    procedure = status.get("procedure") or {}
    if (
        observed.get("schema") != "podway.output/v4"
        or observed.get("command") != "session.observe"
        or observed["result"].get("schema") != "podway.observation-result/v6"
        or (observed.get("workspace") or {}).get("uuid") != workspace
        or any(procedure.get(field) != value for field, value in native.items())
        or session.get("id") != session_id
        or session.get("lifecycle") != "prepared"
        or type(session.get("revision")) is not int
        or session["revision"] != 0
        or status.get("current") is not None
        or status.get("goal_revision") is not None
    ):
        return hold

    successor = deepcopy(checkpoint)
    successor["procedure"] = {"session": session_id, **native}
    successor["pending_operations"].remove(original)
    return {
        "status": "begin-due",
        "checkpoint": successor,
        "start": {"request": original, "receipt": receipt, "observation": observed},
    }


def retain_selected(
    repository,
    source_path,
    *,
    roots,
    write_root,
    entrypoint,
    route=None,
    runtime_ready=None,
    client=None,
    binding_path=None,
    qualification=None,
):
    selected = selected_source(
        repository,
        source_path,
        roots=roots,
        entrypoint=entrypoint,
        route=route,
        runtime_ready=runtime_ready,
        client=client,
        binding_path=binding_path,
        qualification=qualification,
    )
    packaged_squad = squad_package_binding(selected["binding"])
    if packaged_squad and qualification is None:
        raise BundleError(
            "authority-required",
            "Squad retention requires the original approved P06 planning basis",
        )

    def check(source, binding):
        if qualification is None:
            return qualify_known(source, binding, selected["preview"])
        if source != selected["source"] or binding != selected["binding"]:
            raise BundleError(
                "source-drift", "Qualified source changed before retention"
            )
        from adaptive_suitability import qualify_prepared

        result = qualify_prepared(
            repository,
            qualification["assignment"],
            client=client,
            assessment=qualification.get("assessment"),
            combined_task_plan=qualification.get("combined_task_plan", False),
            source_path=source_path,
            binding_path=binding_path,
            retain=packaged_squad,
        )
        if result["status"] not in {"qualified", "qualified-known"}:
            raise BundleError("not-established", "Suitability remains due")
        return result

    if qualification is not None:
        from adaptive_suitability import retention_scope

        retention_scope(
            repository,
            qualification["assignment"],
            client,
            roots=roots,
            write_root=write_root,
        )
    if packaged_squad:
        result = check(selected["source"], selected["binding"])["retention"]
    else:
        result = publish_bundle(
            repository,
            roots,
            write_root,
            selected["source"],
            selected["binding"],
            qualify=check,
            native_identity=client.identity,
        )
    result["session"] = selected["session"]
    return result


def resume_selected(
    repository,
    roots,
    procedure,
    *,
    client,
    bootstrap=None,
    qualification=None,
    source_reader=None,
):
    if qualification is not None:
        from adaptive_suitability import resolver_scope

        resolver_scope(repository, qualification["assignment"], roots)
    key = tuple(procedure.get(field) for field in ("id", "version", "digest"))
    if not all(isinstance(value, str) and value for value in key):
        raise BundleError(
            "unsupported-runtime", "Native session lacks its exact Procedure tuple"
        )
    resolved = resolve_bundle(
        repository, roots, key, native_identity=client.identity, bootstrap=bootstrap
    )
    if resolved["status"] != "resolved":
        raise BundleError(
            resolved["status"],
            "Native selected session cannot resolve its retained definition",
            resolved,
        )
    preview = client.preview(Path(resolved["path"]) / "procedure.yaml")
    if (
        tuple(
            preview[field]
            for field in ("procedure_id", "procedure_version", "procedure_digest")
        )
        != key
    ):
        raise BundleError(
            "corrupt", "Retained native digest differs from session readback"
        )
    if qualification is None:
        qualify_known(resolved["source"], resolved["binding"], preview)
    else:
        from adaptive_suitability import qualify_prepared

        result = qualify_prepared(
            repository,
            qualification["assignment"],
            client=client,
            assessment=qualification.get("assessment"),
            combined_task_plan=qualification.get("combined_task_plan", False),
            source_path=Path(resolved["path"]) / "procedure.yaml",
            binding_path=Path(resolved["path"]) / "binding.json",
            in_session=True,
            source_reader=source_reader,
        )
        if result["status"] not in {"qualified", "qualified-known"}:
            raise BundleError(
                "not-established", "Current exact suitability remains due", result
            )
        resolved["qualification"] = result
    resolved["preview"] = preview
    return resolved


def selected_session(
    repository,
    procedure,
    *,
    roots,
    entrypoint,
    route=None,
    client,
    bootstrap=None,
    qualification=None,
):
    """Resolve and validate an admitted session without repeating adoption checks."""
    bundle = resume_selected(
        repository,
        roots,
        procedure,
        client=client,
        bootstrap=bootstrap,
        qualification=qualification,
    )
    selection_contract(
        bundle["source"], bundle["binding"], entrypoint, route, qualification
    )
    return {
        "status": "ready",
        "binding": bundle["binding"],
        "source": bundle["source"],
        "preview": bundle["preview"],
        "retention": bundle,
    }
