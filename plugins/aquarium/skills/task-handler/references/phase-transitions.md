# Task Handler: Review Ordinals, Serial Routing, and Podway v3 Transitions

Read this reference from `task-handler` when binding review checkpoints, routing post-review obligations, creating an optional task package, or progressing Podway v3 Task Base and Group nodes.

## Review Checkpoints, Ordinals, and Scope

Before each review, bind the effective route to the approved plan or explicit later checkpoint authority. Carry the prior completed ordinal, assessment kind, finding lineage and dispositions, remaining remediation and confirmation authority, and corrected target into the checkpoint.

- On the v3 path, derive the next assessment ordinal from completed delegated reviews and completed waiver assessments across all retained Groups in the same session, including earlier goal revisions.
- A completed checkpoint consumes exactly the next ordinal even when it reports findings or failing Mulgae CI; an incomplete or failed operation consumes none.
- Bind the caller-supplied ordinal-continuity check to the current goal revision, the prior and current ordinals, assessment kind, selected review mode, and its authority, and admit an ordinal only when the check passes.
- Native recovery inside one operation uses `resume-current` and reuses the pending ordinal. A fresh assessment after an exact `complete` or `waived` operation uses `continue-current`, keeps the same route, preserves lineage and authority, and consumes the next ordinal. Switching after completion also uses the next ordinal; switching after an incomplete operation retains the pending ordinal.
- Use Podway verbose exact references when active or an exact recoverable chain after opt-out; never use `latest`, objective inference, or an uncertain candidate. Existing sessions retain their declared Procedure version and evidence meaning.

### Staged Herdr Target Preparation

Before each staged Herdr checkpoint, stage and reconcile the complete authorized Task candidate, including new files and current documentation, under the shared [target-preparation contract](../../../references/review-routing-contract.md#preserve-route-specific-targets-and-guarantees). Preserve unrelated index entries and stop if they prevent safe isolation. Delegate only after preparation; the reviewer cannot stage. Retain the adapter-bound evidence and immediate owned-resource disposition returned by `task-review`.

### Ordinals 1–3: Work-Unit Scope and Serial Obligation Routing

Assessment ordinals one through three use work-unit scope with authorized remediation. Give the reviewer:

- the exact Task objective, criteria, and authorities,
- base revision,
- staged index tree and path inventory, with native source identity recorded separately,
- ordered work commits when they exist,
- included paths and artifacts,
- excluded state, and
- verification evidence.

Stop immediately on approval. Reuse the same brief for preflight and execution, then aggregate all accepted route evidence conservatively. Record native implementation and documentation finding counts as descriptive source facts, and record finding counts as consistent only when the unresolved total equals the Medium-or-higher plus Low buckets. Separately derive phase-owned obligation totals from backend-check remediation, valid findings, and unmet completion criteria; only those totals may select an owner.

Route serially through:

1. operation admission,
2. finding confirmation,
3. backend check,
4. the retained Evaluator assessment,
5. completion,
6. finding classification,
7. explicit rework authority, then
8. implementation, verification, and documentation ownership.

Unverified Evaluator completion returns to its authorized evidence owner; it never starts another provider operation automatically. A failed Mulgae backend check enters the authority gate; unmet completion or Medium-or-higher findings first take local-correction classification, and nonlocal obligations enter that gate and then the first nonzero owner in that fixed phase order. `not-provided` is admissible only for Herdr, Subagent Review, and waiver after workflow verification has independently passed.

Each serial decision owns one evidence axis. Do not move CI, completion, finding, or authority predicates into another gate to fit a guard limit. When an admitted gap reaches the end of the owner chain with every obligation count zero, return to review as inconsistent evidence instead of approving it. Fix valid findings and rerun invalidated checks. Eligible local corrections compose with the source review; other corrections receive the next authorized provider assessment.

Handle Low findings as one frozen set identified by original route evidence, exact target, and source finding IDs. Verify scope, disposition, current checks, and the exact delta at `local-settle`. Use independent `assess-local-settle` and `decide-local-settle` before moving forward. Preserve the review's original coverage and remaining authority.

### Ordinal 4 and Later: Remediation-Confirmation Scope

Assessment ordinal four uses remediation-confirmation scope. Restrict its brief and reviewer request to the frozen findings, correction delta, invalidated criteria, directly affected callers, contracts and tests, and correction-caused regressions. Carry unaffected criterion assessments only when current evidence proves they remain valid. Every user-authorized later assessment uses the same kind and mode. Handle eligible local corrections and Low findings locally.

When a failed Mulgae backend check or a nonlocal correction establishes necessary provider rework, stop at a fresh `decide-user-direction` attempt without selecting an outcome. The user's `fix-and-review` decision authorizes only the resulting bounded correction and one next-ordinal remediation confirmation. If it still establishes rework, the new attempt must stop for a new user decision.

A material objective, requirement, or changed-surface expansion requires an explicitly approved new goal revision. Reconcile the retained review history and carry forward the next ordinal on an approved revision. A reset breaks continuity and causes subsequent Group activation to be refused.

## Optional Task Package Creation

After the final review completes, create and stage a task package only when the plan or separate approval names its consumer and purpose. Verify live native evidence, schema-specific native target binding, and copied projection before presenting the final diff; otherwise pass an explicit absence to closeout. Leaf phases never create a package implicitly.

Distinguish a leaf phase summary, Podway recovery evidence, and a durable repository handoff. Only the last belongs in project documentation. Reject audit logs, completion summaries, evidence collections, routine validation records, and ignored runtime references.

## Podway v3 Base and Group Transitions

When Podway is active, verify Gen2 observation v8 for the exact work identity, Base and selected Group, scoped attempt, and goal revision before dispatch. Use current `--if-cursor` fences or scoped batch context for progression. Check the actual Executor result and the independent Evaluator's applicable verdict.

In the Task Group:

- preserve the approved correction set, authority, findings, remaining review budget, and exact trace;
- rerun affected verification and assessment under the live mapped operation;
- if local settlement finds a new blocker, use the independent settlement assessment and separate Coordinator scope and authority check, preserving the prior review's target and ordinal;
- for `refine`, treat small, self-evident diffs lacking duplication or unnecessary indirection as refinement-inapplicable and record a concise native skip reason directly (bypassing the phase, including bundled `$deslop`, per [Task orchestration](../../../references/task-orchestration.md));
- use the [replan and rework gates](../../../references/adaptive-execution.md#design-regression) and repeat the passing Anchor plan check on replan; and
- carry 3+1 review usage across Groups.

After `group return`, use Base `task-proof-decision`. Only an actually completed Group with verified completion evidence can prove achievement. Record stopped work as nonachievement. At `approve-closeout`, record `changes-requested` only for actual authorized change, then follow the Base replan path. Silence, ambiguity, or a decision to keep the Task in review leaves the Decision open.

After `$aquarium:task-close` returns a verified commit or approved no-commit result, settle Base `closeout` and verify [session finalization](../../../references/podway-integration.md#finalize-before-reporting-completion). Apply `handed_off` only from verified authoritative evidence. Preserve an approved uncommitted result. A completed session without a supported disposition remains undisposed. Goal revision requires actual new scope or goal authority and returns to the Base Anchor after activation.
