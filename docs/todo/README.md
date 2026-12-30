# TODO Candidates and Roadmap Work Dossiers

This index owns **TO-BE** future epic-sized development candidates that have not entered the roadmap and catalogs optional temporary work dossiers referenced by complex adopted roadmap epics or standing-group tasks. It never assigns roadmap IDs, dependencies, ordering, or lifecycle status; [`docs/roadmap/README.md`](../roadmap/README.md) remains the sole authority for those fields.

When the [Epic Execution SOT contract](../../plugins/aquarium/references/epic-execution-sot.md) requires one, an adopted work dossier declares its exact consumer roadmap epics or standing-group tasks and temporarily owns their detailed goal, purpose, scope, approach, task checklists, exclusions, and acceptance evidence contract. Checklist state is review evidence, not roadmap lifecycle state. Each task promotes accepted durable information to AS-IS canonical owners (`specs/`, `architecture/`, `architecture-decision-records/`, `implementation-tips/`, `ops/`, or root public docs) while keeping the dossier current for all remaining consumers.

Before an epic becomes `Completed`, its final closeout classifies and promotes that epic's remaining durable statements and replaces only that epic's `Detailed SOT` with valid `Canonical Outcomes` links. Before changing or deleting a dossier, inventory all canonical roadmap references (both epic and task links) to that exact dossier; if another non-terminal consumer epic or another canonical roadmap reference remains, keep the shared dossier and this index entry. Only the last consumer epic's closeout removes the index entry and deletes the declared dossier file without archiving a copy, after every declared consumer epic is successfully terminal, no other canonical roadmap reference remains, and the approved destructive/deletion envelope includes that action. Git history preserves deleted dossiers. For a dossier linked only from a task in the standing `EPIC-000`, inventory both task and epic references, settle its durable content and replace only its task-level link at that task's closeout, and remove the index entry and delete the dossier only when no other consumer or canonical roadmap reference remains and the approved last-consumer deletion envelope includes the deletion.

## Adopted Roadmap Work Dossiers

