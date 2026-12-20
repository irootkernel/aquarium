"""Selected known-source admission alongside existing legacy handler contracts."""

import json
import os
import re
import shutil
import subprocess
from pathlib import Path
from uuid import UUID

import yaml
from adaptive_bundles import (
    WORKSPACE_KINDS,
    BundleError,
    contained,
    publish_bundle,
    read_regular,
    resolve_bundle,
    roots_for,
    sha256,
    validate_directory_workspace_path,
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
    pair_key,
    parse_definition,
    validate_definition,
    yaml_safe_load,
)

SUCCESSOR_AUTHORING = "podway.successor-authoring-result/v1"
CONTEXT_REF_PATTERN = re.compile(
    r"aq:[a-z][a-z0-9]{0,31}:[a-z][a-z0-9-]{0,31}:[A-Za-z0-9][A-Za-z0-9._-]{0,186}"
)


def valid_context_ref(value):
    return (
        isinstance(value, str)
        and 8 <= len(value.encode("utf-8")) <= 256
        and bool(CONTEXT_REF_PATTERN.fullmatch(value))
    )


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


def resolve_podway_executable(repository, executable, environment):
    if os.sep in executable:
        return (repository / executable).resolve()
    search = os.pathsep.join(
        str(repository / path) for path in os.get_exec_path(environment)
    )
    selected = shutil.which(executable, path=search)
    if not selected:
        raise BundleError(
            "missing-prerequisite", "Selected Podway executable is unavailable"
        )
    return Path(selected).resolve()


_PODWAY_BOOLEAN_FLAGS = frozenset(
    {
        "-h",
        "--help",
        "-q",
        "--quiet",
        "-y",
        "--yes",
        "-f",
        "--force",
        "-v",
        "--verbose",
        "--json",
        "--no-color",
        "--dry-run",
        "--with-observation",
        "--archived",
        "--identity",
        "--read-schemas",
        "--repair",
        "--all",
        "--reactivate",
        "--stdin",
        "--check",
        "--clear",
        "--pass",
        "--fail",
        "--inconclusive",
    }
)


def _scan_global_selector_flags(arg_list):
    """Detect --workspace/--worktree only in option-flag position, never in flag values."""
    has_workspace_flag = False
    has_worktree_flag = False
    index = 0
    while index < len(arg_list):
        item = arg_list[index]
        if item == "--":
            break
        if item == "--workspace":
            has_workspace_flag = True
            index += 2
            continue
        if item.startswith("--workspace="):
            has_workspace_flag = True
            index += 1
            continue
        if item == "--worktree":
            has_worktree_flag = True
            index += 2
            continue
        if item.startswith("--worktree="):
            has_worktree_flag = True
            index += 1
            continue
        if (
            item.startswith("--")
            and "=" not in item
            and item not in _PODWAY_BOOLEAN_FLAGS
        ):
            index += 2
            continue
        index += 1
    return has_workspace_flag, has_worktree_flag


