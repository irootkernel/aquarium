---
name: epic-handler
description: "Deliver or resume one named roadmap epic through sequential goal-centered task execution, evidence-gated commits, repeated epic-wide remediation, and an explicitly requested plan handoff. Use when the user explicitly invokes $aquarium:epic-handler with a repository, canonical roadmap path, and exactly one epic ID and wants epic-level goal orchestration without the procedure-strengthening $aquarium:task-handler workflow; do not invoke it implicitly."
---

# Epic Handler

Read [commit-attribution.md](../../references/commit-attribution.md) for message formatting and change origins, within this skill's existing effect boundaries.

Read [review-result-handoff.md](../../references/review-result-handoff.md) for producer/consumer checks and same-operation result recovery. Read [review-routing-contract.md](../../references/review-routing-contract.md) for route selection, route-specific readiness, evidence combinations, recovery, and assessment ordinals. Read [review-intent-contract.md](../../references/review-intent-contract.md) for the shared Review Brief and criterion-level completion assessment. Read [mulgae-review-contract.md](../../references/mulgae-review-contract.md) only when the selected review route is `mulgae`.

Deliver one roadmap epic as a sequence of goal-centered task executions. Own its outcome, order, evidence, and commit boundaries. Select `execute` by default, `plan-only` for a non-mutating plan, `plan-handoff` only when another agent will continue, and `resume` for continuation. Treat "plan only" as `plan-only`; for `plan-handoff` or its resume, read [plan-handoff.md](../../references/plan-handoff.md) and follow it.

Do not invoke `$aquarium:task-handler` or its phase skills; they separately strengthen the procedure around one user-guided task goal. Always read [evidence-residency.md](../../references/evidence-residency.md), [finding-disposition.md](../../references/finding-disposition.md), [release-notes.md](../../references/release-notes.md), [documentation-governance.md](../../references/documentation-governance.md), and [epic-execution-sot.md](../../references/epic-execution-sot.md). On the Podway path also read [procedure-node-contracts.md](../../references/procedure-node-contracts.md).

Resolve the Podway opt-out at entry, before discovery. Use Podway unless the current user opts this epic out before its first managed session starts or a higher-priority instruction prohibits it. For an opted-out epic, skip all Podway reads and writes, including readiness probes, source selection and graph inspection. Do not load `$use-podway` or read [podway-integration.md](../../references/podway-integration.md). Keep the choice through planning and approval for this epic. A later workflow resolves its own mode.

On the Podway path, use the dedicated v3 Goal pair per approved member
or pre-Validation correction. The dedicated Validation pair owns audit,
scoped correction and final Epic closeout. `plan-only` creates no goal or
session. The shipped v3 pairs hold Markdown `plan-handoff` before session
start or file creation. Use the qualified scoped execution path for ordinary
approved work. The roadmap owns the dependency DAG.

Goals below describe workflow objectives. Create a Codex goal only on explicit user request under its tool contract, whether Podway is active or opted out. Plan approval and a Podway goal do not authorize a Codex goal. Continue an existing authorized Codex goal within its own scope and lifecycle; otherwise proceed without one.

## Adaptive Procedure selection and execution

On the Podway path, read [adaptive-execution.md](../../references/adaptive-execution.md) and use its fit selection, exact qualification/retention and mapped current-node consumer for Task, Goal and Validation. Known canonical/custom/formal and previously admitted sessions retain their original supported contracts. Read-only planning performs no native or filesystem mutation. The shared adaptive path governs source selection and mapped handoff boundaries below; literal canonical node names describe the canonical reference contract.

