# Test Runner and Language Profiles

Read only the selected runner profile and the detected language sections. Preserve stricter repository-local checks.

## Make

For every new configuration, including TypeScript-only and polyglot roots, the Makefile owns orchestration. Declare all five targets phony and use recursive calls in the aggregate recipe:

```make
.PHONY: test test-prepare test-unit test-int test-e2e

test:
	$(MAKE) test-prepare
	$(MAKE) test-unit
	$(MAKE) test-int
	$(MAKE) test-e2e
```

Declare `Profile: make` for a new single-language Make-owned root, including TypeScript. New polyglot roots with TypeScript declare `Profile: polyglot-make`; an existing valid `make` declaration may remain. Both values require Make-owned orchestration. `typescript-bun` identifies an existing Bun-owned aggregate behind the five Make adapters. A declaration that disagrees with aggregate ownership is a blocking mismatch. For an unenrolled correct Bun adapter, propose `typescript-bun` enrollment without silently moving its aggregate.

Do not express the four stages as prerequisites: `make -j` may run them concurrently. Assignments to `MAKEFLAGS`, `MFLAGS`, or `GNUMAKEFLAGS` and custom global shell semantics make fail-fast behavior unverifiable unless the inspector proves them harmless. Recursive calls may use equivalent quoting, whitespace, or shell line continuations. Plain `echo` and `printf` logging is allowed; additional test gates belong inside one of the four handlers rather than beside them in `test`.

A common stage must not depend on another common stage, invoke the root aggregate or reenter a common stage through Make or Bun scripts. Each matching Bun leaf may be called once. Inspect nested Make delegations and unknown wrappers before accepting their coverage; directory names alone cannot prove that they avoid the root aggregate.

## TypeScript and Bun

Use Bun as the TypeScript package manager and pin its exact version through `packageManager`. Track `bun.lock`; `bun.lockb`, npm, pnpm, or Yarn requires a legacy waiver. The Make-owned aggregate may delegate each TypeScript stage to its matching Bun script. A Bun aggregate is optional in this arrangement; individual Make stages must reach their matching Bun script or an evidenced native Vitest command. A package script that Make never reaches proves no coverage. Preserve an existing correct Make-to-Bun aggregate adapter and its explicit `typescript-bun` profile; adopting Make ownership is unnecessary when the existing adapter satisfies the contract.

Root Bun pin, lockfile and package-manager checks apply when TypeScript is evidenced at the root or the root actually delegates to a Bun aggregate. A nested-only TypeScript module does not impose these requirements on a root tooling package. Inspect its own package and native handlers at that module boundary. A root tsconfig without `package.json` reports a missing manifest.

For an existing Bun-owned aggregate, the scripts are literal, one-way handlers:

```json
{
  "packageManager": "bun@1.3.14",
  "scripts": {
    "test": "bun run test:prepare && bun run test:unit && bun run test:int && bun run test:e2e",
    "test:prepare": "bun run format && bun run lint && bun run typecheck",
    "test:unit": "bun run vitest run tests/unit",
    "test:int": "bun run vitest run tests/integration",
    "test:e2e": "python3 -m pytest tests/e2e"
  }
}
```

These command bodies are examples except for the four script names and aggregate order. New TypeScript unit and integration layers use a project-pinned Vitest dependency executed through `bun run`; Bun remains the package manager and TypeScript script runner, and npm is not introduced. A pre-existing Bun test, Jest, or Node.js test layer requires an approved `AQTEST-009` waiver rather than introducing Vitest beside it. Do not install dependencies from a test handler.

In that existing arrangement, the root Makefile is a compatibility adapter whose five targets call only `bun run test`, `bun run test:prepare`, `bun run test:unit`, `bun run test:int`, and `bun run test:e2e` respectively. A `$(BUN)` adapter is valid only when every static, exported, or overridden definition resolves to `bun`. Package scripts never call Make, including through `time`, `command`, `exec`, `env`, grouping, quoted shell text, or another shell wrapper, so `make test` and `bun run test` execute the same handlers exactly once. Always use `bun run test` for the package script; bare `bun test` invokes Bun's test runner instead.

