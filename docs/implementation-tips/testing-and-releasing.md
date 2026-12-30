# Testing and Releasing

Choose verification by the claim being made. Start with the narrowest test that exercises the changed behavior, then run the repository-standard aggregate gate when its cost and effects are appropriate.

## Change-to-Check Map

| Change | Focused evidence |
| --- | --- |
| Markdown skill or shared contract | Link checks, relevant validator assertions, and scenario tests for changed behavior |
| Procedure asset | YAML and graph assertions, owning workflow scenarios, and applicable Podway compatibility tests |
| Inspector or normalizer | Targeted Python unit tests plus matching black-box or approved legacy integration suite |
| Public docs or canonical maintainer docs | Docs inspector where applicable, Ruby validator, and `git diff --check` |
| Host manifests, isolated hooks, or packaging | `plugin_manifest.py`, `RELEASE_TAG=v<version> ruby tests/validate.rb`, `$use-gaori` `test-release` (`make test-release`), `test_agy_plugin_package_cli.py`, `test_aquarium_status_cli.py`, `test_task_commit_gate.py`, and `candidate_artifact.py` checks |
| Release helper or release contract | Targeted helper tests, `tests/manual-e2e/` `Delta + Touched` scenarios (or `--manual-e2e`), release-note reconciliation, `v5` publication checks, and `ADR-0008` zero-host-overwrite check |

[`TESTING.md`](../../TESTING.md) owns the enrolled stages, frameworks, environment, diagnostics, and waivers. [`Makefile`](../../Makefile) owns their executable composition. Do not convert missing dependencies, failed effects, or stale waivers into successful skips.

