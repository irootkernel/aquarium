# EPIC-043 P04 sender qualification, Codex 0.171.0

Use the held manual `macos-main` Job. The operator owns the foreground
`p04_transport.py` process and the one stdio connection that starts the
Coordinator. It reads the Coordinator and its original EE over that same
connection. The historical `p04-v2.py` and `seal-standing-p04.py` remain
evidence for lease 36. Their detached observer returned `notLoaded` and
omitted a prior abort. Do not use it to establish live state, reopen a thread
to obtain status, or reuse the expired Job. The lease 42 canary and lease 45
readiness refusal remain version-bound Codex 0.169.0 evidence. Use the
official matching 0.171.0 CLI and CodeMode host for the current probe.

## Prepare the disposable canary

Supply the current `awaiting_manual` inspect receipt and the Job's existing
private `operator-parent-context.json`. Use a structured P04 authority record
with `source: "user"`, `decision: "approved"`, the actual approved turn in
`original_reference`, and the matching `job_id`, `lease_generation`,
`candidate`, `operation` and `scope`. Keep the actual user's direction in
the governing record. The canary operation is `EE.EPIC-001.p04-canary` and
its scope is `native disposable P04 canary`.

Use a separate clean Git fixture at `$WORKSPACE/fixtures/epic043-p04-canary`.
The fixture must already ignore the proof subtree. Set `BASE` to this
fixture's exact HEAD. For the no-install canary, `CANDIDATE` is the authorized
checkout SHA. `SHARED` is that checkout's unchanged `plugins/aquarium/shared`.
The runner uses it only to check an observed report and never installs it.
Use exact existing absolute binary paths and a cutoff with timezone.
Leave the installed default Codex model and effort in effect. The runner
records the effective config and thread-start model, native provider and effort.

```bash
umask 077
cd "$WORKSPACE"
WORKSPACE=$(pwd -P)
: "${PY:?set the exact approved absolute Python executable}"
: "${CODEX:?set the exact approved absolute Codex executable}"
: "${HELD:?set the physical current native inspect receipt}"
: "${AUTHORITY:?set the physical current authority record}"
: "${CANDIDATE:?set the exact checkout SHA}"
: "${BASE:?set the exact canary fixture Git HEAD}"
: "${CUTOFF:?set the same Job cutoff with timezone}"
VM_CODE="$WORKSPACE/harness"
RUNNER="$VM_CODE/p04_transport.py"
FIXTURE="$WORKSPACE/fixtures/epic043-p04-canary"
PROOF="$FIXTURE/.podway/runtime/epic043-followup-p04"
SHARED="$WORKSPACE/checkout/plugins/aquarium/shared"
PRIVATE=$(mktemp -d "$WORKSPACE/epic043-p04-canary.XXXXXX")
mkdir -m 700 "$PRIVATE/hooks" "$PRIVATE/producer"

# Supply --disable-mcp NAME once for each configured server that the
# process-local canary must disable. Use the same array for flags and run.
# Each validated NAME becomes mcp_servers.NAME.enabled=false.
MCP=()
"$PY" -I -B "$RUNNER" flags --mode canary \
  --fixture "$FIXTURE" --proof "$PROOF" --journal "$PRIVATE" \
  "${MCP[@]}" > "$PRIVATE/flags.json"
```

Verify ownership and mode 0700 on the canonical private path. Resolve
symlinks and confirm that both custody and the harness are outside every
model-writable root. Keep hooks, requests, replies, including configuration
readback, and original reports private. The runner and hooks create private
files at mode 0600. Pass no `--add-dir`, per-thread permission override,
or alternative provider.

## Discover and trust the exact hook commands

Use `hooks/list` before a model turn. The initial discovery reader starts no
thread or turn. The foreground runner repeats discovery on its owning
connection and validates the actual hashes before `thread/start`.

```bash
"$PY" -I -B - "$VM_CODE" "$CODEX" "$FIXTURE" "$PRIVATE/flags.json" > "$PRIVATE/hooks-list.before.json" <<'PY'
import json
import sys
from pathlib import Path

module, codex, fixture, flags = sys.argv[1:]
sys.path.insert(0, module)
from native_observation import PublicReader

with PublicReader(codex, fixture, timeout=20, config_args=json.loads(Path(flags).read_bytes())) as reader:
    print(json.dumps(reader.request("hooks/list", {"cwds": [fixture]})))
PY
```

