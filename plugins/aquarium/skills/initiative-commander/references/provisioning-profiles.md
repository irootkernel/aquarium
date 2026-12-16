# Provider-Neutral Provisioning Profiles and Propagated Guardrails

This reference defines the provider-neutral provisioning schema compiled by [initiative-commander](../SKILL.md) through [host-runtime-adapter.md](../../../references/host-runtime-adapter.md) across all four supported hosts (`agy`, `claude`, `codex`, `zcode`), plus the operational guardrails propagated into every child Epic Coordinator.

**Global prohibition:** Never hardcode transient model IDs into Aquarium skill prose, references, or default templates. Resolve concrete models from user-supplied profiles, host defaults, or live host model catalogs (such as AGY `swarm{action:"models"}`) at runtime.

## 1. Provider-Neutral Provisioning Schema

The `Initiative Execution Envelope` binds four optional, provider-neutral configuration sections:

```yaml
commander_launch:
  cli: "<agy|claude|codex>"        # Coordinator-eligible CLI only; herdr-zcode FORBIDDEN
  model: "<current-active-model-or-user-selected>"
  effort: "<low|medium|high>"      # optional, passed via native CLI interface when supported
  permissions: "<explicit-pre-authorized-launch-flags-or-interactive>"

squad_profiles:                    # Applied to Epics routed to $aquarium:epic-squad
  EE: { cli: "<cli>", model: "<model>", effort: "<effort>" }
  TE: { cli: "<cli>", model: "<model>", effort: "<effort>" }
  TO: [{ cli: "<cli>", model: "<model>", effort: "<effort>" }]
  SO: { cli: "<cli|herdr-zcode>", model: "<model>", effort: "<effort>" }  # optional

handler_profile:                   # Applied to Epics routed to $aquarium:epic-handler
  mode: "<native-default|agy-selective-swarm-pinned>"
  role_models:                     # Only for Master-authorized single-host AGY selective swarm
    EE: "<live-catalog-selection>"
    TE: "<live-catalog-selection>"
    TO: "<live-catalog-selection>"
    SO: "<live-catalog-selection>"
  completion_review: "<herdr|mulgae|subagent-review|waived>"

supervision_hints:                 # Optional, non-authoritative coordination reminders
  - "<concise provider-neutral reminder forwarded verbatim to child CO/EE/TE>"
```

- **Defaults when omitted:**
  - `commander_launch` defaults to Commander's **current host and current active model** (falling back to the host's configured default only when current-model telemetry is unavailable) **only when** that host is Coordinator-eligible (`agy`, `claude`, or `codex`); when Commander runs on ZCode, `commander_launch` requires an explicit Coordinator-eligible CLI profile (see Section 2).
  - Omitted `squad_profiles` inherit the child Coordinator's native host delegation (`configuration: "current-coordinator"`).
  - Omitted `handler_profile` uses the child host's native default (Invoke-First on AGY, namespaced `aquarium:*` agents on Claude Code, native subagents on Codex, native built-in `Agent` on ZCode) with the explicitly selected `completion_review` route.
