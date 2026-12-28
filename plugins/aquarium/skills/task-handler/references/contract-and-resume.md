# Task Handler: Contract, Settlement, Goal Lifetime, Resume, and Reporting

Read this reference from `task-handler` before assembling the task plan, settling post-review corrections, managing a Codex goal, resuming work, or writing a stop/handoff report.

## Settle Corrections Before Requesting Another Review

Classify the complete current issue set first. Local settlement is available only when every current blocking obligation is locally eligible; a mixed nonlocal set keeps its original rework, confirmation, or user-direction route as a whole, including the complete frozen finding and criterion set.

Apply [finding-disposition.md](../../../references/finding-disposition.md#decide-whether-a-correction-needs-another-review) before treating priority or a negative completion row as a provider-rework obligation. A `local-verified-fix` keeps its effective priority and is corrected and verified within the existing envelope without another approval or provider ordinal, including in confirmation-only mode. Preserve the original review and criterion rows, then bind current completion to the exact locally verified delta and the required final Evaluator assessment.

Execution incidents follow [review-contract.md](../../../references/review-contract.md#reviewer-instruction-deviations); preserve usable evidence and repair only the affected guarantee under existing authority. When another provider assessment is genuinely required, run it on the selected route within the remaining grant without asking again. Only uncovered effects or exhausted necessary review authority require new approval.

## Establish the Task Contract

Require one mutable Git repository or a working directory inside it, one canonical roadmap path inside that repository, and exactly one task ID present in that roadmap. Reject epic-level requests, multiple tasks, requests without one canonical roadmap task identity, non-Git work, and external roadmap paths. Normalize an ID only when repository instructions define the rule. **Narrow `$aquarium:tool-adoption` Track A intake exception:** An incoming Tier 1 non-breaking Track A handoff from `$aquarium:tool-adoption` inside `irootkernel/aquarium` may carry a pre-allocated monotonic `EPIC-000` `TASK-NNN` row not yet written to `docs/roadmap/README.md` so tracked files remain zero-write prior to `Gate 1`; after `Gate 1` `record-plan` approval, write `TASK-NNN` (`In Progress`) in the working tree without a standalone registration commit and continue directly on the disclosed composite SOT (`EPIC-000` stays `In Progress`; direct user `task-handler` requests remain unchanged).

1. Resolve the Git root and read every applicable instruction file.
2. Read the roadmap entry, complete parent-epic membership, `docs/README.md`, roadmap and canonical-document links, role owners, required artifacts, and any linked active dossier. Resolve the requirement-bearing canonical document set instead of asking the user. Use the dossier when one exists. When no dossier is declared, assemble the shared composite execution SOT and disclose its source paths and requirement owners in the plan. A declared dossier whose link cannot be resolved is a semantic gap, not dossier absence. Stop and route revision to the appropriate work-definition skill when an exact semantic requirement is missing, ambiguous, or unowned. A Task applies no dossier creation threshold and needs no dossier waiver.
3. Inspect branch, upstream, staged, unstaged, untracked, and conflicted state. Separate task-owned work from pre-existing work. Resolve whether Project Configuration declares one release-notes authority and record its open target or structural gap without inventing enrollment.
4. Discover repository-native build, verification, documentation synchronization, Gaori, `$use-gaori`, Sanho, `$use-sanho`, Lore guidance, and the upstream `$deslop` skill when refinement is actually due. Recommend one completion-review route under [review strategies](../../../references/review-strategy-contract.md) from the original goal, scope, difficulty, impact, and uncertainty. Present the reason for selection through the existing plan approval, preserving an explicitly chosen route or waiver. Record the exact target scope, explicit Herdr reviewer when applicable, and explicit waiver authority and assurance limit when applicable. Discover only the selected route's prerequisites and treat each CLI, repository configuration, project MCP, and agent skill as independent state.
   - On the adaptive path, require the upstream `$deslop` installation only when actual code/test changes or an independent repository rule make refinement due.
   - For the canonical/direct phase path, require one valid upstream `$deslop` installation before plan approval; if it is missing, duplicated, symlinked, lacks the upstream LICENSE, or has invalid frontmatter, stop before implementation and return an exact `$aquarium:dev-setup-global` continuation request naming this repository, roadmap, task ID, `deslop`, and the observed installation gap. Never substitute an Aquarium-owned copy, inline reconstruction, or skipped cleanup pass.
5. Record authority already granted for mutation, staging, review, commit, amend, push, PR changes, provider use, and destructive actions.
6. Route a missing or unhealthy global CLI, paired skill, service, or global MCP prerequisite to an exact `$aquarium:dev-setup-global` continuation request. Route repository configuration, project MCP, binding, workspace, or managed-Procedure readiness to `$aquarium:dev-setup`. Do not classify a healthy conflicting session as a setup prerequisite, and do not install or initialize tools here.
7. Honor an explicit pre-session opt-out without Podway discovery. Otherwise apply the shared contract's readiness and session checks. On degraded readiness, route a missing or unsupported global Podway CLI or either pinned Podway skill to `$aquarium:dev-setup-global`; route repository configuration or managed-Procedure gaps to `$aquarium:dev-setup`; then stop and ask the user to choose the exact routed repair or an explicit opt-out for this task.
   - A matching recoverable session becomes part of the plan. Only when starting a different session, present the existing session and obtain the shared contract's explicit preserve, lifecycle, delete, or eligible-replace choice. Never route by skill owner or describe the choice as setup repair.
   - A disposed terminal session with verified handoff evidence and a current `session.start` template becomes an exact successor candidate. Disclose its automatic archival in this task's envelope and, after approval, execute the template's current plain `start` argv without a separate reset. Use a verified first-submission successor observation or re-observe before beginning the prepared task session.

### Tool and Route Readiness

- **Sanho:** In a Sanho-managed repository, record whether `$use-sanho` is available. If repository guidance requires it and it is missing or invalid, route an exact `$aquarium:dev-setup-global` continuation request. Otherwise keep it optional and let the document and close phases apply the repository's fallback Sanho guidance at their actual Git boundary.
- **Gaori:** When repository guidance selects Gaori—or on any `aquarium-test-contract/v2` repository, where outer-layer `$use-gaori` is mandatory (`base`/stage IDs; `deploy` only when modifying deploy/compat suites; zero `gaori` in `Makefile`; `v1` emits a migration warning with `make test` fallback)—read [gaori-integration.md](../../../references/gaori-integration.md) and use its prerequisite routing. The verification phase owns the command and acceptance criteria; `$use-gaori` owns native execution.
- **`mulgae`:** Record whether `$use-mulgae`, the supported configured CLI, and the attached project MCP are available; route a missing or invalid skill or CLI to `$aquarium:dev-setup-global`, and a required repository config or project MCP gap to `$aquarium:dev-setup`.
- **`herdr`:** Require `$aquarium:herdr-review`, the explicit reviewer kind and requested native model/effort, a complete isolated staged Task target, and readiness for the adapter chosen by the [shared Herdr selector](../../../references/herdr-supervision.md#select-a-runtime-for-new-work). Carry the exact target and that checkpoint's preflight adapter and private routing context into the approved `task-review` handoff for revalidation. Keep the original adapter and handle for `resume-current`.
- **`subagent-review`:** Require `$aquarium:subagent-review`, the expected fresh host reviewer team, and support for any explicitly selected model and effort.
- **`waived`:** Require explicit delegated-review waiver authority and no backend readiness.
- A prerequisite gap blocks only its selected route and returns to route selection; it never starts another route automatically.

### Authority, Plan Approval, and Opt-Out Boundaries

Repository and system instructions override this workflow. Invocation plus plan approval authorizes only:

- the selected task-scoped review route,
- shared-policy finding remediation within the approved task,
- post-review canonical `Low`-disposition future-work writes under [finding-disposition.md](../../../references/finding-disposition.md#remediate-by-effective-priority) (`low-deferred-feedback` in `docs/deferred-feedback/README.md` and `low-todo-candidate` in `docs/todo/`, when those canonical owners already exist; distinct from excluded unplanned non-canonical files and preserving [mulgae-review-contract.md](../../../references/mulgae-review-contract.md)'s local-settlement CI rule that Mulgae requires passing native admission and CI),
- affected checks,
- declared disposable-output cleanup,
- task-owned staging and exact restaging of already staged affected paths (plus canonical `Low`-disposition owner paths covered above), and
- an approved lifecycle edit.

It excludes an automatic route change or waiver, commit, amend, push, PR changes, destructive commands outside that cleanup scope, undisclosed source transmission, unplanned non-canonical files, and unrelated staging. Hand an authorized commit to `$aquarium:task-commit`.

Do not start or mutate Podway before plan approval. The plan discloses the selected review route, target scope, route-specific reviewer or waiver authority, session start or resume, the separate fenced `begin`, evidence, decisions, route recovery, rework, goal assessment, completion, and supported disposition. The selected route remains effective until an explicit bounded change. The plan also names any downstream consumer and approved `repository-required` or `external-handoff` promotion; otherwise task promotion is unavailable. `plan-only` stops without mutation. The shipped v3 pair holds Markdown `plan-handoff` before any start or file creation.

Approval explicitly omitting Podway approves the plan without those operations. Accept opt-out only before the first managed-session mutation. Afterward classify every stop or opt-out request through the shared `Handle In-Progress Stop Requests` flow; never assume pause, cancel, reset, or an in-place switch to non-Podway execution.

## Own Goal Lifetime

Create a Codex goal only after plan approval and an explicit user request under its tool contract. When authorized, inspect the current goal, continue it when it represents the same task, create one containing the task ID and evidence boundary when none exists, and stop rather than replace a different unfinished goal. Otherwise proceed without a Codex goal. Omit a token budget unless the user explicitly supplied one.

When a Codex goal is authorized, keep it active through every phase. Mark it complete only after `$aquarium:task-close` succeeds, any selected Podway finalization is verified, and no required task work or authorized lifecycle action remains. Mark the goal blocked only when the host's goal tool defines a blocked state and its own repeated-blocker rule is met by the same unresolved external blocker persisting across consecutive goal turns with no authorized action remaining; otherwise keep it active and report the exact gap.

## Resume Without Shadow State

Do not create or read `.aquarium` or another orchestration state file. On continuation, reconstruct progress from:

- the named roadmap,
- current Git index and worktree,
- goal state,
- repository-native documentation state,
- verification evidence in the conversation or repository,
- the selected route's evidence and finding lineage, and
- when Podway is active, its latest native observation envelope (`podway.observation-result/v8`).

Treat bounded readback previews as metadata; retrieve each selected complete value through digest-bound evidence-read pagination, and re-observe and restart when a page token is stale.

A matching prepared revision resumes through its fresh `session.begin` template; a running session resumes at the earliest unproven phase only when the active procedure ID, canonical task identity, goal revision, and current node agree. A recorded plan handoff also requires the exact artifact checks in [plan-handoff.md](../../../references/plan-handoff.md). Otherwise stop rather than repairing history by inference.

Resume at the earliest phase whose postcondition is not currently proven. Preserve the same frozen Low set and reuse completed verified dispositions; process only the remaining items. Do not reset review ordinals, create a replacement session, or repeat review or settlement merely to recreate a report. Invalidate only evidence affected when task-owned code, tests, documentation, roadmap state, review target, or repository authority changed after it was recorded.

On the Podway path, when only finalization remains after a verified accepted commit or permitted no-commit result, resume the shared finalization steps without repeating the proven leaf closeout or commit.

## Report Orchestration State

Keep progress updates concise. At every user-facing stop and final handoff, lead with the task goal targeted and whether it was achieved and verified, the concrete outcome (including failures, skipped checks, or gaps), and any remaining next step naming who acts, then provide the required orchestration evidence below; keep inter-agent and plan-handoff contracts unchanged.

Required orchestration evidence fields:

- completed phase and next phase,
- task-owned paths,
- current roadmap status,
- release-note target and decision,
- agent-run and user-run checks,
- staged and unstaged state,
- review route, operation, evidence reference, provenance, backend-check result, and findings status,
- goal state,
- any remaining commit or publication gap,
- on the Podway path, the shared finalization report fields distinguishing repository completion from pending session finalization, and
- on a plan handoff, every session and artifact identity required by [plan-handoff.md](../../../references/plan-handoff.md).
