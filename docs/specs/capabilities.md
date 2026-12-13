# Capability Catalog

Development setup includes optional project toolchain adoption under
[project toolchains](../../plugins/aquarium/references/project-toolchains.md).
General repository setup and a mise-scoped request select static declarations
and inherited-PATH version diagnosis explicitly; unrelated scoped and bundle
requests retain their selected components. Global setup owns the optional mise
executable, outside production-binary readiness. Local adoption, runtime
preparation and status-runtime migration retain separate effect authority.

Public orchestration skills require an explicit matching request under host-neutral 3-class [skill invocation gating](../../plugins/aquarium/references/skill-invocation-gating.md) (`disable-model-invocation: true` across 27 Class 1/2 skills, concise `160–240`-character negative-triggered descriptions on 6 Class 3 implicit utilities, `< 24,000`-byte `SKILL.md` bodies with `skills/<name>/references/` handoffs, and ZCode `0.18.0`'s non-enforcement accepted as a host limitation backed by explicit invocation guidance and the commit gate). `version` also supports natural-language version lookup. `task-commit` may be selected when the user asks to commit in a roadmap repository or when an Aquarium workflow hands off an approved commit. `herdr-review-repeat` may be selected implicitly after an admitted standalone `herdr-review` when the user asks to apply valid feedback and iterate with the reviewer to consensus or negotiate a read-only consensus plan. The bounded `epic-handler` to `new-feature` design route and `$aquarium:tool-adoption`'s narrow Stage 1/2 composition of `new-feature` and `epic-handler`/`epic-squad`/`task-handler` described below are the other exceptions.

## Design and Discovery

| Skill | Invocation | Implemented responsibility | Boundary |
| --- | --- | --- | --- |
| `$aquarium:new-project` | Explicit | Produces an approved greenfield PRD and initial roadmap through Ouroboros-assisted discovery and QA | Creates design documents only; it does not implement the project |
| `$aquarium:new-feature` | Explicit, pre-execution `epic-handler` design route, or `$aquarium:tool-adoption` Stage 1 | Creates or revises one feature epic in an existing canonical roadmap (or registers one adoption Epic / single `EPIC-000` Task with a mandatory temporary Work Dossier under the narrow `tool-adoption` exception) | A routed design preserves the existing epic identity, writes within actual document scope and requires final applied-content acceptance; product execution and commits need separate authority |
| `$aquarium:refactor` | Explicit | Creates or revises one refactor or behavior-change epic | Does not implement the refactor |
| `$aquarium:war-room` | Explicit | Diagnoses one difficult bug, isolates root cause, and proposes the next work unit, confirms no corrective work is needed, or reports an incomplete investigation | Does not implement the fix |

These workflows use Ouroboros only for their explicitly approved discovery or QA leaf operations. Git-backed runs select Podway by default before the first managed-session mutation and may be explicitly opted out before that boundary.

## Task and Epic Delivery

| Skill | Invocation | Implemented responsibility | Boundary |
| --- | --- | --- | --- |
| `$aquarium:task-handler` | Explicit | Orchestrates one roadmap task through plan, implementation, verification, refinement, documentation, review, approval, and closeout | Requires one canonical task identity and never treats runtime state as roadmap authority |
| `$aquarium:task-plan` | Delegated or explicit resume | Explores one task and produces a decision-complete approved plan without mutation | Creates no goal, Podway session, source diff, or provider request |
| `$aquarium:task-implement` | Delegated or explicit resume | Implements the approved task scope against the current baseline | Does not redesign materially drifted requirements silently |
| `$aquarium:task-verify` | Delegated or explicit resume | Maps requirements to current tests and evidence, then runs authorized checks | A green command proves only the requirements mapped to it |
| `$aquarium:task-refine` | Delegated or explicit resume | Uses upstream Deslop and task-owned optimization on a verified diff | Requires exact staging authority and preserves unrelated staged content |
| `$aquarium:task-document` | Delegated or explicit resume | Updates current specifications, architecture, handoffs, release-note decision, and review status | Does not use documentation as a Git log or execution transcript |
| `$aquarium:document-update` | Explicit or assigned as due document work | Maintains affected canonical documents and guides without requiring a Task ID. Reports the release-note decision and prose-pass result | Applies authorized document effects or returns an exact proposal. Roadmap status, dossier deletion, staging, commits and native actions require separate authority |
| `$aquarium:task-review` | Delegated or explicit resume | Dispatches the selected Mulgae, Herdr, or fresh Subagent Review route, or performs an explicit coordinator waiver assessment, then locally adjudicates the complete task target | The plan recommends from scope, difficulty and impact; only the selected route's prerequisites apply, and provider findings remain advisory until verified locally |
| `$aquarium:task-close` | Delegated or explicit resume | Selects the terminal task state, obtains final approval, and hands off any commit | Does not infer commit or publication authority |
| `$aquarium:task-commit` | Commit request or delegated handoff | Reconciles roadmap lifecycle, roadmap-scoped or native Git identity, exact staging scope, Lore context, Sanho checks, and one authorized commit | A commit never authorizes amend, push, merge, or release |
| `$aquarium:epic-handler` | Explicit | Orders one epic's tasks, routes single-host native delegation across all four hosts through the shared runtime adapter (AGY Invoke-First default with opt-in Master-authorized selective `swarm` live-catalog pinning), completes task goals and commits, then audits and hardens the integrated epic | External prerequisites require exact committed revisions and independent evidence; exposes no `CLI + model` role-profile interface or Sorage Channel and redirects explicit role profiles to `$aquarium:epic-squad` |
| `$aquarium:epic-squad` | Explicit | Delivers one Epic with separate Task and Epic Evaluators, Task Operators, one active Writer and scoped corrections through the shared runtime adapter or Herdr | Omitted roles inherit native host delegation (AGY selective `swarm` stays locked to same-model board coordination without per-role pinning or cross-model switching); explicit `CLI + model` profiles route fail-closed through Herdr + Sorage Channel, including same-CLI and mixed teams |
| `$aquarium:tool-adoption` | Explicit | Adopts released versions of Aquarium's closed 9-tool ecosystem catalog (`podway`, `mulgae`, `gaori`, `sorage`, `sanho`, `dolgorae`, `haepari`, `haeryong`, `herdr-zcode`) inside `irootkernel/aquarium` across five modes (`execute`, `plan-only`, `register-only`, `audit-only`, `resume`) via read-only `audit_tool_adoption.py` audits and Podway `v3` Stage 1/2 composition | Fails closed with zero writes on any non-Aquarium repository (compensating for ZCode `0.18.0`'s unenforced `disable-model-invocation: true`), excludes external upstream tools, and keeps registration commits, separate Stage 2 Delivery envelope approval, compat/VM runs, host installs, and Dossier-deleting closeout behind separate authorities |