- **No silent model swaps:** Never silently switch a Master-pinned model or invoke `swarm{action:"model"}` without explicit Master direction or pre-disclosed quota-recovery authority ([host-runtime-adapter.md](../../../references/host-runtime-adapter.md#quota-recovery-and-prohibition-on-silent-model-swaps)). Never invoke `/teamwork`.

## 2. Strict `ADR-0012` `herdr-zcode` Exclusion from `commander_launch`

`ADR-0012` restricts external `herdr-zcode` strictly to **read-only factual Support Operator (`SO`)** seats inside `$aquarium:epic-squad` (launched in interactive `build` mode with read-only `--tool-allowlist` and intra-Squad Channel `worker` reporting, never `exchange_*` or Coordinator duties):

- **`commander_launch` MUST NEVER select `herdr-zcode`:** Reject any envelope or profile that sets `commander_launch.cli` to `herdr-zcode` (or attempts to launch a Level-1 child Epic Coordinator on `herdr-zcode`) fail-closed before dispatch.
- **When Commander itself runs on ZCode:** Commander MUST require an explicit Coordinator-eligible CLI profile in `commander_launch` (such as `agy`, `claude`, or `codex`) before launching Level-1 child Epic Coordinators via Herdr. Never fall back silently to `herdr-zcode` or an unapproved CLI.
- **Permitted `herdr-zcode` placement:** `herdr-zcode` may appear **only** in `squad_profiles.SO` with explicit `model` and `effort`, compiled under [herdr-supervision.md](../../../references/herdr-supervision.md#core-launch-and-submission) and [zcode.md](../../../references/hosts/zcode.md).

## 3. Compilation Through the Unified Four-Host Runtime Adapter

Compile every child launch through [host-runtime-adapter.md](../../../references/host-runtime-adapter.md) and the matching per-host profile (`agy`, `claude`, `codex`, `zcode`):

| Child Host (`commander_launch.cli`) | `$aquarium:epic-handler` Compilation | `$aquarium:epic-squad` Compilation |
| --- | --- | --- |
| **Antigravity (`agy`)** | Defaults to Invoke-First (`invoke_subagent`). Allows Master-authorized selective `swarm` live-catalog pinning (`swarm{action:"models"}`) recorded strictly as runtime execution provenance (leaving `adaptive_roles.py` / `adaptive_squad.py` unchanged). Rejects `CLI + model` role profiles fail-closed (redirect to `epic-squad`). | Profile-omitted runs use native host delegation (or same-model AGY `swarm` locked to `configuration: "current-coordinator"`). Any explicit `CLI + model` entry in `squad_profiles` routes fail-closed through Herdr + intra-Epic Sorage Channel. |
| **Claude Code (`claude`)** | Single-host native delegation via bundled `hosts/claude/agents/*.md` (`model: inherit`). Rejects `CLI + model` role profiles fail-closed. | Omitted roles use native `aquarium:*` agents; explicit `CLI + model` `squad_profiles` route fail-closed through Herdr + intra-Epic Sorage Channel. |
| **Codex (`codex`)** | Single-host native Codex subagents on sequential shared checkout; `--no-daemon` verified whenever launched via Herdr Core. Rejects `CLI + model` role profiles fail-closed. | Omitted roles use native Codex subagents; explicit `CLI + model` `squad_profiles` route fail-closed through Herdr + intra-Epic Sorage Channel. |
| **ZCode (`zcode`)** | Not eligible in `commander_launch` (`ADR-0012`). When Commander runs on ZCode, child Coordinators launch on an explicit Coordinator-eligible CLI (`agy`, `claude`, or `codex`). | External `herdr-zcode` is permitted strictly as read-only factual `SO` inside `squad_profiles` via Herdr + intra-Epic Sorage Channel `worker` seat. |

For every child launch, preserve host-isolated `PreToolUse` commit-gate hooks (`AQUARIUM_COMMIT_GATE=task-commit-v1`) and verify that any non-interactive execution permissions are explicitly bound in the approved launch profile rather than bypassed interactively.

## 4. Propagated Operational Guardrails

Include these mandatory operational invariants in every Level-1 child Epic Coordinator launch brief:

1. **Strict child role separation:**
   - **`CO` (Coordinator):** Owns orchestration, authority checks, Podway mutations, Git staging/commits, Sorage Channel/Exchange mutations (when authorized), and Decisions. Does **not** perform hands-on technical diagnosis/repair or impersonate an independent Evaluator.
   - **`TO` (Task Operator / sole Writer):** Owns implementation, test edits, documentation edits, technical diagnosis, and repair strictly within granted scope (at most one active mutating Writer per checkout).
   - **`SO` (Support Operator):** Performs bounded read-only factual collection, log extraction, or reproduction; zero Writer, verdict, or lifecycle authority.
   - **`TE` / `EE` (Task / Epic Evaluator):** Strictly **report-only evaluation** against original requirements and actual artifacts; zero implementation, repair, nested dispatch, or acceptance mutation.
2. **Anti-over-verification:** Stop remediation as soon as required acceptance criteria and due verification gates pass; do not invent speculative requirement tightening or redundant full-suite reruns without a changed input or concrete risk trigger.
3. **Stall guards and escalation hygiene:** Monitor child progress via native Herdr wait/observation; inspect occupant state before intervening, never blindly resend prompts, and escalate repeated stalls, interactive CLI prompts, auth/quota failures, or scope drift to Master instead of looping indefinitely.
4. **Dependency-aware exact-SHA evidence reuse:** Reuse a passing Tier-1 whole-candidate check only when all four invariants match ([cross-project-e2e.md](cross-project-e2e.md#1-tier-1-per-epic-full-test-gate-and-exact-sha-reuse)): exact candidate repository tree SHA, relevant dependency revisions/digests, exact check command, and execution environment.
5. **Verbatim `supervision_hints` forwarding:** Forward any user-supplied `supervision_hints` verbatim into child `CO`/`EE`/`TE` briefs as non-authoritative coordination reminders without mutating closed `resolve_profiles` keys or expanding effect authority.
