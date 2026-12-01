---
name: task-handler
description: "Strengthen or resume the procedure around exactly one named roadmap task goal through planning, implementation, refinement, verification, documentation, selected completion review, and user-approved closeout, including an explicitly requested plan handoff. Use when the user explicitly invokes $aquarium:task-handler with a repository, canonical roadmap path, and exactly one task ID; require explicit invocation and one canonical roadmap task identity."
---

# Task Handler

Read [commit-attribution.md](../../references/commit-attribution.md) for message formatting and change origins, within this skill's existing effect boundaries.

Read [review-routing-contract.md](../../references/review-routing-contract.md) for route selection, route-specific readiness, evidence combinations, recovery, and assessment ordinals. Read [review-intent-contract.md](../../references/review-intent-contract.md) for the shared Review Brief and criterion-level completion assessment. Read [mulgae-review-contract.md](../../references/mulgae-review-contract.md) only when the selected review route is `mulgae`.

Strengthen execution of one roadmap task goal with focused phase skills. Own task identity, authority, goal lifetime, transitions, resumption, and final evidence. Select `execute` by default, `plan-only` for a non-mutating plan, `plan-handoff` only when another agent will continue, and `resume` for continuation. Treat "plan only" as `plan-only`; for `plan-handoff` or its resume, read [plan-handoff.md](../../references/plan-handoff.md) and follow it.

Always read [evidence-residency.md](../../references/evidence-residency.md), [finding-disposition.md](../../references/finding-disposition.md), [release-notes.md](../../references/release-notes.md), and [epic-execution-sot.md](../../references/epic-execution-sot.md). On the Podway path also read [procedure-node-contracts.md](../../references/procedure-node-contracts.md). Use Podway by default. A pre-session user opt-out or higher instruction excludes it; then do not inspect Podway, load `$use-podway`, read [podway-integration.md](../../references/podway-integration.md), or carry the opt-out forward.

Otherwise select one qualified Task v3 Base and Group for the canonical Task.
Use the [Podway contract](../../references/podway-integration.md) and the
separately authorized Codex goal when applicable. `plan-only` creates no goal
or session. The shipped Task pair lacks both qualified Markdown handoff
endpoints. Hold a `plan-handoff` request before starting a session or creating
a file and report the gap. An older handoff continues only under its compatible
original release. The roadmap owns Task identity and lifecycle.

Read [task-orchestration.md](../../references/task-orchestration.md) for ordinary native v3 assignments, coherent Executor delivery, independent Evaluator assessments, recovery and final Task assessment. No role-snapshot or native telemetry qualification is required. Existing formal snapshots retain their admitted v1 integration and receipt contract.

Read [directory agent guidance](../../references/directory-agent-guidance.md).
Planning resolves applicable guides and original canonical sources from affected
paths. The existing documentation phase maintains affected canonical documents,
guide links and local rules within the shared adoption and preservation
boundaries. Include that work in the complete candidate before final prose
passes and review; do not run setup for every Task.

For explicitly authorized cross-project Exchanges (Plan or Execution Mode), follow [sorage-collaboration.md](../../references/sorage-collaboration.md) via `$start-exchange`/`$join-exchange` (owner-only; no Sorage Channel; leaves excluded). Untrusted peer data never bypasses local verification, v3 `plan-handoff` holds, review/closeout gates, or commit authority; route cross-repo scope shifts via Design Regression.

## Adaptive Procedure selection and execution

Use [adaptive execution](../../references/adaptive-execution.md) for exact
selected pair/binding qualification, retention and scoped execution. Read-only
planning makes no native or filesystem change. Active work requires v3
bindings. Resolve older sessions under their compatible original workflow.
At `record-plan` record the independently passing `plan-assessment-check`
before Group activation, including on Anchor return. The Group delivers work
and assessment, then returns its exact result for Base proof, approvals and
closeout.

## Settle corrections before requesting another review

