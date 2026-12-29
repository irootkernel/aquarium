# Installed Squad Channel verification

Use the sealed official Podway v0.2.20 candidate with both paired skill trees.
A v0.2.17 baseline requires its exact sealed previous input and original writer.
Use fresh Store 18 candidate fixtures and preserve released Store 15 originals.
The actual installed results come from the separately authorized VM Job.

`EPIC-051` (`TASK-245`) records the historical Sorage `v0.1.6` non-regression
observations (`authorization_reference`: `epic-051-task245-explicit-vm-test-authority`;
prior `EPIC-044` `v0.1.4` observations also remain historical); `TASK-349`
requires re-running `squad-channel` against official Sorage `v0.2.0` and all
five `v0.2.0` skills before `v0.1.25` release (`unverified`). Select
`make test-vm-host SUITE=squad-channel MODE=manual` under the explicit VM-test
authority and the [host runbook](../../../../docs/ops/haepari-vm-verification.md).
Use one registered `utm-macos` Job, the shared `HAEPARI_HOME`, private guest
context, and an empty physical mode-0700 run directory. Supply the clean
committed `AQUARIUM_VM_CANDIDATE_SHA` (`SOURCE=committed`, default and required
for `docs/ops/release-policy.md` release-prerequisite runs; `SOURCE=worktree`
is permitted only for pre-commit development iteration),
`AQUARIUM_VM_BASELINE_PROFILE` and the
sealed official v0.2.20 `AQUARIUM_VM_PODWAY_RELEASE`. A v0.2.17 baseline also
requires its sealed `AQUARIUM_VM_PODWAY_PREVIOUS_RELEASE`.

## Capture in the held Job

The `prepare` phase reads the committed case manifest, seeds the released
fixture and binds receipts to the Job, candidate, fixture and profile digests.
Use the held Job's private parent context for the other guest phases. In the
released fixture, observe the actual retained session, binding, role profile,
result path and opt-out. Save their original evidence under
`results/squad-channel/originals/`, with the `released-retained-and-opt-out`
check in `originals/released-baseline.json`. Run `--phase released-baseline`
before installing. This phase rechecks the released Aquarium registration and
skill tree and the original Podway executable and paired skill.

After the authorized guest installation, run `--phase candidate`. This
checks the sealed Aquarium candidate, official generation-2 Podway and the
complete paired skill. Through shared `sorage_adoption.observe_installation()`,
it checks the installed Sorage `v0.2.0` binary before executing it, pins all
five complete Sorage `v0.2.0` skill trees (`use-sorage`, `start-exchange`,
`join-exchange`, `supervise-channel`, and `report-channel`, excluding orphan
`skills/exchange-loop.md`), and observes
`herdr-core` (`hc` / `herdr-core --version`, no Core version floor). Exercise
real `herdr-core` control in the mixed cases. Use the
separate `gen2` fixture for fresh sessions and keep the released fixture history.

| Case | Observe in the installed workflow |
| --- | --- |
| `native-packaged-squad` | Omit profiles, use both exact packages, settle two members and enter Validation. Observe TE/TO panels, the single EE contribution, original native results and zero Sorage discovery or Channel creation. |
| `mixed-channel-delivery` | Start with native EE and observe no Channel. At the first due explicit Herdr role, including a profile matching the Coordinator, observe lazy Channel creation. Compare native delivery with linked Herdr Review's same UUID and complete child outputs. |
| `plan-mode-allow` | Capture the actual default-policy allow, complete P04 body, ack and terminal settlement. Record the pre-approval product and Podway state. |
| `plan-mode-refusal` | Capture the actual refusal through `PS_CHANNEL_READY(blocked) → PCONTINUE` with original operation, UUID when present and pending state. Preserve mode, permission, CLI and provider choices. |
| `participant-retirement` | Hold removal while unsettled. Observe remove and roster readback, late `CHN_PARTICIPANT_NOT_FOUND`, and the replacement's distinct handle. |
| `upstream-recovery` | Reconcile original uncertain post/ack, `bodyPending` and committed warnings. Record original sequence and full bytes, zero resends of settled requests and a new sequence for identical content after ack. |
| `busy-instance` | Observe that busy or permission-pending participants receive no new prompt or relay. Hold Writer transfer while descendants are unsettled, then continue with the actual due work. |
| `successor-and-resume` | Recover the first member and both member/Validation successor starts. Preserve terminal disposition, verified commit and archival. Observe prepared revision zero, separate begin, continuing EE and the same UUID. Exercise resumable stop and missing/closed recovery with zero replacement Channels. |
| `resume-review-evidence` | On native and mixed resume, recover original reviews and receipts with zero second calls. For unreadable child and changed evidence cases, preserve the unaffected panels, receipts and results while only the affected scope stays open. |
| `review-and-record-only-closeout` | Exercise the policy Action, prior reuse and unguarded Validation blocked option. Bind the roadmap-only proposal to its immutable requirements, actual Master acceptance, exact postimage and once-consumed grant. On native and mixed resume reuse the original EE where applicable. |
| `correction-seams` | Exercise member-plan and review-finding correction loops on the primary AGY Coordinator (`invoke_subagent` / selective `swarm`) and mixed Sorage Channel without discarding settled work; verify invalid inventory captures are preserved verbatim on stage failure. |
| `negative-evidence` | Verify missing, tampered, or failed verification evidence blocks closeout without fabricating results, and unverified subagent reports are rejected. |
| `candidate-finalization-recovery` | Interrupt candidate finalization and resume the same operation without duplicate commits, preserving committed work and consumer restoration bounds. |
| `rendered-ui-consumer` | Render List and Details with the permitted browser. Establish the filter and navigation slices. Check unchanged reuse, the changed destination/focus/state, unavailable browser before and during review, documentation-only no impact, and stale or author-conflicted evidence. Store actual observations and keep gaps if access is missing. |
| `retained-and-opt-out-upgrade` | Compare retained released session, binding, profile and result after upgrade. Exercise explicit opt-out with zero Podway discovery or new runtime or managed state. Compare a fresh generation-2 session in its separate fixture. |