class NativeClient:
    """Read-only native checks, preserving error codes and exact source identity."""

    def __init__(
        self,
        repository,
        executable,
        timeout=30,
        environment=None,
        *,
        generation=3,
        workspace_kind="git_worktree",
        selector_flag=None,
    ):
        if type(generation) is not int or generation != 3:
            raise BundleError("unsupported", "Unsupported Aquarium generation")
        if workspace_kind not in WORKSPACE_KINDS:
            raise BundleError("invalid-input", "Unsupported workspace kind")
        if selector_flag is not None:
            if selector_flag not in ("--workspace", "--worktree"):
                raise BundleError(
                    "invalid-input", "Unsupported workspace selector flag"
                )
            if workspace_kind == "directory" and selector_flag == "--worktree":
                raise BundleError(
                    "invalid-input",
                    "Directory workspace requires --workspace, not --worktree",
                )
        self.generation = generation
        self.workspace_kind = workspace_kind
        self.raw_repository = Path(repository)
        if workspace_kind == "directory":
            self.repository = validate_directory_workspace_path(repository)
            self.selector_flag = "--workspace"
        else:
            self.repository = Path(repository).resolve()
            self.selector_flag = (
                "--worktree" if selector_flag is None else selector_flag
            )
        self.executable = str(executable)
        self.timeout = timeout
        self.environment = environment

    def read(self, arguments, command, schemas, *, cwd=None, include_envelope=False):
        if schemas and set(schemas) & {
            "podway.observation-result/v5",
            "podway.observation-result/v6",
            "podway.session-start-result/v4",
        }:
            raise BundleError(
                "unsupported", "Legacy native session contracts are retired"
            )
        arg_list = list(arguments)
        has_workspace_flag, has_worktree_flag = _scan_global_selector_flags(arg_list)
        if has_workspace_flag and has_worktree_flag:
            raise BundleError(
                "REQUEST_INVALID", "--workspace and --worktree are mutually exclusive"
            )
        static_route = command in {
            "help",
            "version",
            "completions",
        } or command.startswith(("procedure.", "preset."))
        if not static_route:
            if (
                has_workspace_flag
                and self.selector_flag == "--worktree"
                or has_worktree_flag
                and self.selector_flag == "--workspace"
            ):
                raise BundleError(
                    "REQUEST_INVALID",
                    "--workspace and --worktree are mutually exclusive",
                )
            if self.workspace_kind == "directory":
                validate_directory_workspace_path(self.raw_repository)
        executable = self.executable
        if cwd is not None and not Path(executable).is_absolute():
            executable = str(
                resolve_podway_executable(self.repository, executable, self.environment)
            )
        try:
            result = subprocess.run(
                [
                    executable,
                    "--contract-generation",
                    "2",
                    *(
                        []
                        if static_route or has_workspace_flag or has_worktree_flag
                        else [self.selector_flag, str(self.repository)]
                    ),
                    "--json",
                    *arg_list,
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
        self.successor_identity()
        config_bytes = read_regular(self.repository, Path(".podway/config.yaml"))
        if self.workspace_kind == "directory":
            validate_directory_workspace_path(self.raw_repository)
            try:
                config = yaml_safe_load(config_bytes)
            except yaml.YAMLError as exc:
                raise BundleError(
                    "WORKSPACE_CONFIG_INVALID",
                    "Directory workspace configuration is unreadable",
                ) from exc
            if (
                not isinstance(config, dict)
                or config.get("schema") != "podway.workspace/v4"
                or config.get("workspace_kind") != "directory"
            ):
                raise BundleError(
                    "WORKSPACE_CONFIG_INVALID",
                    "Directory workspace requires podway.workspace/v4 directory configuration",
                )
        doctor = self.read(["doctor"], "workspace.doctor", None)
        if doctor.get("healthy") is not True:
            raise BundleError("runtime-unavailable", "Native workspace is unhealthy")
        try:
            return self.observe()
        except BundleError as exc:
            if exc.code == "SESSION_NOT_FOUND":
                return None
            raise

    def preview(self, path, *, installed=False):
        return self.preview_member(path, installed=installed)["preview"]

    def identity(self, path):
        return self.preview_member(path)["key"]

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
            or tuple(map(int, version.groups())) < (0, 2, 20)
            or tuple(map(int, version.groups())) >= (0, 3, 0)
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
                "unsupported-runtime", "Podway v0.2.20+ (0.2.x) identity required"
            )
        return identity

    def read_profile(self):
        profile = self.read(
            ["version", "--read-schemas"],
            "version",
            {"podway.read-profile-result/v1"},
        )
        if (
            profile.get("product") != "podway"
            or profile.get("contract_manifest_schema") != "podway.contract-manifest/v2"
            or not valid_digest(profile.get("contract_manifest_digest"))
            or not isinstance(profile.get("read_schemas"), list)
        ):
            raise BundleError(
                "unsupported-runtime", "Podway read profile contract differs"
            )
        return profile

    def supports_context_refs(self):
        """Check version --read-schemas for session.context / context show support."""
        profile = self.read_profile()
        for entry in profile["read_schemas"]:
            if (
                not isinstance(entry, dict)
                or entry.get("route") != "session.context"
                or entry.get("command") != "context show"
            ):
                continue
            variants = entry.get("variants")
            if variants is None:
                continue
            if not isinstance(variants, list):
                raise BundleError(
                    "unsupported-runtime",
                    "Podway read profile variants contract differs",
                )
            if any(
                isinstance(variant, dict)
                and variant.get("schema") == "podway.session-context-result/v1"
                for variant in variants
            ):
                return True
        return False

    def context_show(
        self,
        *,
        session=None,
        archived=False,
        if_workspace_uuid=None,
        if_session_id=None,
    ):
        """Observer-only, write-free read of session correlation refs.

        Refs are attribution hints only and must never be loaded into model
        prompts or forwarded to model providers.
        """
        if archived and session is None:
            raise BundleError("invalid-input", "--archived requires --session")
        args = ["context", "show"]
        if session is not None:
            args.extend(("--session", uuid_argument(session)))
        if archived:
            args.append("--archived")
        result = self._successor_query(
            args,
            "session.context",
            "session-context-result/v1",
            if_workspace_uuid=if_workspace_uuid,
            if_session_id=if_session_id,
        )
        expected_fields = {
            "schema",
            "workspace",
            "session",
            "session_location",
            "session_ref",
            "context_refs",
        }
        if set(result.keys()) != expected_fields:
            raise BundleError(
                "unsupported-runtime", "Session context result fields differ"
            )
        actual_workspace = uuid_argument(result.get("workspace"))
        actual_session = uuid_argument(result.get("session"))
        location = result.get("session_location")
        refs = result.get("context_refs")
        if (
            (if_workspace_uuid is not None and actual_workspace != if_workspace_uuid)
            or (session is not None and actual_session != session)
            or (if_session_id is not None and actual_session != if_session_id)
            or location != ("archived" if archived else "current")
            or result.get("session_ref") != f"aq:podway:session:{actual_session}"
            or not isinstance(refs, list)
            or len(refs) > 16
            or len(set(refs)) != len(refs)
            or not all(valid_context_ref(ref) for ref in refs)
        ):
            raise BundleError("unsupported-runtime", "Malformed session context result")
        return result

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
        self.successor_identity()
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


def source_records(*, generation=3):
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


def installed_package(name, *, generation=3):
    key = "base" if generation == 3 else "source"
    records = source_records(generation=generation)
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
        for version, record in source_records(generation=2)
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


def known_source(source, *, group_source=None, generation=3):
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
        for version, row in source_records(generation=2)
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
        document = yaml_safe_load(source)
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
    record, document = known_source(source, generation=2)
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
    record, document = known_source(source, generation=2)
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
        if binding["family"] in {"design", "diagnosis", "initiative"}:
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
            document = yaml_safe_load(source)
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
            document = yaml_safe_load(source)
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
    generation=3,
):
    """Inspect an exact v3 pair, refusing retired single-document admission."""
    if type(generation) is not int or generation != 3:
        raise BundleError(
            "unsupported", "Selected admission requires Aquarium generation 3"
        )
    if runtime_ready is False:
        raise BundleError(
            "runtime-unavailable", "Selected native workspace is unhealthy"
        )
    repository = Path(repository).resolve()
    if package_locator is None:
        allowed = roots_for(repository, roots)
        paths, _, _ = check_selected_pair(
            repository, source_path, group_path, binding_path, entrypoint
        )
        if any(
            not any(path.is_relative_to(root) for root in allowed) for path in paths
        ):
            raise BundleError("unsafe", "Selected pair is outside the approved roots")
    if qualification is not None:
        assignment = qualification.get("assignment") or {}
        review = (assignment.get("authority") or {}).get("review") or {}
        if route is None:
            route = review.get("route")
        elif review.get("route") != route:
            raise BundleError(
                "route-unavailable", "Selected review route differs from its assignment"
            )
    proof = selected_pair_graph(
        repository,
        source_path,
        group_path,
        binding_path,
        client=client,
        entrypoint=entrypoint,
        package_locator=package_locator,
        qualification=qualification,
    )
    if route is not None or not graph:
        proof["review_route"] = selected_pair_review(
            proof["binding"], entrypoint, route
        )
    return proof


