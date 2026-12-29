# Herdr runtime verification

Use the sealed official Podway v0.2.20 candidate with both paired skill trees.
A v0.2.17 baseline requires its exact sealed previous input and original writer.
Use fresh Store 18 candidate fixtures and preserve released Store 15 originals.
The actual installed results come from the separately authorized VM Job.

## Guest prerequisites

TASK-233 uses one held Haepari Job in the dedicated UTM macOS VM. Master
controls VM power and supplies the installed, released baseline. Record host
and guest preimages for released tool/skill identities, registration, effective
configuration, inventoried bytes and unrelated sentinels. Keep raw handles and
original output in the private Job evidence. Exclude credentials from exports.

Master supplies compatible `hc` and the intended already-running Core
endpoint (`herdr-app` optional for `"default"` non-focus Space/Tab adoption;
`headless_noop` otherwise), Sorage Channel readiness, Node/npm, the installed
`herdr-zcode` wrapper (`>=v0.2.1` within `0.2.x`, single `core` runtime) and official release-tag paired `use-herdr-zcode` skill, ZCode Desktop
`>=4.2.1` and authentication for the selected provider CLIs. Legacy
`herdr-tui` and `dev-herdr` are retired (`ADR-0019`). Record actual tool
identities and readiness.
Use the [non-starting Core probes](../../../../plugins/aquarium/references/herdr-supervision.md#core-endpoint-and-readiness)
and verify that the endpoint belongs to this operation's selected context.
External tool installation, daemon startup and authentication belong to the
guest preparer. Record specific missing prerequisites as `unverified`.

Job admission and live-request authorization are separate. Obtain Master's
explicit live-request authorization before any provider-backed review, Squad
activity or ZCode SO turn. Keep interactive approval prompts for an attended
Master decision. Preparation, original evidence capture, and offline
regressions have no provider requests.

## Exact inputs and preparation

Supply the clean committed TASK-232 candidate SHA through
`AQUARIUM_VM_CANDIDATE_SHA` (`SOURCE=committed`, default and required for
`docs/ops/release-policy.md` release-prerequisite runs; `SOURCE=worktree` is
permitted only for pre-commit development iteration), a matching physical
`AQUARIUM_VM_BASELINE_PROFILE`, `AQUARIUM_VM_PODWAY_RELEASE` and, for a
v0.2.17 baseline, `AQUARIUM_VM_PODWAY_PREVIOUS_RELEASE`. Follow the
[sealed release input procedure](podway-upgrade.md) and the
[managed Job contract](../../../../docs/ops/haepari-vm-verification.md).
Select the installed Haepari CLI and home, registered resource, private
physical `RUN_DIR` and `GUEST_CONTEXT`. Submit once under explicit VM
authority. Reuse the exact request key, Job, lease, and run directory for
observation and export.

```sh
SUITE=herdr-runtimes MODE=manual make test-vm-host
```

The workload prepares the released baseline and isolated
`fixtures/herdr-runtimes/review` and `fixtures/herdr-runtimes/squad`
checkouts in the managed Job. Record guest preimages before the approved
guest-only dependency and Aquarium candidate installation.
Use the held Job's managed context from the private operator admission receipt
and run guest commands from its sealed `harness` directory. Record the exact
installed candidate and Podway identity after installation.

```sh
/bin/sh tests/vm/recipes/guest_entry.sh --suite herdr-runtimes --phase candidate
```

## Required observations

Use the [Herdr supervision rules](../../../../plugins/aquarium/references/herdr-supervision.md#shared-runtime-selection-and-operation-handles)
and the exact candidate's installed skills. Stage a bounded edit to `list.html`
in the private review fixture and retain its exact HEAD-to-index transition
for the standalone Core review. Restore the fixture during guest cleanup.

| Case | Observe in the installed workflow |
| --- | --- |
| `standalone-core` | On the prepared Core endpoint (with zero stale `HERDR_*` TUI claims), review the staged transition and Brief using `herdr_core_pane.py` (`c-rev-<id>` <-> `[C] rev-<id>`, `herdr_app_space_tab` when `herdr-app` matches or exit-`0` `headless_noop` otherwise). Capture non-starting readiness, verified `core.id`, launch receipt address and occupant continuity, complete result and child evidence (`--parent <main_rev>` when branched as `hc` terminals). Record whether the retained terminal is live or finished. |
| `handler-checkpoints` | Exercise a delegated `herdr-core` checkpoint. Match the approved preflight to actual caller/endpoint binding, capture the report admission and immediate owned terminal closure, and observe a mismatched handoff hold before launch or send. |
| `repeat-continuity` | Reuse the retained `herdr-core` reviewer and confirm the same reviewer and ready occupant. Retain the staged/index hunk guard and distinct `AGREED`/`APPROVE` outcomes. Show mismatched instance/endpoint refusal. For a closed binding, prove closure and require approved reseeding on the verified original Core endpoint. Verify owned cleanup. |
| `observer-timeout` | Observe actual observer timeout on `herdr-core`, keep the original receipt and operation, and recover the complete result on the same owned terminal. Record absence of an extra launch or resend. Preserve a pending permission/question `blocked` state separately from terminal outcomes. |
| `caller-refusal` | Refuse explicit `herdr-tui` / `dev-herdr` requests, stale `HERDR_ENV=1`, inherited TUI identity claims (even when `HC_TERMINAL_ID` or `HC_TERMINAL_SOCKET` is set), and a selected Core readiness gap. Capture the exact reason and absence of launch or input. |
| `mixed-squad` | In the isolated Squad fixture, use omitted native profiles and distinct explicit `herdr-core` roles with one invocation Channel for external roles. Verify canonical `adapter: "herdr-core"` envelopes, fail-closed rejection of `herdr-tui` / `{herdr_session, pane}` payloads, reservation, attributable original reports, settlement, same-operation recovery, and sole Writer enforcement. Exercise a Core-linked Squad Channel review with a missing child report. Recover the child evidence on the original Core operation, verify the original Channel body and sequence, acknowledge that report after admission, and verify closure of the owned terminal. Release-role descriptors have offline coverage and the TASK-198 adoption handoff. |
| `zcode-core-support` | In an approved factual SO slot, launch exact `herdr-zcode --runtime core` through the paired skill with explicit model/effort and no startup prompt. Verify OSC 7501 `reported: true`, idle `turn: 0`, actual settings and the Sorage worker binding. Send each prompt as one nonempty line. Use `hc send --json --if idle --wait` for the first prompt. If Squad sends separate worker initialization, it consumes that guard. After initialization settles, observe `done` and verify the same live, ready occupant, worker binding and exclusive submission authority. Send the scoped factual assignment as a follow-up with `hc send --json --wait` because `hc 0.1.20` rejects `--if idle` on `done`. Retain the complete original report and evidence of zero effects and absent Writer/commit authority. Check wrapper, app-server and owned process group by PID and start identity after teardown and before removing the verified finished terminal. |
| `zcode-role-refusal` | Refuse `Evaluator`, `Epic Evaluator`, `Task Evaluator`, `Task Operator` and `Task Operators`, plus unknown `Coordinator` and inferred, alias, case, path or padded profiles before launch. Keep the actual refusal and pre-dispatch evidence. |
| `restoration` | Compare the released guest preimages with the restored writer, paired skill, plugin registration/configuration, inventories and sentinels. Read back settlement and owned runtime absence. Check the wrapper, app-server and owned descendants, including process group and start identities. Capture these guest checks before completion. |

## Capture and checkpoints

Write each case's raw originals beneath `results/herdr-runtimes-work/originals/<case-id>/`.
Put its input at `results/herdr-runtimes-work/observations/<case-id>.json`.
Copy the exact `job`, `candidate` and `profile_sha256` fields from the
Job's `results/herdr-runtimes-work/binding.json`. Add `case`, `outcome`
(`pass`, `fail`, or `unverified`), and `files` listing the original files
relative to `results/herdr-runtimes-work`. Use `reason` for failed or unverified
observations. An unverified observation may later be extended with original
evidence. Preserve earlier files and failed observations. Manual outcomes
come from the original observed behavior and the operator's assessment.

```sh
/bin/sh tests/vm/recipes/guest_entry.sh --suite herdr-runtimes --phase capture --fixture caller-refusal
/bin/sh tests/vm/recipes/guest_entry.sh --suite herdr-runtimes --phase stage-evidence
```

Stage after each case checkpoint and before restoration or an authorized early
stop, deadline action or cancellation. Partial staging normally reports
INCOMPLETE while publishing available originals to the declared archive and
manifest. Staging publishes available files at their fixed paths under
`results/herdr-runtimes` as one checkpoint. If a restage is interrupted, the earlier checkpoint
remains consistent. Recover that checkpoint and name newer uncollected originals. Follow Haepari's
accepted artifact limits and preserve the native disposition of unavailable
evidence.

## Stage, restore and complete

Stage once more before restoring the released consumer. Restore the original
plugin and Podway/paired skill, registration, configuration/rules, inventory
and any modified guest fixtures through the approved path. Check unrelated
resources, then verify restoration, capture its case and restage the original
restoration receipt and inventory while the Job is held.
If cleanup records restoration violations, capture and staging preserve the
work inventory as original evidence for a failing `restoration` case.

```sh
/bin/sh tests/vm/recipes/guest_entry.sh --suite herdr-runtimes --phase stage-evidence
/bin/sh tests/vm/recipes/guest_entry.sh --suite herdr-runtimes --phase consumer-cleanup
/bin/sh tests/vm/recipes/guest_entry.sh --suite herdr-runtimes --phase capture --fixture restoration
/bin/sh tests/vm/recipes/guest_entry.sh --suite herdr-runtimes --phase stage-evidence
```

The ten declared collected files bind the prepared and candidate receipts,
case index, cleanup receipt, original cleanup result, inventories, originals
archive and member manifest, staging receipt and aggregate result. A functional
gap or unverified restoration blocks a passing stage. Keep the complete
originals within the accepted native count and byte pins.

After final staging, submit `haepari.manual-result/v1` using the same Job and
current waiting revision. Include exactly one row per declared case. Map
recipe `pass` and `fail` to the same native status with evidence references.
Map recipe `unverified` and uncaptured cases to native `unobserved`. Preserve
the specific gaps in the recipe evidence so an incomplete run can complete
truthfully.

Reconnect to the original run directory after native completion. Automated
export verification checks guest restoration and native cleanup/export
integrity, including the Job/lease, candidate, profile and original file
pins. Before accepting a final PASS, the operator compares the post-run host
baseline with the original host preimage and records the result separately.
Record native disposition, guest and host restoration, installed behavior and
any exact unverified axes. TASK-233 records installed
evidence in the [VM guide](../../README.md) and [TESTING.md](../../../../TESTING.md#herdr-runtime-verification).
