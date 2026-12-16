#!/usr/bin/env python3
"""Inspect or recover admitted work; explicitly consented atomic replacement is separate."""

import argparse
import importlib.util
import json
import shutil
import sys
from pathlib import Path


def local_inputs(arguments, qualification):
    from adaptive_admission import NativeClient, check_selected_pair, installed_package
    from adaptive_bundles import roots_for
    from adaptive_definitions import definition_id
    from adaptive_entrypoint import generation_for
    from adaptive_execution import invocation_assignment, scoped_runtime_preflight
    from adaptive_native_runtime import require, strict_json

    generation_for(arguments.generation)
    action = arguments.action
    required, optional = {
        "inspect": ("source group binding", "graph qualification review_route"),
        "retain": ("source group binding write_root qualification", "review_route"),
        "resume": ("qualification", "session bootstrap review_route"),
        "context": ("qualification", "session bootstrap review_route"),
        "transition-plan": (
            "qualification transition_input",
            "session bootstrap review_route",
        ),
        "apply": ("qualification operation_input", "review_route consent"),
        "transition-recover": (
            "qualification transition_input",
            "review_route consent",
        ),
    }.get(action, ("", ""))
    require(
        action != "transition", "V3 preserve-start must use apply", "authority-required"
    )
    if arguments.installed_package is not None and action == "inspect":
        require(
            arguments.entrypoint
            in {"epic-handler", "epic-squad", "initiative-commander"},
            "Choose an Epic or Initiative package owner",
        )
        required, optional = "installed_package graph", ""

    required, optional = set(required.split()), set(optional.split())
    supplied = {
        name
        for name in [
            "source",
            "group",
            "binding",
            "graph",
            "installed_package",
            "write_root",
            "qualification",
            "review_route",
            "session",
            "bootstrap",
            "operation_input",
            "transition_input",
            "consent",
            "replay",
            "customization_basis",
        ]
        if getattr(arguments, name, None) is not None
        and getattr(arguments, name) is not False
    }
    if qualification is not None:
        supplied.add("qualification")
    require(
        required <= supplied <= required | optional,
        "Missing or conflicting action arguments",
        "invalid-arguments",
    )
    require(
        all(getattr(arguments, name, None) != "" for name in supplied),
        "Action arguments must be nonempty",
        "invalid-arguments",
    )
    if arguments.installed_package is not None:
        package = installed_package(arguments.installed_package, generation=3)
        require(
            arguments.entrypoint in package["binding"]["entrypoints"],
            "Installed pair does not support the selected entrypoint",
            "incompatible",
        )
    if qualification is None and arguments.qualification:
        qualification = strict_json(Path(arguments.qualification).read_bytes())
    from adaptive_bundles import resolve_workspace_target

    if (
        getattr(arguments, "workspace", None) is not None
        or getattr(arguments, "worktree", None) is not None
        or getattr(arguments, "workspace_kind", None) is not None
    ):
        _, repository, workspace_kind, selector_flag = resolve_workspace_target(
            repository=getattr(arguments, "repository", None),
            workspace=getattr(arguments, "workspace", None),
            worktree=getattr(arguments, "worktree", None),
            workspace_kind=getattr(arguments, "workspace_kind", None),
        )
    else:
        repository = Path(arguments.repository).expanduser().resolve()
        workspace_kind = "git_worktree"
        selector_flag = getattr(arguments, "selector_flag", None)
    if arguments.entrypoint == "initiative-commander" and action != "inspect":
        require(
            workspace_kind == "directory",
            "Initiative runtime requires an isolated non-Git directory workspace (DIRWS)",
            "incompatible",
        )
    request_path = arguments.operation_input or arguments.transition_input
    operation = strict_json(Path(request_path).read_bytes()) if request_path else None
    consent = (
        strict_json(Path(arguments.consent).read_bytes()) if arguments.consent else None
    )
    if arguments.source:
        paths, _, binding = check_selected_pair(
            repository,
            arguments.source,
            arguments.group,
            arguments.binding,
            arguments.entrypoint,
        )
        roots = roots_for(repository, arguments.root)
        require(
            all(any(path.is_relative_to(root) for root in roots) for path in paths),
            "Selected pair is outside the approved roots",
            "unsafe",
        )
        route = arguments.review_route
        if binding["family"] in {"design", "diagnosis", "initiative"}:
            allowed = {"not-applicable"}
        else:
            allowed = {"mulgae", "herdr", "subagent-review", "waived"}
            if arguments.entrypoint == "epic-squad":
                allowed.add("not-required")
        require(
            route is None or route in allowed,
            "Review route is unavailable for the selected entrypoint",
            "route-unavailable",
        )
        if qualification is not None:
            assignment = invocation_assignment(qualification)
            plan = assignment["target"]["procedure_plan"]
            generation_for(plan.get("generation", arguments.generation))
            require(
                plan.get("entrypoint") == arguments.entrypoint
                and plan.get("family") == binding["family"]
                and Path(assignment["work"]["repository"]).resolve() == repository,
                "Selected invocation differs from the qualified pair or worktree",
                "incompatible",
            )
            require(
                assignment["authority"]["review"].get("route") in allowed
                and (
                    route is None
                    or route == assignment["authority"]["review"].get("route")
                ),
                "Selected review route differs from its assignment",
                "route-unavailable",
            )
            if action == "retain":
                from adaptive_suitability import retention_scope

                prepared = assignment["target"].get("prepared_definition")
                require(
                    prepared is None
                    or (
                        isinstance(prepared, dict)
                        and prepared.get("generation") == 3
                        and prepared.get("bundle_id") == definition_id(binding)
                        and prepared.get("base") == binding["base"]
                        and prepared.get("group") == binding["group"]
                    ),
                    "Prepared assignment differs from the selected v3 pair",
                    "incompatible",
                )
                client_kwargs = {}
                if workspace_kind != "git_worktree":
                    client_kwargs["workspace_kind"] = workspace_kind
                if selector_flag == "--workspace":
                    client_kwargs["selector_flag"] = selector_flag
                retention_scope(
                    repository,
                    assignment,
                    NativeClient(
                        repository,
                        arguments.podway or "",
                        generation=arguments.generation,
                        **client_kwargs,
                    ),
                    roots=roots,
                    write_root=arguments.write_root,
                )
    if action in {
        "resume",
        "context",
        "apply",
        "transition-plan",
        "transition-recover",
    }:
        scoped_runtime_preflight(
            repository,
            arguments.root,
            arguments.entrypoint,
            qualification,
            route=arguments.review_route,
            session=arguments.session,
            bootstrap=arguments.bootstrap,
            operation=operation,
            consent=consent,
            readback_only=action == "transition-recover",
            proposing=action == "transition-plan",
            workspace_kind=workspace_kind,
        )
    return qualification, operation, consent


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "action",
        choices=(
            "inspect",
            "retain",
            "resume",
            "context",
            "apply",
            "transition-plan",
            "transition",
            "transition-recover",
        ),
    )
    parser.add_argument("--repository")
    parser.add_argument("--workspace", help="Absolute Podway workspace path")
    parser.add_argument(
        "--worktree", help="Git worktree alias (mutually exclusive with --workspace)"
    )
    parser.add_argument(
        "--workspace-kind",
        choices=("git_worktree", "directory"),
        help="Explicit Podway workspace kind (directory requires --workspace)",
    )
    parser.add_argument("--root", action="append", default=[])
    parser.add_argument("--source")
    parser.add_argument("--group", help="Exact v3 Execution Group source")
    parser.add_argument("--generation", type=int, choices=(3,), default=3)
    parser.add_argument("--operation-input", help="Closed v3 native operation JSON")
    parser.add_argument(
        "--installed-package",
        help="Registered Epic Handler or Squad source locator for inspect --graph",
    )
    parser.add_argument(
        "--graph",
        action="store_true",
        help="Project selected source declarations with inspect",
    )
    parser.add_argument("--write-root")
    parser.add_argument("--entrypoint")
    parser.add_argument("--review-route")
    parser.add_argument(
        "--podway-opt-out",
        action="store_true",
        help="Use the approved opted-out Design or Squad path without Podway discovery or rendering",
    )
    parser.add_argument("--bootstrap")
    parser.add_argument("--session", help="Exact continuation session ID")
    parser.add_argument("--binding", help="Exact adaptive binding JSON path")
    parser.add_argument(
        "--qualification", help="Ordinary assignment/assessment context JSON file"
    )
    parser.add_argument("--customization-basis")
    parser.add_argument("--podway")
    parser.add_argument(
        "--transition-input",
        help="Disclosed transition arguments or retained exact checkpoint JSON",
    )
    parser.add_argument(
        "--consent", help="Actual explicit user consent for the exact disclosure JSON"
    )
    parser.add_argument(
        "--replay",
        action="store_true",
        help="After native lookup and readback, replay only the original request/key",
    )
    arguments = parser.parse_args()
    if arguments.installed_package is not None:
        sys.dont_write_bytecode = True
    from adaptive_entrypoint import (
        EntryPointError,
        branch,
        resolve_cli_selector_syntax,
        resolve_cli_workspace_target,
    )

    try:
        raw_target, _ = resolve_cli_selector_syntax(
            repository=arguments.repository,
            workspace=arguments.workspace,
            worktree=arguments.worktree,
            workspace_kind=arguments.workspace_kind,
        )
        skipped = branch(
            raw_target, arguments.entrypoint, opt_out=arguments.podway_opt_out
        )
        if skipped is not None:
            if any(
                (
                    arguments.source,
                    arguments.group,
                    arguments.binding,
                    arguments.operation_input,
                    arguments.session,
                    arguments.transition_input,
                    arguments.consent,
                    arguments.installed_package,
                )
            ):
                raise EntryPointError("Podway opt-out conflicts with native inputs")
            print(json.dumps(skipped, sort_keys=True))
            return 0
        _, resolved_target, workspace_kind, selector_flag = (
            resolve_cli_workspace_target(
                repository=arguments.repository,
                workspace=arguments.workspace,
                worktree=arguments.worktree,
                workspace_kind=arguments.workspace_kind,
            )
        )
        arguments.repository = str(resolved_target)
        arguments.workspace = None
        arguments.worktree = None
        arguments.workspace_kind = workspace_kind
        arguments.selector_flag = selector_flag
        if arguments.entrypoint is None or not arguments.root:
            raise EntryPointError(
                "Native admission requires --entrypoint and approved --root values"
            )
        from adaptive_bundles import BundleError

        local = local_inputs(arguments, None)
        arguments.podway = arguments.podway or shutil.which("podway")
        if not arguments.podway:
            raise BundleError(
                "missing-prerequisite", "Podway executable is unavailable"
            )
        if workspace_kind == "directory":
            arguments.repository = str(resolved_target)
        else:
            inspector_path = (
                Path(__file__).resolve().parents[1]
                / "skills/dev-setup/scripts/inspect_tools.py"
            )
            spec = importlib.util.spec_from_file_location(
                "adaptive_setup_inspector", inspector_path
            )
            inspector = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(inspector)
            arguments.repository = str(
                inspector.resolve_repository(arguments.repository, 30)
            )
        result = run_v3(arguments, local[0], local=local)
        print(json.dumps(result, sort_keys=True))
        return 0
    except ModuleNotFoundError as error:
        print(
            json.dumps(
                {
                    "status": "missing-prerequisite",
                    "dependency": error.name,
                    "continuation": {
                        "skill": "aquarium:dev-setup-global",
                        "component": "aquarium-python",
                    },
                    "interpreter": sys.executable,
                }
            )
        )
        return 2
    except (EntryPointError, ValueError, OSError, KeyError, TypeError) as error:
        print(
            json.dumps(
                {
                    "status": getattr(error, "code", "runtime-failure"),
                    "message": str(error),
                    "interpreter": sys.executable,
                    "details": getattr(error, "details", {}),
                }
            )
        )
        return 2


