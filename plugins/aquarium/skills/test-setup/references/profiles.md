# Test Runner and Language Profiles (`aquarium-test-contract/v2`)

Read only the selected runner profile and the detected language sections. Preserve stricter repository-local checks.

## Make (Sole Root Orchestrator)

Every `v2` repository—single-language, TypeScript/Bun, Dart/Flutter, or polyglot—uses root `Makefile` as its sole top-level test and release orchestration authority. Declare `.NOTPARALLEL:`, declare all seven mandatory test targets `.PHONY`, and give aggregate gates zero Make prerequisites with plain recursive `$(MAKE) --no-print-directory` lines:

```make
RELEASE_DIR ?= release

.NOTPARALLEL:
.PHONY: test test-prepare test-unit test-int test-e2e test-e2e-system test-e2e-ui \
        test-deploy test-deploy-unit test-deploy-int test-deploy-e2e \
        test-release release-preflight release fmt

# Tier 1 — Everyday inner dev & per-task gate (strictly offline, zero prerequisites):
test:
	@$(MAKE) --no-print-directory test-prepare
	@$(MAKE) --no-print-directory test-unit
	@$(MAKE) --no-print-directory test-int
	@$(MAKE) --no-print-directory test-e2e

# Multi-surface repos split test-e2e serially (single-surface repos run directly):
test-e2e:
	@$(MAKE) --no-print-directory test-e2e-system
	@$(MAKE) --no-print-directory test-e2e-ui

# Tier 2 — Epic & Initiative closeout gate (disjoint, zero-config, dirty-worktree-safe):
test-deploy:
	@$(MAKE) --no-print-directory test-deploy-unit
	@$(MAKE) --no-print-directory test-deploy-int
	@$(MAKE) --no-print-directory test-deploy-e2e

# Tier 3 — Version-release verification gate (disjoint from test & test-deploy):
test-release:
	@echo "running version-release verification suites..."

# Clean-tree release packaging (replaces retired make dist*; no test* re-aggregation):
release-preflight:
	@echo "verifying clean committed tree, published CHANGELOG.md, and version parity..."

release:
	@$(MAKE) --no-print-directory release-preflight
	@echo "packaging release artifacts into $(RELEASE_DIR) and verifying bundle..."

# Authoring-only formatting target (never called by test-prepare):
fmt:
	@echo "running repository formatters..."
```

- Declare `Profile: make` for single-language roots (including TypeScript) and `Profile: polyglot-make` for polyglot roots.
- Do not express sub-stages as Make prerequisites, do not prefix aggregate `$(MAKE)` lines with `-` or append `|| true`, do not create cycles or stage re-entry, and never invoke `gaori` inside any `Makefile` recipe.
- Legacy targets/variables `test-offline`, `test-online`, `dist`, `dist-patch`, `dist-preflight`, `patch-release-preflight`, `release-prepare`, and `DIST_DIR` are prohibited.

## TypeScript and Bun (`Profile: typescript-bun` Retired)

`Profile: typescript-bun` and Bun-owned aggregate orchestration are retired in `v2`. Root `Makefile` owns all top-level gates and invokes leaf scripts through `bun run --no-install <stage-leaf>`:

```json
{
  "packageManager": "bun@1.3.14",
  "scripts": {
    "test": "make test",
    "test:prepare": "bun run --no-install format:check && bun run --no-install lint && bun run --no-install typecheck",
    "test:unit": "CI=1 NO_COLOR=1 NPM_CONFIG_OFFLINE=true bun run --no-install vitest run tests/unit",
    "test:int": "CI=1 NO_COLOR=1 NPM_CONFIG_OFFLINE=true bun run --no-install vitest run tests/integration",
    "test:e2e": "CI=1 NO_COLOR=1 bun run --no-install playwright test"
  }
}
```

- Pin `packageManager` and track `bun.lock`. Existing `bun.lockb`, npm, pnpm, or Yarn lockfiles require an approved `AQTEST-008` waiver while keeping root `Makefile` ownership.
- New TypeScript unit and integration layers use project-pinned `vitest` via `bun run --no-install`. Pre-existing `bun test`, Jest, or Node test layers require an approved `AQTEST-009` waiver.
- Browser/web-page E2E uses `Playwright` (`playwright`). Non-web CLI/service/library E2E prefers black-box Python `pytest`. Package scripts must never loop back into peer Make stages.

## Polyglot

Root `Makefile` declares `Profile: polyglot-make` and calls each common stage once (`prepare -> unit -> int -> e2e`, disjoint `test-deploy`, disjoint `test-release`, conditional `release`). Each stage may delegate language-specific leaves to sub-runners (`bun run --no-install`, `go`, `cargo`, `pytest`, `flutter`) without creating nested aggregate overlaps.

