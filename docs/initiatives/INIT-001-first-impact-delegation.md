# INIT-001: First Impact (`Aquarium v0.2.0`) Delegation and Host Cutover Blueprint

> Lifecycle status for `INIT-001` is owned solely by [`docs/initiatives/README.md`](README.md). This detail file intentionally omits a duplicate status header per [`initiative-sot.md` §3](../../plugins/aquarium/skills/initiative-commander/references/initiative-sot.md#3-index-only-single-status-sot).
>
> **Non-authority statement:** This blueprint defines cross-repository wave ordering, host-pinning constraints, and the reversible host cutover runbook ahead of Phase 4 execution. It grants **zero** authority to mutate sibling repositories, install binaries, migrate `~/.aquarium/`, overwrite `~/.local/bin/*`, or allocate future Epic/Task IDs. Every future Epic ID is allocated solely in its owning repository's canonical `docs/roadmap/README.md` at adoption time.

## 1. Goal, Scope, and Non-Goals

**Goal:** Coordinate the cross-ecosystem **First Impact** transition from the pre-`TIDE` `Aquarium v0.1.25` four-host baseline to the lean, `TIDE`-wired **`Aquarium v0.2.0`** architecture (`21` skills, `${ROOT_KERNEL_HOME:-~/.root-kernel}/<tool>/` home root, closed SemVer bounds, `receipt_gate.py`, and retired `v0.1.x` adaptive/inspector ceremony) while preserving zero breakage against active host production environments under [`ADR-0008`](../architecture-decision-records/0008-separate-development-and-production-environments.md).

**In Scope:**
- Wave 4A producer upgrades across three sequential sub-waves (`4A-1`, `4A-2`, `4A-3`), each executing a strict 2-step boundary (`Implementation/Deslopping + Mode 1 v2 Test Contract Epic` -> `Independent $aquarium:release-handler step`) publishing `TIDE`-compatible releases and `${ROOT_KERNEL_HOME:-~/.root-kernel}/<tool>/` support without mutating host `~/.local/bin/*`.
- Wave 4B *Aquarium `v0.2.0` demolition and `TIDE` adoption* executing [`TODO-UNIFIED-21-SKILL-AND-DEMOLITION-SPEC.md`](../todo/TODO-UNIFIED-21-SKILL-AND-DEMOLITION-SPEC.md) (`34 -> 21` skills, `~63k+` lines of legacy `v0.1.x` Python retired while retaining `TASK-320` `shared/probe_herdr_core.py` and [`EPIC-066`](../roadmap/README.md#epic-066-adopt-codegraph-external-code-intelligence-tool-and-remove-aquarium-imposed-mcp-schema-caps) `shared/probe_codegraph.py`, live `tide_client.py` + `receipt_gate.py`, `tool-catalog.json` enrolling Wave 4A + Window-1 `v0.1.0` greenfield conduits + optional `codegraph` `code-intelligence` soft slot, `@pytest.mark.legacy_v01_adaptive` test deletion).
- Wave 4C re-entry of slimmed [`EPIC-045`](../roadmap/README.md#epic-045-adopt-common-release-procedures-and-release-squad) (wiring `Haepari v0.2.0` `TIDE-2` VM receipts into [`EPIC-068`](../roadmap/README.md#epic-068-diet-post-freeze-release-packaging-codify-bdd-ai-agent-manual-e2e-and-overhaul-release-handler-onto-5-stage-pre-freeze-convergence)'s overhauled 5-stage `$aquarium:release-handler` `--manual-e2e` / `--qa-only` flow and physically retiring `manage_release_qa.py`) and [`EPIC-046`](../roadmap/README.md#epic-046-improve-podway-orchestration-across-task-validation-design-and-diagnosis-workflows) (lean 21-skill / 6-template Podway `v3` wiring), 4-host UTM VM qualification, independent `$aquarium:release-handler` publication of `Aquarium v0.2.0`, and the **4-Step Reversible Host Cutover Runbook** (§7).

**Non-Goals:**
- Rewriting or deleting historical `ADR-0001`–`ADR-0018` records or released `v0.1.x` Git tags.
- Mutating host production installs, `~/.aquarium/`, `~/.local/bin/*`, `~/.config/gaebokchi/`, or active `Gul` checkouts during Sub-Waves `4A-1`–`4A-3` or Wave `4B` development.
- Making optional soft capability slots (`docs-governance` / `seachart`, `terminal-bridge` / `airlock`, `ui-design-verification` / `bulgasari`, `code-intelligence` / `codegraph`) mandatory for baseline Aquarium readiness ([`ADR-0018`](../architecture-decision-records/0018-first-impact-rearchitecture-and-root-kernel-workspace-hygiene.md)).
- Hardcoding unallocated future Epic or Task IDs inside this Initiative blueprint.

## 2. Delivery Map & Baseline Pins (`ADR-0008` Host Pinning)

### Host Production Pinning Constraints (`ADR-0008`)

Until Wave 4C Step 3 (§7) executes under explicit Master cutover authorization:
- **Installed `Aquarium` plugins (4 hosts):** Pinned to the released `v0.1.24` (`d51e8035`) baseline (or Phase 3 `v0.1.25` single-`herdr-core` `[C]` baseline once released and promoted).
- **Live user-global state roots:** `~/.aquarium/` (`status.yaml`, `initiative_podways/`), legacy `~/.<tool>/` dot-directories, and `~/.config/gaebokchi/` remain untouched and authoritative for installed `v0.1.x` sessions.
- **Installed host binaries:** `~/.local/bin/*`, `~/.agents/skills/use-*`, and host MCP configs remain pinned to pre-cutover versions; `TASK-307` SemVer upper bounds (`podway` `0.2.x`, `mulgae` `0.1.x` preserving `+build` metadata such as `v0.1.28+pathfix`) prevent Wave 4A breaking minors from accidentally colliding with pre-`v0.2.0` installs.
- **Development isolation:** All Wave 4A/4B candidate testing runs in disposable temporary directories or the dedicated UTM macOS VM using `config.template.yaml` / gitignored `/config.yaml` (`isolation_dir`) or `TMPDIR` fallback (`< 103`-byte macOS `sun_path`).

### Participating Components

| Component / Repo | Role in `INIT-001` | Target Release | Canonical Roadmap Authority | Baseline Pin Status (Pre-Execution) |
| --- | --- | --- | --- | --- |
| `irootkernel/aquarium` | Hub, Wave 4B demolition & Wave 4C cutover | `v0.2.0` | [`docs/roadmap/README.md`](../roadmap/README.md) | Pin at Phase 4 start (post-`EPIC-063`–`EPIC-068`/`TASK-320`–`321`,`329` & Phase 3 `v0.1.25` single-`herdr-core` `[C]` baseline) |
| `irootkernel/tide` | External wire protocol & schema suite (`tide.{contract,doctor,receipt,error}/v1`) | `v0.1.0` | External read-only predecessor | Pin tag + SHA-256 before `4A-1` (`0` Wave 4A re-release) |
| `irootkernel/tether` & `irootkernel/airlock` | Window-1 `TIDE-1`/`~/.root-kernel/` greenfield conduits (`tether` Remote MCP + `airlock` optional `terminal-bridge` soft slot) | `v0.1.0` (each) | External Window-1 predecessors | Tagged ahead of `Aquarium v0.1.25`; enroll directly in Wave 4B `tool-catalog.json` with **`0` Wave 4A re-releases** |
| `irootkernel/haepari` | Sub-Wave `4A-1` producer (durable jobs, `TIDE-2` VM receipts, advisory locks) | `v0.2.0` | `haepari/docs/roadmap/README.md` | Pin commit SHA + binary digest before `4A-1` |
| `irootkernel/podway` | Sub-Wave `4A-2` producer (Procedure v3 / Group v1, version-decoupled `PRAGMA user_version` clean-reset admission, `TIDE`) | `v0.3.0` | `podway/docs/roadmap/README.md` | Pin commit SHA + binary digest before `4A-2` |
| `irootkernel/sorage` | Sub-Wave `4A-2` producer (in-process `12`-tool MCP, Channels, Exchanges, Handoffs, `TIDE`) | `v0.3.0` | `sorage/docs/roadmap/README.md` | Pin commit SHA + binary digest before `4A-2` |
| `irootkernel/gaori` | Sub-Wave `4A-2` producer (configured check runs, `doctor --target <repo> --contract --json` validating dieted post-`[REL]` `make release` & `run_prepared.py --stage`/`--substages` unwrapping, passive `.raw.log` post-order `stages` timeline extraction, `TIDE-2` receipts) | `v0.3.0` | `gaori/docs/roadmap/README.md` | Pin commit SHA + binary digest before `4A-2` |
| `irootkernel/mulgae` | Sub-Wave `4A-2` producer (review runs, `TIDE-2` receipts, `--resume-run`) | `v0.2.0` | `mulgae/docs/roadmap/README.md` | Pin commit SHA + binary digest before `4A-2` |
| `irootkernel/sanho` | Sub-Wave `4A-3` producer (authorized Git sync/commit/push, `TIDE`) | `v0.3.0` | `sanho/docs/roadmap/README.md` | Pin commit SHA + binary digest before `4A-3` |
| `irootkernel/dolgorae` | Sub-Wave `4A-3` producer (controller/broker v3, `TIDE`) | `v0.3.0` | `dolgorae/docs/roadmap/README.md` | Pin commit SHA + binary digest before `4A-3` |
| `irootkernel/haeryong` | Sub-Wave `4A-3` producer (HTML report authoring/publishing, `TIDE`) | `v0.2.0` | `haeryong/docs/roadmap/README.md` | Pin commit SHA + binary digest before `4A-3` |
| `irootkernel/gaebokchi` | Sub-Wave `4A-3` producer (`~/.config/gaebokchi` -> `~/.root-kernel/gaebokchi/`, `TIDE`) | `v0.2.0` | `gaebokchi/docs/roadmap/README.md` | Pin commit SHA + binary digest before `4A-3` |
| `irootkernel/herdr-zcode` | Sub-Wave `4A-3` producer (ZCode `herdr-core` executor integration, `TIDE`) | `v0.3.0` | `herdr-zcode/docs/roadmap/README.md` | Pin commit SHA + binary digest before `4A-3` |
| `irootkernel/gul` | Wave 4C cutover consumer (`DF-057`, `tool_registry.go`, local rate-cap lift, skill-rename sweep) | Cutover PR/commit | `gul/docs/roadmap/README.md` | Pin post-`Gul INIT-08` commit SHA before Wave 4C |

## 3. Stage / Wave DAG & Pre-Start Design Verification

> Semicolon-separated entries (`;`) denote cross-repo parallel waves strictly across **distinct Git checkouts**. Two Epics from the same checkout never share a parallel wave. Phase/wave names are used intentionally so no unallocated future Epic IDs are fabricated.

```text
[non-member predecessors]
  Aquarium EPIC-063 (Phase 1 pre-TIDE) + INIT-002 (Aquarium EPIC-064 + mulgae:EPIC-023)
  + Aquarium EPIC-065 + TASK-320 (probe_herdr_core.py) + TASK-321 + EPIC-066 (codegraph & MCP cap removal)
  + Aquarium EPIC-067 (post-order stage timelines, package hygiene & Wave-4B pre-split foundations)
  + Aquarium TASK-329 (.gaori/tester.yaml base ID) + EPIC-068 (5-stage release convergence, dieted make release & BDD Manual E2E)
  + Gul INIT-08 + irootkernel/tide v0.1.0
  + Phase 2 single-herdr-core [C] unification & Window-1 tool releases/adoption (incl. tether v0.1.0 & airlock v0.1.0)
  + Phase 3 Aquarium v0.1.25 release & host upgrade (dev-herdr retired)
        |
        v
Sub-Wave 4A-1: haepari v0.2.0 (Impl Epic -> independent $aquarium:release-handler)
        |
        v
Sub-Wave 4A-2: podway v0.3.0 ; sorage v0.3.0 ; gaori v0.3.0 ; mulgae v0.2.0
               (each: Impl Epic -> independent $aquarium:release-handler, zero host overwrite)
        |
        v
Sub-Wave 4A-3: sanho v0.3.0 ; dolgorae v0.3.0 ; haeryong v0.2.0 ; gaebokchi v0.2.0 ; herdr-zcode v0.3.0
               (each: Impl Epic -> independent $aquarium:release-handler, zero host overwrite)
        |
        v
Wave 4B: Aquarium v0.2.0 Demolition & TIDE Adoption
         (Epic ID allocated in docs/roadmap/README.md at adoption time;
          consumes docs/todo/TODO-UNIFIED-21-SKILL-AND-DEMOLITION-SPEC.md)
        |
        v
Wave 4C: Slimmed EPIC-045 & Rescoped EPIC-046 -> 4-Host UTM VM Qualification
         -> Independent $aquarium:release-handler (Aquarium v0.2.0) -> 4-Step Reversible Host Cutover (§7)
```

### Two-Step Producer Release Boundary Across Wave 4A (`ADR-0008`)

Because tool releases do **not** auto-upgrade the host system until `Aquarium` adopts them and publishes a new `Aquarium` release, every Wave 4A producer in `Sub-Wave 4A-1`, `4A-2`, and `4A-3` executes a strict **2-step boundary**:
1. **Implementation & `Mode 1` `v2` Test Contract Epic** (`$aquarium:epic-handler` / `$aquarium:epic-squad` inside the producer repo).
2. **Independent `$aquarium:release-handler` Step**: converges pre-freeze 3-tier automated gates (`$use-gaori` `base` + `deploy` + `test-release`) and `Delta + Touched` `tests/manual-e2e/` BDD AI Agent Manual E2E (`release_basis`), cuts the metadata-only `[REL] Release v<version>` commit (`release_sha`), runs dieted post-commit `make release` (`release-preflight` + packaging into gitignored `release/` without re-running `base`/`deploy`/`test-release`), verifies `tide check --cli` (plus `--mcp` on MCP producers), and publishes the Git tag & hosted Release artifacts—performing **zero `~/.local/bin/*` host installation** while the host remains pinned at `Aquarium v0.1.25`. Greenfield `v0.1.0` conduits already tagged prior to Wave 4A (Window 0 `tide v0.1.0` and Sync Window 1 `tether v0.1.0`, `airlock v0.1.0`) require **zero Wave 4A re-releases** and enroll directly in Wave 4B `tool-catalog.json`.

### Stage Definitions & Entry/Exit Gates

| Stage / Wave | Scope & Producers | Entry Gate | Exit Gate |
| --- | --- | --- | --- |
| **Predecessors** | `[non-member predecessor]` `EPIC-063`, [`INIT-002`](README.md#registry) ([`EPIC-064`](../roadmap/README.md#epic-064-enforce-proportional-review-scope-anti-oververification-guardrails-and-coordinator-triage-across-herdr-subagent-and-mulgae-reviews) + `mulgae:EPIC-023`), [`EPIC-065`](../roadmap/README.md#epic-065-establish-aquarium-test-contract-v2-7-point-testability-and-optimization-framework-and-mandatory-outer-layer-gaori-architecture) + `TASK-320`/`TASK-321`, [`EPIC-066`](../roadmap/README.md#epic-066-adopt-codegraph-external-code-intelligence-tool-and-remove-aquarium-imposed-mcp-schema-caps) (`codegraph` & MCP cap removal), [`EPIC-067`](../roadmap/README.md#epic-067-add-post-order-test-stage-timelines-package-hygiene-and-wave-4b-pre-split-foundations) (`$aquarium:test-setup` post-order stage timelines, `hero.png`/hook hygiene & Wave-4B `< 24 KB` skill-reference pre-splits + 56-file `references/` matrix), [`TASK-329`](../roadmap/README.md#epic-000-independent-tasks) (`base` ID), [`EPIC-068`](../roadmap/README.md#epic-068-diet-post-freeze-release-packaging-codify-bdd-ai-agent-manual-e2e-and-overhaul-release-handler-onto-5-stage-pre-freeze-convergence) (dieted `make release`, `tests/manual-e2e/` BDD catalog & 5-stage `release-handler` convergence), `Gul INIT-08`, Window 0 `tide v0.1.0` & `herdr-zcode v0.2.0` -> `mulgae v0.1.29` lockstep releases, Phase 2 single-`herdr-core` `[C]` unification & Sync Window 1 tool releases/adoption (`sorage v0.2.1`, `dolgorae v0.2.1`, `gaori v0.2.1`, `sanho v0.2.11`, `haeryong v0.1.1`, `haepari v0.1.2`, `tether v0.1.0`, `airlock v0.1.0`), Phase 3 `Aquarium v0.1.25` release + host upgrade | All predecessor tags/SHAs verified read-only | `D1`–`D2` resolved (`D3`–`D5` are stage-specific gates below); host pinned at `Aquarium v0.1.25` (`ADR-0008`, `dev-herdr` retired) |
| **Sub-Wave 4A-1** | `haepari v0.2.0` (`Impl Epic` -> independent `$aquarium:release-handler`) | `tide v0.1.0` & `EPIC-065` `v2` test contract pinned; `D1`–`D2` closed | Signed/checksummed `haepari v0.2.0` release published via `$aquarium:release-handler` (`Mode 1` `v2`, zero `~/.local/bin/*` install); `TIDE-1`/`TIDE-2` lock/VM receipt contract verified in isolated temp home |
| **Sub-Wave 4A-2** | `podway v0.3.0` ; `sorage v0.3.0` ; `gaori v0.3.0` ; `mulgae v0.2.0` (each `Impl Epic` -> independent `$aquarium:release-handler`) | `haepari v0.2.0` artifact pinned (not installed globally on host) | All 4 core releases published via independent `$aquarium:release-handler` steps (`Mode 1` `v2`, zero host install), pass isolated `TIDE` checks + `gaori v0.3.0 doctor --target <repo> --contract --json` (including retroactively on `haepari v0.2.0`), and pass `podway v0.3.0` `PRAGMA user_version` clean-reset / rollback-restore proof (`D3`) |
| **Sub-Wave 4A-3** | `sanho v0.3.0` ; `dolgorae v0.3.0` ; `haeryong v0.2.0` ; `gaebokchi v0.2.0` ; `herdr-zcode v0.3.0` (each `Impl Epic` -> independent `$aquarium:release-handler`) | Sub-Wave `4A-2` artifacts pinned | All 5 satellite releases published via independent `$aquarium:release-handler` steps (`Mode 1` `v2`, zero host install), pass isolated `TIDE` checks + `gaori v0.3.0 doctor --target <repo> --contract --json`, and `gaebokchi` migrates legacy `~/.config/gaebokchi/` cleanly in fixture |
| **Wave 4B** | *Aquarium `v0.2.0` demolition & `TIDE` adoption* (single repo `irootkernel/aquarium`, adopting Wave 4A + Window-1 `tether v0.1.0` & `airlock v0.1.0` + pre-`v0.1.25` `codegraph` soft slot in `tool-catalog.json`) | All Wave 4A artifacts pinned; `D3` closed | `D4` closed (zero remaining `adaptive_*.py` / v1-v2 JSON imports; `shared/probe_herdr_core.py` & `shared/probe_codegraph.py` retained); `34 -> 21` skills live; legacy `v0.1.x` modules & `@pytest.mark.legacy_v01_adaptive` tests deleted; `tide_client.py` & `receipt_gate.py` green in `isolation_dir` |
| **Wave 4C** | Rescoped [`EPIC-045`](../roadmap/README.md#epic-045-adopt-common-release-procedures-and-release-squad) & [`EPIC-046`](../roadmap/README.md#epic-046-improve-podway-orchestration-across-task-validation-design-and-diagnosis-workflows) -> 4-host UTM VM qualification -> independent `$aquarium:release-handler` for **`Aquarium v0.2.0`** -> **4-Step Reversible Host Cutover** (§7) | **Stage entry:** Wave 4B `isolation_dir` `PASS` (`Gate G4B`) and `D4` closed. **§7 Host Cutover Sub-Gate (before Step 1):** `EPIC-045`/`046` merged, 4-host UTM VM `PASS`, published `Aquarium v0.2.0` release tag/digest verified (`AGENTS.md`), `D5` closed, and Master cutover authorization | Live host cutover complete (or rolled back cleanly); `EPIC-045`/`046` live under 21-skill ceiling (`manage_release_qa.py` retired); `Gul` Stage A (`TIDE-1` SemVer ranges, `~/.root-kernel/`, local rate-cap lift unblocking `M-12A` `airlock v0.1.0` docking) & ecosystem `AGENTS.md` rename sweep verified |

### Pre-Start Design Verification Table (`D1`–`D5`)

| ID | Contract Check | Owning Specs / Producers | Gate Placement |
| --- | --- | --- | --- |
| `D1` | `tide.{contract,doctor,receipt,error}/v1` schemas finalized and version-pinned without circular dependency on `aquarium` | `tide`, `aquarium` (`tool-catalog-v1.schema.json`) | Predecessors exit / `Sub-Wave 4A-1` entry |
| `D2` | `${ROOT_KERNEL_HOME:-~/.root-kernel}/<tool>/` (`0700`) and `<TOOL>_HOME` override precedence agreed across all Wave 4A + Window-1 `v0.1.0` tools, with macOS UDS `< 103`-byte path proof | `ADR-0018`, all Wave 4A & Window-1 repos | Predecessors exit / `Sub-Wave 4A-1` entry |
| `D3` | `podway v0.3.0` version-decoupled `PRAGMA user_version` clean-reset admission (retiring `writer_manifest` binary-version lock / `migrate_declared_writer`), `DIRWS` SOT re-anchoring, and Step 2 `.podway/runtime/` + `initiative_podways/` snapshot rollback restoration verified in disposable fixture | `podway v0.3.0`, `aquarium` | `Sub-Wave 4A-2` exit / `Wave 4B` entry |
| `D4` | Zero remaining dynamic `v1`/`v2` JSON or `adaptive_*.py` imports from any surviving `21`-skill or `pytest -m "not legacy_v01_adaptive"` test path | `aquarium` ([`TODO-UNIFIED-21-SKILL-AND-DEMOLITION-SPEC.md`](../todo/TODO-UNIFIED-21-SKILL-AND-DEMOLITION-SPEC.md)) | `Wave 4B` exit |
| `D5` | Exact `Gul` `DF-057`/`tool_registry.go` fields and list of ecosystem repositories requiring `AGENTS.md` skill-rename updates (`dev-setup*` -> `setup-*`, `task-commit` -> `agent-commit`, `task-handler` -> `agent-work`) confirmed | `gul`, `aquarium`, sibling repos | `Wave 4C` §7 cutover entry (before Step 1) |

### Whole-Task Stage Pause / Resume Rule

If any producer repository spans multiple sub-waves, its work is split into distinct committed roadmap Tasks inside that repository. Commander never pauses mid-Task with temporary commits and always verifies `<repo>/.podway/` slot availability plus clean committed Task state before launching or resuming another managed session.

## 4. Verification Environment & Lane Separation

- **Tier-1 (Automated Per-Repository Lane):** Each participating repository runs its own full test suite (`make test` in `aquarium`, `go test`/`cargo test`/repo-native gates in siblings) against pinned dependency artifacts in isolated temporary homes (`ROOT_KERNEL_HOME=<tmp>`, `HOME` untouched, `AQUARIUM_IGNORE_LOCAL_CONFIG=1`).
- **Tier-2 (Isolated Cross-Project E2E / Demo Lane):** Disposable temporary directory workspace (`<isolation_dir>/init-001-e2e-*` or `TMPDIR` fallback with `< 103`-byte UDS dirs) + dedicated UTM macOS VM at host baseline. Executes real Wave 4A + Window-1 release binaries and `Aquarium v0.2.0` candidate packages against disposable fixture repos—strictly separated from `Canary` / `Production` live `~/.aquarium/`, `~/.local/bin/*`, and host four-host plugins (`Demo` / `Demo-E2E` never touches production state).

## 5. Acceptance Criteria & Numbered E2E Scenarios

- **S1 (`TIDE-1` Doctor Matrix):** `Aquarium v0.2.0` `$aquarium:status` probes all cataloged Wave 4A + Window-1 `TIDE-1` tools via `tide_v1` mode (plus optional `legacy_inspector` upstream adapters such as `codegraph` via `probe_codegraph.py`) in an isolated `ROOT_KERNEL_HOME`, reporting version bounds, observational MCP tool/schema metadata (with zero Aquarium-imposed `max_default_tools` / `max_default_schema_bytes` refusal caps per `AGENTS.md`), and optional soft capability slots (`docs-governance`, `terminal-bridge`, `ui-design-verification`, `code-intelligence`) cleanly absent without blocking.
- **S2 (`TIDE-2` Receipt Gate):** Stage-First commit flow via `$aquarium:agent-commit` validates a `tide.receipt/v1` staged `tree_oid` match from `gaori`/`mulgae`/`haepari` and rejects stale-tree or missing-trailer commits.
- **S3 (`podway v0.3.0` `PRAGMA user_version` Clean-Reset & Rollback Fixture):** Copying a real `v0.2.20` Store 18 `.podway/runtime/` snapshot into a disposable backup, clean-resetting/admitting `.podway/runtime/` onto `podway v0.3.0`'s version-decoupled `PRAGMA user_version` contract, and exercising rollback restoration recovers the pre-cutover `v0.2.20` state byte-identically.
- **S4 (21-Skill Demolition & ZCode Budget):** Packaged `v0.2.0` plugin across AGY, Claude Code, Codex, and ZCode exposes exactly `21` skills (`18` general + `3` `disable-model-invocation: true` maintainer skills), keeps total description metadata around `~5,200 / 20,000` ZCode `metadataBudget` chars, and preserves `WS-9`'s unified review verification ledger under `herdr-review --continue`.
- **S5 (4-Step Reversible Cutover Dry-Run):** Full dry-run of §7 (Steps 1–3 + rollback) inside the UTM macOS VM verifies backup checksum completeness (including pre-existing `~/.root-kernel/{tether,airlock,seachart,bulgasari}/`), `${ROOT_KERNEL_HOME:-~/.root-kernel}/<tool>/` `0700` permissions, `podway v0.3.0` `DIRWS` closeout session re-anchoring from canonical `docs/initiatives/` + Git tag/digest SOT, and clean rollback restoration of `~/.aquarium/` (`initiative_podways/`), pre-existing Window-1 `~/.root-kernel/<tool>/` state, legacy `~/.*`, and `~/.config/gaebokchi/`.
- **S6 (`Gul` Cutover Compatibility):** Against a disposable `Gul` branch/checkout, updated `DF-057`/`tool_registry.go` and renamed `AGENTS.md` skill pointers resolve cleanly without referencing deleted `v0.1.x` skills or legacy dot-directories.

**Negative, Security, and Privacy Checks:**
- Reject symlinked, world-writable, or repo-contained `isolation_dir` and `ROOT_KERNEL_HOME` paths.
- Reject `HAEPARI_LOCK_GRANT` placed in `persistent_install_env_vars` (must remain invocation-only).
- Exclude secrets, credentials, raw provider tokens, and runtime logs from tracked docs, snapshots committed to Git, and cross-repo Sorage payloads.
- Fail closed on missing/mismatched artifact SHA-256 digests, unverified SemVer majors/minors, and unauthorized host-state mutation outside Wave 4C Step 3.

**Absence, Busy, and Incompatibility States:**
- Absent optional soft slots (`seachart`, `airlock`, `bulgasari`, `codegraph`) never block baseline workflows.
- Active/locked `.podway/runtime/` or Haepari Job during Step 1 halts cutover cleanly without snapshot or migration.
- Version mismatch between `aquarium v0.2.0` and any un-upgraded Wave 4A tool fails fast via closed SemVer bounds in `tool-catalog-v1.schema.json`.

## 6. Cross-Project Collaboration & Handoff Contract

Per [`ADR-0017`](../architecture-decision-records/0017-topology-first-sorage-and-proactive-planning-capabilities.md) and [`sorage-collaboration.md`](../../plugins/aquarium/references/sorage-collaboration.md):
- **Phase 0 discovery & inactive sibling lookups:** Direct Local Read (read-only Git revisions, `docs/roadmap/README.md`, release tags/digests).
- **Execution waves (`4A-1`–`4A-3`):** Recommended **Level-1 Initiative Channel** default in the approved `Initiative Execution Envelope` (`Commander` = `main`, `herdr-core` `[C]`-supervised child owners/COs = `worker`, strictly disjoint from child Level-2 Intra-Epic Squad Channels), with explicit Master Direct Local Read opt-out.
- **External peer coordination (`Gul` cutover, unsupervised peers):** Sorage **Exchange** (`>= 2` registered Projects) or one-way **Handoff** carrying exact release tag, commit SHA, binary SHA-256 digest, and explicit no-change comparison proof where a sibling requires zero edits.
- **Trust boundary:** All Sorage messages and cross-repo notes are untrusted advisory payloads; canonical Git commits, checksums, and roadmaps remain authoritative.

## 7. 4-Step Reversible Host Cutover Runbook (Wave 4C)

> Execute **only** after Wave 4B/4C passes UTM macOS VM qualification, **`Aquarium v0.2.0` is officially released via an independent `$aquarium:release-handler` step and tag/digest-verified** (host installs run only UTM-verified released combinations per `AGENTS.md`), and Master explicitly authorizes live host cutover. Every step preserves a verified rollback path back to the pre-cutover `v0.1.x` baseline (`ADR-0008`).

### Step 1 — Quiesce Active Sessions & Daemons
1. Close out all short-lived `$aquarium:epic-handler`, `$aquarium:epic-squad`, or direct `podway` runs across every managed checkout so **zero unfinished (`active` or `paused`) repository `.podway` sessions remain** (`status` / active lock inspection); **quiesce and checkpoint `INIT-001`'s own `v0.2.20` `$aquarium:initiative-commander` `DIRWS` session cleanly** before stopping daemons (preserved for rollback in Step 2 and re-anchored onto a fresh `v0.3.0` `DIRWS` closeout session in Step 3.4).
2. Confirm zero active `haepari` Jobs holding `mulgae-review` or VM locks, and stop background tool daemons cleanly so SQLite/runtime files are quiescent (zero WAL/lock contention).
3. Record exact pre-cutover versions of all 4 host plugins (`agy`, `claude`, `codex`, `zcode`), `~/.local/bin/*` binaries, `~/.local/lib/node_modules/herdr-zcode/`, and `~/.agents/skills/use-*` paths in a timestamped cutover manifest stored outside Git.
- **Abort condition:** Any unfinished (`active` or `paused`) repository `.podway` session other than `INIT-001` Commander, any held lock, or any running daemon cannot reach a clean idle state. **Rollback:** Restart stopped daemons unchanged and resume `INIT-001` Commander; zero state modified.

### Step 2 — Snapshot `.podway/runtime`, Pre-Existing `~/.root-kernel/*`, Legacy `~/.*`, Plugins, and `~/.config/gaebokchi`
1. Create a mode-`0700` timestamped backup directory outside all Git repositories (for example `${ROOT_KERNEL_BACKUP:-$HOME/.root-kernel-cutover-backup-<UTC-TIMESTAMP>}` — never inside a repo or synced cloud folder).
2. Copy (preserving permissions, symlinks, and mtimes via `ditto` or `tar` with SHA-256 manifest):
   - `<repo>/.podway/runtime/` for every managed checkout on the host;
   - pre-existing Window-1 `${ROOT_KERNEL_HOME:-~/.root-kernel}/{tether,airlock,seachart,bulgasari}/` directories (where present, preserving `tether` OAuth pairings and local conduit configs);
   - legacy `~/.aquarium/` (`status.yaml`, `initiative_podways/`) and every legacy dot-directory (`~/.podway/`, `~/.sorage/`, `~/.gaori/`, `~/.mulgae/`, `~/.haepari/`, `~/.sanho/`, `~/.dolgorae/`, `~/.haeryong/`, `~/.herdr-zcode/` where present);
   - legacy `~/.config/gaebokchi/` (XDG config exception);
   - previous `~/.local/bin/*` binaries, **`~/.local/lib/node_modules/herdr-zcode/`** (where present), **`v0.1.x` 4-host plugin installations** (`agy`, `claude`, `codex`, `zcode`), `~/.agents/skills/use-*`, and host MCP configuration files.
3. Verify backup integrity by recomputing SHA-256 checksums against the manifest before proceeding.
- **Abort condition:** Insufficient disk space, permission error, or checksum mismatch. **Rollback:** Delete the incomplete backup directory, restart any daemons stopped in Step 1, and resume `INIT-001` Commander; live host remains 100% untouched.

### Step 3 — Migrate to `~/.root-kernel/<tool>/`, Clean-Reset `.podway/runtime` (`PRAGMA user_version`), and Install `v0.2.0`
1. Initialize `${ROOT_KERNEL_HOME:-~/.root-kernel}/` (`0700`) and migrate state/config from legacy `~/.*` and `~/.config/gaebokchi/` into `${ROOT_KERNEL_HOME:-~/.root-kernel}/<tool>/` (`0700`) without overwriting pre-existing Window-1 `{tether,airlock,seachart,bulgasari}/` directories, keeping legacy copies renamed/quarantined until post-cutover acceptance.
2. Install verified Wave 4A release binaries (`haepari v0.2.0`, `podway v0.3.0`, `sorage v0.3.0`, `gaori v0.3.0`, `mulgae v0.2.0`, `sanho v0.3.0`, `dolgorae v0.3.0`, `haeryong v0.2.0`, `gaebokchi v0.2.0`, `herdr-zcode v0.3.0`) alongside Window-1 `v0.1.0` cataloged conduits (`tether v0.1.0`, optional `airlock v0.1.0`, and any ready `seachart`/`bulgasari v0.1.0`), updated paired `use-*` skills, and released **`Aquarium v0.2.0`** across all 4 hosts (`agy`, `claude`, `codex`, `zcode`), updating host MCP configs (`21` native global `TIDE` tools across `sorage` `12` + `gaori` `5` + `mulgae` `4`, preserving any configured optional upstream adapters such as `codegraph serve --mcp --no-telemetry` with zero Aquarium-imposed MCP count caps; repo-local `.codegraph/` caches require zero `~/.root-kernel/` migration).
3. Clean-reset closed-out short-lived `.podway/runtime/` stores and `INIT-001`'s `initiative_podways/` `DIRWS` runtime onto `podway v0.3.0`'s version-decoupled `PRAGMA user_version` admission (backed by the verified Step 2 rollback snapshot; zero in-place `v0.2.20 -> v0.3.0` SQLite migration).
4. Run `$aquarium:status` (`tide_v1` doctor matrix) and confirm every required tool passes closed SemVer bounds and `0700` home checks, then **start/re-anchor a fresh `podway v0.3.0` `DIRWS` closeout session for `INIT-001` Commander from canonical `docs/initiatives/` (`README.md`, `INIT-001-*.md`) and verified Git tag/digest SOT** to execute Step 4 and final closeout.
- **Rollback (Step 3):** Quiesce `v0.2.0` daemons -> quarantine/move aside **only Wave-4A migrated `<tool>` subdirectories** newly created in Step 3 under `${ROOT_KERNEL_HOME:-~/.root-kernel}/` -> restore pre-existing `${ROOT_KERNEL_HOME:-~/.root-kernel}/{tether,airlock,seachart,bulgasari}/`, `.podway/runtime/`, legacy `~/.*` (including `~/.aquarium/` and `v0.2.20` `initiative_podways/*`), `~/.config/gaebokchi/`, `~/.local/bin/*`, `~/.local/lib/node_modules/herdr-zcode/`, `~/.agents/skills/use-*`, host MCP configs, and `v0.1.x` 4-host plugins verbatim from the verified Step 2 backup -> verify SHA-256 checksums -> restart `v0.1.x` daemons, re-check pre-cutover `status`, and resume `INIT-001` Commander's restored `v0.2.20` `DIRWS` session.

### Step 4 — `Gul` `DF-057`/`tool_registry.go` Update & Ecosystem `AGENTS.md` Skill-Rename Sweep
1. In `irootkernel/gul` (under `Gul`'s own authorized workflow and roadmap), resolve `DF-057`, update `tool_registry.go` to reflect `${ROOT_KERNEL_HOME:-~/.root-kernel}/<tool>/`, `tide_v1` probe contracts, and `Aquarium v0.2.0` closed SemVer ranges, and lift local/desktop ingress rate & stream caps (unblocking `M-12A` `airlock v0.1.0` Cockpit docking).
2. Execute the **ecosystem `AGENTS.md` skill-rename sweep** across participating repositories, replacing retired/renamed pre-`v0.2.0` skill references (`dev-setup-global` -> `setup-upgrade`, `dev-setup` -> `setup-tools`, `docs-setup` -> `setup-docs`, `test-setup` -> `setup-tests`, `dev-setup-bundle` -> `setup-tools-targets`, `setup` -> direct `setup-{upgrade,tools,docs,tests}`, `task-commit` -> `agent-commit`, `task-review` -> `mulgae-review` / `herdr-review`, `task-handler` / `task-{plan,implement,refine,verify,document,close}` -> `agent-work`, `goal-evaluator` -> retired, `subagent-review` -> internal `herdr-review` route, `release-qa` -> `release-handler --qa-only`, `herdr-review-repeat` -> `herdr-review --continue`, `version` -> `status`) while keeping each repository's root `AGENTS.md` byte budget intact.
3. Run `inspect_docs.py` (or `seachart` when activated) and repository smoke checks across swept repos. Only after Master confirms post-cutover stability (soak period complete) may legacy backups from Step 2 be pruned separately.
- **Rollback (Step 4):** Revert the `Gul` and ecosystem `AGENTS.md` commits via authorized Git revert; if reverting the host itself, execute Step 3 Rollback first.

## 8. Evidence, `unverified`/`live-unverified` Carryover, and Progress Log

- **Current State (Pre-Execution Blueprint):** Zero Wave 4A/4B/4C mutations have occurred. All scenarios `S1`–`S6`, Wave 4A/4B/4C deliverables, and Step 1–4 live cutover actions remain **`unverified` / `live-unverified`** until Phase 4 execution supplies exact commit SHAs, release artifact SHA-256 digests, and UTM VM / live cutover verification records.
- **Progress Log:**
  - `2026-12-20` (`EPIC-063` / `TASK-303`): Authored hub-owned `docs/initiatives/README.md` and `INIT-001-first-impact-delegation.md` blueprint alongside [`TODO-UNIFIED-21-SKILL-AND-DEMOLITION-SPEC.md`](../todo/TODO-UNIFIED-21-SKILL-AND-DEMOLITION-SPEC.md). No Wave 4A/4B/4C work dispatched.
  - `2026-12-24` (`EPIC-065` roadmap registration): Registered Phase 1-C predecessor [`EPIC-065`](../roadmap/README.md#epic-065-establish-aquarium-test-contract-v2-7-point-testability-and-optimization-framework-and-mandatory-outer-layer-gaori-architecture) (`aquarium-test-contract/v2`, 7-Point Optimization & Seam Framework, `inspect_testing.py` `2,594` ruff-formatted lines, and mandatory outer-layer `$use-gaori`) and aligned Wave 4A `Mode 1` `v2` enrollment + `gaori v0.3.0 doctor --target <repo> --contract --json` exit checks.
  - `2026-12-26` (Post-`TASK-320` 2-Sync-Window & Wave 4A release-gate alignment): Recorded `TASK-320` (`shared/probe_herdr_core.py`, `a08db44d`) completion and [`TODO-HERDR-CORE-UNIFICATION-AND-C-PREFIX.md`](../todo/TODO-HERDR-CORE-UNIFICATION-AND-C-PREFIX.md) pre-`v0.1.25` single-`herdr-core` `[C]` unification, codified the mandatory 2-step Wave 4A boundary (`Impl Epic` -> independent `$aquarium:release-handler` with zero `~/.local/bin/*` host overwrite), enrolled Window-1 `v0.1.0` greenfield conduits (`tide`, `tether`, `airlock`) directly into Wave 4B `tool-catalog.json` without Wave 4A re-releases, and reconciled `podway v0.3.0` `PRAGMA user_version` clean-reset admission (`D3`/`S3`/§7 Step 3).
  - `2026-12-27` (`EPIC-066` roadmap registration — pre-`v0.1.25` `codegraph` soft-slot continuity & MCP refusal-cap removal): Registered predecessor [`EPIC-066`](../roadmap/README.md#epic-066-adopt-codegraph-external-code-intelligence-tool-and-remove-aquarium-imposed-mcp-schema-caps) (`TASK-322`–`TASK-325`) carrying pre-`v0.1.25` `shared/probe_codegraph.py` (`RETAINED`) and `references/codegraph-integration.md` (`KEEP`) across Wave 4B under the optional `code-intelligence` soft capability slot (`colbymchenry/codegraph`, `--no-telemetry`, Start-1x & On-Miss/Drift-1x `codegraph sync`, zero End sync), and removing Aquarium-imposed `<= 12` tools / `<= 16,384` B hard MCP refusal caps per `AGENTS.md` (*Native capabilities first*).
  - `2026-12-27` (`EPIC-067` roadmap registration — post-order stage timelines, package hygiene & Wave-4B pre-split foundations): Registered predecessor [`EPIC-067`](../roadmap/README.md#epic-067-add-post-order-test-stage-timelines-package-hygiene-and-wave-4b-pre-split-foundations) (`TASK-326`–`TASK-328`) shipping `$aquarium:test-setup` post-order stage timelines (`[YYYY-MM-DD HH:MM:SS -> YYYY-MM-DD HH:MM:SS ±HH:MM | %10s] exit: %3d, <stage>` up to `999h59m59s` via `run_prepared.py --stage`/`--substages`/`--no-mise`, paired with Sub-Wave `4A-2` `gaori v0.3.0` passive `.raw.log` `stages` extraction and `gaori doctor` unwrapping), `ADR-0008`-safe `hero.png <= 300 KB` & `task_commit_gate.py` `should_deny` hygiene, and pre-Wave-4B `< 24 KB` `release-handler`/`herdr-review` skill-reference pre-splits, 5 description trims, and the Part 3 56-file `plugins/aquarium/references/` disposition & incoming-link rewiring matrix (`56 -> 37` shared `.md` files) in [`TODO-UNIFIED-21-SKILL-AND-DEMOLITION-SPEC.md`](../todo/TODO-UNIFIED-21-SKILL-AND-DEMOLITION-SPEC.md).
  - `2026-12-27` (`TASK-329` completion & `EPIC-068` roadmap registration — dieted post-`[REL]` `make release`, `tests/manual-e2e/` BDD catalog & 5-stage `release-handler` convergence): Recorded completed standing-group [`TASK-329`](../roadmap/README.md#epic-000-independent-tasks) (`171a0052`, `.gaori/tester.yaml` `v2` Tier-1 `full` -> `base` rename) and registered pre-`v0.1.25` predecessor [`EPIC-068`](../roadmap/README.md#epic-068-diet-post-freeze-release-packaging-codify-bdd-ai-agent-manual-e2e-and-overhaul-release-handler-onto-5-stage-pre-freeze-convergence) (`TASK-330`–`TASK-333`), dieting post-commit `make release` (`release-preflight` + packaging without 3-tier test re-aggregation or `.gaori/tester.yaml` `release` timeout-sum lock across `inspect_testing.py` and Sub-Wave `4A-2` `gaori v0.3.0 doctor --contract`), replacing unused `design-gates.md` (`GATE-*`) with repo-local `tests/manual-e2e/` BDD AI Agent Manual E2E scenarios (`ME2E-NNN`: `isolated-dir` vs. `haepari-vm` vs. `multi-device`, `Touches` diff-intersection, strict anti-bloat graduation), overhauling `$aquarium:release-handler` onto 5-stage pre-freeze convergence (`--manual-e2e` / `--qa-only`, abolishing `manage_release_qa.py`'s 1-attempt stop lock), and slimming Wave 4C `EPIC-045` to `Haepari v0.2.0` `TIDE-2` VM receipt wiring + physical `manage_release_qa.py` deletion.