For a browser or web-page product, Playwright in TypeScript is the preferred E2E implementation and needs no waiver. For a TypeScript CLI, service, library, or other non-web-page product, Python remains the preferred black-box E2E implementation and the Bun handler launches it. An existing equivalent runner in another language may remain only through an approved legacy waiver.

## Polyglot

For new polyglot configurations, the root Makefile owns the aggregate. An existing correct Bun-owned aggregate covering multiple languages may remain under the `typescript-bun` adapter profile; preserve its one-way handlers and coverage. For Make ownership, preserve a valid explicit `make` or `polyglot-make` declaration in `TESTING.md`. Each common Make stage may delegate the TypeScript portion to the matching Bun stage script, but the root aggregate still calls each common stage once. Do not add a second Bun aggregate beneath `make test` that repeats non-TypeScript stages.

## Go

New unit and integration layers use Ginkgo v2 with Gomega. Pin `github.com/onsi/ginkgo/v2` and `github.com/onsi/gomega` through `go.mod` and `go.sum`; do not add another assertion library without a concrete missing capability. Run suites through the Ginkgo CLI with race detection and without result caching wherever the platform and build mode support it. A pre-existing standard-library `testing`, Testify, or other runner may remain only through an approved `AQTEST-009` waiver, and subsequent tests in that existing layer follow the waived framework rather than mixing styles.

Run `gofmt` or the repository formatter in prepare, plus `go vet`, established lint, generation, module, and architecture checks. Process-level E2E need not use race instrumentation when it would instrument only the Python harness; concurrency-sensitive in-process suites retain it.

## Rust

Use Rust's built-in test harness through repository-pinned `cargo test` scopes. Use repository-pinned `cargo fmt`, `cargo check`, and `cargo clippy` in prepare. Miri, sanitizers, or Loom are required only when unsafe or concurrency risk makes them applicable and the project adopts or already configures them. Do not install nightly toolchains or new dependencies merely because they appear in this profile.

## Python

New unit, integration, and Python E2E layers use pytest and native pytest assertions. Inspect Python test harnesses in non-Python products too: a Go, Rust or Dart product using a Python E2E or integration runner still needs the same framework migration or approved legacy exception for that layer. A harness does not by itself change the product-language profile. Declare minimum Python framework and tool versions and admit installed versions at or above those minimums without an upper bound. Separate unit and integration selection through directories, registered markers, or configuration without duplicating test collection. Use the established formatter, linter, and type checker in prepare. Enable strict configuration, marker, warning, async-leak, timeout, or parallel-order diagnostics when the repository risk warrants them. A pre-existing unittest, nose, or other runner requires an approved `AQTEST-009` waiver.

## Dart and Flutter

New Dart unit and integration layers use `package:test`. New Flutter unit, widget, and self-contained component layers use `flutter_test`; classify them as unit or integration according to their dependency boundary. Flutter E2E uses Patrol and an isolated test backend or test account. Non-Flutter Dart follows the ordinary Python-preferred black-box E2E policy. Use `dart format`, `dart analyze`, established generation, architecture, and Flutter lint checks in prepare.

## Runtime and dependency preparation

Keep project toolchain preparation separate from test execution. Follow the [project toolchain contract](../../../references/project-toolchains.md) and preserve existing declarations, multiple selected versions, minimums and support constraints. Do not install mise, runtimes, frameworks, packages, browsers or other dependencies in a test handler. Missing prerequisites fail with an actionable diagnostic; preparation needs its own authorized action.

