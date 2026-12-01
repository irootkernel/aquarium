---
name: dev-setup
description: "Diagnose and configure Aquarium repository-local tooling and root agent guidance. Use when the user invokes $aquarium:dev-setup or asks to initialize, repair, or audit project configuration such as .podway, .mulgae, .gaori, Sorage Project setup, registration or binding, project MCP, Herdr review readiness or Orca workflow-state migration, AGENTS.md, or migration of an existing root CLAUDE.md. Use $aquarium:dev-setup-global for supported user-global development tool installation or updates. Aquarium plugin installation and updates belong to the host plugin-management flow."
---

# Repository Development Setup

Read [commit-attribution.md](../../references/commit-attribution.md) for message formatting and change origins, within this skill's existing effect boundaries.

Diagnose the repository first, propose only changes supported by repository evidence, and leave supported user-global development tool installation and updates to `$aquarium:dev-setup-global`. Route requests to install or update only the Aquarium plugin directly to the host's plugin-management flow without repository or global setup diagnosis.

This skill owns root AGENTS.md guidance and migration of an existing root CLAUDE.md. A general setup always reviews the complete guidance against the standard structure and behavior, then proposes a full reorganization where needed. `$aquarium:docs-setup` owns documentation structure, roadmap identity and explicit directory-guidance adoption or migration under the [shared contract](../../references/directory-agent-guidance.md). Root setup adds basic discovery and maintenance rules without adopting coverage, analyzing every feature or generating nested guides. Keep selected nested-guide work with `docs-setup`.

Read [podway-integration.md](../../references/podway-integration.md) only when Podway is selected by the request, repository guidance, or an Aquarium readiness requirement. Read the applicable sections of [the shared tool catalog](../../references/tool-catalog.md) for every repository component in scope. Read [agents-guidance.md](references/agents-guidance.md) whenever root operating guidance is in scope.

Do not use this skill for routine supported Procedure v3 observation, cancellation, discard or reset. Route those operations to `$use-podway`. Keep repository initialization, managed Procedure readiness, product-rename migration, and diagnosis of legacy Store, writer mismatch or retired configuration here. Hand off any separately approved runtime discard to `$use-podway` under the catalog's exact-worktree upgrade contract.