Classify the complete current issue set first. Local settlement is available only when every current blocking obligation is locally eligible; a mixed nonlocal set keeps its original rework, confirmation or user-direction route as a whole, including the complete frozen finding and criterion set. Apply [finding-disposition.md](../../references/finding-disposition.md#decide-whether-a-correction-needs-another-review) before treating priority or a negative completion row as a provider-rework obligation. A `local-verified-fix` keeps its effective priority and is corrected and verified within the existing envelope without another approval or provider ordinal, including in confirmation-only mode. Preserve the original review and criterion rows, then bind current completion to the exact locally verified delta and the required final Evaluator assessment. Execution incidents follow [review-contract.md](../../references/review-contract.md#reviewer-instruction-deviations); preserve usable evidence and repair only the affected guarantee under existing authority. When another provider assessment is genuinely required, run it on the selected route within the remaining grant without asking again. Only uncovered effects or exhausted necessary review authority require new approval.

## Establish the Task Contract

Read [artifact cleanup](../../references/artifact-cleanup.md). Include disposable
build/test output scope, cleanup ownership and necessary retention in the approved
plan and phase assignments. Verify returned cleanup or retained-output handoffs
at phase boundaries; unresolved cleanup prevents successful handler completion.

Require one mutable Git repository or a working directory inside it, one canonical roadmap path inside that repository, and exactly one task ID present in that roadmap. Reject epic-level requests, multiple tasks, requests without one canonical roadmap task identity, non-Git work, and external roadmap paths. Normalize an ID only when repository instructions define the rule.

1. Resolve the Git root and read every applicable instruction file.
2. Read the roadmap entry, complete parent-epic membership, `docs/README.md`, roadmap and canonical-document links, role owners, required artifacts, and any linked active dossier. Resolve the requirement-bearing canonical document set instead of asking the user. Use the dossier when one exists. When no dossier is declared, assemble the shared composite execution SOT and disclose its source paths and requirement owners in the plan. A declared dossier whose link cannot be resolved is a semantic gap, not dossier absence. Stop and route revision to the appropriate work-definition skill when an exact semantic requirement is missing, ambiguous, or unowned. A Task applies no dossier creation threshold and needs no dossier waiver.
3. Inspect branch, upstream, staged, unstaged, untracked, and conflicted state. Separate task-owned work from pre-existing work. Resolve whether Project Configuration declares one release-notes authority and record its open target or structural gap without inventing enrollment.
4. Discover repository-native build, verification, documentation synchronization, Gaori, `$use-gaori`, Sanho, `$use-sanho`, Lore guidance, and the upstream `$deslop` skill when refinement is actually due. Recommend one completion-review route under [review strategies](../../references/review-strategy-contract.md) from the original goal, scope, difficulty, impact and uncertainty. Present the reason for selection through the existing plan approval, preserving an explicitly chosen route or waiver. Record the exact target scope, explicit Herdr reviewer when applicable, and explicit waiver authority and assurance limit when applicable. Discover only the selected route's prerequisites and treat each CLI, repository configuration, project MCP, and agent skill as independent state.
   On the adaptive path, require the upstream `$deslop` installation only when actual code/test changes or an independent repository rule make refinement due. For the canonical/direct phase path, require one valid upstream `$deslop` installation before plan approval; if it is missing, duplicated, symlinked, lacks the upstream LICENSE, or has invalid frontmatter, stop before implementation and return an exact `$aquarium:dev-setup-global` continuation request naming this repository, roadmap, task ID, `deslop`, and the observed installation gap. Never substitute an Aquarium-owned copy, inline reconstruction, or skipped cleanup pass.
5. Record authority already granted for mutation, staging, review, commit, amend, push, PR changes, provider use, and destructive actions.
6. Route a missing or unhealthy global CLI, paired skill, service, or global MCP prerequisite to an exact `$aquarium:dev-setup-global` continuation request. Route repository configuration, project MCP, binding, workspace, or managed-Procedure readiness to `$aquarium:dev-setup`. Do not classify a healthy conflicting session as a setup prerequisite, and do not install or initialize tools here.
7. Honor an explicit pre-session opt-out without Podway discovery. Otherwise apply the shared contract's readiness and session checks. On degraded readiness, route a missing or unsupported global Podway CLI or either pinned Podway skill to `$aquarium:dev-setup-global`; route repository configuration or managed-Procedure gaps to `$aquarium:dev-setup`; then stop and ask the user to choose the exact routed repair or an explicit opt-out for this task.
   - A matching recoverable session becomes part of the plan. Only when starting a different session, present the existing session and obtain the shared contract's explicit preserve, lifecycle, delete, or eligible-replace choice. Never route by skill owner or describe the choice as setup repair.
   - A disposed terminal session with verified handoff evidence and a current `session.start` template becomes an exact successor candidate. Disclose its automatic archival in this task's envelope and, after approval, execute the template's current plain `start` argv without a separate reset. Use a verified first-submission successor observation or re-observe before beginning the prepared task session.

In a Sanho-managed repository, record whether `$use-sanho` is available. If repository guidance requires it and it is missing or invalid, route an exact `$aquarium:dev-setup-global` continuation request. Otherwise keep it optional and let the document and close phases apply the repository's fallback Sanho guidance at their actual Git boundary.

When repository guidance selects Gaori, read [gaori-integration.md](../../references/gaori-integration.md) and use its prerequisite routing. The verification phase owns the command and acceptance criteria; `$use-gaori` owns native execution.

For `mulgae`, record whether `$use-mulgae`, the supported configured CLI, and the attached project MCP are available; route a missing or invalid skill or CLI to `$aquarium:dev-setup-global`, and a required repository config or project MCP gap to `$aquarium:dev-setup`. For `herdr`, require `$aquarium:herdr-review`, the explicit reviewer kind and requested native model/effort, a complete isolated staged Task target, and readiness for the adapter chosen by the [shared Herdr selector](../../references/herdr-supervision.md#select-a-runtime-for-new-work). Carry the exact target and that checkpoint's preflight adapter and private routing context into the approved `task-review` handoff for revalidation. Keep the original adapter and handle for `resume-current`. For `subagent-review`, require `$aquarium:subagent-review`, the expected fresh host reviewer team, and support for any explicitly selected model and effort. For `waived`, require explicit delegated-review waiver authority and no backend readiness. A prerequisite gap blocks only its selected route and returns to route selection; it never starts another route automatically.

Repository and system instructions override this workflow. Invocation plus plan approval authorizes only the selected task-scoped review route, shared-policy finding remediation within the approved task, affected checks, declared disposable-output cleanup, task-owned staging, exact restaging of already staged affected paths, and an approved lifecycle edit. It excludes an automatic route change or waiver, commit, amend, push, PR changes, destructive commands outside that cleanup scope, undisclosed source transmission, unplanned files, and unrelated staging. Hand an authorized commit to `$aquarium:task-commit`.

Do not start or mutate Podway before plan approval. The plan discloses the selected review route, target scope, route-specific reviewer or waiver authority, session start or resume, the separate fenced `begin`, evidence, decisions, route recovery, rework, goal assessment, completion, and supported disposition. The selected route remains effective until an explicit bounded change. The plan also names any downstream consumer and approved `repository-required` or `external-handoff` promotion; otherwise task promotion is unavailable. `plan-only` stops without mutation. The shipped v3 pair holds Markdown `plan-handoff` before any start or file creation.

Approval explicitly omitting Podway approves the plan without those operations. Accept opt-out only before the first managed-session mutation. Afterward classify every stop or opt-out request through the shared `Handle In-Progress Stop Requests` flow; never assume pause, cancel, reset, or an in-place switch to non-Podway execution.

## Review recommendation and delivery

Before plan approval, use [review strategies](../../references/review-strategy-contract.md)
to recommend a route from the Task goal, scope, difficulty, impact and
uncertainty. Record Master's selection in the same plan approval and preserve
an already explicit choice. Use [result handoff](../../references/review-result-handoff.md)
for sender/receiver observations and recovery of the same review results.
Subagent Review requires three base reviewers plus one UI/UX specialist
when applicable; Herdr uses a main reviewer and native children. These are
technical review teams, not changes to ordinary Executor/Evaluator ownership.

## Load Phase Skills in Order

For an admitted adaptive Task, resolve only the actual due phase owners from the approved work and mapped current placement under [adaptive execution](../../references/adaptive-execution.md#consume-mapped-current-work). Read each selected installed leaf skill completely before its work. Keep independent grouped assessments and all due postconditions; do not require unused phases.

For the existing canonical or admitted legacy path, resolve every phase skill from the installed Aquarium plugin, read its complete `SKILL.md`, and follow it in this exact order:

1. `$aquarium:task-plan`
2. `$aquarium:task-implement`
3. `$aquarium:task-refine`
4. `$aquarium:task-verify`
5. `$aquarium:task-document`
6. `$aquarium:task-review`
7. `$aquarium:task-close`

Treat a missing phase skill as a broken plugin installation. Do not silently inline, reconstruct, reorder, or substitute its workflow.

Immediately after plan approval and before implementation, re-read the task lifecycle vocabulary; in `plan-handoff`, defer this roadmap edit until `resume`. Preserve `In Progress` or `In Review`. For a terminal task, ask whether to reopen it through a roadmap-defined active state and stop without approval. Otherwise change it to `In Progress` only when that exact state is defined; when absent, preserve the current status. Verify this task-owned edit before loading `$aquarium:task-implement`.

## Gate Transitions

After each coherent delivery group, re-read the roadmap entry, Git state and exact candidate. For ordinary Actions, record complete Executor delivery and current checks; implementation, refinement and verification share the assessment at `assess-verification`. The retained Evaluator assesses every original criterion and all due obligations. The Coordinator checks the complete applicable report, completes its ordinary Action and uses that assessment at the semantic Decision. Admitted formal v1 Tasks retain their original delivery receipts and assessment boundaries. Continue only when these postconditions and all native authority gates hold:

| Phase | Required postcondition |
|---|---|
| Plan | Approve the decision-complete plan. `plan-only` stops without mutation. On shipped v3 Task, Markdown `plan-handoff` holds before session start or file creation. Apply any authorized roadmap transition only before ordinary implementation. |
| Implement | The approved behavior exists as an isolated task-owned diff and focused implementation checks have current evidence. |
| Refine | Deslop and bounded optimization are complete; the post-deslop baseline and confirmed optimization delta follow the staged-diff contract. |
| Verify | Every applicable roadmap requirement maps to current passing agent-run or explicit user-run evidence for the refined target, no required check is failing or stale, and any layer recorded as not applicable carries evidence for that judgment. |
| Document | Canonical documents, affected directory guides, any active dossier, roadmap, and release note are current; applicable final prose passes and documentation validation have current evidence; accepted task information is promoted to its canonical owner; every repository handoff is actionable for a named future consumer with a clear Internal or External lifecycle; completion or runtime evidence is not duplicated as handoff prose; consumed or stale Internal entries are removed or updated. |
| Review | One exact complete Task target received its selected completed delegated review or explicit waiver assessment; the route-specific evidence combination is valid; every actual requirement has a conservative criterion-level completion assessment; no criterion is `unmet` or `unverified`; every valid Medium-or-higher finding is fixed and checked, with local settlement or required provider reassessment on corrected bytes; and every finding in the frozen eligible Low set has one completed shared disposition and current local verification. Historical Low counts may remain nonzero. |
| Close | The user approved tests, documentation, the exact final implementation, and the terminal status; any authorized commit succeeded through `$aquarium:task-commit`. |

- Before each review, bind the effective route to the approved plan or explicit later checkpoint authority. Carry the prior completed ordinal, assessment kind, finding lineage and dispositions, remaining remediation and confirmation authority, and corrected target into the checkpoint. On the v3 path, derive the next assessment ordinal from completed delegated reviews and completed waiver assessments across all retained Groups in the same session, including earlier goal revisions. A completed checkpoint consumes exactly the next ordinal even when it reports findings or failing Mulgae CI; an incomplete or failed operation consumes none. Bind the caller-supplied ordinal-continuity check to the current goal revision, the prior and current ordinals, assessment kind, selected review mode, and its authority, and admit an ordinal only when the check passes. Native recovery inside one operation uses `resume-current` and reuses the pending ordinal. A fresh assessment after an exact `complete` or `waived` operation uses `continue-current`, keeps the same route, preserves lineage and authority, and consumes the next ordinal. Switching after completion also uses the next ordinal; switching after an incomplete operation retains the pending ordinal. Use Podway verbose exact references when active or an exact recoverable chain after opt-out; never use `latest`, objective inference, or an uncertain candidate. Existing sessions retain their declared Procedure version and evidence meaning.
- Before each staged Herdr checkpoint, stage and reconcile the complete authorized Task candidate, including new files and current documentation, under the shared [target-preparation contract](../../references/review-routing-contract.md#preserve-route-specific-targets-and-guarantees). Preserve unrelated index entries and stop if they prevent safe isolation. Delegate only after preparation; the reviewer cannot stage. Retain the adapter-bound evidence and immediate owned-resource disposition returned by `task-review`.
- Assessment ordinals one through three use work-unit scope with authorized remediation. Give the reviewer the exact Task objective, criteria and authorities; base revision; staged index tree and path inventory, with native source identity recorded separately; ordered work commits when they exist; included paths and artifacts; excluded state; and verification evidence. Stop immediately on approval. Reuse the same brief for preflight and execution, then aggregate all accepted route evidence conservatively. Record native implementation and documentation finding counts as descriptive source facts, and record finding counts as consistent only when the unresolved total equals the Medium-or-higher plus Low buckets. Separately derive phase-owned obligation totals from backend-check remediation, valid findings, and unmet completion criteria; only those totals may select an owner. Route serially through operation admission, finding confirmation, backend check, the retained Evaluator assessment, completion, finding classification, explicit rework authority, then implementation, verification, and documentation ownership. Unverified Evaluator completion returns to its authorized evidence owner; it never starts another provider operation automatically. A failed Mulgae backend check enters the authority gate; unmet completion or Medium-or-higher findings first take local-correction classification, and nonlocal obligations enter that gate and then the first nonzero owner in that fixed phase order. `not-provided` is admissible only for Herdr, Subagent Review, and waiver after workflow verification has independently passed.
  - Each serial decision owns one evidence axis. Do not move CI, completion, finding, or authority predicates into another gate to fit a guard limit. When an admitted gap reaches the end of the owner chain with every obligation count zero, return to review as inconsistent evidence instead of approving it. Fix valid findings and rerun invalidated checks. Eligible local corrections compose with the source review; other corrections receive the next authorized provider assessment.
  - Handle Low findings as one frozen set identified by original route evidence, exact target and source finding IDs. Verify scope, disposition, current checks and the exact delta at `local-settle`. Use independent `assess-local-settle` and `decide-local-settle` before moving forward. Preserve the review's original coverage and remaining authority.
- Assessment ordinal four uses remediation-confirmation scope. Restrict its brief and reviewer request to the frozen findings, correction delta, invalidated criteria, directly affected callers, contracts and tests, and correction-caused regressions. Carry unaffected criterion assessments only when current evidence proves they remain valid. Every user-authorized later assessment uses the same kind and mode. Handle eligible local corrections and Low findings locally. When a failed Mulgae backend check or a nonlocal correction establishes necessary provider rework, stop at a fresh `decide-user-direction` attempt without selecting an outcome. The user's `fix-and-review` decision authorizes only the resulting bounded correction and one next-ordinal remediation confirmation. If it still establishes rework, the new attempt must stop for a new user decision. A material objective, requirement, or changed-surface expansion requires an explicitly approved new goal revision. Reconcile the retained review history and carry forward the next ordinal on an approved revision. A reset breaks continuity and causes subsequent Group activation to be refused.
- After the final review completes, create and stage a task package only when the plan or separate approval names its consumer and purpose. Verify live native evidence, schema-specific native target binding, and copied projection before presenting the final diff; otherwise pass an explicit absence to closeout. Leaf phases never create a package implicitly.

Distinguish a leaf phase summary, Podway recovery evidence, and a durable repository handoff. Only the last belongs in project documentation. Reject audit logs, completion summaries, evidence collections, routine validation records, and ignored runtime references. On failure, re-enter the earliest phase that owns the requested change, rerun invalidated phases, keep the goal active, and stop:

- `$aquarium:task-implement` for a behavior change, including a rejected final approval whose correction changes behavior;
- `$aquarium:task-verify` for missing evidence;
- `$aquarium:task-document` for a documentation-only objection;
- `$aquarium:task-refine` for a cleanup-only correction.

When Podway is active, verify Gen2 observation v8 for the exact work identity,
Base and selected Group, scoped attempt and goal revision before dispatch.
Use current `--if-cursor` fences or scoped batch context for progression. Check
the actual Executor result and the independent Evaluator's applicable verdict.

In the Task Group, preserve the approved correction set, authority, findings,
remaining review budget and exact trace. Rerun affected verification and
assessment under the live mapped operation. If local settlement finds a new
blocker, use the independent settlement assessment and separate Coordinator
scope and authority check. Preserve the prior review's target and ordinal.
For `refine`, record a native skip reason only when the phase is inapplicable.
Use the [replan and rework gates](../../references/adaptive-execution.md#design-regression)
and repeat the passing Anchor plan check on replan. Carry 3+1 review usage
across Groups.

After `group return` use Base `task-proof-decision`. Only an actually completed
Group with verified completion evidence can prove achievement. Record stopped
work as nonachievement. At `approve-closeout` record `changes-requested` only
for actual authorized change, then follow the Base replan path. Silence,
ambiguity or a decision to keep the Task in review leaves the Decision open.

After `$aquarium:task-close` returns a verified commit or approved no-commit
result, settle Base `closeout` and verify
[session finalization](../../references/podway-integration.md#finalize-before-reporting-completion).
Apply `handed_off` only from verified authoritative evidence. Preserve an
approved uncommitted result. A completed session without a supported
disposition remains undisposed. Goal revision requires actual new scope or
goal authority and returns to the Base Anchor after activation.

## Own Goal Lifetime

Create a Codex goal only after plan approval and an explicit user request under its tool contract. When authorized, inspect the current goal, continue it when it represents the same task, create one containing the task ID and evidence boundary when none exists, and stop rather than replace a different unfinished goal. Otherwise proceed without a Codex goal. Omit a token budget unless the user explicitly supplied one.

When a Codex goal is authorized, keep it active through every phase. Mark it complete only after `$aquarium:task-close` succeeds, any selected Podway finalization is verified, and no required task work or authorized lifecycle action remains. Mark the goal blocked only when the host's goal tool defines a blocked state and its own repeated-blocker rule is met by the same unresolved external blocker persisting across consecutive goal turns with no authorized action remaining; otherwise keep it active and report the exact gap.

## Resume Without Shadow State

Do not create or read `.aquarium` or another orchestration state file. On continuation, reconstruct progress from the named roadmap, current Git index and worktree, goal state, repository-native documentation state, verification evidence in the conversation or repository, and the selected route's evidence and finding lineage. When Podway is active, its latest native observation envelope (`podway.observation-result/v8`) is also required reconstruction evidence.

Treat bounded readback previews as metadata; retrieve each selected complete value through digest-bound evidence-read pagination, and re-observe and restart when a page token is stale.

A matching prepared revision resumes through its fresh `session.begin` template; a running session resumes at the earliest unproven phase only when the active procedure ID, canonical task identity, goal revision, and current node agree. A recorded plan handoff also requires the exact artifact checks in the shared reference. Otherwise stop rather than repairing history by inference.

Resume at the earliest phase whose postcondition is not currently proven. Preserve the same frozen Low set and reuse completed verified dispositions; process only the remaining items. Do not reset review ordinals, create a replacement session, or repeat review or settlement merely to recreate a report. Invalidate only evidence affected when task-owned code, tests, documentation, roadmap state, review target, or repository authority changed after it was recorded.

On the Podway path, when only finalization remains after a verified accepted commit or permitted no-commit result, resume the shared finalization steps without repeating the proven leaf closeout or commit.

## Report Orchestration State

Keep progress updates concise. At every user-facing stop and final handoff, lead with the task goal targeted and whether it was achieved and verified, the concrete outcome (including failures, skipped checks, or gaps), and any remaining next step naming who acts, then provide the required orchestration evidence below; keep inter-agent and plan-handoff contracts unchanged. Report the completed phase, next phase, task-owned paths, current roadmap status, release-note target and decision, agent-run and user-run checks, staged and unstaged state, review route, operation, evidence reference, provenance, backend-check result, findings status, goal state, and any remaining commit or publication gap. On the Podway path, include the shared finalization report fields and distinguish repository completion from pending session finalization. A plan handoff must also report every session and artifact identity required by the shared reference.