def selected_pair_review(binding, entrypoint, route):
    """Use the v3 capabilities already verified by pair qualification."""
    if binding["family"] in {"design", "diagnosis", "initiative"}:
        if route not in {None, "not-applicable"}:
            raise BundleError(
                "route-unavailable", "Review is inapplicable to this pair"
            )
        return {"route": "not-applicable", "binding_check": None}
    allowed = {"mulgae", "herdr", "subagent-review", "waived"}
    if entrypoint == "epic-squad" and binding["entrypoints"] == ["epic-squad"]:
        allowed.add("not-required")
    signature = "aquarium.shared.review-route-binding/v3"
    verified_group = any(
        capability["signature"] == signature
        for node in binding["nodes"]["group"].values()
        for capability in node["capabilities"]
    )
    if route not in allowed or not verified_group:
        raise BundleError(
            "route-unavailable", "Selected pair has no verified review route"
        )
    return {"route": route, "binding_check": signature}


def check_selected_pair(repository, base_path, group_path, binding_path, entrypoint):
    """Check the exact selected source bytes without Git or Podway."""
    root = Path(repository).resolve()
    if not all((base_path, group_path, binding_path)):
        raise BundleError(
            "invalid-arguments", "Select both v3 sources and their binding"
        )
    paths = tuple(
        contained(root, Path(path)) for path in (base_path, group_path, binding_path)
    )
    base, group, definition = (read_regular(root, path) for path in paths)
    try:
        binding = parse_definition(definition)
        pair_key(binding)
        for name, raw, schema in (("base", base, BASE_V3), ("group", group, GROUP_V1)):
            document = native_document(raw, schema)
            pin = binding[name]
            if (document["id"], document["version"], sha256(raw)) != (
                pin["id"],
                pin["version"],
                pin["source_sha256"],
            ):
                raise BundleError("source-drift", "Selected pair differs from binding")
    except DefinitionError as error:
        raise BundleError("incompatible", str(error)) from error
    if entrypoint not in binding["entrypoints"]:
        raise BundleError(
            "incompatible", "Pair binding does not support the selected entrypoint"
        )
    return paths, (base, group, definition), binding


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
        root = repository
        (
            (base_path, group_path, binding_path),
            (source, group_source, binding_bytes),
            binding,
        ) = check_selected_pair(root, base_path, group_path, binding_path, entrypoint)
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
    if entrypoint == "initiative-commander" and (
        getattr(client, "workspace_kind", "git_worktree") != "directory"
    ):
        raise BundleError(
            "incompatible",
            "Initiative retention requires an isolated non-Git directory workspace (DIRWS)",
        )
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
    if isinstance(client, NativeClient):
        raise BundleError(
            "unsupported", "Resume needs the retained v3 pair and invocation"
        )
    if qualification is not None:
        from adaptive_suitability import resolver_scope

        resolver_scope(repository, qualification["assignment"], roots)
    key = tuple(procedure.get(field) for field in ("id", "version", "digest"))
    if not all(isinstance(value, str) and value for value in key):
        raise BundleError(
            "unsupported-runtime", "Native session lacks its exact Procedure tuple"
        )
    ws_kwargs = (
        {"workspace_kind": "directory"}
        if getattr(client, "workspace_kind", None) == "directory"
        else {}
    )
    resolved = resolve_bundle(
        repository,
        roots,
        key,
        native_identity=client.identity,
        bootstrap=bootstrap,
        **ws_kwargs,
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
    if entrypoint == "initiative-commander" and (
        getattr(client, "workspace_kind", "git_worktree") != "directory"
    ):
        raise BundleError(
            "incompatible",
            "Initiative runtime requires an isolated non-Git directory workspace (DIRWS)",
        )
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
