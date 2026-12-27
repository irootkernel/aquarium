# 7-Point Testability & Optimization Framework (`$aquarium:test-setup`)

Use this reference to pick the right `$aquarium:test-setup` operating mode and execute a disciplined, evidence-backed testability and pyramid optimization audit without inventing quantitative wall-clock gates or over-engineering.

## Two Operating Modes

| Mode | When to Use | Mutation Scope |
| --- | --- | --- |
| **`Mode 1`** (Default) | Greenfield bootstrap (`new-project` -> `test-setup`), umbrella `$aquarium:setup` phase 3, or localized `v2` infrastructure enrollment (`Makefile` 3-tier + conditional `release`, retiring `dist*`/`DIST_DIR`/`test-offline`/`typescript-bun`, `.gaori/tester.yaml` `version: 2`, `.gitignore` `/release/`, `TESTING.md` `v2`, localized harness fixes). | Applies the approved infrastructure diff in-session, verifies `inspect_testing.py` (`conforming`, `0` errors), and runs `$use-gaori` (`config check`, `base`, `deploy`, `test-release`). |
| **`Mode 2`** | Existing repositories with substantial test bloat, repeated subprocess/build setup, closed production composition roots, prose-matching tests, or flaky/destructive harness cleanup. | **Strictly read-only** during discovery; outputs a 4-Part Pre-Implementation Plan for Master approval and hands off approved multi-task refactoring to `$aquarium:refactor` (or `$aquarium:new-feature`) -> `$aquarium:epic-handler` / `$aquarium:epic-squad`. |

When `$aquarium:setup` invokes `$aquarium:test-setup`, run **`Mode 1`** by default to complete `v2` enrollment cleanly. If read-only inspection uncovers deep production-seam or pyramid bloat, report a non-blocking **`Mode 2` follow-up recommendation** rather than stalling `$aquarium:setup` mid-orchestration.

## `Mode 2` Pre-Approval Read-Only Discovery

Before proposing or modifying **any** production or test file, read root & directory `AGENTS.md` (or legacy `CLAUDE.md`), `Makefile`, `TESTING.md`, `.gaori/tester.yaml`, CLI `gaori --json --repo <root> runs stats <command-id>` (advisory only, `<= 5s` non-blocking, zero wall-clock gates), `.podway/`, `docs/roadmap/`, and `docs/deferred-feedback/`, plus production Composition Roots, adapters, and test trees.

Use targeted `rg` scans (excluding synthetic `tmp_path` parser/inspector fixtures from prose-pinning counts) to locate concrete anti-patterns:

```bash
# 1. Fixed sleep waits & polling loops in tests
rg -n '\b(time\.Sleep|time\.sleep|tokio::time::sleep|thread::sleep|Future\.delayed|setTimeout)\b' tests/ internal/ pkg/ src/

# 2. Potential prose/doc string-matching assertions (manually exclude synthetic tmp_path fixtures)
rg -n '(README\.md|SKILL\.md|docs/|Makefile|CHANGELOG\.md)' tests/ internal/

# 3. Subprocess, build-per-test, and external-network/socket usage inside lower layers
rg -n '\b(exec\.Command|subprocess\.(run|Popen)|Command::new|go build|cargo build|net\.(Listen|Dial)|socket\.socket|UnixListener|TcpListener|http\.Get|requests\.get|urllib\.request)\b' tests/unit/ tests/integration/ tests/int/
```

## 4-Part Pre-Implementation Plan (Approval Gate)

Deliver one concise, decision-complete plan covering all four parts before any edit:

### Part 1 — Current Diagnosis Summary
- Layer-by-layer and tier-by-tier test distribution (`prepare` / `unit` / `int` / `e2e` / `deploy` / `test-release`), code-evidenced repeated-work bottlenecks (per-test compilation/subprocesses, repeated DB/Git/runtime bootstrap, fixed `sleep` waits, empty test-package linking), and legacy `dist*` / `test-offline` duplication.
- Informational baseline runtime observations from `gaori runs stats` (never pass/fail thresholds or `%` speedup targets).
- Flaky/destructive harness defects—specifically where failures immediately delete `TempDir` or diagnostic logs—paired with out-of-worktree preserve-on-failure / clean-on-pass remediation (`TMPDIR`, gitignored `/config.yaml` `isolation_dir`, or `.gaori/runs/`).
- Inventory of prose/document string-matching tests and brittle call-order Mocks.

### Part 2 — Production Code Testability Diagnosis & `Option A` vs. `Option B`
External public contracts (CLI/API syntax, exit codes, wire/DB schemas, security/permission isolation) remain **100% unbroken**. Audit four mandatory production seams:

1. **Closed Composition Root & Global State Coupling:** Hardwired clients/daemons/DBs or global `env`/`cwd`/singleton mutation -> open narrow internal constructors/seams defaulting to existing production wiring when `nil`/unset, unlocking parallel in-process tests.
2. **Hidden Host-Environment Reads in Lower Adapters:** Implicit reads of `PATH`, `$HOME`, user accounts, or shared `/tmp` sockets -> isolate behind explicit config/temp boundaries and define parallel-safe worker isolation (`xdist` / `t.Parallel()` / Ginkgo `-procs`).
3. **Unnecessary Eager Startup Work:** Per-call/per-test recompilation of unused schemas, regex sets, or templates -> switch to concurrency-safe, fail-closed lazy initialization (`sync.Once` / `OnceLock` / cached loader).
4. **Hardcoded Timer, Polling & Backoff Intervals:** Fixed `sleep`/retry intervals -> open narrow clock or interval seams.

Explicitly compare:
- **`Option A` (Test-Code-Only Edits):** Scope, what improves, and the exact structural ceiling hit by closed production seams.
- **`Option B` (Small, Safe Production Seams + Pyramid & Fake Restructure):** Minimum backward-compatible seams, risk, and how it unlocks lower-layer execution. Defer large architectural refactors to a separate Epic or `docs/deferred-feedback/` entry.

### Part 3 — Three-Tier Pyramid Relocation, Prose Conversion, Fakes & Traceability Matrix
- **3-Tier Weight & AI-Harness Split:** Assign every suite cleanly across `test-prepare` (read-only), `test-unit` (in-memory), `test-int` (`:memory:` default, 1x shared assets/fake binaries), `test-e2e` (minimal primary smoke probes; split `system`/`ui` when multi-surface), `test-deploy` (medium-weight workflows, `--release` conformance, cross-binary host compat), `test-release` (long-horizon scale/soak, live online advisory checks, release-only paid-provider matrices), and `release` (`release-preflight` + packaging into `RELEASE_DIR ?= release`). Verify `.gaori/tester.yaml` (`version: 2`, 7 required short IDs + conditional `release`).
- **Prose-to-Structural/Behavioral Conversions (with Negative Mutation Sentinels):**

| Legacy Prose / Weak Check | Replacement Structural / Behavioral Check | Negative Mutation Sentinel (`AQTEST-014`) |
| --- | --- | --- |
| Regex over `Makefile` recipe text | `make -pn` / `make -n -s` plan check (`.NOTPARALLEL:`, 3-tier disjointness, zero `dist*`/`test-offline`) | Mutate temp `Makefile` (add `dist` or prereq) -> verifier fails closed |
| Substring check on `README.md` / `SKILL.md` | Remove pure-prose assertion, or test executable parser/validator/CLI flag & exit code | Break schema ID / flag in temp fixture -> test fails |
| Manual link list check | Full-repo Markdown relative-link reachability (+ `#heading-anchor` via `seachart check` or repo anchor checker) | Insert broken link/anchor in temp copy -> verifier fails closed |
| Hardcoded digest/doc parity text | Recompute actual embedded asset/skill `SHA-256` against manifest/code | Flip 1 byte in temp copy -> verifier fails closed |

- **Consumer-Port Fakes & Fault-Injection Stubs:** Replace brittle call-order/call-count Mocks with deterministic in-memory Fakes at narrow consumer-owned interfaces plus minimal Stubs for fault injection (timeouts, corrupt payloads, permission denial).
- **Manual E2E Anti-Bloat Graduation (`tests/manual-e2e/`):** Audit enrolled `ME2E-NNN` entries alongside automated tiers. Shift deterministic, automatable checks down into `unit`, `int`, `e2e`, or `test-deploy` (recording each disposition in the traceability matrix below), prune obsolete scenarios, and keep `tests/manual-e2e/` compact—retaining only high-regression scenarios that genuinely resist automation.
- **Coverage Traceability Matrix (`AQTEST-015`):** Record every deleted, merged, shifted-down, or converted test:

| Existing Test | Disposition | Replacement / Retained Functional Test (or Pure-Prose Removal Rationale) |
| --- | --- | --- |
| `<file::test>` | `shift-down` / `convert` / `merge` / `remove-prose` | `<new file::test>` or exact rationale proving zero behavioral loss |

### Part 4 — Roadmap-Aligned Epic/Task Breakdown & Structural Gates
- Split approved `Mode 2` work into ordered Tasks aligned with `.podway/` and `docs/roadmap/` governance using purely structural/behavioral completion gates (zero `p95`/`p50`/seconds/`%` targets).
- Require explicit Master approval for any proposed `AQ-WAIVER-*` waiver (`test-setup` never self-approves waivers).
- Verify completed work through outer-layer `$use-gaori` (`config check`, `base`, `deploy`, `test-release`, advisory `runs stats`).
- Hand off approved multi-task execution to `$aquarium:refactor` (or `$aquarium:new-feature`) -> `$aquarium:epic-handler` / `$aquarium:epic-squad`.
