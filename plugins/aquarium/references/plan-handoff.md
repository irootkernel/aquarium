# Plan Handoff

Read this reference when `task-handler`, `epic-handler` or `epic-squad` selects `plan-handoff` or resumes a session with a plan handoff. For planning before approval, use the section for [Epic Handler](#native-epic-handler-planning) or [Epic Squad](#epic-squad-planning).

## Select the Mode Explicitly

The handlers support four entry modes:

- `execute` is the default and continues with the approving agent without persisting the complete plan.
- `plan-only` returns the plan without creating a file, goal, or Podway session or changing repository or external state. The scoped native EE request below is available only to `epic-handler` with actual permission.
- `plan-handoff` prepares an approved plan for another agent, then stops before implementation.
- `resume` continues the exact matching handler session.

Treat an unqualified request to "plan only" as `plan-only`. Select `plan-handoff` only when the user explicitly says that another AI or agent will continue, asks to prepare a handoff, or supplies `mode=plan-handoff`. Select `resume` for an explicit continuation request. If an explicit mode conflicts with the user's prose, stop and resolve the conflict before mutation.

`plan-handoff` requires the default Podway path. An explicit Podway opt-out selects `plan-only` instead or requires the user to choose another continuation mechanism; never create a detached Aquarium handoff file without its owning Podway session.

## Native Epic Handler planning

This clause applies before approval of the `epic-handler` execution envelope. Disclose the current host's native, read-only Epic Evaluator (EE) request and the sources it would send. At P02, require actual user and host permission for that request in the current mode. Record the original EE operation and its public handle as soon as the host reports it. Follow the host's prompts and restrictions. Missing permission or prerequisites go through P02D to PCONTINUE. Preserve the request, scope, owner of any cleanup, remaining authority and exact continuation. Keep an unsettled request with its original operation until the host provides a definitive result. A timeout, idle state or missing readback grants no dispatch or retry. Keep the caller's current mode and provider.

At P04, bind the report-only ordinary v3 assignment to the exact plan, original criteria, permitted reads and selected mode. Include the native graph and source pins on the Podway path. On opt-out, use the canonical planning inputs for the non-Podway path. Leave delivery-session and attempt fields inapplicable in either case.

Require the scoped assessment in both the issued assignment instructions and the structured dispatch. The EE's original report must include `checkpoint_assessment` with phase `epic-plan`, its `state` and `basis`, and every due criterion in `checkpoint_assessment.criteria` under its original criterion and part IDs. When the checkpoint resolves an `unmet` or `unverified` part, require a readable `reason` or `applicability` on that part in the original `criteria` (on the criterion row if it has no parts). Preserve the original global negatives and `verdict` alongside the scoped `checkpoint_result`. See the [shared per-part assessment rule](epic-squad-execution.md#verify-a-current-composition).

The EE returns its complete attributed original report with findings on missing or duplicated work, role and routing issues, and remaining evidence gaps. CO records P04D from `EE.global` without another dispatch. Review advice leaves authorship with CO and the detailed Task plans with TO. An EE who authors the guiding plan or implementation loses independence for the affected judgment. Use independent coverage under the actual remaining authority. Through handoff, keep the same logical EE and retain the original operation, actual public handle and settled report together.

Permission covers the disclosed EE request and its host effect. It excludes repository writes, tests, builds, linters, goals, delivery sessions, nested dispatch, technical review transport and Channel activity. `task-handler`, `epic-squad` and other owners retain their existing permissions. If the caller stays in `plan-only`, return the plan and any exact continuation and stop there.

## Epic Squad planning

Squad `mode=plan-only` permits reads and static inspection. It creates no files,
goals, delivery sessions or provider requests. Host Plan Mode governs tool
permissions independently of the workflow mode. In other Squad modes, use
early EE, Herdr or Channel only when the user's grant and actual host permission
cover the call. Follow an actual refusal to its blocked continuation. A
supported CLI fallback is for unavailable MCP capability on the same permitted
Installation and actor.

At P01, pin the original requirements and starting state. At PS_PROFILE and
PS_ROLE_ROUTE, preserve the requested profile, observed configuration and
original handles. An omitted EE profile uses native P02 without a Channel.
An incomplete explicit profile, configuration conflict or unavailable required
provider leaves an exact PCONTINUE. The selected Herdr route goes through
PS_CHANNEL and PS_CHANNEL_READY for the first due Herdr role. Reuse the
invocation Channel and bind the actual judge participant. Follow the
[Herdr initialization contract](epic-squad-native.md#execute-resolved-roles)
at PS_HERDR_EE. Record a refused Channel as
`PS_CHANNEL_READY(blocked) -> PCONTINUE`, with the original operation, UUID
when available, and pending state. P02D checks actual readiness for both routes.
A host permission or prerequisite gap leads to PCONTINUE.

At P03, read the exact Goal and Validation [installed package projections](adaptive-procedures.md#inspect-a-selected-graph).
A missing or mismatched required graph holds P04 and P06 at PCONTINUE.
An observed session conflict can accompany a verified graph. Carry it to P08.
Before P06, use `adaptive_admission.squad_planning_basis` to require both
compatible structural results against the exact graph, source, binding,
native tuple and selected review route. A matching graph can still carry a
failed or missing structural result. Keep the relevant diagnostic and withhold
the approval brief. For an explicit Podway opt-out, use the original planning
sources and the existing POPT path.

At P04, reserve the disclosed assignment from the original Coordinator to
the actual `EE.{epic}.continuous` handle. Verify output-only startup readiness
and input availability before the follow-up. Preserve the original reservation
on another coordinator's request, a child follow-up, a duplicate or an
uncertain submission. Idle, timeout or startup output alone supplies no P04
result. Bind the exact plan, original criterion and part IDs, source and graph
pins, and permitted reads into the report-only v3 dispatch. Set
`procedure: null` and leave the attempt inapplicable. Use the
[epic-plan report requirements above](#native-epic-handler-planning) for both
structured dispatch and instructions, including a readable `reason` or
`applicability` on every original negative part resolved by the scoped result.
Preserve the original verdict and global negatives.

For Herdr, correlate the full upstream report with its original sender,
assignment, operation, exact plan and sequence using `inspect-upstream`.
Pass its intake evidence to `plan ack` on the exact final-result decision.
Require `observe` to confirm `acknowledged` from the original response or
same-Channel readback. An uncertain ack keeps the original request, sequence,
and reservation. An open Channel permits new delivery. A closed Channel can
settle its existing backlog. A missing Channel or pending body holds intake.
Before P04D, require complete intake, the confirmed ack when due, original
execution and descendant settlement, and input readiness.

CO records P04D from the original `EE.global` option and reason without
dispatching. `complete` advances to P05. `design-invalid` returns to P03 and
requires judgment on the changed plan. `blocked-or-authority-withheld` goes to
PSTOP. P05 preserves original findings and applicable judgments. P06 binds
the actual user decision to the reviewed bytes, structural proofs, original
report, mode, roles and distinct effect grants.

At P07, verify current original-source fit, the exact contributor mapping and
a new structural result for the approved source, binding and route before
retention. The original approved user direction carries both inspected
`planning_basis` entries, `goal` and `validation`, and the reviewed plan's
`plan_sha256` and `plan_bytes`. Use the exact inline UTF-8 plan or a local plan
reference with `path`, `sha256` and `bytes`. Retention reads the plan bytes and
checks both package identities and the approved review route before publication.
Refresh affected judgment and return to P06 on changed semantics.
At P08 preserve the actual worktree, approved Git state and session fences.
PBEGIN_TASK uses the [exact start and begin handoff](#verify-the-epic-execution-handoff).
On mixed paths carry the EE's original operation, handle and report along
with `checkpoint.native.squad_channel` and the separate
`checkpoint.native.squad_channel_pending`. A pending P04 ack keeps the
handoff unresolved and carries the original sequence into its continuation.
Carry the original `session.start` in `pending_operations` and retain its
`squad_start` approval and subject pins and idempotency key. A successor also
carries the pinned predecessor and terminal disposition request. Recover the
pending first or successor plain start before checking for a missing session or a mismatching resume ID. A pending Channel operation holds start
recovery without an outcome lookup. Match the original request, native receipt
and fresh prepared revision-zero observation. For a successor, also match the
disposed predecessor, terminal Git evidence, session/revision fences and
archival. A match removes only the recovered start request and makes a separate
begin due. Both Channel fields and the predecessor's original evidence carry
forward through success or hold.

### Verify the Epic execution handoff

Record actual approval against the exact reviewed plan bytes (path when applicable, size and SHA-256), the original EE report and dispositions, selected mode, source and binding, roles and distinct effect grants. A change in verified source semantics returns to actual approval with the due affected judgment. Before a fresh start, check the approved Git base and required cleanliness, current source, workspace/session fences and predecessor disposition. On matching resume, verify native identity, the approved plan, original grants and staged, unstaged and untracked state against the accepted work record. Preserve authorized residue and stop before work on unexplained drift.

Keep plain start and begin as separate operations. Before start, preserve the approval, exact request/key and original native EE operation. For an uncertain start, look up the original key and verify the request digest, workspace scope and exact Procedure tuple. Compare the receipt to a fresh native observation before continuing. A lookup miss or foreign receipt leaves start unresolved. Replay requires evidence that the original request was unaccepted, unchanged fences and the native same-request rule. A successful start establishes a specific prepared revision-zero session with no active attempt and, where applicable, archives the disposed predecessor. Retain its exact request, receipt and observed identity. Use the wrapped successor on a verified first submission. After a replay, conflict or uncertain submission, obtain fresh native observation.

For the separate fenced begin, use the actual current prepared session and remaining authority. A refused, stale or uncertain begin keeps the original start receipt, prepared-session identity and EE operation. Do not start again. Hold attachment, first dispatch and Writer work until begin is settled. On uncertainty, look up the original key. Match the successful outcome's request digest, scope and `session.begin` result to the retained request, including its workspace, session, revision fences and response mode. Re-observe separately and verify the returned running session, goal revision and attempt against current state before proceeding. Keep the outcome unresolved if lookup is missing or belongs to another request. For a proven unaccepted request on a still-matching prepared session, follow the current begin template and applicable approval. Identical replay requires the native same-request rule and unchanged fences.

Before first dispatch, verify the running session, goal revision, active attempt and current node from the actual begin successor or matching resume. For a requested Markdown `plan-handoff`, first establish a supported attachment item and first-work evidence path. If the selected source lacks that topology, stop before mutation and report the missing endpoint or connection. Keep the existing managed and already admitted mapped endpoints at their own source identities.

For packaged Handler execution, retain and re-read the exact approved
definition before plain start. After a verified matching begin, associate the
original settled early EE operation with the first running session. Preserve
the actual native provider and public handle and the original read-only report.
Use a qualified, disposed successor with the same approved Epic envelope to
carry that association. See [packaged Handler entry](adaptive-execution.md#packaged-handler-entry-and-succession).

## Prepare the Handoff After Approval

Do not create the handoff file, a Codex goal, or a Podway session before the user explicitly approves the decision-complete plan and the disclosed handoff operations. If the host remains in Plan mode, return an exact continuation request for the same handler, repository, roadmap identity, and `mode=plan-handoff`; perform no handoff mutation in that turn.

After approval in an execution-capable turn:

1. Re-read the approved plan, repository instructions, roadmap identity, Git state, Podway readiness, and any recoverable approval. Stop if the plan or authority cannot be reconstructed exactly.
2. Start or resume the matching prepared Procedure through the normal shared Podway contract. Use a verified first-submission successor observation or re-observe it, then use the current fenced `session.begin` template to create the goal, ordered criteria, attempt, and actor.
3. Derive the only plan path as `.podway/runtime/handoffs/<initial-session-id>/plan.md`, where `<initial-session-id>` is the UUID returned for the first handoff session. Never accept a caller-supplied file name or derive the path from task prose.
4. Require `.podway/runtime` and every existing path component to be real directories without symlinks. Create the session directory with private directory permissions and the file with private file permissions. Write the exact approved Markdown plan atomically, with no transcript, source dump, credentials, raw logs, provider payloads, or added narrative. Reject content larger than 65,536 UTF-8 bytes.
5. Never overwrite different bytes. An existing regular file at the exact path is idempotent only when its complete SHA-256 and byte size match the approved plan; otherwise stop with the conflicting path and digests.
6. Attach the file to the current Procedure's `plan-handoff-artifact` item as a worktree-relative local artifact with media type `text/markdown`. Re-observe, read the recorded metadata, and require path, SHA-256, and byte size to match the file before moving or stopping.

For an admitted adaptive Task, Goal or internal Validation, follow the approved attachment endpoint and first-work mappings in [adaptive execution](adaptive-execution.md#mapped-handoff-and-recovery). Verify the selected exact artifact at that boundary and stop before dispatching work. The following literal placements describe canonical and admitted legacy sessions.

For `task-handler`, attach the artifact while `record-plan` is current, then complete that action. At `prepare-implementation`, read the selected plan and artifact metadata, verify the complete file digest and byte size, and record the approved first-entry basis. Advance to `implement`, verify its selected artifact metadata and running node, and stop before loading `$aquarium:task-implement`. For `epic-handler`, attach the plan at the active `complete-work` node and leave its required work evidence unrecorded. Every later member-task, validation, remediation, and closeout session in that epic execution must attach and verify the same initial plan path and digest before work so the current session remains independently resumable.

The legacy `squad-goal.yaml` template attaches at `baseline` and stops before
its mapped first planning work. The legacy `squad-validation.yaml` template
attaches at its baseline before audit work. A retained or adapted definition
supports `plan-handoff` when its approved binding exposes both the attachment
item and the first-work evidence selector. Verify both before start or file
creation. The unchanged registered `epic-squad-*.yaml` packages use PBEGIN_TASK
with their own source, plan and original EE pins. These packages have no Markdown
attachment endpoint. With an explicit Podway opt-out, use `plan-only` or agree on
another continuation mechanism. Across successors, preserve the Squad owner,
supplied and omitted profiles, original plan identity and remaining grants.

The handoff file is temporary Aquarium execution context, not roadmap authority, project documentation, Podway evidence bytes, a Git artifact, or proof that any work is complete. Keep it untracked and never stage or commit it.

## Report the Handoff

A successful `plan-handoff` response must report:

- canonical repository root, roadmap path, and task or epic ID;
- owning handler;
- Podway session ID, Procedure ID and digest, lifecycle, attempt, session revision, goal revision, and current node;
- the worktree-relative plan path, SHA-256, and byte size;
- baseline HEAD and task-owned staged, unstaged, and untracked state;
- the exact next request using the same handler, canonical identity, `mode=resume`, and `session=<uuid>`.

The session ID is mandatory output even though the generated file path is discoverable from recorded evidence. Do not require the user to repeat the plan file name.

## Resume Safely

When `session=<uuid>` is supplied, require the observed current session to match it exactly. When it is omitted, resume only when the current worktree has exactly one running session whose immutable Procedure, owning handler, canonical roadmap path, and task or epic identity all match the request. Otherwise stop and require the exact session ID.

Re-observe before work and verify the session, attempt, goal revision, current node, plan artifact metadata, complete local file digest and size, roadmap authority, applicable instructions, and Git state. Read the approved plan from the recorded artifact path rather than asking the user to repeat it. A missing file, changed bytes, mismatched session, stale goal, unexplained source drift, or invalidated requirement leaves the session running and stops before implementation; never regenerate, overwrite, or silently revise the plan.

A matching handoff session resumes through its owning handler without suspend, cancel, reset, replacement, or a new Podway session. Ordinary matching sessions without `plan-handoff-artifact` continue under the existing resume contract.

Keep the plan file while the task or epic may still resume. After successful final closeout and all required Podway completion, disposition, roadmap, commit, and residue checks have succeeded, remove only that exact handoff file and its empty session directory as a disclosed temporary-artifact cleanup. A pause, unresolved failure, cancellation that preserves history, or incomplete terminal handoff retains the file. Never sweep sibling handoff directories or infer cleanup authority from age.
