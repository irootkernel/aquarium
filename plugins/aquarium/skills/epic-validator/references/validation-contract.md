# Validation Contract and Direct Audit

Read this reference before establishing the validation envelope, binding the review route, dispatching Herdr checkpoints, or running the direct cold audit.

## Establish the Validation Contract

Require one mutable Git repository, one canonical roadmap path inside it, and exactly one epic ID present in that roadmap. Reject task-only requests, multiple epics, and requests without one canonical roadmap epic identity.

Before requesting approval:

1. Read instructions, the epic, complete member-task set, `docs/README.md`, roadmap and canonical-document links, any active dossier, linked canonical outcomes, decisions, contracts, operations runbooks, tests, documentation, and required or generated artifacts. For an active or in-review epic, use the dossier when one exists. When no dossier is declared, resolve the shared composite execution SOT and disclose its source paths and requirement owners in the validation envelope; the absence itself is not a validation gap after an explicit waiver. Treat a declared dossier whose link cannot be resolved as a broken declared link and stop on the resulting semantic gap. Apply the shared dossier-waiver flow before validating an active or in-review epic. When that work meets a creation threshold, obtain the user's choice to consider a waiver before preparing the final envelope; choosing dossier creation stops this workflow with the exact work-definition continuation.
   For a completed epic, validate acceptance from current canonical outcomes and repository-defined historical sources without recreating a deleted dossier; enforce dossier disposition or named outcome fields only when repository authority declares that lifecycle. A retained shared dossier is valid while another consumer epic remains non-terminal or still canonically references it; verify those consumers before reporting closeout residue. Report the exact missing semantic owner or broken declared link.
2. Confirm every member task is in a roadmap-defined successful state and its implementation has a committed evidence-backed baseline. The epic itself may be in review or a successful state. When a member task is incomplete, stop and report which handler the user should run; never invoke it here.
3. Inspect branch, upstream, HEAD, staged, unstaged, untracked, and conflicted state. Record the validation baseline and separate epic-owned residue from unrelated work. Stop when the epic baseline is uncommitted or cannot be isolated safely.
4. Discover repository-native verification, Gaori, `$use-gaori`, documentation synchronization, Sanho, `$use-sanho`, lifecycle, commit guidance, and only the selected review route's prerequisites. Use [review strategies](../../../references/review-strategy-contract.md) to recommend `mulgae`, `subagent-review` or `herdr` from the goal, scope, difficulty, impact and uncertainty; record the user-selected route in the existing envelope, preserving any explicit choice or waiver. Record the exact committed target, explicit Herdr reviewer or waiver authority, and assurance limit. Treat each CLI, repository configuration, project MCP, and agent skill as independent state. Inspect explicit external dependencies read-only and record repository, canonical identity, exact revision, lifecycle, dirty state, evidence, and owner.
5. Inspect the current goal and stop rather than replace a different unfinished goal.
6. Honor an explicit pre-session opt-out without Podway discovery and ignore every Podway readiness or session state. Otherwise apply the shared contract's readiness and session checks. On degraded readiness, route a missing or unsupported global Podway CLI or either pinned Podway skill to `$aquarium:dev-setup-global`; route repository configuration or managed-Procedure gaps to `$aquarium:dev-setup`; then stop and ask the user to choose the exact routed repair or an explicit opt-out for this validation.
   - Resume a managed validation session matching this epic and baseline. Only when starting a different session, present the existing session and obtain the shared contract's explicit preserve, lifecycle, delete, or eligible-replace choice. Never route by skill owner or describe the choice as setup repair.
   - A disposed terminal session with verified handoff evidence and a current `session.start` template becomes an exact successor candidate. Include its automatic archival in the validation envelope and, after approval, execute the template's current plain `start` argv without a separate reset. Use a verified first-submission successor observation or re-observe before beginning the prepared validation session.

