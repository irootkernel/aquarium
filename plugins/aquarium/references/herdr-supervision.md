# Herdr review supervision

The installed `hc` help and skill own single-runtime **`herdr-core` (`hc`)**
control (`ADR-0019`, partially superseding `ADR-0012` dual-runtime selection
while preserving `ADR-0012`'s `herdr-zcode` `SO`-only exclusion and non-starting
`hc` probing). Legacy `herdr-tui` (`herdr`, `HERDR_ENV=1`, `herdr agent`,
`herdr pane`) and `dev-herdr` are retired and fail closed. Native `hc` contracts
govern launch, submission, waiting, output and recovery. Aquarium supplies the
exact target and complete Review Brief, admits the report and adjudicates its
content. Review semantics belong to [review-contract.md](review-contract.md);
native control remains upstream-owned. Do not emulate Orca Run, Task, Dispatch,
Delivery or settlement objects.

## Readiness and caller context

Herdr Review, handler checkpoints, explicitly profiled Squad roles, and Level-1
Initiative child Coordinators use the
[shared runtime selector](#select-a-runtime-for-new-work) for new operations.
Standalone Repeat uses the original operation's recorded `herdr-core` binding.
Use the [catalog](tool-catalog.md#herdr) for `herdr-core` diagnosis. Peer
routes keep their own prerequisites.

Use verified caller context and native returned `hc` IDs. Preserve the
canonical checkout and caller working directory (except for cross-repository
Level-1 child Coordinator launches governed by
[cross-repository Level-1 child Coordinator supervision](#cross-repository-level-1-child-coordinator-supervision)).
Remote review is outside this contract. Do not rely on UI focus or infer IDs
from examples. Use the [Core readiness contract](#core-endpoint-and-readiness)
before every launch or recovery call.

## Fresh reviewer and submission

Plan deterministic dual-name slugs and non-focus `Herdr.app` Space/Tab adoption
through `plugins/aquarium/shared/herdr_core_pane.py` (`c-<role>-<id>` <->
`[C] <role>-<id>`) under [Core launch and submission](#core-launch-and-submission).
Launch one fresh uniquely named agent of the explicitly selected kind on the
pinned Core endpoint, passing requested native model or effort arguments through
the supported native interface. Verify the kind and identity actually
established.

A startup-blocked or not-ready agent remains available for observation. Inspect
it, preserve the operation, and ask the user before answering approval or
question UI. Do not submit until that same requested agent is ready for input.
Do not switch kind, reuse another reviewer or create a second terminal as
recovery.

Follow [Core launch and submission](#core-launch-and-submission) for `hc send`
submission and `hc wait` observation. A submission response alone proves
neither observed work nor a completed review. Correlate the requested fresh
agent with observed activity. The native settled state wait is lifecycle
evidence, not a report or a per-turn completion receipt. A bounded observer
timeout leaves the reviewer running. Aquarium adds no retry caps or cumulative
wait budgets.

## Main reviewer and native children

Use the selected fresh agent as the main reviewer under
[review strategies](review-strategy-contract.md). It uses multiple native
subagents and adds UI expertise where applicable. Each receives the exact
candidate, Brief and bounded focus; collect actual reports through native
handles, then synthesize under the main reviewer's provenance. When nested
`herdr-review` specialist terminals are spawned via `hc`, attach them under
the parent reviewer with `--parent <main_rev> --no-notify --label subagent_pane=1`
(`c-rev-<id>-<seat>`, no Space/Tab labels) so they nest in the Agents tree
instead of opening extra top-level tabs, and close them immediately once the
main reviewer finishes synthesis. The caller supervises the same Herdr
operation; children do not create replacement resources or independent review
rounds. Retain available child references and evidence without requiring hidden
executor telemetry.

## Complete output and uncertain results

For an approved Squad Channel context that passed preflight, bind the main
reviewer to the original review operation, exact target and expected native
child seats. The main reviewer collects and synthesizes the child results
through native handles, then uses the inherited Channel for upstream delivery.
Read every required child report or native reference under the original review
operation. Preserve the Channel body and sequence while recovering missing or
mismatched evidence from that reviewer. Record `unavailable` only when the
original recovery has established the gap cannot be filled. Standalone review
uses the `herdr-core` native output path.

Use [result handoff](review-result-handoff.md) for production, submission and
recipient readback. Native output or host-returned reports need no extra file.
File fallback preserves the existing result and is not another assessment.

Check [receipt-bound continuity](#core-terminal-and-occupant-continuity) before
reading the pinned terminal with `hc read`. Expand the native read as needed.
Require the complete purpose-specific result and every applicable completion
criterion. If a larger read cannot recover the report, ask the same live,
input-ready reviewer to save its existing result as Markdown in an allowed
temporary location and read the full file. Use this fallback only for recovery.

On observer timeout, stalled submission, blocked UI or lost observation, follow
[observation and recovery](#observation-and-recovery). Keep prior reports,
findings and the original submission. Never blindly resend, replace the reviewer,
or answer a prompt on the user's behalf. Report `failed` or `incomplete` with
available native references if identity, target or report coverage cannot be
established.

An embedded route change needs explicit authority and authoritative safe state
under the shared routing contract. Keep the current operation while active or
uncertain, and preserve findings, consumed ordinals and remaining correction
authority. A failed or incomplete operation consumes no assessment ordinal.

## Review output boundary

Review-related temporary files, native state, tool output and reports may use
external temporary locations or Git-ignored runtime paths in the checkout.
Examples such as `/tmp`, `/private/tmp` and `$TMPDIR` are not an allowlist;
applicable repository temporary-file guidance still applies. Select an allowed
location under that guidance for the output-recovery fallback. This permission
does not cover tracked or non-ignored files, Git state, or a symbolic link that
writes into a protected path. Report retained files used to deliver the result;
routine temporary output needs no inventory or automatic cleanup.

## Admission and pane disposition

Admit completion only when readiness, fresh reviewer identity, submission/activity
correlation, applicable target and Brief, and the complete result are established.
The result includes the expected children's roles, statuses, reports or native
report references, and the main synthesis, including UI coverage when applicable.
A missing required child report leaves the operation incomplete; preserve its
available references and report the gap.

Immediately before admission, repeat both
[Core continuity checks](#core-terminal-and-occupant-continuity) even if output
was already recovered. Recheck the applicable Git target through the authorized
read-only Git surface. For `staged`, confirm the live HEAD-to-index transition
still matches the inspected candidate; for committed targets, retain the
resolved object basis. A changed mutable target prevents approval. This does
not create a fingerprint, snapshot or guarantee that bytes stayed unchanged
between reads.

Record bounded native references and outcomes separately from technical findings
and workflow acceptance. Use `backend-check-result=not-provided`; Herdr provides
no backend CI or Aquarium immutable-capture guarantee.

Caller-invariant owned-resource disposition after successful result admission
and evidence recording depends on the workflow mode—never on whether the caller
is a local harness (`ADR-0015`) or Tether (`--label owner=tether`):

- **Delegated, handler-envelope, and `task-review` checkpoints** (any review
  dispatched through an approved handler envelope or Review Brief, including
  `task-handler`, `epic-handler`, `epic-squad`, `epic-validator`, and direct
  `$aquarium:task-review` on the `herdr` route, as well as linked Squad Channel
  delivery after any required child-evidence recovery completes): these
  checkpoints do not invoke `$aquarium:herdr-review-repeat` and require fresh
  reviewers on later ordinals. Close the created terminal immediately after
  successful admission and evidence recording under the
  [owned-resource rules](#owned-resource-disposition).
- **Direct standalone `$aquarium:herdr-review`**: retain the created `[C] rev-<id>`
  terminal by default so the user can continue with
  [Herdr Review Repeat](herdr-review-repeat.md). Report the observed disposition
  with the exact Core `endpoint` (verified `core.id`), terminal address,
  `core_slug` / `ui_title`, and reviewer identity. A retained Core terminal may
  already be `finished`. Report that state so the user knows live reuse is
  unavailable. If the conversation ends without a follow-up decision, leave the
  resource for the user to manage with the reported handle. Close only the owned
  terminal and verify its disposition when the user is done prompting that
  reviewer:
  1. *No repeat*: the initial standalone request asked for one-shot immediate
     closure, or on a subsequent turn the user explicitly closes or declines
     follow-up or moves past the review to unrelated or post-review work (such
     as local-only edits or committing), after confirming review ownership and
     `idle` or `done` for a live reviewer, or matching finished-terminal evidence
     for Core cleanup.
  2. *Repeat completed*: `$aquarium:herdr-review-repeat` finishes with `AGREED`,
     or the user confirms concluding after `DEADLOCKED`, `NEEDS_USER_DECISION`,
     or `USER_LIMIT_REACHED`.
- **Review child specialists (`c-rev-<id>-<seat>`)**: close immediately when
  the main reviewer finishes synthesis (before closing the main reviewer).
- **Squad seats / delegated Coordinators / Exchange keepers / ad-hoc Tether
  panes**: close at wave retirement or Epic closeout, after verified child
  completion (Level-2 before Level-1), on Exchange `completed` (or Master-halted
  `paused`), or on ad-hoc task finish / Master request, respectively.

While the operation is working, failed, blocked or unknown, or the user is
still deciding or has asked to retain a standalone reviewer, leave the resource
intact for same-operation recovery or user control. Preserve the caller and all
unrelated terminals, tabs and workspaces. Never stop or restart the `hc` server.

Keep reports and transient identities under the [evidence residency contract](evidence-residency.md).
Do not promote them as Mulgae hardening-deferral evidence. Static checks do not
prove native agent behavior; qualification requires actual agent observations
and manual skill verification.

## Shared runtime selection and operation handles

Herdr Review, handler checkpoints, externally profiled Squad roles, and Level-1
Initiative child Coordinators record `adapter: "herdr-core"`, `public_handle`,
`runtime_session`, and the native address `{endpoint, terminal, occupant}` in
the original operation evidence, where `endpoint` is the verified `core.id`.
Standalone Repeat consumes that binding. Squad Channel participants and linked
review checkpoints require `adapter: "herdr-core"`. Legacy `herdr-tui`
adapters, omitted-adapter Herdr claims, and `{herdr_session, pane}` TUI
addresses fail closed (`ADR-0019`). The operation handle schemas in
`docs/specs/local-interfaces.md` define the Channel and role projections.
Recovery uses the recorded `herdr-core` binding without selecting a runtime
again.

### Select a runtime for new work

Aquarium supervises a single runtime: **`herdr-core` (`hc`)**. Legacy
`herdr-tui` and `dev-herdr` are retired (`ADR-0019`). A stale TUI identity
claim is a nonempty inherited value in `HERDR_WORKSPACE_ID`, `HERDR_TAB_ID`,
`HERDR_PANE_ID`, `HERDR_SESSION`, or `HERDR_SOCKET_PATH` (matching
`probe_herdr_core.py`'s `caller_context.tui_identity_claim_present`), or user
or workflow evidence asserting a `herdr-tui` caller pane. Evaluate these cases
in order for every new launch, including a seeded Repeat replacement:

| Caller context or request | Selection |
| --- | --- |
| Explicit `herdr-tui` or `dev-herdr` request | Refuse fail-closed (`ADR-0019` retired `herdr-tui` and `dev-herdr`); do not fall back silently. |
| `HERDR_ENV=1` or any stale TUI identity claim present | Refuse fail-closed before dispatch, even when `HC_TERMINAL_ID` or `HC_TERMINAL_SOCKET` is also set; clear leaked `HERDR_*` TUI markers first. `probe_herdr_core.py` emits `caller_context.herdr_env_enabled` and `caller_context.tui_identity_claim_present` safely without echoing raw values. |
| `HERDR_ENV` unset or not `1`, with no stale TUI identity claim | Select `herdr-core` (`adapter: "herdr-core"`), including from inside a `herdr-core` terminal where `HC_TERMINAL_ID` or `HC_TERMINAL_SOCKET` is set. |

Inherited markers can be stale or contradictory. Neither ambient markers nor UI
focus or cwd prove caller identity. Report the specific identity or readiness
gap and hold the operation without falling back to a retired runtime.

For a seeded Repeat replacement, require the selector result to match
`adapter: "herdr-core"` and the original verified Core `core.id`. Retained
binding, closure evidence and user approval do not clear stale TUI claims or
endpoint drift. Refuse and report the exact gap if caller verification fails or
the adapter or endpoint does not match.

For a delegated checkpoint, carry `adapter: "herdr-core"` and private native
routing context from that checkpoint's preflight in the approved handoff.
Revalidate the actual caller and endpoint against that handoff before launch or
Brief transmission. Hold and report any mismatch without switching endpoints.
If a reviewer has already started, preserve the original operation for recovery.

For a new linked Squad Channel checkpoint, verify before launch or Brief
transmission that the approved Channel binding specifies
`adapter: "herdr-core"`. Hold on malformed or legacy `herdr-tui` bindings. Bind
the verified reviewer before sending the Brief. Preserve any existing
operation and its original Channel binding through recovery.

### Core endpoint and readiness

Resolve the target Core socket using native `hc` 5-level precedence (fail-closed):

1. Explicit `--socket <path>` (mutually exclusive with `--session`).
2. Explicit `--session <name>` (`${XDG_STATE_HOME:-~/.local/state}/herdr-core/<name>/<name>.sock`, rejecting empty values, `..`, NUL, control characters, and `./\:*?"<>|`).
3. Caller environment `HC_SOCKET` (when non-empty).
4. Caller environment `HC_SESSION` (same session-name validation and state-home mapping).
5. Native implicit `"default"` session (`${XDG_STATE_HOME:-~/.local/state}/herdr-core/default/default.sock`).

When resolving via `--session`, `HC_SESSION`, or implicit `"default"` (neither
`--socket` nor `HC_SOCKET` supplied), refuse rather than guessing if
`${XDG_CONFIG_HOME:-~/.config}/herdr-core/config.toml` declares a non-empty
`socket` override (`config_socket_override`) or cannot be safely parsed to prove
absence (`config_unreadable`), or if `XDG_RUNTIME_DIR` is non-empty
(`xdg_runtime_dir_ambiguous`); require explicit `--socket` / `HC_SOCKET` pinning.

Treat `HC_TERMINAL_SOCKET` strictly as caller-context corroboration and a
fail-closed ambiguity check—it **never** overrides `--socket`, `--session`,
`HC_SOCKET`, or `HC_SESSION` (preventing split-brain attestation where the probe
checks daemon B while native `hc` targets daemon A). When resolving the implicit
`"default"` session and `HC_TERMINAL_SOCKET` is non-empty and differs from the
default socket's normalized real path, hold with `mismatch` /
`terminal_socket_ambiguity` and pin `HC_SOCKET` / `--socket` explicitly for both
the probe and subsequent `hc` calls. Resolve and pin one endpoint and its native
routing context; refuse ambiguity. Do not discover or attach to another session,
including an isolated Mulgae Core session. Read terminal output and send input
only on terminals owned by the operation.

On macOS/Unix, run the stdlib-only non-starting probe before dispatch and before
recovery from a lost or failed reply instead of relying on `hc server status --json`:

```text
python3 -I -S -B <plugin-root>/shared/probe_herdr_core.py [--socket <path> | --session <name>] [--expected-core-id <id>] [--expected-pid <pid>] [--require-method <name> ...] [--timeout <seconds>]
```

The probe checks `stat.S_ISSOCK`, never executes `hc` or starts/restarts a
daemon, sends JSON-RPC 2.0 `hello` (`{"generation": 1}`) and `server.status`
(`{}`) over `AF_UNIX`, validates compatible `generation`, non-empty `version`
and `core.id`, required methods, matching `status.core.id`, and positive integer
`status.pid`, and reports bounded `aquarium.herdr-core-probe/v1` JSON (including
`caller_context.herdr_env_enabled` and `caller_context.tui_identity_claim_present`)
without raw socket paths or raw environment values. Use `hc server status --json`
only where the installed platform contract establishes that it cannot start Core.
Hold when the required non-starting checks are unavailable. Resolve the exact
selected agent executable separately. Before sending input, confirm the owned
live terminal has the requested agent and settings and is ready for input. For
an OSC 7501 agent's first input, require `reported: true` and
`status.state: "idle"`.

Use `hc run`, `hc get`, `hc send`, `hc wait`, `hc read`, `hc kill`, and `hc rm`
for authorized review, Repeat and Squad operations against the pinned endpoint.
Use a native non-starting flag or transport where upstream provides one. Where
a CLI call can auto-start Core, the daemon can disappear between the check and
the call (`ADR-0019` preserves `ADR-0012`'s non-starting `hc` probing rule).
Never call `hc server start` or `hc server restart` as part of dispatch or
recovery.

### Core terminal and occupant continuity

Before reading recovery output and again immediately before admitting a report,
rerun the non-starting probe
(`python3 -I -S -B <plugin-root>/shared/probe_herdr_core.py`) against the pinned
endpoint with `--expected-core-id <core_id>` and `--expected-pid <pid>` to
confirm the daemon's `core.id` and process identity (`endpoint_drift` /
`daemon_pid_drift` hold immediately). Then query the exact receipt `address` with
`hc get --json` on that pinned endpoint. Match `address`, `created_ms`, effective
`argv`, canonical `cwd`, program `pid`, and `program_started_ms` to the receipt
and original occupant evidence. Corroborate the agent and cwd through native
foreground evidence when available. Record the verified `core.id` as the
canonical `endpoint` in standalone, Repeat, handler and Squad evidence. Keep
socket paths and routing aliases in private native routing context.

Require `state: "live"` for input and live Repeat reuse. A `finished` terminal
allows readback and admission when all the receipt and occupant checks still
prove the original program instance and the complete report matches its
submission, target and Brief. Hold on missing or mismatched proof, a lost
endpoint or a changed daemon identity. Recheck the original endpoint and
operation before acting on an uncertain reply or admitting cleanup evidence.

### Core launch and submission

Plan every new Aquarium or Tether terminal with the stdlib-only, non-starting
helper `plugins/aquarium/shared/herdr_core_pane.py`
(`schema: "aquarium.herdr-core-pane/v1"`, zero focus commands, zero raw socket
paths in JSON output):

```text
python3 -I -S -B <plugin-root>/shared/herdr_core_pane.py normalize --role <rev|ee|te|to|so|co|ex|tether> --id <token> [--seat <seat>] [--owner tether]
python3 -I -S -B <plugin-root>/shared/herdr_core_pane.py plan-spawn --role <role> --id <token> --cwd <abs-dir> [--seat <seat> --parent <main_rev>] [--owner tether] [--session <name> | --socket <path>]
python3 -I -S -B <plugin-root>/shared/herdr_core_pane.py adopt-ui --terminal <id> --ui-title <title> [--tab-id <id>] [--session <name> | --socket <path>] [--retries <1..20>] [--retry-delay <0..5>]
```

- **Dual-name mapping (`normalize`):** Choose an `<id>` that yields a unique
  per-operation `core_slug` after truncation. Deterministic lowercase ASCII
  slugs matching `^c-(rev|ee|te|to|so|co|ex|tether)-[a-z0-9_-]{1,28}$` (total
  length `<= 32` characters, truncating `<id>` while keeping `--seat` intact)
  pair with `Herdr.app` titles:

  | Role | Core Slug (`hc --name`) | `Herdr.app` UI Title | Hierarchy & Labels |
  | --- | --- | --- | --- |
  | Review main (`rev`) | `c-rev-<id>` | `[C] rev-<id>` | `--no-parent --no-notify --label subagent_pane=1` (+ Space/Tab when adopted) |
  | Review child specialist (`rev` + `--seat`) | `c-rev-<id>-<seat>` | `c-rev-<id>-<seat>` | `--parent <main_rev> --no-notify --label subagent_pane=1` |
  | Squad seats (`ee`, `te`, `to`, `so`) | `c-ee-<id>`, `c-te-<id>`, `c-to-<id>`, `c-so-<id>` | `[C] ee-<id>`, `[C] te-<id>`, `[C] to-<id>`, `[C] so-<id>` | `--no-parent --no-notify --label subagent_pane=1` (+ Space/Tab when adopted) |
  | Delegated Coordinator (`co`) | `c-co-<id>` | `[C] co-<id>` | `--no-parent --no-notify --label subagent_pane=1` (+ `owner=tether` when `--owner tether`; + Space/Tab when adopted) |
  | Exchange lease keeper (`ex`) | `c-ex-<short8>` | `[C] ex-<short8>` | `--no-parent --no-notify --label subagent_pane=1` (+ `owner=tether` when `--owner tether`; + Space/Tab when adopted) |
  | Generic ad-hoc Tether pane (`tether`) | `c-tether-<id>` | `[C] tether-<id>` | `--no-parent --no-notify --label subagent_pane=1` (+ `owner=tether` when `--owner tether`; + Space/Tab when adopted) |

- **Spawn plan & endpoint pinning (`plan-spawn`):** Validates preconditions via
  `probe_herdr_core.py` and emits `hc_argv` starting with `hc run --bg --json`,
  `--no-parent` (or `--parent <main_rev>` for child specialists), `--no-notify`,
  `--name <core_slug>`, `--cwd <cwd_real>`, and `--label subagent_pane=1` (plus
  `--label owner=tether` when requested). On the `"default"` session
  (`socket_source == "default"` or explicit `--session default`) for top-level
  spawns, if `herdr-app ls` matches a local Space (`machine == null`, exact
  `cwd` first then longest strict ancestor prefix), it adds
  `--label herdr.space=<space_id> --label herdr.tab=<tb32hex>` and returns
  `ui_adoption_mode: "herdr_app_space_tab"`. Because `hc 0.1.23` selects
  endpoints via `HC_SESSION` or `HC_SOCKET` environment variables rather than a
  `--session` flag on `hc run`, `plan-spawn` emits path-free
  `endpoint_pin_required` and `endpoint_env_key` (`HC_SESSION` or `HC_SOCKET`);
  callers must pin the matching env var on the spawned `hc` subprocess whenever
  `endpoint_pin_required` is `true`. When `endpoint_env_key` is `HC_SESSION`,
  also remove any inherited `HC_SOCKET` from every `hc` call in the operation,
  because `HC_SOCKET` outranks `HC_SESSION`.
- **Non-focus UI adoption (`adopt-ui`):** After spawning, runs bounded retries
  against `herdr-app ls` (local Spaces only, honoring `--tab-id` when supplied)
  and invokes only non-focus `herdr-app do tab.rename` and
  `herdr-app do pane.rename` (never `space.focus`, `tab.focus`, or
  `pane.focus`). On non-`"default"` endpoints, headless hosts without
  `herdr-app`, or un-adopted terminals after retries, `adopt-ui` exits `0` with
  `status: "headless_noop"`. Skip `adopt-ui` whenever `plan-spawn` returned
  `ui_adoption_mode: "headless_noop"` (including `--parent` child terminals).

Append the requested interactive agent command and native model/effort flags to
`hc_argv`, and retain the launch receipt. Codex requires `--no-daemon` in its
effective command, including when a template supplies the command. `hc --skill`
(observed with `hc 0.1.20 through 0.1.23`, no Core version floor) documents
that Codex commands otherwise execute outside Core. Hold before launch if the
effective Codex command cannot be verified.

`--no-parent` and `--no-notify` are mandatory for top-level Aquarium-owned
helpers (`--outlive-parent` is unnecessary when `--no-parent` is passed);
record both policies in operation evidence. Retained standalone and Squad
helpers survive the Coordinator's exit, and Core does not type parent
notifications into the Coordinator's input. Child specialist terminals use
`--parent <main_rev> --no-notify`. The operation owner remains responsible for
teardown.

Deliver the complete Brief as one logical assignment. Pass a multiline Brief
as one quoted `TEXT` argument to a single `hc send` only when the selected
receiver supports one paste as one turn. Hold the send if that mode cannot
deliver one turn. For an explicitly profiled
[ZCode Support Operator](epic-squad-native.md#explicit-herdr-zcode-support-operators),
follow `$use-herdr-zcode`. Launch the verified executable in interactive
`build` mode with `--runtime core`, explicit model and effort, and the scoped
`--tool-allowlist`. Keep the prompt and `--prompt-file` out of startup.
Before the first input, verify `reported: true`, `status.state: idle`, `turn: 0`
and the requested model and effort, then verify the Channel worker binding.
Deliver each ZCode prompt as one nonempty line with no embedded newlines. For
longer context use an authorized read-only file reference on that line.

For a first send after launch and readiness, use `hc send --json --if idle --wait`.
A separate Squad Channel worker initialization prompt at `turn: 0` consumes
that guard. Send the factual assignment as a follow-up after verifying
initialization settlement and observing `done`. Use `hc send --json --wait`
without `--if idle` (observed with `hc 0.1.20 through 0.1.23`, no Core version
floor, which rejects `--if idle` on `done`). Before follow-up input, verify the
same live occupant, readiness, exclusive submission authority and, for the
ZCode worker, the same Channel binding. Retain the full Brief, submission and
wait observations, and their correlation to the original occupant and turn.

### Observation and recovery

Use `hc wait` for the recorded terminal. As observed with `hc 0.1.20 through 0.1.23`
(no Core version floor), exit `124` from a waiting `hc run` means the observer
timed out while the program keeps running. `wait` with `reason: timeout` is a
check-in. Process an interruption with `reason: message` before resuming the
wait. `send --wait` with `not_started` requires inspection before any resend.
Keep native errors with their command and receipt (`3 not_found`,
`7 needs_target`, `9 blocked`, `10 status_mismatch`, `11 finished`). Use the
installed native help and skill for current behavior.

After verifying Core continuity, read the owned terminal when OSC 7501 reports
`blocked`. Wait for an explicit decision only when the output shows an actual
pending permission request or question. Keep `--force` and automatic approvals
off. For interactive ZCode, a failed turn can also report `blocked`, for example
after an authentication, quota or rate-limit failure. Handle that as a failed or
stopped turn. Hold for recovery if the output cannot establish which case
applies. For a verified pending ZCode request, report the prompt and hold the
original operation. Master can decide the request through an attended TTY using
`hc attach "$terminal"` on the verified owned terminal. Otherwise hold for an
authorized cleanup and re-scoped attempt. Keep approval commands out of `hc send`
and raw Core input. An unattended attach pipe is outside this path. ZCode
`--non-interactive` can end the run with a terminal `blocked` result. `idle`,
`working`, `done`, and `error` describe agent activity. `live` and `finished`
describe the terminal. Admit only the complete result correlated to the original
occupant, submission, target, and Brief, with any required child evidence. Use
`hc read` for Core output and the existing
[result handoff](review-result-handoff.md) when output recovery is needed.

On an uncertain delivery, keep the reservation open. Reconcile native state and
output on the pinned endpoint and terminal before resuming observation or
considering another send. If a launch receipt is lost, use scoped launch
metadata, such as `--label op=<id>` if recorded, to establish ownership. A name
match is only a recovery lead. If ownership remains unverified, report the
recorded name and endpoint, hold the operation, and do not read the candidate's
output, send input, kill it, or remove it.

### Owned-resource disposition

Apply the [admission and pane disposition rules](#admission-and-pane-disposition)
to the recorded `herdr-core` terminal. Verify ownership and occupant
continuity before `hc kill` on a live terminal. Confirm the same terminal is
`finished` before `hc rm`, then verify absence at the pinned endpoint. If a
kill or remove reply is lost, verify the endpoint and read the same terminal's
disposition before any retry. Require live occupant proof for another kill,
matching finished-terminal evidence for remove, or confirmed absence for
completed removal. Hold on identity drift or unconfirmed disposition. Preserve
the admitted result and report any unresolved cleanup separately. On Unix,
`hc kill` does not sweep deliberately detached processes. For ZCode, identify
the wrapper and its owned app-server before stopping. Verify both exited and
check the terminal process group for surviving owned descendants. Require
confirmed settlement of any such descendants before `hc rm` or a re-scoped
attempt.

The [Repeat continuity contract](herdr-review-repeat.md#prior-binding-continuity-and-closed-pane-recovery)
and [Repeat skill gate](../skills/herdr-review-repeat/SKILL.md#verify-or-recover-reviewer-continuity)
govern retained binding, confirmed closure and the user's explicit approval of
a seeded replacement. Repeat remains standalone.

## Cross-repository Level-1 child Coordinator supervision

When top-level [initiative-commander](../skills/initiative-commander/SKILL.md)
launches a Level-1 child Epic Coordinator (`$aquarium:epic-handler` or
`$aquarium:epic-squad`) under an approved `Initiative Execution Envelope`
(`ADR-0016`), apply the following cross-repository supervision rules on top of
the single `herdr-core` contract above:

- **Cross-repo Level-1 launch `cwd` and `ADR-0012`/`ADR-0019` eligibility:**
  Select `herdr-core` via the
  [shared runtime selector](#select-a-runtime-for-new-work), plan the spawn with
  `herdr_core_pane.py` (`c-co-<id>` <-> `[C] co-<id>`), and launch each Level-1
  child Coordinator in its **owning repository's canonical Git checkout
  (`cwd`)** rather than Commander's own workspace (`~/.aquarium/initiative_podways/`
  or Initiative Home checkout). Strictly enforce `ADR-0012` (preserved by
  `ADR-0019`): `herdr-zcode` is never eligible as a Level-1 child Coordinator
  (`commander_launch`); it remains confined to read-only factual `SO` duties
  inside `$aquarium:epic-squad`.
- **Persist-before-dispatch recovery handles:** Immediately after allocating the
  Core terminal and verifying occupant readiness—and **before** submitting the
  child Epic launch brief—persist `adapter: "herdr-core"`, verified `core.id`
  `endpoint`, terminal address, `core_slug`, occupant identity, target
  repository root, and Epic ID in Commander's `DIRWS` runtime metadata (or
  opt-out recovery handoff). On crash or `resume`, inspect and reattach or
  verify that persisted handle first; never spawn a duplicate Coordinator in the
  same repository checkout while an unverified handle exists.
- **Mandatory Master escalation of child CLI interactive permission prompts:**
  Commander must **never** click through, send approval keystrokes to (`hc send`,
  raw input, or unattended attach), or answer interactive host permission or
  tool prompts on Master's behalf. Whenever a child CLI enters a pending
  interactive prompt (`blocked` or visible approval UI), inspect the owned
  terminal, report the exact prompt and handle, hold the operation, and escalate
  to Master. Non-interactive child execution requires explicitly pre-authorized
  launch permissions bound in the approved launch profile.
- **Level-1 Initiative Channel downstream control via `herdr-core` and
  Level-1/Level-2 isolation:** When Master's approved `Initiative Execution Envelope`
  activates the recommended **Level-1 Initiative Channel** (`adaptive_channel.py`
  / `$supervise-channel` for `Commander` `main`, `$report-channel` for child `worker`/`judge` under [sorage-collaboration.md](sorage-collaboration.md)),
  `Commander` (`main`) cannot post on Sorage Channels and therefore delivers all
  downstream directives, `P06`/closeout relays, and follow-ups through the
  persisted nested `herdr-core` terminal while child Coordinators (`worker`)
  report compact upstream `report`, `question`, and `relay_request` payloads on
  the Level-1 Channel. Any child `$aquarium:epic-squad` **Level-2 Intra-Epic Squad
  Channel** remains strictly disjoint (separate `invocation_id` and Channel
  UUID; cross-Channel correlation fails closed with `channel-mismatch`). Apply
  phase-scoped O(1) canonical verification inside affected child Git
  repositories and mint a fresh native-length handle (`<= 64` scalar / `<= 256`
  UTF-8 bytes) after confirmed `stage-participant-retired` retirement or
  failed-Coordinator replacement.
- **Level-2-before-Level-1 terminal cleanup ordering:** A Level-1 child
  Coordinator running `$aquarium:epic-squad` or Herdr-backed review checkpoints
  may own Level-2 Squad worker or reviewer terminals (and nested
  `--parent <main_rev>` specialist terminals). Before closing any Level-1 child
  Coordinator terminal under
  [owned-resource disposition](#owned-resource-disposition), verify that every
  Level-2 terminal owned by that child is killed, confirmed `finished`, and
  removed cleanly (including descendant settlement before `hc rm`). Preserve
  unrelated user terminals, tabs, workspaces, and the `hc` server.
