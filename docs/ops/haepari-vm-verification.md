# Haepari VM verification

Aquarium's managed VM adapter submits immutable suites through the installed
Haepari release controller. Haepari owns scheduling, manual occupancy, collection
and Job cleanup. Aquarium recipes own guest installation, assertions and consumer
restoration. The persistent guest is not reset.

The [consumer contract](../../plugins/aquarium/references/haepari-integration.md),
[VM guide](../../tests/vm/README.md) and [testing authority](../../TESTING.md)
own the interfaces and scenarios. [Release policy](release-policy.md)
selects one managed `release-acceptance` Job. TASK-090 qualified this path
against its exact installed candidate; the [VM guide](../../tests/vm/README.md#qualified-pilot-and-limits)
records the observed outcomes and limits. Each release retains its own
exact-candidate verification and distribution identity requirements.

## Historical EPIC-033 combination Job (retired in `TASK-251`)

Historical note: `SUITE=haepari-combination` (and its legacy `AQUARIUM_VM_COMBINATION_PROFILE` / `AQUARIUM_VM_COMBINATION_INPUT` inputs, no longer read by `host_wrapper.py`) were retired in `TASK-251`. Haepari job/lock environment inheritance, lock exclusions, and recovery assertions are preserved across [Mulgae adoption](../../tests/vm/recipes/scenarios/mulgae-adoption.md), `guard-failure-probe`, and `tests/unit/` Haepari tests, and [Four-host qualification](../../tests/vm/recipes/scenarios/four-host-qualification.md) covers multi-host coexistence and cleanup. Historically in EPIC-033, the scenario supplied the finite phases, native prior-plugin transition, isolated clean home, and case map (with P's selected input kept below 48MiB) alongside pinned official Sorage/Haepari downloads and complete unpublished executables in whole archives or verified guest custody. A separate custody Job installs no
baseline tools. Retain its original receipt and artifacts until last-consumer
settlement. P verifies those bytes again before target installation; its native
input digest covers declarations, not untransported external artifacts. Do not
split files, use a custom server or silently substitute a different executable.
Keep current/previous Podway inputs separate from the slim combination root.

While P holds capacity, the host queues the distinct source-bound Q once.
Finish every P case, stage originals, settle consumers, verify the retained target
inventory, stage again and create the native manual-completion template.
CO fills current native identity/revision fields and performs completion.
After P's native collection/cleanup releases capacity, finish and export the
original Q, then join P/Q receipts and events in the Task report. P never waits
for Q's completed result. Do not resubmit either Job to recover observation.

## TASK-101 transition and reduction handoff

TASK-100 rehearsed this order: observe the released combination,
disable its channel through the installed Codex public configuration interface,
verify the interim state while the original launcher/runtime remains in place,
then preserve and remove only the approved legacy paths before target upgrade.
The original pre-removal observation acknowledged native boolean `false` at the
selected plugin server key, kept the plugin/package unchanged and observed the
original launcher/runtime present. A later interim observation reported effective
`enabled=false`, zero exposed tools and successful ordinary status/setup without
implicit reinstall. An unavailable runtime-status value remains unavailable;
server-list presence alone does not establish launch or effective enablement.
The later protected-path absence observation is a separate step.

Host execution retains its separate approval and exact installed identity:

1. Take the fresh passive producer/home inventory and record the current release,
   marketplace, native configuration key and preservation decision. Include deferred
   Dolgorae/Gul legacy references even though their functional adoption is excluded.
2. Use the installed native `config/value/write` interface to set the observed
   plugin's `aquarium-dev` server selector to boolean `false`, keeping the plugin
   enabled and released package bytes intact. Verify fresh-context behavior and
   ordinary status/setup while the original launcher/runtime still exists.
3. Before any move or removal, inventory processes by exact executable and runtime
   paths, including launcher and MCP consumers. Require no running actor for those
   paths. End an active session through its supported native owner operation or
   wait on that same operation until settled; preserve its state and never
   invalidate a session or use a name-based kill to clear the inventory.
4. Detach only the approved owned references/hooks/services after their consumers
   settle. Remove the launcher/runtime next and the shared legacy root last,
   under its explicit preservation/disposal decision. Keep production ledgers,
   unrelated hooks, account homes and the selected Haepari installation intact.
5. Re-observe the effective selector after any plugin upgrade. Keep original
   failures and use the native contract for a stale override. Source retirement
   and a later installed package require their own exact-candidate verification.

Passive inventory covers enrollment/request/worker/generation-lease metadata,
existing process/service registrations, hooks and `core.hooksPath`, launcher and
PATH references, status/setup consumers and effective plugin declarations across
selected Codex homes and the installed Claude edition. Deduplicate physical homes,
complete relevant native pagination and record source, time, ownership, active or
recovery dependency and disposition. Use an observation only when it cannot start
a daemon; inaccessible or partial sources remain unknown. Removing source grants
no host-state effect or producer broker operation.

The [canonical retirement contract](../specs/development-channel.md) and
[current qualification boundary](../../tests/vm/README.md#task-102-current-qualification)
own the retained scope. The finite consumer inventory selects these reductions:

| Owner | Retained requirement and TASK-101 action |
| --- | --- |
| Candidate builder / digest | Move the build-only capability into a host-only VM helper before deleting the legacy manager. Keep consumed manifest identifiers/fields and digest parity, then remove retired build interfaces. |
| Host wrapper | Retain saved spec/key and installation binding, same-Job recovery, receipt-bound exports and owned observer teardown. Simplify duplicate queue/deadline policy only with an equivalent native contract. |
| Profile / suite validation | Retain exact component/skill identity, declared suite/output paths and input safety. Consolidate duplicated native-limit checks; confirm external/dynamic callers before deleting test-only comparison helpers. |
| Guest recipes / fixtures | Retain installation assertions, guest preservation, original evidence and consumer cleanup. Delete obsolete tests/fixtures with their removed behavior; historical age alone proves no redundancy. |
| Setup / status / MCP consumers | Remove retired channel consumers after builder relocation, preserve ordinary setup and historical ledger rows, and update affected contracts/runbooks. Reconcile the canonical `Cancelled` lifecycle in the docs inspector without relabeling withdrawn work. |

Keep the tested target in the dedicated guest. Frozen partial Task/Epic fixture
sessions may remain as evidence after their actors settle; the native startup
consumer contract does not require cancelling them. Preserve original archive
members through collection. Record canonical QA recovery roots, protected
preexisting peers and last-consumer binary custody as intentional retention,
with their actual owners and removal conditions. Haepari's native Job cleanup
and later last-consumer disposal remain separate from consumer settlement.

## TASK-101 observed retirement scope

The accepted host transition, shared-channel removal and fresh development
operation keep their original observation date and installed identity. The first
non-installing VM observation was incomplete: required identity, consumer and
post-cleanup outputs were missing. Its corrected observation verified the five
declared outputs and finite protected before/after facts on the retained earlier
guest. Consumer preservation and native cleanup remain separate results.

Cold TASK-102 integration consumed the original source and both results. The
one-off executable and its instructions are retired after the Coordinator
confirmed no selected live-source consumer. Preserve the original source pins,
reports, exports, QA/preimages and custody for their existing acceptance and
release consumers. Removing source does not dispose of that evidence.

The [current TASK-102 boundary](../../tests/vm/README.md#task-102-current-qualification)
records changed installed verification and remaining work. The final host
observation must reconcile the actual selected Podway CLI and complete paired
skill with that migration evidence. Historical host retirement does not qualify
a later candidate, and VM success does not establish host inactivity.

## Prerequisites and diagnosis

Use a verified Haepari release and complete same-release `use-haepari` skill
under the [tool catalog](../../plugins/aquarium/references/tool-catalog.md#haepari).
Use the official v0.1.1 archive for the v0.1.1 combination or its recovery features.
Set `HAEPARI_HOME` to the absolute path of the shared per-user installation and
select its registered capacity-one `utm-macos` resource. VM and SSH registration, host-key
pins and private machine identities belong to native operator configuration.
This runbook creates no controller or resource.

Execution requires release-handler authority or an explicit VM-test request;
ordinary local checks and offline release QA do not submit Jobs. Candidate
installation runs only in the dedicated guest. Master controls VM power.
Installation, managed updates, commits and publication retain their own authority.
Model or service use also requires the scenario's approved guest identity,
endpoint and budget; offline is the default. Never copy host authentication into
the guest or use production data as a fixture. Guest restoration does not undo
external writes or charges.

Read-only diagnosis uses these native surfaces:

```sh
HAEPARI_HOME="<selected-home>" "<haepari-bin>" version --json
HAEPARI_HOME="<selected-home>" "<haepari-bin>" capabilities --json
HAEPARI_HOME="<selected-home>" "<haepari-bin>" doctor --projection --section queue --limit 10 --json
HAEPARI_HOME="<selected-home>" "<haepari-bin>" resources list --json
HAEPARI_HOME="<selected-home>" "<haepari-bin>" doctor --resource "<resource-id>" --json
```

The projection establishes controller reachability and installation identity;
resource inventory and resource doctor establish registration and guest readiness
separately. A partial inventory cannot establish absence. Preserve native gap
codes and error/retry envelopes. These commands do not start or reset the VM.

## Prepare and submit a suite

Select the repository-supported Python environment before invocation. Make uses
`.venv/bin/python` when present in the caller root, otherwise `python3`; its
`override PYTHON` assignment ignores command-line `PYTHON=<path>`. Prepending the
verified source repository's `.venv/bin` to process-local `PATH` also binds the
nested artifact-build Make in its clean clone. Verify the actual interpreter;
local development checks additionally use the toolchain declared in `TESTING.md`.

Allocate a private physical parent and an empty run directory. Store caller logs
outside the empty run directory, since the wrapper rejects unfinished preparation:

```sh
CASE_ROOT="$(mktemp -d /tmp/aquarium-vm.XXXXXX)"
CASE_ROOT="$(cd "$CASE_ROOT" && pwd -P)"
mkdir "$CASE_ROOT/run"
chmod 0700 "$CASE_ROOT" "$CASE_ROOT/run"
RUN_DIR="$CASE_ROOT/run"
```

Supply the private `aquarium.vm-guest-context/v1` JSON file. Its required fields
are `expected_guest_uuid`, `guest_home`, `guest_path`, `guest_python`,
`guest_podway`, `guest_marketplace_name`, and the active primary host binary
(`guest_<host>`). The optional `driver_python` defaults to `guest_python`.
The optional `guest_host` defaults to `agy`. The default suite policy accepts
`agy` and `codex`. [Single-host qualification](../../tests/vm/recipes/scenarios/single-host-qualification.md)
and [Haeryong adoption](../../tests/vm/recipes/scenarios/haeryong-adoption.md)
also accept `claude` and `zcode`. For example, to check a Codex implementation
on ZCode, set `"guest_host": "zcode"` and `"guest_zcode": "<absolute guest path>"`.
Only the chosen AI executable enters these two Jobs. Both need a matching
`AQUARIUM_VM_BASELINE_PROFILE`. Choose a new Job to switch hosts. Reconnection
uses the original sealed selection. For Claude or ZCode in these two suites,
set `guest_claude_config_dir` or `guest_zcode_storage_dir` if the guest uses
a custom configuration directory. The Job sets `CLAUDE_CONFIG_DIR` or
`ZCODE_STORAGE_DIR` only for an explicit physical absolute path under
`guest_home`. Otherwise leave the variable unset, using `~/.claude` or
`~/.zcode` on the guest. Explicitly setting `CLAUDE_CONFIG_DIR` even to
`~/.claude` changes the user MCP file from `~/.claude.json` to
`~/.claude/.claude.json`. Use the saved environment
for manual operations as well as collection and cleanup.

For `SUITE=four-host-qualification`, provide
all four `guest_{agy,claude,codex,zcode}` binaries. Keep the file private and its values out of tracked
documents. SSH settings remain in Haepari's resource configuration.

For the declared suite set, the queue budget must be at least
`(jobs ahead + 1) * 26100`, within the resource ceiling `86400`. Select
`26100`, `52200` or `78300` for zero, one or two Jobs ahead before sealing.
Use an accepted hash-locked fixture requirements file; the repository's ordinary
requirements file is not a substitute. Each new suite gets a new empty run
directory. A reconnect reuses the original one.

```sh
PATH="<verified-repo-root>/.venv/bin:$PATH" \
HAEPARI_HOME="<selected-home>" \
AQUARIUM_VM_CANDIDATE_SHA="<committed-candidate-sha>" \
AQUARIUM_VM_FIXTURE_REQUIREMENTS="<accepted-hash-locked-file>" \
AQUARIUM_VM_QUEUE_SECONDS="<calculated-seconds>" \
AQUARIUM_VM_WAIT_TIMEOUT=120 AQUARIUM_VM_WAIT_ROUNDS=1 \
make test-vm-host HAEPARI="<haepari-bin>" RESOURCE="<resource-id>" \
  MODE=auto SUITE=baseline RUN_DIR="$RUN_DIR" \
  GUEST_CONTEXT="<private-guest-context.json>"
```

The wrapper persists the request key and exact spec before admission, then saves
the returned Job ID in `run.json` (`aquarium.vm-host-run/v1`). Its bundle includes
`harness/inputs.json` (`aquarium.vm-host-inputs/v1`), the producer's
`artifact-manifest.json`, sealed profiles and recipe inputs. The plugin comes
from a clean clone of the selected committed SHA through the host-only `tests/vm/candidate_artifact.py` builder;
a dirty policy edit cannot masquerade as that commit's artifact.

Select suites explicitly. `baseline`, `install`, `upgrade` and
`migration-failure` normally pass their assertions; install finishes in its
product-absent state, while upgrade restores its declared prior stable.
`guard-failure-probe` intentionally fails and leaves a declared residue.
`manual-hold` intentionally retains an unobserved discovery case.
`SUITE=all` omits `single-host-qualification`, `four-host-qualification`, `haeryong-adoption`, `squad-channel`, `mulgae-adoption` and `herdr-runtimes`. Select each by name in manual mode (`haeryong-adoption` also requires `AQUARIUM_VM_BASELINE_PROFILE` and host-sealed `AQUARIUM_VM_HAERYONG_ADOPTION_INPUT`; see [Haeryong adoption](../../tests/vm/recipes/scenarios/haeryong-adoption.md)). It runs the remaining suites alphabetically in their first
declared mode, regardless of `MODE`. A nonzero result skips later suites.

## Manual occupancy and completion

A PENDING return does not prove `awaiting_manual`. Use the original Job's native
observations to establish readiness and obtain its workspace and current revision.
The [manual-hold scenario](../../tests/vm/recipes/scenarios/manual-hold.md) also
owns the real host-observer signal/disconnect demonstration. Reconnect the same
run directory and Job; a caller timeout neither cancels it nor extends its budget.

Before every guest mutation, verify the dedicated guest identity. Operator phases
run from `<workspace>/harness` through the recipe entrypoint, with the saved
spec's `workload.environment` and persisted `operator-parent-context.json`:

```sh
cd "<workspace>/harness"
# Export the saved workload.environment without logging its private context.
HAEPARI_PARENT_CONTEXT="$(cat ../operator-parent-context.json)" \
/bin/sh tests/vm/recipes/guest_entry.sh --suite manual-hold --phase consumer-cleanup
```

Do not print the parent context or enable shell tracing. Preparation already ran
manual-hold's smoke phase; repeating it overwrites the original repair record.
Observe `fixture-check`, leave the demonstration's `discovery-check` unobserved,
then finish consumer cleanup and verify all five declared outputs before
completion. That truthful demonstration yields native INCOMPLETE, not PASS.

For the `EPIC-058` target `v0.2.20` cutover (once `TASK-280` updates `tests/vm/host_bundle.py` and VM recipes from the current `v0.2.19` seal), supply `AQUARIUM_VM_BASELINE_PROFILE` and
`AQUARIUM_VM_PODWAY_RELEASE` with the v0.2.20 archive/provenance and both
pinned skill trees. A v0.2.17 baseline also requires
`AQUARIUM_VM_PODWAY_PREVIOUS_RELEASE`. Once updated in `TASK-280`, the sealer pins the v0.2.20 CLI and both
skill trees, along with the exact v0.2.17 previous release for that baseline; until then, `host_bundle.py` enforces `v0.2.19` inputs.
The host refuses mismatched writer inputs before submitting a Job. Use
`MODE=manual SUITE=release-acceptance` and follow the
[complete operator runbook](../../tests/vm/recipes/scenarios/release-acceptance.md).
It owns the phase commands, fixed profiles, model-use budget, actual proposal and
result decisions, twelve required scenarios, eleven bounded evidence archives and
abort/recovery checkpoints. One Job holds the VM throughout. The guest-side
`make test-vm` and nested handler fixtures run inside that allocation.

Read each setup proposal before replying. A terminal no-op status record still
needs approval covering its concrete scope, recorder command and ledger/language
effects before attempt creation or recording. Carry an existing covering approval
forward; a required record alone supplies no authority. The startup smokes stop
after first-member delivery and semantic progression, with later criteria open.

Stage original case evidence incrementally at case checkpoints and before
restoration or an authorized cancellation/deadline/abort checkpoint. The
[Squad Channel scenario](../../tests/vm/recipes/scenarios/squad-channel.md)
uses its declared fixed archives even while staging is INCOMPLETE. Its six-hour
manual window and evidence/cleanup reserve are planning assumptions; actual
sufficiency and immutable Job pin fit remain installed-verification observations.
Automated termination before a checkpoint leaves only previously staged
declared snapshots available for native collection, not newer unstaged originals. Keep the same Job/key/run directory
and report gaps; positively absent outputs can release an incomplete Job, while
existing outputs that cannot be collected retain native protection.

Release acceptance retains the tested Aquarium, Podway v0.2.20, both pinned skills
and candidate status runtime in the dedicated VM. Verify this final installation
and consumer-cleanup inventory. For `squad-channel`, `consumer-cleanup` seals `consumer-result.json` before another phase can overwrite
aggregate `result.json`; `stage-evidence` consumes that receipt without executing
the restored writer or reinstalling the candidate. Verify current complete
staging as well as actual functional results before manual completion. Staging
preserves a malformed restoration inventory and returns INCOMPLETE; it does not
replace invalid failed-history bytes with an empty aggregate on retry. Then construct
the suite's closed `haepari.manual-result/v1` input from actual observations.
J-RA's `complete-template` phase creates it only after the required checks.
Persist the input and use the actual current revision:

```sh
HAEPARI_HOME="<selected-home>" "<haepari-bin>" manual complete "<job-id>" \
  --input "<completion.json>" --expected-revision "<revision>" --json
```

Native collection and Job cleanup follow completion. Reconnect the wrapper with
the same bindings and run directory to wait and export last. Verify the native
`result.json` and `manifest.json`, all declared file digests/sizes and the consumed
recipe result under `artifacts/results/<suite>/result.json`. Missing observations
or unverified consumer cleanup prevent acceptance.

## Results, handoff and recovery

The wrapper emits JSON-line stdout reports and persists per-Job `observation`,
`cancellation` and probe records in `run.json`. Capture the actual process exit:
`0` PASS, `1` FAIL, `3` INCOMPLETE, `4` CANCELLED, `5` PENDING, `6` uncertainty;
exit `2` is a classified refusal or error. GNU Make maps a failed recipe to its
own exit `2`; direct wrapper invocation preserves the wrapper exit. Keep native
workload outcome, evidence completeness, Job cleanup, consumer cleanup and final
verdict separate. A designed negative case is not a passing release transaction.

A reusable request handoff names the selected installation/resource, saved key
and spec, committed candidate, sealed artifact/harness/profile identities, suite,
budgets, allowed effects and cleanup owner. The completion handoff adds the
returned Job/revision, original observations, verified exports, actual native and
consumer outcomes, omissions and remaining recovery. Concrete machine identities,
Job IDs and paths stay in private evidence under the
[evidence contract](../../plugins/aquarium/references/evidence-residency.md).

Reconnect uncertain submission with its original key/spec and follow native
`error.retry`; never generate a replacement key speculatively. To cancel, reconnect
with `AQUARIUM_VM_CANCEL=1`, or persist the exact current revision and request key
before the native command:

```sh
HAEPARI_HOME="<selected-home>" "<haepari-bin>" cancel "<job-id>" \
  --expected-revision "<revision>" --request-key "<saved-key>" --json
```

The wrapper stores acknowledgment/refusal separately from the subsequent immutable
terminal observation in `run.json`. Await that observation; acknowledgment alone
returns no capacity and guarantees no CANCELLED verdict.

If guest readiness fails, escalate the actual gap to Master. For unknown execution,
inspect the same Job and the native read-only recovery plan through `use-haepari`;
apply only the authorized plan. For failed consumer restoration, preserve its
preimage and inventory and use the recipe's documented recovery before affected
reuse. Manual-hold repairs only its declared guard-probe leftover, and J-RA's
machine preparation handles its documented abort residues. Neither grants general
foreign-state cleanup. Haepari never restores arbitrary guest installations or
excludes direct callers that bypass its selected installation/resource.

On v0.1.1, check the selected binary for `job-evidence-recovery/v1` before planning
recollection for one Job and for `persistent-guest-identity/v1` before relying on a
recorded prepared identity. Preserve the original INCOMPLETE verdict and gap when
the adapter verifies a partial export. Recollection preserves that original
snapshot. To retrieve newly collected supplementary files, use native export into
a fresh private destination and retain both receipts. Other unresolved Jobs can
still block resource reuse.

The pilot also observed conservative wrapper `UNKNOWN` after
`OBSERVER_TEARDOWN_INCOMPLETE` reported local observer teardown `EPERM`. Preserve
that uncertain observation and reconcile the original native Job and owned
observer state. Reconnect with the original run directory to obtain its actual
terminal disposition and verified export; neither a new Job nor an assumed
successful teardown resolves the gap. The cause remains unproven. Separately,
private physical-restoration proof cannot replace missing required output in a
native export; delivered consumer cleanup remains unverified in that case.

Aquarium's own legacy-enrollment audit and TASK-101 retain the separate retirement
boundary. This runbook authorizes no `~/.aquarium-dev` mutation, host candidate
installation, controller replacement, VM power operation or publication.

## Haepari v0.1.1 installed qualification

For the separately authorized VM gate, bind the exact Aquarium candidate and
official Haepari v0.1.1 binary and complete skill to the selected installation,
resource and sealed profiles. Run the managed release-acceptance suite under
its existing one-Job contract. Verify reconnection to that Job, receipt-bound
export and both native and consumer cleanup. Bind manual completion to the
observer's actual response for that Job, profile, workspace, revision and original
deadline. Verify native Mulgae lock acquisition and return for the selected
installation using the applicable combination scenario and retain its original
observations. See the [release acceptance](../../tests/vm/recipes/scenarios/release-acceptance.md)
and [Mulgae adoption](../../tests/vm/recipes/scenarios/mulgae-adoption.md) (`HAEPARI_HOME`, lock exclusions, and recovery) and [Four-host qualification](../../tests/vm/recipes/scenarios/four-host-qualification.md) scenarios.

## Shared controller relocation

Keep the shared release controller explicitly selected at `~/.haepari-aquarium-dev/`
through qualification of the official Haepari v0.1.1 and Aquarium v0.1.24
combination. Haepari development uses its independent `~/.haepari-dev/` controller.
Only one installation may operate the registered shared VM at a time.

Relocation to `~/.haepari/` requires separate host authority. Follow the native
[adoption handoff](https://github.com/irootkernel/haepari/blob/v0.1.1/docs/handoffs/v0.1.1-aquarium-adoption.md#release-time-cutover-and-rollback)
to drain consumers and native work, save the exact service plans, verify the
backup and reconcile the saved relocation plan and receipt. Verify the same
installation ID, resources, retained history and evidence before switching
approved live selectors, including Mulgae's actual CLI and MCP environment.
Reconnect retained Aquarium runs using the verified current root and their original
Job bindings. Starting new work crosses the saved plan's rollback boundary.


## Explicit Podway upgrade qualification

Use `SUITE=podway-upgrade MODE=manual` only under the exact VM-test authority described by the [operator scenario](../../tests/vm/recipes/scenarios/podway-upgrade.md). Supply physical paths for `AQUARIUM_VM_BASELINE_PROFILE`, matching the host's installed released combination, `AQUARIUM_VM_PODWAY_RELEASE` and `AQUARIUM_VM_PODWAY_PREVIOUS_RELEASE`, in addition to the normal candidate, resource and private guest context. The selected Job retains that original baseline and a separate v0.2.20 candidate profile with both pinned skills and authentic sealed v0.2.17 previous-release input. Preserve the original Store 15 fixtures and evidence. Use fresh Store 18 workspaces for candidate verification. This contract records no installed pass. Historical v0.2.14 profiles remain unchanged. Seven native manual cases, actual installed skill observations and verified restoration remain required; the helper never installs tools or discards runtime state. Recover the original Job and phase captures after disconnect.

## TASK-102 bounded host observation

On 2026-11-15, bounded read-only host checks matched the existing Aquarium
0.1.22 plugin manifest, selected Codex 0.167.2 binary, Podway 0.2.16 CLI and its
complete five-file paired skill. The retired root and launcher remained absent;
the protected operational Haepari home and service file remained present. These
checks did not re-observe active daemons, establish global quiescence or perform
a host upgrade. The guest candidate `09972644` and Podway 0.2.17 remain distinct
from that host combination.

TASK-101's original native transition and removal observations retain their
recorded date and scope. The later bounded checks do not replay that transition or erase
its original failures and unknowns. The [current qualification record](../../tests/vm/README.md#task-102-current-qualification)
owns changed installed evidence, the delegated functional checks and actual
overall acceptance. Release readiness resolves the accepted implementation and
closeout ancestry through Git and these canonical owners; it must inspect later
retirement-affecting changes under the existing release prerequisite.

## Project setup installed qualification

`SUITE=project-setup MODE=manual` uses the existing held-Job route for TASK-224.
Use its [scenario](../../tests/vm/recipes/scenarios/project-setup.md) for meaningful
released child behavior before installation, exact candidate discovery, existing,
polyglot and planning-only projects, scoped failure, approval refresh, standalone
children, explicit development bundles, per-attempt recording and independent
commit origins. The [TASK-224 observations](../../tests/vm/README.md#task-224-installed-setup-observations)
own the actual prerequisites, failures, installed outcomes and joined two-Job
cleanup history; native outcomes and independent assessment remain separate.

Keep the committed candidate, profiles and admitted inputs unchanged through the
original Job. For a covered manual observation using Coordinator-selected
supplemental validation source, retain its source manifest, executing entrypoint
and interpreter, original working directory, candidate/profile bindings and
output identities. The original harness digest attests its sealed bytes, not
the supplemental code. Preserve failed captures and use new explicit capture
IDs for same-Job recovery under the existing effect authority.

Keep helper scripts in the owned Job workspace when possible. Declare an
external helper's exact path and ownership when it is created, retain its
content identity and original creation receipt, and include it in the consumer
cleanup inventory. Secure original evidence before removal. Before manual
completion, settle all declared run-owned effects, including exterior helpers,
project environments/build trees and trust/tracking metadata, while preserving
foreign state. Use actual effects and original receipts to define that scope.

Verify the independently declared upgraded candidate and observed consumer state
through revision-fenced manual completion and collection. The helper checks only
its observable inventory/configuration/skill scope; the manual assessment must
also cover declared effects outside that scope. Missing proof requires
reconciling original evidence and authority before any new native effect is
proposed. If a separately approved follow-up supplies missing cleanup proof,
retain it as a distinct transaction with its own inputs and result. Do not
relabel the original admission, negative assessment or cleanup scope. The
[recorded TASK-224 deviation](../../tests/vm/README.md#task-224-installed-setup-observations)
illustrates this distinction without adding a new installed qualification.
No host setup or VM power operation is authorized by this guidance.

## EPIC-048 Mulgae adoption Job

Use explicit `SUITE=mulgae-adoption MODE=manual` with the exact committed
candidate, original resource context and a matching released baseline profile
in `AQUARIUM_VM_BASELINE_PROFILE`. Supply the physical
`AQUARIUM_VM_MULGAE_ADOPTION_INPUT` root and optionally
`AQUARIUM_VM_USE_HERDR_ZCODE_SOURCE` for the approved two-file tree. The
[scenario](../../tests/vm/recipes/scenarios/mulgae-adoption.md) defines the
offline payload, optional previous binary and exact cases. Check the guest
version first. The 48 MiB cap applies to the entire selected bundle.

External custody is derived from guest home, Job ID and lease generation.
Keep pending inputs, recovery files and refusal originals there from
creation. This location is outside native Job-directory cleanup even when
the manual deadline expires. Clean the disposable subtrees only after
settlement. Retain the upgraded installation and the external recovery ledger.

After the guest stages evidence and completes `complete-template`, use the
host's gated submission with the original run directory, selected Haepari
installation and separately authorized, already host-key-pinned operator SSH
target. Set `guest_workspace` from the original Job's native
`manual_preparation_stopped` event and use the
authorized observer label.

~~~sh
HAEPARI_HOME="$haepari_home" HAEPARI="$haepari_bin" \
  .venv/bin/python -B tests/vm/host_wrapper.py submit-complete \
  --run-dir "$run_dir" --guest-ssh-target "$guest_ssh_target" \
  --guest-workspace "$guest_workspace" --observer "$observer"
~~~

The wrapper verifies the native revision, workspace and admitted input seal
before SSH. It checks the sealed verifier bytes in the guest before running
the verifier, re-verifies the guest's original
template and current refusal, settlement and custody facts, then submits.
A transient SSH error records a host-only retryable log. Retry the same
command on the same Job after reconnect. A blocked gate preserves external
custody for recovery. After resolving a substantive refusal, run the guest
`complete-template --fixture renew-admission` to bind a fresh admission
without rewriting completed evidence. An uncertain native response is
reconciled against the original Job. The wrapper replays the exact saved
bytes after re-verifying an unchanged hold. A new revision or lease requires
renewal. Reconnect the original wait/collection command for native result and
export verification.

## Guest execution and private operator notes

Keep machine-local VM bindings (resource IDs, guest UUIDs, SSH aliases, local
paths, and per-machine guest-reset preferences) strictly outside this public
repository. Operators may store reusable `0600` private files inside their
selected `$HAEPARI_HOME` directory (for example `aquarium-env.sh`, a private
guest-context JSON, and local operator notes such as `utm-operator-notes.md`)
so any local coding CLI can discover them without committing machine details.

Practical non-sensitive notes for macOS UTM guest verification:

- **Physical paths on macOS**: `/tmp` is a symlink to `/private/tmp`. Always
  supply physical `/private/tmp/...` paths for `RUN_DIR`, baseline profiles,
  sealed dependency roots, and `GUEST_CONTEXT`, and write wrapper logs outside
  `RUN_DIR`.
- **Prevent `.pyc` inventory drift**: Export `PYTHONDONTWRITEBYTECODE=1` and
  invoke guest Python with `-B` when running installed helpers against
  Aquarium's managed Python runtime (alongside plugin dynamic-loader
  `sys.dont_write_bytecode = True` guards) so new `__pycache__/*.pyc` files do
  not fail `consumer-cleanup`.
- **Four-host AGY-primary VM baseline and restoration**: Headless AGY guest runs
  use `--dangerously-skip-permissions` as standard execution premise, ZCode /
  Mulgae runs use `GLM-5.4$max`, and four-host zero-drift restoration covers
  `~/.gemini/config/`, `~/.gemini/antigravity-cli/settings.json` + `PLUGIN_DATA`,
  `$CLAUDE_CONFIG_DIR/{plugins,skills}/`, `~/.codex/` hook-trust deltas,
  `~/.zcode/` deltas, `~/.agents/skills/`, and `~/.aquarium/`.
- **Codex interactive dialogs and restoration**: Interactive Codex sessions in
  a fresh Job fixture may show folder-trust or `Hooks need review` dialogs;
  inspect full screen height before dismissing them and avoid sending extra
  `esc` keys once the prompt is ready. After a Codex CLI upgrade, the first
  interactive launch in the guest unpacks updated `.codex/skills/.system/`
  files once; record that drift honestly if it occurs during a Job and confirm
  zero-drift restoration on the settled baseline. Remove only the current Job's
  fixture `[projects."<fixture>"]` trust entries from `~/.codex/config.toml`
  before `consumer-cleanup` so `config_sha256` matches `prepared.json`.
- **ZCode Desktop (`herdr-zcode --runtime core`)**: Run
  `herdr-zcode prepare-isolated` from inside the guest's GUI Aqua session
  (such as an interactive terminal or Herdr TUI pane) rather than a headless
  SSH shell so macOS Keychain access succeeds. Keep projected auth files and
  account hashes out of exported originals, pass `--consume-auth-file`, verify
  auth file removal before sending input, match exact catalog model casing, and
  use `hc send --json --if idle --wait` only for Turn 0 (`hc send --json --wait`
  for follow-ups because `hc 0.1.20` rejects `--if idle` once a terminal
  reports `done`).
- **Isolated Sorage Channels and Exchanges (`v0.1.6+`)**: Point `SORAGE_HOME`
  to a Job-private directory (`sorage init --non-interactive`) when testing
  Squad Channels or cross-project Exchanges so the guest's personal `~/.sorage`
  stays untouched; `sorage channel` subcommands always use User provenance and
  do not accept `--as`. Under Sorage `v0.1.6+`, both `sorage-adoption` (which
  exercises `v014-upgrade`, `v015-upgrade` with matching-prior-binary rollback
  drills from published GitHub Release assets, and `exchange-plan-mode`) and
  `squad-channel` share `sorage_adoption.observe_installation()`, so candidate
  VM verification requires the official `v0.1.6` binary and all three
  release-matched Sorage skill directories (`use-sorage`, `start-exchange`,
  `join-exchange`, excluding orphan `skills/exchange-loop.md`) installed under
  `~/.agents/skills/`.
