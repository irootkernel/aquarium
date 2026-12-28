---
name: task-close
description: "Confirm and close one reviewed roadmap task, including an explicitly selected terminal status and optional commit handoff. Use when $aquarium:task-handler delegates closeout or when the user explicitly invokes $aquarium:task-close with exact task identity, complete review evidence, and a final task diff."
disable-model-invocation: true
---

# Task Close

For an ordinary Task handler, require the applicable complete final `aquarium.evaluator-assessment/v3` and exact final candidate composition from [Task orchestration](../../references/task-orchestration.md). An Evaluator pass supplements all closeout gates and grants no user approval or commit authority.

Read [commit-attribution.md](../../references/commit-attribution.md) for message formatting and change origins, within this skill's existing effect boundaries.

Close only the reviewed task established by `$aquarium:task-handler`. When invoked directly, require the repository, roadmap path, task ID, final task diff, verification summary, documentation state, already authorized review route or waiver, and the selected route's complete evidence. Direct invocation grants no route-selection or waiver authority. Read [review-routing-contract.md](../../references/review-routing-contract.md), [evidence-residency.md](../../references/evidence-residency.md), and [finding-disposition.md](../../references/finding-disposition.md). This phase owns completion evidence and lifecycle selection; `$aquarium:task-commit` owns any actual commit.

## Assemble Existing Evidence

Apply [artifact cleanup](../../references/artifact-cleanup.md) before successful
closeout. Require verified removal of disposable build/test outputs, local
Sorage Channel/Exchange/Handoff staging, Haeryong/`$stack-diagram` `/tmp`
staging, and untracked `$humanize-korean` `_workspace/` scratch—or a justified
retained path, receiving owner and retention end condition. Return unresolved
cleanup to its owner and keep closeout pending; a clean Git status or passing
tests do not resolve it. Do not rerun tests solely to confirm cleanup.

Determine whether repository authority makes an authorized commit, publication, merge, or other lifecycle evidence part of completion. Keep the task in review when required evidence is missing or its action is unauthorized.

Assemble evidence already produced by the agent and explicitly supplied by the user. Do not rerun user-confirmed tests or documentation checks solely to mark the task complete or prepare a commit. Repository-required hooks, generators, and synchronization commands still apply when they cannot be waived; disclose and report them separately.

Confirm that approved requirements, applicable verification, due refinement (including Deslop and optimization when required), durable documentation, selected-route completion assessment, and finding dispositions are represented in the final task evidence. Require the route-neutral fields from the shared routing contract, including the consumed review ordinal and applicable assessment scope when applicable, plus the exact reviewed and final target identities. Admit only a completed evidence combination for the selected route. An incomplete or failed delegated operation cannot support closeout.

For Mulgae, retain its exact root or verified composite, reviewer provenance, committed publication, complete coverage, successful findings query, and passing backend check. For Herdr or Subagent Review, require authoritative native lifecycle or host-delegation evidence, reviewer provenance, and an explicitly absent backend check. For a waiver, require explicit waiver authority, Coordinator waiver provenance, the exact target, reason, assurance limitation, and an explicitly absent backend check; record `review waived` and do not imply that a reviewer ran. Never require or invent another route's native evidence.

Successful closeout also requires current workflow verification, zero `unmet` and zero `unverified` completion criteria, no unresolved valid Medium-or-higher or confirmation-needed finding, and complete disposition of every admitted Low finding. A waiver removes only delegated review. It does not remove verification or completion assessment. Do not invent a terminal state when the roadmap lacks one.

When the review predates an accepted local-settlement delta, require the complete
local-settlement composition defined by the shared finding-disposition contract.
Verify that the final diff contains only that permitted
delta plus separately approved lifecycle and promoted-evidence changes. Do not
request another provider review solely because the target changed in this allowed
way. Reject any stale, failed, ambiguous, or additional change.

Keep final evidence in the orchestration report and native runtime. Do not add a completion log or validation record to the roadmap, and never treat an ignored runtime path or run ID as durable documentation.

Verify any repository-required task-linked dossier settlement is already part of the reviewed documentation candidate. In a standing group such as Aquarium's `EPIC-000`, close this Task's dossier after durable promotion and shared-consumer checks while preserving the parent group's active status. If the candidate omitted that work, return it to the owning handler phase for correction and required checks. Local eligibility applies through an admitted review's classification; closeout does not add an edit or bypass that graph entry.

## Select the Terminal Status

Before final approval, re-read the exact task entry and classify terminal states only from the roadmap vocabulary. Treat `Completed`, `Blocked`, and `Deferred` as terminal only when that roadmap defines them with completion meanings.

Preserve an existing terminal state. For a non-terminal task (`In Progress` or `In Review`), show its exact current status and ask the user to select one available roadmap-defined terminal state, keep the current state, or cancel. When only one terminal state exists, ask for confirmation rather than choosing it. Never select a terminal state from evidence, prior intent, or the usual successful outcome.

For a non-terminal task whose roadmap defines `Completed` (including `$aquarium:tool-adoption` Track A Gate 2 and Track B single-Task `EPIC-000` Gate 3), terminal-status confirmation (`Completed`) may be bundled **in the same single structured user prompt** alongside the three final-approval questions below, displaying the exact current status, proposed status-only edit, and final diff. Apply `Completed` only after the user explicitly confirms both the terminal status and all three approval questions; never pre-mark `Completed` prior to approval.

