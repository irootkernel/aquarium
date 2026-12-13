# Podway v0.2.20 installed upgrade

Use the sealed official Podway v0.2.20 candidate with both paired skill trees.
A v0.2.17 baseline requires its exact sealed previous input and original writer.
Use fresh Store 18 candidate fixtures and preserve released Store 15 originals.
The actual installed results come from the separately authorized VM Job.

This manual suite qualifies the exact Aquarium candidate with the
official Podway v0.2.20 CLI and complete `use-podway` and `create-podway-procedure` trees. Supply an explicit
baseline profile matching the host's installed released combination. Historical
v0.2.14 profiles remain unchanged. It does not replace a release's separate
release-acceptance gate or turn preparation checks into installed acceptance.

## Authority and sealed inputs

Run only under Master's explicit VM-test authority for the exact candidate SHA,
dedicated guest and installation targets. Disclose the candidate plugin update,
CLI replacement, complete paired-skill replacement, fixture-local runtime
discard, managed updates, native Codex calls and restoration inventory. Each
installation or destructive proposal still needs its applicable approval. The
operator records actual decisions and completes the native Job. Master controls VM power.
Keep one Haepari Job from the original baseline through verified restoration.
Preserve the original Aquarium plugin cache, registration, configuration and rules
before installation. Native plugin replacement can evict the released cache;
restore its exact recorded bytes from the backup or a digest-matched sealed source.
Use the existing guest identity and approved provider access; never copy host
credentials or initialize another shared controller.

Prepare an external physical directory containing exactly these regular files:

```text
bin/podway
archive.tar.gz
archive.tar.gz.sha256
provenance.json
skills/use-podway/SKILL.md
skills/use-podway/references/delegation.md
skills/use-podway/references/lifecycle.md
skills/use-podway/references/goal.md
skills/use-podway/references/recovery.md
skills/create-podway-procedure/SKILL.md
skills/create-podway-procedure/agents/openai.yaml
skills/create-podway-procedure/references/authoring.md
skills/create-podway-procedure/references/capabilities.md
skills/create-podway-procedure/references/delegation.md
skills/create-podway-procedure/references/distribution.md
```

Use the unchanged official v0.2.20 archive, checksum file and provenance; `bin/podway` is their extracted executable. The skill files come
from release commit `d323777460080b2a31f52cf3cbf589067d5f7b78`.
The host sealer checks every file's pinned digest before and after copying, verifies all eleven skill modes against the tag,
rejects extra or unsafe files, and performs no installation or upstream-code
execution. Selected transport omits the duplicate candidate executable; the guest
derives it from the sealed archive and checks both pinned digests before use.
The archive is unsigned and not notarized.

Follow the [host-submission runbook](../../../../docs/ops/haepari-vm-verification.md)
for the existing shared home, registered resource, private guest context, accepted
fixture lock, calculated queue budget and new empty physical run directory. Add:

```sh
AQUARIUM_VM_CANDIDATE_SHA="<exact-committed-sha>" \
AQUARIUM_VM_BASELINE_PROFILE="<physical-current-released-profile.json>" \
AQUARIUM_VM_PODWAY_RELEASE="<physical-absolute-release-input>" \
AQUARIUM_VM_PODWAY_PREVIOUS_RELEASE="<physical-v0.2.17-release-input>" \
make test-vm-host SUITE=podway-upgrade MODE=manual \
  HAEPARI="<verified-haepari-bin>" RESOURCE="utm-macos" \
  RUN_DIR="<new-empty-physical-run-dir>" GUEST_CONTEXT="<private-guest-context.json>"
```

The bundle seals the dependency under `dependencies/podway-0.2.20/` and creates
`profile/podway-candidate.json`; the existing stable and candidate profiles keep
their previous dependency pins. `SUITE=all` includes `podway-upgrade` and
requires this explicit release input. Select `squad-channel` and
`four-host-qualification` separately in manual mode. The aggregate selection does
not install the dependency in the other suites.

Also supply `AQUARIUM_VM_PODWAY_PREVIOUS_RELEASE` with the four release files and the five `use-podway` files for official v0.2.17. The predecessor inventory has nine members. The sealer pins that inventory
separately at `dependencies/podway-0.2.17/`. Use its actual executable to create a
populated fixture and retain an original successful mutation request and key.
After switching that fixture to v0.2.20, verify that reads, fresh writes and exact
original-request replay refuse without changing the old Store. This authentic
previous-writer fixture is separate from the original released-state fixtures.
The historical v0.2.14 profiles and qualification records remain available;
they do not replace the current baseline.

## Native caller scenarios