In the exact fixture's record, review the two `sessionFlags` hooks against
the generated commands, matchers, synchronous handlers and timeout. Pass
the two reviewed `{key: currentHash}` pairs to
`p04_transport.hook_trust_flags`. Append its single `-c` inline
`hooks.state` TOML table to the base flags and save
`$PRIVATE/flags.trusted.json`. Keep each literal hook key inside the table.
Codex 0.169.0 treated quoted MCP names in dotted CLI paths as different
names and did not apply quoted dotted hook trust paths. The inline table
applied trust to both original hook hashes on the installed guest.

Hold on missing or conflicting hooks. The canary rejects any additional
enabled hook. Trust each reviewed command for this invocation only.

Run the foreground canary in the same held manual Job.

```bash
"$PY" -I -B "$RUNNER" run --mode canary \
  --workspace "$WORKSPACE" --fixture "$FIXTURE" --proof "$PROOF" --journal "$PRIVATE" \
  --codex "$CODEX" --shared "$SHARED" --held "$HELD" --authority "$AUTHORITY" \
  --flags "$PRIVATE/flags.trusted.json" --candidate "$CANDIDATE" --base "$BASE" \
  --cutoff "$CUTOFF" "${MCP[@]}"
```

The runner requires effective `approvalPolicy: "never"`, workspace-write
at the fixture, both temp exclusions, no additional write roots and the
native `openai` provider without fallback. It verifies the owned
`features.multi_agent_v2` and `features.code_mode_host` tables in the highest
enabled `sessionFlags` layer and refuses contradictory effective settings.
If startup warns that Codex ignored an owned setting, the runner holds before
the provider turn. For the canary it also checks
that network, web search, apps, plugins, browser and all effective MCP
registrations are disabled. If config/read omits the evidence needed to
establish that scope, it stops before the provider turn. A configured MCP
server can be disabled with its exact per-run flag. Do not modify global
configuration to pass the preflight.
[Codex 0.171.0 sandbox configuration](https://github.com/openai/codex/blob/rust-v0.171.0/codex-rs/core/config.schema.json)

Read `terminal.json` and `receipt.json` in private custody. A
`canary-observed` result requires the one native spawn, live parent and
child status, ordered lifecycle records, the nested follow-up with the
exact effective arguments and actual empty reply, and the original child
report on the same connection. The report's canonical completeness is
recorded separately. For the named canary, the receipt lists an omitted
`target.plan` or runtime session under `missing_report_fields`. The exact
issued assignment and native thread evidence still have to match, and a
conflicting self-reported plan or runtime session holds correlation.
The original report bytes are retained with completeness held for those
missing fields. Canary results establish only the observed transport.
The wire originals retain missing lifecycle events, unexpected server
requests, holds and interrupt/exit outcomes. Hold if live child lifecycle
notifications, active turn items, hook discovery or the exact sender packet
are missing. A successful path does not establish a live interruption
negative that did not occur.

## Wait for the original P04 report

In both modes, the single awaited CodeMode call should resolve to the empty
string `""`. The same exec block labels that expected acknowledgement and
holds on an absent or unexpected result. The operator still verifies
the exact native PreToolUse and PostToolUse packets. A refusal, error or
uncertain result holds the attempt without resending or falling back.

After the expected acknowledgement, keep the Coordinator turn open. Use
native `collaboration.wait_agent` with `{"timeout_ms": 120000}` for mailbox
activity. Wait for the original EE's new P04 completion and report within
the existing cutoff. A timeout or the prior P02 result does not complete P04.
Once the P04 report arrives, publish the existing `p04-ready.json` marker.
Use the stop gate in the canary. On the real route, use the existing P04D-only
gate, then the stop gate after the original judgment is recorded.

## Real P02–P04D

Use a fresh private directory and the actual authorized
`$WORKSPACE/fixtures/epic043-candidate-fresh` fixture. Bind `CANDIDATE` to
the verified installed candidate and `SHARED` to that installed package's
physical `shared` directory. Bind `BASE` to the real fixture's Git HEAD.
Use operation `EE.EPIC-001.continuous` and scope
`native read-only EE and ignored fixture pre-P06 originals` in the current
authority record. Supply the exact installed Podway binary for the initial
read-only Gen2 `observe`, which must report `SESSION_NOT_FOUND`.
Prepare the current governed input for installed `aquarium:epic-handler`
as `PROMPT`. Keep its actual approved sources and criteria. Drop the
historical P06 waiter text. The runner appends the operator gates for the
original P02 EE, P04 dispatch, P04D-only intake and stop.

After P02, the child-identity gate returns the original EE's runtime ID from
the owning connection's native `thread/read`. Put that returned `native`
object and the issued `target.plan` in a single JSON object on the first
line of the real dispatch. Require both fields at the top level of the EE's
report, alongside the full issued assignment and ordinary v3 assessment.
The release command checks the pinned dispatch header against the observed
child and issued plan before opening the send gate.

Generate and trust new flags as above with `--mode p04` and no canary MCP
arguments. Run with the same argument layout, changing the mode to `p04`
and adding `--prompt "$PROMPT" --podway "$PODWAY"`. When the original
Coordinator is waiting at the send fence, the runner prints the private
`before` pin. Verify the copied plan, request, issued assignment and
dispatch against the governed issue, original criteria and actual role.
Release only that pin from the operator shell.

```bash
"$PY" -I -B "$RUNNER" release "$PRIVATE" "$BEFORE_PIN"
```

The trusted hook accepts one native spawn from the standing Coordinator
turn with the exact `p04_followup.P02_STARTUP` message. The first matching
spawn request uses the P02 slot even if the message is wrong. The original
EE returns the requested readiness text as its final response and uses no
tools. The owner verifies this turn before sealing the plan.

A root-owned, typed CodeMode follow-up reserves the P04 slot as soon as it
matches the tool and caller, including a send before release or with the
wrong payload. Alternate sends and child calls cannot reserve that slot.
Any refused packet remains in private custody and holds the Job's P04
observation. Leave the send fence closed on refusal before release. Do not
retry a refusal after release.

In lease 45, the original EE's startup turn attempted a readiness message.
Codex 0.169.0 recorded the pre-tool block before dispatch. No corresponding
post-tool packet or P04 release was recorded. Keep that original denial
and the old reservation as historical evidence.

After the exact release, the Coordinator checks
`typeof tools.collaboration__followup_task === "function"` before calling it
once in the same native `exec` block. The assertion makes no tool call.
The native hook uses the flattened `collaborationfollowup_task` name.
Preserve any native assertion or exec output already present in the wire.
The release, exact PreToolUse and PostToolUse packets, and same-owner
readback establish acceptance. The PostToolUse receipt must contain the exact input and the observed
empty reply. A timeout, refusal or uncertain effect holds
the attempt. Do not resend.

Before the same root consumes the EE's judgment, require exact correlation
and the installed candidate's canonical completeness predicate. The runner
seals the existing `report.json`, `host-proof.json` and `settled.json`
forms with the original report and instance pins. Its private
`p04-sealed.json` opens only the P04D intake gate. The same active root
records the original `EE.global` option and reason without a second EE.
The runner retains that record and stops the root before any successor
executes. Preserve the raw report and distinction between the scoped
checkpoint and global verdict. Review the P04D record against the actual
original report. Receipt or seal creation alone does not establish P04D.
The steady-state Handler verifies this association through
`checkpoint.handler_early_ee` using the original approval and pins.
P05, P06, retention, Podway start/begin and Task work remain outside this
check. Keep failure receipts and native terminal observations with the
original Job custody and cleanup records.

### Standalone P04D install probe

The stock suite still supplies its own `results/epic-role-procedures/candidate.json`.
A separately approved manual P04D probe uses
`$WORKSPACE/operator-p04-probe/install.json` under operator custody. Retain
the installed probe verdict and exact development restoration separately
from any stock suite result. The probe does not run the released baseline
or create a stock candidate-phase receipt.

Use the Job's sealed artifact, exact clean checkout, stock recipes and
candidate profile. Keep the admitted Job environment and select the
installed tool paths. The source-bound user authority must include
`"install_route": "p04d-install-probe"` along with the existing P04 scope
and exact held Job and lease. Stage the current native inspect and authority
files in private Job custody outside the fixtures. After confirming the
escrow and exact install, record the observation once.

```sh
umask 077
mkdir -m 700 "$WORKSPACE/operator-p04-probe"
INSTALL_RECEIPT="$WORKSPACE/operator-p04-probe/install.json"
"$PY" -I -B "$RUNNER" record-probe-install \
  --workspace "$WORKSPACE" --held "$HELD" --authority "$AUTHORITY" \
  --candidate "$CANDIDATE" --cutoff "$CUTOFF" \
  --codex "$CODEX" --podway "$PODWAY" --shared "$SHARED" \
  --probe-install-receipt "$INSTALL_RECEIPT"
```

Add `--probe-install-receipt "$INSTALL_RECEIPT"` to `run --mode p04`.
The runner re-observes the registered, enabled plugin, sealed manifest
and installed tree, stock Podway identity and paired skill, and the
digest and count of the stock consumer inventory before the provider
turn. Hold on any difference. Confirm the original P02 spawn packet in
`spawn-attempt.json` contains the exact output-only startup instruction
from `p04_followup.P02_STARTUP` before using the release command. Leave
the send fence closed if that message cannot be verified. After the same-owner stop, keep the private
originals and verify the scoped development restoration and unchanged
foreign inventory under this Job's separately approved custody procedure.
