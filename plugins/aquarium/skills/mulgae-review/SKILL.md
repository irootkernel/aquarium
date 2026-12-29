---
name: mulgae-review
description: "Run one report-only standalone Mulgae review of an exact supported change target or named Task or Epic completion candidate. Use when the user explicitly asks Aquarium to use Mulgae outside an active Task or Epic handler."
disable-model-invocation: true
---

# Mulgae Review

Read [commit-attribution.md](../../references/commit-attribution.md) for message formatting and change origins, within this skill's existing effect boundaries.

Run one standalone review through Mulgae and return an advisory report. This skill supplies review intent and consumes the result; `$use-mulgae` owns source admission, provider execution, waiting, recovery, publication, retention, and every other native lifecycle action.

## Load the contracts

1. Read [review-intent-contract.md](../../references/review-intent-contract.md) completely.
2. Read [mulgae-review-contract.md](../../references/mulgae-review-contract.md) completely.
3. Read [finding-disposition.md](../../references/finding-disposition.md) completely.
4. Read [evidence-residency.md](../../references/evidence-residency.md) completely.
5. Require the agent that will perform the review to load the separately installed `$use-mulgae` skill in its own execution context and follow its release-matched instructions before selecting a transport or starting work.

## Resolve purpose and target

Preserve an already supplied purpose, target, roles, work-unit identity, and revision. Do not ask for them again.

- Select `change` for a request to evaluate the intended effect of a selected change. Never turn that result into Task or Epic completion approval.
- Select `completion` when the request asks whether a named Task, Epic, or bounded requirement set is fully satisfied. Resolve and read its canonical authority and applicable checkpoint before dispatch.
- Reject an unidentified or materially underspecified completion basis as unqualified. Return the supported defect review and the missing authority; do not invent criteria, assign the latest active Epic, or silently convert the request to `change`.

Resolve exactly one target supported by the installed Mulgae release: `workspace`, `stage`, `head`, `commit`, or `diff`. Keep its native meaning. For `stage`, inspect Git state read-only and preserve the HEAD-to-index target and index context; unstaged or untracked bytes remain excluded. Resolve committed operands once, preserve the `..`/`...` diff operator, and use resolved Git content for head/commit/diff. A completion request without a diff may use the whole resolved HEAD tree. Never stage files or manufacture a change. Reject retired dirty/patch/stdin requests before provider work instead of translating them silently.

Read relevant unchanged implementation and authority through the native source plan. Keep workspace/index unchanged through terminal completion; the source identity is selection metadata, not a snapshot. Do not transmit another repository, private conversation, credential, or raw provider artifact without separate authority. Follow native conflict and unsafe-source admission for the selected scope; an unrelated index conflict alone does not reject a committed Git target.

See [examples.md](references/examples.md) for the three required standalone request shapes.

## Build and dispatch the review

