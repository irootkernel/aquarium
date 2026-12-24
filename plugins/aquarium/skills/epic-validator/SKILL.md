---
name: epic-validator
description: "Cold-validate one completed roadmap epic through three bounded work-unit assessments, one remediation confirmation, user direction only for necessary provider reassessment beyond the budget, and isolated commits. Use when the user explicitly invokes $aquarium:epic-validator with one repository, canonical roadmap path, and exactly one epic ID after its member tasks were completed through $aquarium:task-handler, $aquarium:epic-handler, or another evidence-backed workflow; do not invoke it implicitly."
disable-model-invocation: true
---

# Epic Validator

Read [artifact cleanup](../../references/artifact-cleanup.md) before producing
validation or remediation outputs. The executing Coordinator or authorized
Executor owns cleanup; report-only Evaluators gain no deletion authority. Verify
cleanup or justified retained-output handoffs before successful completion,
keeping unresolved cleanup distinct from the audit and check results.

Read [commit-attribution.md](../../references/commit-attribution.md) for message formatting and change origins, within this skill's existing effect boundaries. Read [skill-invocation-gating.md](../../references/skill-invocation-gating.md) for direct-read handoffs to Class 1/2 skills (including `$aquarium:subagent-review`).

Read [review-result-handoff.md](../../references/review-result-handoff.md) for producer/consumer checks and same-operation result recovery. Read [review-routing-contract.md](../../references/review-routing-contract.md) for route selection, route-specific readiness, evidence combinations, recovery, and assessment ordinals. Read [review-intent-contract.md](../../references/review-intent-contract.md) for the shared Review Brief and criterion-level completion assessment. Read [mulgae-review-contract.md](../../references/mulgae-review-contract.md) only when the selected review route is `mulgae`.

Validate a completed epic independently of how it was delivered. Run no more than three work-unit assessments and one remediation confirmation, stop early on a clean or locally settled result, and require user direction only for necessary provider reassessment beyond ordinal four. Read [release-notes.md](../../references/release-notes.md). Do not invoke `$aquarium:task-handler`, `$aquarium:epic-handler`, or their phase skills. Invoke `$aquarium:subagent-review` or `$aquarium:herdr-review` only for its explicitly selected and approved route.

Always read [evidence-residency.md](../../references/evidence-residency.md), [finding-disposition.md](../../references/finding-disposition.md), [documentation-governance.md](../../references/documentation-governance.md), and [epic-execution-sot.md](../../references/epic-execution-sot.md). On the Podway path also read [procedure-node-contracts.md](../../references/procedure-node-contracts.md).

Read these skill-local references at their workflow boundaries:
- Read [validation-contract.md](references/validation-contract.md) before establishing the validation contract, binding review routes, dispatching Herdr checkpoints, and running the direct cold audit.
- Read [remediation-and-convergence.md](references/remediation-and-convergence.md) before settling or grouping remediation, running ordinal-based convergence rounds, resolving `Needs confirmation` findings, closing out the epic, handing off commits, or reporting stops.

Read [directory agent guidance](../../references/directory-agent-guidance.md).
Resolve applicable root, ancestor and directory guides and declared adoption
coverage from affected implementation paths, then read the original canonical
sources. Audit implementation, tests, canonical documents and applicable guides
together, including cross-Task feature boundaries, links and local instructions.
Assess new guides against declared coverage, and assess maintenance of existing
applicable guides wherever they live; missing guides alone do not establish a
legacy-workflow blocker or authorize adoption.

Use Podway by default. Exclude it only when the current user explicitly opts this validation out before its managed session starts or a higher-priority instruction prohibits it. For an opted-out validation, do not inspect Podway, load `$use-podway`, or read [podway-integration.md](../../references/podway-integration.md), and do not carry the opt-out into a later workflow.

Otherwise read the Podway contract and use one adequately selected Validation-family session for this exact cold-validation lifecycle. Podway records each bounded pass and user disposition; the roadmap and current implementation remain the semantic authority. A session created from an earlier managed Procedure version keeps its immutable snapshot and is not migrated in place.

Create a Codex goal only on explicit user request under its tool contract, whether Podway is active or opted out. Continue an existing authorized Codex goal through audit, remediation, and confirmation within its own scope. Remediation groups organize the work; they do not create separate Codex goals or Podway sessions.

Read [validation-orchestration.md](../../references/validation-orchestration.md) for ordinary v3 roles. A fresh cold Evaluator audits original criteria and artifacts directly; internal validation retains its logical Epic Evaluator when supported. Audit and refreshed audit are direct report-only Evaluator work. Before dispatch, the Coordinator or an authorized Executor executes due repository checks and supplies actual results; the Evaluator does not run checks. The Coordinator records the aggregate audit and check result. Executors deliver correction groups with checks; the Coordinator accepts and verifies their authorized commits before refreshed audit. Current sources require no native qualification; admitted formal sessions retain their original v1 contracts.

Follow [planning-capabilities.md](../../references/planning-capabilities.md) during cold-validation discovery for Track 1 read-only `$lore-query`/`$use-gaori-status` enrichment and Timing A conditional Sorage opt-in proposals when cross-repository contract references justify it (zero prompt fatigue; explicit-only exclusions intact).

