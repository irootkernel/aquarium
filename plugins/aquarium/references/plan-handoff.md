# Plan Handoff

Read this reference when `task-handler`, `epic-handler` or `epic-squad` selects `plan-handoff` or resumes a session with a plan handoff. For planning before approval, use the section for [Epic Handler](#native-epic-handler-planning) or [Epic Squad](#epic-squad-planning).

## Select the Mode Explicitly

The handlers support four entry modes:

- `execute` is the default and continues with the approving agent without persisting the complete plan.
- `plan-only` returns the plan (including any Track 1 read-only enrichment and Track 2 conditional recommendations under [planning-capabilities.md](planning-capabilities.md)) without creating a file, goal, or Podway session or changing repository, Sorage, `swarm`, Herdr, or external state. The scoped native EE request below is available only to `epic-handler` with actual permission.
- `plan-handoff` asks to deliver an approved plan through a supported Markdown attachment and stop before implementation (emitting any Track 2 recommendations with zero Sorage, `swarm`, Herdr, or gated-skill mutations). Shipped v3 defaults hold before start.
- `resume` continues the exact matching handler session.

Treat an unqualified request to "plan only" as `plan-only`. Select `plan-handoff` only when the user explicitly says that another AI or agent will continue, asks to prepare a handoff, or supplies `mode=plan-handoff`. Select `resume` for an explicit continuation request. If an explicit mode conflicts with the user's prose, stop and resolve the conflict before mutation.

Markdown `plan-handoff` requires the approved qualified attachment item and
first-work evidence endpoint, plus an execution consumer that implements both.
The shipped v3 Task, Epic Handler Goal/Validation and Epic Squad Goal/Validation
pairs lack both endpoints. Hold before a session starts, any file is created
or work is dispatched. Report the missing endpoints and preserve the approved
plan. An explicitly requested `plan-only` path or agreed handoff mechanism can
continue independently. Approval alone must not switch the requested mode.

## Native Epic Handler planning

This clause applies before approval of the `epic-handler` execution envelope. In `execute` mode outside host Plan Mode, if `P01` discovers a threshold-meeting ordinary feature Epic with no declared dossier and settled canonical truth, CO first obtains Master's one concise `P01` pre-planning confirmation (bounded Design execution envelope) and runs one-time `P01 -> DOSSIER_PREP -> P01/P02/P02D -> P03` under [epic-execution-sot.md](epic-execution-sot.md#execute-mode-in-flow-auto-dossier) (unchanged `aquarium-design-v3` omitting `target.design.caller`, optional `XREFS` `--context-ref`, pre-write independent Design Evaluator review, Master pre-write exact-diff approval + separate `$aquarium:task-commit`, and caller-owned `handed_off` + immediate `archive` per [podway-integration.md](podway-integration.md#in-flow-auto-dossier-lifecycle) — or `P01` re-entry on verified `completed` + `handed_off` when retaining for `T01` `start` auto-archive under `P06`, or native `P01.5` under explicit Podway opt-out with zero `.podway/` reads/writes) before binding early `EE` at `P02` and drafting the `P03` plan for separate `P06` approval. On semantic gap or pre-write decline at `approve-diff`, fail closed without writing or committing, release any opened `aquarium-design-v3` session via caller-owned `not_required` + immediate `archive`, and route to full Design escalation or composite-SOT waiver fallback (if files were already applied and commit authority is later withheld or applied content is rejected, preserve applied files and session state and hold waiver fallback until Master resolves disposition). In `plan-only`, `plan-handoff`, or host Plan Mode, report a missing threshold-meeting dossier as a read-only discovery gap with zero Podway or repository mutations.

Disclose the current host's native, read-only Epic Evaluator (EE) request and the sources it would send. At P02, require actual user and host permission for that request in the current mode. Record the original EE operation and its public handle as soon as the host reports it. Follow the host's prompts and restrictions. Missing permission or prerequisites go through P02D to PCONTINUE. Preserve the request, scope, owner of any cleanup, remaining authority and exact continuation. Keep an unsettled request with its original operation until the host provides a definitive result. A timeout, idle state or missing readback grants no dispatch or retry. Keep the caller's current mode and provider.

At P04, bind the report-only ordinary v3 assignment to the exact plan, original criteria, permitted reads and selected mode. Include the native graph and source pins on the Podway path. On opt-out, use the canonical planning inputs for the non-Podway path. Leave delivery-session and attempt fields inapplicable in either case. During `P01`/`P03`/`P06` planning, apply [planning-capabilities.md](planning-capabilities.md) for Track 1 read-only `$lore-query`/`$use-gaori-status` auto-enrichment and Timing B conditional opt-in proposals (including AGY-only selective `swarm` live-catalog pinning and clean-parent `workspace: "share"` only when the parent checkout is clean at proposal time and verified clean with a recorded base SHA before dispatch, plus Sorage opt-in only when cross-repo signals justify it).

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

At P01, pin the original requirements, dossier threshold, and starting state. In `execute` mode outside host Plan Mode, if an ordinary feature Epic meets the dossier creation threshold with no declared dossier and settled canonical truth, CO obtains Master's one concise `P01` pre-planning confirmation (bounded Design execution envelope) and runs one-time `P01 -> DOSSIER_PREP -> P01/P02/P02D -> P03` under [epic-execution-sot.md](epic-execution-sot.md#execute-mode-in-flow-auto-dossier) (unchanged `aquarium-design-v3` omitting `target.design.caller`, optional `XREFS` `--context-ref`, pre-write independent Design Evaluator review, Master pre-write exact-diff approval + separate `$aquarium:task-commit`, and caller-owned `handed_off` + immediate `archive` per [podway-integration.md](podway-integration.md#in-flow-auto-dossier-lifecycle) — or `P01` re-entry on verified `completed` + `handed_off` when retaining for `T01` `start` auto-archive under `P06`, or native `P01.5` under explicit Podway opt-out with zero `.podway/` reads/writes) before re-entering `P01` with the committed dossier bound as SOT and proceeding through `PS_PROFILE`/`PS_ROLE_ROUTE`/`PS_CHANNEL`/`P02`/`P02D` -> `P03` for separate `P06` approval (preserving supplied profiles and omitted roles across re-entry). On semantic gap or pre-write decline at `approve-diff`, fail closed without writing or committing, release any opened `aquarium-design-v3` session via caller-owned `not_required` + immediate `archive`, and route to full Design escalation (`target.design.caller`) or composite-SOT waiver fallback (if files were already applied and commit authority is later withheld or applied content is rejected, preserve applied files and session state and hold waiver fallback until Master resolves disposition). In `plan-only`, `plan-handoff`, or host Plan Mode, report a missing threshold-meeting dossier as a read-only discovery gap with zero Podway, Channel, or repository mutations. At PS_PROFILE and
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

At P03, read the exact Goal and Validation
[installed package projections](adaptive-procedures.md#inspect-a-selected-graph).
Use each registered `epic-squad-*-v3.yaml` Base locator, `inspect --graph`
and `--entrypoint epic-squad`. The package form supplies no `--review-route`
or explicit member paths. Require `qualified-graph` and a compatible static
result for both. The projection observes no session. Obtain actual worktree,
selected route and session readiness independently at P07/P08.

Before P06 pin `planning_basis.goal` and `planning_basis.validation` from
their exact v3 packages. Each entry includes `family`, `source_sha256`,
`group_source_sha256`, the SHA-256 of canonical binding JSON in
`binding_sha256`, `bundle_id`, the two native binding records under `native`
(`base` and `group`), and `review_route` from the approved assignment.
Bind the user's actual approval to the plan bytes and digest.
`scoped_squad_planning_approval()` checks that authority for the v3 runtime.
A missing or mismatched graph holds P04/P06 at PCONTINUE. Explicit opt-out
uses ordinary planning without the package inspection. During Squad `P01`/`P03`/`P06`
planning, apply [planning-capabilities.md](planning-capabilities.md) for Track 1
read-only `$lore-query`/`$use-gaori-status` enrichment and Timing B conditional
opt-in proposals (AGY-only profile-omitted same-model `swarm` and clean-parent
`workspace: "share"`, optional read-only `herdr-zcode` `SO` for heavy
multi-file/log mixed Squads, and Sorage opt-in when cross-repo signals justify
it, with zero prompt fatigue on routine work).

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
reference with `path`, `sha256` and `bytes`. P07 retention verifies the selected
Base and Group pair against its qualified binding and route. At scoped start,
re-read the approved plan bytes and check both packaged pairs and the approved
route against the original P06 direction. Refresh affected judgment and return
to P06 on changed semantics.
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

For ordinary v3 execution, keep plain start and begin separate. Retain the
approval, exact pair and request/key, and original native EE operation.
Validate the prepared revision-zero result and current readback before begin.
After a mismatch or uncertain result, recover by original-key lookup and
fresh observation. Verify exact request digest, scope and session. A miss
holds `outcome-unknown`. The v3 wrapper refuses `--replay`.

Use the current prepared cursor and remaining authority for the separate
fenced begin. Preserve the original start receipt and EE operation on
refusal or uncertainty. Verify the exact running session, goal revision and
attempt before first dispatch. Use lookup and fresh observation to settle an
uncertain request instead of issuing a new start or repeating the effect.

Before first dispatch, verify the running session, goal revision, current
scope and active attempt. For Markdown handoff require both endpoints before
start or file creation, as specified under [Select the Mode Explicitly](#select-the-mode-explicitly).

For packaged Handler execution, retain and re-read the exact approved
definition before plain start. After a verified matching begin, associate the
original settled early EE operation with the first running session. Preserve
the actual native provider and public handle and the original read-only report.
Use a qualified, disposed successor with the same approved Epic envelope to
carry that association. See [packaged Handler entry](adaptive-execution.md#packaged-handler-entry-and-succession).

## Prepare the Handoff After Approval

The procedure below applies only to compatible original releases supporting
both Markdown handoff endpoints. The active v3 context does not invoke the
legacy handoff helper.

Do not create the handoff file, a Codex goal, or a Podway session before the user explicitly approves the decision-complete plan and the disclosed handoff operations. If the host remains in Plan mode, return an exact continuation request for the same handler, repository, roadmap identity, and `mode=plan-handoff`; perform no handoff mutation in that turn.

After approval in an execution-capable turn:

1. Re-read the approved plan, repository instructions, roadmap identity, Git state, Podway readiness, and any recoverable approval. Stop if the plan or authority cannot be reconstructed exactly.
2. Start or resume the matching prepared Procedure through the normal shared Podway contract. Use a verified first-submission successor observation or re-observe it, then use the current fenced `session.begin` template to create the goal, ordered criteria, attempt, and actor.
3. Derive the only plan path as `.podway/runtime/handoffs/<initial-session-id>/plan.md`, where `<initial-session-id>` is the UUID returned for the first handoff session. Never accept a caller-supplied file name or derive the path from task prose.
4. Require `.podway/runtime` and every existing path component to be real directories without symlinks. Create the session directory with private directory permissions and the file with private file permissions. Write the exact approved Markdown plan atomically, with no transcript, source dump, credentials, raw logs, provider payloads, or added narrative. Reject content larger than 65,536 UTF-8 bytes.
5. Never overwrite different bytes. An existing regular file at the exact path is idempotent only when its complete SHA-256 and byte size match the approved plan; otherwise stop with the conflicting path and digests.
6. On a compatible original release, attach the file to the qualified original `plan-handoff-artifact` endpoint as a worktree-relative local artifact with media type `text/markdown`. Re-observe, read the recorded metadata, and require path, SHA-256, and byte size to match the file before moving or stopping.

In a compatible original release, use only the approved attachment and
first-work mappings for the exact retained definition. Verify the artifact
metadata and complete bytes there and stop before any dispatch. Carry the
original plan identity and first-work proof only through supported successors.

The handoff file is temporary Aquarium execution context, not roadmap authority, project documentation, Podway evidence bytes, a Git artifact, or proof that any work is complete. Keep it untracked and never stage or commit it.

## Report the Handoff

For a compatible original-release Markdown handoff, report the following.

- canonical repository root, roadmap path, and task or epic ID;
- owning handler;
- Podway session ID, Procedure ID and digest, lifecycle, attempt, session revision, goal revision, and current node;
- the worktree-relative plan path, SHA-256, and byte size;
- baseline HEAD and task-owned staged, unstaged, and untracked state;
- the exact next request using the same handler, canonical identity, `mode=resume`, and `session=<uuid>`.

The session ID is mandatory output even though the generated file path is discoverable from recorded evidence. Do not require the user to repeat the plan file name.

## Resume Safely

When `session=<uuid>` is supplied, require the observed current session to match it exactly. When it is omitted, resume only when the current worktree has exactly one running session whose immutable Procedure, owning handler, canonical roadmap path, and task or epic identity all match the request. Otherwise stop and require the exact session ID.

For a compatible original-release Markdown handoff, verify the current
session, attempt, goal revision, selected plan metadata and exact file bytes
before work. Re-read the approved plan from its original path. A changed or
missing file, mismatch, unexplained source drift or invalidated requirement
holds before implementation. Preserve the retained file and session.

A matching handoff session resumes through its owning handler without suspend, cancel, reset, replacement, or a new Podway session. Ordinary matching sessions continue using the current qualified resume contract.

Keep the plan file while the task or epic may still resume. After successful final closeout and all required Podway completion, disposition, roadmap, commit, and residue checks have succeeded, remove only that exact handoff file and its empty session directory as a disclosed temporary-artifact cleanup. A pause, unresolved failure, cancellation that preserves history, or incomplete terminal handoff retains the file. Never sweep sibling handoff directories or infer cleanup authority from age.