Construct one concise single-line Review Brief under the shared intent contract. Include the purpose and identity, problem and outcome, actual criteria with sources, constraints and non-goals (carrying forward planning-isolated `Side Discoveries` as explicit `Non-goals`, treated as out of scope absent behavioral regression or contract contradiction), authority basis, exact candidate and excluded state, completion checkpoint, existing verification and its provenance, unavailable checks, selected roles, and any native lineage. Embed the applicable `<= 500`-byte single-line `LintObjective`-safe focus clause (`change` or `completion`) from [mulgae-review-contract.md](../../references/mulgae-review-contract.md#review-brief-focus-clauses-sanitized-excerpts-and-resume-guard) without prompt meta-instruction overrides; keep `Previous finding responses` excerpts double-quoted `"..."` (stripping or replacing internal `"` and avoiding leading `'`), never read `--output aquarium-json` into model context, and never combine `--resume-run` / `resume_run_id` with changed Brief bytes (`resume_objective_mismatch`). For a generic change with incomplete intent, distinguish known facts from inferred intent and state the limitation.

A standalone invocation has no embedded goal revision, review ordinal, review mode, or owning-workflow advancement. Include such values only when the request supplies them as relevant context, and never manufacture them to satisfy an embedded-workflow rule.

Assign every applicable criterion to at least one responsibility in the already selected role arrangement. Do not add roles or provider calls merely to fill a gap. If the authorized arrangement leaves a criterion uncovered, keep it `unverified` in the result.

For `completion`, prepare and consume native requirements under the shared Mulgae contract, including the narrow caller-owned input-file exception. Give `$use-mulgae` the exact target, roles, requirements path when applicable, and identical Review Brief for preflight and execution. Follow its asynchronous start-and-await flow, retention advisory, and exact recovery rules. Do not duplicate or override provider selection, budgets, source access, retries, cancellation, extraction, or publication. Do not replace a pending or uncertain invocation, and do not start another root merely to obtain a cleaner result.

Operational completion requires one authoritative committed current-source root with complete selected-role coverage and a successful findings query. A transport success, provider success, passing CI, `reports_only`, or zero findings cannot substitute for those facts or for the criterion assessment.

## Aggregate and adjudicate

Read every accepted selected-role Markdown report admitted for the exact candidate. Preserve report identity and native source identity and consistency. Aggregate criterion evidence conservatively under the shared contract:

Apply the intent contract's assessment-state, partial-coverage, conflict-resolution, silence, non-applicability, duplicate-gap, and coordinator-evidence rules directly. Do not restate or weaken them locally. In particular, evidence that establishes a real gap makes the criterion `unmet`; an otherwise unresolved conflict remains `unverified`.

Adjudicate every finding as a hypothesis using read-only evidence under the
[Single-Ledger Role Pipeline](../../references/finding-disposition.md#evidence-verification-ledger):
build the pre-report **Evidence Verification Ledger** (directly checking
`path:line` or Git objects, callers, boundaries, tests, and authorities;
applying the positive checkable `Invalid` citation forms and the No-Appeasement
Rule; never defaulting lazily to `Needs confirmation` or omitting falsifying
proof for `Invalid`). On standalone runs, apply the 3-tier proportional remedy benchmark in
[finding-disposition.md](../../references/finding-disposition.md#benchmark-optimal-solutions-for-valid-findings)
once (skipping benchmarking on code-unchanged `low-deferred-feedback` /
`low-todo-candidate` deferrals, running Step 1 + 1-line Step 3 skipping Step 2
neighboring-module exploration on eligible isolated-effect local fixes
`local-verified-fix` / `low-self-evident-fix` / `low-bounded-fix`, and running
the full 3-step benchmark on all other verified `Valid` findings) to record a
**Recommended Optimal Solution** and rationale rather than copying the
reviewer's suggested fix, and surface the count of reviewer-reported `Medium+`
findings rejected (`Invalid`) or downgraded to `Low` next to the top-line
verdict. On embedded multi-role runs (`epic-handler`, `epic-squad`,
`epic-validator`, `task-handler`), `CO` builds the single initial Ledger
recording the reviewer's suggested remedy verbatim and **skips** remedy
benchmarking so the assigned `TO`/`EX` runs it once (while the phase's
independent report-only Evaluator confirms or reclassifies that single Ledger
without rebuilding a second one).
Preserve reported severity, validity, effective priority, owner, affected
paths, disposition, and missing authority. Do not fabricate a source line for
missing implementation. Do not modify native findings or treat an aggregate
assessment as a native Mulgae status.

## Return the standalone report

Follow the [valid-first curated user report order](../../references/finding-disposition.md#valid-first-curated-user-report-order)
(goal-first verdict -> prioritized `Valid` findings + Recommended Optimal
Solutions -> `Needs confirmation` with exact missing runtime/external check ->
separated `Invalid` falsification summary -> route lifecycle/metadata), while ensuring these distinct route-specific contents are present (content checklist, not presentation order):

1. Purpose, work unit, checkpoint, exact target, source identity and resolved Git operands, and included or excluded state.
2. Native lifecycle facts: invocation, session, current root run or historical composite read, accepted reports, coverage, publication, CI, extraction quality, findings-query status, and recovery lineage.
3. Adjudicated findings and counts by reported severity, effective priority, validity, and disposition.
4. For `completion`, every criterion with source, assigned responsibility, `met`, `unmet`, `unverified`, or `not-applicable` state, evidence provenance, remaining gap, and aggregate counts. For `change`, state explicitly that whole-work-unit completion was not assessed.
5. Verification evidence and limitations, separating observed results from author-reported claims.
6. The advisory technical result, completion support when requested, backend lifecycle status, and the exact bounded continuation for any remediation or missing authority.

Apply the intent contract's completion-support rule directly. When it does not support completion, report the exact unmet or unverified basis without starting implementation.

**Advisory Disputed-CI Note:** When a completed Mulgae run (`coverage_status=complete`, `publication_status=committed`, complete findings and requirements reads) has zero unresolved `Valid` `Medium+` findings and zero open `Needs confirmation` items yet is blocked solely by `Invalid` or downgraded-`Low` `High+` findings (`backend-check-result=fail`) or disputed pedantic `partially_met` verdicts (mapped to Aquarium `unmet` while readable target evidence and due checks satisfy the required outcome), keep `backend-check-result=fail` and native criterion rows verbatim. Present the separated `Invalid` / downgraded-`Low` proof (and any disputed `partially_met` row alongside target `path:line` and check evidence) plus an **Advisory Disputed-CI Note** naming the exact handler continuation options under [Disputed Native CI and Verdict Escape Hatch](../../references/review-routing-contract.md#disputed-native-ci-and-verdict-escape-hatch) (Master-directed in-Group `fix-and-review` to `switch-route` or `waive`, or `ordinals 1–3` `stop -> approve-closeout` Base replan on `task-handler`/`epic-validator`, with exact assurance trade-offs), without mutating files or self-waiving.

This workflow is report-only. Do not run tests or formatters; edit, create, move, or delete repository files except its exact caller-owned requirements input under the shared contract; remediate findings; alter the index; commit; change roadmap lifecycle; start a Task or Epic handler; invoke Epic validation; install tools; change providers; publish; or grant another review round. Reviewer-owned private runtime artifacts remain governed by Mulgae and the evidence-residency contract.