## Go

- Pin `github.com/onsi/ginkgo/v2` and `github.com/onsi/gomega` in `go.mod` / `go.sum`; run with `ginkgo --no-color --race -- -test.count=1 -test.v`. Pre-existing standard-library `testing` or Testify requires an approved `AQTEST-009` waiver.
- Enforce `NO_NETWORK_ENV`: `GOTOOLCHAIN=local GOPROXY=off GOSUMDB=off GOFLAGS=-mod=readonly`.
- In read-only `test-prepare`, run `gofmt -l`, `go vet` across **all build tags** (including `deploy` and `release`-tier tags), and `golangci-lint run --allow-parallel-runners` when configured. Put `gofmt -w` strictly in `make fmt`.
- For installed-binary guest runs, honor `*_TEST_INSTALLED_BINARY` identically across `test-e2e`, `test-e2e-system`, `test-deploy-e2e`, and `test-release`.

## Rust

- Use repository-pinned `cargo test` with `CARGO_NET_OFFLINE=true --locked --color never`.
- Enforce `RUSTUP_AUTO_INSTALL=0 CARGO_NET_OFFLINE=true` in `test-prepare`, `test-unit`, `test-int`, and offline `test-e2e`.
- In read-only `test-prepare`, run `cargo fmt --all -- --check`, `cargo check --all-targets --all-features --locked`, `cargo clippy --all-targets --all-features --locked`, and `cargo deny --offline check` when configured (keeping live online `cargo deny check` strictly in `test-release`). Put `cargo fmt --all` strictly in `make fmt`.
- Compile shared Fake/product binaries once per suite and honor `*_TEST_INSTALLED_BINARY` consistently across E2E/deploy/release tiers.

## Python

- New unit, integration, and Python E2E layers use native `pytest` functions/assertions (`-p xdist -n auto --dist worksteal` where parallel-safe, `PYTEST_DISABLE_PLUGIN_AUTOLOAD=1`, `--color=no --tb=short`). Inspect Python harnesses in non-Python products too.
- Enforce `NO_NETWORK_ENV`: `PIP_NO_INDEX=1 PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 GIT_TERMINAL_PROMPT=0 GIT_ALLOW_PROTOCOL=file`.
- In read-only `test-prepare`, run `ruff format --check` and `ruff check` (plus typechecker when configured). Put `ruff format` strictly in `make fmt`.
- Pre-existing `unittest`, `nose`, or other runners require an approved `AQTEST-009` waiver.

## Dart and Flutter

- Use `package:test` (`dart-test`) for Dart unit/int layers, `flutter_test` (`flutter-test`) for Flutter unit/widget/component layers, and `Patrol` (`patrol`) for Flutter E2E. Non-Flutter Dart uses black-box Python `pytest` E2E.
- In read-only `test-prepare`, run `dart format --output=none --set-exit-if-changed .` and `dart analyze` (put `dart format .` strictly in `make fmt`).

## `NO_NETWORK_ENV`, Fixture Reuse & Failure-Only Artifact Preservation

| Language / Tool | Offline Environment Controls (`NO_NETWORK_ENV`) |
| --- | --- |
| Go | `GOTOOLCHAIN=local GOPROXY=off GOSUMDB=off GOFLAGS=-mod=readonly` |
| Rust / Cargo | `RUSTUP_AUTO_INSTALL=0 CARGO_NET_OFFLINE=true` (`--locked`; `cargo deny --offline check` in `test-prepare`, online in `test-release`) |
| Python / pip / pytest | `PIP_NO_INDEX=1 PYTEST_DISABLE_PLUGIN_AUTOLOAD=1` (`PYTEST_ADDOPTS=` cleared) |
| Git | `GIT_TERMINAL_PROMPT=0 GIT_ALLOW_PROTOCOL=file` (`GIT_PAGER=cat`) |
| Node / Bun / npm | `NPM_CONFIG_OFFLINE=true CI=1 NO_COLOR=1` (`bun run --no-install`) |

- **Once-per-suite fixtures & `:memory:` default:** Construct immutable template Git repos, SQLite schemas, and compiled fake/product binaries once per suite (`session`-scoped pytest fixture, `BeforeSuite` in Ginkgo, `OnceLock`/`sync.Once` in Rust/Go), cloning only mutable state per test (`:memory:` SQLite backup/attach or `shutil.copytree` of a read-only template).
- **Out-of-worktree preserve-on-failure scratch helper:** Allocate scratch dirs outside the Git worktree (`mktemp -d` under `TMPDIR`, gitignored `/config.yaml` `isolation_dir`, or gitignored `.gaori/runs/`). On pass, `chmod -R u+w` any read-only frozen files before `rm -rf`; on failure, preserve the directory and emit one compact status line containing only its path and metadata (never dumping raw multi-megabyte logs).