| Dossier | Sole Consumer | Scope Summary |
| --- | --- | --- |
| [TODO-RELEASE-PROCEDURES.md](TODO-RELEASE-PROCEDURES.md) | [`EPIC-045`](../roadmap/README.md#epic-045-adopt-common-release-procedures-and-release-squad) (`Deferred`) | Common Release Procedures and Release Squad, reconciled against the released `v0.1.24` four-host baseline (completed [`EPIC-053`](../roadmap/README.md#epic-053-release-aquarium-v0124-and-retire-legacy-aquarium-for--repositories)), `Podway >= v0.2.20` (Store 18), `Sorage v0.1.6+`, `Herdr TUI/Core`, `host-runtime-adapter.md` (`EPIC-057`), and archived `EPIC-042`–`EPIC-044`, `EPIC-050`–`EPIC-052`, and `EPIC-054` Canonical Outcomes. Deferred to post-`TIDE` Wave 4C per [ADR-0018](../architecture-decision-records/0018-first-impact-rearchitecture-and-root-kernel-workspace-hygiene.md), where it slims to wiring `Haepari v0.2.0` `TIDE-2` VM receipts into [`EPIC-068`](../roadmap/README.md#epic-068-diet-post-freeze-release-packaging-codify-bdd-ai-agent-manual-e2e-and-overhaul-release-handler-onto-5-stage-pre-freeze-convergence) and [`EPIC-070`](../roadmap/README.md#epic-070-compress-release-handler-and-tool-adoption-onto-two-gate-execution-envelopes-and-delegate-envelope-authorized-commits)'s overhauled 2-Gate `$aquarium:release-handler` and deleting `manage_release_qa.py`. |

### Sequencing Notes

- Completed baselines landed in `v0.1.24` ahead of `EPIC-045` (Master's `2026-12-11` cadence `EPIC-058` -> `EPIC-053` -> `EPIC-045`); their Canonical Outcomes are preserved in [`docs/roadmap/archive/README.md`](../roadmap/archive/README.md) (including [`EPIC-042`](../roadmap/archive/README.md#epic-042-establish-shared-role-aware-execution-foundations), [`EPIC-043`](../roadmap/archive/README.md#epic-043-adopt-common-epic-procedures-and-native-handler-execution), [`EPIC-044`](../roadmap/archive/README.md#epic-044-integrate-channel-backed-epic-squad-collaboration), [`EPIC-049`](../roadmap/archive/README.md#epic-049-support-herdr-tui-and-core-runtimes-across-review-and-squad), [`EPIC-050`](../roadmap/archive/README.md#epic-050-adopt-podway-v0219-procedure-v3-and-execution-group-v1), and [`EPIC-052`](../roadmap/archive/README.md#epic-052-unify-aquarium-across-agy-claude-code-codex-and-zcode)).
- Post-`v0.1.24` completed epics [`EPIC-059`](../roadmap/README.md#epic-059-implement-auto-dossier-creation-independent-review-and-commit-podway-v3-workflow), [`EPIC-060`](../roadmap/README.md#epic-060-add-initiative-commander-skill-and-cross-project-initiative-governance), [`EPIC-061`](../roadmap/README.md#epic-061-optimize-aquarium-test-environment-adopt-mise-preflight-and-accelerate-local-test-suites), [`EPIC-062`](../roadmap/README.md#epic-062-adopt-topology-first-sorage-collaboration-and-proactive-planning-capabilities), [`EPIC-063`](../roadmap/README.md#epic-063-execute-aquarium-phase-1-pre-tide-self-improvements-guardrail-hardening-and-demolition-foundations), [`EPIC-064`](../roadmap/README.md#epic-064-enforce-proportional-review-scope-anti-oververification-guardrails-and-coordinator-triage-across-herdr-subagent-and-mulgae-reviews), [`EPIC-065`](../roadmap/README.md#epic-065-establish-aquarium-test-contract-v2-7-point-testability-and-optimization-framework-and-mandatory-outer-layer-gaori-architecture) (`aquarium-test-contract/v2`, 7-Point Optimization & Seam Framework, and mandatory outer-layer `$use-gaori`; targets `v0.1.25` ahead of [`INIT-001`](../initiatives/INIT-001-first-impact-delegation.md), pre-`v0.1.25` UTM macOS VM `SUITE=project-setup` pending), [`EPIC-066`](../roadmap/README.md#epic-066-adopt-codegraph-external-code-intelligence-tool-and-remove-aquarium-imposed-mcp-schema-caps) (CodeGraph optional code-intelligence adoption and MCP schema cap removal, targeting `v0.1.25` ahead of [`INIT-001`](../initiatives/INIT-001-first-impact-delegation.md) without mutating `tools/aquarium-status/*` or shipped Podway `v3` assets), [`EPIC-067`](../roadmap/README.md#epic-067-add-post-order-test-stage-timelines-package-hygiene-and-wave-4b-pre-split-foundations) (post-order test stage timelines, `hero.png`/dead-`should_deny` hygiene, and Wave-4B pre-split foundations, targeting `v0.1.25` ahead of [`EPIC-069`](../roadmap/README.md#epic-069-retire-herdr-tui-and-dev-herdr-and-unify-supervision-on-single-herdr-core-c-prefixed-non-focus-agent-panes) and [`INIT-001`](../initiatives/INIT-001-first-impact-delegation.md) without mutating `tools/aquarium-status/*` or shipped Podway `v3` assets), [`EPIC-068`](../roadmap/README.md#epic-068-diet-post-freeze-release-packaging-codify-bdd-ai-agent-manual-e2e-and-overhaul-release-handler-onto-5-stage-pre-freeze-convergence) (`TASK-330`–`TASK-333`, dieted post-freeze `make release`, repo-local `tests/manual-e2e/` BDD catalog with pre-execution deduplication/pre-prune/`0 scenarios required` fast-pass, and 5-stage pre-freeze `$aquarium:release-handler` convergence, closed at `610b90f5`), [`EPIC-069`](../roadmap/README.md#epic-069-retire-herdr-tui-and-dev-herdr-and-unify-supervision-on-single-herdr-core-c-prefixed-non-focus-agent-panes) (`TASK-334`–`TASK-337` plus `71195b81`, `ADR-0019`, single-`herdr-core` `[C]` runtime unification, `shared/herdr_core_pane.py`, and `herdr-migration.md` retirement; closed at `4e799d97` with temporary dossier retired), and [`EPIC-070`](../roadmap/README.md#epic-070-compress-release-handler-and-tool-adoption-onto-two-gate-execution-envelopes-and-delegate-envelope-authorized-commits) (`TASK-338`–`TASK-341` plus `4dc5e912`, 2-Gate `$aquarium:release-handler` & 2-Track `$aquarium:tool-adoption` execution envelopes, `$aquarium:task-commit`/`$aquarium:task-close` delegation, and `ADR-0008` checkout-local skill bridge; closed at `64357158` with temporary dossier retired), and [`EPIC-071`](../roadmap/README.md#epic-071-enforce-prompt-scope-ceilings-caller-safe-post-pass-stop-rules-and-proportional-remedy-benchmarking-across-skills-and-references) (`TASK-342`–`TASK-345` plus `ee689eb5`, prompt-only scope ceilings, `Caller-Safe & Post-Pass Stop Rules`, proportional remedy benchmarking, and `ME2E-005` enrollment; temporary dossier retired at closeout), and [`EPIC-072`](../roadmap/README.md#epic-072-release-aquarium-v0125-execute-host-upgrade-1-and-verify-live-four-host-stage-1-cutover) (`TASK-357`–`TASK-360`, published `Aquarium v0.1.25` at `6ed3d6a5`, Host Upgrade #1 across 4 hosts and 9 Stage 1 tools, legacy `dev-herdr` retirement, `DF-012` closure at `b414c0ca`, and temporary dossier retired at closeout), plus standing-group [`TASK-320`](../roadmap/README.md#epic-000-independent-tasks) (`probe_herdr_core.py`), [`TASK-321`](../roadmap/README.md#epic-000-independent-tasks) (budget-safe plain-prompt Gaori-first execution), and [`TASK-329`](../roadmap/README.md#epic-000-independent-tasks) (`.gaori/tester.yaml` `v2` Tier-1 `full` -> `base` rename) are closed in [`docs/roadmap/README.md`](../roadmap/README.md), while [`EPIC-045`](../roadmap/README.md#epic-045-adopt-common-release-procedures-and-release-squad) and [`EPIC-046`](../roadmap/README.md#epic-046-improve-podway-orchestration-across-task-validation-design-and-diagnosis-workflows) remain `Deferred` per [ADR-0018](../architecture-decision-records/0018-first-impact-rearchitecture-and-root-kernel-workspace-hygiene.md).

## Unadopted TODO Candidates

- [Unified 21-skill consolidation and Wave 4B demolition spec](TODO-UNIFIED-21-SKILL-AND-DEMOLITION-SPEC.md)
  is the durable Phase 4 blueprint for [`INIT-001`](../initiatives/INIT-001-first-impact-delegation.md)
  Wave 4B (authored under [`EPIC-063`](../roadmap/README.md#epic-063-execute-aquarium-phase-1-pre-tide-self-improvements-guardrail-hardening-and-demolition-foundations) `TASK-303`, updated for [`TASK-320`](../roadmap/README.md#epic-000-independent-tasks)'s retained `shared/probe_herdr_core.py`, [`EPIC-066`](../roadmap/README.md#epic-066-adopt-codegraph-external-code-intelligence-tool-and-remove-aquarium-imposed-mcp-schema-caps)'s retained `shared/probe_codegraph.py`, [`EPIC-067`](../roadmap/README.md#epic-067-add-post-order-test-stage-timelines-package-hygiene-and-wave-4b-pre-split-foundations) `TASK-328`'s completed `< 24 KB` skill pre-splits + Part 3 56-file `plugins/aquarium/references/` disposition matrix, [`EPIC-068`](../roadmap/README.md#epic-068-diet-post-freeze-release-packaging-codify-bdd-ai-agent-manual-e2e-and-overhaul-release-handler-onto-5-stage-pre-freeze-convergence)'s 5-stage `release-handler` / `--manual-e2e` / `design-gates.md` supersession, [`EPIC-069`](../roadmap/README.md#epic-069-retire-herdr-tui-and-dev-herdr-and-unify-supervision-on-single-herdr-core-c-prefixed-non-focus-agent-panes)'s retained `shared/herdr_core_pane.py` + pre-Wave-4B `herdr-migration.md` retirement, [`EPIC-070`](../roadmap/README.md#epic-070-compress-release-handler-and-tool-adoption-onto-two-gate-execution-envelopes-and-delegate-envelope-authorized-commits)'s 2-Gate `release-handler` & 2-Track `tool-adoption` execution envelopes, and [`EPIC-071`](../roadmap/README.md#epic-071-enforce-prompt-scope-ceilings-caller-safe-post-pass-stop-rules-and-proportional-remedy-benchmarking-across-skills-and-references)'s `KEEP`-anchored stop rules & proportional remedy benchmarking):
  `34 - 14 + 1 = 21` skill mapping, ZCode `metadataBudget`, exact 223-char
  `agent-work` negative-trigger contract, unified `WS-9` review ledger
  preservation across `herdr-review --continue`, and the row-by-row
  Invariant-to-New-Owner audit across all shipped `.py` files under
  `plugins/aquarium/`.
- [Stop and resume Aquarium work across projects](TODO-HERDR-STOP-RESUME.md)
  follows [`EPIC-069`](../roadmap/README.md#epic-069-retire-herdr-tui-and-dev-herdr-and-unify-supervision-on-single-herdr-core-c-prefixed-non-focus-agent-panes)
  (reconciled onto single `herdr-core` `{endpoint, terminal}` supervision) and adds host-wide maintenance commands.

### Dolgorae and Gul adoption

Historical `EPIC-032` tasks `TASK-096` (Dolgorae) and `TASK-097` (Gul) remain
archived as `Deferred` in [`docs/roadmap/archive/README.md`](../roadmap/archive/README.md#epic-032-adopt-haepari-across-integrated-tools).
Both products are now adopted in Aquarium source (`v0.1.25` Unreleased):
**Dolgorae `v0.2.1`** via [`TASK-351`](../roadmap/README.md#epic-000-independent-tasks)
and **Gul `v0.1.1`** via [`TASK-356`](../roadmap/README.md#epic-000-independent-tasks)
(downstream Cockpit consumer/catalog entry, zero paired skills `not_applicable`,
zero MCP, excluded from pre-`v0.1.25` CLI inspectors and the closed 9-tool
auditor).

Retained adoption scope and remaining verification boundaries:

- **Dolgorae:** Adopted in source (`DOLGORAE_MINIMUM_VERSION = (0, 2, 1)`,
  single-file `use-dolgorae`, `api_version: "v2"`); `direct` UTM macOS VM guest
  verification passed (`5/5`), while managed `release-acceptance`, Host Upgrade
  #1, and manual four-host checks remain `unverified`.
- **Gul:** Adopted in source (`v0.1.1`–`v0.1.x` breaking floor, verified
  official `gul-v0.1.1-aarch64-apple-darwin.tar.gz` archive,
  `package-manifest.json`, `Info.plist`, `arm64` Mach-O, isolated
  `gul diagnose --json` `gul.diagnose/v1`, negative `gul version --json`, and
  Wave 4B `tool-catalog-v1` schema fixture minimum `"0.1.1"`). `direct` UTM
  macOS VM guest verification passed (`2026-12-30`, `5/5` cases + verified
  zero-drift cleanup, unified `payload_tree_sha256: b1fdb0a43e62...`, including
  live headless `gul serve` + `gul diagnose --json` `ok: true`, isolated
  `launchd-plist`, real `v0.1.0 -> v0.1.1` SQLite `user_version: 23 -> 24`
  upgrade with `0600` `.gul-migration-v23-*.sqlite` backup, and 4-host
  `.v13`/`.v29`/`inspect_versions.py --offline` checks). Live Host Upgrade #1,
  pre-`v0.1.25` managed `release-acceptance` (no dedicated managed VM suite;
  `direct` evidence does not substitute for a managed Job), real macOS desktop
  GUI / WKWebView / Tailscale Serve execution, manual four-host skill behavior
  checks, and Wave 4C `Gul` `DF-057` / `tool_registry.go` `TIDE-1` cutover
  remain `unverified` or pending later waves.

This index section allocates no new Epic or Task IDs and authorizes no host
installation or service changes. Dolgorae remains optional in common Aquarium
readiness, its Independent Review route remains disabled, and Gul adds no
dependency to current execution.

A work-definition workflow promotes an approved candidate by allocating the next
roadmap-local Epic and Task IDs, applying the shared dossier threshold, and moving
or linking only the resulting approved documents in one reviewed change.