Present one bounded validation envelope covering the resolved execution SOT, direct audit, authorized checks, disposable check/remediation output creation and cleanup with owners ([artifact-cleanup.md](../../../references/artifact-cleanup.md)), the selected review route and disclosed source transmission, the three-work-unit plus one-remediation-confirmation maximum, shared-policy remediation, canonical changes, any required last-consumer dossier deletion for an active or in-review epic ([epic-execution-sot.md](../../../references/epic-execution-sot.md#close-out-without-manufacturing-documentation)), conditional evidence promotion, isolated staging, exact restaging of already staged affected paths, and one commit per actual remediation or lifecycle diff. Ask once for explicit approval. For an active or in-review epic with no dossier declared, require that approval to waive the dossier explicitly; generic approval is insufficient. When that work meets a creation threshold, this is the second confirmation after the user chose to consider a waiver. Exclude new unplanned files and any post-ordinal-four correction requiring another provider assessment, or that assessment, unless separately authorized. Eligible local corrections and ordinary Low settlement remain inside the approved envelope. A clean validation with no canonical change creates no repository diff or validation-record commit.

Approval does not cover new product requirements, another repository, amend, push, PR or release changes, live rollout, undisclosed destructive actions, installation, or unrelated staging.

By default the envelope must cover creating or resuming the prepared validation session, the separate fenced `begin`, bounded evidence recording, decisions, rework, goal assessment, terminal completion, and any supported terminal disposition. Treat approval that explicitly omits Podway as approval of the same envelope without those operations.

Accept that opt-out only before the first managed-session mutation. Afterward classify every stop or opt-out request through the shared `Handle In-Progress Stop Requests` flow; never assume pause, cancel, reset, or an in-place switch to non-Podway execution. Never reset or replace another session automatically.

Do not create a goal, edit files, invoke providers, stage, commit, or alter external state before approval.

When a selected check uses Gaori—or on any `aquarium-test-contract/v2` repository, where outer-layer `$use-gaori` is mandatory (`full` + `deploy` required before Epic closeout readiness; zero `gaori` in `Makefile`; `v1` emits a migration warning with `make test` fallback)—read [gaori-integration.md](../../../references/gaori-integration.md). Require the agent performing the check to load and follow the installed `$use-gaori` skill before transport selection or execution, then consume the exact command result and evidence through that contract, including prerequisite routing and optional direct-command fallback.

## Route Binding, Review Brief, and Ordinal Accounting

Before each review, bind the effective route to the approved envelope or an explicit later route-change authority and preserve the immediately preceding route and operation, lifecycle state, prior ordinal, assessment kind, finding lineage, remaining authority, and corrected target. Record the caller-supplied route-binding result only after comparing those values with the requested direction, effective route, goal revision, current ordinal, and assessment kind; `resume-current` fails when the effective provider differs from the preceding unsettled provider, and earlier change authority cannot authorize the mismatch.

Establish one Review Brief containing:
- Epic identity and criteria
- Authority
- Base and candidate commits
- Ordered remediation commits when present
- Included and excluded paths and artifacts
- Verification provenance
- Goal revision, ordinal, assessment kind, mode, and approved scope

Dispatch exactly one route:
- **Mulgae**: through an executing agent that has loaded and follows the installed same-release `$use-mulgae`.
- **Herdr**: through `$aquarium:herdr-review` on an exact supported committed target with an explicit reviewer.
- **Subagent Review**: through direct-read entry of [$aquarium:subagent-review](../../subagent-review/SKILL.md) under [skill-invocation-gating.md](../../../references/skill-invocation-gating.md) with three fresh static base reviewers plus one UI/UX specialist when applicable.
- **Waiver**: through the coordinator's assessment of the same brief. A waiver launches no reviewer and never removes the direct audit or required verification.

For new Herdr checkpoints, use the [shared selector](../../../references/herdr-supervision.md#select-a-runtime-for-new-work) and carry that checkpoint's preflight adapter and private routing context in the approved dispatch handoff for revalidation. Preserve the original adapter-bound evidence for recovery and record immediate owned-resource closure after admission under [Herdr supervision](../../../references/herdr-supervision.md#admission-and-pane-disposition).

For each completed delegated review or waiver assessment, record:
- Next positive ordinal, assessment kind, route, operation, and evidence reference
- Optional backend check, provenance, finding IDs, reported severity, effective priority, validity, and disposition

Ordinals one through three use `work-unit` scope with authorized remediation; ordinal four and every user-authorized later review use `remediation-confirmation` scope. Incomplete or failed operations consume no ordinal; native recovery reuses the pending ordinal. Switching after completion uses the next ordinal, while switching after incomplete work retains it. On resumption, reconstruct the ordinal and assessment kind from verbose Validation Procedure history and exact route evidence; verify original-root lineage only for Mulgae. Cold validation never selects `hardening-deferral-eligible` mode.

## Audit the Epic Directly

Run the audit without source mutation. An existing authorized Codex goal may remain active during the audit:

1. Build a requirement-to-owner-to-production-to-test-to-document matrix across every member task. Trace runtime wiring, consumers, persistence, concurrency, migrations, generated artifacts, failure and recovery behavior, operational guidance, external dependencies, roadmap consistency, repository-defined dossier disposition when applicable, and coverage by the completed epic's canonical sources.
2. Before Evaluator dispatch, the Coordinator or an authorized Executor runs only repository-authorized checks needed for the Epic claim and supplies actual results. The report-only Evaluator inspects current code, original requirements and supplied evidence directly without running checks. The Coordinator records the aggregate audit and check result. Keep current agent-run, explicit user-run, unavailable, forbidden, stale, external, live, commit, and upstream publication evidence distinct; narrow green checks do not prove uncovered requirements.
3. Complete the direct audit and adjudicate its findings first. Route an owned blocker through authorized remediation and a fresh audit before the first provider review; clean or Low-only audit evidence proceeds to the independently required review. Run the selected route on one exact latest committed Epic target that excludes unrelated work. Supply the exact Epic objective and criteria, base and candidate commits, ordered Epic or remediation commits, changed paths and artifacts, excluded state, and verification evidence. Herdr may use `HEAD`, commit, or range; Subagent Review receives one exact bounded static target; waiver performs the coordinator assessment without launching a reviewer.
4. Admit only a valid route-specific completed evidence combination:
   - **Mulgae**: exact live-source root, or verified historical composite plus coverage, committed publication, successful findings query, and backend `pass` or `fail`.
   - **Herdr and Subagent Review**: reviewer provenance with backend `not-provided`.
   - **Waiver**: approved completed waiver, coordinator provenance, `review waived`, and the assurance limit.
   A completed checkpoint consumes its ordinal independently of backend result, finding adjudication, and semantic completion. Zero findings, reviewer success, or process exit alone is insufficient.
   Record and route the final review operation, finding confirmation, completion state, required evidence, applicable blockers, and Low settlement through separate serial Procedure decisions. Do not compress these prerequisites into a combined final-review guard or let a later clean count bypass an earlier incomplete gate.
   Record `structured_extraction_status` independently as `structured`, `mixed`, or `reports_only`. `reports_only` is not itself a failure and does not replace or relax any completion condition above; the accepted reports remain authoritative, and every extracted finding remains an advisory hypothesis that requires local verification.
5. Verify every candidate finding against current authority and implementation. Record only confirmed gaps; do not turn review hypotheses into work automatically.

With Podway active, select the exact v3 Validation Base, Group and binding. Create or resume the prepared session only after approval, then verify the separate fenced begin. At `capture-baseline` require the independent `plan-assessment-check` before activation. Use v8 observe to verify the current Group, scoped attempt and goal revision before audit or remediation. Cold audit is read-only. Remediation needs its bounded authority and settlement before rework. A scoped correction commit is intermediate. Require independent assembled proof and actual user acceptance for final closeout. Attribute `epic-validator` in assignment and commit metadata. At Base `approve-closeout` record actual user approval and its exact target. Internal delegated authority does not apply.

Select only actions allowed by the v8 observation's `available_operations` and represented by current `mutation_templates` entries, including the shared Podway contract's native batch construction rules. Record total confirmed count only as descriptive evidence. Separately record the operational result, confirmation-needed count, current blocker count, eligible Low count, and blocking-rework authority. Clean and Low-only audit states advance toward the independently required final review; only an adjudicated blocker with the current original remediation envelope advances to remediation. Do not record candidate findings as confirmed Podway gaps before adjudication.