For test-setup changes, exercise `make -j` with success and failure cases to verify order, exactly-once stages and fail-fast behavior. Preserve valid existing adapters and validate explicit profiles against aggregate ownership. Include repeated prerequisites, leaf aggregate reentry, reachable TypeScript handlers, Python harness legacy runners, malformed or unsupported discovery and physical path-alias controls in focused regressions. Check actual native passing and failing output separately from Gaori summaries; a parser may infer exit 1 from a log whose original child exited 101. Retain the original exit and inspect raw failure details when extraction is partial. Use [prepared-runtime and dependency guards](../../plugins/aquarium/skills/test-setup/references/profiles.md#runtime-and-dependency-preparation) without installing prerequisites from tests.

## Complete Development Gate

For an ordinary release-affecting implementation candidate, run Tier-1 verification through outer-layer `$use-gaori` `base` (`make test`, whose `test-prepare` stage is strictly read-only — use authoring-only `make fmt` to reformat Python files), followed by the relevant diff check. For Epic/Initiative closeout, also run `$use-gaori` `deploy` (`make test-deploy`); for version-release verification, also run `$use-gaori` `test-release` (`make test-release`). For documentation-only work, use focused non-writing checks (`prepare`, `inspect_docs.py`, `local_references.rb`) when repository policy says the aggregate gate is disproportionate.

Gaori may summarize noisy test evidence. Its parser status and summary quality do not override the child process exit status or prove that an unsupported framework became supported.

## Release Modes

The release handler establishes `full` or `light` mode at `Gate 1` (`Release Execution Envelope`) before executing Stages 1–5 continuously (pausing at `Conditional Stop 1-A` strictly on distributed/`CHANGELOG.md` semantic drift, post-`[REL]` Stage 5 failures on `commit-before-gate` repos, invalid/failed-eligibility QA-neutral claims, interactive `haepari-vm` / `light`-mode SHA drift, or remote/tag/Release conflicts): Stage 1 settles `CHANGELOG.md` and converges outer-layer `$use-gaori` `base` -> `deploy` -> `test-release` (`light` mode requires explicit exact-SHA confirmation of prior Stage 1–3 results, including VM/compatibility evidence where due); Stage 2 runs `Delta + Touched` BDD `tests/manual-e2e/` (`isolated-dir` default or `haepari-vm`, including AGY-primary `SUITE=release-acceptance` and optional `SUITE=four-host-qualification MODE=manual` on cross-host changes) and loops non-distributed test defect commits back through **both Stage 1 and Stage 2** without `manage_release_qa.py`'s legacy 1-attempt stop lock; Stage 3 graduates deterministic checks into `tests/` (with conditional one-time `approved_qa_neutral_descendant` pre-authorization solely for one pure non-distributed `tests/manual-e2e/**`-only curation direct child proven across all 6 conditions by the independent Evaluator); Stage 4 cuts metadata-only `[REL] Release v<version>` (`release_sha`); and Stage 5 runs dieted `make release` (`commit-before-gate` on packaged `v2` repos: `release-preflight` + packaging + bundle smoke, standalone positive `release.timeout_sec`, zero `base`/`deploy`/`test-release` re-run) or fast metadata/tag/4-host checks (`gate-before-commit` on `AQTEST-007` omitted-`make release` repos like `aquarium`). Pre-`v0.1.25` Sync Window 1 sessions read checkout-local `skills/{release-handler,task-commit}` and `references/release-notes.md` (for `$aquarium:release-handler`) or `plugins/aquarium/skills/{tool-adoption,task-handler,task-*,new-feature}/SKILL.md` (including `task-commit` and `task-close`), skill-local `references/*.md`, and shared `plugins/aquarium/references/*.md` (for `$aquarium:tool-adoption`) directly under the `ADR-0008` bridge. Standalone checks run via `$aquarium:release-handler --manual-e2e [ID|domain|all]` (`--qa-only` alias); legacy `$aquarium:release-qa` stays retained strictly for unmigrated `v1` repositories.

Before either mode, reconcile all material changes since the previous release, or the complete reachable history for a confirmed first release, with the open changelog section. After Stage 2/3 convergence, preserve approved entry text byte-for-byte. A substantive edit creates a new candidate and returns to Stage 1.

The [release target contract](../../plugins/aquarium/skills/release-handler/references/release-orchestration.md)
and its operational references implement both repository-defined gate orders.
For gate-before-commit, bind tested bytes to the actual post-hook tree, metadata delta and release-basis parent. For
commit-before-gate, inspect the clean post-hook release commit first and run the
gate on that commit. A later gate is not due at the commit boundary but remains
globally required before publication. A failed commit-first gate preserves the
unpushed commit and stops before unauthorized history changes.

[Preparation and QA readiness](../../plugins/aquarium/skills/release-handler/references/release-preparation.md)
retain original pre-QA results and exact-SHA light confirmation, including required
prior VM/compatibility evidence. Plan readiness precedes settlement/pre-QA effects;
QA readiness precedes full QA (and, on legacy `v1` repositories only, `manage_release_qa.py` confirmation claim creation). For legacy `v1` confirmation runs, verify that the
current assessed manifest path, helper-native canonical digest and unchanged bytes
reach begin unchanged, then check actual claim readback before scenario dispatch.
Keep helper rejection stops and legitimate exact-request recovery distinct.

Review failure paths for handler-called Coordinator self-remediation, stale or
superseded manifest selection, negative readiness before claim creation, missing
actual confirmation and retarget-only requests entering mandatory role dispatch.
Standalone QA and retarget-only heading edits keep their existing boundaries.
These are semantic verification duties; do not encode prose matching as tests.

Do not rerun omitted light checks or claim they ran. Full-mode VM timing follows target
policy. Structural checks and fixture preparation do not establish native role
progression, installed acceptance or user acceptance. Trace independent 6-condition QA-neutral eligibility verifying
Gate 1's conditional equivalence pre-authorization (or separate equivalence approval on legacy v1 repos), original-evidence publication readiness before the
first mutation, fresh per-action routing and independent completion including
highlights versus validation. Test unknown-effect settlement, recovered Evaluator
applicability and original-Job reconnect without duplicate dispatch. Preserve
consumer cleanup/inventory separately from native collection/cleanup/export.
Finish active releases with their installed workflow before updating.

Publication enters one **`Gate 2` (`Irreversible Publication Bundle`)** approval and runs ordered `push_main`, annotated tag creation/push, GitHub Release creation, and remote re-observation using `inspect_publication_state.py` (`v5`, binding `exact` or single `tests/manual-e2e/**`-only `approved_qa_neutral_descendant` plus `gate_evidence_release_commit_sha == release_sha`), revoking all remaining unexecuted grants immediately on `stop`, unexpected `advanced` remote drift, or failed `Publication completion`, with zero `~/.local` host overwrite under [`ADR-0008`](../architecture-decision-records/0008-separate-development-and-production-environments.md). Recovery may skip the push when a fresh ancestry check proves that remote main includes the release commit, subject to repository policy; tag and Release targets remain the original release SHA. Local success never proves distribution readiness. Opening the next empty `Unreleased` section proceeds uninterrupted inside `Gate 2` when pre-specified, independent `Publication completion` passed, and remote `main` is `matching`; otherwise it remains a separate post-release change with separate approval.

## Prepared release scenarios

Use the [full release-orchestration scenario](../../tests/vm/recipes/scenarios/release-orchestration.md)
for separately authorized installed development verification. Its finite cases
retain every original requirement, actual native versus fixture evidence, and
same-Job recovery. The [J-RA release startup](../../tests/vm/recipes/scenarios/release-acceptance.md#release-startup)
checks only plan readiness; neither source checks nor prepared scenarios
substitute for actual installed VM observations.