For each case, use its [required observation keys](../../fixtures/squad-channel/cases.json).

### Consolidated retired-suite traceability

All 13 retired `epic-squad` scenario groups (9 mapped 1:1 into `squad-channel` `consolidated_from` in [cases.json](../../fixtures/squad-channel/cases.json) plus the 4 lifecycle/delivery groups covered by `baseline`, `install`, `mixed-channel-delivery`, and `consumer-cleanup`) and `epic-role-procedures:rendered-ui-consumer` are accounted for below:

| Retired group | Target suite / case | Key consolidated observations |
| --- | --- | --- |
| `epic-squad:released-baseline` | `squad-channel` (`--phase released-baseline`) / `baseline` | `released-retained-and-opt-out`, sealed baseline registration and skill pin |
| `epic-squad:installed-discovery` | `squad-channel` (`--phase candidate`) / `install` | sealed candidate skill tree, Sorage v0.2.0, and `herdr-core` (`hc`) discovery |
| `epic-squad:consumer-restoration` | `squad-channel` (`--phase consumer-cleanup`) | full zero-drift consumer inventory and registration restoration |
| `epic-squad:mixed-delivery` | `squad-channel` (`mixed-channel-delivery`) | `explicit-same-cli-model-herdr`, `first-due-herdr-creates-invocation-channel`, `linked-review-same-uuid-complete-children` |
| `epic-squad:native-multitask` | `squad-channel` (`native-packaged-squad`) | `two-members-and-validation`, `native-multitask-two-member-delivery` |
| `epic-squad:operation-recovery` | `squad-channel` (`upstream-recovery`) | `operation-recovery-same-handle`, `zero-resend-of-settled-request` |
| `epic-squad:integration-closeout` | `squad-channel` (`review-and-record-only-closeout`) | `integration-closeout-commit-and-roadmap`, `roadmap-original-pin-exact-postimage` |
| `epic-squad:handler-continuity` | `squad-channel` (`successor-and-resume`) | `handler-continuity-across-member-and-validation`, `separate-begin-same-uuid-and-ee` |
| `epic-squad:mixed-correction-commit` | `squad-channel` (`correction-seams`) | `mixed-correction-commit-after-finding`, `member-plan-correction-reuses-settled-work` |
| `epic-squad:mixed-recovery` | `squad-channel` (`candidate-finalization-recovery`) | `mixed-recovery-same-channel-and-handle`, `interrupted-finalization-resumes-same-operation` |
| `epic-squad:correction-seams` | `squad-channel` (`correction-seams`) | `member-plan-correction-reuses-settled-work`, `review-finding-routes-back-to-operator-only`, `invalid-inventory-preserved-on-stage-failure` |
| `epic-squad:negative-evidence` | `squad-channel` (`negative-evidence`) | `missing-or-tampered-evidence-blocks-closeout`, `failed-check-blocks-acceptance-without-fabrication`, `unverified-subagent-report-rejected` |
| `epic-squad:candidate-finalization-recovery` | `squad-channel` (`candidate-finalization-recovery`) | `interrupted-finalization-resumes-same-operation`, `committed-work-preserved-without-duplicate-commit`, `consumer-restoration-bounds-preserved` |
| `epic-role-procedures:rendered-ui-consumer` | `squad-channel` (`rendered-ui-consumer`) | `unchanged-filter-and-transition-reuse`, `changed-transition-destination-focus-state`, `browser-unavailable-before-and-during`, `documentation-no-impact`, `stale-or-authored-capture-refused` |

Store the exact native requests, decisions, responses, original reports and
readbacks under the Job's `originals/` directory. Each original
`<case>.json` carries the prepared binding, `case`, `outcome` and
`observations`. Each observation records its status and Job-relative
evidence paths with byte count and SHA-256. Run
`--phase capture --fixture <case-id>`. If actual default-policy allow or
refusal cannot be observed, record that check as unobserved.

## Stage, restore and complete

Run `--phase stage-evidence` to freeze the case receipts and up to 256 unique
originals totaling at most 64 MiB. The archive and member manifest pin the
original bytes. Missing captures export as unobserved. Reconnect to the same
run directory and Job for pending work.

Restore the original Aquarium registration, released Podway writer, complete
`use-podway` tree, original Sorage skill trees, and consumer inventory under
the Job's cleanup authority; if VM preparation changed the Sorage binary,
restore and verify the original binary separately. Run
`--phase consumer-cleanup` to verify restoration (including the restored
`~/.agents/skills` consumer inventory; `squad_channel.py` checks Sorage only
in `candidate`, so `consumer-cleanup` does not verify the Sorage binary) and
bind the final receipt to staged evidence and inventories. Settle the manual
Job with the current waiting revision, then collect the native export. Preserve
the native verdict, export completeness, restoration and installed observations
independently. A recipe preparation or capture result supplies no installed
case verdict.
