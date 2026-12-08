# Unified Four-Host Runtime Adapter and `epic-handler` / `epic-squad` Alignment Dossier

## Authority, status, and non-authority statement

The sole consumer is [`EPIC-057`](../roadmap/README.md#epic-057-establish-unified-four-host-runtime-adapter-and-align-epic-handler-and-epic-squad). [The canonical roadmap](../roadmap/README.md) alone owns Epic and Task identity, ordering, dependencies, and lifecycle status. This temporary execution SOT owns detailed technical scope, per-task checklists, compatibility constraints, and verification criteria under the [Epic Execution SOT contract](../../plugins/aquarium/references/epic-execution-sot.md) and [Aquarium Release Policy](../ops/release-policy.md).

**Status: `Planned / Not Executed` (`Target Release: v0.1.24`).**

**Non-authority statement:** This dossier is planning documentation only. It grants **zero** authority to edit skills, references, rules, hooks, or tests, install plugins, touch host configuration, run VM suites, or create Git commits. Every operational boundary requires separate explicit authorization at execution time.

## Goal, baseline, and breaking-change classification

Introduce a clean, modular **four-host runtime adapter layer** inside `plugins/aquarium/` so host-specific native delegation rules live in one canonical host-neutral contract plus four per-host variation references (`agy`, `claude`, `codex`, `zcode`), rather than being duplicated or leaked across individual workflow skills. Align both `$aquarium:epic-handler` and `$aquarium:epic-squad` to consume this adapter, and explicitly amend [ADR-0014](../architecture-decision-records/0014-agy-two-track-native-delegation.md) Decision 3 via `ADR-0015` (before editing runtime references or skills) so single-host AGY-native `$aquarium:epic-handler` may use Master-authorized selective `swarm` role pinning while keeping Invoke-First as the default.

### Verified baseline (`HEAD 57a7108`)

- **Four-host single-repo packaging (`EPIC-052`, [ADR-0013](../architecture-decision-records/0013-single-repo-four-host-plugin-unification.md)):** AGY (1st), Claude Code (2nd), Codex (3rd), and ZCode/GLM (4th) delivered from `irootkernel/aquarium` (`33` bundled skills after completed `EPIC-056`, zero plugin-root `plugins/aquarium/agents/`, isolated host hooks).
- **Current four-host ordinary orchestration contract ([ordinary-agent-orchestration.md](../../plugins/aquarium/references/ordinary-agent-orchestration.md)):** Defines current four-host native role delegation, read-only Evaluator isolation (`Report only; no implementation`), and the current `epic-handler` / `epic-squad` / `release-qa` boundaries.
- **Current AGY delegation contract (`57a7108`, [ADR-0014](../architecture-decision-records/0014-agy-two-track-native-delegation.md)):** AGY uses **Invoke-First native delegation with selective `swarm`**:
  - Static read-only roles (`subagent-review`, static `EE`, static `TE`, ordinary `Evaluator`): `invoke_subagent(TypeName="research", Model="inherit")`.
  - Shell-executing verifiers and factual helpers (Squad-scoped `TE` with non-mutating check permission, verification `EX`, `SO`, and `release-qa` scenario clusters): narrowed `define_subagent(EnableWriteTools=true, EnableMCPTools=false, EnableSubagentTools=false)` + `invoke_subagent(Model="inherit", Workspace="inherit")` (with explicit prompt guardrails and `self` fallback only if unavailable/penalized).
  - Sole Writer (`TO` / `EX`): `invoke_subagent(TypeName="self", Model="inherit", Workspace="inherit")` by default, with explicit opt-in `workspace: "share"` **Patch-Harvest Protocol** (at most one active `share` Writer in `epic-squad`, clean parent + recorded base commit, settle before harvesting `git diff --binary <base>` + untracked files, CO applies in parent before `kill`, zero worker `git add`/`git commit`).
  - Selective `swarm`: currently scoped in `ADR-0014` Decision 3 to Master-gated `epic-squad` and `release-qa` (explicitly excluding `epic-handler`, which `ADR-0015` in `TASK-272` amends cleanly before implementation); explicit `CLI + model` profiles always route through Herdr + Sorage Channel (`epic-squad-collaboration.md`), never AGY `swarm`.
  - Retained prohibitions: never ship `plugins/aquarium/agents/` and never invoke `/teamwork`.
- **Claude Code (`hosts/claude/adapter.md`):** Four bundled namespaced agents (`aquarium:evaluator`, `aquarium:operator`, `aquarium:support-operator`, `aquarium:subagent-reviewer`) pinned to `model: inherit`, preserving formal v1 `bind_claude_delivery.py` (`general-purpose`) isolation. `aquarium:operator` and `aquarium:support-operator` declare `disallowedTools: Agent` with no read-only tool allowlist (retaining Writer/shell tools), whereas `aquarium:evaluator` and `aquarium:subagent-reviewer` declare `tools: Read, Grep, Glob, Bash` (restricting tool surface without `Agent`, while read-only `Bash` discipline is enforced at the instruction level).
- **Codex & ZCode:** Codex ordinary four-host delegation is governed by `ordinary-agent-orchestration.md` with `hosts/codex/hooks.json` (while `native-agent-mappings.md` governs formal v1 mappings); ZCode uses native built-in `Agent` routing without plugin-root `agents/`, distinct from external Herdr `cli: "herdr-zcode"` read-only factual `Support Operators` (`ADR-0012`).

### Breaking-change classification and `v0.1.24` scope

**Non-breaking** under [Aquarium Release Policy](../ops/release-policy.md). **Target Release: `v0.1.24`** (coordinated into [`EPIC-053`](../roadmap/README.md#epic-053-release-aquarium-v0124-and-retire-legacy-aquarium-for--repositories) `TASK-255`–`TASK-256`).

- Leaves all `21` shipped Podway `v3` YAML files, `8` JSON files, `known-sources-v3.json`, `.v13`/`.v29` inspector schemas, `CANONICAL_TRUSTED_SKILLS` (`19`), `aquarium-status`, host manifests, and bundled skill count (`33`) unchanged.
- Has zero dependency on Podway `v0.2.20` (`EPIC-058`). Because `EPIC-057` modifies host-runtime delegation rules (`rules/aquarium-agy-runtime.md`, `hosts/claude/adapter.md`, `epic-handler`, `epic-squad`) ahead of `v0.1.24`, [Aquarium Release Policy](../ops/release-policy.md) requires `SUITE=four-host-qualification` in the dedicated UTM macOS VM (under separate Haepari VM authority in `TASK-276` and/or `EPIC-053` `TASK-256`) before `v0.1.24` publication.
- Does not block `EPIC-045`: if `EPIC-057` completes ahead of `EPIC-045`, `EPIC-045` (`TASK-198` and `TASK-212`) consumes `references/host-runtime-adapter.md` directly.

## Target architecture

### 1. Explicit `ADR-0014` Decision 3 amendment (`ADR-0015`, `TASK-272`)

- Author `docs/architecture-decision-records/0015-unified-four-host-runtime-adapter.md` **before** authoring adapter references or updating skills.
- Explicitly amend [ADR-0014](../architecture-decision-records/0014-agy-two-track-native-delegation.md) Decision 3 (`epic-squad & release-qa Only`) so single-host AGY-native `$aquarium:epic-handler` may use explicit Master-authorized selective `swarm` role pinning (keeping Invoke-First as the default, preserving Herdr + `epic-squad` for explicit cross-CLI profiles, and keeping `plugins/aquarium/agents/` and `/teamwork` forbidden), and add an amendment cross-reference note in `0014-agy-two-track-native-delegation.md`.

### 2. Host-neutral runtime adapter (`plugins/aquarium/references/host-runtime-adapter.md`)

- Defines the abstract execution role slots across both Delivery and Release workflows — Delivery (`CO`, continuous `EE`, per-task fresh `TE`, per-task fresh `TO` / sole Writer, optional factual `SO`, and technical completion review route) and Release (`EX`, independent `EV`, optional factual `SO` for `EPIC-045` direct consumption) — independently of any host harness.
- Publishes the **Four-Host Capability Matrix** across `agy`, `claude`, `codex`, and `zcode`:
  - Default native delegation mechanism,
  - Per-role model pinning capability vs. `model: inherit` bounds,
  - Isolated Writer workspace support (`workspace: "share"` patch-harvest vs. sequential shared checkout),
  - Read-only enforcement tier (sandbox, explicit read-only tool allowlist vs. full Writer/shell tools, narrowed tool flags, or assignment-only),
  - MCP / rules / `SessionStart` inheritance into workers,
  - Fail-closed Herdr routing contract: omitted profiles inherit native host delegation through `host-runtime-adapter.md`, whereas any explicit `CLI + model` profile **always** routes through Herdr (including same-CLI profiles, per `epic-squad-collaboration.md`) rather than silently dropping or rewriting the requested CLI/model.
- Defines adapter resolution order: resolve active host -> read `references/hosts/<host>.md` -> bind native or Herdr route -> preserve Coordinator-only ownership of Podway, Sorage Channel/Exchange, Haeryong, staging, and commits.

### 3. Per-host variation references (`plugins/aquarium/references/hosts/{agy,claude,codex,zcode}.md`)

- **`hosts/agy.md`:** Encodes `ADR-0014` as amended by `ADR-0015` (Invoke-First default, narrowed `define_subagent`, sole-Writer `self`, opt-in `workspace: "share"` patch-harvest, Master-gated selective `swarm` including single-host AGY-native `epic-handler` `swarm{action:"models"}` live model-ID pinning for `EE`/`TE`/`TO`/`SO` + explicit completion review route such as `herdr`, `agy-fast` routing, self-contained worker briefs, `/tmp` board isolation), while preserving Herdr + `epic-squad` for explicit `CLI + model` / cross-CLI profiles.
- **`hosts/claude.md`:** Links `../../hosts/claude/adapter.md`, documents the 4 bundled `aquarium:*` agents (`model: inherit`; `disallowedTools: Agent` + Writer/shell capability on `operator`/`support-operator`; `tools: Read, Grep, Glob, Bash` with instruction-level read-only `Bash` discipline on `evaluator`/`subagent-reviewer`), formal v1 `general-purpose` separation, direct-read gated-skill loading (`${CLAUDE_PLUGIN_ROOT}`), and Herdr routing for explicit `CLI + model` / cross-provider pools.
- **`hosts/codex.md`:** Aligns with `../ordinary-agent-orchestration.md` (linking `../native-agent-mappings.md` explicitly for formal v1 scope), documents Codex native subagents (sequential shared-checkout Writer + read-only Evaluator), `hosts/codex/hooks.json`, and Codex Plan Mode vs. Execution Mode Sorage MCP boundaries.
- **`hosts/zcode.md`:** Documents ZCode native built-in `Agent` routing (zero plugin-root `agents/`), strict separation from external Herdr `cli: "herdr-zcode"` read-only factual `SO` (`ADR-0012`), `hosts/zcode/hooks.json` commit-gate compensation for ZCode `0.18.0`'s unenforced `disable-model-invocation: true`, and `.strict()` MCP `alwaysLoad: false` bounds.

### 4. `epic-handler` and `epic-squad` alignment

- **`epic-handler`:** Consumes `references/host-runtime-adapter.md` for native delegation across all four hosts; keeps Invoke-First default on AGY while explicitly admitting Master-authorized AGY selective `swarm` role pinning (per `ADR-0015`'s amendment of `ADR-0014` Decision 3) plus explicit completion review routing (such as `herdr`), without adding Sorage Channel overhead or mutating Podway `v3` assets.
- **`epic-squad`:** Consumes `references/host-runtime-adapter.md` (reducing duplicated host-specific prose in `SKILL.md` while keeping all `ADR-0014`/`ADR-0015` and `epic-squad-collaboration.md` invariants intact).
- **Provider-neutral `supervision_hints` & operational guardrails:** Support optional non-authoritative per-role `supervision_hints` forwarded into child `CO`/`EE`/`TE` briefs (without altering `resolve_profiles` closed keys or hardcoding model names in skill prose), alongside built-in guardrails:
  - **Strict role separation:** `CO` stays on orchestration and decisions, delegates technical diagnosis and repair strictly to `TO` (or `EX` in Release), delegates bounded factual collection to `SO`, and keeps `TE`/`EE` (and `EV`) strictly **report-only evaluation** with zero implementation or repair duties.
  - **Anti-over-verification & dependency-aware evidence reuse:** Guard against redundant verification loops or speculative requirement tightening, and reuse passing check results only when the candidate repository tree SHA, relevant dependency revisions/digests, exact check command, and execution environment are all unchanged.
- **No speculative Commander approval hook:** Commander invocation and escalation contracts belong strictly to [`EPIC-060`](../roadmap/README.md#epic-060-add-initiative-commander-skill-and-cross-project-initiative-governance) after `ADR-0016` defines the exact delegation boundary (`AGENTS.md` anti-speculation rule).

## Planned task breakdown (`TASK-272`–`TASK-276`)

### TASK-272: Author `ADR-0015` amending `ADR-0014` Decision 3 and update ADR index

- **Deliverables:**
  - [ ] Author `docs/architecture-decision-records/0015-unified-four-host-runtime-adapter.md` establishing the four-host runtime adapter architecture and explicitly amending `ADR-0014` Decision 3 to allow Master-authorized AGY selective `swarm` role pinning in single-host `$aquarium:epic-handler` while keeping Invoke-First as default and retaining all `plugins/aquarium/agents/` and `/teamwork` prohibitions.
  - [ ] Add a concise amendment cross-reference note to `docs/architecture-decision-records/0014-agy-two-track-native-delegation.md` and register `ADR-0015` in `docs/architecture-decision-records/README.md`.
  - [ ] Pass `inspect_docs.py` and `git --no-pager diff --check`.

### TASK-273: Author host-neutral runtime adapter, four host variation references, and structural validation checks

- **Deliverables:**
  - [ ] Create `plugins/aquarium/references/host-runtime-adapter.md` with Delivery + Release (`EX`/`EV`) role-slot contracts, accurate four-host capability matrix, adapter resolution order, and fail-closed Herdr routing rules (explicit `CLI + model` always routes via Herdr).
  - [ ] Create `plugins/aquarium/references/hosts/agy.md`, `claude.md`, `codex.md`, and `zcode.md` grounded in `ADR-0015`, amended `ADR-0014`, `ordinary-agent-orchestration.md`, `hosts/claude/adapter.md` (accurately distinguishing `tools: Read, Grep, Glob, Bash` + instruction-level read-only `Bash` on `evaluator`/`subagent-reviewer` from `disallowedTools: Agent` + Writer/shell capability on `operator`/`support-operator`), `native-agent-mappings.md` (formal v1 scope), and `ADR-0012`/`ADR-0013` (all links contained inside `plugins/aquarium/`).
  - [ ] Reconcile `plugins/aquarium/references/ordinary-agent-orchestration.md`, `plugins/aquarium/rules/aquarium-agy-runtime.md`, and `plugins/aquarium/hosts/claude/adapter.md` to reference the shared adapter and their host variation files cleanly without altering validated frontmatter or agent manifests.
  - [ ] In the same commit, extend `tests/validate.rb` and `tests/unit/test_setup_package_contracts.py` with minimal structural checks asserting `references/host-runtime-adapter.md` and `references/hosts/{agy,claude,codex,zcode}.md` exist as regular non-symlink files with valid plugin-contained links (zero prose-pinning assertions); pass `ruby tests/validate.rb` and `make test`.

### TASK-274: Align `epic-handler` and `epic-squad` with four-host adapter, `supervision_hints`, and operational guardrails

- **Deliverables:**
  - [ ] Update `plugins/aquarium/skills/epic-handler/SKILL.md` and `plugins/aquarium/skills/epic-handler/references/packaged-handler-execution.md` to route native delegation through `host-runtime-adapter.md` (Invoke-First default plus Master-authorized AGY selective `swarm` role pinning per `ADR-0015` and explicit completion review routing).
  - [ ] Update `plugins/aquarium/skills/epic-squad/SKILL.md` and `plugins/aquarium/references/epic-squad-collaboration.md` to route host mechanics through `host-runtime-adapter.md`, support optional non-authoritative `supervision_hints`, and enforce built-in guardrails (`CO` delegates diagnosis/repair strictly to `TO`, factual collection to `SO`, `TE`/`EE` strictly report-only evaluation; anti-over-verification; dependency-aware exact-SHA check reuse) without altering `resolve_profiles` wire keys, adding speculative Commander hooks, or mutating Podway `v3` YAML/JSON assets.
  - [ ] Verify every `SKILL.md` body stays strictly `< 24,000` decimal UTF-8 bytes (`<= 20,000` B target) and every link stays plugin-contained; pass `ruby tests/validate.rb` and `make test`.

### TASK-275: Synchronize canonical docs, compact root `AGENTS.md`, and update public disclosures

- **Deliverables:**
  - [ ] Update `docs/specs/{capabilities,workflow-contracts,agent-orchestration}.md`, `docs/architecture/{components,workflow-runtime}.md`, `docs/implementation-tips/changing-skills.md`, `README.md`, `README.ko.md`, `PRIVACY.md`, and `TERMS.md` with prose passes (`$humanizer` / `$humanize-korean`).
  - [ ] Update and compact root `AGENTS.md` (currently `12,259` B, only `29` B below the `12,288` B ceiling) so it stays strictly `<= 12,288` B with safe headroom for subsequent Epics while preserving every active rule.
  - [ ] Pass `inspect_docs.py`, `ruby tests/validate.rb`, `make test`, and `git --no-pager diff --check`.

### TASK-276: Verify local gates, execute or coordinate UTM VM `four-host-qualification`, record CHANGELOG entry, and close `EPIC-057`

- **Deliverables:**
  - [ ] Run `make test`, `ruby -c tests/validate.rb`, `ruby tests/validate.rb`, `AQUARIUM_VALIDATE_NATIVE_CLIS=1 ruby tests/validate.rb` (where native CLIs are installed), `inspect_docs.py`, and `git --no-pager diff --check`.
  - [ ] Under separate explicit Haepari VM-test authority, run AGY-primary `make test-vm-host SUITE=four-host-qualification MODE=manual` in the dedicated UTM macOS VM covering `EPIC-057`'s updated four-host runtime adapter and `ADR-0015` rules (recording exact observations in `tests/vm/README.md`, or explicitly recording it as carried into `EPIC-053` `TASK-256` pre-publication `four-host-qualification` if Master elects to consolidate the `v0.1.24` VM run).
  - [ ] Add concise non-breaking `EPIC-057` entry under `## v0.1.24 - Unreleased` in `CHANGELOG.md` (preserving all released sections byte-for-byte; full reconciliation remains in `EPIC-053` `TASK-255`).
  - [ ] Hand off Master's separate manual four-host verification scenarios (explicitly reported as `unverified` until executed): AGY Invoke-First + opt-in selective `swarm` in `epic-handler`, Claude `aquarium:*` adapter routing + Herdr routing for explicit `CLI + model` profiles, Codex native delegation, ZCode built-in `Agent` vs. `herdr-zcode` SO isolation, and `supervision_hints` propagation.
  - [ ] Obtain Master's overall `EPIC-057` acceptance, replace `Detailed SOT` with `Canonical Outcomes` in `docs/roadmap/README.md`, remove this dossier entry from `docs/todo/README.md`, and delete `docs/todo/TODO-HOST-RUNTIME-ADAPTER.md` cleanly.

## Verification checklist

| Gate / Category | Required Evidence & Pass Criteria | Status |
| --- | --- | --- |
| **(a) Package & structural validation** | `ruby tests/validate.rb` (and `AQUARIUM_VALIDATE_NATIVE_CLIS=1` where installed) passes with `host-runtime-adapter.md` + 4 host variation files verified as regular non-symlink files, plugin-contained links, `SKILL.md < 24,000` B, and unchanged Podway `v3` assets. | `[ ]` Planned (`TASK-273`–`276`) |
| **(b) Offline test & docs suite** | `make test`, `inspect_docs.py`, compacted `AGENTS.md <= 12,288` B, and `git --no-pager diff --check` pass with zero regressions on every Task commit. | `[ ]` Planned (`TASK-272`–`276`) |
| **(c) UTM VM `four-host-qualification` (`release-policy.md`)** | Separately authorized AGY-primary `make test-vm-host SUITE=four-host-qualification MODE=manual` passes covering `EPIC-057`'s updated four-host runtime adapter and `ADR-0015` rules (executed in `TASK-276` and/or verified on the final `v0.1.24` candidate in `EPIC-053` `TASK-256`). | `[ ]` Planned (`TASK-276` / `TASK-256`) |
| **(d) Master's four-host functional verification** | Master independently verifies AGY Invoke-First + selective `swarm` `epic-handler`, Claude/Codex/ZCode host-variation resolution, Herdr routing for explicit `CLI + model` profiles, and `supervision_hints` behavior. | `[ ]` Planned (Master) |

## Non-goals and dossier closeout

Do not modify shipped Podway `v3` YAML/JSON assets, add `plugins/aquarium/agents/`, re-enable `/teamwork`, hardcode transient model IDs into Aquarium skill prose, or add speculative Commander approval hooks ahead of `EPIC-060` (`ADR-0016`). At `TASK-276` closeout, once `EPIC-057` receives Master's acceptance, replace `EPIC-057`'s `Detailed SOT` with `Canonical Outcomes`, remove the `docs/todo/README.md` entry, and delete `docs/todo/TODO-HOST-RUNTIME-ADAPTER.md` cleanly within the approved closeout envelope.
