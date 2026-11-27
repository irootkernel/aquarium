# Herdr TUI and Core support dossier

## Authority and implementation state

The sole consumer is [`EPIC-049`](../roadmap/README.md#epic-049-support-herdr-tui-and-core-runtimes-across-review-and-squad). The [roadmap](../roadmap/README.md) alone owns Epic and Task identity, order, dependencies, and lifecycle status. This temporary execution SOT owns detailed goal, scope, runtime selection contracts, task objectives, and acceptance evidence under the [Epic Execution SOT contract](../../plugins/aquarium/references/epic-execution-sot.md). Checklists below specify required acceptance evidence; they do not record completed work.

Predecessors: [`EPIC-044`](../roadmap/README.md#epic-044-integrate-channel-backed-epic-squad-collaboration) and [`EPIC-048`](../roadmap/README.md#epic-048-adopt-mulgae-v0128-and-herdr-zcode-global-support). This dossier also builds on committed `fec27ba` (`$aquarium:herdr-review-repeat` and standalone `$aquarium:herdr-review` `staged`-default / pane-retention behavior).

Registering this dossier does not implement code or skills, modify host state, run UTM VM jobs, stage, commit, or publish.

## Goal and scope

Support both Herdr TUI (`herdr`) and Herdr Core (`hc`) through one shared runtime selector and operation-handle contract so users can launch Aquarium review (standalone, handler-delegated, and repeat) and Squad workflows from inside a verified Herdr TUI session or from any external terminal, and execute `herdr-zcode` (`--runtime core` / `--runtime tui`) via `$use-herdr-zcode` strictly for explicitly profiled `epic-squad` Support Operators (SO).

### Scope boundaries and explicit handoffs

- **In scope (`EPIC-049`)**:
  1. Shared TUI/Core runtime selector, readiness probes, and dual-adapter handle contracts (`herdr-tui` and `herdr-core`);
  2. Pilot in `$aquarium:herdr-review`, handler-delegated Herdr review checkpoints (`$aquarium:task-handler`, `$aquarium:task-review`, `$aquarium:epic-handler`, `$aquarium:epic-validator`, and `herdr-migration.md`), and standalone `$aquarium:herdr-review-repeat` (preserving all `fec27ba` standalone consensus and pane-lifecycle invariants);
  3. Adoption in `$aquarium:epic-squad` (extending `adaptive_channel.py`, `adaptive_roles.py`, `adaptive_execution.py`, `adaptive_squad.py`, and Squad supervision references) plus `herdr-zcode` Support Operator (SO)-only integration via `$use-herdr-zcode` with fail-closed rejection on non-SO roles;
  4. Accepted ADR recording runtime selection, handle schema, and upstream ownership boundaries.
- **Symmetric Release Squad reconciliation with `EPIC-045`**:
  - Between [`EPIC-045`](../roadmap/README.md#epic-045-adopt-common-release-procedures-and-release-squad) (`TASK-198`) and `EPIC-049` (`TASK-231`), whichever lands second reconciles Release Squad dual-runtime (`herdr-tui` and `herdr-core`) adoption, shared Channel/role handles, and installed observations (following the [roadmap](../roadmap/README.md#epic-031-adopt-coordinator-evaluator-and-executor-roles-in-release-workflows) precedent) so neither Epic blocks the other. Because shared helpers (`adaptive_channel.py`) already carry Release roles (`Release Evaluator`, `Release Executor`), `TASK-231` preserves Release-role compatibility and `TASK-232` tests Release roles regardless of landing order.
  - Ordinary Handler roles (`epic-handler`, `release-handler`) continue through the Coordinator's native harness.
- **Explicit non-goals**:
  - Any non-`Support Operators` profile key (`Evaluator`, `Epic Evaluator`, `Task Evaluator`, `Task Operator`, `Task Operators`) or `Coordinator` execution through `herdr-zcode` is out of scope for `EPIC-049` (`Task Operator` / `Task Operators` also fill independent evaluation panel seats under machine role `executor`, and `Coordinator` is not a Squad profile key so existing `Unknown Squad profile role` rejection remains intact; failing closed on every non-`Support Operators` profile key keeps `herdr-zcode` strictly within `executor-only` Support Operator duties until [`EPIC-030`](../roadmap/README.md#epic-030-unify-aquarium-delivery-across-five-agent-hosts) `TASK-167` integrates native ZCode host roles).
  - Mulgae continues to own its isolated per-run `herdr-core` execution under `EPIC-048`; Aquarium retains the original Mulgae run ID and review contract whenever Mulgae is the selected review route.
  - Host-wide cross-project maintenance (`aquarium:stop-herdr` / `aquarium:resume-herdr`) stays in the separate unadopted candidate [TODO-HERDR-STOP-RESUME.md](TODO-HERDR-STOP-RESUME.md), which depends on `EPIC-049`.
  - Aquarium does not install or manage `herdr` or `herdr-core` (`hc`) binaries or overwrite user-global `~/HERDR.md`.
  - `$aquarium:herdr-review-repeat` remains strictly standalone (never wired into embedded Task, Epic, Squad, or Validation handlers or managed Podway Procedures).

## Runtime selection and handle contract

| Caller context and runtime input for a new Herdr operation | Result |
| --- | --- |
| Verified caller in a compatible local Herdr TUI session (`HERDR_ENV=1` plus verified caller pane/session under `herdr-supervision.md`, with no explicit `herdr-core` override) | Use `herdr` (`adapter: "herdr-tui"`) with existing caller-verification and pane-allocation rules. |
| Explicit `herdr-core` runtime selection, OR non-TUI caller context (`HERDR_ENV` unset/not `1` and no TUI pane identity claim, without an explicit `herdr-tui` requirement) plus verified reachable Core endpoint, CLI compatibility, and selected agent readiness | Use `hc` (`adapter: "herdr-core"`) after confirming the Core endpoint, compatibility, and selected agent readiness. |
| `HERDR_ENV=1` (or inherited TUI pane IDs) present without verified caller pane/session identity, explicit `herdr-tui` request outside verified TUI, or missing selected runtime readiness | Fail closed and report the exact caller-identity or prerequisite gap before dispatch. Never silently fall back from an unverified `HERDR_ENV=1` TUI context to `herdr-core`, and never treat environment hints alone as proof of verified TUI identity. |

### Dual-adapter operation handles and backwards compatibility

Record the selected runtime adapter and its native operation handles with the original assignment, Channel binding, or standalone review evidence, and use those exact handles for submission, waiting, output retrieval, continuity checks, and recovery. A timeout or missing reply may leave work running; reconcile that original operation before any redispatch. A lifecycle status — whether settled/terminal (`idle`, `done`, `error`) or non-terminal interaction-waiting (`blocked`, awaiting explicit permission or prompt resolution without silent auto-approval) — is lifecycle evidence only; read and match the complete result before admitting it.

| Runtime adapter | Native address tuple | Compatibility requirement |
| --- | --- | --- |
| `herdr-tui` | `{herdr_session, pane, occupant}` (plus optional `tab_id` for standalone review cleanup) | Preserves existing `adaptive_channel.py` (`TUI_ADDRESS`), `adaptive_roles.py`, `adaptive_execution.py`, and retained TUI checkpoints byte-compatibly. |
| `herdr-core` | `{endpoint, terminal, occupant}` | Added alongside `herdr-tui` across Channel participant runtime descriptors, role identity/dedup/author-separation/reuse checks, and standalone review/repeat bindings without rewriting retained `herdr-tui` records. |

### Preserved `fec27ba` standalone review and repeat invariants

- Explicit standalone `$aquarium:herdr-review` keeps its `staged` default (strictly report-only, no `git add`), unique per-operation naming (`[a-z][a-z0-9_-]{0,31}`), and default retention of the created standalone reviewer pane/terminal for optional `$aquarium:herdr-review-repeat` follow-up or explicit closure.
- Delegated, handler-envelope, and direct `$aquarium:task-review` checkpoints consume the same shared TUI/Core runtime selector and keep immediate closure of the created pane/terminal after admission (and after linked Squad Channel child-evidence recovery).
- `$aquarium:herdr-review-repeat` checks live occupant continuity against the recorded runtime handle (`herdr agent get` on `herdr-tui`; `hc get --json` on `herdr-core`), preserves `staged`-only `edit-and-converge` with `index != worktree` hunk guards, keeps `AGREED` distinct from Static Review `APPROVE` and assessment ordinals, and never adds round caps or central state files.

### `herdr-zcode` Support Operator execution (SO-only)

- Strictly when an `epic-squad` `Support Operators` profile specifies exact `cli: "herdr-zcode"` with an explicit `model` and `effort`, the Coordinator loads `$use-herdr-zcode` (installed via `EPIC-048`) alongside the active Herdr runtime contract. Reject any inferred or implicit ZCode-to-`herdr-zcode` mapping (enforcing `epic-squad-native.md` explicit-CLI-only rules).
- Fail closed in profile resolution (`adaptive_squad.py` `resolve_profiles` / `adaptive_roles.py`) whenever `cli: "herdr-zcode"` is assigned under any non-`Support Operators` profile key (`Evaluator`, `Epic Evaluator`, `Task Evaluator`, `Task Operator`, `Task Operators` — covering both delivery/investigation and independent evaluation panel seats under machine role `executor`); preserve existing `Unknown Squad profile role` rejection for non-profile keys such as `Coordinator`. Keep this Herdr `executor-only` SO restriction scoped strictly to `$use-herdr-zcode` so [`EPIC-030`](../roadmap/README.md#epic-030-unify-aquarium-delivery-across-five-agent-hosts) (`TASK-167`) preserves native ZCode Coordinator and delivery roles independently.
- On `herdr-core`, launch `herdr-zcode --runtime core` under `hc run` and supervise via `hc get --json`, `hc send --if idle --wait`, OSC 7501 state transitions (`idle`/`working`/`done`/`error` plus non-terminal interaction-waiting `blocked`), and `hc kill` fast teardown — eliminating legacy `herdr 0.9.5` custom-agent `agent prompt` limitations.
- On `herdr-tui`, preserve `$use-herdr-zcode`'s `pane run` / `pane send-text` / `pane send-keys` / `pane read` control path without impersonating a built-in agent kind.
- Define explicit permission and Sorage Channel reporting boundaries for `herdr-zcode` Support Operators: enforce read-only source boundaries (`--tool-allowlist`/`--tool-denylist` where applicable) while permitting the authorized Sorage Channel reporting path (Sorage MCP or bounded `sorage` CLI access) and preserving explicit permission-prompt handling (`build` mode `/allow` or explicitly scoped controls when `blocked`) without silent auto-approval.

## Breaking changes and migration

This Epic is **breaking** for callers adopting `herdr-core` handles in shared role/Channel helpers ([release-policy.md](../ops/release-policy.md)):

- Retained `herdr-tui` checkpoints, Squad Channels, and active sessions remain valid and readable without forced migration; existing TUI workflows continue unchanged.
- Callers selecting `herdr-core` require compatible upstream `hc` (`herdr-core`) installed on the host and updated Aquarium helpers (`adaptive_channel.py`, `adaptive_roles.py`, `adaptive_execution.py`).
- Installation-dependent candidate verification runs in the dedicated UTM macOS VM at host baseline before release.

## Task objectives and acceptance

### TASK-229: Define shared Herdr TUI and Core runtime selector and handle contract

Primary touchpoints: `plugins/aquarium/references/herdr-supervision.md`, `plugins/aquarium/references/tool-catalog.md`, `docs/specs/local-interfaces.md`, `docs/specs/tool-integrations.md`.

- [ ] Specify the deterministic runtime selection algorithm and positive inputs: verified TUI caller (`HERDR_ENV=1` + verified caller pane/session, no explicit Core override) -> `herdr-tui`; explicit `herdr-core` selection OR non-TUI context (`HERDR_ENV` absent/not `1` and no TUI pane identity claim) with verified reachable Core endpoint and selected agent readiness -> `herdr-core`; `HERDR_ENV=1` (or inherited TUI pane IDs) with unverified caller identity, explicit `herdr-tui` outside verified TUI, or missing runtime readiness -> fail-closed gap before dispatch (no silent fallback from unverified TUI to Core).
- [ ] Define the canonical `herdr-core` runtime handle schema (`adapter: "herdr-core"`, `endpoint`, `terminal`, `occupant`, `public_handle`, `runtime_session`) alongside preserved `herdr-tui` handles, covering submission, waiting, output readback, non-terminal `blocked` handling, observer-timeout recovery, and safe owned-terminal teardown.
- [ ] Document upstream `herdr-core` (`hc`) readiness checks (CLI/daemon/endpoint compatibility, agent availability, non-interference with operator's unrelated terminals/sessions) while keeping `hc` installation upstream-owned.

### TASK-230: Pilot dual runtimes in `herdr-review`, handler checkpoints, and `herdr-review-repeat`

Primary touchpoints: `plugins/aquarium/skills/herdr-review/SKILL.md`, `plugins/aquarium/skills/herdr-review-repeat/SKILL.md`, `plugins/aquarium/skills/task-handler/SKILL.md`, `plugins/aquarium/skills/task-review/SKILL.md`, `plugins/aquarium/skills/epic-handler/SKILL.md`, `plugins/aquarium/skills/epic-validator/SKILL.md`, `plugins/aquarium/references/herdr-supervision.md`, `plugins/aquarium/references/herdr-migration.md`, `plugins/aquarium/references/herdr-review-repeat.md`, `docs/implementation-tips/qualifying-herdr-review.md`.

- [ ] Wire the shared TUI/Core runtime selector into `$aquarium:herdr-review` so identical exact targets (`staged`, `head`, `commit`, `range`), reviewer settings, Review Brief, and report/child-synthesis requirements run consistently across both runtimes.
- [ ] Update handler-delegated Herdr review prerequisite gates and delegation paths (`task-handler`, `task-review`, `epic-handler`, `epic-validator`, and `herdr-migration.md`) to consume the same shared TUI/Core runtime selector instead of hard-requiring `HERDR_ENV=1` TUI-only entry, while keeping immediate closure of the created pane/terminal after checkpoint admission.
- [ ] Extend `$aquarium:herdr-review-repeat` continuity binding and closed-terminal recovery to work identically on retained `herdr-tui` panes and retained `herdr-core` terminals while preserving every `fec27ba` standalone invariant (`staged` default, `index != worktree` hunk guards, strictly standalone boundary, `AGREED` vs `APPROVE`, immediate closure for embedded/handler checkpoints).
- [ ] Specify and verify same-operation observer-timeout recovery on both `herdr-tui` and `herdr-core`, plus fail-closed rejection when `HERDR_ENV=1` caller identity is unverified or runtime prerequisites are missing.

### TASK-231: Adopt dual runtimes and `herdr-zcode` SO execution in `epic-squad`

Primary touchpoints: `plugins/aquarium/shared/adaptive_channel.py`, `plugins/aquarium/shared/adaptive_roles.py`, `plugins/aquarium/shared/adaptive_execution.py`, `plugins/aquarium/shared/adaptive_squad.py`, `plugins/aquarium/references/epic-squad-native.md`, `plugins/aquarium/references/epic-squad-collaboration.md`, `plugins/aquarium/references/workflow-roles.md`.

- [ ] Extend `adaptive_channel.py` participant runtime validation to accept both `"adapter": "herdr-tui"` (`{herdr_session, pane, occupant}`) and `"adapter": "herdr-core"` (`{endpoint, terminal, occupant}`) while keeping retained TUI Channel records and Release Squad role descriptors (`Release Evaluator`, `Release Executor`) valid and unchanged.
- [ ] Generalize `adaptive_roles.py` and `adaptive_execution.py` identity, deduplication, independent author-separation, reservation, settlement, and reuse logic across `herdr-tui` and `herdr-core` (preventing false collisions or missing-identity errors when `route == "herdr"` uses Core handles).
- [ ] Keep omitted Squad profiles native; apply the shared runtime selector to externally profiled roles, ensuring independent evaluators, single Writer enforcement, complete original result intake, and same-runtime recovery.
- [ ] Integrate `$use-herdr-zcode` (`--runtime core` on Core, `--runtime tui` on TUI) strictly for explicitly profiled `epic-squad` Support Operators (`cli: "herdr-zcode"` only; reject inferred mapping), enforce fail-closed rejection in `adaptive_squad.py` `resolve_profiles` / `adaptive_roles.py` whenever `cli: "herdr-zcode"` targets any non-`Support Operators` profile key (`Evaluator`, `Epic Evaluator`, `Task Evaluator`, `Task Operator`, `Task Operators`) while preserving existing `Unknown Squad profile role` rejection for non-profile keys such as `Coordinator`, and define read-only tool scoping, explicit non-terminal `blocked` permission handling, and Sorage Channel `worker` reporting compatibility.
- [ ] Apply the symmetric Release Squad reconciliation rule with `EPIC-045` (`TASK-198`): if `TASK-198` has already landed, reconcile Release Squad dual-runtime adoption and installed scenario coverage here; otherwise document the exact contract for `TASK-198` to adopt `EPIC-049`'s selector and dual-adapter handles directly.

### TASK-232: Add regression tests, VM scenarios, and runtime-selection ADR

Primary touchpoints: `tests/unit/test_adaptive_channel_unit.py`, `tests/unit/test_adaptive_roles_unit.py`, `tests/unit/test_adaptive_squad_unit.py`, `tests/unit/test_adaptive_execution_unit.py`, `docs/architecture-decision-records/`, `tests/vm/host_suites.json`, `tests/vm/recipes/`, `TESTING.md`.

- [ ] Add focused unit tests verifying `herdr-core` and `herdr-tui` Channel bindings (including Release Squad roles alongside Epic Squad roles), mixed-runtime coexistence, author-separation, reservation/settlement/reuse, retained `herdr-tui` backward compatibility, invalid/missing handle rejection, and fail-closed rejection of `cli: "herdr-zcode"` on every non-`Support Operators` profile key (`Evaluator`, `Epic Evaluator`, `Task Evaluator`, `Task Operator`, `Task Operators`) alongside preserved `Unknown Squad profile role` rejection (for example `Coordinator`) and inferred/implicit ZCode mapping.
- [ ] Author the ADR under `docs/architecture-decision-records/` recording TUI vs Core runtime selection, dual-adapter handle ownership, `herdr-zcode` SO-only integration boundary, and upstream `herdr`/`herdr-core` ownership (and register it in `docs/architecture-decision-records/README.md`).
- [ ] Register a dedicated manual UTM VM suite (preserving existing `squad-channel` and `epic-squad` suites) documenting guest prerequisites and preparer boundaries (`hc`, interactive Herdr TUI, Sorage, Node/npm, ZCode Desktop `>= 3.18.2`, provider CLI auth) and covering dual-runtime standalone and handler-delegated `herdr-review`, `herdr-review-repeat`, observer-timeout recovery, unverified `HERDR_ENV=1` refusal, mixed native/TUI/Core `epic-squad`, `herdr-zcode --runtime core` SO execution, and non-`Support Operators` profile-key `herdr-zcode` refusal.

### TASK-233: Qualify dual-runtime execution in UTM VM and close out

- [ ] Run the exact installed candidate in the dedicated UTM macOS VM under explicit VM authority (plus separate explicit live-request authorization before any live provider review or live `herdr-zcode` SO run; Master controls VM power and externally prepared guest prerequisites `hc`, interactive Herdr TUI, Sorage, ZCode Desktop `>= 3.18.2`, and provider CLI authentication), covering:
  - One actual review in a verified `herdr-tui` caller and one from outside TUI via `herdr-core` (`hc`), plus one handler-delegated Herdr review checkpoint on `herdr-core` verifying immediate owned-terminal closure, observer-timeout recovery, and unverified `HERDR_ENV=1` refusal;
  - Standalone `$aquarium:herdr-review-repeat` continuity and owned-terminal cleanup on `herdr-core` alongside TUI non-regression;
  - Mixed native and `herdr-core` `epic-squad` execution, including an actual `herdr-zcode --runtime core` Support Operator reporting through Sorage Channel with clean teardown and zero orphan processes, fail-closed refusal when `herdr-zcode` is configured on any non-`Support Operators` profile key (`Evaluator`, `Epic Evaluator`, `Task Evaluator`, `Task Operator`, or `Task Operators`), and interpretation of retained `herdr-tui` records;
  - Verified zero-drift consumer restoration.
- [ ] Record exact candidate/tool identities, observations, and explicit `unverified` classifications (naming the exact missing guest prerequisite such as absent interactive Herdr TUI pane or logged-out provider CLI, or declined live-request authorization) in `tests/vm/README.md` and `TESTING.md`.
- [ ] Obtain Master's overall acceptance, promote durable outcomes to canonical documentation (`docs/specs/*`, `docs/architecture/*`, `README.md`, `README.ko.md`, `PRIVACY.md`, `TERMS.md`, `CHANGELOG.md`), replace `Detailed SOT` with `Canonical Outcomes` in [docs/roadmap/README.md](../roadmap/README.md#epic-049-support-herdr-tui-and-core-runtimes-across-review-and-squad), remove this entry from [docs/todo/README.md](README.md), and delete this dossier under the approved closeout envelope.

## Verification and review boundaries

- Local automated checks (`make test`, focused Python unit tests, `inspect_docs.py`, `ruby tests/validate.rb`, `git diff --check`) verify structure, parsers, and helper behavior only; they do not prove installed skill behavior, interactive TUI/Core supervision, or live provider execution.
- Candidate installation, upgrade, and host-touching checks run exclusively in the dedicated UTM macOS VM without mutating host state or patching installed caches. Master owns VM power and prepares externally owned guest prerequisites (`hc`, interactive Herdr TUI session, Sorage, Node/npm, ZCode Desktop `>= 3.18.2`, and provider CLI logins); Aquarium neither installs `hc`/`ZCode.app` nor authenticates users.
- Live provider review and live `herdr-zcode` Support Operator runs require separate explicit live-request authorization from Master and never run implicitly during offline setup or ordinary tests. Any scenario blocked by an unavailable guest prerequisite (for example headless SSH without an interactive Herdr TUI daemon pane or an unauthenticated provider CLI) or declined live authorization must be recorded explicitly as `unverified` in `tests/vm/README.md` and `TESTING.md`.

## Durable promotion and deletion

| Accepted content | Durable owner |
| --- | --- |
| Runtime selection, dual-adapter handles, and upstream ownership | New ADR in [architecture decision records](../architecture-decision-records/README.md), [local interfaces](../specs/local-interfaces.md), and [tool integrations](../specs/tool-integrations.md) |
| Review, handler checkpoint, repeat, and Squad dual-runtime supervision + `herdr-zcode` SO-only contract | [Herdr supervision](../../plugins/aquarium/references/herdr-supervision.md), [Herdr migration](../../plugins/aquarium/references/herdr-migration.md), [Herdr review repeat](../../plugins/aquarium/references/herdr-review-repeat.md), [Squad role coordination](../../plugins/aquarium/references/epic-squad-native.md), [Squad collaboration](../../plugins/aquarium/references/epic-squad-collaboration.md), and [workflow roles](../../plugins/aquarium/references/workflow-roles.md) |
| Installed verification evidence and manual qualification guide | [TESTING.md](../../TESTING.md), [qualifying-herdr-review.md](../implementation-tips/qualifying-herdr-review.md), and [tests/vm/README.md](../../tests/vm/README.md) |

- [Cross-project stop and resume](TODO-HERDR-STOP-RESUME.md) remains an unadopted candidate depending on `EPIC-049`.
- [Multi-host unification](TODO-MULTI-HOST-UNIFICATION.md) (`EPIC-030`) consumes `EPIC-048` and `EPIC-049` Canonical Outcomes before five-host packaging and ZCode host integration (`TASK-167`).
- At `EPIC-049` closeout, promote all remaining durable facts, replace the roadmap's `Detailed SOT` with `Canonical Outcomes`, remove the `docs/todo/README.md` index entry, and delete this temporary dossier without archiving a copy.
