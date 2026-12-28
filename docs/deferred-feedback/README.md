# Deferred Feedback

This index owns **TO-BE** small actionable findings intentionally postponed from current work. It is not a second roadmap, completion history, or runtime evidence store.

## Active Findings

| ID | Summary | Owner |
| --- | --- | --- |
| [DF-002](#df-002-replace-the-forgeable-commit-gate-authorization-marker) | Replace the forgeable commit-gate authorization marker | `task-commit` and hook contract |
| [DF-006](#df-006-review-squad-composition-boundaries-before-external-role-extension) | Review Squad composition boundaries before major extension | `adaptive_squad.py` composition/commit |
| [DF-011](#df-011-register-and-verify-aquarium-on-agy-partner-marketplace) | Register and verify Aquarium on AGY Partner Marketplace | AGY distribution / `README.md` |
| [DF-012](#df-012-align-remaining-docs-with-extended-adr-0008-tool-adoption-bridge-paths) | Align remaining docs with extended ADR-0008 tool-adoption bridge paths | `docs/specs/capabilities.md`, `docs/ops/release-policy.md`, `docs/implementation-tips/testing-and-releasing.md`, `docs/architecture/workflow-runtime.md`, `README.md`, `README.ko.md` |

## DF-002: Replace the forgeable commit-gate authorization marker

- Actionable issue: the task commit gate still accepts a caller-controlled `AQUARIUM_COMMIT_GATE=task-commit-v1` environment marker, so it acts as a deterministic anti-sloppiness guardrail rather than a security boundary and does not independently prove that the authorized commit workflow owns a direct commit. Phase-1 hardening (`EPIC-063` `TASK-304`) closed bounded recursive subshell (`sh`/`bash`/`zsh`/`dash`/`ksh` `-c`) and `eval` bypasses (`MAX_SHELL_DEPTH = 16`, unconditionally denied in roadmap repositories even with the marker set), redirection-safe segmentation, mixed parenthesis/separator splitting, balanced `$(...)` extraction, and roadmap-repo post-`commit` forbidden-flag/pathspec enforcement (`-n`/`--no-verify` and unambiguous prefixes, `-a`/`--all`, `-i`/`--include`, `-o`/`--only`, `--interactive`, `-p`/`--patch`, `--author`, `--pathspec-from-file`, and positional pathspecs). Known guardrail limits remain: stdin-fed shells (e.g., `bash <<'EOF'`), shell/git aliases, dynamic words/substitutions outside literal parsing, and indirect commits outside shell hooks.
- Owner: `task-commit` and its repository hook contract.
- Reason for deferral: Phase-1 hardening addresses shell-wrapping and partial/hook-bypass flag drift without introducing external protocol dependencies; replacing the caller-controlled marker requires Wave 4B's receipt verifier under [ADR-0018](../architecture-decision-records/0018-first-impact-rearchitecture-and-root-kernel-workspace-hygiene.md).
- Re-entry condition: resolve in Wave 4B by verifying `tide.receipt/v1` `tree_oid` in `receipt_gate.py` under `ADR-0018` so roadmap-repo commits require authenticated workflow receipt evidence rather than a caller-controlled environment marker (alongside addressing remaining shell-invocation bypass surfaces).

## DF-006: Review Squad composition boundaries before external-role extension

- Actionable issue: the composition and commit-handoff consumers in [adaptive_squad.py](../../plugins/aquarium/shared/adaptive_squad.py) combine evidence applicability, finding classification, acceptance and commit eligibility. Extending these consumers can make their contract boundaries harder to audit.
- Owner: Squad composition/commit maintenance in `plugins/aquarium/shared/adaptive_squad.py`.
- Source: EPIC-027 whole-Epic review 1, F-7 (code review CODE-2).
- Reason for deferral: this is an independent maintainability improvement, with no additional current behavior defect established. The current unresolved-finding defect was repaired separately; broad decomposition is unnecessary for that correction.
- Re-entry condition: before the next major extension to `adaptive_squad.py` composition or commit-eligibility logic, evaluate small extractions by concern and verify preserved contracts with the existing affected suite. The finding imposes no line-count limit, mandatory large refactor or new framework.

## DF-011: Register and verify Aquarium on AGY Partner Marketplace

- Actionable issue: AGY `v0.1.24` distribution was verified from the packaged `.zip`/local install (`aquarium-v0.1.24-agy.zip`), while listing and live install verification on the AGY Partner Marketplace (`aquarium@antigravity-plugins-partners`) were not completed during `EPIC-053`.
- Owner: AGY distribution packaging and public install guidance (`README.md`, `README.ko.md`).
- Reason for deferral: Master chose to defer Partner Marketplace submission until a later release/distribution pass; `README.md` and `README.ko.md` already mark Partner Marketplace installation as contingent on listing.
- Re-entry condition: when Master decides to publish Aquarium to the AGY Partner Marketplace, submit the current validated AGY package, verify live `agy plugin install aquarium@antigravity-plugins-partners`, and update `README.md`/`README.ko.md` if install wording changes.

## DF-012: Align remaining docs with extended ADR-0008 tool-adoption bridge paths

- Actionable issue: six docs (`docs/specs/capabilities.md:53`, `docs/ops/release-policy.md:15`, `docs/implementation-tips/testing-and-releasing.md:28`, `docs/architecture/workflow-runtime.md:85,181`, `README.md:174`, `README.ko.md:142`) still cite the narrower old `tool-adoption` Sync Window 1 bridge path set (`skills/{tool-adoption,task-commit,task-close}` or `skills/{release-handler,tool-adoption,task-commit,task-close}`) without `task-handler`, `task-*`, `new-feature`, and shared `plugins/aquarium/references/*.md` per `docs/specs/workflow-contracts.md:85,:208` and `plugins/aquarium/skills/tool-adoption/SKILL.md:13`; the separate `release-handler` bridge set stays unchanged.
- Owner: `docs/specs/capabilities.md`, `docs/ops/release-policy.md`, `docs/implementation-tips/testing-and-releasing.md`, `docs/architecture/workflow-runtime.md`, `README.md`, `README.ko.md`.
- Source: `EPIC-071` / `TASK-345` `herdr-rev-t345` (`op=e071-t345-rev-001`), `F2` (reported `Low`, effective `Low`, outside `TASK-345`'s 6-file reviewed target; separate post-review disposition output under approved P06 grant 4; review predates this entry), updated after `herdr-rev-e071` (`op=e071-val-rev-001`), `F3` (adding `docs/architecture/workflow-runtime.md:85,181` and `README.ko.md:142`).
- Reason for deferral: `plugins/aquarium/skills/tool-adoption/SKILL.md:13` and `docs/specs/workflow-contracts.md:85,:208` already carry the extended bridge list at the point of use, so the bounded risk does not affect `TASK-345` correctness or acceptance.
- Re-entry condition: during the next `v0.1.25` documentation sync or edit to any of the six listed documents, extend only the `tool-adoption` bridge path set (or link to `docs/specs/workflow-contracts.md:208`) — or remove the temporary Sync Window 1 bridge notices once `Aquarium v0.1.25` Host Upgrade #1 completes.