For an adopted mise project, disable `MISE_AUTO_INSTALL` and `MISE_EXEC_AUTO_INSTALL`, require a successful `mise ls --current --missing --json` result that is an empty object, then execute the existing native command through `mise exec --`. A nonempty mapping or unverifiable response must refuse execution even when `mise exec` could succeed by falling back to PATH. Keep `GOTOOLCHAIN=local` and `RUSTUP_AUTO_INSTALL=0` when relevant.

A failed or unrecognized inspection is not evidence of a missing runtime mapping.
Resolve the reported inspection failure first. If it reports untrusted project
configuration, follow the separately approved native trust and reversal procedure
in [project toolchains](../../../references/project-toolchains.md#preparation-and-selection).
Rerun the guard after recovery; test execution never trusts configuration or
prepares a runtime implicitly.

The shipped [run_prepared.py](../scripts/run_prepared.py) implements this preflight and preserves the native command's streams and exit status. Include a repository-owned copy, or an equivalent existing guard, in the exact setup proposal; never bind a project handler to a mutable plugin-cache path. For example, an approved repository copy can run `MISE_AUTO_INSTALL=0 MISE_EXEC_AUTO_INSTALL=0 /absolute/prepared/python3 -I scripts/run_prepared.py --repository . -- cargo test --offline --locked --color never`. Verify that exact bootstrap interpreter before adoption and use its absolute prepared path, outside mise shim resolution. Set no-install controls before launching it; the helper cannot protect a bootstrap that has already started. It does not prepare Python or use the shared Aquarium helper environment as a project toolchain. It rejects mise selected through a relative PATH entry, a repository path or a symlink resolving into the repository.

This guard checks currently selected runtime availability only. An empty object means no current selection is missing; it does not prove that the command's runtimes were declared. Development setup must establish the relevant project selections first. The refusal diagnostic points to scoped mise diagnosis and separately approved preparation without reflecting raw configuration or stderr.

Preflight runs `mise ls --current --missing --json` in a dedicated process group (`start_new_session=True`) with a bounded deadline (`PREFLIGHT_TIMEOUT_SECONDS = 30.0`). On timeout (`TimeoutExpired`), the guard terminates the entire owned preflight process group (`SIGTERM`, brief grace wait, `SIGKILL` fallback) and reaps the child before returning exit `2` with a concise refusal diagnostic (never leaking raw configuration or stderr) and without executing the target command. On interruption (`KeyboardInterrupt`), it likewise terminates and reaps the owned preflight process group, emits a concise interruption diagnostic without leaking private stderr, never executes the target command, and exits `130`. After preflight succeeds, `run_prepared.py` replaces itself with `mise exec -- <command>` via `os.execvpe`, preserving the native command's stdout/stderr streams, exit status, and zero-auto-install environment (`MISE_AUTO_INSTALL=0`, `MISE_EXEC_AUTO_INSTALL=0`, `GOTOOLCHAIN=local`, `RUSTUP_AUTO_INSTALL=0`).

Approved project environment configuration can override values passed before `mise exec`. Put native child controls after that boundary, for example `-- env GOTOOLCHAIN=local GOPROXY=off GOSUMDB=off GOFLAGS=-mod=readonly ginkgo --no-color --race -- -test.count=1 -test.v`, or `-- env RUSTUP_AUTO_INSTALL=0 cargo test --offline --locked --color never`. Inspect conflicts that could reenable mise installation itself and propose their correction before adoption; do not treat pre-mise environment values as proof of child policy.

Each handler must also prevent dependency downloads through its native supported policy: Go uses `GOPROXY=off GOSUMDB=off GOFLAGS=-mod=readonly` with prepared modules; Cargo uses `--offline` and the repository's adopted lock policy (`--locked` where applicable); TypeScript uses the installed project-pinned Vitest via `bun run --no-install`, never fetching `bunx` or package installation. Bun's native `--no-install` disables runtime automatic dependency installation; a missing local script or package fails. Python uses its prepared dependency environment. Keep existing approved E2E sandbox access; dependency preparation rules do not prohibit the product's intended E2E network behavior.

## Native output

Use each framework's own noninteractive options and retain failure details and its final summary. Do not introduce a common reporter or rewrite output merely for Gaori. Preserve framework-specific diagnostics and the child exit status separately from extraction quality.

| Framework | Native command example | Output and dependency policy |
|---|---|---|
| Ginkgo v2 / Gomega | `ginkgo --no-color --race -- -test.count=1 -test.v` | Disable color and caching; retain matcher detail and suite summary. Use prepared CLI/modules and the Go policies above. |
| Cargo | `cargo test --offline --locked --color never` | Keep captured failure sections and native test summary. Apply the existing lock policy; do not add `--nocapture` solely for extraction. |
| pytest | `python -m pytest --color=no --tb=short -q` | Keep short tracebacks, assertion detail and summary in the prepared environment. Preserve stricter repository diagnostics. |
| Vitest through Bun | `bun run --no-install test:unit` with `vitest run --reporter=verbose` | Use run mode, `CI=1` and `NO_COLOR=1` with the prepared project dependency. Keep assertion detail and final counts. |

Verify actual passing and failing output for the selected installed versions. A successful parser analysis is separate from the original test result; partial extraction requires reading the retained raw failure. Watch mode, interactive prompts and progress animation must not remain in unattended handlers. Existing Dart, Flutter, Patrol and Playwright profiles keep their native output and environment contracts.

## Gaori Parser Mapping

Gaori is an optional evidence-compression adapter, not a test gate. The wrapped command's exit code remains authoritative. When Gaori is already selected for a repository, verify installed labels with the read-only `gaori --json parsers list` and inspect support tiers and output families with `gaori --json parsers catalog`; do not install, update, or execute a test merely to complete this mapping. Apply R1-07 exact-schema-value dual-read decoding to both commands across `v0.1.20+` and `v0.2.x`: unwrap `data` only when top-level `"schema"` equals `gaori.parsers-list/v1` or `gaori.parsers-catalog/v1` (preserving `data.schema_version: "gaori-parser-catalog.v1"`), decode the flat document when top-level `"schema"` is absent, and fail closed on any unrecognized schema or `gaori.error/v1` payload.

Map parsers by command output, not source language:

| Output | Parser |
|---|---|
| Mixed aggregate or prepare output | `generic` |
| Ginkgo v2, including Gomega matcher failures | `ginkgo` |
| pytest | `pytest` |
| Vitest | `vitest` |
| Cargo test | `cargo-test`; observed assertion failures may extract partially. Read raw panic/assertion detail and the final summary; native child exit 101, inferred summarize exit 1 and analyzer CLI exit 0 remain separate. |
| Flutter test | `flutter-test` |
| Playwright | `playwright` |
| Dart `package:test` | `dart-test` (Experimental), after verifying the installed label and command output |
| Patrol | `patrol` (Experimental), after verifying the installed label and command output |

Unresolved workspace roles and coverage remain separate from known output families. A root `cargo test --workspace` can retain `cargo-test` while nested module coverage still needs source review; actual mixed or unknown commands use `generic`.

The static inspector proposes these labels only for evidenced runner commands and leaves installed availability `not_evaluated`. It considers each stage's reachable prerequisite output and execution uncertainty. Unrelated declarations and formatting do not affect the recommendation. Unresolved includes, dynamic rules, or Make output emitted while reading the file can affect every stage. A framework's combined unit/integration recommendation may be `generic` while one independently known stage retains its specialized parser. Experimental extraction may require manual confirmation and never changes the command result. `dotnet-test` and `gradle-test` are also Experimental.

A single Gaori command has one parser. Use `generic` when a stage mixes output formats, or add language-specific Gaori leaf commands that each call one existing handler without changing the five common entrypoints. Never select a specialized parser merely because its language matches: a specialized miss does not fall back to `generic`. A passing child with `no_match` is not parser qualification.
