# ZCode/GLM Host Variation Profile

This profile defines ZCode (`zcode`, 4th-priority host) runtime delegation mechanics under the [host-neutral runtime adapter contract](../host-runtime-adapter.md) (`ADR-0015`, `ADR-0013`, `ADR-0012`; narrowed by `ADR-0017` on owner-level Sorage collaboration).

## Manifest and Native Built-In `Agent` Delegation

- **Plugin manifest and hooks:** `.zcode-plugin/plugin.json` points `"hooks"` to [hosts/zcode/hooks.json](../../hosts/zcode/hooks.json) (`matcher: "^Bash$"`, `python3 "${ZCODE_PLUGIN_ROOT}/hooks/task_commit_gate.py"`), omits Claude-only manifest keys (`agents`, `channels`, `lspServers`, `outputStyles`, `settings`, `userConfig`), and keeps plugin-root `plugins/aquarium/agents/` absent. Paired `$use-*` skills load directly from `~/.agents/skills/`.
- **Built-in `Agent` routing:** A ZCode Coordinator routes native ordinary v3 Delivery (`EE`, `TE`, `TO`, `SO`) and Release (`EX`, `EV`, `SO`) roles through ZCode's built-in `Agent` tool (`general-purpose` / `Explore`) with shared skills and direct-read references under assignment-level role boundaries and sequential shared-checkout sole-Writer ownership.
- **Harness model defaults:** Use ZCode harness defaults without hardcoding transient model IDs; unavailable internal model telemetry remains `unknown` without blocking ordinary work.

## Strict Separation from External Herdr `cli: "herdr-zcode"` `SO`

Keep native ZCode host execution strictly separate from external Herdr `cli: "herdr-zcode"` (`$use-herdr-zcode`, `ADR-0012`):

- External `cli: "herdr-zcode"` is admitted **only** for explicitly profiled read-only factual `Support Operators` in `$aquarium:epic-squad` with explicit `model` and `effort` ([epic-squad-native.md](../epic-squad-native.md)).
- It runs in interactive `build` mode with automatic approval off and explicit `--tool-allowlist` / `--tool-denylist` controls confining it strictly to read-only factual work plus intra-Squad Sorage Channel `worker` reporting (excluding all `exchange_*` tools and commands, with zero Writer, review-verdict, finding-closure, or acceptance authority).
- Never use `$use-herdr-zcode` as a generic ZCode execution fallback or bind an ordinary role to `herdr-zcode` through an alias or symlink.

## Commit Gate Hook and ZCode `0.18.0` Gating Compensation

- **Accepted ZCode `0.18.0` limitation:** `zcode.cjs 0.18.0` parses `disable-model-invocation: true` in `SKILL.md` frontmatter without error, but does not enforce runtime model-invocation suppression ([skill-invocation-gating.md](../skill-invocation-gating.md)).
- **Compensating controls:** Aquarium retains `disable-model-invocation: true` as the host-neutral SSOT across all 28 Class 1/2 skills, uses direct-read handoffs during authorized workflow transitions, keeps Track 2 proactive proposals ([planning-capabilities.md](../planning-capabilities.md)) strictly advisory so they never auto-mutate or auto-trigger gated skills on ZCode `0.18.0`, keeps every skill description `<= 1,024` chars within ZCode's `skills.metadataBudget` (`20,000` chars combined across plugin + `~/.agents/skills/` + `~/.zcode/skills/`), and relies on [hosts/zcode/hooks.json](../../hosts/zcode/hooks.json) to enforce `AQUARIUM_COMMIT_GATE=task-commit-v1` on roadmap repositories (installed marketplace plugins execute `${ZCODE_PLUGIN_ROOT}/hooks/task_commit_gate.py` without `workspace-hook-trust-v1.json`; `zcode hooks trust` manages repository workspace hooks only and must never be invoked against host `HOME` during diagnosis).

## `ZCODE_STORAGE_DIR` Isolation, Validation, and `.strict()` MCP Bounds

- **Storage isolation and validation:** ZCode stores CLI configuration and plugin state under `${ZCODE_STORAGE_DIR:-~/.zcode}`. Always isolate disposable checks and package validation with a temporary `ZCODE_STORAGE_DIR` (for example `ZCODE_STORAGE_DIR=<tmp> zcode plugins validate --json <target>`) so host state is never mutated.
- **`.strict()` MCP schema with `"alwaysLoad": false`:** Register `mulgae`, `gaori`, and `sorage` under `${ZCODE_STORAGE_DIR:-~/.zcode}/cli/config.json` `mcp.servers` using `.strict()` keys including mandatory `"alwaysLoad": false` (and matching `env.SORAGE_HOME` for `sorage`; see [tool-catalog.md](../tool-catalog.md) and [sorage-collaboration.md](../sorage-collaboration.md)).
- **Plan Mode Sorage MCP verification limit:** In historical `TASK-252` VM qualification against Sorage `v0.1.6`, non-interactive `herdr-zcode --mode plan` scheduled both `project_list` and `memo_add` and blocked both reads and writes at the non-interactive permission gate (`state=blocked:kind=permission`). Report this host limit explicitly rather than assuming Plan Mode read/write separation.

## Herdr-Paired Routing

- In `$aquarium:epic-squad`, omitted role profiles inherit ZCode's native built-in `Agent` delegation, whereas any explicit `CLI + model` role profile (including `cli: "herdr-zcode"` factual `SO` or cross-CLI pools) **always** routes fail-closed through Herdr + Sorage Channel ([epic-squad-collaboration.md](../epic-squad-collaboration.md)).
- `$aquarium:epic-handler` exposes no `CLI + model` role-profile interface and uses no Sorage Channel for internal single-host role delegation ([epic-orchestration.md](../epic-orchestration.md)); refuse explicit `CLI + model` role profiles fail-closed and redirect them to `$aquarium:epic-squad`, while honoring Master-authorized or Commander-mediated owner-level Sorage Channel/Exchange collaboration under [sorage-collaboration.md](../sorage-collaboration.md) (preserving delegated and leaf exclusions) and keeping separately selected technical completion reviews independent.
