# TASK-320: Harden herdr-core (hc) Endpoint Readiness, Terminal-Socket Corroboration, and Version Inventory

## Ownership and Lifecycle Boundary

- **Sole Consumer:** [`EPIC-000` / `TASK-320`](../roadmap/README.md#epic-000-independent-tasks)
- **Authority Split:** [`docs/roadmap/README.md`](../roadmap/README.md) alone owns roadmap identity, ordering, dependencies, lifecycle vocabulary, and delivery status. This temporary work dossier owns detailed execution context, scope, exclusions, and acceptance criteria for `TASK-320` only.
- **Closeout Lifecycle:** Because `EPIC-000` is a standing independent-task group that remains `In Progress`, `TASK-320` itself is the sole closing consumer. At `TASK-320` closeout, durable outcomes are promoted to AS-IS canonical owners, the task-level dossier link in `docs/roadmap/README.md` is replaced with canonical outcome links, the entry in [`docs/todo/README.md`](README.md) is removed, and this dossier file is deleted as part of the final approved `TASK-320` diff while keeping `EPIC-000` `In Progress`.

## Goal and Cross-Repository Audit Context

This task closes the four Aquarium-owned readiness, routing, inventory, and documentation gaps surfaced during the `2026-12-25` cross-repository `herdr-tui` to `herdr-core` (`hc 0.1.23`) transition audit across `aquarium`, `mulgae`, `sorage`, and `herdr-zcode`:

| Repository | Audit Status | Action Ownership |
| --- | --- | --- |
| `mulgae` (`v0.1.28+pathfix`) | Already 100% `herdr-core`: runs an isolated per-run `herdr-core serve` child and both denies and strips `HC_SOCKET` and `HC_TERMINAL_SOCKET`. | No changes required. |
| `sorage` (`v0.1.6`) | Zero Herdr runtime coupling across Handoff, Memo, Channel, and Exchange (`channel_messages` polls SQLite; `exchange_join` leases use the MCP STDIO keeper or `sorage exchange session --stdin-lifetime`). | No changes required. |
| `herdr-zcode` (`0.2.0`) | Explicit `--runtime core` works cleanly (OSC 7501, `detached: false`, `fastTeardown: true`). Default `runtime: 'tui'` and TUI-first docs create operational hazards when `--runtime core` is omitted inside `herdr-core`. | Handed off to the `herdr-zcode` Sorage Project (`daa477eb-ec1d-4af7-9aac-432063ecf196`). |
| `aquarium` | Supports `herdr-tui` and `herdr-core` under [ADR-0012](../architecture-decision-records/0012-herdr-tui-and-core-runtime-selection.md), with four concrete gaps in macOS non-starting probes, `HC_TERMINAL_SOCKET` corroboration/ambiguity handling, `$aquarium:version` coverage, and `hc 0.1.20` prose drift. | Owned by `TASK-320` (this dossier). |

## Release Classification

Per [`docs/ops/release-policy.md`](../ops/release-policy.md), `TASK-320` is **non-breaking**:

- All `23` shipped Podway `v3` YAML files (`10` managed in `plugins/aquarium/assets/podway/procedures/` and mirrored in `.podway/procedures/` + `13` reusable), `9` reusable JSON files, `known-sources-v3.json`, `procedure-binding-v3.schema.json`, `4` host plugin manifests, hook manifests and scripts, `plugins/aquarium/tools/aquarium-status/*`, and root `AGENTS.md` remain **100% byte-identical**.
- Existing `herdr-tui` support and `herdr` row in `$aquarium:version` are preserved unchanged.
- `aquarium-version-report/v1` expands additively from `17` to `18` component rows by adding `herdr-core` (`herdrdev/herdr-core`, resolved via canonical stable Git tags).

## Detailed Implementation Scope

### Workstream 1 — Non-Starting `herdr-core` Unix Socket Probe

**New file:** `plugins/aquarium/shared/probe_herdr_core.py`

- Stdlib-only Python helper runnable directly via `python3 -I -S -B <plugin-root>/shared/probe_herdr_core.py` (no PyYAML, `jsonschema`, or `hc` subprocess invocation).
- **Native `hc` socket resolution precedence (fail-closed, 5 levels):**
  1. Explicit `--socket <path>` (mutually exclusive with `--session`).
  2. Explicit `--session <name>` mapped to `${XDG_STATE_HOME:-~/.local/state}/herdr-core/<name>/<name>.sock` (reject empty values, `/`, `\`, `..`, NUL, control characters, and `hc`'s forbidden folder-name characters `./\:*?"<>|`; subject to the non-default config/runtime guard below).
  3. Caller environment `HC_SOCKET` (when non-empty).
  4. Caller environment `HC_SESSION` mapped to `${XDG_STATE_HOME:-~/.local/state}/herdr-core/<session>/<session>.sock` (same session-name validation and non-default config/runtime guard).
  5. Native `"default"` session (`${XDG_STATE_HOME:-~/.local/state}/herdr-core/default/default.sock`; subject to the non-default config/runtime guard and `HC_TERMINAL_SOCKET` ambiguity check below).
- **Fail-closed non-default config/runtime guard:** Whenever the socket path is derived from `--session`, `HC_SESSION`, or `"default"` (i.e., neither `--socket` nor `HC_SOCKET` was supplied):
  - Check `${XDG_CONFIG_HOME:-~/.config}/herdr-core/config.toml` (when present): parse safely via stdlib `tomllib` when available (with a conservative fail-closed fallback on Python `< 3.11`). If a non-empty `socket` override is declared, fail closed (`status: "unavailable"`, `reason: "config_socket_override"`, exit `1`); if `config.toml` cannot be read or parsed safely to prove absence of `socket`, fail closed (`status: "unavailable"`, `reason: "config_unreadable"`, exit `1`), requiring explicit `--socket` / `HC_SOCKET`.
  - If `XDG_RUNTIME_DIR` is non-empty in the environment, fail closed (`status: "unavailable"`, `reason: "xdg_runtime_dir_ambiguous"`, exit `1`), requiring explicit `--socket` / `HC_SOCKET` rather than guessing whether `hc` placed sockets under `XDG_RUNTIME_DIR` versus `XDG_STATE_HOME`.
- **`HC_TERMINAL_SOCKET` corroboration and split-brain refusal:**
  - `HC_TERMINAL_SOCKET` **never** overrides `--socket`, `--session`, `HC_SOCKET`, or `HC_SESSION` (preventing split-brain attestation where the probe attests daemon B while native `hc` resolves daemon A).
  - When resolving the implicit `"default"` session (neither `--socket`, `--session`, `HC_SOCKET`, nor `HC_SESSION` is set) and `HC_TERMINAL_SOCKET` is non-empty: compare normalized real paths; if `HC_TERMINAL_SOCKET` resolves to a different socket path than the default socket, fail closed (`status: "mismatch"`, `reason: "terminal_socket_ambiguity"`, exit `1`) and require explicitly pinning `HC_SOCKET` / `--socket` for both the probe and subsequent `hc` invocations.
- **Strict non-starting JSON-RPC 2.0 handshake (`socket.AF_UNIX`):**
  - Verifies the resolved path exists and is a Unix socket (`stat.S_ISSOCK`) before connecting; never executes `hc` or starts/restarts a daemon.
  - Calls `hello` with `{"generation": 1}` and validates:
    - `generation == 1`
    - non-empty `version` string and `core.id` string
    - required methods present (default set: `hello`, `server.status`, `terminal.run`, `terminal.get`, `terminal.send`, `terminal.wait`, `terminal.read`, `terminal.kill`, `terminal.rm`; extensible via repeatable `--require-method`).
  - Calls `server.status` with `{}` and validates:
    - `status.core.id == hello.core.id`
    - positive integer `status.pid`.
- **Continuity and timing flags:**
  - `--expected-core-id <id>`: fail closed (`status: "mismatch"`, `reason: "endpoint_drift"`, exit `1`) when `core.id` differs.
  - `--expected-pid <pid>`: fail closed (`status: "mismatch"`, `reason: "daemon_pid_drift"`, exit `1`) when `status.pid` differs.
  - `--timeout <seconds>`: bounded positive finite socket timeout (default `3.0`, max `30.0`).
- **Privacy and output contract (`aquarium.herdr-core-probe/v1`):**
  - Default stdout omits raw socket paths and raw environment values per [`evidence-residency.md`](../../plugins/aquarium/references/evidence-residency.md).
  - Emits bounded structured JSON fields: `schema`, `status` (`ready` | `unavailable` | `incompatible` | `mismatch` | `invalid_arguments`), `reason` (on non-ready), `socket_source`, `core_id`, `core_name`, `pid`, `version`, `generation`, `methods_verified`, `missing_methods`, `live`, `finished`, `uptime_ms`, and `caller_context` booleans (`herdr_env_enabled`, `tui_identity_claim_present`, `hc_terminal_id_present`, `hc_terminal_socket_present`, `hc_terminal_socket_matches_resolved`).
  - Exit codes: `0` ready and continuity matched; `1` unavailable, incompatible, or continuity mismatch; `2` invalid CLI arguments.

### Workstream 2 — Supervision, Catalog, and Canonical Spec Alignment

1. [`plugins/aquarium/references/herdr-supervision.md`](../../plugins/aquarium/references/herdr-supervision.md):
   - Under [Select a runtime for new work](../../plugins/aquarium/references/herdr-supervision.md#select-a-runtime-for-new-work), clarify that calling from inside a `herdr-core` terminal (`HC_TERMINAL_ID` / `HC_TERMINAL_SOCKET` present, `HERDR_ENV` unset, no TUI identity claims) defaults to `herdr-core`, while leaked `HERDR_*` TUI identity variables remain fail-closed until cleared or verified.
   - Under [Core endpoint and readiness](../../plugins/aquarium/references/herdr-supervision.md#core-endpoint-and-readiness) and [Core terminal and occupant continuity](../../plugins/aquarium/references/herdr-supervision.md#core-terminal-and-occupant-continuity), align socket/session resolution strictly with native `hc` (`--socket` > `--session` > `HC_SOCKET` > `HC_SESSION` > `"default"`), document `HC_TERMINAL_SOCKET` strictly as caller-context corroboration / fail-closed ambiguity check (requiring explicit `HC_SOCKET` pinning when `HC_TERMINAL_SOCKET` differs from the implicit default or when `config.toml` `socket` / `XDG_RUNTIME_DIR` alters socket placement), and adopt `python3 -I -S -B <plugin-root>/shared/probe_herdr_core.py` (with `--expected-core-id` / `--expected-pid` for recovery and pre-admission checks) as the standard macOS/Unix non-starting verification path instead of relying on `hc server status --json`.
   - Under [Core launch and submission](../../plugins/aquarium/references/herdr-supervision.md#core-launch-and-submission) and [Observation and recovery](../../plugins/aquarium/references/herdr-supervision.md#observation-and-recovery), update `hc 0.1.20` references to `observed with hc 0.1.20 through 0.1.23 (no Core version floor)` (confirming `--no-parent`, `--no-notify`, `--outlive-parent` unnecessary with `--no-parent`, and omitting `--if idle` on `done` follow-up turns).
2. [`plugins/aquarium/references/epic-squad-native.md`](../../plugins/aquarium/references/epic-squad-native.md):
   - Under [Explicit herdr-zcode Support Operators](../../plugins/aquarium/references/epic-squad-native.md#explicit-herdr-zcode-support-operators), align the `hc 0.1.20` wording to `observed with hc 0.1.20 through 0.1.23 (no Core version floor)`.
3. [`plugins/aquarium/references/tool-catalog.md`](../../plugins/aquarium/references/tool-catalog.md):
   - Under [Herdr Core](../../plugins/aquarium/references/tool-catalog.md#herdr-core), document the official upstream source `https://github.com/herdrdev/herdr-core` (noting canonical stable Git tags for `$aquarium:version` lookup while upstream binary distribution uses `releases.herdr.dev`), retire only `"or release lookup endpoint"` while keeping `"Aquarium sets no Core version floor."`, update observed examples to `observed with hc 0.1.20 through 0.1.23`, and reference `plugins/aquarium/shared/probe_herdr_core.py` for non-starting endpoint verification while preserving upstream ownership of `hc` installation and daemon lifecycle.
4. [`docs/specs/local-interfaces.md`](../specs/local-interfaces.md):
   - Under [Herdr operation handles](../specs/local-interfaces.md#herdr-operation-handles), document native `HC_SOCKET` / `HC_SESSION` resolution, `HC_TERMINAL_SOCKET` corroboration/ambiguity refusal, `config.toml` `socket` / `XDG_RUNTIME_DIR` fail-closed behavior, and the `probe_herdr_core.py` (`aquarium.herdr-core-probe/v1`) contract.
   - Under [Version inspection helper](../specs/local-interfaces.md#version-inspection-helper), update `"The 17 components rows"` to `"The 18 components rows"` and document the `herdr-core` row (`hc`/`herdr-core --version` local probe and canonical stable Git tags from `herdrdev/herdr-core`).
5. [`docs/specs/tool-integrations.md`](../specs/tool-integrations.md):
   - Update the `Herdr Core (hc)` table row (`observed with hc 0.1.20 through 0.1.23; Aquarium sets no version floor`, upstream source `herdrdev/herdr-core`) and update [Version inventory](../specs/tool-integrations.md#version-inventory) from `17` to `18` component rows, noting `herdr-core` uses canonical stable Git tags on `herdrdev/herdr-core` (`kind: "tag"`).

### Workstream 3 — `$aquarium:version` `herdr-core` (`hc`) Inventory (`17 -> 18` Components)

Verified `2026-12-25` upstream facts: `https://github.com/herdrdev/herdr-core` is public and publishes canonical `v<major>.<minor>.<patch>` Git tags (`v0.1.14`–`v0.1.23`) with zero GitHub Releases (`/releases` returns `[]` and `/releases/latest` returns HTTP `404`; upstream binary downloads use `https://releases.herdr.dev/core/latest.json`).

1. [`plugins/aquarium/skills/version/scripts/inspect_versions.py`](../../plugins/aquarium/skills/version/scripts/inspect_versions.py):
   - Add `"herdr-core": "herdrdev/herdr-core"` to `REPOSITORIES` alongside `"herdr": "herdrdev/herdr"`.
   - In `local_cli(name)`, resolve `herdr-core` via `shutil.which("hc") or shutil.which("herdr-core")`, invoke `["--version"]`, and parse `hc <semver>` / `herdr-core <semver>` (with optional `version` word and `v` prefix) using strict `valid_version()`.
   - In `latest(name)`, handle `herdr-core` strictly within `api.github.com` (zero new third-party hosts) by paginating `tags?per_page=100` and selecting the newest `canonical_stable()` (`v?\d+\.\d+\.\d+`) tag (`kind: "tag"`, `url: f"https://github.com/{repository}/tree/{tag}"`), returning `{"status": "no_release", "version": None, "reason": "no_stable_release"}` when no canonical stable tag exists (no `commits/main` fallback since `herdr-core` uses `master` and commits are not binary versions).
2. [`plugins/aquarium/skills/version/SKILL.md`](../../plugins/aquarium/skills/version/SKILL.md):
   - Update the `17`-component contract note to `18`-component `aquarium-version-report/v1` and document `herdr-core` local CLI discovery (`hc` preferred, `herdr-core` fallback) and canonical stable Git tag lookup on `herdrdev/herdr-core`.

### Workstream 4 — Automated Tests and Coupled Assertion Sync

Split `probe_herdr_core.py` tests strictly per `AQTEST-004` (no sockets or product CLI subprocesses in `test-unit`), `AQTEST-005` (`< 103`-byte Unix socket fixtures reserved for `test-int` and documented in `TESTING.md`), and `AQTEST-010` (non-duplicating pyramid: never re-executing lower-layer branch matrices in upper layers):

1. **New unit test file:** `tests/unit/test_probe_herdr_core_unit.py` (collected by `make test-unit`; native `pytest` functions/fixtures only — no `unittest.TestCase` classes per `AQ-WAIVER-001`; zero `AF_UNIX` sockets and zero product CLI subprocesses):
   - Own the complete in-memory branch matrix: CLI argument parsing, mutual exclusion, 5-level socket precedence (`--socket` > `--session` > `HC_SOCKET` > `HC_SESSION` > `"default"`), `HC_TERMINAL_SOCKET` corroboration (`hc_terminal_socket_matches_resolved`) and `terminal_socket_ambiguity` refusal without overriding `HC_SESSION`, `config.toml` `socket` override (`config_socket_override` / `config_unreadable`) and `XDG_RUNTIME_DIR` (`xdg_runtime_dir_ambiguous`) fail-closed refusals (plus bypass when `--socket` / `HC_SOCKET` is explicit), unsafe session-name rejection, full `hello` / `server.status` protocol validation (`unsupported_generation`, `missing_methods`, `core_id_mismatch`, `invalid_status`, malformed JSON, JSON-RPC error), continuity-guard branches (`endpoint_drift`, `daemon_pid_drift`), caller-context booleans, and zero raw socket-path/env leakage.
2. **New integration test file:** `tests/test_probe_herdr_core_int.py` (collected by `make test-int`; native `pytest` functions/fixtures only; no duplication of unit payload or continuity branch matrices per `AQTEST-010`):
   - Limit strictly to physical Unix-socket and OS-process adapter behaviors reusing [`tests/support/repo_config.py`](../../tests/support/repo_config.py)`::allocate_short_socket_dir()` (`<= 96` UTF-8 bytes, complying with `AQTEST-005` macOS `sun_path` limits): live `AF_UNIX` fake-daemon ready path, physical socket-boundary failure paths (`socket_missing`, `connection_refused`, `invalid_socket`, `timeout`), one representative wire-level protocol failure over the live socket, and isolated `python3 -I -S -B` CLI subprocess boundary checks (exit codes `0`/`1`/`2`, zero `.pyc` writes, and zero raw socket-path leakage on stdout).
3. [`TESTING.md`](../../TESTING.md):
   - Document `tests/test_probe_herdr_core_int.py`'s physical Unix-socket integration adapter contract and `allocate_short_socket_dir()` usage under `test-int`.
4. [`tests/unit/test_version_inspection_unit.py`](../../tests/unit/test_version_inspection_unit.py):
   - Update `17` -> `18` component count assertions and add `herdr-core` discovery (`hc` preferred, `herdr-core` fallback), version parsing, invalid-output rejection, and `herdrdev/herdr-core` canonical stable Git tag lookup tests (pagination, prerelease/non-semver filtering, empty-tag `no_release`, and version comparison).
5. [`tests/vm/recipes/mulgae_adoption.py`](../../tests/vm/recipes/mulgae_adoption.py), [`tests/unit/test_mulgae_adoption_unit.py`](../../tests/unit/test_mulgae_adoption_unit.py), and [`tests/vm/recipes/scenarios/mulgae-adoption.md`](../../tests/vm/recipes/scenarios/mulgae-adoption.md):
   - Update coupled `17` -> `18` row-count assertions for `aquarium-version-report/v1`.

## Explicit Exclusions and Non-Goals

- No edits in `herdr-zcode`, `mulgae`, or `sorage`.
- No `dev-setup-global` `hc` installer or update component (upstream `herdr-core` owns installation and daemon lifecycle).
- No `herdr-tui` deprecation, removal, or breaking contract change.
- No changes to shipped Podway `v3` YAML/JSON assets, host plugin manifests, hook scripts, `plugins/aquarium/tools/aquarium-status/*`, or root `AGENTS.md`.
- No host-state mutations or unapproved commits.

## Acceptance Criteria and Verification Contract

| ID | Criterion | Verification |
| --- | --- | --- |
| `C1` | `plugins/aquarium/shared/probe_herdr_core.py` runs stdlib-only under `python3 -I -S -B`, enforces native `hc` 5-level socket precedence (`--socket` > `--session` > `HC_SOCKET` > `HC_SESSION` > `"default"`), applies fail-closed `config.toml` `socket` / `XDG_RUNTIME_DIR` guards and `HC_TERMINAL_SOCKET` corroboration/ambiguity refusal, performs zero subprocess/daemon starts, and validates `hello` + `server.status` plus `--expected-core-id` / `--expected-pid` continuity guards. | `tests/unit/test_probe_herdr_core_unit.py` + `tests/test_probe_herdr_core_int.py` + live read-only smoke (`status: "ready"`, exit `0`; wrong `--expected-core-id` -> `endpoint_drift`, exit `1`). |
| `C2` | Probe output (`aquarium.herdr-core-probe/v1`) omits raw socket paths and raw env values from stdout, exposes `caller_context` booleans (`herdr_env_enabled`, `tui_identity_claim_present`, `hc_terminal_id_present`, `hc_terminal_socket_present`, `hc_terminal_socket_matches_resolved`), and returns documented exit codes (`0` / `1` / `2`). | Unit + integration assertions + live read-only smoke inspection. |
| `C3` | Supervision, native Squad, catalog (`"Aquarium sets no Core version floor."` with release-lookup-endpoint phrase retired), `docs/specs/local-interfaces.md` (`#herdr-operation-handles` and `#version-inspection-helper`), `docs/specs/tool-integrations.md`, and `TESTING.md` consistently reflect native `hc` precedence, `HC_TERMINAL_SOCKET` corroboration/ambiguity refusal, `config.toml` / `XDG_RUNTIME_DIR` fail-closed guards, `probe_herdr_core.py`, `observed with hc 0.1.20 through 0.1.23` (no version floor), and `18`-component version report wording. | `inspect_docs.py` (`conforming`, `0` findings) + `git --no-pager diff --check` + semantic review. |
| `C4` | `inspect_versions.py` reports `18` components including `herdr-core` (`herdrdev/herdr-core` canonical stable Git tags, `hc` preferred with `herdr-core` fallback) while preserving `herdr` and all existing component rows. | `tests/unit/test_version_inspection_unit.py` + live `python3 -I plugins/aquarium/skills/version/scripts/inspect_versions.py --offline`. |
| `C5` | Coupled `aquarium-version-report/v1` row-count assertions in `mulgae_adoption.py`, `test_mulgae_adoption_unit.py`, and `mulgae-adoption.md` match `18` rows cleanly. | `tests/unit/test_mulgae_adoption_unit.py` + `make test-prepare`. |
| `C6` | Protected paths (`.podway/procedures`, `plugins/aquarium/assets/podway/procedures`, `plugins/aquarium/assets/adaptive/reusable`, `plugins/aquarium/assets/adaptive/known-sources-v3.json`, `plugins/aquarium/assets/schemas/procedure-binding-v3.schema.json`, `plugins/aquarium/.{antigravity,claude,codex,zcode}-plugin/plugin.json`, `plugins/aquarium/hooks.json`, `plugins/aquarium/hooks`, `plugins/aquarium/hosts/{claude,codex,zcode}/hooks.json`, `plugins/aquarium/tools/aquarium-status`, `AGENTS.md`) remain byte-identical with zero untracked files, and full Tier-1 suites pass (`make test` or outer-layer `$use-gaori` `full`). | `git --no-pager diff --exit-code <pre-task-commit> -- <protected-paths>` + empty `git ls-files --others --exclude-standard -- <protected-paths>` + `ruby tests/validate.rb` + outer-layer `$use-gaori` `full` (or `make test`). |

**Verification commands during implementation:**

```bash
.venv/bin/python -m pytest tests/unit/test_probe_herdr_core_unit.py tests/test_probe_herdr_core_int.py tests/unit/test_version_inspection_unit.py tests/unit/test_mulgae_adoption_unit.py
python3 -I -S -B plugins/aquarium/shared/probe_herdr_core.py
python3 -I -S -B plugins/aquarium/shared/probe_herdr_core.py --expected-core-id invalid-core-id
python3 -I plugins/aquarium/skills/version/scripts/inspect_versions.py --offline
python3 -I plugins/aquarium/skills/docs-setup/scripts/inspect_docs.py --repository "$(pwd -P)"
git --no-pager diff --exit-code <pre-task-commit> -- .podway/procedures plugins/aquarium/assets/podway/procedures plugins/aquarium/assets/adaptive/reusable plugins/aquarium/assets/adaptive/known-sources-v3.json plugins/aquarium/assets/schemas/procedure-binding-v3.schema.json plugins/aquarium/.antigravity-plugin/plugin.json plugins/aquarium/.claude-plugin/plugin.json plugins/aquarium/.codex-plugin/plugin.json plugins/aquarium/.zcode-plugin/plugin.json plugins/aquarium/hooks.json plugins/aquarium/hooks plugins/aquarium/hosts/claude/hooks.json plugins/aquarium/hosts/codex/hooks.json plugins/aquarium/hosts/zcode/hooks.json plugins/aquarium/tools/aquarium-status AGENTS.md
test -z "$(git ls-files --others --exclude-standard -- .podway/procedures plugins/aquarium/assets/podway/procedures plugins/aquarium/assets/adaptive/reusable plugins/aquarium/assets/adaptive/known-sources-v3.json plugins/aquarium/assets/schemas/procedure-binding-v3.schema.json plugins/aquarium/.antigravity-plugin/plugin.json plugins/aquarium/.claude-plugin/plugin.json plugins/aquarium/.codex-plugin/plugin.json plugins/aquarium/.zcode-plugin/plugin.json plugins/aquarium/hooks.json plugins/aquarium/hooks plugins/aquarium/hosts/claude/hooks.json plugins/aquarium/hosts/codex/hooks.json plugins/aquarium/hosts/zcode/hooks.json plugins/aquarium/tools/aquarium-status AGENTS.md)"
make test && git --no-pager diff --check
```

Note: Static checks and unit/integration tests do not verify live agent reasoning inside `$aquarium:herdr-review` or `$aquarium:epic-squad` on `herdr-core`; those live behaviors remain for Master's separate manual functional verification.
