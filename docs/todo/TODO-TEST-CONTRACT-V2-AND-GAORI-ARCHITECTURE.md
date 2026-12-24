# Adopted Roadmap Work Dossier: Aquarium Test Contract v2, 7-Point Testability and Optimization Framework, and Mandatory Outer-Layer Gaori Architecture

- **Roadmap Authority:** [`docs/roadmap/README.md`](../roadmap/README.md) (sole owner of Epic/Task IDs, ordering, dependencies, and lifecycle status)
- **Sole Consumer Epic:** [`EPIC-065`](../roadmap/README.md#epic-065-establish-aquarium-test-contract-v2-7-point-testability-and-optimization-framework-and-mandatory-outer-layer-gaori-architecture) (`TASK-315` through `TASK-319`)
- **Dossier Index:** [`docs/todo/README.md`](README.md)
- **Target Release Classification:** **Breaking Change** for `Aquarium v0.1.25` (pre-`TIDE` Phase 1-C / Stage A under [`docs/ops/release-policy.md`](../ops/release-policy.md); requires dedicated UTM macOS VM qualification on `SUITE=project-setup` prior to `v0.1.25` publication)
- **Downstream Initiative Consumer:** [`INIT-001`](../initiatives/INIT-001-first-impact-delegation.md) (`Aquarium v0.2.0` *First Impact* — Wave 4A `Mode 1` 10-producer rollout + `gaori v0.3.0 doctor --target <repo> --contract --json` & Wave 4B [`TODO-UNIFIED-21-SKILL-AND-DEMOLITION-SPEC.md`](TODO-UNIFIED-21-SKILL-AND-DEMOLITION-SPEC.md) `$aquarium:setup-tests` + `receipt_gate.py`)

> **Temporary Execution SOT & Non-Authority Notice:** This dossier temporarily owns the detailed engineering specification, normative rule matrix (`AQTEST-001`..`AQTEST-015`), 7-Point Testability & Optimization Framework, per-task checklists, codebase-verified refinements, implementation traps, and acceptance evidence contract for [`EPIC-065`](../roadmap/README.md#epic-065-establish-aquarium-test-contract-v2-7-point-testability-and-optimization-framework-and-mandatory-outer-layer-gaori-architecture) per [`epic-execution-sot.md`](../../plugins/aquarium/references/epic-execution-sot.md). It is **not** a second lifecycle authority (`docs/roadmap/README.md` alone owns status), is **100% self-contained in-repository** (requiring zero external non-Git candidate files during execution), and grants **zero** authority to mutate host `~/.local/bin/*`, `~/.aquarium/`, installed `v0.1.24` four-host plugins, or sibling repositories ([`ADR-0008`](../architecture-decision-records/0008-separate-development-and-production-environments.md)). At `EPIC-065` closeout, remaining durable contracts are promoted to canonical AS-IS owners, `EPIC-065`'s `Detailed SOT` link is replaced with `Canonical Outcomes`, and this file plus its [`docs/todo/README.md`](README.md) entries are retired under Master's closeout deletion approval.

---

## 1. Problem Diagnosis, Audited `v1` Loopholes, and Two-Stage Split

### 1.1 Seven Audited Structural Loopholes in `aquarium-test-contract/v1`

Cross-ecosystem audit across Root Kernel repositories (Go, Rust, Python, TypeScript/Bun, Dart/Flutter, and game server/client stacks) identified seven structural loopholes in `aquarium-test-contract/v1`:

1. **Unbounded Per-Test Rebuilds & Missing Fixture Reuse Rules in `Integration` & `E2E`:** `v1` lacked rules forbidding per-test binary compilation (`go build`/`cargo build`), repeated template-repo/DB bootstrap, fixed `sleep` polling, or external network leakage—allowing `Integration` and `E2E` suites to repeat expensive setup hundreds of times.
2. **Closed Production Composition Roots Forcing Subprocess/E2E Bloat:** `v1` treated production source code as off-limits during test audits. When entrypoints hardwired external clients/daemons/DBs, mutated global `env`/`cwd`/singletons, read host `PATH`/`$HOME`/`/tmp` in lower adapters, eagerly recompiled schemas/templates on every invocation, or hardcoded retry/polling `sleep` intervals, suites piled on slow subprocess E2E tests and brittle call-order Mocks instead of opening narrow, backward-compatible production Testability Seams.
3. **Brittle Prose / Document String-Matching Tests Masquerading as Behavioral Coverage:** Tests asserted substring, regex, or line-order matches against `docs/`, `README.md`, CLI help prose, `Makefile` recipe text, or source comments—breaking on harmless wording edits while proving zero runtime behavior.
4. **Sporadic/Flaky Harness Defects & Immediate Post-Failure Artifact Deletion:** Failing tests wiped `TempDir` sandboxes and diagnostic logs before exit, making race/lock/IPC failures difficult to triage post-mortem without blind re-runs.
5. **Ad-Hoc `test-offline` & Legacy `make dist*` Splits Instead of Three Disjoint Lifecycle Verification Tiers (`test` / `test-deploy` / `test-release`) + Unified `make release`:** Repositories invented `make test-offline` and buried duplicate static/fuzz/qualification checks inside `make dist` / `make dist-preflight` / `make release-prepare`. Bundling long-horizon scale/soak benchmarks and live online advisory checks into `make test-deploy` made Epic/Initiative closeout slow, whereas `make dist` conflated pre-commit release verification with clean-tree archive packaging.
6. **Dual Make/Bun Aggregate Ownership & Missing E2E Sub-Layer Split:** `Profile: typescript-bun` allowed `package.json` `scripts.test` to own aggregate orchestration instead of root `Makefile`, multi-surface products lacked standardized `test-e2e-system` and `test-e2e-ui` sub-targets, and [`inspect_testing.py`](../../plugins/aquarium/skills/test-setup/scripts/inspect_testing.py) (`stage_commands()`) could not follow 1-level `$(MAKE)` sub-target delegation for framework/parser inference.
7. **Optional Gaori Treatment, Incomplete Parser Inference & Disconnected Feedback Loop:** `.gaori/tester.yaml` was optional, `stage_output_parser()` omitted standard Go `testing` (`go-test`) and `playwright` and failed to unwrap `run_prepared.py` / `mise exec -- [env ...]`, command IDs were unstandardized (`test-unit` vs `integration` vs `unit`), workflows allowed raw `make` execution without accumulating Gaori run history, and `$aquarium:status` provided no cross-repo visibility into `v2` or Gaori adoption.

### 1.2 Two-Stage Execution Split (`Stage A` in `EPIC-065` vs. `Stage B` in `INIT-001` Wave 4A/4B)

| Surface | **Stage A — Pre-`v0.1.25` in `irootkernel/aquarium` (`EPIC-065`)** | **Stage B — [`INIT-001`](../initiatives/INIT-001-first-impact-delegation.md) Wave 4A (`gaori v0.3.0`) & Wave 4B (`Aquarium v0.2.0`)** |
| --- | --- | --- |
| **Test Contract & Skill Identity** | Ship `Contract: aquarium-test-contract/v2` (`AQTEST-001`..`015`: 3 disjoint test tiers + `make release` + total `dist*`/`test-offline`/`typescript-bun` ban) and the 7-Point Optimization & Seam Audit (`references/optimization-and-seams.md`) in `$aquarium:test-setup`. | Rename `$aquarium:test-setup` -> **`$aquarium:setup-tests`** ([`TODO-UNIFIED-21-SKILL-AND-DEMOLITION-SPEC.md`](TODO-UNIFIED-21-SKILL-AND-DEMOLITION-SPEC.md)); update ecosystem `AGENTS.md` pointers during Wave 4C Step 4 sweep. |
| **Static Contract & Anti-Pattern Inspector** | Keep `inspect_testing.py` slim (`<= 2,600`L, `aquarium-test-setup-inspection.v2`, stdlib-only `python3 -I`, preserving `ERROR_SCHEMA_VERSION` `.v1`) by retiring `typescript-bun` branches and adding 3-tier disjointness, `dist*`/`test-offline` prohibition, `go-test`/`playwright` + `run_prepared.py` unwrapping, `.gaori/tester.yaml` `version: 2` validation, and a non-blocking layer file-count `pyramid_summary` (keeping test-body `rg` regex recipes in `Mode 2` `references/optimization-and-seams.md`). | `gaori v0.3.0` implements `AQTEST-001`..`015` structural checks natively in Go via `gaori doctor [-C\|--target <repo>] --contract --json` (`tide.doctor/v1`); `$aquarium:setup-tests` delegates primary diagnosis to `gaori doctor` via `tide_client.py`. |
| **Outer-Layer Gaori & 3-Tier Lifecycle Gates** | Enforce `$use-gaori` execution on `v2` repos: everyday `task-verify` loops run **`full`** / stage IDs; **`epic-validator`** and **`initiative-commander`** require **`full`** + **`deploy`**; **`release-handler`/`release-qa`** requires **`full`** + **`deploy`** + **`test-release`** pre-QA and invokes **`make release`** (`release-preflight` + packaging into `RELEASE_DIR`) where packaged artifacts ship. | `gaori v0.3.0` trims MCP `10 -> 5` (`start_configured_run`) and emits untracked-clean `git-staged` `tide.receipt/v1`; `receipt_gate.py` enforces `full`, `deploy`, and `test-release` receipts at task, Epic/Initiative, and release boundaries. |
| **Statistics Feedback Loop (`runs stats`)** | Default re-audits and planning enrichment to CLI `gaori --json --repo <root> runs stats <id>` (R1-07 I4 dual-read, `<= 5s` non-blocking advisory lookup; informational runtime observation only, zero wall-clock pass/fail gates). | Anticipates `get_command_stats` MCP removal in `gaori v0.3.0` with zero rework (and layers cleanly under post-Wave-4A `gaori v0.4.0` `.gaori/stats/rollup.v1.jsonl`). |
| **`$aquarium:status` Adoption Visibility** | Extend [`plugins/aquarium/skills/status/SKILL.md`](../../plugins/aquarium/skills/status/SKILL.md) to append a read-only, symlink-safe per-repo table (`test_contract`: `v2`\|`v1`\|`absent`, `gaori_tester_config`: `present`\|`absent`) for `present` roots **without** touching `tools/aquarium-status/*.py` (`ADR-0008` preserved). | `$aquarium:status` switches to `tide_client.py` + `tool-catalog-v1.schema.json` under `~/.root-kernel/aquarium/status.yaml`, surfacing `gaori doctor --target <repo> --contract --json` readiness natively. |
| **Newcomer Tool Slots (`seachart`, `bulgasari`)** | Standardize sole root `Makefile` `test-prepare`, `test-deploy`, `test-release`, `release`, and optional `test-e2e-ui` / `.gaori/tester.yaml` `e2e-ui`, `deploy` & `test-release` slots now. | `seachart check` plugs into `test-prepare`; `bulgasari` UI critique/replay/golden/parity suites plug into `test-e2e-ui`, `test-deploy-e2e`, and `test-release`. |

---

## 2. Hard Architectural Invariants & Release-Policy Envelope

1. **Invariant I1 — Zero Gaori Inside `Makefile` Recipes:**
   - Throughout Stage A (`EPIC-065`) and Wave 4A (`gaori v0.3.0`), `Makefile` targets (`test`, `test-prepare`, `test-unit`, `test-int`, `test-e2e`, `test-e2e-system`, `test-e2e-ui`, `test-deploy`, `test-deploy-unit`, `test-deploy-int`, `test-deploy-e2e`, `test-release`, `release-preflight`, `release`) invoke native language toolchains/guards directly and **never** embed `gaori` commands inside Make recipes. Gaori operates strictly as the **outer execution & statistics layer** (`.gaori/tester.yaml` wrapping `["make", "<target>"]` + Aquarium workflows invoking `$use-gaori` and CLI `gaori runs stats`).
2. **Invariant I2 — `ADR-0008` Host-Pinned Development & `tools/aquarium-status/*` Byte-Lock:**
   - `EPIC-065` **must not** modify any file in `plugins/aquarium/tools/aquarium-status/*.py` (`source_sha256` in [`install.py`](../../plugins/aquarium/tools/aquarium-status/install.py)), `tools/aquarium-python/runtime.py`, any of the `23` shipped Podway `v3` YAMLs (`10` managed + `13` reusable), `9` reusable JSONs, `known-sources-v3.json`, `procedure-binding-v3.schema.json`, `34` skill directory names, `4` host plugin manifests (`0.1.24`), or `hooks/*`.
   - Zero writes to `~/.local/bin/*`, `~/.aquarium/`, installed four-host plugins, or sibling repositories.
3. **Invariant I3 — Python Slimming (`inspect_testing.py <= 2,600` Lines, Stdlib-Only `python3 -I`):**
   - Retiring `typescript-bun` branches in [`inspect_testing.py`](../../plugins/aquarium/skills/test-setup/scripts/inspect_testing.py) (`2,627` lines at `HEAD=58939446`) must keep the script at or below **`<= 2,600` physical lines**, using only Python standard library modules under isolated `python3 -I` (zero `PyYAML` import) and executing **zero** target-repository code or tools.
4. **Invariant I4 — Zero Quantitative Wall-Clock Gates & `tests/run_prepared.py` Byte-Parity:**
   - Never embed `p95`/`p50` ceilings, hard second thresholds, or `%` speedup targets as test assertions or pass/fail gates; record runtimes solely as informational observations via Gaori `runs stats`.
   - [`plugins/aquarium/skills/test-setup/scripts/run_prepared.py`](../../plugins/aquarium/skills/test-setup/scripts/run_prepared.py) and `tests/run_prepared.py` must remain **100% byte-identical**.

**Breaking Change Classification ([`docs/ops/release-policy.md`](../ops/release-policy.md)):**
`EPIC-065` is an intentional **Breaking Change** for `v0.1.25`: repositories running `$aquarium:test-setup` adopt `aquarium-test-contract/v2`, declare three disjoint verification gates (`make test`, `make test-deploy`, `make test-release`) plus `make release` where packaged artifacts ship, retire `aquarium-test-contract/v1`, `Profile: typescript-bun`, `test-offline`/`test-online`, and all `dist*`/`DIST_DIR` targets/terminology, track `.gaori/tester.yaml` (`version: 2`, 7 canonical short IDs + conditional `release`) and `.gitignore` (`/release/`, `!.gaori/tester.yaml`), and run verification fail-closed via `$use-gaori`. Pre-release qualification for `v0.1.25` therefore requires dedicated UTM macOS VM verification on `SUITE=project-setup`.

---

## 3. Normative `aquarium-test-contract/v2` Specification (`AQTEST-001`..`AQTEST-015`)

`aquarium-test-contract/v2` separates verification along **Two Orthogonal Axes**:
1. **Axis 1 — Isolation & Boundary Tier (`prepare -> unit -> int -> e2e`)**: Governs what external/OS/storage boundaries a test may touch.
2. **Axis 2 — Execution Cadence, Weight & Release Packaging (`make test` vs. `make test-deploy` vs. `make test-release`, plus `make release`)**:
   - **`make test`** (*Everyday Development & Task Gate*): Fast, strictly offline (`NO_NETWORK_ENV`), read-only `prepare -> unit -> int -> e2e` inner loop; zero-config and dirty/staged-worktree-safe.
   - **`make test-deploy`** (*Epic & Initiative Closeout Gate*): Medium-weight, zero-config, dirty/staged-worktree-safe verification (bounded fuzzing, negative contract sentinels, crash/fault/race suites, `--release` binary conformance, cross-tool host compatibility, extended multi-turn workflows) free of multi-hour soak/scale suites.
   - **`make test-release`** (*Version-Release Verification Gate*): Long-horizon scale & soak benchmarks, live online advisory/dependency audits (e.g., online `cargo deny check`), and release-only qualification matrices—strictly disjoint from `test` and `test-deploy` while keeping the Git worktree untracked-clean (`TIDE-2` receipt-safe).
   - **`make release`** (*Unified Clean-Tree Release Packaging Entrypoint, replacing `make dist*`*): Runs `release-preflight` (clean committed Git tree, published `CHANGELOG.md` without `Unreleased`, version tag parity) -> `make test` -> `make test-deploy` -> `make test-release`, then builds, packages into gitignored **`RELEASE_DIR ?= release`** (`/release/`), qualifies the packaged bundle/app/archive, and verifies release handoffs.

Every enrolled or upgraded repository records `Contract: aquarium-test-contract/v2` and `Profile: make` (or `Profile: polyglot-make`) in root `TESTING.md`. `Profile: typescript-bun`, `test-offline` / `test-online`, and all **`dist*` targets, variables, directories, and terminology (`make dist`, `make dist-patch`, `make dist-preflight`, `make patch-release-preflight`, `make release-prepare`, `DIST_DIR`, `/dist/`)** are permanently retired and prohibited without waiver.

### 3.1 Complete `AQTEST-001`..`AQTEST-015` Rule Matrix

| Rule ID | Title | Normative `v2` Requirement | Waivable? |
| --- | --- | --- | --- |
| **`AQTEST-001`** | Orthogonal Three-Tier Root `Makefile`, Unified `make release` & `dist*` / `test-offline` Ban | Root `Makefile` is the sole top-level test and release orchestration authority across all languages (including TypeScript/Bun, Dart/Flutter, and polyglot repos) and declares `.PHONY` targets `test`, `test-prepare`, `test-unit`, `test-int`, `test-e2e`, **`test-deploy`**, and **`test-release`** (plus **`release`** and **`release-preflight`**, and optional `release-patch` / `release-patch-preflight`, on every repository producing distributable binaries, archives, `.app` bundles, or plugin packages). `package.json` scripts may serve only as leaf runners invoked by Make (or forward `"test": "make test"` upward). Legacy targets/variables **`test-offline`**, **`test-online`**, **`dist`**, **`dist-patch`**, **`dist-preflight`**, **`patch-release-preflight`**, **`release-prepare`**, and **`DIST_DIR`** are **prohibited** (use `RELEASE_DIR ?= release` gitignored at `/release/`; tracked contract/schema files belong under `contracts/`, never `release/`). `make test`, `make test-deploy`, and `make test-release` **must be pairwise disjoint**; `make test` and `make test-deploy` must run **zero-config** and tolerate dirty/staged pre-commit worktrees. `Makefile` recipes must never invoke `gaori`. | **No** |
| **`AQTEST-002`** | `.NOTPARALLEL:` Zero-Prerequisite Fail-Fast Aggregates | Root `Makefile` declares **`.NOTPARALLEL:`** so top-level Make stages never overlap under `make -j` (child test runners parallelize internally). Aggregate gates (`test`, `test-e2e` when split, `test-deploy` when split, `test-release` when split, `release`, and `release-patch`) declare **zero Make prerequisites** and invoke sub-stages solely via plain recursive lines (`@$(MAKE) --no-print-directory <sub-stage>`) in strict `prepare -> unit -> int -> e2e`, `unit -> int -> e2e`, and `release-preflight -> test -> test-deploy -> test-release -> package/verify` order, forbidding `-` error-ignore prefixes, `|| true` suppression, cycles, or stage re-entry. | **No** |
| **`AQTEST-003`** | Strictly Read-Only, All-Tag Hermetic `test-prepare` | `test-prepare` is **strictly read-only on tracked files** (`git status --porcelain` unchanged: use `ruff format --check`, `gofmt -l`, `cargo fmt --all -- --check`, and in-memory codegen/checksum drift checks rather than mutating `make fmt` / `make generate`), never downloads runtimes/packages/browsers, **vets/typechecks every build tag, feature flag, `deploy`-tier, and `test-release`-tier test target** so gated suites cannot suffer silent compile rot, and verifies structural guards (`git --no-pager diff --check`, full-repo Markdown relative-link path reachability across `AGENTS.md`/`README.md`/`TESTING.md`/`docs/**`/`skills/**`, `#heading-anchor` verification whenever `seachart check` or an existing repo anchor checker is present, and `run_prepared.py` `mise` preflight). | **No** |
| **`AQTEST-004`** | Pure In-Memory `Unit` Isolation & `NO_NETWORK_ENV` (`test-unit` & `test-deploy-unit`) | `Unit` exercises domain invariants, parsers/validators, state transitions, policy branches, CLI grammar/rendering over in-memory host fakes, bounded offline fuzzing, and isolated adapter logic in-memory without external daemons, disk databases, sockets, real providers, or product binary subprocesses—enforcing language-level **`NO_NETWORK_ENV`** (`GOPROXY=off GOSUMDB=off`, `CARGO_NET_OFFLINE=true --locked`, `cargo deny --offline check`, `GIT_TERMINAL_PROMPT=0 GIT_ALLOW_PROTOCOL=file`, `PIP_NO_INDEX=1`, `PYTEST_DISABLE_PLUGIN_AUTOLOAD=1`, `NPM_CONFIG_OFFLINE=true`, `--no-install`). | Narrow `tmp_path` OS fixture waiver only (`AQ-WAIVER-*`) |
| **`AQTEST-005`** | Local-Boundary `Integration`, `:memory:` Default & 1x Fixture Reuse (`test-int` & `test-deploy-int`) | `Integration` verifies multi-component composition across normal flow and core fault/recovery (Edge / Fail-closed) scenarios under **`NO_NETWORK_ENV`** (zero external network, zero live LLM/paid APIs). Multi-component wiring **defaults to in-memory ports and pre-bootstrapped `:memory:` SQLite cloning**, reserving real local filesystem/WAL/lock (`O_NOFOLLOW`, `flock`, `fsync`), local `< 103`-byte UDS/IPC socket fixtures, and local helper-process/signal/failpoint fixtures **strictly for explicit physical-adapter contracts documented in `TESTING.md`**. Immutable assets, template repos/DBs, and parameterized Fake binaries **must be created/compiled once per suite and reused**, isolating only mutable state per test. | **No** |
| **`AQTEST-006`** | High-Signal `E2E`, AI-Harness Live-Provider Split, `test-release` Soak/Online Tier & Installed-Binary Parity | `E2E` exercises 1x-per-suite built production artifacts in real runtimes (OS subprocesses/PTYs/signals/VMs, disposable non-production test DBs, UI automation, live providers) across minimal high-signal Happy Paths + true boundary/permission/timeout/recovery Edge Cases, never touching user-global state or production accounts. Pure offline helper assertions move to `Unit`. **Three-Tier Weight & Online Split**: Keep minimal primary smoke probes in `test-e2e`; place medium-weight multi-turn workflows, `--release` binary conformance, and host cross-binary compatibility in `test-deploy-e2e` (or `test-deploy`); and place long-horizon multi-process scale/WAL soak benchmarks, live online advisory checks (`cargo deny check`), and release-only paid-provider/platform matrices in **`test-release`**. Repos supporting **`*_TEST_INSTALLED_BINARY`** sealed-binary runs in compiler-free VM guests must honor that override identically across `test-e2e`, `test-e2e-system`, `test-deploy-e2e`, and `test-release`. | **No** |
| **`AQTEST-007`** | Evidence-Backed `not applicable` & Zero Silent Skips | Missing prerequisites fail the stage; unconditional skips or silent empty targets are defects. A stage (including `test-int`, `test-e2e`, `test-deploy`, or `test-release`—plus `release` on non-packaged repositories—when no distinct workload exists for that tier) may emit `not applicable` and exit `0` **only** when the repository structurally lacks that boundary/workload and `TESTING.md` documents concrete proof. | **No** |
| **`AQTEST-008`** | Toolchain & Package-Manager Pinning | Pin package managers and lockfiles (`bun.lock` + `packageManager` for TS, `go.mod`/`go.sum` with `GOPROXY=off`, `Cargo.lock` `--locked` + `CARGO_NET_OFFLINE=true`, `.venv` `requirements.txt`/`pyproject.toml`). Only pre-existing npm/pnpm/Yarn lockfiles or non-Python black-box E2E harnesses in legacy repos may request an `AQTEST-008` waiver while keeping root `Makefile` ownership. | Legacy PM / E2E runner only (`typescript-bun` aggregate is **never** waivable) |
| **`AQTEST-009`** | Canonical Layer Frameworks | New layers use canonical frameworks (Go: Ginkgo v2 + Gomega with `-race`; Rust: `cargo test`; Python: native `pytest` functions/assertions with `xdist` where parallel-safe; TS: project-pinned `vitest` via `bun run --no-install` + `Playwright` for web UI E2E; Dart/Flutter: `package:test` / `flutter_test` + `Patrol` for app E2E). Pre-existing `testing`/`unittest`/Jest layers require an approved `AQTEST-009` legacy waiver. | Pre-existing layer framework only |
| **`AQTEST-010`** | Non-Duplicating Pyramid (`Unit > Int > E2E`) & Three-Tier Bijection | Place every scenario at the **lowest layer and earliest cadence tier capable of proving its contract**, never re-executing lower-layer branch matrices in upper layers or repeating suites across `test`, `test-deploy`, and `test-release`, while ensuring every active layer owns both its Happy Path and core Edge / Fail-Closed scenarios. Enforce **test-tier ownership bijection**: every test package/file/profile maps to its designated tier (`prepare/arch`, `unit`, `int`, `e2e`, `deploy-*`, `test-release`) with zero orphan test sources and zero duplicate execution across stages. | **No** |
| **`AQTEST-011`** | Optional Sub-Targets, Out-of-Worktree Failure-Only Preservation & `TIDE-2` Cleanliness | Multi-surface repos may split `test-e2e` into `.PHONY` **`test-e2e-system`** and/or **`test-e2e-ui`**, `test-deploy` into present **`test-deploy-{unit,int,e2e}`** (plus optional `test-deploy-e2e-{system,ui}`), and `test-release` (flat by default) into optional **`test-release-{unit,int,e2e}`**, all delegated serially via `$(MAKE)`. Every test stage (`test*`, `test-deploy*`, `test-release*`) **must leave zero unstaged tracked diffs and zero non-ignored untracked files** in the Git worktree (`TIDE-2` `git-staged` ready), while `make release` writes packaged outputs solely into gitignored `RELEASE_DIR ?= release`. Auto-allocated out-of-worktree scratch dirs (`mktemp -d` under `TMPDIR`, gitignored `/config.yaml` `isolation_dir`, or `.gaori/runs/`) must `chmod -R u+w` read-only frozen artifacts before `rm -rf` on pass, and preserve the directory **only on failure**—logging only the preserved path and compact status metadata rather than dumping multi-megabyte raw logs. | **No** |
| **`AQTEST-012`** | Mandatory `.gaori/tester.yaml` (`v2`), 7 Required Short IDs, Make Parity & Timeout Hierarchy | Every repository tracks `.gaori/tester.yaml` (`version: 2`, compatible with `gaori --json --repo <root> config check`) with root `.gitignore` keeping `.gaori/tester.yaml` trackable while ignoring `.gaori/runs/`, `.gaori/stats/`, and `/release/` (accepting either the canonical `.gaori/*` + `!.gaori/tester.yaml` allowlist pattern from `tool-catalog.md` or explicit `!.gaori/` + `!.gaori/tester.yaml` + `.gaori/runs/` + `.gaori/stats/` rules). **Required 7 Test-Gate Command IDs**: **`full`** (`["make", "test"]`), **`prepare`** (`["make", "test-prepare"]`), **`unit`** (`["make", "test-unit"]`), **`int`** (`["make", "test-int"]` — never `integration`), **`e2e`** (`["make", "test-e2e"]`), **`deploy`** (`["make", "test-deploy"]`), and **`test-release`** (`["make", "test-release"]`), plus **`release`** (`["make", "release"]`), **`e2e-{system,ui}`**, **`deploy-{unit,int,e2e}`** (`deploy-e2e-{system,ui}`), and **`test-release-{unit,int,e2e}`** whenever those Make targets exist (`offline`, `online`, `test-offline`, and `dist*` IDs forbidden). Every `["make", "<target>"]` entry must exist in `Makefile`, declare an exact parser, `redaction.patterns`, and positive `timeout_sec` satisfying **`timeout_sec(parent) >= sum(timeout_sec(sequential_children))`** across all aggregate commands (`full`, split `e2e`, split `deploy`, split `test-release`, and `release >= full + deploy + test-release`). | **No** |
| **`AQTEST-013`** | Prohibition of Quantitative Time Gates & Hardcoded Sleep Waits | Tests, Make targets, and roadmap acceptance gates **must never assert quantitative wall-clock thresholds** (`p95`/`p50`, hard second limits, or `%` speedup targets). Eliminate fixed `sleep` polling delays in favor of condition/event synchronization or narrow clock/interval Testability Seams. | **No** |
| **`AQTEST-014`** | Structural/Behavioral Verification Over Prose & Negative Guardrail Sentinels | Tests **must not** assert substring, regex, or line-order matches against human-facing repository prose in `docs/`, `README.md`, `SKILL.md`, CLI help prose, `Makefile` recipe text, or source comments. Synthetic `tmp_path` fixtures constructed inside parser/inspector unit tests and exact CLI flag, exit-code, or closed schema-ID assertions are structural checks, not prose-pinning. Convert product/CLI/stage contracts into executable structural or behavioral checks (real parsers/validators/commands/shims, GNU Make `make -pn` / `make -n -s` plan checks verifying `.NOTPARALLEL:`, absence of `dist*`/`test-offline`, and 3-tier disjointness across source-build and `*_TEST_INSTALLED_BINARY` modes, embedded asset/skill `SHA-256` parity, and Markdown link reachability plus `#anchor` checks when `seachart check` or an anchor checker is present). Every mechanical guardrail verifier **must include isolated negative mutation sentinels** (mutating temp copies of `Makefile`, `.gaori/tester.yaml`, checksums, or links) proving violations fail closed. | **No** |
| **`AQTEST-015`** | Consumer-Port Fake/Stub Discipline & Coverage Traceability | Avoid brittle interaction Mocks coupled to internal call counts or call order; prefer **deterministic in-memory Fakes** at narrow consumer-owned port interfaces plus **minimal Stubs** for fault injection (timeouts, corrupt data, permission denial). Any test deletion, merge, layer shift-down, or prose-to-functional conversion requires an explicit **`Existing Test -> Replacement/Retained Functional Test (or Pure-Prose Removal Rationale)`** traceability record. | **No** |

### 3.2 Canonical `Makefile` & `.gaori/tester.yaml` Templates (`v2`)

#### A. Root `Makefile` (`.NOTPARALLEL:`, 3 Disjoint Test Tiers + Unified `make release`, Zero `dist*` / `test-offline`)

```make
RELEASE_DIR ?= release

.NOTPARALLEL:
.PHONY: test test-prepare test-unit test-int test-e2e test-e2e-system test-e2e-ui \
        test-deploy test-deploy-unit test-deploy-int test-deploy-e2e \
        test-release release-preflight release

# Tier 1 — Everyday inner dev & per-task gate (strictly offline, zero Make prerequisites):
test:
	@$(MAKE) --no-print-directory test-prepare
	@$(MAKE) --no-print-directory test-unit
	@$(MAKE) --no-print-directory test-int
	@$(MAKE) --no-print-directory test-e2e

# Single-surface repos put the E2E runner directly in test-e2e and omit test-e2e-{system,ui}.
# Multi-surface (System + UI) repos delegate serially from test-e2e with zero prerequisites:
test-e2e:
	@$(MAKE) --no-print-directory test-e2e-system
	@$(MAKE) --no-print-directory test-e2e-ui

# Tier 2 — Epic & Initiative closeout gate (disjoint from 'test' and 'test-release';
# zero-config & dirty/staged-worktree-safe; executes present sub-stages in unit -> int -> e2e order):
test-deploy:
	@$(MAKE) --no-print-directory test-deploy-unit
	@$(MAKE) --no-print-directory test-deploy-int
	@$(MAKE) --no-print-directory test-deploy-e2e

# Tier 3 — Version-release verification gate (disjoint from 'test' and 'test-deploy';
# long-horizon scale/soak, live online advisory checks, or AQTEST-007 'not applicable' proof;
# flat by default, or delegates serially to test-release-{unit,int,e2e} when multi-layer):
test-release:
	@echo "running version-release verification suites..."

# Unified clean-tree release packaging entrypoint (replaces retired 'make dist*'):
release-preflight:
	@echo "verifying clean committed Git worktree, published CHANGELOG.md, and version parity..."

release:
	@$(MAKE) --no-print-directory release-preflight
	@$(MAKE) --no-print-directory test
	@$(MAKE) --no-print-directory test-deploy
	@$(MAKE) --no-print-directory test-release
	@echo "packaging release artifacts into $(RELEASE_DIR) and verifying release bundle..."
```

#### B. Tracked `.gaori/tester.yaml` (`version: 2`, 7 Required Test IDs + Conditional `release`)

```yaml
version: 2
commands:
  full:
    command: ["make", "test"]
    tags: [full, make]
    parser: generic
    timeout_sec: 1800     # >= prepare(300) + unit(300) + int(300) + e2e(900)
  prepare:
    command: ["make", "test-prepare"]
    tags: [make, prepare]
    parser: generic
    timeout_sec: 300
  unit:
    command: ["make", "test-unit"]
    tags: [unit]
    parser: ginkgo        # or go-test | cargo-test | pytest | vitest | flutter-test | dart-test
    timeout_sec: 300
  int:
    command: ["make", "test-int"]
    tags: [integration]
    parser: ginkgo
    timeout_sec: 300
  e2e:
    command: ["make", "test-e2e"]
    tags: [e2e]
    parser: generic       # single parser (e.g. pytest/playwright) when unsplit; generic when aggregating system + ui
    timeout_sec: 900      # >= e2e-system(300) + e2e-ui(600) when split
  deploy:
    command: ["make", "test-deploy"]
    tags: [deploy, make]
    parser: generic       # single leaf parser when unsplit; generic when aggregating deploy sub-stages
    timeout_sec: 2400     # >= deploy-unit(600) + deploy-int(600) + deploy-e2e(1200) when split
  test-release:
    command: ["make", "test-release"]
    tags: [release, test]
    parser: generic
    timeout_sec: 7200     # >= sum(test-release-*) when split
  # Conditional packaging & sub-stage IDs — required whenever the matching Makefile target is declared:
  release:
    command: ["make", "release"]
    tags: [release, package]
    parser: generic
    timeout_sec: 12600    # >= full(1800) + deploy(2400) + test-release(7200) + packaging headroom
redaction:
  patterns:
    - name: credential-assignment
      regex: '(?i)\b(authorization|api[_-]?key|token|secret|password)=\S+'
      replace: '$1=<redacted>'
    - name: bearer-token
      regex: '(?i)(Bearer)\s+\S+'
      replace: '$1 <redacted>'
```

---

## 4. Embedded 7-Point Optimization & Production Testability Seam Protocol (`$aquarium:test-setup`)

To respect Aquarium's `SKILL.md < 24,000` B ceiling and single-responsibility skill boundaries, `$aquarium:test-setup` operates in **Two Explicit Modes** backed by [`references/contract.md`](../../plugins/aquarium/skills/test-setup/references/contract.md), [`references/profiles.md`](../../plugins/aquarium/skills/test-setup/references/profiles.md), and a new dedicated reference `plugins/aquarium/skills/test-setup/references/optimization-and-seams.md`:

### 4.1 `Mode 1` — Greenfield Bootstrap or Localized `v2` Infrastructure & `dist -> release` Enrollment

- Used on brand-new repositories (`$aquarium:new-project` -> `$aquarium:test-setup`), when invoked as the third phase of umbrella [`$aquarium:setup`](../../plugins/aquarium/skills/setup/SKILL.md) (`dev-setup -> docs-setup -> test-setup`), or on existing repositories needing 3-tier `Makefile` alignment (`test` + `test-deploy` + `test-release` + conditional `release`/`release-preflight`, retiring `dist*` / `DIST_DIR` -> `RELEASE_DIR ?= release`, `test-offline`, and `typescript-bun`), `.gaori/tester.yaml` (`version: 2`, 7 required short IDs + conditional `release`), `.gitignore` (`/release/`, `.gaori/*` + `!.gaori/tester.yaml`), `TESTING.md` (`v2`, `Profile: make` / `polyglot-make`), and localized test-harness fixes without deep production-code refactoring.
- When entered from umbrella `$aquarium:setup`, defaults to `Mode 1` to complete `v2` infrastructure enrollment in-session and, if existing suites still exhibit deep production-seam or pyramid bloat, reports a non-blocking `Mode 2` follow-up recommendation so `$aquarium:setup` completes cleanly without stalling mid-orchestration.
- Never invents or self-approves `AQ-WAIVER-*` waivers (surfaces exact waiver candidates and records them only upon explicit Master approval), applies the approved infrastructure diff in-session, verifies `inspect_testing.py` (`conforming`, `0` errors), and runs `$use-gaori` (`gaori --json --repo <root> config check`, `full`, `deploy`, `test-release`).

### 4.2 `Mode 2` — Existing-Repository 7-Point Optimization & Testability Audit (Read-Only -> 4-Part Approval Gate -> Roadmap Handoff)

- Used whenever auditing, migrating, or optimizing an existing repository with non-trivial test bloat, prose-matching tests, flaky harnesses, or production testability bottlenecks.
- **Strict Pre-Approval Read-Only Discovery:** Before modifying **any** production or test file, inspect root & directory `AGENTS.md` (or legacy `CLAUDE.md`), `Makefile`, `TESTING.md`, `.gaori/tester.yaml` + `.gaori/runs/` / CLI `gaori --json --repo <root> runs stats <id>`, `.podway/`, `docs/roadmap/`, and `docs/deferred-feedback/` alongside production Composition Roots, adapters, and test trees.
- **4-Part Pre-Implementation Plan Output (Approval Gate):**
  1. **Part 1 — Current Diagnosis Summary:**
     - Layer-by-layer and tier-by-tier test distribution (`Unit` / `Int` / `E2E` / `Deploy` / `Release`), code-evidenced repeated-work bottlenecks (per-test binary builds/subprocesses, repeated DB/Git/runtime initialization, hardcoded `sleep` waits, empty test-package linking), legacy `dist*` / `test-offline` duplication, and informational baseline runtime observations (zero quantitative time targets).
     - Sporadic/flaky harness defects—specifically identifying where test failure immediately deletes `TempDir` or internal diagnostic logs—paired with an out-of-worktree **preserve-on-failure / clean-on-pass** harness fix (`TMPDIR`, gitignored `/config.yaml` `isolation_dir`, or `.gaori/runs/`).
     - Full inventory of prose/document string-matching tests (`docs/`, `README.md`, help text, `Makefile` recipes, source prose) and brittle call-order Mocks.
  2. **Part 2 — Production Code Testability Diagnosis & `Option A` vs. `Option B` Seam Scope:**
     - **External Public Contract Invariance:** Public CLI/API syntax, exit codes, wire/DB schemas, and security/permission isolation boundaries remain 100% unbroken.
     - **4 Mandatory Seam Audits:**
       1. *Closed Composition Root & Global State Coupling:* Open narrow internal constructors/seams defaulting to existing production wiring when `nil`/unset, unlocking parallel in-process tests.
       2. *Hidden Host-Environment Reads in Lower Adapters:* Isolate lower-layer reads of `PATH`, `$HOME`, user account info, or shared `/tmp` sockets behind explicit config/temp boundaries and define exact parallel-safe worker boundaries (`xdist` / `t.Parallel()` / Ginkgo `-procs`).
       3. *Unnecessary Eager Startup Work:* Refactor per-call/per-test eager compilation of unused schemas, regex sets, or templates to concurrency-safe, fail-closed lazy initialization (`sync.Once` / `OnceLock` / cached loader).
       4. *Hardcoded Timer, Polling & Backoff Intervals:* Open narrow clock or internal interval seams replacing fixed `sleep`/polling loops.
     - **Explicit Option Comparison:** Contrast **Option A (Test-Code-Only Edits)** and its structural ceiling against **Option B (Small, Safe Production Seams + Test Pyramid & Fake Restructure)**, explicitly deferring large-scale architectural refactoring to a separate Epic or `docs/deferred-feedback/` entry.
  3. **Part 3 — Three-Tier Pyramid Relocation (`test` vs. `test-deploy` vs. `test-release` + `release`), Prose-to-Functional Conversion, Fake/Stub Redesign & Coverage Traceability Matrix:**
     - Exact target allocation across `test-prepare`, `test-unit`, `test-int` (`:memory:` SQLite default, 1x shared immutable assets/fake binaries), `test-e2e` (`test-e2e-system` / `test-e2e-ui`), `test-deploy` (`unit -> int -> e2e`), `test-release` (soak/scale & online release-only suites), and `release` (`release-preflight` + packaging into `RELEASE_DIR`), plus `.gaori/tester.yaml` (`version: 2`) alignment.
     - Consumer-owned port **In-Memory Fake + Minimal Fault-Injection Stub** design replacing brittle interaction Mocks, plus a complete **`Existing Test -> Replacement/Retained Functional Test Location (or Pure-Prose Removal Rationale)`** traceability matrix.
  4. **Part 4 — Roadmap-Aligned Epic/Task Breakdown & Structural Verification Gates:**
     - Ordered Epic/Task split aligned with `.podway/` and `docs/roadmap/` governance with purely structural/behavioral completion gates (zero `p95`/`p50`/seconds/`%` assertions), handing off post-approval to **`$aquarium:refactor` (or `$aquarium:new-feature`) -> `$aquarium:epic-handler` / `$aquarium:epic-squad`**.

---

## 5. Detailed Task Specifications, Codebase Refinements, and Checklists (`TASK-315`..`TASK-319`)

### `TASK-315` (`WS-1`) — Author `aquarium-test-contract/v2` (`AQTEST-001`..`015`), Profile Rules, and 7-Point Optimization & Seam Guide in `$aquarium:test-setup`

- **Depends On:** `EPIC-061`; `EPIC-063`; `EPIC-064`
- **Primary Files Touched:**
  - [`plugins/aquarium/skills/test-setup/references/contract.md`](../../plugins/aquarium/skills/test-setup/references/contract.md)
  - [`plugins/aquarium/skills/test-setup/references/profiles.md`](../../plugins/aquarium/skills/test-setup/references/profiles.md)
  - `plugins/aquarium/skills/test-setup/references/optimization-and-seams.md` *(NEW)*
  - [`plugins/aquarium/skills/test-setup/SKILL.md`](../../plugins/aquarium/skills/test-setup/SKILL.md) (post-frontmatter body strictly `< 24,000` B, target `<= 14,500` B; `description <= 250` chars)
- **Checklist:**
  - [ ] Upgrade `contract.md` to `Contract: aquarium-test-contract/v2` (`Profile: make` / `Profile: polyglot-make`) and codify `AQTEST-001`..`AQTEST-015` (§3.1), including pairwise disjoint `make test` / `make test-deploy` / `make test-release`, unified `make release` (`release-preflight`, `RELEASE_DIR ?= release`), unconditional retirement of `dist*` (`dist`, `dist-patch`, `dist-preflight`, `patch-release-preflight`, `release-prepare`, `DIST_DIR`), `test-offline`/`test-online`, and `Profile: typescript-bun`, `:memory:`/1x-fixture `test-int` boundary, out-of-worktree failure-only artifact preservation (`chmod -R u+w` + `rm -rf` on pass), zero quantitative wall-clock gates, prose-matching prohibition + negative mutation sentinels, and consumer-port Fake/Stub + traceability rules.
  - [ ] Update `profiles.md`: retire `typescript-bun` aggregate ownership (documenting root `Makefile` invoking `bun run --no-install <stage-leaf>` across `test`, `test-deploy`, `test-release`, and `release`), document per-language `NO_NETWORK_ENV` exports (`GOPROXY=off GOSUMDB=off`, `CARGO_NET_OFFLINE=true --locked` + offline `cargo deny --offline check` in `test-prepare` vs. live online `cargo deny check` in `test-release`, `GIT_TERMINAL_PROMPT=0 GIT_ALLOW_PROTOCOL=file`, `PIP_NO_INDEX=1`, `PYTEST_DISABLE_PLUGIN_AUTOLOAD=1`, `NPM_CONFIG_OFFLINE=true`, `--allow-parallel-runners` for `golangci-lint`), all-build-tag vet/typecheck in `test-prepare`, `*_TEST_INSTALLED_BINARY` parity across `test-e2e` / `test-e2e-system` / `test-deploy-e2e` / `test-release`, `go-test` and `playwright` in `Gaori Parser Mapping`, `.gaori/tester.yaml` `version: 2` 7 required short IDs + conditional `release` (`timeout_sec(parent) >= sum(sequential_children)`), once-per-suite fixture/`:memory:` recipes, preserve-on-failure helpers, and `DF-009` `run_prepared.py` invariants.
  - [ ] Create `plugins/aquarium/skills/test-setup/references/optimization-and-seams.md` and update `test-setup/SKILL.md` encoding `Mode 1` vs. `Mode 2` (including umbrella `$aquarium:setup` defaulting to `Mode 1` enrollment + non-blocking `Mode 2` recommendation), curated `Mode 2` `rg` discovery recipes for test-body anti-patterns (`sleep`, prose/doc reads excluding synthetic test fixtures, subprocess/socket/external-network calls), the 4 Production Testability Seam patterns, `Option A` vs. `Option B` comparison rubric, 3-Tier Weight & AI-Harness Split, Prose-to-Structural/Behavioral conversion table with negative mutation sentinels, Coverage Traceability Matrix format, Master-only waiver approval, `$use-gaori` verification, and `$aquarium:refactor` / `$aquarium:epic-handler` handoff.
- **Done Gate:** `SKILL.md` body `< 24,000` B, `inspect_docs.py` `conforming` (`0` findings), `ruby tests/support/local_references.rb "$(pwd -P)"`, `ruby tests/validate.rb`, and `git --no-pager diff --check`.

### `TASK-316` (`WS-2`) — Upgrade `inspect_testing.py` (`aquarium-test-setup-inspection.v2`, `<= 2,600`L), Migrate `tests/vm/fixtures/greeting`, and Add `v2` Unit & CLI Coverage

- **Depends On:** `TASK-315`
- **Primary Files Touched:**
  - [`plugins/aquarium/skills/test-setup/scripts/inspect_testing.py`](../../plugins/aquarium/skills/test-setup/scripts/inspect_testing.py) (`<= 2,600` physical lines, stdlib-only `python3 -I`)
  - `tests/vm/fixtures/greeting/Makefile`, `tests/vm/fixtures/greeting/TESTING.md`, `tests/vm/fixtures/greeting/.gitignore`, `tests/vm/fixtures/greeting/.gaori/tester.yaml` *(NEW — migrated in `TASK-316` so `tests/unit/test_project_setup_fixture_unit.py` remains green!)*
  - `tests/unit/test_inspect_testing_unit.py` *(or `test_inspect_testing_v2_unit.py`, native `pytest`)*, `tests/test_inspect_testing.py` (where present), `tests/unit/test_project_setup_fixture_unit.py`, `tests/e2e/test_test_setup_cli.py`
- **Codebase-Verified Refinement & Checklist:**
  - [ ] Bump `SCHEMA_VERSION = "aquarium-test-setup-inspection.v2"` and `CONTRACT_MARKER = "aquarium-test-contract/v2"` (preserving `ERROR_SCHEMA_VERSION = "aquarium-test-setup-inspection-error.v1"` unchanged), classifying `"aquarium-test-contract/v1"` as `contract_state: "legacy_v1_migration_required"` (`structural_status: "nonconforming"`, finding `contract_v1_upgrade_required`).
  - [ ] Delete Bun-owned aggregate inspection branches (`Profile: typescript-bun` -> `retired_profile_migration_required`) so `wc -l inspect_testing.py <= 2,600`, and emit structural nonconformity findings for `test-offline` / `test-online` (`prohibited_test_offline_target`), legacy `dist` / `dist-patch` / `dist-preflight` / `patch-release-preflight` / `release-prepare` / `DIST_DIR` (`prohibited_legacy_dist_target`), and any `gaori` invocation inside `Makefile` recipes.
  - [ ] Verify root `.NOTPARALLEL:`, `.PHONY` declarations across all 7 mandatory targets (+ `release` & `release-preflight` when `release` exists), zero prerequisites on aggregate gates (`test`, split `test-e2e`, split `test-deploy`, split `test-release`, `release`, `release-patch`), absence of `-` / `|| true` suppression on aggregate `$(MAKE)` lines, read-only `test-prepare` recipes (flagging mutating `ruff format` without `--check`, `gofmt -w`, or `cargo fmt` without `--check`), serial `$(MAKE)` delegation (`system` before `ui` under `test-e2e`, `unit -> int -> e2e` under split `test-deploy` / `test-release`, `release-preflight -> test -> test-deploy -> test-release` under `release`), pairwise disjointness across `test` / `test-deploy` / `test-release`, and 1-level `$(MAKE)` delegation following during framework/parser inference.
  - [ ] Unwrap leading `NO_NETWORK_ENV` variable assignments, `run_prepared.py ... --`, `mise exec ... --`, and `env ...` prefixes before matching test runner tokens, add `go-test` and `playwright` to `stage_output_parser()`, and update `inspect_frameworks()` across languages (`inspect_testing.py:1314,1428,1528,1558,1592`) so a pure single-package repository whose `test-unit` runs the canonical framework and whose `test-int` is an `AQTEST-007` `literal_logging` (`@echo "not applicable"`) target retains `status == "canonical"` rather than degrading to `"waiver_required"`.
  - [ ] Implement stdlib-only `.gaori/tester.yaml` (`version: 2`) and static `.gitignore` validation (zero `PyYAML` under `python3 -I`, zero `git check-ignore` subprocess): check `version: 2`, all **7 required short IDs** (`full`, `prepare`, `unit`, `int` [rejecting `integration`], `e2e`, `deploy`, `test-release`) plus conditional `release`, `e2e-{system,ui}`, `deploy-{unit,int,e2e}` (`deploy-e2e-{system,ui}`), and `test-release-{unit,int,e2e}` when present in `Makefile`, exact `["make", "<target>"]` parity, non-empty `parser`, positive integer `timeout_sec` satisfying `timeout_sec(parent) >= sum(timeout_sec(sequential_children))` (including `release >= full + deploy + test-release`), `redaction` presence, absence of `offline`/`online`/`dist*` IDs, and `.gitignore` coverage accepting both the canonical `.gaori/*` + `!.gaori/tester.yaml` allowlist pattern (`tool-catalog.md`) and explicit `!.gaori/` + `!.gaori/tester.yaml` + `.gaori/runs/` + `.gaori/stats/` patterns alongside `/release/`.
  - [ ] Emit a lightweight, purely informational layer file-count `pyramid_summary` (`unit`, `int`, `e2e`, `deploy`, `release` test file counts that never degrade `structural_status`), keeping test-body regex scanning out of `inspect_testing.py` (delegated to `Mode 2` `rg` recipes in `references/optimization-and-seams.md`) to avoid synthetic-fixture false positives and line-budget bloat ahead of `gaori v0.3.0 doctor --contract`.
  - [ ] **Cross-Task `greeting` Fixture Coupling Fix:** `tests/unit/test_project_setup_fixture_unit.py:72-84` seeds `existing` from `tests/vm/fixtures/greeting` during `make test-unit` and asserts `inspect_testing.inspect_repository(root)["structural_status"] == "conforming"`. Because `greeting` has live tests across `tests/unit/test_greet.py`, `tests/integration/test_cli.py`, and `tests/e2e/test_greeting_cli.py`, upgrade `tests/vm/fixtures/greeting/{Makefile,TESTING.md,.gaori/tester.yaml,.gitignore}` in **`TASK-316`** keeping real `pytest` execution (`+ NO_NETWORK_ENV`) across **`test-unit`, `test-int`, and `test-e2e`**, adding `.NOTPARALLEL:`, 7 `.PHONY` targets, read-only `$(PYTHON) -m ruff format --check greet.py tests`, `AQTEST-007` `not applicable` proofs **only** for `test-deploy`, `test-release`, and omitted `release` in `TESTING.md`, `.gaori/tester.yaml` `version: 2` (7 IDs + `redaction`), and `.gaori/*` + `!.gaori/tester.yaml` + `/release/` in `.gitignore`.
  - [ ] Add native `pytest` unit/int/e2e coverage including negative mutation sentinels (`AQTEST-014`) across every `v2` structural check while keeping `tests/run_prepared.py` byte-identical.
- **Done Gate:** `wc -l plugins/aquarium/skills/test-setup/scripts/inspect_testing.py <= 2600`, `/usr/bin/python3 -I` execution pass, native `pytest` unit/int/e2e inspector + `test_project_setup_fixture_unit.py` + `test_vm_*_unit.py` suites green, and `tests/run_prepared.py` byte-identical.

### `TASK-317` (`WS-3`) — Wire Mandatory Outer-Layer `$use-gaori`, 3-Tier Lifecycle Gates, CLI `runs stats`, and `ADR-0008`-Safe `status/SKILL.md` Adoption Table

- **Depends On:** `TASK-315`; `TASK-316`
- **Primary Files Touched:**
  - [`plugins/aquarium/references/gaori-integration.md`](../../plugins/aquarium/references/gaori-integration.md)
  - [`plugins/aquarium/references/planning-capabilities.md`](../../plugins/aquarium/references/planning-capabilities.md)
  - `plugins/aquarium/skills/task-verify/SKILL.md`, `plugins/aquarium/skills/task-handler/references/contract-and-resume.md`
  - `plugins/aquarium/skills/epic-handler/references/packaged-handler-execution.md`, `plugins/aquarium/references/epic-squad-execution.md`
  - `plugins/aquarium/skills/epic-validator/SKILL.md`, `plugins/aquarium/skills/epic-validator/references/validation-contract.md`
  - `plugins/aquarium/skills/initiative-commander/references/commander-orchestration.md`, `plugins/aquarium/skills/initiative-commander/references/cross-project-e2e.md`
  - `plugins/aquarium/skills/release-handler/references/release-preparation.md`, `plugins/aquarium/skills/release-handler/references/gate-convergence.md`
  - `plugins/aquarium/skills/dev-setup/references/agents-guidance.md`, `plugins/aquarium/skills/new-project/SKILL.md`
  - `plugins/aquarium/skills/tool-adoption/SKILL.md`, `plugins/aquarium/skills/tool-adoption/references/{adoption-lifecycle,tool-profiles}.md`, `plugins/aquarium/skills/tool-adoption/scripts/audit_tool_adoption.py`
  - [`plugins/aquarium/skills/status/SKILL.md`](../../plugins/aquarium/skills/status/SKILL.md) (**zero edits under `plugins/aquarium/tools/aquarium-status/`**)
- **Checklist:**
  - [ ] Codify the **`v2` Mandatory Outer-Layer Gaori Execution, Three-Tier Lifecycle Gate Matrix (`full` / `deploy` / `test-release` + `make release`), and `v1` Transition Rule** in `gaori-integration.md`:
    - **Tier 1 (Everyday Dev & Per-Task Loops — `task-verify`, `task-handler`, `epic-handler`/`epic-squad` member tasks, future `$aquarium:agent-work`):** Run targeted stages (`prepare`, `unit`, `int`, `e2e`, `e2e-system`, `e2e-ui`) and **`full`** (`make test`) via `$use-gaori` (plus `deploy` only when a task specifically modifies deploy/compat suites).
    - **Tier 2 (Epic & Initiative Closeout Gates — `$aquarium:epic-validator` & `$aquarium:initiative-commander`):** Require both **`full`** (`make test`) and **`deploy`** (`make test-deploy`) via `$use-gaori` on the candidate before closeout readiness.
    - **Tier 3 (Version Release Verification & Packaging — `$aquarium:release-handler` / `release-qa`):** Require all three disjoint tiers — **`full`**, **`deploy`**, and **`test-release`** — via `$use-gaori` on the settled pre-QA candidate, and at `Prove the Final Gate` (`gate-convergence.md`) on repositories declaring `make release`, execute `$use-gaori` `release` (`make release`, replacing legacy `make dist*`) **once** as the unified post-metadata `release-preflight -> test -> test-deploy -> test-release -> package` run rather than running the three tiers separately and immediately re-running them inside `make release` (tree-SHA receipt reuse lands in Wave 4B `receipt_gate.py` / Wave 4C `EPIC-045`).
    - **Fail-Closed `v2` Rule & `v1` Migration Warning:** Missing `$use-gaori` on a `v2` repo fails closed and routes to `$aquarium:dev-setup-global` (except `irootkernel/gaori` self-bootstrap or explicit per-run Master authorization); unmigrated `v1` repos retain `make test` fallback while emitting a prominent `v1 -> v2 migration required ($aquarium:test-setup)` warning.
    - **CLI-First `runs stats` Enrichment:** Align `planning-capabilities.md` and `gaori-integration.md` on `gaori --json --repo <target-root> runs stats <command-id>` (`full`, `deploy`, `test-release`, `<= 5s` non-blocking advisory lookup, R1-07 dual-read, zero wall-clock gates).
  - [ ] Update all listed workflow references (plus `plugins/aquarium/skills/setup/SKILL.md` if a 1-line `Mode 1` handoff note clarifies phase 4), `agents-guidance.md`, `new-project/SKILL.md`, and `tool-adoption` (`SKILL.md:71`, `references/adoption-lifecycle.md:57,96` replacing `AQUARIUM_VALIDATE_NATIVE_CLIS=1 ruby tests/validate.rb` with `$use-gaori` `test-release` / `make test-release`, `references/tool-profiles.md`, and `TOOL_SPECIFIC_TOUCHPOINTS["gaori"]` in `audit_tool_adoption.py` if adding `optimization-and-seams.md`) while keeping every touched `SKILL.md < 24,000` B.
  - [ ] Extend `plugins/aquarium/skills/status/SKILL.md` (`## Report Status`) with a bounded, symlink-safe read-only step inspecting regular non-symlink `<git_root>/TESTING.md` (`v2` vs `v1` vs `absent`) and `<git_root>/.gaori/tester.yaml` (`present` vs `absent`) for `root_state == "present"` rows and rendering a compact **Test Contract & Gaori Adoption** summary table alongside the ledger output, leaving `plugins/aquarium/tools/aquarium-status/*.py` **100% byte-identical**.
- **Done Gate:** `git diff plugins/aquarium/tools/aquarium-status/` empty, all touched `SKILL.md < 24,000` B, `audit_tool_adoption.py --repository "$(pwd -P)" --tool gaori --mode baseline` `status == "ok"`, `inspect_docs.py` `conforming`, and `ruby tests/validate.rb` green.

### `TASK-318` (`WS-4`) — Self-Migrate `irootkernel/aquarium` to `aquarium-test-contract/v2`, Add Dirty-Worktree-Safe `tests/run_deploy_compat.py`, and Update `TESTING.md` & `project-setup.md`

- **Depends On:** `TASK-316`; `TASK-317`
- **Primary Files Touched:**
  - [`Makefile`](../../Makefile), [`.gaori/tester.yaml`](../../.gaori/tester.yaml), `.gitignore`
  - `tests/run_deploy_compat.py` *(NEW)*, `tests/unit/test_run_deploy_compat_unit.py` *(NEW native `pytest`)*, `tests/verify_sanho_compatibility.py`
  - `tests/verify_release_native_clis.py` *(NEW)*, `tests/validate.rb`, `tests/e2e/test_agy_plugin_package_cli.py`
  - [`TESTING.md`](../../TESTING.md), `tests/AGENTS.md`
  - `tests/vm/recipes/scenarios/project-setup.md` (and `tests/vm/README.md` if `v1` contract wording appears)
- **Codebase-Verified Refinements & Checklist:**
  - [ ] **Root `Makefile` `v2` Cutover:**
    - Declare `.NOTPARALLEL:` and `.PHONY` covering `test`, `test-prepare`, `test-unit`, `test-int`, `test-e2e`, `test-deploy`, `test-release`, `fmt`, and existing explicit targets (`test-requirements`, `test-podway-compat`, `test-gaori-compat`, `test-sanho-compat`, `test-vm`, `test-vm-host`). Omit `make release` (Aquarium's 4-host Git/marketplace + release-time AGY `.zip` publication is governed by [`docs/ops/release-policy.md`](../ops/release-policy.md) and `$aquarium:release-handler`, documented with `AQTEST-007` proof in `TESTING.md`).
    - Make `test-prepare` **strictly read-only**: switch `$(RUFF) format plugins tests` -> `$(RUFF) format --check plugins tests` (keeping existing `ruff check`, `plugin_manifest.py`, `ruby -c tests/validate.rb`, `ruby tests/validate.rb`, and `git --no-pager diff --check` without adding duplicate link-scan invocations), and add an authoring-only `fmt:` target (`@$(RUN_PREPARED) $(RUFF) format plugins tests`).
    - Enforce `NO_NETWORK_ENV` (`PIP_NO_INDEX=1 GIT_TERMINAL_PROMPT=0 GIT_ALLOW_PROTOCOL=file` alongside `PYTEST_DISABLE_PLUGIN_AUTOLOAD := 1` and `AQUARIUM_IGNORE_LOCAL_CONFIG := 1`) across `test-unit`, `test-int`, and `test-e2e`, keeping `test:` at zero Make prerequisites (`@$(MAKE) --no-print-directory test-prepare` -> `test-unit` -> `test-int` -> `test-e2e`) and `tests/run_prepared.py` byte-identical.
  - [ ] **Zero-Config, Dirty/Staged-Worktree-Safe `make test-deploy` (`tests/run_deploy_compat.py`):**
    - Keep explicit `make test-podway-compat`, `make test-gaori-compat`, and `make test-sanho-compat` intact for `*_BIN=<path>` release/tool-adoption qualification.
    - Back zero-prerequisite `.PHONY` `test-deploy:` (`@$(MAKE) --no-print-directory test-requirements` -> `@$(RUN_PREPARED) $(PYTHON) tests/run_deploy_compat.py`) with a thin wrapper obeying all verified assertions in `tests/podway_runtime_qualification.py:124-234`, `tests/verify_podway_compatibility.py:66-69,293`, and `tests/verify_sanho_compatibility.py:114,362`:
      1. *Fail-Closed Physical Binary Resolution (`AQTEST-001` zero-config + `AQTEST-007` zero silent skips):* Auto-resolve **all three** binaries (`PODWAY_BIN`, `GAORI_BIN`, and `SANHO_BIN` — zero conditional/silent skips) from explicit `*_BIN` env override first, else `PATH` -> `$HOME/go/bin/<tool>` -> `$HOME/.local/bin/<tool>` via `Path.resolve(strict=True)` (`path.resolve() == path`, non-symlink regular executable; for `podway`, requiring the official `v0.2.20` release binary with adjacent `../share/podway` contract assets), failing closed (`exit 1`) if any binary is missing, non-regular, or outside supported bounds. Update **both** `tests/verify_sanho_compatibility.py:114` (version assertion) and `:362` (summary JSON `"version"` field) from hardcoded `"v0.2.10"` to the detected `0.2.10+` (`0.2.x`) version (`inspect_tools.supported_sanho_version`).
      2. *Disposable `/private/tmp` Snapshot & `[core]` 7-Key `.git/config` Invariants:* Materialize `<resolved_snapshot>` under `Path("/tmp").resolve()` (`/private/tmp/aquarium-deploy-podway-<uid>-<rand>`) from live candidate files (`git ls-files --cached --others --exclude-standard -z`, skipping deleted working-tree paths and excluding `.git/`, `.podway/`, `.mulgae/`, `.gaori/runs/`, `.gaori/stats/`, `.venv/`, `release/`, and `__pycache__`, copying regular files without `.git` symlinks), initialize Git with `GIT_CONFIG_NOSYSTEM=1` & `GIT_CONFIG_GLOBAL=/dev/null` (`git -c init.defaultBranch=main init -q`), verify/normalize `<resolved_snapshot>/.git/config` so **only** `[core]` and `_check_git_metadata`'s 7 allowed keys remain (never running `git config user.name` or leaving `[init]`/`[user]` sections), create one snapshot commit via `git -c user.name=... -c user.email=... -c commit.gpgsign=false -c core.hooksPath=/dev/null commit -qm snapshot`, and execute `<live_repo>/.venv/bin/python -B <resolved_snapshot>/tests/verify_podway_compatibility.py` as a subprocess with `cwd=<resolved_snapshot>` (satisfying `Path(__file__).resolve().parents[1] == Path.cwd() == resolved_snapshot`), followed by `verify_gaori_compatibility.py` and `verify_sanho_compatibility.py`; `chmod -R u+w` + `shutil.rmtree` deletes the snapshot on pass and preserves the path with one compact diagnostic line on failure (`AQTEST-011`).
    - Add fast native `pytest` unit tests in `tests/unit/test_run_deploy_compat_unit.py` covering dirty/staged snapshot copying, `[core]`-only `.git/config` enforcement, runtime-dir exclusion, missing-binary fail-closed refusal across all 3 tools, and `/tmp` cleanup/preservation.
  - [ ] **Strictly Disjoint, Fail-Closed `make test-release` (`tests/verify_release_native_clis.py`, `AQTEST-001` / `AQTEST-007` / `AQTEST-010`):**
    - Extract the strict 4-host staged-package + source-root native host CLI validations (`agy plugin validate --strict --json`, `claude plugin validate --strict --json` including `--profile directory` & marketplace root, and `zcode plugins validate --json`) into dedicated `tests/verify_release_native_clis.py` wired **exclusively** to zero-prerequisite `.PHONY` `test-release:` (`@$(MAKE) --no-print-directory test-requirements` -> `@$(RUN_PREPARED) $(PYTHON) tests/verify_release_native_clis.py`), **failing closed (`exit 1`)** if any of `agy`, `claude`, or `zcode` is missing on `PATH`. Because `tests/vm/candidate_artifact.py::build_host(repo, sha, out_dir, host)` (`_validate_inputs` at `lines 131-147`) rejects dirty worktrees or non-`main` branches (`build requires clean local main at the selected commit`), `verify_release_native_clis.py` stages a disposable `/tmp` `main` package snapshot (mirroring `test_agy_plugin_package_cli.py:34-70` `_build_disposable_package_repo` with `.agents/plugins`, `.claude-plugin`, and `plugins/aquarium`) before calling `candidate_artifact.build_host` and cleans up the `/tmp` snapshot on pass.
    - Remove the partial 3-command `AQUARIUM_VALIDATE_NATIVE_CLIS` block from `tests/validate.rb` (`test-prepare` remains pure static Ruby repository validation with zero overlap in `test-release`) and remove conditional `shutil.which` host-CLI subprocess blocks from `tests/e2e/test_agy_plugin_package_cli.py` (`test-e2e` remains fast, 100% deterministic offline staged-package & hook E2E), keeping `test-vm` / `test-vm-host` separate under `release-handler` VM policy.
  - [ ] **`.gaori/tester.yaml` (`version: 2`), `.gitignore`, and `TESTING.md` `v2`:**
    - Migrate `.gaori/tester.yaml` to the **7 required canonical short IDs** (`full`, `prepare`, `unit`, `int`, `e2e`, `deploy`, `test-release`) satisfying `timeout_sec(full) >= prepare + unit + int + e2e` (e.g., `prepare: 300`, `unit: 900`, `int: 600`, `e2e: 300`, `full: 2400`, `deploy: 12600`, `test-release: 900`), retaining `test-podway-compat`, `test-gaori-compat`, and `test-sanho-compat` as granular diagnostic IDs, and add `/release/` to `.gitignore` (preserving existing `.gaori/*` + `!.gaori/tester.yaml` + `!.gaori/tester/rules/*.yaml` patterns, which already ignore `.gaori/runs/` and `.gaori/stats/`).
    - Upgrade `TESTING.md` (`Contract: aquarium-test-contract/v2`, `Profile: make`) and `tests/AGENTS.md`: preserve the exact 5-file `AQ-WAIVER-001` `unittest.TestCase` lock (`26,932` lines; revalidated for `v2`), document the local `tmp_path` `git`/`ruby` fixture boundaries and omitted `make release` proof (`AQTEST-007`) without inventing artificial mid-Epic waiver stalls, and update `tests/vm/recipes/scenarios/project-setup.md` to `v2`.
- **Done Gate (Proportional — Modified Suites Once):** `inspect_testing.py --repository "$(pwd -P)"` reports `v2` `conforming` (`0` errors); `$use-gaori` `gaori --json --repo "$(pwd -P)" config check`, `full`, `deploy`, and `test-release` each pass **once** (dirty-worktree snapshot edge cases covered by `test_run_deploy_compat_unit.py`).

### `TASK-319` (`WS-5`) — Synchronize Canonical AS-IS Docs, `INIT-001` & Wave 4B Blueprints, Root `AGENTS.md` (`<= 12,288` B), Public Docs, and `CHANGELOG.md`

- **Depends On:** `TASK-318`
- **Primary Files Touched:**
  - `docs/architecture/verification.md`, `docs/architecture/workflow-runtime.md`, `docs/architecture/components.md`
  - `docs/specs/workflow-contracts.md`, `docs/specs/tool-integrations.md`, `docs/specs/local-interfaces.md`, `docs/specs/capabilities.md`
  - [`docs/ops/release-policy.md`](../ops/release-policy.md), `docs/implementation-tips/changing-skills.md`, `docs/implementation-tips/testing-and-releasing.md`
  - [`docs/initiatives/INIT-001-first-impact-delegation.md`](../initiatives/INIT-001-first-impact-delegation.md), [`docs/todo/TODO-UNIFIED-21-SKILL-AND-DEMOLITION-SPEC.md`](TODO-UNIFIED-21-SKILL-AND-DEMOLITION-SPEC.md)
  - [`AGENTS.md`](../../AGENTS.md) (**`<= 12,288` bytes**), `README.md`, `README.ko.md`, [`CHANGELOG.md`](../../CHANGELOG.md)
- **Checklist:**
  - [ ] Promote durable AS-IS contracts (`aquarium-test-contract/v2`, 3 disjoint tiers `test`/`test-deploy`/`test-release` + conditional `make release`, 7-Point Optimization & Seam Protocol `Mode 1`/`Mode 2`, mandatory outer-layer `$use-gaori` & CLI `runs stats`, and `status/SKILL.md` read-only adoption table) to `docs/architecture/*`, `docs/specs/*`, `docs/ops/release-policy.md` (`:58,67,76`), and `docs/implementation-tips/{changing-skills,testing-and-releasing}.md` (`:123`, `:13` — replacing retired `AQUARIUM_VALIDATE_NATIVE_CLIS=1 ruby tests/validate.rb` instructions with `$use-gaori` `test-release` / `make test-release` while keeping `RELEASE_TAG=v<version> ruby tests/validate.rb` intact).
  - [ ] Reconcile exact post-`TASK-316` `inspect_testing.py` line count, `v2` cross-links, and `TODO-UNIFIED-21-SKILL-AND-DEMOLITION-SPEC.md:264` (`make test-release` replacing `AQUARIUM_VALIDATE_NATIVE_CLIS=1`) in `INIT-001-first-impact-delegation.md` and `TODO-UNIFIED-21-SKILL-AND-DEMOLITION-SPEC.md`.
  - [ ] Update root `AGENTS.md` (`v1 -> v2`, outer-layer `$use-gaori` `full`/`deploy`/`test-release`, read-only `test-prepare` + `make fmt`) by compacting existing sentences first so `wc -c < AGENTS.md <= 12288` (`12,052` B baseline -> `236` B headroom).
  - [ ] Update `README.md`, `README.ko.md` (`$humanizer`/`$humanize-korean` prose hygiene, immediately removing any scratch `_workspace/` per `artifact-cleanup.md`), and `CHANGELOG.md` (`## v0.1.25 - Unreleased` **Breaking Change** entry).
- **Done Gate (Proportional Docs / Tier-1 Gate — No Redundant `deploy`/`test-release`/Duplicate `pytest` Reruns):** Pass `$use-gaori` `prepare` (or `full` if any doc-coupled test is touched), `inspect_docs.py` (`single-scope`, `conforming`, `0` findings), `wc -c < AGENTS.md <= 12288`, immutable Podway `v3` & `tools/aquarium-status/*` zero-diff checks, and `git --no-pager diff --check`; record `SUITE=project-setup` UTM macOS VM qualification as `live-unverified` pre-`v0.1.25` release gate and hand off to post-`TASK-319` Epic Validation closeout (which owns the single Tier-2 `full` + `deploy` closeout verification).

---

## 6. Stage B Handover & Schedule-Safe 2-Tier Ecosystem Rollout Matrix

| Repository Cohort | `Mode 1` (`v2` 3-Tier + `make release` & `.gaori/tester.yaml` Alignment) | `Mode 2` (7-Point Production Seam & Pyramid Refactor Epics) |
| --- | --- | --- |
| **`irootkernel/aquarium`** | **Phase 1-C (`EPIC-065` `TASK-318`)**: Self-migrated alongside skill creation; activates across all 4 hosts at `Aquarium v0.1.25`. | Legacy `adaptive_*` test bloat (`26,932`L `AQ-WAIVER-001`) is demolished directly in [`INIT-001`](../initiatives/INIT-001-first-impact-delegation.md) Wave 4B ([`TODO-UNIFIED-21-SKILL-AND-DEMOLITION-SPEC.md`](TODO-UNIFIED-21-SKILL-AND-DEMOLITION-SPEC.md)). |
| **Greenfield Newcomers (`tide`, `seachart`, `airlock`, `bulgasari`)** | **Pre-Wave-4A Bootstrap**: Initialized on commit 1 with `.NOTPARALLEL:`, `test` + `test-deploy` + `test-release` + `release` (`RELEASE_DIR ?= release`), `TESTING.md` (`v2`), and `.gaori/tester.yaml` (`v2`, 7 IDs + `release`). | Built clean on `v2` from commit 1 (`not applicable`). |
| **10 Existing Producer Tools (`haepari`, `podway`, `sorage`, `gaori`, `mulgae`, `sanho`, `dolgorae`, `haeryong`, `gaebokchi`, `herdr-zcode`)** | **`INIT-001` Wave 4A (`Sub-Waves 4A-1`..`4A-3`)**: Bundled into each tool's Wave 4A release alongside `config.template.yaml` & `TIDE` (`dist*`/`DIST_DIR` -> `make release`/`RELEASE_DIR ?= release`, `test-deploy` & `test-release`, `.gaori/tester.yaml` 7 IDs + `release`; including formal alignment of `podway`'s `ADR-0050` prototype draft in `podway v0.3.0`), verified by `gaori v0.3.0 doctor --target <repo> --contract --json`. | **On-Demand / Non-Blocking**: Invoked only on repositories still exhibiting runtime/seam bottlenecks after `Mode 1` enrollment—never blocking `INIT-001`. |
| **`Gul` & Downstream Product Repos (`gul`, `sudal*`, `ember-quest*`)** | **`INIT-001` Wave 4C Host Cutover**: Enrolled via `$aquarium:setup-tests` (`Mode 1`) after `Gul INIT-08` Hands-Off lock and Wave 4C VM qualification conclude. | **On-Demand Post-Cutover**: Run `$aquarium:setup-tests` (`Mode 2`) whenever a product repo requires deep pyramid/seam optimization. |

---

## 7. Critical Implementation Traps & Mitigations (`T1`–`T7`)

1. **Trap `T1` — `tools/aquarium-status/*.py` Runtime Digest (`ADR-0008`):** Never edit any file under `plugins/aquarium/tools/aquarium-status/` during `EPIC-065`; changing `source_sha256` breaks the host's installed `~/.local/bin/aquarium-status` launcher. Surface pre-`v0.2.0` adoption visibility solely via `plugins/aquarium/skills/status/SKILL.md`.
2. **Trap `T2` — `inspect_testing.py` Runs Under Isolated `python3 -I` (Stdlib Only):** Never `import yaml` (`PyYAML`) in `inspect_testing.py`; parse `.gaori/tester.yaml` (`version: 2`) using stdlib-only parsing and verify with `/usr/bin/python3 -I`.
3. **Trap `T3` — `test_project_setup_fixture_unit.py` Coupling to `tests/vm/fixtures/greeting`:** `test_project_setup_fixture_unit.py:72-84` runs `inspect_testing.inspect_repository` on `greeting` during `make test-unit` and asserts `structural_status == "conforming"`. Migrate `tests/vm/fixtures/greeting` in **`TASK-316`** (not `TASK-318`) so `make test-unit` never breaks between tasks.
4. **Trap `T4` — `podway_runtime_qualification.py` Snapshot `Path(__file__) == cwd == /private/tmp` & `[core]` 7-Key `.git/config` Guard in `make test-deploy`:** `verify_podway_compatibility.py:293` derives `repository` from `Path(__file__).resolve().parents[1]` and `podway_runtime_qualification.py:124-234` enforces `repository == Path.cwd()`, `repository.is_relative_to(Path("/tmp").resolve())`, zero `.git` symlinks, a `[core]`-only 7-key `.git/config` allowlist (rejecting `[user]`/`[init]`), and clean `git status`. `tests/run_deploy_compat.py` (`TASK-318`) must execute `<resolved_snapshot>/tests/verify_podway_compatibility.py` with `cwd=<resolved_snapshot>` and commit via `git -c user.name=... -c user.email=... -c commit.gpgsign=false -c core.hooksPath=/dev/null commit` without writing local `git config`.
5. **Trap `T5` — Out-of-Worktree Failure Artifact Retention & `/release/` Ignore vs. `TIDE-2` Receipts:** Never retain failure logs or scratch artifacts inside non-ignored worktree directories (`TMPDIR`, gitignored `/config.yaml` `isolation_dir`, or gitignored `.gaori/runs/` only) and always gitignore `/release/` (`RELEASE_DIR ?= release`, keeping tracked contract files under `contracts/`).
6. **Trap `T6` — `tests/run_prepared.py` Byte Parity, `AQ-WAIVER-001`, Zero Prose-Pinning & Zero Quantitative Time Gates:** Keep `tests/run_prepared.py` byte-identical to `plugins/aquarium/skills/test-setup/scripts/run_prepared.py`, write all new tests in native `pytest` (never `unittest.TestCase`, never `@pytest.mark.legacy_v01_adaptive` on `setup-tests`-surviving suites, never pinning `SKILL.md` sentences, and never asserting wall-clock thresholds).
7. **Trap `T7` — Root `AGENTS.md` `12,288`-Byte Ceiling & Untracked Markdown Link Validation:** Compact `AGENTS.md` (`12,052` B baseline) before adding `v2` guidance so `wc -c < AGENTS.md <= 12288`, and run `ruby tests/support/local_references.rb "$(pwd -P)"` directly in addition to `ruby tests/validate.rb` because `validate.rb` only scans `git ls-files --cached` tracked Markdown files.