## Runtime and Dependency Preparation

Keep toolchain preparation separate from test execution. Do not install mise, runtimes, frameworks, packages, or browsers inside any test handler.

For an adopted mise project, disable `MISE_AUTO_INSTALL` and `MISE_EXEC_AUTO_INSTALL`, require a successful `mise ls --current --missing --json` returning `{}`, and execute the native command through `mise exec --`. A nonempty mapping or unverifiable response refuses execution even when `mise exec` could fall back to `PATH`. Keep `GOTOOLCHAIN=local` and `RUSTUP_AUTO_INSTALL=0`.

The shipped [run_prepared.py](../scripts/run_prepared.py) implements this preflight using an isolated repository-owned copy (never bound to a mutable plugin-cache path) invoked via a verified absolute non-shim bootstrap interpreter:

- Runs `mise ls --current --missing --json` in a dedicated process group (`start_new_session=True`) with bounded deadline (`PREFLIGHT_TIMEOUT_SECONDS = 30.0`).
- On timeout (`TimeoutExpired`), sends `SIGTERM`, waits briefly, falls back to `SIGKILL`, reaps the child, prints a concise refusal diagnostic without leaking raw stderr/config, and exits `2` without running the target command.
- On interruption (`KeyboardInterrupt`), terminates and reaps the owned preflight process group, emits a concise diagnostic, never executes the target command, and exits `130`.
- After preflight passes in legacy mode (no `--stage`/`--substages`), calls `os.execvpe` for `mise exec -- <command>` (or `<command>` directly under `--no-mise`), preserving stdout/stderr, exit status, and zero-auto-install environment variables.
- In stage-timed leaf mode (`--stage <target> [--no-mise] -- <command...>`), runs preflight once (exiting `2`/`130` with no timeline line on refusal), executes the child in `cwd=root` with inherited stdio and `SIGTERM`/`KeyboardInterrupt` forwarding, normalizes negative signal codes (`-signum -> 128 + signum`), flushes streams, and prints exactly one post-order line:
  `[YYYY-MM-DD HH:MM:SS -> YYYY-MM-DD HH:MM:SS ±HH:MM | %10s] exit: %3d, <stage>`
  (start offset appears only if DST changed mid-run; elapsed uses `time.monotonic()` formatted as `0.0s`..`59.9s`, `1m00s`..`59m59s`, or `1h00m00s`..`999h59m59s` right-aligned in 10 columns).
- In stage-timed aggregate mode (`--stage <agg> [--no-mise] --substages <make-bin> -- <sub1> <sub2> ...`), runs preflight once, executes `<make-bin> --no-print-directory <sub>` sequentially halting on the first non-zero exit code, and always emits the outer aggregate's post-order timeline line.
- In root `Makefile`, define `override RUN_STAGE = $(BOOTSTRAP_PYTHON) -I -B tests/run_prepared.py --repository . --stage $@` with recursive `=` (never `:=`) so `$@` expands per target at recipe time; `inspect_testing.py` unwraps `$(RUN_STAGE)`/`$(RUN_PREPARED)`/`--substages` and reports `make.stage_timing_enrolled`.
- Put native child controls after `-- env ...` when project config might override pre-mise environment variables.

## Native Output & `.gaori/tester.yaml` (`version: 2`)

Use each framework's noninteractive output without introducing a wrapper formatter solely for Gaori.

| Output Family | Parser Label | Notes |
| --- | --- | --- |
| Mixed aggregate / `test-prepare` / packaging | `generic` | Required for multi-format or aggregate stages |
| Ginkgo v2 / Gomega | `ginkgo` | `ginkgo --no-color --race -- -test.count=1 -test.v` |
| Standard Go `testing` (waived `AQTEST-009`) | `go-test` | `go test -count=1 -v` (plain-text output; do not pass `-json`) |
| pytest | `pytest` | `python -m pytest --color=no --tb=short` |
| Vitest | `vitest` | `CI=1 NO_COLOR=1 bun run --no-install vitest run --reporter=verbose` |
| Cargo test | `cargo-test` | `cargo test --offline --locked --color never` |
| Playwright | `playwright` | `CI=1 NO_COLOR=1 bun run --no-install playwright test` |
| Flutter test | `flutter-test` | Native noninteractive output |
| Dart `package:test` | `dart-test` | Experimental; verify installed Gaori label |
| Patrol | `patrol` | Experimental; verify installed Gaori label |

