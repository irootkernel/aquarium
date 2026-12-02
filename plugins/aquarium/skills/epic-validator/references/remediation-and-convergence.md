# Remediation, Convergence, Closeout, and Reporting

Read this reference before settling or grouping findings, running convergence rounds beyond ordinal 1, resolving `Needs confirmation` findings, closing out the epic, handing off commits, or reporting stops.

## Settle Corrections Before Requesting Another Review

Classify the complete current issue set first. Local settlement is available only when every current blocking obligation is locally eligible; a mixed nonlocal set keeps its original rework, confirmation or user-direction route as a whole, including the complete frozen finding and criterion set. Apply [finding-disposition.md](../../../references/finding-disposition.md#decide-whether-a-correction-needs-another-review) before treating priority or a negative completion row as a provider-rework obligation. A `local-verified-fix` keeps its effective priority and is corrected and verified within the existing envelope without another approval or provider ordinal, including in confirmation-only mode. Preserve the original review and criterion rows, then bind current completion to the exact locally verified delta and the required final Evaluator assessment. Execution incidents follow [review-contract.md](../../../references/review-contract.md#reviewer-instruction-deviations); preserve usable evidence and repair only the affected guarantee under existing authority. When another provider assessment is genuinely required, run it on the selected route within the remaining grant without asking again. Only uncovered effects or exhausted necessary review authority require new approval.

## Group and Complete Remediation

Group confirmed gaps by canonical requirement owner and coherent implementation boundary. Do not add new roadmap tasks or invent task IDs.

- For a gap owned by one existing task, group the remediation under that task ID and hand the isolated correction to `$aquarium:task-commit` under that task ID. If the roadmap defines a reopen state, transition through it and return to success; otherwise preserve the successful state without adding remediation history to the roadmap.
- For a cross-task seam or omitted epic-level design requirement owned by no existing task, group the remediation under the epic ID and hand the isolated correction to `$aquarium:task-commit` under that epic ID.
- For work owned by another repository, stop with its owner, exact revision, and missing evidence. Never mutate that repository.

If ownership is ambiguous, stop before remediation and report the missing authority. Order task-owned groups by dependencies and roadmap order, then epic-owned groups. Never run two remediation groups concurrently.

For each remediation group:

1. Implement the smallest complete correction, add or update regression coverage and any durable specification required by changed current behavior, and run affected authorized checks. In an enrolled repository, include one concise release-note `entry` for a changed shipped outcome or record `intentional no-note`; otherwise record `not-enrolled`.
2. Fix every valid in-scope Medium-or-higher finding from the current admitted audit or completed review, then repeat affected checks without starting a per-group or follow-up review. Apply each Low disposition under the shared contract with its required local checks.
3. Update the roadmap only for an actual lifecycle change or actionable downstream handoff. Record Low future work in the canonical deferred-feedback or TODO owner, not as accepted risk. Never add a routine `Validation remediation`, `Validation record`, command log, tested snapshot, runtime path, run ID, or commit list.
4. Record resulting remediation commit IDs in Podway and the orchestration report, not in canonical documentation.

Confirm the group's diff, including lifecycle, record, and current-semantics documentation decisions, equals the verified correction for the recorded source findings. Record acceptance of that exact candidate by the user or under their current delegation. The approved validation envelope supplies one-commit authority for each actual owned remediation group; if it does not cover the proposed effect, obtain separate authority. Never inherit this authority from a normal Epic member-Task completion grant.

Hand that exact scope, its evidence, active validation session, owning task or epic ID, lifecycle and record edits or their explicit absence, release-note target and decision, source selected review route, original review operation, original review evidence reference, observed backend check, actual assessment provenance, consumed review ordinal and applicable assessment scope or their explicit inapplicability, waiver summary or explicit inapplicability, complete local-settlement composition or its explicit inapplicability, zero or more approved promoted manifest path and digest pairs or their explicit absence, exact candidate acceptance, and approved one-commit authority to `$aquarium:task-commit`. Before the first delegated review, provide the exact direct-audit evidence and mark source review fields inapplicable. For this remediation-group commit, state that whole-Epic confirmation of corrected bytes is still pending; do not present the source assessment as coverage of the correction or ask for another commit approval when the complete handoff already carries it.

Verify the returned commit snapshot, residue, and hook evidence before completing the remediation group. Complete an authorized Codex goal only when its full objective is achieved; a remediation commit alone does not establish that. The later whole-epic confirmation owns provider coverage of this remediation-group commit. Accepted local settlement is not a remediation-group commit: carry its delta into the final epic-ID closeout candidate, preserving the source review's coverage limit, exact target and current local proof.

## Converge and Stop on Repeated Findings

After nonlocal blocking remediation from the first completed work-unit assessment, discard stale matrix, checks, and result evidence while preserving the exact trigger set and earlier route lineage. Continue any authorized Codex goal while refreshing the direct audit and running one ordinal-two `work-unit` assessment through the current route from the latest committed snapshot; an explicit safe route change remains available. A Low-only initial result does not require this cycle.

When ordinal two establishes a finding or completion gap requiring another provider assessment, remediate that verified set, rerun affected checks, refresh the complete Epic audit, and run one ordinal-three `work-unit` assessment from the latest committed snapshot. Stop early when ordinal two or three is clean or reaches completed local settlement.

If round three is incomplete, follow supported exact recovery within the approved envelope; otherwise stop without resubmitting the review. When it establishes a finding or completion gap requiring another provider assessment, freeze that correction set, implement the authorized correction, rerun affected checks, and perform one ordinal-four `remediation-confirmation`. Restrict its direct refreshed audit and Review Brief to the prior finding IDs, correction commits, invalidated criteria, directly affected callers, contracts and tests, and correction-caused regressions. Carry unaffected criterion assessments only when current evidence proves they remain valid. A material objective, requirement, or changed-surface expansion stops for an explicitly approved new goal revision.

Continue when route-specific readiness and workflow verification pass and no valid finding remains. For Mulgae, a failed CI decision remains a verification gap even without findings; Herdr, Subagent Review, and waiver instead require an explicitly absent backend check and never invent CI evidence. After ordinal four, a valid finding requiring further provider assessment blocks validation and stops for one correction-and-confirmation budget or `stop`; risk acceptance and deferral are unavailable. When only eligible local corrections or Low findings remain, settle the complete current set inside the approved envelope. Mixed nonlocal sets retain their full ordinary rework and confirmation scope. Self-evident fixes receive integrity checks, bounded behavioral fixes receive a focused test, future risks go to the canonical deferred-feedback owner, and structural work becomes a TODO candidate. State that the review predates changed bytes.

Resolve every `Needs confirmation` finding before selecting the final-review decision. Use existing read-only evidence first. If resolution requires a check, run it only when the approved validation envelope already authorizes it; otherwise leave the decision unset and ask for bounded confirmation authority. Reclassify the same finding as `Valid` or `Invalid` and use the current graph decision. The managed Validation Group declares `audit` as its only manual rework target. Return to `final-review` only through a declared YAML transition. Do not consume another review ordinal unless the selected review runs again.

Each user-authorized nonlocal correction after ordinal four grants one remediation and one next-ordinal remediation confirmation only. Apply local eligibility again after that review. Ask again only when a remaining finding or completion gap requires another provider assessment without remaining authority.

With Podway active, keep the original audit and provider findings separate and verify `final-review`, `assess-final-review` and `decide-final-review` against the current candidate. When the required work exceeds remaining authority, carry the exact issue set through `await-user-direction` and hold at `decide-user-direction` for the actual decision. The waiting action grants no work. Use the exact returned Group result for Base validation proof and cold acceptance.

When an external blocker is resolved, revalidate its exact committed revision and evidence before restarting the audit. Product or canonical-document changes make affected evidence stale. A completed Low disposition may use its required local checks without provider re-review, but the preceding review must be recorded as predating those bytes. An approved promoted-evidence projection remains outside the review target and receives commit-boundary validation.

## Closeout Readiness and Finalization

Establish readiness for final closeout only when every required check has current passing evidence, the whole-Epic selected-route operation and evidence combination are complete, any Mulgae backend check passes, every actual requirement has a conservative completion assessment with zero `unmet` and zero `unverified` criteria, every member task has a roadmap-defined successful state, no epic-owned residue remains, and one of these closeout conditions holds:

- The fresh Codex audit and latest review are clean.
- No unresolved valid or confirmation-needed finding remains, and the frozen eligible local correction and Low sets have zero pending local corrections and Low dispositions, zero current blockers, and a passing `aquarium-low-disposition-verification` result on the exact final target. Each local correction has a completed `local-verified-fix` record; each Low finding has a completed `low-self-evident-fix`, `low-bounded-fix`, `low-deferred-feedback`, or `low-todo-candidate` disposition. The source Low count may remain nonzero.

For an active or in-review Epic reaching successful closeout, classify the remaining execution-SOT content and promote durable requirements, decisions, and operating guidance to their canonical owners. Inventory every canonical roadmap consumer of its dossier. Update only this Epic's link, retain a shared dossier while another consumer is non-terminal or still references it, and delete it only as the approved last-consumer disposition. Stop on unowned durable content. A completed-Epic audit does not recreate a deleted dossier.

An incomplete review or `stop` disposition never supports completion. Store the final audited snapshot, commands, runtime paths, run identities, and detailed evidence only in Podway, native runtime, and the orchestration report. Prepare an isolated epic-ID diff only when lifecycle, dossier settlement, a completed local correction, Low disposition or future-work owner, or an actionable handoff changed; otherwise record an explicit no-change result. After assessing the goal, record its outcome and obtain user acceptance at `approve-closeout` for the exact candidate, lifecycle and record decisions, release-note decision, dossier disposition, and evidence. Only then hand any required commit to `$aquarium:task-commit` under its existing one-commit authority. Record verified commit and residue results at `closeout`; never create a validation-record or empty commit.

With Podway active, follow [Finalize Before Reporting Completion](../../../references/podway-integration.md#finalize-before-reporting-completion) after verifying the required canonical commit or approved no-change result and clean residue. Complete the terminal Action and verify the shared finalization postconditions before declaring validator completion. Record and verify `handed_off` with the exact final validation-owned repository result when one is required. When no final repository result is required, record `not_required` with the verified reason even if earlier task or remediation commits exist. Leave the final terminal session intact and never invent a reference or choose force cleanup.

Declare validator completion only after the closeout readiness above, actual user acceptance, and the verified required commit or explicit no-change result with no validation-owned residue. Verify that every member task and the Epic have roadmap-defined successful states. With Podway active, finalization must also be verified.

At the final Validation presentation, check actual successful Procedure use for distinct future reuse value and follow [Procedure preservation](../../../references/procedure-promotion.md#closeout-callers) for eligible grouped whole/fragment offers. Preserve actual cold acceptance; preservation consent and any promotion commit grant are separate. An enclosing Epic Coordinator may group these candidates with its final presentation. Apply only after original accepted closeout and required native finalization.

## Hand Off Commits and Report Safely

Every actual remediation, lifecycle, or actionable-handoff commit goes through `$aquarium:task-commit`. Include:
- Repository, roadmap, task or epic ID
- Lifecycle and record decisions, release-note decision
- Isolated scope and verification evidence
- Selected review route, original review operation, original review evidence reference, observed backend check, and actual assessment provenance
- Consumed review ordinal and applicable assessment scope (or explicit inapplicability)
- Waiver summary (or explicit inapplicability)
- Complete local-settlement composition defined by the shared finding-disposition contract (or explicit inapplicability)
- Zero or more promoted manifest path and digest pairs (or explicit absence)
- One-commit authority

On the Podway path, include the current session's continuation from the [commit handoff requirements](../../task-commit/SKILL.md#reconcile-roadmap-context). That skill owns staging, Lore and Sanho commit-boundary checks, the direct commit, hook reconciliation, and byte-for-byte snapshot verification. Never commit independently.

Use `$use-sanho` directly only for separately authorized synchronization outside the commit boundary. Commit is not upstream publication. Do not push, amend, open or modify a PR, release, or claim live validation without separate authority and evidence. Request renewed approval before further mutation when the resolved execution SOT source set or its requirements change materially, or when remediation would add a new requirement, cross repository scope, cause destructive impact, or exceed a safely isolatable existing epic requirement. Renew the dossier waiver for an active or in-review epic when the revised source set still has no dossier.

Do not create or read `.aquarium` or other shadow state. Resume from roadmap, Git history and worktree, current goal, recoverable approval, repository evidence, and the selected route's exact records. Preserve the same validation session, review lineage, frozen Low set, completed dispositions, pending count, and consumed one-pass authority. Never restart the audit, replace a review root, or reset a budget merely to rebuild conversational context.

For user-facing stops, lead with the validation goal targeted and whether it was achieved and verified, the concrete outcome (including failures, skipped checks, or gaps), and any remaining next step naming who acts, while keeping inter-agent and commit handoffs unchanged. At each stop report:
- Baseline, audit status, remediation groups and owners, current goal, commits, checks
- Selected route, operation, evidence reference, provenance, backend-check result, route-specific findings status
- Canonical changes or explicit no-change state, worktree boundaries, publication state, and exact next safe action
- On the Podway path, include the shared finalization report fields and distinguish repository completion from pending session finalization
- For a waiver, also report `review waived`, its authority and reason, and the resulting assurance limitation; never present it as delegated review

Retain `workflow-owner: aquarium:epic-validator` and the exact candidate binding in every commit handoff under the shared attribution contract, including owned corrections and closeout.
