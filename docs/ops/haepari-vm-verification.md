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

## Prerequisites and diagnosis

Use a verified Haepari release and complete same-release `use-haepari` skill
under the [tool catalog](../../plugins/aquarium/references/tool-catalog.md#haepari).
Use the official `v0.1.2` or newer `v0.1.x` archive (`v0.1.0` and `v0.1.1` are below Aquarium's minimum supported floor and are rejected by setup). Upgrading an existing controller to `v0.1.2` migrates the private store one-way to SQLite schema 14: drain active work and take a quiesced SQLite backup including WAL state before upgrading, because `v0.1.0` and `v0.1.1` refuse schema 14. On macOS, `v0.1.2` also refuses control-socket connections from any other UID, including root via `sudo` (`LOCAL_PEERCRED`).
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
`artifact-manifest.json`, sealed profiles and recipe inputs. By default
(`SOURCE=committed` / `AQUARIUM_VM_SOURCE=committed`), the plugin comes from a
clean clone of the selected committed SHA through the host-only
`tests/vm/candidate_artifact.py` builder (`v<version>-dev.<sha12>`); a dirty
policy edit cannot masquerade as that commit's artifact.

### Pre-commit worktree mode (`SOURCE=worktree`)

During Task development and iterative debugging before `$aquarium:task-commit`,
set `SOURCE=worktree` (or export `AQUARIUM_VM_SOURCE=worktree`) to seal the
current git-visible working tree (`git ls-files -z --cached --others --exclude-standard`)
without creating a preliminary commit:

```sh
PATH="<verified-repo-root>/.venv/bin:$PATH" \
HAEPARI_HOME="<selected-home>" \
AQUARIUM_VM_BASELINE_PROFILE="<matching-released-baseline.json>" \
AQUARIUM_VM_FIXTURE_REQUIREMENTS="<accepted-hash-locked-file>" \
AQUARIUM_VM_QUEUE_SECONDS="<calculated-seconds>" \
AQUARIUM_VM_WAIT_TIMEOUT=120 AQUARIUM_VM_WAIT_ROUNDS=1 \
make test-vm-host HAEPARI="<haepari-bin>" RESOURCE="<resource-id>" \
  MODE=manual SUITE=single-host-qualification SOURCE=worktree \
  RUN_DIR="$RUN_DIR" GUEST_CONTEXT="<private-guest-context.json>"
```

- **Stamping and digests:** `tests/vm/candidate_artifact.py` computes the
  stamp-free `payload_tree_sha256` (`aquarium-payload-tree-sha256/v1`, ignoring
  only `plugin.json` `"version"`) and `skill_tree_sha256`
  (`aquarium-skill-tree-sha256/v1`), stamps `v<version>-dev.worktree.<payload_sha12>`
  across sealed manifests and the derived candidate profile (`...-dev-worktree-<payload_sha12>`),
  and records `source_mode: "worktree"` plus unified top-level
  (`payload_tree_sha256`, `skill_tree_sha256`) and per-host
  (`host_payload_tree_sha256.<host>`, `host_skill_tree_sha256.<host>`) digests
  in `artifact-manifest.json`, `harness/inputs.json`, and `run.json` while
  keeping the native `haepari.job/v2` spec schema unchanged. Stage file
  deletions with `git rm` before sealing (unstaged deletions, symlinks, special
  files, and `__pycache__` are refused fail-closed).
- **Allowed vs. committed-only suites:** Worktree mode is permitted on
  development and probe suites (`baseline`, `install`, `upgrade`,
  `migration-failure`, `manual-hold`, `single-host-qualification`,
  `project-setup`, `release-orchestration`, `squad-channel`, `herdr-runtimes`,
  `guard-failure-probe`, `immutability-probe`, `vm-blocked-probe`). It is
  refused fail-closed on committed-only official release and tool-adoption gates
  (`release-acceptance`, `four-host-qualification`, `podway-upgrade`,
  `mulgae-adoption`, `sorage-adoption`, `haeryong-adoption`, and `SUITE=all`).
  Runs executed to satisfy a `docs/ops/release-policy.md` release prerequisite
  (including `squad-channel` and `herdr-runtimes`) also require clean committed
  `HEAD` (`SOURCE=committed`). `AQUARIUM_VM_CANDIDATE_SHA` cannot select a
  non-`HEAD` commit in worktree mode, and same-`RUN_DIR` reconnection requires
  matching `SOURCE`.

### Direct SSH guest verification and post-commit evidence succession

For fast Task-level functional verification or debugging under explicit VM-test
authority, operators may copy working-tree files over already host-key-pinned
SSH (`rsync` or `tar` with `StrictHostKeyChecking=yes`) into a dedicated
mode-`0700` isolated guest directory. Such runs are recognized as `direct`
development evidence (never as a managed Haepari Job `PASS`) only when every
shared-VM safety minimum holds:

1. **Check Haepari idle state before touching the guest (read-only):**
   ```sh
   HAEPARI_HOME="<selected-home>" "<haepari-bin>" resources list --json
   HAEPARI_HOME="<selected-home>" "<haepari-bin>" doctor --projection --section queue --limit 10 --json
   HAEPARI_HOME="<selected-home>" "<haepari-bin>" jobs list --resource "<resource-id>" --state queued --json
   ```
   Require `occupancy == 0` on the target resource and zero active or queued
   Jobs; abort or defer if any Haepari Job is active or queued.
2. **Verify dedicated guest hardware identity before any write:**
   Confirm `/usr/sbin/sysctl -n kern.hv_vmm_present` returns `1` and
   `/usr/sbin/ioreg -rd1 -c IOPlatformExpertDevice` `IOPlatformUUID` matches
   `expected_guest_uuid`. Never power or reset the VM and never copy host
   credentials into the guest.
3. **Capture pre-copy working-tree digests:**
   ```sh
   .venv/bin/python -B tests/vm/candidate_artifact.py payload-digest \
     --repository . --source worktree --host agy
   ```
   Omit `--host` for the unified `TRACKED_ROOTS` payload or specify `agy`,
   `claude`, `codex`, or `zcode`. Record `base_commit`, `payload_tree_sha256`,
   `skill_tree_sha256`, and hashes of any exercised non-plugin files.
4. **Copy into an isolated guest root and run with bytecode disabled:**
   Copy into `/private/tmp/aquarium-direct-<run-id>/` (`chmod 0700`), export
   `PYTHONDONTWRITEBYTECODE=1`, and invoke guest Python with `-B`.
5. **Restore guest state on every exit path:**
   Remove `/private/tmp/aquarium-direct-<run-id>/`, restore any modified guest
   plugin/skill/config surfaces to the pre-run baseline, and record restoration
   verification (`verified` or `unverified` with any residual drift).
6. **Verify post-commit evidence succession after `$aquarium:task-commit`:**
   ```sh
   .venv/bin/python -B tests/vm/candidate_artifact.py payload-digest \
     --repository . --source committed --rev HEAD --host agy \
     --expect-payload-sha256 "<verified-payload-sha256>" \
     --expect-skill-sha256 "<verified-skill-sha256>"
   ```
   Match the digest scope consistently: for host-sealed runs (`--host <host>`),
   pass `host_payload_tree_sha256.<host>` and `host_skill_tree_sha256.<host>`
   from `inputs.json`/`run.json`; for unified `TRACKED_ROOTS` runs, omit
   `--host` and pass top-level `payload_tree_sha256` and `skill_tree_sha256`.
   Exit `0` proves that the committed plugin payload and skill tree match the
   verified pre-commit bytes (ignoring only the `plugin.json` `"version"`
   stamp). When any exercised non-plugin files are also unchanged, target
   host/dependencies/scope match, and guest restoration was verified, duplicate
   VM re-execution on the committed SHA may be omitted for Task/Epic development
   verification. Exit `1` (any byte or mode drift) voids the prior observation
   and requires fresh VM verification. Official pre-release, tool-adoption, and
   `docs/ops/release-policy.md` release-prerequisite gates (`release-acceptance`,
   `four-host-qualification`, `podway-upgrade`, `mulgae-adoption`,
   `sorage-adoption`, `haeryong-adoption`, and prerequisite `squad-channel` /
   `herdr-runtimes` runs) always require a clean committed `HEAD` managed
   Haepari Job `PASS` regardless of digest match.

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

For the `EPIC-058` `v0.2.20` cutover, supply `AQUARIUM_VM_BASELINE_PROFILE` and
`AQUARIUM_VM_PODWAY_RELEASE` with the v0.2.20 archive/provenance and both
pinned skill trees. A v0.2.17 baseline also requires
`AQUARIUM_VM_PODWAY_PREVIOUS_RELEASE`. `tests/vm/host_bundle.py` seals the v0.2.20 CLI and both
skill trees, along with the exact v0.2.17 previous release for that baseline.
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

Check the selected `v0.1.2+` binary for `job-evidence-recovery/v1` before planning
recollection for one Job and for `persistent-guest-identity/v1` before relying on a
recorded prepared identity. Preserve the original INCOMPLETE verdict and gap when
the adapter verifies a partial export. Recollection preserves that original
snapshot. To retrieve newly collected supplementary files, use native export into
a fresh private destination and retain both receipts. Other unresolved Jobs can
still block resource reuse.

On v0.1.2, check `haepari capabilities --json` for `attribution/v1`,
`observer-reads/v1`, `controller-observation/v1`, and `observer-profile/v1`
before using optional context refs, `--active`/`--attribution` queries,
`changes wait`, or observer routes. Ambient `AQUARIUM_CONTEXT` on `submit` may
emit one stderr diagnostic line without invalidating a valid stdout JSON
envelope. Per upstream v0.1.2 operations guidance, a used guest Job root retains
one `.haepari-control-<job>.json` control-metadata file per VM Job after
verified cleanup for original-identity recovery and delayed-request refusal;
never delete those files to make a live resource look healthy, and retire a
guest Job root only as a separate explicit operator action once no installation
that could recover those Jobs registers the VM with that root.

The pilot also observed conservative wrapper `UNKNOWN` after
`OBSERVER_TEARDOWN_INCOMPLETE` reported local observer teardown `EPERM`. Preserve
that uncertain observation and reconcile the original native Job and owned
observer state. Reconnect with the original run directory to obtain its actual
terminal disposition and verified export; neither a new Job nor an assumed
successful teardown resolves the gap. In `tests/vm/host_wrapper.py`, every
`invoke()` child runs in its own session (`start_new_session=True`) and is
tracked alongside active `Observer` instances in a thread-safe registry. Caller
timeouts and main-thread `SIGTERM`, `SIGHUP`, and `SIGINT` handlers unwind
deterministically with bounded process-group teardown (`SIGTERM`, grace,
`SIGKILL` while the unreaped leader pins the process group, and `waitpid` reap)
without cancelling native Haepari Jobs, returning exit `2`. Interruption during
a read-only observation reports that in-flight observation children were
stopped and instructs reconnection with the original run directory; interruption
during a mutating `submit`, `cancel`, or `manual complete` call reports an
uncertain mutation outcome and instructs reconciling the original request key
and Job state before retrying. On macOS Darwin `killpg` `EPERM`, the wrapper
polls owned unreaped leader exit over a bounded `0.25s` settle window (`10ms`
steps) and accepts `EPERM` only when exit is positively confirmed; live
permission refusals and lost ownership still fail closed as
`UNKNOWN / OBSERVER_TEARDOWN_INCOMPLETE`. The historical pilot's cause remains
recorded as unproven at that observation, and the live `manual-hold`
signal/disconnect demonstration remains `unverified` until separately executed.
Separately, private physical-restoration proof cannot replace missing required
output in a native export; delivered consumer cleanup remains unverified in that
case.

This runbook authorizes no host candidate installation, controller replacement,
VM power operation, or publication.

## Haepari v0.1.1 installed qualification (historical v0.1.24 record)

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

Because Aquarium raises the minimum Haepari floor to `v0.1.2` (breaking change),
live `v0.1.2` shared-controller schema-14 upgrade and installed UTM macOS VM
combination verification are required before `v0.1.25` release and remain
`unverified` until separately authorized runs.

## Shared controller relocation

Historically, the shared release controller stayed explicitly selected at
`~/.haepari-aquarium-dev/` through qualification of the official Haepari v0.1.1
and Aquarium v0.1.24 combination. Haepari development uses its independent
`~/.haepari-dev/` controller.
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
  (such as an interactive terminal or `herdr-core` pane) rather than a headless
  SSH shell so macOS Keychain access succeeds. Keep projected auth files and
  account hashes out of exported originals, pass `--consume-auth-file`, verify
  auth file removal before sending input, match exact catalog model casing, and
  use `hc send --json --if idle --wait` only for Turn 0 (`hc send --json --wait`
  for follow-ups because `hc 0.1.20` rejects `--if idle` once a terminal
  reports `done`).
- **Isolated Sorage Channels and Exchanges (`v0.2.0+`)**: Point `SORAGE_HOME`
  to a Job-private directory (`sorage init --non-interactive`) when testing
  Squad Channels or cross-project Exchanges so the guest's personal `~/.sorage`
  stays untouched; `sorage channel` subcommands always use User provenance and
  do not accept `--as`. Under Sorage `v0.2.0+`, both `sorage-adoption` (which
  exercises `v016-upgrade` with matching-prior-binary rollback drills from
  published GitHub Release assets, `chmod 0700 run/`, Schema `17 -> 19` /
  Format `5 -> 7`, `16 KiB` inline routing, Web UI retirement, UDS
  `run/daemon.sock`, `context_refs`, and `exchange-plan-mode`) and
  `squad-channel` share `sorage_adoption.observe_installation()`, so candidate
  VM verification requires the official `v0.2.0` binary and all five
  release-matched Sorage skill directories (`use-sorage`, `start-exchange`,
  `join-exchange`, `supervise-channel`, `report-channel`, excluding orphan
  `skills/exchange-loop.md`) installed under `~/.agents/skills/`.
