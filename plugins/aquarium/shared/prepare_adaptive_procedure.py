#!/usr/bin/env python3
"""Select or prepare Procedure source from an ordinary Executor assignment."""

import argparse
import json
import sys
from pathlib import Path


def main():
    parser = argparse.ArgumentParser(description=__doc__)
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
    parser.add_argument("--generation", type=int, choices=(3,), default=3)
    parser.add_argument(
        "--assignment",
        required=True,
        help="Ordinary aquarium.assignment/v3 JSON file, or - for stdin",
    )
    parser.add_argument(
        "--podway",
        help="Exact supported binary; required only for approved preparation",
    )
    parser.add_argument(
        "--bootstrap",
        action="store_true",
        help="Prepare initial suitability recording for a changed/new definition; unchanged reuse keeps its source.",
    )
    parser.add_argument(
        "--podway-opt-out",
        action="store_true",
        help="Continue opted-out Design or Squad without native or source preparation",
    )
    args = parser.parse_args()
    try:
        text = (
            sys.stdin.read()
            if args.assignment == "-"
            else Path(args.assignment).read_text()
        )
        assignment = json.loads(text)
    except (ValueError, OSError, RecursionError) as error:
        print(
            json.dumps(
                {"status": "invalid-input", "message": str(error), "details": {}}
            )
        )
        return 2
    from adaptive_entrypoint import (
        EntryPointError,
        branch,
        resolve_cli_selector_syntax,
        resolve_cli_workspace_target,
    )

    target = assignment.get("target", {}) if isinstance(assignment, dict) else {}
    plan = target.get("procedure_plan", {}) if isinstance(target, dict) else {}
    entrypoint = plan.get("entrypoint") if isinstance(plan, dict) else None
    try:
        raw_target, _ = resolve_cli_selector_syntax(
            repository=args.repository,
            workspace=args.workspace,
            worktree=args.worktree,
            workspace_kind=args.workspace_kind,
        )
        skipped = branch(raw_target, entrypoint, opt_out=args.podway_opt_out)
        if skipped is not None:
            print(json.dumps(skipped, sort_keys=True))
            return 0
        _, resolved_target, workspace_kind, selector_flag = (
            resolve_cli_workspace_target(
                repository=args.repository,
                workspace=args.workspace,
                worktree=args.worktree,
                workspace_kind=args.workspace_kind,
            )
        )
        args.repository = str(resolved_target)
    except EntryPointError as error:
        print(json.dumps({"status": error.code, "message": str(error), "details": {}}))
        return 2
    try:
        from adaptive_admission import NativeClient
        from adaptive_bundles import BundleError
        from adaptive_definitions import DefinitionError
        from adaptive_preparation import prepare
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
    try:
        args.repository = str(Path(args.repository).expanduser().resolve())
        generation = {"generation": args.generation}
        mode = assignment["target"]["procedure_plan"]["mode"]
        if mode == "prepare" and not args.podway:
            raise BundleError(
                "missing-prerequisite",
                "Approved preparation requires an explicit Podway binary",
            )
        client_kwargs = {}
        if workspace_kind != "git_worktree":
            client_kwargs["workspace_kind"] = workspace_kind
        if selector_flag == "--workspace":
            client_kwargs["selector_flag"] = selector_flag
        client = (
            NativeClient(
                args.repository,
                args.podway,
                **client_kwargs,
                **generation,
            )
            if mode == "prepare"
            else None
        )
        print(
            json.dumps(
                prepare(
                    args.repository,
                    assignment,
                    client=client,
                    bootstrap=args.bootstrap,
                    opt_out=args.podway_opt_out,
                    **(
                        {"workspace_kind": workspace_kind}
                        if workspace_kind != "git_worktree"
                        else {}
                    ),
                    **generation,
                ),
                sort_keys=True,
            )
        )
        return 0
    except (
        BundleError,
        DefinitionError,
        ValueError,
        KeyError,
        TypeError,
        OSError,
        RecursionError,
    ) as error:
        code = getattr(error, "code", "invalid-input")
        if isinstance(error, DefinitionError):
            code = "incompatible"
        print(
            json.dumps(
                {
                    "status": code,
                    "message": str(error),
                    "details": getattr(error, "details", {}),
                }
            )
        )
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
