# ADR-0018: First Impact Rearchitecture and Root Kernel Workspace Hygiene

**Status:** `Accepted` (Post-`v0.1.24`)

**Recorded:** `2026-12-20`

**Cross-Links:** [ADR-0003](0003-no-central-aquarium-state.md) (no central Aquarium project state), [ADR-0008](0008-separate-development-and-production-environments.md) (live `~/.aquarium/` transition clause until `v0.2.0` cutover), [ADR-0011](0011-staged-role-aware-workflow-adoption.md) (`EPIC-045` Release Squad deferral and rescoping), [ADR-0015](0015-unified-four-host-runtime-adapter.md) (`EPIC-045` Release role consumption deferral and rescoping)

**Acceptance scope:** Ratifies the five foundational governance, naming, workspace-hygiene, verification-discipline, and single-plugin target decisions ahead of `INIT-001` / `Aquarium v0.2.0` (*First Impact*) as part of [EPIC-063](../roadmap/README.md#epic-063-execute-aquarium-phase-1-pre-tide-self-improvements-guardrail-hardening-and-demolition-foundations) (`TASK-301`, non-breaking, post-`v0.1.24`). Historical ADR bodies (`ADR-0008`, `ADR-0011`, `ADR-0015`) remain unmodified; live host state under `~/.aquarium/` remains untouched until the atomic `v0.2.0` Reversible Host Cutover.

## Context

The post-`v0.1.24` `main` baseline operates across four hosts (`agy`, `claude`, `codex`, `zcode`) with `34` bundled skills (`v0.1.24` shipped `33`), legacy `v1`/`v2` adaptive definitions, and planned pre-diet expansion (`EPIC-045` adding a 35th skill `$aquarium:release-squad`, `EPIC-046` expanding Podway orchestration over `task-handler`). Ahead of cross-ecosystem `TIDE` integration and the `Aquarium v0.2.0` (*First Impact*) consolidation:

1. Ecosystem repositories need a clear naming convention distinguishing active domain actors from passive infrastructure, charts, conduits, and protocols.
2. Tool-specific dot-directories scattered under `~/` (`~/.aquarium/`, `~/.podway/`, `~/.mulgae/`, `~/.sorage/`, `~/.gaori/`, `~/.haepari/`, etc.) risk inconsistent permissions, macOS Unix Domain Socket (`sun_path`) length pressure (`< 103` bytes), and complex cutover hygiene.
3. Local scratch and isolation directories for tests and temporary harnesses should be configurable per machine without polluting Git, introducing secrets, or creating central workflow state ([ADR-0003](0003-no-central-aquarium-state.md)).
4. Aquarium's `PreToolUse` hook and commit gate (`DF-002`) need an honest, durable boundary statement paired with the Stage-First verification model targeting `v0.2.0`.
5. Shipping `35+` skills ahead of consolidation increases metadata overhead (notably ZCode's `metadataBudget`) and duplicates workflow logic slated for simplification into one unified four-host plugin.

## Decision

Adopt the following five architectural decisions without rewriting historical ADR bodies or mutating live `v0.1.24` host installations:

1. **Ecosystem Naming Law:**
   - **Active domain actors** (mutating, rendering, syncing, or gating tools) use Romanized Korean marine creatures: `dolgorae`, `mulgae`, `gaori`, `haeryong`, `haepari`, `sorage`, `sanho`, `gaebokchi`, `bulgasari`, and `gul`.
   - **Passive infrastructure** (pathways, charts, conduits, harnesses, and wire protocols) uses single English marine/nautical nouns: `aquarium`, `podway`, `tide`, `seachart`, and `airlock`.

2. **Unified User-Global State & Config Root (`${ROOT_KERNEL_HOME:-~/.root-kernel}/<tool>/`, mode `0700`):**
   - Consolidate user-global state and configuration for Root Kernel ecosystem tools under `${ROOT_KERNEL_HOME:-~/.root-kernel}/<tool>/` with mode `0700`, keeping Darwin UDS paths safely below `103` bytes while honoring explicit per-tool `<TOOL>_HOME` overrides.
   - **`ADR-0008` transition clause:** Preserve live host `~/.aquarium/` (`status.yaml`, `initiative_podways/`) and existing `v0.1.24` production/development separation ([ADR-0008](0008-separate-development-and-production-environments.md)) untouched until the atomic `v0.2.0` Reversible Host Cutover migrates host state cleanly.

3. **Repo-Local Isolation Workspace Config Law (`config.template.yaml` + gitignored `/config.yaml`):**
   - Provide committed root `config.template.yaml` (`schema: aquarium.repo-config/v1`) and gitignore machine-local `/config.yaml`.
   - `/config.yaml` is strictly a machine-local scratch/isolation convenience: **zero secrets** and **zero workflow source-of-truth** ([ADR-0003](0003-no-central-aquarium-state.md)).
   - When `/config.yaml` is absent, its configured volume is unmounted, or `AQUARIUM_IGNORE_LOCAL_CONFIG=1` is set (exported by root `Makefile` for hermetic test/VM stages), resolution falls back cleanly to `TMPDIR` (`tempfile.gettempdir()`).
   - Transient macOS UDS sockets must use short temporary directories guaranteeing socket path lengths strictly `< 103` bytes (`<= 96` bytes target).

4. **Stage-First Verification Discipline & Honest Commit-Gate Boundary (`DF-002`):**
   - Establish **Stage-First** pre-review staging as the target `v0.2.0` commit model (reviews and receipts bind to the staged tree before commit).
   - Scope Aquarium's `PreToolUse` hook and commit gate (`plugins/aquarium/hooks/task_commit_gate.py`) explicitly as a **deterministic anti-sloppiness engineering guardrail**, not a zero-trust security boundary against a shell-privileged local agent.

5. **Single Unified 4-Host Plugin Target (`34 -> 21` Skills in `plugins/aquarium/`) & Non-Blocking Soft Capability Slots:**
   - Target a single unified four-host plugin in `plugins/aquarium/` consolidating `34` active skills down to **`21` skills** (`18` general workflows + `3` `disable-model-invocation: true` maintainer skills), preserving the 21-skill ceiling during `INIT-001` Wave 4B/4C.
   - Defer [EPIC-045](../roadmap/README.md#epic-045-adopt-common-release-procedures-and-release-squad) (cross-linking [ADR-0011](0011-staged-role-aware-workflow-adoption.md) and [ADR-0015](0015-unified-four-host-runtime-adapter.md)) to Wave 4C in rescoped form (absorbing `--qa-only` candidate-range and four-host coverage checks into `$aquarium:release-handler` atop `Haepari` VM receipts—no separate `$aquarium:release-squad` skill—and retiring `manage_release_qa.py`).
   - Defer [EPIC-046](../roadmap/README.md#epic-046-improve-podway-orchestration-across-task-validation-design-and-diagnosis-workflows) to Wave 4C atop the lean 21-skill and 6-template Podway `v3` architecture (replacing `task-handler` scope with implicit `$aquarium:agent-work` plus `epic-validator`, Design, `war-room`, and `mulgae --resume-run` wiring).
   - Declare optional **soft capability slots** (`docs-governance`, `terminal-bridge`, `ui-design-verification`) whose absence never blocks core Aquarium execution.

## Consequences

- Ecosystem tool naming stays consistent across active actors and passive infrastructure/protocol components.
- Pre-diet expansion (`EPIC-045` adding a 35th skill, `EPIC-046` wiring legacy `task-handler`) pauses cleanly until `v0.2.0` demolition establishes the 21-skill ceiling, without deleting or reusing any roadmap Task ID.
- Host-global `~/.aquarium/` and installed `v0.1.24` four-host plugins stay completely undisturbed during Phase 1 (`TASK-301`–`TASK-309`).
- Repository-local isolation config provides clean scratch redirection with safe symlink, world-writable, in-repo, and `.git`-containment validation plus automatic hermetic fallback in `Makefile` test runs.
- Commit-gate documentation and hardening (`TASK-304`) stay grounded in realistic engineering guardrails rather than claiming sandbox-grade isolation against local shell access.
- Optional capability slots decouple future documentation, terminal-bridge, and UI-verification tooling from baseline Aquarium readiness.

## Rejected Alternatives

- **Proceeding with `EPIC-045` (`34 -> 35` skills) and `EPIC-046` before `v0.2.0` consolidation:** Rejected because adding `$aquarium:release-squad` and wiring `task-handler` ahead of Wave 4B creates immediate throwaway work and expands skill metadata overhead.
- **Migrating live host `~/.aquarium/` to `~/.root-kernel/aquarium/` during Phase 1:** Rejected because installed `v0.1.24` plugins and active sessions still read `~/.aquarium/`; migrating ahead of the atomic `v0.2.0` Reversible Host Cutover violates [ADR-0008](0008-separate-development-and-production-environments.md).
- **Treating `config.yaml` as tracked workflow state or storing tool credentials inside it:** Rejected because committed or central workflow state violates [ADR-0003](0003-no-central-aquarium-state.md) and risks leaking machine-local paths or secrets.
- **Claiming `task_commit_gate.py` is a zero-trust security boundary:** Rejected because any shell-privileged local agent runs in the same OS trust domain as the hook; honest anti-sloppiness guardrail framing prevents false security assumptions.
- **Rewriting historical `ADR-0008`, `ADR-0011`, and `ADR-0015` bodies in place:** Rejected per the ADR Record Contract; cross-links in `ADR-0018` and the ADR index preserve historical accuracy.

## References

- [ADR-0003: Do not create central Aquarium project state](0003-no-central-aquarium-state.md)
- [ADR-0008: Separate development and production environments](0008-separate-development-and-production-environments.md)
- [ADR-0011: Stage adoption of role-aware workflows](0011-staged-role-aware-workflow-adoption.md)
- [ADR-0015: Unified four-host runtime adapter and selective swarm alignment](0015-unified-four-host-runtime-adapter.md)
- [EPIC-063 in the canonical roadmap](../roadmap/README.md#epic-063-execute-aquarium-phase-1-pre-tide-self-improvements-guardrail-hardening-and-demolition-foundations)