For an explicit Herdr review-readiness or migration request, use the
[Herdr catalog entry](../../references/tool-catalog.md#herdr) and
[migration contract](../../references/herdr-migration.md). Diagnose only that
selected route; general repository setup does not require or probe Herdr for
peer routes. Keep native host setup separate from an exact managed-source or
guidance update, and preserve custom Procedures and active snapshots.

Requests such as "configure Sorage for this repository" or "register this Sorage Project" select this skill and only the Sorage setup scope plus its direct prerequisites. Confirm the native Project identity and approve its exact mutation through the catalog. They do not authorize broker discovery, inbox or outbox reads, Handoff processing, Memo reads and writes, or Exchange participation; those require explicit authorization through `$use-sorage`, `$start-exchange`, or `$join-exchange`.

When called by [setup](../setup/SKILL.md), retain its bounded established facts,
refresh affected state and reuse concrete covered approvals under the
[phase handoff contract](../../references/setup-orchestration.md). Preserve an
existing candidate’s original change-origin separately from native recording.

## Establish Scope From Evidence

Read [project toolchains](../../references/project-toolchains.md) for general
setup or a scoped mise request, adding `--include-project-toolchains` to the
inspector only in those scopes. Omit it for an unrelated component continuation
or development-only bundle target; the unchanged manifest does not select mise.
Handle project toolchain adoption through a separate scoped `dev-setup` request.
Consume `project_toolchains` inspector facts,
preserve existing declarations, and propose adoption separately from global mise
preparation and runtime installation. A scoped `mise` request does not select
unrelated repository components or guidance changes.

If mise is missing or its external version probe is degraded, stop the dependent
toolchain proposal and return the scoped global preparation continuation. For an
unsafe or unverifiable PATH selection, report `selection_state` and reconcile the
selected path and its owner before rerunning diagnosis; a global version check
does not resolve repository ownership or a relative selection. Do not probe a
refused executable or infer installation authority. Continue independent
components. General diagnosis does not authorize adoption, runtime installation
or a mise-scoped terminal record.

1. Record the requested working directory (or current working directory when omitted), resolve it to one Git root, and inspect applicable instructions, branch, upstream, staged, unstaged, untracked, and conflict state.
2. Resolve this skill's directory and run `python3 -I <skill-directory>/scripts/inspect_tools.py --repository <git-root>`, adding only the flags required for repository components selected by explicit request, repository files or guidance, or an Aquarium readiness contract. Add `--include-podway` for Podway readiness and `--require-mulgae-mcp` when repository authority requires Mulgae MCP readiness to affect status. Add `--include-haepari`, optionally narrowing with `--haepari-resource <id>`, only for an explicitly requested Haepari readiness check; its controller probes honor the explicit `HAEPARI_HOME` root and never assume a default installation, and its resource doctor is the only probe that reaches the guest, read-only. For Sorage (`v0.1.6+`), start with version-only inventory, use native `preflight --json` in Plan Mode, and defer `--include-sorage` (`doctor` and Project resolution, admitted only on `compatible`) to execution mode under the [Sorage catalog](../../references/tool-catalog.md#sorage).
3. Select only evidenced repository components: Sanho workspace state; the selected Mulgae release's supported configuration, local configuration, bootstrap or refresh, and project MCP; Gaori repository config, active rules, ignore policy, and project MCP; Sorage Project binding and `.sorage/` ignore or tracking safety; Podway workspace, managed Procedures, migrations, and legacy recovery; and root AGENTS.md operating guidance with migration of an existing root CLAUDE.md.
4. Treat an absent optional tool component with no repository evidence as out of scope, not missing. An explicit component request adds that component to scope. General setup includes root guidance even when the files are absent. A request limited to a tool or a scoped continuation stays within that component and its direct prerequisites; it does not add a full guidance review. Honor explicit guidance exclusions, including bundle `agents_guidance: skip`.
5. Never ask the user to choose `Install and configure`, `Diagnose only`, or `Skip`, and never ask whether to `Show proposal`, `Diagnose only`, or `Skip`. Diagnosis is automatic. For tool configuration, report no change when ready and otherwise prepare the smallest exact proposal. For guidance, follow the whole-file review below.

If Python is unavailable or inspection fails, report the gap and perform the same read-only discovery manually. Do not install Python as a side effect. For inspection that requires YAML, including `--include-podway` and selected
`--podway-*` admission/resume paths, use
`python3 -I <plugin-root>/tools/aquarium-python/runtime.py run skills/dev-setup/scripts/inspect_tools.py`
with the same arguments instead. Resolve `<plugin-root>` as the parent of this
installed skill's `skills/` directory. Ordinary bootstrap inspection remains
available without the shared environment. Use the shared
[Aquarium Python runtime](../../references/python-runtime.md). A missing or
broken environment needs the scoped `dev-setup-global` continuation for
`aquarium-python`; do not install packages into the target project or select a
project interpreter as a dependency workaround. Preserve managed canonical copies, adopted repository obligations, ignored exact local bundles and optional reusable library sources as distinct roles under [the tool catalog](../../references/tool-catalog.md) and [adaptive procedures](../../references/adaptive-procedures.md).

Never read credential values or open `.env*`, authentication, key, token, secret, or credential files. Use repository authorities, safe placeholders, and redacted native readiness only. Do not create or read `.aquarium` or another central selection file.

## Trust Canonical Global Installations

This skill may inspect an owning global executable only through the bounded version, compatibility, and readiness probes required to diagnose a selected repository component. For a canonical user-global skill path under `~/.agents/skills`, or the active canonical Codex skill root where an upstream contract requires it, check only whether the path exists. Do not read its files, validate frontmatter, follow or reject symlinks, hash content, enumerate duplicates, contact upstream, or ask about installation or freshness.

Existence here means the repository workflow may use the global skill. Exact tree safety, provenance, duplicate detection, exact-upstream compatibility, and freshness belong exclusively to `$aquarium:dev-setup-global`.

Stop the dependent proposal when a required global executable or canonical skill path is absent, the owning CLI reports an incompatible runtime, a required user-global MCP registration is missing or degraded, or selected Sorage diagnosis reports `initialization_required` or `not_initialized`.

For gaps in registered components managed by `$aquarium:dev-setup-global`, return an exact continuation naming that skill, the affected component, the canonical Git root and requesting workflow, the bounded observed reason code, and the exact repository request to resume after global repair.

Do not offer to install, upgrade, replace, or compare global state from this skill.

## Respect Host Mode

In Plan Mode, run every non-mutating repository diagnostic available and return exact proposed repository diffs or actions only for verified gaps. Never mutate files or native state. A diagnostic such as Sorage Project resolution that may open and migrate local state is deferred as an execution-phase prerequisite and must not become a question merely because it cannot run in Plan Mode.

Outside Plan Mode, use the same automatic discovery. Before each persistent action, show the exact command or complete diff, target paths, side effects, preserved state, verification, and backup policy when replacement or removal is involved. Establish `Choose a Backup Policy for Existing State` from the shared tool catalog before the first action-specific approval for an overwrite or removal, then obtain the action-specific approval required by the host. Re-read every target immediately before an approved mutation and invalidate stale approval.

Before preparing any terminal attempt, require the scoped global inspector to
report `aquarium-status` as `current`. A missing, outdated, or broken runtime is
a `$aquarium:dev-setup-global` continuation with its own proposal and approval;
an unsafe or unknown launcher is a blocker. Do not begin repository mutation
until the current runtime can read the predecessor row revision.

After canonical Git identity and full or scoped component intent are fixed, use
the canonical Git root's final NFC-normalized path component as the project
label. General setup without an explicit component limit is full; every
explicit component request or continuation is scoped to its sorted unique
component names, including `agents-guidance` when guidance is selected. Then
create one `aquarium-production-status-attempt/v1` immediately before
the first approved persistent setup mutation. Terminal no-op recording is also a
persistent action. Before creating its attempt or writing its record, show the
concrete scoped settlement and bundled recorder command, disclose the ledger and
language-observation effects, and obtain approval covering that recording. Carry
forward existing approval when it covers the recording; setup intent, component
scope, or approval for another attempt does not accept an unseen record. Re-read the
current row revision through `aquarium-status show --format json` after approval;
a missing row uses revision 0. A bundle-supplied attempt replaces local creation
and must be preserved byte-for-byte; use recording authority from its approved
handoff when that authority covers the action. Diagnosis, Plan Mode, and work
stopped before execution approval do not create an attempt.

Herdr readiness diagnosis creates no terminal attempt. For an approved migration
write, record managed Procedure changes under `podway` and root guidance changes
under `agents-guidance`, combining those components when both are selected.
Do not invent a `herdr` component in the recorder's closed vocabulary. Native
Herdr host setup and successor session lifecycle remain with their upstream tool
and owning workflow handler.

An explicit diagnosis-only request suppresses mutation proposals. A scoped continuation inspects only the named repository component and its direct prerequisites.

## Configure Repository Components

- Preserve the existing Sanho workspace, Mulgae, Gaori, Sorage, and Podway version, validity, approval, backup, and verification rules in the shared catalog, but apply only their repository-local portions.
- For selected Mulgae diagnosis, report the exact codes in `tools.mulgae.health.prerequisite_gaps` and preserve native readiness. When `prerequisite_continuations.herdr_zcode` is present, return `$aquarium:dev-setup-global --component herdr-zcode` with the canonical Git root, requesting workflow, observed codes, and scoped Mulgae diagnosis to resume. Reconcile unsafe identities before retrying. If global diagnosis isolates a Desktop gap, retain that upstream prerequisite in the report. Report `herdr_core` codes as upstream Herdr Core prerequisites outside Aquarium installation authority. Empty arrays can accompany other readiness errors. Follow the catalog's authorized shared-config migration for `config_provider_retired` and keep verification within version, offline Doctor, and applicable MCP registration.
- For an ordinary request without explicit MCP scope, prefer global Mulgae, Gaori, and Sorage registrations. For a bundle target, use its effective `global_mcp` and `local_mcp` lists as exact scope intent. Pass `--expected-mulgae-mcp` and `--expected-gaori-mcp`, and `--expected-sorage-mcp` with `global`, `local`, or `none` to the inspector for selected tools. A wrong effective scope is a mismatch even when another registration is valid; `none` is unrequested and does not hide existing tools. Create, change, or remove a registration only under its existing action-specific approval and preserve unrelated Codex configuration.
- For a bundle target with `sorage_project_slug`, compare it to the native resolved Project slug and binding kind. An existing different binding requires a bounded proposal, not a silent rebind. An omitted slug follows native discovery and identifier approval. Compare `mulgae_artist` with the effective enabled roles: `true` requires artist alongside the six non-UI roles, while `false` requires those six without artist. Propose an exact native configuration change for a mismatch; preserve provider, model, credential, and role-assignment choices and obtain the normal configuration approval. Do not infer UI intent from a path name.
- For Sorage (`v0.1.6+`, `aquarium-dev-setup-inspection.v27`), keep initialization, matching-prior-binary backup/restore preflight, one-way `schema 12/16` to `17` / `format 4` to `5` `backup run --as-user` migration, and 3-skill co-management with `$aquarium:dev-setup-global --component sorage`. `tools.sorage.agent_skills` tracks canonical presence of `use-sorage`, `start-exchange`, and `join-exchange`; `agent_skill` (`use-sorage`) remains the sole skill gate for repository `readiness_status`, while absent Exchange skills degrade `global_skill_readiness` and return a global continuation. Locally, respect `VAULT_CONTAINMENT` and legacy `/` binding isolation (`doctor` `bindings.nested` guiding separately approved `project rebind`/`project unbind`), disclose that archiving a Project or removing its last binding revokes Exchange session and notice claims atomically, and report that restored Installations require separately approved `sorage project bind` plus `sorage exchange material-revalidate`.
- For Podway, use `aquarium-dev-setup-inspection.v27` for five managed Base/Group
  pairs and their native/handler compatibility. Preserve same-ID customizations
  and distinguish aggregate setup readiness from exact selected admission.
  `trusted_global_skills` contains 17 presence entries. `tools.podway.agent_skill`
  aliases `use-podway`, `agent_skills` includes `create-podway-procedure`, and
  `global_skill_readiness` requires both. Global setup owns exact provenance.
  `migration_kinds.procedure_v3` diagnoses old managed files without deleting
  them or degrading otherwise ready v3 pairs. `product_rename` remains a
  readiness blocker. Worktree initialization, managed updates, runtime discard
  and workflow activation keep separate authority.

## Reconcile Repository Guidance

Review the complete AGENTS.md and any existing root CLAUDE.md during general setup or an explicit guidance request. Reuse verified repository facts while assessing structure, behavior, duplication, root byte size against the advisory cross-host thresholds in `agents-guidance.md` (`<= 12 KiB` target, `> 16 KiB` refactor warning, `> 20 KiB` AGY truncation hazard), immutable machine-parsed `Project Configuration` declarations (`## Project Configuration`, `Aquarium release notes:`, `Aquarium evidence root:`), and project-specific constraints. Check for Claude instruction files from the requested working directory through the Git root and its ancestors that prevent default AGENTS.md loading. Read only the root CLAUDE.md for migration; check other blocking files by existence alone. If a blocker would remain after root CLAUDE.md removal, report it, withhold that removal proposal, and do not report guidance ready. Continue independent setup components. An explicit diagnosis-only request reports findings without drafting a proposal.

When a change is needed:

1. Preserve the meaning of repository-specific rules, established user addressing/language sections, immutable machine-parsed `Project Configuration` declarations, applicable stricter constraints, unrelated content, and tool-managed blocks. Resolve actual semantic conflicts with the user.
2. Reorganize the full instruction body around the standard in `agents-guidance.md`, including its seven core behaviors, advisory size budget, and mandatory commit-message authority. Rewrite and consolidate common prose, move rules to their proper sections, keep pointers compact instead of copying manuals or bulky runbooks (replacing inline normative runbooks with a pointer only when the destination canonical document already contains them; otherwise retain them and recommend externalizing first via `$aquarium:document-update`, `$aquarium:docs-setup`, or a separately approved doc change), and remove duplication; do not limit the proposal to small additions or preserve the old arrangement for its own sake.
3. Include pre-invocation routing and guardrail references only for evidenced repository integrations and canonical global skills that exist. Do not inspect those global skill contents.
4. Show one complete AGENTS.md diff together with the proposed removal of an existing root CLAUDE.md only when no other loading blocker remains.
5. Apply only that exact diff under authorization that covers it and after a fresh target snapshot and loading-blocker check from the requested working directory. Use existing approval when it covers the displayed changes; otherwise obtain approval once.

When the full review establishes that AGENTS.md already satisfies the standard and root CLAUDE.md is absent, report no guidance change along with any advisory root size warning (`> 16 KiB` / `> 20 KiB`) and any loading blocker as an unresolved gap. Equivalent wording does not require a rewrite. Guidance approval never authorizes tool setup, staging, commit, or publication.

## Bundle and Continuation Intake

A `dev-setup-bundle` handoff must name the requesting skill, manifest digest, target index, canonical Git root, effective tools, effective `global_mcp` and `local_mcp` lists, `sorage_project_slug` (or null), `mulgae_artist` boolean, and repository-guidance policy. When guidance is proposed, it must also supply the separately resolved requested working directory. Verify that directory still belongs to the canonical Git root and use it as the starting point for Claude loading-blocker checks. If it is missing or mismatched, stop guidance work for that target without substituting the root; continue independent components. Accept the full effective tool list only as target intent: process repository components and guidance here, while the bundle owner sends the global union once to `$aquarium:dev-setup-global`.

Reject unsupported tools, malformed or conflicting MCP scope lists, invalid Sorage slugs or artist values, or any request to read the manifest. Preserve per-target partial failure and return `ready`, `partial`, `failed`, `declined`, or `skipped` with an exact resumption request.

## Record Terminal Setup

The recording requirement does not authorize the write. Keep a terminal no-op
settlement pending until approval covers its record; create no attempt while
waiting for that approval.

For every attempt created here or supplied by the bundle, submit exactly one
`aquarium-production-status-record/v1` after the target reaches `ready`,
`partial`, `failed`, or `declined`. Populate completion time and only settled
`sanho` component observations. Preserve historical `aquarium_dev` records; do not manufacture a new channel observation or infer host detachment. Run the current bundled
recorder through the verified `aquarium-status` dependency runtime so the
recorded Aquarium version belongs to this plugin, not a stale PATH payload. Use
`python3 <plugin-root>/tools/aquarium-status/install.py run-bundled --source
<plugin-root>/tools/aquarium-status record` with the closed document on standard
input; do not import a cache path into the current agent process.

The recorder observes Go, Rust, Python, TypeScript, and Dart declarations from
the target repository during a new accepted record. Its v2 receipt reports
`language_status` separately. An unavailable language scan preserves any
previous observation and does not turn a successful setup record into a failed
recording. An exact record replay does not repeat the scan.

Return `aquarium-production-status-recording-result/v1` with exactly `schema`,
`status`, `attempt_id`, `receipt`, `retry_request`, and `problem_code`. Preserve
setup success if recording fails: return `failed`, the exact original record
document as `retry_request`, a closed problem code, and make the enclosing setup
result `partial`. A retry submits only that identical document to `record`; it
must not re-enter or repeat setup. If canonical identity was unavailable, return
`not_recordable` with a null attempt ID and do not write a row. Use the exact
fields, nullability rules, and closed problem codes in the
[production-status specification](../../references/production-status.md).

## Report

Lead the user-facing report with the setup goal targeted and whether it was achieved and verified, the concrete outcome (including failures, skipped checks, or gaps), and any remaining next step naming who acts, then provide the required workflow evidence below; keep `change-origin` and closed JSON result schemas unchanged.

When approved repository files changed, include their verified `change-origin` in the workflow result for a later separately authorized commit. Preserve an inherited coordinator owner when applicable. Report the origin separately from native receipts and closed JSON result schemas; it grants no staging or commit authority.

Report selected and out-of-scope repository components, diagnostic evidence, proposed or completed repository changes, deferred side-effectful diagnostics, global continuation gaps, status-recording result or exact record-only retry, verification, preserved worktree state, and whether staging, commit, or publication occurred. Do not report a global component as current or exact-upstream-verified; that claim belongs to `$aquarium:dev-setup-global`.