def run_v3(arguments, qualification, *, local=None):
    from adaptive_admission import NativeClient, selected_pair_graph
    from adaptive_execution import (
        execution_context,
        joined_pair_graph,
        scoped_apply,
        scoped_retain,
    )
    from adaptive_native_runtime import require

    qualification, operation, consent = (
        local if local is not None else local_inputs(arguments, qualification)
    )
    repository = Path(arguments.repository)
    workspace_kind = getattr(arguments, "workspace_kind", None) or "git_worktree"
    selector_flag = getattr(arguments, "selector_flag", None)
    client_kwargs = {}
    if workspace_kind != "git_worktree":
        client_kwargs["workspace_kind"] = workspace_kind
    if selector_flag == "--workspace":
        client_kwargs["selector_flag"] = selector_flag
    client = NativeClient(
        repository,
        arguments.podway,
        generation=3,
        **client_kwargs,
    )
    action = arguments.action
    if action == "inspect":
        if qualification is None and arguments.review_route is not None:
            qualification = {"context": {"review": {"route": arguments.review_route}}}
        result = selected_pair_graph(
            repository,
            arguments.source,
            arguments.group,
            arguments.binding,
            client=client,
            entrypoint=arguments.entrypoint,
            package_locator=arguments.installed_package,
            qualification=qualification,
        )
        if arguments.graph:
            result["graph"] = joined_pair_graph(result)
        return result
    if action == "retain":
        require(
            all(
                (
                    arguments.source,
                    arguments.group,
                    arguments.binding,
                    arguments.write_root,
                )
            ),
            "Pair retention requires Base, Group, binding and an approved write root",
        )
        return scoped_retain(
            repository,
            arguments.root,
            arguments.entrypoint,
            client,
            qualification,
            source=arguments.source,
            group=arguments.group,
            binding=arguments.binding,
            write_root=arguments.write_root,
        )
    if action in {"resume", "context", "transition-plan"}:
        current = execution_context(
            repository,
            roots=arguments.root,
            entrypoint=arguments.entrypoint,
            qualification=qualification,
            client=client,
            session=arguments.session,
            bootstrap=arguments.bootstrap,
            route=arguments.review_route,
        )
        if action == "transition-plan":
            proposed = operation
            expected = current["expected"]
            require(
                proposed["command"] == "session.start_replace"
                and current.get("lifecycle") == "running"
                and proposed["expected"] == {**expected, "operation": None},
                "Preserve disclosure requires the exact current running predecessor",
            )
            from adaptive_bundles import sha256
            from adaptive_definitions import canonical_json

            return {
                "status": "consent-required",
                "expected": proposed["expected"],
                "successor_bundle_id": proposed["input"]["successor_bundle_id"],
                "input_digest": sha256(canonical_json(proposed["input"])),
                "reason": proposed["input"]["reason"],
            }
        return current
    return scoped_apply(
        repository,
        arguments.root,
        arguments.entrypoint,
        qualification,
        client,
        operation,
        consent=consent,
        route=arguments.review_route,
        readback_only=action == "transition-recover",
    )


if __name__ == "__main__":
    raise SystemExit(main())
