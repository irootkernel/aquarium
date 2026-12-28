# ADR-0019: Unify Supervision on Single `herdr-core` Runtime and `[C]` Non-Focus Agent Panes

**Status:** `Accepted`

**Recorded:** `2026-12-28`

**Cross-Links:** [ADR-0008](0008-separate-development-and-production-environments.md) (host-pinned production safety), [ADR-0012](0012-herdr-tui-and-core-runtime-selection.md) (partially superseded on dual-runtime TUI/Core selection; `herdr-zcode` `SO`-only exclusion and non-starting `hc` probing preserved), [ADR-0015](0015-unified-four-host-runtime-adapter.md) (four-host runtime adapter), [ADR-0016](0016-cross-project-initiative-commander-and-dirws-runtime.md) (Initiative Commander runtime), [ADR-0017](0017-topology-first-sorage-and-proactive-planning-capabilities.md) (topology-first Sorage collaboration), [ADR-0018](0018-first-impact-rearchitecture-and-root-kernel-workspace-hygiene.md) (First Impact rearchitecture and single-plugin target)

**Acceptance scope:** Ratifies the single-`herdr-core` (`hc`) supervision model, dual-name `[C] <role>-<id>` <-> `c-<role>-<id>` mapping, non-focus `Herdr.app` Space/Tab adoption with `headless_noop` fallback, `--parent` specialist tree attachment, and caller-invariant terminal disposition adopted in [EPIC-069](../roadmap/README.md#epic-069-retire-herdr-tui-and-dev-herdr-and-unify-supervision-on-single-herdr-core-c-prefixed-non-focus-agent-panes) (`TASK-334`–`TASK-337`, Breaking Change targeting `v0.1.25`). Historical ADR bodies (`ADR-0001`–`ADR-0018`) remain unmodified. Pre-`v0.1.25` dedicated UTM macOS VM qualification and host cutover (`dev-herdr` LaunchAgents and `~/.local/bin/{dev-herdr,herdr}`) require separate release/host authorization under [ADR-0008](0008-separate-development-and-production-environments.md) and [release-policy.md](../ops/release-policy.md).

## Context

[ADR-0012](0012-herdr-tui-and-core-runtime-selection.md) introduced caller-context selection between `herdr-tui` (`herdr`, `HERDR_ENV=1`, `{herdr_session, pane}`) and `herdr-core` (`hc`, `{endpoint, terminal}`). Maintaining both runtimes created dual handle schemas, ambient `HERDR_ENV` routing fragility across inherited shell variables, duplicate supervision branches across skills and adaptive runtime modules, and separate `dev-herdr` host maintenance overhead. Meanwhile, `hc run --name` enforces `^[a-z0-9_-]{1,32}$` (no brackets, spaces, or uppercase), whereas `Herdr.app` Desktop and Mobile persist explicit tab and pane names and organize child terminals under `--parent` entries in the Agents sidebar tree.

Aquarium needs one durable, Go-portable terminal supervision boundary before Wave 4B consolidation ([ADR-0018](0018-first-impact-rearchitecture-and-root-kernel-workspace-hygiene.md)) and downstream Stage 1 `$aquarium:tool-adoption` updates (`herdr-zcode`, `mulgae`, `sorage`, `tether`, and companions), without prematurely mutating live `v0.1.24` host installations ([ADR-0008](0008-separate-development-and-production-environments.md)).

## Decision

1. **Retire `herdr-tui` / `dev-herdr` and Partially Supersede `ADR-0012`:**
   - Unify all terminal-supervised Aquarium workflows (standalone and embedded reviews, mixed `$aquarium:epic-squad` seats, delegated Coordinators under [ADR-0016](0016-cross-project-initiative-commander-and-dirws-runtime.md), and Tether-launched agent panes) onto the single **`herdr-core` (`hc`)** runtime using explicit `adapter: "herdr-core"` handles (`{endpoint, terminal, occupant}`).
   - Supersede [ADR-0012](0012-herdr-tui-and-core-runtime-selection.md)'s dual-runtime (`herdr-tui` vs. `herdr-core`) selector, `HERDR_ENV` ambient routing, and `{herdr_session, pane}` TUI handles. Legacy `herdr-tui` adapters, omitted-adapter Herdr claims, and `{herdr_session, pane}` handle fields fail closed.
   - Keep [probe_herdr_core.py](../../plugins/aquarium/shared/probe_herdr_core.py)'s `aquarium.herdr-core-probe/v1` schema — including `caller_context.herdr_env_enabled` and `caller_context.tui_identity_claim_present` — intact so unmigrated shells exporting stale `HERDR_ENV` or `HERDR_PANE_ID` variables continue to be diagnosed safely.

2. **Preserve Two Enduring `ADR-0012` Constraints:**
   - **`herdr-zcode` `SO`-only exclusion:** Exact `cli: "herdr-zcode"` remains limited strictly to read-only factual `Support Operator` (`SO`) triage in mixed `$aquarium:epic-squad` runs with zero effects and no Writer or commit authority. It is excluded from Coordinator, Evaluator, Task Owner, Release Executor, and Initiative Commander (`ADR-0016`) roles.
   - **Non-starting `hc` probing:** Aquarium probes `herdr-core` non-startingly via [probe_herdr_core.py](../../plugins/aquarium/shared/probe_herdr_core.py) (`hello` + `server.status` corroboration over Unix socket) and never auto-starts an `hc` server daemon silently during workflow discovery, dispatch, or recovery.

3. **Standardize Dual-Name Mapping (`[C] <role>-<id>` <-> `c-<role>-<id>`) via `herdr_core_pane.py`:**
   - House deterministic pane naming, spawn-argument planning, and UI adoption in the stdlib-only (`python3 -I -S -B`), Wave-4B-`RETAINED` helper [herdr_core_pane.py](../../plugins/aquarium/shared/herdr_core_pane.py) (`schema: "aquarium.herdr-core-pane/v1"`), exposing `normalize`, `plan-spawn`, and `adopt-ui` with closed exit codes (`0` ok / `headless_noop`, `1` runtime / precondition failure, `2` invalid CLI usage or grammar).
   - Map all eight Aquarium and Tether roles onto lowercase ASCII Core slugs `^c-(rev|ee|te|to|so|co|ex|tether)-[a-z0-9_-]{1,28}$` (total length `<= 32` characters) paired with `Herdr.app` display titles:

   | Role | Core Slug (`hc --name`) | `Herdr.app` UI Title | Spawn Hierarchy & Labels |
   | --- | --- | --- | --- |
   | Review main (`rev`) | `c-rev-<id>` | `[C] rev-<id>` | `--no-parent --no-notify --label subagent_pane=1` (+ Space/Tab when adopted) |
   | Review child specialist (`rev` + `--seat`) | `c-rev-<id>-<seat>` | `c-rev-<id>-<seat>` | `--parent <main_rev> --no-notify --label subagent_pane=1` |
   | Squad seats (`ee`, `te`, `to`, `so`) | `c-ee-<id>`, `c-te-<id>`, `c-to-<id>`, `c-so-<id>` | `[C] ee-<id>`, `[C] te-<id>`, `[C] to-<id>`, `[C] so-<id>` | `--no-parent --no-notify --label subagent_pane=1` (+ Space/Tab when adopted) |
   | Delegated Coordinator (`co`) | `c-co-<id>` | `[C] co-<id>` | `--no-parent --no-notify --label subagent_pane=1` (+ `owner=tether` when caller passes `--owner tether`; + Space/Tab when adopted) |
   | Exchange lease keeper (`ex`) | `c-ex-<short8>` | `[C] ex-<short8>` | `--no-parent --no-notify --label subagent_pane=1` (+ `owner=tether` when caller passes `--owner tether`; + Space/Tab when adopted) |
   | Generic ad-hoc Tether pane (`tether`) | `c-tether-<id>` | `[C] tether-<id>` | `--no-parent --no-notify --label subagent_pane=1` (+ `owner=tether` when caller passes `--owner tether`; + Space/Tab when adopted) |

   - Truncate `<id>` deterministically when needed so total slug length never exceeds `32` characters while preserving the `--seat` suffix intact; reject empty, all-punctuation, unknown-role, unknown-owner, or over-budget `--seat` inputs with exit `2`.

4. **Non-Focus `"default"`-Session `Herdr.app` Space/Tab Adoption with `headless_noop` Fallback:**
   - Top-level spawns (`--no-parent`) inspect `herdr-app ls` **only** when `probe_herdr_core.py` resolves the `"default"` session (`socket_source == "default"`, or explicit `--session default`) and `herdr-app` is reachable. Local Spaces (`machine == null`) match canonical `cwd` by exact path first, then longest strict ancestor prefix, appending `--label herdr.space=<space_id>` and `--label herdr.tab=<new_tab_id>` (`tb<32-hex>`). Because `hc 0.1.23` selects non-default endpoints through `HC_SESSION` or `HC_SOCKET` environment variables rather than `hc run` flags, `plan-spawn` reports path-free `endpoint_pin_required` and `endpoint_env_key` (`HC_SESSION` or `HC_SOCKET`) whenever callers must pin the spawned `hc` command to match the probed endpoint.
   - Post-spawn `adopt-ui` inspects local Spaces only (`machine == null`), honors `--tab-id` strictly when supplied, performs bounded retries over `herdr-app ls`, and executes only non-focus `herdr-app do tab.rename` and `herdr-app do pane.rename` — never `space.focus`, `tab.focus`, or `pane.focus`.
   - When targeting a non-`"default"` session (`--session != "default"`, `--socket`, `HC_SOCKET`, or non-`"default"` `HC_SESSION`), running a `--parent` child terminal, running headless / in a clean VM without `herdr-app`, or when the terminal is not adopted within retries, `plan-spawn` selects `ui_adoption_mode: "headless_noop"` and `adopt-ui` returns exit `0` with `status: "headless_noop"` so headless `hc` supervision never blocks.

5. **Hierarchical `--parent <main_rev>` Specialist Trees:**
   - Nested `herdr-review` specialist terminals spawned via `hc` use `--parent <main_rev_terminal> --no-notify --label subagent_pane=1` (`c-rev-<id>-<seat>`), attaching under the parent reviewer in the Agents tree instead of creating extra top-level tabs or applying Space/Tab labels.

6. **Caller-Invariant Terminal Disposition (Local Harnesses and Tether):**
   - Terminal lifecycle depends on workflow mode, never on whether the caller is a local harness ([ADR-0015](0015-unified-four-host-runtime-adapter.md)) or a remote Tether session (`--label owner=tether`):
     - **Standalone review:** Retain `[C] rev-<id>` across Repeat rounds until `AGREED` or explicit Master closure.
     - **Embedded workflow checkpoints** (`epic-handler`, `epic-squad`, `epic-validator`, `task-review`): Close immediately after verdict admission.
     - **Review child specialists:** Close immediately when the main reviewer finishes synthesis.
     - **Squad seats / delegated Coordinators / Exchange keepers / ad-hoc Tether panes:** Close at wave retirement or Epic closeout, after verified child completion, on Exchange `completed` (or Master-halted `paused`), or on ad-hoc task finish / Master request, respectively.
     - Level-2 child resources close before Level-1 parent resources; native host/Sorage collaboration rules ([ADR-0017](0017-topology-first-sorage-and-proactive-planning-capabilities.md)) remain unchanged.

## Consequences

- Runtime handle validation, skills, references, and tests converge on one explicit `herdr-core` (`{endpoint, terminal}`) contract, removing `herdr-tui` / `dev-herdr` branching and ambient `HERDR_ENV` routing risk.
- Top-level agent panes appear predictably as non-focused `[C] <role>-<id>` tabs inside the matching local `Herdr.app` Space while keeping headless and isolated-session `hc` runs fully functional via exit-`0` `headless_noop`.
- `herdr_core_pane.py` and `probe_herdr_core.py` form a self-contained, zero-third-party-import CLI pair retained across Wave 4B consolidation and amenable to future Go porting.
- Because retiring `herdr-tui` and `dev-herdr` is a **Breaking Change** for `v0.1.25`, pre-`v0.1.25` dedicated UTM macOS VM qualification (`SUITE=release-acceptance` and `ME2E-004`) gates publication, and developer-host `dev-herdr` LaunchAgent / `~/.local/bin/{dev-herdr,herdr}` removal waits for post-`v0.1.25` host upgrade under [ADR-0008](0008-separate-development-and-production-environments.md).
- Existing `ADR-0012` historical text stays untouched; partial supersession is recorded here and in the ADR index.

## References

- [ADR-0008: Separate development and production environments](0008-separate-development-and-production-environments.md)
- [ADR-0012: Select Herdr TUI or Core from verified caller context](0012-herdr-tui-and-core-runtime-selection.md)
- [ADR-0015: Unified four-host runtime adapter and selective swarm alignment](0015-unified-four-host-runtime-adapter.md)
- [ADR-0016: Cross-project Initiative Commander and isolated DIRWS runtime](0016-cross-project-initiative-commander-and-dirws-runtime.md)
- [ADR-0017: Topology-first Sorage collaboration and two-track proactive planning capabilities](0017-topology-first-sorage-and-proactive-planning-capabilities.md)
- [ADR-0018: First Impact rearchitecture and Root Kernel workspace hygiene](0018-first-impact-rearchitecture-and-root-kernel-workspace-hygiene.md)
- [EPIC-069 in the canonical roadmap](../roadmap/README.md#epic-069-retire-herdr-tui-and-dev-herdr-and-unify-supervision-on-single-herdr-core-c-prefixed-non-focus-agent-panes)
- [probe_herdr_core.py](../../plugins/aquarium/shared/probe_herdr_core.py)
- [herdr_core_pane.py](../../plugins/aquarium/shared/herdr_core_pane.py)
