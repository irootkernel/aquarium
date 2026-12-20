# Deferred Feedback

This index owns **TO-BE** small actionable findings intentionally postponed from current work. It is not a second roadmap, completion history, or runtime evidence store.

## Active Findings

| ID | Summary | Owner |
| --- | --- | --- |
| [DF-002](#df-002-replace-the-forgeable-commit-gate-authorization-marker) | Replace the forgeable commit-gate authorization marker | `task-commit` and hook contract |
| [DF-003](#df-003-tear-down-in-flight-native-observation-children-on-wrapper-signals) | Tear down in-flight native observation children on wrapper signals | `tests/vm/host_wrapper.py` |
| [DF-005](#df-005-reconcile-the-parent-epic-lifecycle-at-handler-work-start) | Reconcile the parent Epic lifecycle at Handler work start | `epic-handler` lifecycle guidance |
| [DF-006](#df-006-review-squad-composition-boundaries-before-external-role-extension) | Review Squad composition boundaries before major extension | `adaptive_squad.py` composition/commit |
| [DF-008](#df-008-investigate-terminal-observer-teardown-eperm-on-macos) | Investigate terminal observer teardown EPERM on macOS | `tests/vm/host_wrapper.py` |
| [DF-011](#df-011-register-and-verify-aquarium-on-agy-partner-marketplace) | Register and verify Aquarium on AGY Partner Marketplace | AGY distribution / `README.md` |

## DF-002: Replace the forgeable commit-gate authorization marker

- Actionable issue: the task commit gate still accepts a caller-controlled `AQUARIUM_COMMIT_GATE=task-commit-v1` environment marker, so it acts as a deterministic anti-sloppiness guardrail rather than a security boundary and does not independently prove that the authorized commit workflow owns a direct commit. Phase-1 hardening (`EPIC-063` `TASK-304`) closed bounded recursive subshell (`sh`/`bash`/`zsh`/`dash`/`ksh` `-c`) and `eval` bypasses (`MAX_SHELL_DEPTH = 16`, unconditionally denied in roadmap repositories even with the marker set), redirection-safe segmentation, mixed parenthesis/separator splitting, balanced `$(...)` extraction, and roadmap-repo post-`commit` forbidden-flag/pathspec enforcement (`-n`/`--no-verify`, `-a`/`--all`, `-i`/`--include`, `-o`/`--only`, `--interactive`, `-p`/`--patch`, `--author`, `--pathspec-from-file`, and positional pathspecs).
- Owner: `task-commit` and its repository hook contract.
- Reason for deferral: Phase-1 hardening addresses shell-wrapping and partial/hook-bypass flag drift without introducing external protocol dependencies; replacing the caller-controlled marker requires Wave 4B's receipt verifier under [ADR-0018](../architecture-decision-records/0018-first-impact-rearchitecture-and-root-kernel-workspace-hygiene.md).
- Re-entry condition: resolve in Wave 4B by verifying `tide.receipt/v1` `tree_oid` in `receipt_gate.py` under `ADR-0018` so roadmap-repo commits require authenticated workflow receipt evidence rather than a caller-controlled environment marker.

## DF-003: Tear down in-flight native observation children on wrapper signals

- Actionable issue: the host wrapper's signal teardown stops its own observer but leaves in-flight native `haepari wait` and `events --follow` children running until their own timeout or the Job's end.
- Owner: the VM host wrapper (`tests/vm/host_wrapper.py`).
- Reason for deferral: the children are read-only and self-ending, change no state, and do not affect results or reconnect.
- Re-entry condition: resolve before the wrapper is used unattended in automation that sends signals, by extending the observer's bounded teardown to those children.

## DF-005: Reconcile the parent Epic lifecycle at Handler work start

- Actionable issue: a Handler fixture completed both member Tasks while its parent Epic remained in the target roadmap's not-started state. The parent record update was omitted, and both the reviewed base and candidate Handler instructions lack an explicit Epic-start reconciliation step.
- Owner: [Epic Handler](../../plugins/aquarium/skills/epic-handler/SKILL.md) lifecycle guidance, using each target repository's canonical roadmap vocabulary.
- Source: EPIC-027 whole-Epic review 1, F-4 (requirements review REQ-4 and verification review VER-3); original failed fixture and later record-only correction remain separate results.
- Reason for deferral: this is an independent preventive clarification of preexisting Handler guidance. EPIC-027 changes its role wording; no new display-role regression was established. The fixture correction repaired only its parent record.
- Re-entry condition: before the next applicable Handler lifecycle maintenance or use, define and verify parent-Epic reconciliation when actual work starts, preserving the target repository's allowed lifecycle transitions and terminal member records.

## DF-006: Review Squad composition boundaries before external-role extension

- Actionable issue: the composition and commit-handoff consumers in [adaptive_squad.py](../../plugins/aquarium/shared/adaptive_squad.py) combine evidence applicability, finding classification, acceptance and commit eligibility. Extending these consumers can make their contract boundaries harder to audit.
- Owner: Squad composition/commit maintenance in `plugins/aquarium/shared/adaptive_squad.py`.
- Source: EPIC-027 whole-Epic review 1, F-7 (code review CODE-2).
- Reason for deferral: this is an independent maintainability improvement, with no additional current behavior defect established. The current unresolved-finding defect was repaired separately; broad decomposition is unnecessary for that correction.
- Re-entry condition: before the next major extension to `adaptive_squad.py` composition or commit-eligibility logic, evaluate small extractions by concern and verify preserved contracts with the existing affected suite. The finding imposes no line-count limit, mandatory large refactor or new framework.

## DF-008: Investigate terminal observer teardown EPERM on macOS

- Actionable issue: the host wrapper can report `UNKNOWN / OBSERVER_TEARDOWN_INCOMPLETE` after the native event stream ends because signaling its observer group returns `EPERM`. A later terminal query of the same Job can establish `PASS`, verified cleanup and successful export. The wrapper's earlier unknown observation must remain distinct from that native result.
- Owner: the VM host wrapper's observer lifecycle (`tests/vm/host_wrapper.py`).
- Reason for deferral: this is separate from the Mulgae consumer correction. Same-Job terminal reconnection recovered the authoritative result and export without another workload, consumer mutation or VM reservation.
- Re-entry condition: at the next observer-lifecycle maintenance, establish the cause with owned-child exit and reap evidence and verify the macOS terminal-exit boundary. Do not suppress permission errors, infer termination without proof, signal an unrelated process group or weaken the fail-closed unknown result.

## DF-011: Register and verify Aquarium on AGY Partner Marketplace

- Actionable issue: AGY `v0.1.24` distribution was verified from the packaged `.zip`/local install (`aquarium-v0.1.24-agy.zip`), while listing and live install verification on the AGY Partner Marketplace (`aquarium@antigravity-plugins-partners`) were not completed during `EPIC-053`.
- Owner: AGY distribution packaging and public install guidance (`README.md`, `README.ko.md`).
- Reason for deferral: Master chose to defer Partner Marketplace submission until a later release/distribution pass; `README.md` and `README.ko.md` already mark Partner Marketplace installation as contingent on listing.
- Re-entry condition: when Master decides to publish Aquarium to the AGY Partner Marketplace, submit the current validated AGY package, verify live `agy plugin install aquarium@antigravity-plugins-partners`, and update `README.md`/`README.ko.md` if install wording changes.
