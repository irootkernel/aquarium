---
name: dev-setup
description: "Diagnose and configure repo-local .podway, .mulgae, .gaori, Sorage Project, MCP, Herdr readiness, and root AGENTS.md/CLAUDE.md migration. Not for global tool installs, Aquarium plugin updates, or Sorage broker/Handoff use."
---

# Repository Development Setup

Read [commit-attribution.md](../../references/commit-attribution.md) for message formatting and change origins, within this skill's existing effect boundaries.

Diagnose the repository first, propose only changes supported by repository evidence, and leave supported user-global development tool installation and updates to `$aquarium:dev-setup-global`. Route requests to install or update only the Aquarium plugin directly to the host's plugin-management flow without repository or global setup diagnosis.

This skill owns root `AGENTS.md` guidance and migration of an existing root `CLAUDE.md`. A general setup always reviews the complete guidance against the standard structure and behavior, then proposes a full reorganization where needed. `$aquarium:docs-setup` owns documentation structure, roadmap identity and explicit directory-guidance adoption or migration under the [shared contract](../../references/directory-agent-guidance.md). Root setup adds basic discovery and maintenance rules without adopting coverage, analyzing every feature or generating nested guides. Keep selected nested-guide work with `docs-setup`.

Read [podway-integration.md](../../references/podway-integration.md) only when Podway is selected by the request, repository guidance, or an Aquarium readiness requirement. Read the applicable sections of [the shared tool catalog](../../references/tool-catalog.md) for every repository component in scope. Read these skill-local references at their workflow boundaries:
- Read [agents-guidance.md](references/agents-guidance.md) whenever root operating guidance is in scope.
- Read [component-configuration.md](references/component-configuration.md) before configuring Mulgae, Gaori, Sorage, or Podway repository state, validating bundle MCP/role/slug targets, or reconciling `AGENTS.md`/`CLAUDE.md` diffs.
- Read [terminal-recording.md](references/terminal-recording.md) before preparing `aquarium-production-status-attempt/v1`, processing `dev-setup-bundle` or continuation intake, submitting `aquarium-production-status-record/v1`, or formatting the final report.

Do not use this skill for routine supported Procedure v3 observation, cancellation, discard or reset. Route those operations to `$use-podway`. Keep repository initialization, managed Procedure readiness, product-rename migration, and diagnosis of legacy Store, writer mismatch or retired configuration here. Hand off any separately approved runtime discard to `$use-podway` under the catalog's exact-worktree upgrade contract.