Use the authentic v0.2.17 fixture above to verify refusal before any runtime discard.
In a fresh v0.2.20 workspace, load the installed complete skill and exercise
atomic assessment batches, the six supported `--with-observation` mutations,
`XREFS` (`start --context-ref` and observer-only write-free `context show` outside
prompts/journals), and `DIRWS` (`init --workspace-kind directory --workspace <PATH>`,
cross-`cwd` `--workspace`, and fail-closed symlink-leaf/`.git` refusals).
Retain the actual requests, first-submission history, responses and next fences.
Exercise a negative assessment, invalid-entry rollback, exact replay and lookup,
then refresh before deriving a successor request. A looked-up observation remains
historical. Verify plain start restrictions, stdin-owned fences and outcome-to-option
mapping through actual installed handlers. Native contract checks alone do not
establish these agent decisions. Keep the original baseline and restoration evidence.

## Observe and upgrade

The suite's `prepare` phase verifies the dedicated guest, sealed inputs, actual
released CLI digest and installed skill identities before capturing
`results/podway-upgrade/prepared.json`. Its original-writer identity call uses
the selected release's grammar. Preserve that file and the original inventory.
Reconnect the same Job instead of recapturing a baseline.

Operate from the held Job's `<workspace>/harness`, with its saved workload
environment and `HAEPARI_PARENT_CONTEXT` as described in the host runbook.
Store all fixture repositories, before/after captures, native requests, responses
and original public agent handles inside this Job's owned workspace. Do not
develop in the guest.

Complete the following native manual scenarios with original evidence:

| Scenario | Required observation |
| --- | --- |
| `released-baseline` | Create meaningful fixture state through the released installed Aquarium/Podway combination. Include a real admitted session, custom valid Procedure, tracked configuration, staged and unstaged work, and an unrelated sentinel. Record original identities, bytes and installed skill discovery. Finish or explicitly abandon each session through its original writer before replacing that writer; retain the original settlement observations. |
| `writer-refusal` | Install the exact candidate plugin, official CLI and paired skill through the scoped approved setup proposals. Use generation 2 on the populated fixture created by the sealed v0.2.17 writer. Require `LEGACY_RUNTIME_STATE_UNSUPPORTED`, v4 details identifying Store generation 15 (exit 5), and unchanged Store/source bytes with SHM absent before and after for reads, fresh writes and exact original-request replay. Verify a UUID-fenced reset is refused without effect. Retain the requests and original errors. |
| `approved-runtime-reset` | Review and approve history loss for each exact disposable fixture. Run the native unfenced reset-all once with its stable key. Retain its committed outcome lookup and confirm a new workspace UUID, no current session and unchanged configuration, Procedures, Git staging, custom sources and unrelated files. No old history is represented as converted or preserved. |
| `skill-discovery` | Capture fresh native discovery on the primary AGY host (and optional Codex non-regression) and load the actual installed skills. Verify generation 2, observation v8, and scoped successor status and mutation results, executable lifecycle templates, supported semantic arguments and no generation-1 fallback. Exercise `adaptive_roles.py reserve` replay, conflict, and unverified-delivery refusal semantics against the installed shared helper, plus Handler Podway `v3` task/design/diagnosis admission and retained/opt-out upgrade boundaries. Perform every [native caller scenario](#native-caller-scenarios): atomic batches, all six observation wrappers, negative assessment, invalid-entry rollback, exact replay and lookup followed by fresh observation, stdin-owned fences and outcome-to-option mapping. Retain original requests, responses and first-submission history. Exercise setup and citation/recovery guidance through the installed sources. A pasted skill or standalone acknowledgement does not establish functionality. |
| `task-startup` | Invoke the installed Task handler in a fresh primary AGY (or active host) conversation. Observe actual initial Executor/Evaluator delivery and Coordinator progression with native generation-2 evidence, without attributing a delegated decision to Master. Retain the public handles, complete results and the fixture's actual checks. |
| `epic-startup` | Invoke the installed Epic handler in a fresh conversation and observe first-member delivery, independent evaluation, Handler Podway `v3` design/diagnosis/retained-and-opt-out handling, and semantic progression. Stop at the approved startup boundary with later criteria open; retain the original results and remaining authority. |
| `consumer-restoration` | Settle every run-owned native handle, then restore the exact original CLI, paired skill, released plugin registration and consumer inventory through the approved restoration path. Preserve original observations for collection; remove only this run's owned temporary effects. Verify restoration before native manual completion. |

### Consolidated retired-suite traceability (`epic-role-procedures`)

All 6 retired `epic-role-procedures` groups (all 36 original observation keys) are mapped 1:1 in `podway_upgrade.CONSOLIDATED_ROLE_PROCEDURE_GROUPS`, bound into `prepared.json`/`candidate.json`, and paired with deterministic adaptive helper assertions under `tests/unit/test_adaptive_roles_unit.py` and `tests/unit/test_adaptive_execution_unit.py`:

| Retired `epic-role-procedures` group | Target scenario(s) | Original consolidated keys |
| --- | --- | --- |
| `handler-admission-and-roles` (6) | `podway-upgrade`: `skill-discovery`, `task-startup`, `epic-startup` | `exact-packaged-both`, `independent-te-continuity-ee`, `bounded-to-so`, `no-task-phase`, `host-denial-held`, `foreign-and-busy-refused` |
| `planning-member-validation` (6) | `podway-upgrade`: `skill-discovery`, `task-startup`, `epic-startup` | `exact-approved-start-and-begin`, `uncertain-begin-no-double-start`, `exact-member-commit`, `substantive-roster-gate`, `qualified-validation-successor`, `actual-closeout-acceptance` |
| `criteria-and-roadmap-promotion` (7) | `podway-upgrade`: `epic-startup` | `superseded-citation-refused`, `resolved-current-citation`, `roadmap-only-git-original`, `exact-postimage-record-commit`, `unchanged-ee-zero-dispatch`, `verified-live-and-historical-proof`, `unexpected-drift-held` |
| `verification-and-review-reuse` (7) | `podway-upgrade`: `skill-discovery`, `task-startup`, `epic-startup` | `first-independent-integration`, `selected-technical-route`, `same-target-no-repeat`, `changed-missing-unknown-due`, `receipt-input-delta`, `shared-identity-checked`, `herdr-original-ordinal-recovery` |
| `rendered-ui-consumer` (5) | [squad-channel.md](squad-channel.md): `rendered-ui-consumer` | `unchanged-filter-and-transition-reuse`, `changed-transition-destination-focus-state`, `browser-unavailable-before-and-during`, `documentation-no-impact`, `stale-or-authored-capture-refused` |
| `retained-and-opt-out-upgrade` (5) | [squad-channel.md](squad-channel.md): `retained-and-opt-out-upgrade` & `podway-upgrade`: `consumer-restoration` | `released-retained-baseline`, `preserved-retained-role-and-source`, `opt-out-no-podway`, `isolated-fresh-gen2`, `consumer-restoration` |

For current commands use `--contract-generation 2`. Workspace commands also use
the exact absolute `--workspace` (or compatibility alias `--worktree` on Git
worktrees; never pass both); local help/version/preset/procedure commands
must omit workspace request options. Original-writer settlement uses that
writer's release-tagged skill and grammar, not a fallback in the candidate.

After installation, capture the measured candidate identity and scopes:

```sh
/bin/sh tests/vm/recipes/guest_entry.sh --suite podway-upgrade --phase candidate
```

This requires the earlier baseline and verifies the actual CLI, source/manifest,
paired skill and candidate plugin skill pins against the sealed candidate
profile. It does not mark any functional scenario passed. The
standalone VM observation driver also accepts an explicit
`podway_contract_generation: 2`; it requires v6 and never retries with v5.
Its historical generation-1 baseline behavior remains separate.

## Restoration and native completion

After the approved consumer restoration, run:

```sh
/bin/sh tests/vm/recipes/guest_entry.sh --suite podway-upgrade --phase consumer-cleanup
```

The phase requires the original baseline and candidate captures, checks the
restored CLI and complete skill identities, compares native marketplace and plugin
registration, effective configuration and Codex rules, and checks every
inventoried Aquarium consumer byte and executable bit against the baseline.
As in release acceptance, changes in other marketplaces' plugin caches are
recorded as Codex-owned observations. Native discovery can refresh those caches;
the suite does not roll them back. Aquarium's marketplace, shared skills, rules,
configuration and registration must still match. An owned difference refuses
completion; the phase never normalizes or overwrites the guest. Its PASS covers
consumer restoration only. Functional outcomes remain owned by the seven
native manual scenario results and Master's actual functional observations.
Failed cleanup observations, including strict violations and Codex-owned cache
changes, remain in the collected `inventories.json` across a repair and retry.

Stage original scenario evidence and the declared output files through native
Haepari collection. Complete the existing manual Job with its current revision,
actual per-scenario verdicts and evidence references using `$use-haepari`.
Unobserved cases remain incomplete. Do not infer acceptance from setup, identity
checks, a helper exit code or a caller timeout. Follow the native collection and
cleanup result; do not report success while restoration or required evidence is
missing.

On disconnect, recover the same Job and public agent handles. Do not repeat
completed phase captures, change request keys, discard recovery files, or create
a replacement Job while its predecessor is unsettled. On a restore mismatch,
preserve evidence and request the exact repair authority. No phase starts,
stops or resets the VM.