Four-host native delegation follows a three-tier runtime adapter ([ADR-0015](../architecture-decision-records/0015-unified-four-host-runtime-adapter.md), amending [ADR-0014](../architecture-decision-records/0014-agy-two-track-native-delegation.md) Decision 3): the host-neutral contract ([host-runtime-adapter.md](../../plugins/aquarium/references/host-runtime-adapter.md)), per-host variation profiles ([AGY](../../plugins/aquarium/references/hosts/agy.md), [Claude Code](../../plugins/aquarium/references/hosts/claude.md), [Codex](../../plugins/aquarium/references/hosts/codex.md), and [ZCode](../../plugins/aquarium/references/hosts/zcode.md)), and synchronized host entrypoints ([aquarium-agy-runtime.md](../../plugins/aquarium/rules/aquarium-agy-runtime.md) and [hosts/claude/adapter.md](../../plugins/aquarium/hosts/claude/adapter.md)). The contract defines abstract Delivery (`CO`, `EE`, `TE`, `TO`, optional `SO`, and independent technical completion review) and `EPIC-045`-ready Release (`EX`, `EV`, optional `SO`) role slots, keeps `adaptive_roles.py` and `adaptive_squad.py` closed keys unchanged, forbids hardcoded transient model IDs and speculative Commander hooks, and records Master-authorized AGY `epic-handler` `swarm{action:"models"}` role pinning as local Coordinator runtime `settings` provenance (`applied.model` / `observed.model`). Across AGY selective `swarm` workflows, CO never silently swaps models with `swarm{action:"model"}`: cross-model switching is forbidden in profile-omitted `epic-squad`, requires pre-disclosed approval authority in `release-qa`, and requires explicit Master direction or pre-disclosed approval authority in `epic-handler`. Both `epic-handler` and `epic-squad` support optional non-authoritative `supervision_hints`, strict role separation, anti-over-verification, and exact-SHA whole-candidate vs. bounded-delta slice check reuse. Live four-host delegation—including Master-authorized AGY `epic-handler` selective `swarm` pinning—remains `runtime unverified` until UTM macOS VM `four-host-qualification` and Master's independent four-host verification.