For an explicit Herdr review-readiness or migration request, use the [Herdr catalog entry](../../references/tool-catalog.md#herdr) and [migration contract](../../references/herdr-migration.md). Diagnose only that selected route; general repository setup does not require or probe Herdr for peer routes. Keep native host setup separate from an exact managed-source or guidance update, and preserve custom Procedures and active snapshots.

Requests such as "configure Sorage for this repository" or "register this Sorage Project" select this skill and only the Sorage setup scope plus its direct prerequisites. Confirm the native Project identity and approve its exact mutation through the catalog. They do not authorize broker discovery, inbox or outbox reads, Handoff processing, Memo reads and writes, or Exchange participation; those require explicit authorization through `$use-sorage`, `$start-exchange`, or `$join-exchange`.

When called by [setup](../setup/SKILL.md), retain its bounded established facts, refresh affected state and reuse concrete covered approvals under the [phase handoff contract](../../references/setup-orchestration.md). Preserve an existing candidate's original change-origin separately from native recording.

## Establish Scope From Evidence

Read [project toolchains](../../references/project-toolchains.md) for general setup or a scoped mise request, adding `--include-project-toolchains` to the inspector only in those scopes. Omit it for an unrelated component continuation or development-only bundle target; the unchanged manifest does not select mise. Handle project toolchain adoption through a separate scoped `dev-setup` request. Consume `project_toolchains` inspector facts, preserve existing declarations, and propose adoption separately from global mise preparation and runtime installation. A scoped `mise` request does not select unrelated repository components or guidance changes.

If mise is missing or its external version probe is degraded, stop the dependent toolchain proposal and return the scoped global preparation continuation. For an unsafe or unverifiable PATH selection, report `selection_state` and reconcile the selected path and its owner before rerunning diagnosis; a global version check does not resolve repository ownership or a relative selection. Do not probe a refused executable or infer installation authority. Continue independent components. General diagnosis does not authorize adoption, runtime installation or a mise-scoped terminal record.

1. Record the requested working directory (or current working directory when omitted), resolve it to one Git root, and inspect applicable instructions, branch, upstream, staged, unstaged, untracked, and conflict state.
2. Resolve this skill's directory and run `python3 -I <skill-directory>/scripts/inspect_tools.py --repository <git-root> --host <agy|claude|codex|zcode>` (always passing the active Coordinator's host, or an explicitly targeted host), adding only the flags required for repository components selected by explicit request, repository files or guidance, or an Aquarium readiness contract. Add `--include-podway` for Podway readiness and `--require-mulgae-mcp` when repository authority requires Mulgae MCP readiness to affect status. Add `--include-haepari`, optionally narrowing with `--haepari-resource <id>`, only for an explicitly requested Haepari readiness check; its controller probes honor the explicit `HAEPARI_HOME` root and never assume a default installation, and its resource doctor is the only probe that reaches the guest, read-only. For Sorage (`v0.1.6+`), start with version-only inventory, use native `preflight --json` in Plan Mode, and defer `--include-sorage` (`doctor` and Project resolution, admitted only on `compatible`) to execution mode under the [Sorage catalog](../../references/tool-catalog.md#sorage).
3. Select only evidenced repository components: Sanho workspace state; the selected Mulgae release's supported configuration, local configuration, bootstrap or refresh, and project MCP; Gaori repository config, active rules, ignore policy, and project MCP; Sorage Project binding and `.sorage/` ignore or tracking safety; Podway workspace, managed Procedures, migrations, and legacy recovery; and root `AGENTS.md` operating guidance with migration of an existing root `CLAUDE.md`.
4. Treat an absent optional tool component with no repository evidence as out of scope, not missing. An explicit component request adds that component to scope. General setup includes root guidance even when the files are absent. A request limited to a tool or a scoped continuation stays within that component and its direct prerequisites; it does not add a full guidance review. Honor explicit guidance exclusions, including bundle `agents_guidance: skip`.
5. Never ask the user to choose `Install and configure`, `Diagnose only`, or `Skip`, and never ask whether to `Show proposal`, `Diagnose only`, or `Skip`. Diagnosis is automatic. For tool configuration, report no change when ready and otherwise prepare the smallest exact proposal. For guidance, follow [component-configuration.md](references/component-configuration.md).

If Python is unavailable or inspection fails, report the gap and perform the same read-only discovery manually. Do not install Python as a side effect. For inspection that requires YAML, including `--include-podway` and selected `--podway-*` admission/resume paths, use `python3 -I <plugin-root>/tools/aquarium-python/runtime.py run skills/dev-setup/scripts/inspect_tools.py` with the same arguments instead. Resolve `<plugin-root>` as the parent of this installed skill's `skills/` directory. Ordinary bootstrap inspection remains available without the shared environment. Use the shared [Aquarium Python runtime](../../references/python-runtime.md). A missing or broken environment needs the scoped `dev-setup-global` continuation for `aquarium-python`; do not install packages into the target project or select a project interpreter as a dependency workaround. Preserve managed canonical copies, adopted repository obligations, ignored exact local bundles and optional reusable library sources as distinct roles under [the tool catalog](../../references/tool-catalog.md) and [adaptive procedures](../../references/adaptive-procedures.md).

Never read credential values or open `.env*`, authentication, key, token, secret, or credential files. Use repository authorities, safe placeholders, and redacted native readiness only. Do not create or read `.aquarium` or another central selection file.

## Trust Canonical Global Installations

This skill may inspect an owning global executable only through the bounded version, compatibility, and readiness probes required to diagnose a selected repository component. For a canonical user-global skill path under `~/.agents/skills`, or the active canonical Codex skill root where an upstream contract requires it, check only whether the path exists. Do not read its files, validate frontmatter, follow or reject symlinks, hash content, enumerate duplicates, contact upstream, or ask about installation or freshness.

Existence here means the repository workflow may use the global skill. Exact tree safety, provenance, duplicate detection, exact-upstream compatibility, and freshness belong exclusively to `$aquarium:dev-setup-global`.

Stop the dependent proposal when a required global executable or canonical skill path is absent, the owning CLI reports an incompatible runtime, a required user-global MCP registration is missing or degraded, or selected Sorage diagnosis reports `initialization_required` or `not_initialized`.

For gaps in registered components managed by `$aquarium:dev-setup-global`, return an exact continuation naming that skill, the affected component, the canonical Git root and requesting workflow, the bounded observed reason code, and the exact repository request to resume after global repair.

Do not offer to install, upgrade, replace, or compare global state from this skill.

## Respect Host Mode

In Plan Mode, run every non-mutating repository diagnostic available and return exact proposed repository diffs or actions only for verified gaps. Never mutate files or native state. A diagnostic such as Sorage Project resolution that may open and migrate local state is deferred as an execution-phase prerequisite and must not become a question merely because it cannot run in Plan Mode.

Outside Plan Mode, use the same automatic discovery. Before each persistent action, show the exact command or complete diff, target paths, side effects, preserved state, verification, and backup policy when replacement or removal is involved. Establish `Choose a Backup Policy for Existing State` from [the shared tool catalog](../../references/tool-catalog.md) before the first action-specific approval for an overwrite or removal, then obtain the action-specific approval required by the host. Re-read every target immediately before an approved mutation and invalidate stale approval.

An explicit diagnosis-only request suppresses mutation proposals. A scoped continuation inspects only the named repository component and its direct prerequisites.

## Component Setup, Guidance, Recording, and Reporting

- **Component configuration and root guidance**: Follow [component-configuration.md](references/component-configuration.md) for Sanho, Mulgae (`prerequisite_gaps`, `herdr_zcode`, `config_provider_retired`), Gaori, Sorage (`v0.1.6+`, `aquarium-dev-setup-inspection.v29`), Podway (`procedure_v3`, `product_rename`), bundle MCP/slug/artist alignment, and full `AGENTS.md`/`CLAUDE.md` reorganization against [agents-guidance.md](references/agents-guidance.md).
- **Bundle intake, status attempts, and recording**: Follow [terminal-recording.md](references/terminal-recording.md) for `aquarium-status` (`current` prerequisite), `aquarium-production-status-attempt/v1` creation, `dev-setup-bundle` validation, `aquarium-production-status-record/v1` submission via `python3 <plugin-root>/tools/aquarium-status/install.py run-bundled --source <plugin-root>/tools/aquarium-status record`, `aquarium-production-status-recording-result/v1`, [production-status.md](../../references/production-status.md), and the final report contract.