Every `v2` repository tracks `.gaori/tester.yaml` (`version: 2`) with root `.gitignore` ignoring `.gaori/runs/`, `.gaori/stats/`, and `/release/` (accepting `.gaori/*` + `!.gaori/tester.yaml` or explicit `!.gaori/` + `!.gaori/tester.yaml` + `.gaori/runs/` + `.gaori/stats/`). Declare the **7 required short IDs** (`base` — never `full`, `prepare`, `unit`, `int` — never `integration`, `e2e`, `deploy`, `test-release`) plus `release`, `e2e-{system,ui}`, `deploy-{unit,int,e2e}` (`deploy-e2e-{system,ui}`), and `test-release-{unit,int,e2e}` whenever those Make targets exist. Forbidden IDs: `full`, `integration`, `offline`, `online`, `test-offline`, `dist*`. Satisfy `timeout_sec(parent) >= sum(timeout_sec(sequential_children))` across test aggregates (`base`, split `e2e`, split `deploy`, split `test-release`), and set `release.timeout_sec` to a standalone positive integer packaging budget (`> 0`).

```yaml
version: 2
commands:
  base:
    command: ["make", "test"]
    tags: [base, make]
    parser: generic
    timeout_sec: 1800
  prepare:
    command: ["make", "test-prepare"]
    tags: [make, prepare]
    parser: generic
    timeout_sec: 300
  unit:
    command: ["make", "test-unit"]
    tags: [unit]
    parser: pytest
    timeout_sec: 300
  int:
    command: ["make", "test-int"]
    tags: [integration]
    parser: pytest
    timeout_sec: 300
  e2e:
    command: ["make", "test-e2e"]
    tags: [e2e]
    parser: generic
    timeout_sec: 900
  deploy:
    command: ["make", "test-deploy"]
    tags: [deploy, make]
    parser: generic
    timeout_sec: 2400
  test-release:
    command: ["make", "test-release"]
    tags: [release, test]
    parser: generic
    timeout_sec: 7200
  release:
    command: ["make", "release"]
    tags: [release, package]
    parser: generic
    timeout_sec: 600
redaction:
  patterns:
    - name: credential-assignment
      regex: '(?i)\b(authorization|api[_-]?key|token|secret|password)=\S+'
      replace: '$1=<redacted>'
    - name: bearer-token
      regex: '(?i)(Bearer)\s+\S+'
      replace: '$1 <redacted>'
```

Verify installed labels read-only with `gaori --json parsers list` and `gaori --json parsers catalog` (R1-07 dual-read: unwrap `data` only when top-level `"schema"` matches `gaori.parsers-list/v1` or `gaori.parsers-catalog/v1`, decode flat JSON when `"schema"` is absent, fail closed on unknown schemas or `gaori.error/v1`).

## BDD AI Agent Manual E2E Catalog Template (`tests/manual-e2e/`)

Enroll a `v2` repository's AI Agent Manual E2E catalog from `TESTING.md` (`## Manual E2E`) using unlinked code spans where files are referenced from plugin docs:

```markdown
## Manual E2E

Repeatable AI Agent Manual E2E scenarios live under `tests/manual-e2e/README.md` and `tests/manual-e2e/<domain>.md` (`ME2E-NNN`). Execute on demand via `$aquarium:release-handler --manual-e2e [ID|domain|all]` (`--qa-only` alias); at release time, run the `previous_tag..HEAD` delta plus `Touches`-intersected scenarios, then graduate deterministic checks into automated `tests/` suites and prune obsolete entries.
```

Seed `tests/manual-e2e/README.md` (index, isolation tiers, `Delta + Touched` selection, and anti-bloat graduation rules) alongside `tests/manual-e2e/<domain>.md` using this `ME2E-NNN` skeleton:

```markdown
### ME2E-001: <Concise behavioral title>

- **Environment:** `isolated-dir` <!-- or `haepari-vm` | `multi-device` -->
- **Touches:** `src/<area>/**`, `plugins/<name>/**`
- **Given:** Deterministic preconditions (built artifact, disposable `/tmp/...` or `isolation_dir`, or `haepari` VM lease).
- **When:** Concrete AI agent steps exercising the public interface.
- **Then (Expected Behavior):** Observable pass/fail criteria and non-mutation checks (e.g., zero writes to `~/.*`, `~/.aquarium/`, `~/.root-kernel/`, `~/.local/bin/`, or LaunchAgents).
- **Cleanup:** Remove disposable scratch dirs (`chmod -R u+w` before `rm -rf`) and release any `haepari` VM lease.
```