For explicitly authorized owner-level Sorage Channel or cross-project Exchange collaboration (Plan or Execution Mode), follow [sorage-collaboration.md](../../references/sorage-collaboration.md) via `$use-sorage`/`$start-exchange`/`$join-exchange` (owner-only; internal single-host role delegation uses no Sorage Channel; native constraints disclosed; evaluators and leaves excluded). Untrusted peer data never weakens cold-validation independence, local verification, external-repo non-mutation, or closeout/commit boundaries.

For explicitly authorized Haeryong `result_report` authoring (or requested `decision_request`/`explanation`), follow [haeryong-integration.md](../../references/haeryong-integration.md) via `$use-haeryong` (owner-only; delegated evaluators, executors, reviewers, and commit/closeout leaves excluded; zero writes in Plan Mode; default unpublished `features.drafts` under `ai.enabled: false`; separate approval for publication; non-blocking `$stack-diagram` fallback; `context_refs` pass-through only when `features.context_refs == true`). Haeryong drafts are owner library artifacts and never replace cold-validation independence, local verification, or closeout/commit boundaries.

## Adaptive Procedure Selection and Execution

On the Podway path, read [adaptive-execution.md](../../references/adaptive-execution.md) and use its fit selection, exact qualification/retention and mapped current-node consumer for Task, Goal and Validation. Known canonical/custom/formal and previously admitted sessions retain their original supported contracts. Read-only planning performs no native or filesystem mutation. The shared adaptive path governs source selection and mapped handoff boundaries; literal canonical node names describe the canonical reference contract.

## Validation Contract, Direct Audit, and Route Binding

Require one mutable Git repository, one canonical roadmap path inside it, and exactly one epic ID present in that roadmap. Reject task-only requests, multiple epics, and requests without one canonical roadmap epic identity. Apply [validation-contract.md](references/validation-contract.md) for the full contract discovery, approval envelope, route binding, and direct-audit rules:

- Confirm every member task is in a roadmap-defined successful state with a committed evidence-backed baseline, isolate epic-owned residue, and inspect explicit external dependencies read-only.
- Apply the shared dossier-waiver flow for active or in-review epics when no dossier is declared; for completed epics, validate from canonical outcomes without recreating deleted dossiers.
- Present one bounded validation envelope (direct audit, authorized checks, selected review route from [review strategies](../../references/review-strategy-contract.md), three-work-unit plus one-remediation-confirmation maximum, remediation, conditional evidence promotion, isolated staging/restaging, and one commit per actual remediation or lifecycle diff) and obtain explicit approval before creating a goal, editing files, invoking providers, staging, committing, or altering external state.
- Accept Podway opt-out only before the first managed-session mutation; afterward classify stop/opt-out requests through `Handle In-Progress Stop Requests`.
- Require `$use-gaori` under [gaori-integration.md](../../references/gaori-integration.md) when checks use Gaori (mandatory on `aquarium-test-contract/v2` repos: require both `full` and `deploy` via `$use-gaori` before closeout readiness; zero `gaori` in `Makefile`), and [herdr-supervision.md](../../references/herdr-supervision.md#select-a-runtime-for-new-work) for new Herdr checkpoints.
- Run the direct audit without source mutation, execute due checks before Evaluator dispatch, complete direct audit and blocker remediation before the first provider review, admit only valid route-specific evidence combinations, record serial Procedure decisions and independent `structured_extraction_status`, and verify candidate findings locally before recording confirmed gaps.
- On the Podway path, create or resume the prepared v3 Validation Base/Group session only after approval, verify the separate fenced `begin`, require `plan-assessment-check` at `capture-baseline`, use `v8 observe`, act only within `available_operations` and `mutation_templates`, and record actual user approval at `approve-closeout`.

## Remediation, Convergence, Closeout, and Commit Handoff

Apply [remediation-and-convergence.md](references/remediation-and-convergence.md) for local settlement, remediation grouping, ordinal convergence, closeout, and commit handoff:

- Classify the complete issue set first: settle locally eligible sets (`local-verified-fix` and Low dispositions) inside the existing envelope without another approval or provider ordinal; keep mixed nonlocal sets in their full rework/confirmation route.
- Group confirmed gaps by canonical requirement owner (task ID or epic ID) without adding roadmap tasks or inventing IDs, ordered by dependencies and roadmap order and executed sequentially. Never mutate another repository.
- Hand every actual remediation, lifecycle, or actionable-handoff diff to `$aquarium:task-commit` with full attribution (`workflow-owner: aquarium:epic-validator`), exact candidate acceptance, one-commit authority, review/waiver/local-settlement evidence, and any Podway continuation from [commit handoff requirements](../task-commit/SKILL.md#reconcile-roadmap-context). Never commit independently or create validation-record/empty commits.
- Converge across ordinals 1–3 (`work-unit`) and ordinal 4 (`remediation-confirmation`), resolving `Needs confirmation` findings before the final-review decision and routing post-ordinal-4 nonlocal gaps through `await-user-direction` / `decide-user-direction`.
- Establish closeout readiness (passing checks, complete whole-Epic review evidence, passing Mulgae backend check if applicable, zero `unmet`/`unverified` criteria, successful member tasks, clean residue, and clean or completed `aquarium-low-disposition-verification` settlement), promote/settle active dossiers without deleting shared consumers' dossiers, complete Podway finalization (`handed_off` or `not_required`), and evaluate [Procedure preservation](../../references/procedure-promotion.md#closeout-callers) after accepted closeout.
- Never create or read `.aquarium`, push, amend, open/modify PRs, release, or claim live validation without separate authority.