[Squad collaboration instructions](../../plugins/aquarium/skills/epic-squad/SKILL.md)
define direct native/Herdr roles, both plan scopes, independent first result intake
and focused corrections. New mixed calls use the invocation Channel for due
Herdr roles and the native result path for native roles. [Squad Goal/Validation and exact-composition consumers](../../plugins/aquarium/references/epic-squad-execution.md)
connect source preparation, evidence, scoped integration corrections and
commit/design recovery. Original assignments retain their selected profiles and
execution observations across directed team changes.
[Installed observations](../../tests/vm/README.md#task-151-candidate-observations)
keep scoped results and unverified obligations separate. Handler display roles are
Task Operator and Epic Evaluator, preserving its existing single-Evaluator
behavior and machine contracts.

Task delivery uses at most three `work-unit` assessments followed by one `remediation-confirmation` under the initial workflow envelope. Epic delivery and cold validation use the same boundary. These limits are maxima, not quotas: clean evidence ends immediately, and eligible local corrections or Low dispositions proceed after current verification and zero unmet or unverified completion criteria. A `local-verified-fix` retains its effective priority and consumes no provider ordinal. Necessary further provider assessments use the remaining grant; an exhausted grant requires a fresh explicit user decision through the recorded user-direction gate.

On an `execute` entry, `epic-handler` routes an ordinary feature epic with a required missing dossier or semantic owner to `new-feature` in the same conversation before creating an Epic session. Design finishes with an exact new-conversation `epic-handler` request once its approved documents and any required commit are complete. A user-requested dossier waiver retains the composite-SOT approval flow when the semantic requirements are complete.

Under the narrow `$aquarium:tool-adoption` Stage 1/2 exception in [adoption-lifecycle.md](../../plugins/aquarium/skills/tool-adoption/references/adoption-lifecycle.md), Stage 0 enforces a fail-closed canonical Aquarium source-repository guard and Stage 1 runs read-only upstream release intake plus the bundled stdlib-only auditor ([`audit_tool_adoption.py`](../../plugins/aquarium/skills/tool-adoption/scripts/audit_tool_adoption.py), `aquarium-tool-adoption-audit/v1`) before entering `new-feature` (`aquarium-design-v3`, omitting `target.design.caller`) to register one adoption Epic or single `EPIC-000` Task, always create its temporary Work Dossier with pinned acceptance criteria, commit registration (`Aquarium-Workflow: aquarium:new-feature`), and finalize the Design session (`completed` + `handed_off` when Podway is active, or accepted content + verified registration commit under `--podway-opt-out`). Stage 2 then transitions in the same conversation after obtaining a separate Delivery plan and execution-envelope approval (with prior-session auto-archive disclosure), dispatching `epic-handler` (default), `epic-squad` (explicit opt-in), or `task-handler` (single `EPIC-000` Task) with native handler attribution and removing the temporary Dossier at closeout.

## Validation and Review

| Skill | Invocation | Implemented responsibility | Boundary |
| --- | --- | --- | --- |
| `$aquarium:epic-validator` | Explicit | Cold-validates one completed epic, remediates confirmed gaps, and runs one bounded confirmation path | It does not create new requirements, rewrite history, or publish changes |
| `$aquarium:subagent-review` | Explicit | Runs one static review with three fresh host-native base reviewers plus a UI/UX specialist when applicable for a selected exact target | Standalone or explicitly selected in Task, Epic, and validation workflows; requires fresh host delegation and has no automatic fallback |
| `$aquarium:mulgae-review` | Explicit | Runs one report-only standalone Mulgae review for an exact change or Task or Epic completion target | `$use-mulgae` owns source admission, execution, publication reconciliation and retention; Aquarium owns intent delivery and local adjudication |
| `$aquarium:herdr-review` | Explicit standalone request (`staged` default with explicit reviewer) or implicit target-and-reviewer request | Uses one fresh uniquely named reviewer on the selected local TUI or Core adapter with the shared Review Brief and criterion assessment | Report-only for `staged`, `HEAD`, commit and range targets. Empty `staged` stops without staging. Direct standalone retains its reviewer resource by default. Handler-delegated and direct `task-review` checkpoints close the owned resource immediately after admission, evidence recording and any linked Squad Channel child recovery. No backend CI or immutable capture claim. |
| `$aquarium:herdr-review-repeat` | Implicit follow-up after standalone `herdr-review` or explicit | Binds to the original TUI or Core operation for iterative `edit-and-converge` on `staged` or read-only `discussion-only` | Standalone consensus is separate from technical `APPROVE`, acceptance and ordinals. Enforces pre-edit `index != worktree` hunk guards on staged and committed-to-staged transitions. No `dirty` or `workspace` review, commit, amend or push. On `AGREED` or user-confirmed conclusion, closes only the owned resource unless the user asks to retain it. |

Standalone [Herdr Review](../../plugins/aquarium/skills/herdr-review/SKILL.md) and
embedded workflow routing use the same review contract, while standalone
[Herdr Review Repeat](../../plugins/aquarium/skills/herdr-review-repeat/SKILL.md)
follows the separate [consensus contract](../../plugins/aquarium/references/herdr-review-repeat.md).
The [supervision contract](../../plugins/aquarium/references/herdr-supervision.md)
binds selected-adapter control, unique per-operation naming, recovery and
owned-resource disposition to the upstream TUI or Core contract. Native and manual qualification follows
the [qualification guide](../implementation-tips/qualifying-herdr-review.md);
structural checks alone do not prove skill behavior.

Enabled static review workflows bind the reviewer to one declared source scope and purpose. Mulgae reviews the original workspace, index or resolved Git objects from a neutral reviewer home under native read-only restrictions. It retains reports and selected evidence under `.mulgae/`, without a full-source snapshot or replay archive. Callers maintain workspace/index consistency, and native source identity describes selection metadata. Herdr reads the selected target in its current local checkout. All Herdr reviewers may retain review-related temporary files, native state, tool output, and reports outside the worktree or in Git-ignored runtime paths within it. External locations include `/tmp` or `/private/tmp`. Permitted external files and ignored runtime writes do not require warnings, extra checks, approval, or another review. Subagent Review gives one exact target and Review Brief to the expected fresh base and UI reviewers, checks mutable target state after their reports, and retains separate host provenance without claiming immutable capture.

Herdr reads the selected live index or resolved Git objects in the current local checkout. It requires the fresh requested reviewer, correlated submission and activity, and a complete report. Permitted external or ignored review output follows its supervision contract; no immutable capture or backend CI is claimed.

Aquarium treats every finding as a hypothesis, preserves its reported severity, and assigns validity plus an effective `Blocker`, `Critical`, `High`, `Medium`, or `Low` priority. Standalone Mulgae, Herdr, and Subagent Review report without source mutation. An Subagent Review operation is complete only with all three base reports and the UI specialist report when applicable for the same target and Brief; the coordinator adjudicates findings and criteria without a majority vote. Approved task, epic, and validation handlers correct valid findings and run affected checks. Eligible local corrections compose with the original review without another provider assessment; corrections needing independent judgment require a fresh review within existing authority. Depending on impact, a Low finding gets a self-evident fix, a focused fix with a deterministic test, a deferred-feedback entry, or a TODO candidate. The source review and its historical Low count remain immutable; completion instead requires zero pending Low dispositions and local corrections, zero current blockers, zero unmet or unverified completion criteria, and passing local verification for the exact permitted final delta. Execution incidents preserve usable review evidence under the shared review contract. Reviewer success, structured extraction, and publication state remain separate evidence dimensions, and a clean technical verdict never substitutes for completion assessment.

## Release

| Skill | Invocation | Implemented responsibility | Boundary |
| --- | --- | --- | --- |
| `$aquarium:release-handler` | Explicit | Establishes one stable release, settles cumulative notes, delegates QA, applies approved metadata, publishes in order, and optionally opens the next cycle | Preparation, each commit, push, tag, hosted Release, destructive repair, and next-cycle publication remain separate approvals |
| `$aquarium:release-qa` | Explicit or delegated | Exercises scenario-based release deltas and active Design Gates against one exact clean main candidate | It does not substitute existing automated tests for release scenarios or claim distribution readiness from development evidence |

Release QA has a full mode and a bounded confirmation mode. Any substantive candidate or release-note change after a pass creates a new candidate and invalidates that evidence.

## Repository Setup and Governance

| Entrypoint | Invocation | Implemented responsibility | Boundary |
| --- | --- | --- | --- |
| `$aquarium:version` | Explicit or natural-language version lookup | Reports the invoked plugin, PATH-selected CLIs and external skills alongside official GitHub latest versions | Read-only metadata; offline mode skips network; unknown versions and partial failures remain visible; no compatibility or service-health claim |
| `$aquarium:status` and `aquarium-status` | Explicit status, language refresh, or exact-row removal request | Reports the user-global production setup ledger, declared Go, Rust, Python, TypeScript, and Dart versions, independent freshness, live root identity, and historical optional components; refreshes registered language observations on request and removes one digest- and revision-bound row after approval | Stored declarations are snapshots; release lookup, language refresh, runtime installation, and exact deletion remain independent effects |
| `$aquarium:setup` | Explicit single-project setup | Delegates dev → docs → tests with phase-local discovery, preserved approvals and separate area results | Child effects and native recording stay with their owners; no umbrella status scope or implicit installation |
| `$aquarium:dev-setup-global` | Explicit global setup, update, or scoped prerequisite repair | Diagnoses every selected user-global CLI, paired skill, service, host-scoped MCP registration (`--host agy|claude|codex|zcode`), `host_companions` (`agy-fast` preserving `rules/AGENTS.local.md` and `gemini-frontend-design`/`demolab` for AGY, empty initial lists for Claude/Codex/ZCode, excluding Aquarium), unified `~/.agents/skills/humanize-korean` plus optional `use-haeryong` and `stack-diagram` across the 19 trusted canonical skills, `$CLAUDE_CONFIG_DIR/skills/` absolute symlinks (classifying absent optional skills as `not_installed`), externalized `~/.aquarium/backups/` with dot-dir sibling shadowing checks, third-party writing or Lore skills, and Ouroboros components | Read-only freshness lookup, download, installation, replacement, configuration, and provider authority remain independent |
| `$aquarium:dev-setup` | Explicit repository setup or repair request | Automatically diagnoses host-scoped repository configuration (`--host agy|claude|codex|zcode`, `.v29`), project MCP, Podway readiness, and root AGENTS.md guidance (including advisory cross-host size-budget checks and immutable machine-parsed `Project Configuration` keys), then proposes only verified gaps; existing root CLAUDE.md content is migrated before removal | It trusts canonical global skill presence (reporting `global_skill_readiness` across Sorage's `use-sorage`, `start-exchange`, and `join-exchange` while gating repository readiness on `use-sorage`) and never installs, compares, or updates global installation state; selected Sorage diagnosis checks installation state before native database-opening probes, requires matching-prior-binary backup and restore preflight plus separately approved migration before one-way `schema 12/16` to `17` and `format 4` to `5 notices` upgrades, and keeps registration report-only unless Project setup was explicitly requested |
| `$aquarium:dev-setup-bundle` | Explicit manifest | Normalizes one external v2 manifest, prepares selected shared components and required global MCP registrations once, and applies target-specific MCP, Sorage, and Mulgae intent sequentially across named Git roots | It performs no implicit workspace discovery and persists no central bundle state |
| `$aquarium:docs-setup` | Explicit | Audits, adopts, bootstraps, or migrates canonical documentation roles, roadmap identity, and explicitly selected directory `AGENTS.md` guidance | It never stages, commits, publishes, or turns structural inspection into semantic proof |
| `$aquarium:test-setup` | Explicit | Audits and configures the common Make or Bun test contract and evidence-backed legacy waivers | Applying test files does not authorize side-effectful E2E execution |

## Current Integration Corrections

The current implementation keeps Dolgorae optional for explicitly delegated native operations and runs Aquarium Subagent Review with three host-native base reviewers plus conditional UI expertise and no Dolgorae operation.
It routes Herdr Review directly to the user-selected reviewer in the current worktree and provides standalone Mulgae, Independent and Herdr Review.
It accepts host-scoped Ouroboros inspection across `--host agy|claude|codex|zcode` (`uvx --from 'ouroboros-ai[mcp]'`, Claude cross-scope MCP dedup, upstream AGY/ZCode single-config transparency alongside isolated Codex homes), avoids redundant host artifact refresh, generalizes release QA confirmation matrices, and permits QA of a clean local main candidate ahead of remote main.
Stable Podway v0.2.20 or newer on Apple Silicon uses Store 18 (`XREFS` session
correlation refs and `DIRWS` opt-in standalone non-Git directory workspaces
under `podway.workspace/v4` with global `--workspace`), scoped Gen2, and exact
Procedure v3 Base plus Execution Group v1 bindings for active work. Both fixed
v0.2.20 upstream skill trees are managed by global setup. Preserve the explicit
opt-out route. Compatible original releases settle old sessions (Store 18
refuses Stores 1–17 without automatic migration), and native `use-podway` owns
separately approved reset and exact-workspace `workspace remove`.
Stable Sorage `v0.1.6` through `v0.1.x` on Apple Silicon pairs `use-sorage`,
`start-exchange`, and `join-exchange` (59-tool MCP, one-way `schema 12/16` to
`17` and `format 4` to `5 notices` upgrade with mandatory matching-prior-binary
backup and restore drills, `HND-027` non-self handoffs, and `ADR-0041`
containment/CLI cutover). Explicitly authorized cross-project Exchanges across
Design, Diagnosis, Delivery, Validation, and Release follow
[sorage-collaboration.md](../../plugins/aquarium/references/sorage-collaboration.md)
(Coordinator-only in `epic-squad`, with zero authority transfer from peer
messages), while direct Exchange requests route to upstream `$start-exchange`
and `$join-exchange`.

[`CHANGELOG.md`](../../CHANGELOG.md) remains the release-status authority for these implemented corrections.