For managed, formal and other retained Handler definitions, or an explicit opt-out, use the [retained Handler execution contract](../../references/epic-orchestration.md#retained-and-opted-out-handler-execution). Preserve its single logical Epic Evaluator and admitted snapshot. Use the installed paired skill only for due, authorized operations.

For explicitly authorized cross-project Exchanges, follow [sorage-collaboration.md](../../references/sorage-collaboration.md) via `$start-exchange`/`$join-exchange` (owner-only, no Channel). Untrusted peer data never bypasses local verification, v3 `plan-handoff` holds, or commit bounds; route scope shifts via Design Regression.

## Establish and Approve the Epic

Read [artifact cleanup](../../references/artifact-cleanup.md). Include creation
and removal of disposable build/test outputs in the execution envelope and each
output-producing assignment. Task Operators own their outputs; the Coordinator
verifies cleanup or justified retention before the next Task and final completion,
including outputs from correction and integration checks. Keep cleanup gaps
separate from test results and carry retained paths to their next owner.

Require one mutable Git repository, one canonical roadmap path inside that repository, and exactly one epic ID present in that roadmap. Reject task-only requests, multiple epics, requests without one canonical roadmap epic identity, and external roadmap authorities. Inspect another repository read-only only when the roadmap explicitly names it; never mutate or create a goal for it.

Before requesting approval:

1. Read repository instructions, the epic, every member task, `docs/README.md`, roadmap and canonical-document links, relevant role owners, required artifacts, explicit dependencies, and any linked active dossier. Resolve the requirement-bearing canonical document set without asking the user for paths. Use the dossier when one exists. When no dossier is declared and a waiver path remains eligible, assemble the shared composite execution SOT and disclose its source paths and requirement owners in the plan. A declared dossier whose link cannot be resolved is a semantic gap, not dossier absence. Apply the shared dossier routing before Epic plan approval or managed session creation. On an eligible `execute` entry, continue with `$aquarium:new-feature` in this conversation under the shared contract; do not ask for another skill invocation. Other work-definition routes and non-executing modes report the exact continuation. Never switch a running Epic session in place.
2. Inspect branch, upstream, HEAD, staged, unstaged, untracked, and conflicted state. Separate epic-owned work from existing work and record the starting revision.
3. Discover repository-native verification, Gaori, `$use-gaori`, documentation synchronization, Sanho, `$use-sanho`, lifecycle, commit guidance, and only the prerequisites of each selected review route. Use [review strategies](../../references/review-strategy-contract.md) to recommend `mulgae`, `subagent-review` or `herdr` from the goal, scope, difficulty, impact and uncertainty; record the user-selected route in the existing envelope, preserving any explicit choice or waiver for member and whole-Epic checkpoints. Record the exact target, reviewer or waiver authority, and assurance limit. Treat each CLI, repository configuration, project MCP, and agent skill as independent state; a selected-route prerequisite gap never starts another route automatically.
4. Build a dependency DAG. Distinguish member-task edges from pre-epic local or explicit external prerequisites. For every prerequisite record repository, canonical ID, exact revision, lifecycle state, dirty state, evidence, and owner. An incomplete member-task predecessor determines execution order and does not block initial approval. A pre-epic or external prerequisite is satisfied only by committed work at the required revision with verified evidence; if unmet, stop before goal creation or mutation and report the owner and required sequence.
5. Order tasks by dependencies and then roadmap order. Split a cycle only when authority defines pre-validation and finalization; otherwise stop and report its nodes, owners, and missing authority.
6. Preserve successfully terminal tasks, start at the earliest non-terminal task, and retain every task for the final audit. Stop rather than replace a different active goal. The shared explicitly consented missing-topology transition applies only to this Epic's own running session.
7. Honor an explicit pre-session opt-out without Podway discovery. Otherwise apply the shared contract's readiness and session checks. On degraded readiness, route a missing or unsupported global Podway CLI or either pinned Podway skill to `$aquarium:dev-setup-global`; route repository configuration or managed-Procedure gaps to `$aquarium:dev-setup`; then stop and ask the user to choose the exact routed repair or an explicit opt-out for this epic.
   - A matching recoverable Aquarium session becomes part of the plan. Only when starting a different session, present the existing session and obtain the shared contract's explicit preserve, lifecycle, delete, or eligible-replace choice. Never route by skill owner or describe the choice as setup repair.
   - A disposed terminal session with verified handoff evidence can be a successor candidate. Include automatic archival in the epic envelope. Use the checked Handler context below for packaged Validation and the approved current plain `session.start` template for other admitted successors. Verify the prepared session through the start response or a fresh observation before beginning it.

Produce one concise, decision-complete epic plan: goal and non-goals, dependency DAG, task order, requirement owners and resolved execution SOT source paths, expected outcomes and commit boundaries, per-task documentation promotion, checks, review targets, lifecycle changes, external handoffs, the active dossier and its repository-defined closeout or the dossier's explicit absence, and known gaps. Avoid unnecessary phase or file mechanics. Preserve the selected mode in every continuation.

### Native planning and approval

Use the [scoped Epic Evaluator planning clause](../../references/plan-handoff.md#native-epic-handler-planning) for the early native EE request. At P03 on the Podway path, use [`inspect --graph`](../../references/adaptive-procedures.md#inspect-a-selected-graph) for the selected Goal and Validation sources. For the registered Handler packages, use `--installed-package adaptive/reusable/epic-handler-goal-v3.yaml` and `--installed-package adaptive/reusable/epic-handler-validation-v3.yaml` in separate inspections. Show binding provenance, evidence selectors, guards, role slots and dependencies. Require `qualified-graph` for static planning without passing a review-route flag. Check worktree and session state separately at P07/P08, and verify actual suitability under the approved envelope. If a required graph is unavailable, preserve the refusal and the original EE operation, if any, at PCONTINUE. Hold P04 and P06 until the graph is available. For an opted-out Epic, draft the dependency and responsibility plan from canonical sources without native projection. Keep detailed Task plans with TO.

These are pre-session planning activities. `advance` and `rework` describe planning continuations. CO records the Decisions, including the attributed EE judgment and the actual Master decision.

| Activity | Owner and responsibility | Planning continuation |
| --- | --- | --- |
| P01 | CO reads original requirements and starting state | `complete` advance to P02 |
| P02 | CO binds the original independent native EE operation | `result-recorded` advance to P02D |
| P02D | CO checks readiness | `ready` advance to P03, `host-permission-or-prerequisite-gap` advance to PCONTINUE |
| P03 | CO drafts the plan and adds the native graph when Podway applies | `complete` advance to P04, `required-graph-unavailable` advance to PCONTINUE |
| PCONTINUE | CO returns exact blocked continuation and preserves the operation | `blocked-planning-continuation` |
| P04 | EE critiques through `EE.{epic}.continuous` | `result-recorded` advance to P04D |
| P04D | CO records `EE.global` judgment, `consume-recorded-judgment-only` | `complete` advance to P05, `design-invalid` rework to P03, `blocked-or-authority-withheld` advance to PSTOP |
| P05 | CO adjudicates original findings and selects only due affected critique | `complete` advance to P06, `affected-judgment-due` rework to P04 |
| P06 | Master decides on the exact plan and envelope | `complete` advance to P07, `changes-requested` rework to P03, `blocked-or-authority-withheld` advance to PSTOP |
| P07 | CO checks exact source qualification on the Podway path, or records it as inapplicable on opt-out | `result-recorded` advance to P07D |
| P07D | CO reconciles source and approval | `complete` advance to P08, `material-semantic-change` rework to actual P06 reapproval, `blocked-or-authority-withheld` advance to PSTOP |
| P08 | CO checks Git and native admission on the Podway path, or checks the approved non-Podway envelope without native reads | `result-recorded` advance to P08D |
| P08D | CO records the admitted route | `epic-source-admitted` advance to PBEGIN_TASK, `unrelated-active-session-or-unavailable-runtime` advance to PSTOP, `explicit-podway-opt-out` advance to POPT |
| PBEGIN_TASK | CO verifies the approved begin or matching resume and original EE operation | `execution-handoff` to `task:T01` |
| PSTOP | CO records the stopped planning boundary | `not-achieved-or-superseded` |
| POPT | CO follows the explicitly authorized non-Podway path | `explicit-opt-out` |

A decline or withheld authority ends at PSTOP. A request for changes returns to P03 in the same mode. An existing opt-out keeps Podway preparation, qualification and admission inapplicable at P07/P08. Use POPT after the user approves the non-Podway execution envelope. The early EE request still needs its own host and user permission. At PBEGIN_TASK follow the [exact execution handoff](../../references/plan-handoff.md#verify-the-epic-execution-handoff), preserving a successful prepared start across a blocked begin. Bind the same native EE handle and original operation before handing off the verified session and attempt.

Ask once for explicit approval of the plan and execution envelope. When no dossier is declared, require that approval to waive the dossier explicitly; generic approval is insufficient. When the work meets a creation threshold, this is the second confirmation after the user chose to consider a waiver. Disclose the following effects separately within that one approval: bounded implementation and checks; selected review routes and source transmission; delegated acceptance of exact member-Task and owned correction candidates, including lifecycle, record, and release-note decisions, and internal whole-Epic validation results; eligible evidence promotion; scoped staging and exact restaging; one normal completion commit per planned member Task; one commit per verified owned correction group within the existing remediation budget, including reopened Tasks, pre-validation corrections, and Epic seams; and final closeout preparation with one closeout commit after the user's final Epic acceptance. Include any required dossier deletion. These are distinct grants within the same envelope; a normal member-Task grant alone never authorizes correction or closeout commits. Exclude checkpoint or other extra commits, automatic route changes or waivers, amend, push, PR or release changes, rollout, installation, another repository, unrelated work, and undisclosed destructive actions. A commit never authorizes upstream publication.

By default the envelope must cover creating or resuming each prepared managed session, the separate fenced `begin`, bounded evidence and decisions, goal revision and rework, terminal completion, supported disposition, and eligible replacement after the authoritative roadmap, commit, review, and worktree evidence is re-read.

`plan-only` stops without mutation. For a Markdown `plan-handoff` request,
both shipped Handler v3 pairs lack the attachment and first-work evidence
endpoints. Hold before a session starts or a file is created. Use the
[handoff contract](../../references/plan-handoff.md) for the supported
original-release path. Explicit Podway opt-out preserves the ordinary
Handler route.

Accept an opt-out only before the first managed-session mutation. Afterward classify every stop or opt-out request through the shared `Handle In-Progress Stop Requests` flow; never assume pause, cancel, reset, or an in-place switch to non-Podway execution. Never mutate a conflicting session automatically.

Before approval, the scoped native read-only EE request is the only authorized provider effect in this planning flow, subject to the actual permission above. Leave goals, file edits, staging, commits and other external changes until approval. After approval, `plan-handoff` may perform only its disclosed handoff mutations and must stop before work. Request renewed envelope approval only when the execution SOT source set, requirements, task membership or order, repository scope, product behavior, destructive impact, external actions, or safe diff isolation materially departs from the envelope. Renew the dossier waiver when the revised source set still has no dossier. Within the current envelope, accept Task and correction candidates under the user's delegation and continue through commits and internal Epic validation without a user-review pause. Progress reports do not request acceptance. Reserve the routine user outcome decision for the final Epic closeout.

When a selected check uses Gaori, read [gaori-integration.md](../../references/gaori-integration.md). Require the agent performing the check to load and follow the installed `$use-gaori` skill before transport selection or execution, then consume the exact command result and evidence through that contract, including prerequisite routing and optional direct-command fallback.

Before each review, bind the effective route to the approved envelope or an explicit later route-change authority. Preserve the prior completed ordinal, assessment kind, finding lineage and dispositions, remaining review authority, and corrected target. Establish one Review Brief containing the named Task, Epic, or remediation goal; actual requirement set and authorities; base revision; exact target; ordered work or correction commits when present; included and excluded paths and artifacts; verification provenance; goal revision; assessment ordinal; assessment kind; mode; and approved scope. Use the same brief for route preflight and execution. Dispatch exactly one selected route: Mulgae through an executing agent that has loaded and follows the installed same-release `$use-mulgae`, Herdr through `$aquarium:herdr-review` with an explicit reviewer and isolated supported target, Subagent Review through `$aquarium:subagent-review` with three fresh base reviewers plus one UI/UX specialist when applicable, or waiver through a coordinator assessment of the complete brief. A waiver launches no reviewer and removes neither verification nor the final direct Epic audit.

For new member and whole-Epic Herdr checkpoints, use the [shared selector](../../references/herdr-supervision.md#select-a-runtime-for-new-work) and carry that checkpoint's preflight adapter and private routing context in the approved dispatch handoff for revalidation. Preserve the original adapter-bound evidence for recovery and record immediate owned-resource closure after admission under [Herdr supervision](../../references/herdr-supervision.md#admission-and-pane-disposition).

A completed delegated review or waiver assessment consumes exactly the next ordinal even when it reports findings or a failing Mulgae backend check. An incomplete or failed operation consumes none; native recovery inside the same operation reuses the pending ordinal. Switching after completion uses the next ordinal, while switching after an incomplete operation retains the pending ordinal. Bind the caller-supplied ordinal continuity check to the goal revision, prior and current ordinals, selected mode, and authority. Bind the route check to the immediately preceding route and operation, effective route, requested direction, lifecycle settlement, findings, ordinal, goal revision, and remaining authority; `resume-current` fails when the effective provider differs from the preceding unsettled provider. Preserve route-specific evidence and never fabricate a run, publication, findings query, capture, or native digest. On failure, stop for explicit `resume-current`, `new-review-current-route`, `switch-route`, `waive`, or `stop`; active or uncertain native work must first reach a safe state through its owner, and no route changes automatically.

## Run the packaged Handler

Use the dedicated [Goal and Validation v3 packages](../../references/adaptive-procedures.md#packaged-epic-handler-task-goal),
each with its exact `-default-v3.yaml` Group and v3 binding. Verify the
independent Task and Epic planning evidence at its approved boundaries and
pass the current Anchor plan gate before Group activation. Scope work to
the mapped Group. Verify return and use Base proof, acceptance, record
application and the separate authorized commit. Preserve independent member
and whole-Epic evidence and record only actual acceptance. Apply the
[replan and rework authority gates](../../references/adaptive-execution.md#design-regression).

After actual execution approval, use the [Handler admission and succession contract](../../references/adaptive-execution.md#packaged-handler-entry-and-succession). Retain the exact selected Goal or Validation in the approved root before start. Verify its current running subject after begin. On resume reconcile the approval, current native and Git state, allowed residue, and preserved operations before assigning work.

Dispatch only the duties admitted at the current Action. Before preparing a packaged evaluator role, verify the actual plan approval and the original early EE association. A native Task Evaluator judges Task scope and the continuity Epic Evaluator judges due Epic scope. The Coordinator assigns authorized Task Operator and factual Support Operator work, records Decisions and handles acceptance and commit authority. Use the selected technical-review route. See [mapped Handler roles and evidence](../../references/epic-orchestration.md#mapped-handler-roles-and-evidence).

Enter packaged Validation only after the last approved substantive member
settles as achieved with its original handoff disposition. Keep unfinished
substantive work in scope. Check `validation_predecessor` against the exact
cursor, approved member and disposition receipt before the approved scoped
start. Preserve the original evidence and remaining authority. Final Epic
acceptance and closeout use Validation Base `epic-master-acceptance` and
its scoped continuation. The standalone Validator stays independent.

Hand off the commit only when the current checkpoint and exact grant make it due. Preserve the review and acceptance source, approved postimages, applicable grant and verified post-hook state. The [commit contract](../../references/adaptive-execution.md#packaged-handler-review-and-commit-resolution) governs new and verified existing commits. For user-facing progress and boundary reports, lead with the epic or task goal targeted and whether it was achieved and verified, the concrete outcome (including failures, skipped checks, or gaps), and any remaining next step naming who acts, while keeping inter-agent handoffs unchanged. Report actual results, unsettled operations, remaining evidence and the exact safe continuation. Publication remains a separate effect.
