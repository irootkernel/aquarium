# Role foundations

Use the sealed official Podway v0.2.19 candidate with both paired skill trees.
A v0.2.17 baseline requires its exact sealed previous input and original writer.
Use fresh Store 16 candidate fixtures and preserve released Store 15 originals.
The actual installed results come from the separately authorized VM Job.

Use one dedicated Haepari Job to compare the released and candidate Design
opt-out on the same Git repository, check installed document-update discovery
and exercise the installed role reservation helper. The Job's authorization
reference is `epic-042-task193-explicit-vm-test-authority`. The approved guest
execution applies to the exact committed TASK-193 candidate. Master controls
VM power. EPIC-043 TASK-220 owns the first installed new-binding and role-slot
fixture.

## Submit the exact candidate

Use a clean checkout at the committed candidate SHA. The host wrapper seals the
[candidate artifact](../../candidate_artifact.py), matching harness and physical
`AQUARIUM_VM_BASELINE_PROFILE` for the released combination. Supply the official
v0.2.19 `AQUARIUM_VM_PODWAY_RELEASE` and, for a v0.2.17 baseline, the official
`AQUARIUM_VM_PODWAY_PREVIOUS_RELEASE`. Follow the
[Podway input layout](podway-upgrade.md#authority-and-sealed-inputs) for the
archive, checksum, provenance, executable and complete paired skill. Use the
shared controller, registered UTM resource, private guest context and physical
mode-0700 run directory from [the host runbook](../../../../docs/ops/haepari-vm-verification.md).

```sh
HAEPARI_HOME="<selected-shared-home>" \
AQUARIUM_VM_CANDIDATE_SHA="<exact-committed-sha>" \
AQUARIUM_VM_BASELINE_PROFILE="<physical-released-profile.json>" \
AQUARIUM_VM_PODWAY_RELEASE="<physical-v0.2.19-input>" \
make test-vm-host SUITE=role-foundations MODE=manual \
  HAEPARI="<verified-haepari-bin>" RESOURCE="<registered-utm-resource>" \
  RUN_DIR="<new-empty-physical-run-dir>" GUEST_CONTEXT="<private-context.json>"
```

Export the previous-release input before invoking Make if the baseline requires
it. Submit once and retain `RUN_DIR/run.json`, the saved spec and its request
key. Reconnect with the same run directory and Job ID.

## Operate the held Job

Wait for the native `awaiting_manual` state. The preparation phase records
released tool and plugin identity in `results/role-foundations/prepared.json`
and the before inventory in `inventories.json`. It seeds the committed greeting
fixture at `fixtures/role-foundations/`, adds the sealed released Design
Procedure as `retained-design.yaml` and keeps the fixture's `README.md` as its
sentinel. `results/role-foundations/fixture.json` records the physical path,
Git revision and retained-source digest.

Enter the Job's `<workspace>/harness` with the saved spec's
`workload.environment`. Use the private parent context on each operator call.
Keep shell tracing off.

```sh
role_phase() {
  HAEPARI_PARENT_CONTEXT="$(cat ../operator-parent-context.json)" \
    /bin/sh tests/vm/recipes/guest_entry.sh --suite role-foundations --phase "$1"
}

role_phase released-legacy-baseline
```

Require a passing `legacy-baseline.json` before any candidate installation.
The phase runs the installed Design launcher with `--podway-opt-out`.
The released and candidate calls use the same logged-in UID, physical HOME,
Git fixture and revision. Each launcher and entrypoint must match its sealed
installation. The receipts capture the exit, stdout, stderr and full response.

Each call compares its own before and after snapshots. The comparison covers
the Git fixture and sentinels, Aquarium marketplace and runtime paths, the
Aquarium plugin cache for the selected marketplace, shared and Codex skills,
Codex rules and configuration, the home Podway path, and the Podway executable
and Aquarium status launcher. It hashes regular file bytes in those paths and
records symlinks without traversing their targets. Unrelated home files
are outside the observation. Installation can change between the released
and candidate calls. Keep the fixture and response equal across them. Settle
any writer affected by replacement under its original contract. The seeded
fixture has no native writer.

Preserve the starting Aquarium marketplace registration, installed cache,
configuration and rules before replacement. Use the approved installation
proposal for the same marketplace name. The native CLI steps below use the
saved Job environment and run from `<workspace>/harness`. Confirm each step
succeeds before proceeding.

```sh
candidate_marketplace="$(cd ../artifact && pwd -P)"
"$AQUARIUM_GUEST_CODEX" plugin remove aquarium --marketplace "$AQUARIUM_MARKETPLACE_NAME"
"$AQUARIUM_GUEST_CODEX" plugin marketplace remove "$AQUARIUM_MARKETPLACE_NAME"
"$AQUARIUM_GUEST_CODEX" plugin marketplace add "$candidate_marketplace"
"$AQUARIUM_GUEST_CODEX" plugin add "aquarium@$AQUARIUM_MARKETPLACE_NAME"
```

If the installed Podway CLI or paired skill differs from the candidate profile,
use the sealed `dependencies/podway-0.2.19/` inputs and preserve the prior
executable and full skill tree for restoration. Reuse an installed shared
`aquarium-python` environment that matches the candidate lock. Before the
helper case, confirm `runtime.py inspect` reports `current` when invoked with
the guest Python and the candidate's installed runtime path. Route a missing
environment through the installed `dev-setup-global` prerequisite flow under
its applicable authority, or record the case as unobserved. Keep any approved
setup and restoration receipts with the Job record.

```sh
role_phase candidate
role_phase legacy-non-regression
role_phase document-update-discovery
role_phase installed-role-helper
role_phase scoped-design
role_phase stage-evidence
```

The candidate phase requires the released opt-out receipt and records the
installed candidate identity in `candidate.json`. The next three phases can
be attempted independently after that identity check. Retain each original
result even if a later phase fails.

| Manual case | Pass condition | Receipt under `results/role-foundations/` |
| --- | --- | --- |
| `legacy-non-regression` | The released and candidate opt-out return the same full response. Each call preserves its fixture and observed managed state. The worktree, Git directory, revision, retained source and sentinel match across the two calls. | `legacy-baseline.json`, `legacy-non-regression.json` |
| `document-update-discovery` | A fresh native `skills/list` request with `forceReload: true` returns exactly one enabled `aquarium:document-update` row at the sealed candidate's installed skill path. | `document-update-discovery.json` |
| `installed-role-helper` | The first call returns `reserved`. The exact replay returns `recover-original` with the original reservation. A changed request returns `held/conflicting-pending-operation` with the original still pending. With empty pending operations, a lookup-only observation returns `held/current-worker-assignment-unverified` without a reservation. | `installed-role-helper.json` |
| `scoped-design` | A separate fixture initializes Store 16 with the sealed binary. The exact installed Design Base and Group reach the scoped `discover` attempt. The installed role helper admits its read-only reservation and refuses a foreign attempt. The released comparison fixture remains separate. | `scoped-design.json` |

The role helper uses `python3 -I <installed-plugin-root>/tools/aquarium-python/runtime.py run shared/adaptive_roles.py reserve`.
The recipe supplies inert JSON from the disposable fixture and preserves all
four invocations, stdin and responses. The scope is the standalone helper
contract. The request's synthetic session and worker IDs do not represent
live workflow state. [Standalone role commands](../../../../docs/specs/local-interfaces.md#standalone-role-commands)

## Restore and collect

Stage the available case receipts before restoration. `stage-evidence.json`
lists the manual scenario verdicts and receipt digests. Missing or
mismatched evidence leaves an observation unverified.

Remove the candidate plugin and registration through the native CLI. Restore
Aquarium from the original registration source and the preserved released
cache or a digest-matched sealed copy. Restore the original Podway executable
and paired skill if they changed. Leave the fixture and receipts under the Job
root so Haepari can collect them.
[Restoration rules](podway-upgrade.md#restoration-and-native-completion)

```sh
role_phase consumer-cleanup
```

This phase verifies the restored tools, native registration, configuration,
rules and consumer inventory against `prepared.json`. It writes
`consumer-cleanup.json`, updates `inventories.json` with the post-cleanup
capture and records the restoration outcome in `result.json`. An observed
restoration failure stays in the inventory history. Preserve it if an authorized
repair enables another cleanup attempt.

Build the `haepari.manual-result/v1` input using the scenario rows in
`stage-evidence.json`. Check their digests against the case receipts and use
the actual Job ID, installation ID, selected profile ID and digest, current
Job revision and operator identity. Preserve failures and unobserved cases.
Run revision-fenced `manual complete` and reconnect the original wrapper to
collect and verify the native export and cleanup. The export must include the
eleven [declared outputs](../../host_suites.json) under
`artifacts/results/role-foundations/` and the native manifest. Keep the three
functional verdicts, consumer restoration and native terminal result as
separate observations. [Manual completion and collection](../../../../docs/ops/haepari-vm-verification.md#manual-occupancy-and-completion)
