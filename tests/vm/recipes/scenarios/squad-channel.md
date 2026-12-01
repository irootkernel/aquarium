# Installed Squad Channel verification

Use the sealed official Podway v0.2.19 candidate with both paired skill trees.
A v0.2.17 baseline requires its exact sealed previous input and original writer.
Use fresh Store 16 candidate fixtures and preserve released Store 15 originals.
The actual installed results come from the separately authorized VM Job.

`EPIC-051` (`TASK-245`) owns the installed Sorage `v0.1.6` non-regression
observations (`authorization_reference`: `epic-051-task245-explicit-vm-test-authority`;
prior `EPIC-044` `v0.1.4` observations remain historical). Select
`make test-vm-host SUITE=squad-channel MODE=manual` under the explicit VM-test
authority and the [host runbook](../../../../docs/ops/haepari-vm-verification.md).
Use one registered `utm-macos` Job, the shared `HAEPARI_HOME`, private guest
context, and an empty physical mode-0700 run directory. Supply the clean
committed `AQUARIUM_VM_CANDIDATE_SHA`, `AQUARIUM_VM_BASELINE_PROFILE` and the
sealed official v0.2.19 `AQUARIUM_VM_PODWAY_RELEASE`. A v0.2.17 baseline also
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
it checks the installed Sorage `v0.1.6` binary before executing it, pins all
three complete Sorage `v0.1.6` skill trees (`use-sorage`, `start-exchange`, and
`join-exchange`, excluding orphan `skills/exchange-loop.md`), and observes Herdr
v0.9.3 or newer. Exercise real Herdr control in the mixed cases. Use the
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
| `retained-and-opt-out-upgrade` | Compare retained released session, binding, profile and result after upgrade. Exercise explicit opt-out with zero Podway discovery or new runtime or managed state. Compare a fresh generation-2 session in its separate fixture. |

For each case, use its [required observation keys](../../fixtures/squad-channel/cases.json).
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