If the user keeps the task non-terminal or cancels, do not commit and return the exact remaining gap. Otherwise show the exact proposed status-only edit before asking for final approval.

For an actually used Procedure with successful operation and distinct future
reuse value, follow [Procedure preservation](../../references/procedure-promotion.md#closeout-callers)
to prepare the read-only grouped offer with this closeout presentation. Return
any exact content consent and separate promotion grant in the ordinary handoff;
the parent applies it only after original finalization. Under an Epic envelope,
let its Coordinator group member candidates at Epic closeout. Skip this when no
eligible Procedure was used.

## Ask for Final Approval

Present or identify the exact final task diff, selected status edit, record decision as an exact proposed edit or explicit `no record edit`, and whether a commit is proposed. Include any dossier disposition already settled in that diff. Use structured `request_user_input` when available and ask all three questions together:

1. Tests: "Have you reviewed the current applicable test evidence, including who ran each check, and accepted it for this final implementation?" Offer `Evidence accepted`, `Not yet or failed`, and `Not applicable`.
2. Documentation: "Have you reviewed and accepted the documentation and roadmap changes in this final diff?" Offer `Docs approved`, `Needs revision`, and `Not applicable`.
3. Implementation: Ask whether the user fully approves this implementation with the displayed terminal status. Offer `Approve and commit` only when a commit is requested or required, offer `Approve and close without commit` unless repository authority requires a commit, and always offer `Request changes`; include `Keep in review` when only one approval option applies.

When terminal-status confirmation is bundled into this single prompt, one affirmative reply selecting `Approve and commit` (with `Tests` and `Documentation` accepted and `Completed` confirmed) authorizes applying the status-only edit, running mandatory status-specific documentation validation, and handing off directly to `$aquarium:task-commit` for those unchanged bytes without a second commit prompt. Honor an explicit split (`Approve and close without commit`, `"accept without commit"`, or `"수락하되 커밋 보류"`) by applying `Completed` and halting before `$aquarium:task-commit`. During Sync Window 1 pre-`v0.1.25` maintainer dogfooding (`ADR-0008`), callers may read checkout-local `skills/{task-close,task-commit}/SKILL.md` and references directly by filesystem path rather than dispatching host-installed `v0.1.24` Class 3 `$aquarium:task-commit`.

If structured ask/answer is unavailable, ask the same three concise questions one at a time. Count `Not applicable` as affirmative only when explicitly selected and consistent with repository requirements. Only `Approve and commit` and `Approve and close without commit` are affirmative implementation answers. Never infer approval from silence, an earlier commit request, or general satisfaction.

If any answer is negative, pending, ambiguous, or inconsistent with a required gate, preserve the current non-terminal state, do not commit, and return the feedback or exact gap. Treat `Keep in review` as a hold without requested changes and `Request changes` as a correction request naming the exact objection.

## Apply and Hand Off

Use the active v3 Base closeout suffix and its verified proof. A commit for an
in-session correction remains intermediate. For a terminal closeout return the
verified commit or approved no-commit result and identify pending native
finalization for the Coordinator.

Only after all three answers are affirmative, apply the exact approved status edit and run mandatory status-specific documentation synchronization or validation not covered by current evidence. The approved status-only edit does not invalidate approval; any other task-owned code, test, documentation, or roadmap change does, so show the updated final diff and ask again.

For `Approve and close without commit`, do not stage or commit anything. Verify the task is terminal while the complete task-owned diff remains uncommitted, and return the approved lifecycle and record decisions, including explicit absence of a record edit. This path is unavailable when repository authority requires a commit for completion.

For `Approve and commit`, invoke `$aquarium:task-commit` with a closeout handoff retaining the verified `change-origin` and naming the repository, canonical roadmap path, exact task ID, approved terminal status edit, approved record edit or explicit `no record edit`, exact commit scope, the documented `entry`, `intentional no-note`, or `not-enrolled` release-note decision, verification evidence, selected review route, original review operation, original review evidence reference, observed backend check, actual assessment provenance, consumed review ordinal and applicable assessment scope when applicable, waiver summary when applicable, exact reviewed and final target identities, the complete accepted local-settlement composition or its explicit inapplicability, zero or more approved promoted manifest path and digest pairs plus their owning-workflow native validation results or their explicit absence, and the user's one-commit authorization. Include Mulgae-specific evidence only for the Mulgae route. For Herdr, Subagent Review, or waiver, state explicitly that no hardening deferral applies.

Do not stage or commit independently. The handoff grants no amend, push, PR, release, or unrelated staging authority.

Return the three answers, final roadmap state, selected terminal status, approved lifecycle and record decisions, dossier disposition when applicable, release-note target and decision, mandatory commands and exit codes, task-commit result and commit identifier when created, publication state, and remaining gaps to the coordinator.

When a Podway-backed handler delegates this phase, identify this session's final-closeout continuation in any commit handoff and return the verified commit or permitted no-commit result with Podway finalization pending. The current Aquarium caller must follow [Finalize Before Reporting Completion](../../references/podway-integration.md#finalize-before-reporting-completion) before declaring the handler complete. This leaf result does not establish that the session is completed; a standalone invocation does not activate Podway by implication.

For an admitted adaptive Task, use the mapped acceptance and closeout placements under [adaptive execution](../../references/adaptive-execution.md). Preserve the exact accepted candidate and actual commit evidence. Interrupted native finalization resumes the same session without repeating a successful commit; this leaf never declares native completion.
