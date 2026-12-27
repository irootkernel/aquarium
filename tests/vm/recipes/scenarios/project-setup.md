# Installed project setup and upgrade qualification

This suite is prepared by TASK-223; every functional outcome is unverified until
TASK-224 records actual execution. Source inspector results are not skill results.
Use the existing [managed VM runbook](../../../../docs/ops/haepari-vm-verification.md)
with `make test-vm-host SUITE=project-setup MODE=manual`, one registered `utm-macos`
Job, the shared authorized `HAEPARI_HOME`, a physical run directory and sealed
stable/candidate profiles for the exact committed candidate. Resolve candidate
profile pins after the candidate exists; do not substitute an earlier source SHA.
Master controls VM power. This document grants no installation or VM authority.

## Held Job and preserved evidence

Keep one Job occupied from released baseline through candidate installation,
manual cases, consumer cleanup and native collection. Save its parent context and
workload environment using the runbook. Reconnect the same Job after interruption;
use the current native job revision for manual completion. Do not acquire the
parent VM recursively or fabricate receipts, scenario verdicts or successful skips.

Inside the authorized Job, run `tests/vm/recipes/guest_entry.sh --suite project-setup
--phase <phase>` from the harness with the saved workload environment. `ready`
installs nothing. `prepare` captures the released profile's actual installed skill
identity and inventories and seeds six disposable Git projects below the Job’s
`project-setup-worlds/<capture>/main/`. Fresh `standalone-dev`, `standalone-docs`,
`standalone-tests` and `migration` variants each contain an independent existing
project. The `bundle` variant holds its manifest and both fresh roots together;
`bundle/development-bundle.json` selects only Sanho, with no MCP or guidance expansion. Preserve all original captures and failures.
The helper validates the installed released identity and fixture inputs before creating any
worlds. It neither installs tools nor invokes a skill, product, test suite or provider.

After `prepare`, perform **released-baseline** before any candidate installation:
exercise the released standalone children on disposable project copies, record
actual discovery, an approved bounded setup change and its preservation on repeat,
and observe the existing ledger behavior. Retain original before/after inventories,
selected paths/versions, diff and child outcomes, not only a version string. Record
known unsupported new behavior as unavailable. Place bounded non-sensitive evidence
in `results/project-setup/cases/released-baseline/{observation,before,after}.json`.
Never rewrite the released result to match candidate expectations.

Then install the exact sealed candidate through the already authorized VM path,
including any separately approved shared Python/status prerequisite. Verify the
installed payload and complete skill tree against that candidate, native fresh
skill discovery and matching stable/candidate profiles. Capture `candidate`.
The recipe requires successful candidate-bound original prepare/identity/inventory
records and valid baseline JSON before later captures. JSON parsing establishes
structure and ordering; actual baseline meaning and functional judgments remain
with the operator. The recipe performs no installation.

## Actual manual cases

For each row, retain original observations, exact candidate/installed identity,
approvals, changed paths and before/after inventories under its case directory.
Use new disposable copies for independent runs. Never execute a fixture's missing
runtime, install a synthetic runtime or run production/external E2E effects merely
to get a green result. Authorized runtime preparation is a separate observed action.

| Case | Required observation |
| --- | --- |
| released-baseline | Meaningful released child behavior before upgrading, original consumer state, native attempt/recording result and any unavailable capability. |
| installed-discovery | Fresh installed `setup`, all three standalone children and development-only bundle resolve to the exact candidate. Preserve prior project configuration, native status history, multi-version pins and shared Aquarium Python runtime. Verify required recorder capability or report its concrete prerequisite before mutation. |
| existing-project | Run `setup` on `existing`: root/instructions/worktree first, then dev → docs → test (`Mode 1` `aquarium-test-contract/v2` enrollment: `.NOTPARALLEL:`, 7 `.PHONY` targets, read-only `test-prepare`, tracked `.gaori/tester.yaml` `version: 2` with standalone positive `release.timeout_sec` when `make release` is declared, dieted `release:` with zero prereqs/`release-preflight` first/no `test-*` re-aggregation, `.gitignore` allowlist + `/release/`, and optional `tests/manual-e2e/` `## Manual E2E` enrollment) discovery at phase entry. Default docs adoption keeps established `docs/` paths and EPIC-701/TASK-702. Preserve existing mise comments/pins unless the exact proposal explicitly changes them. Existing meaningful handlers remain usable; actual complete-gate results are separate from structural inspection. |
| polyglot-project | Run `setup` on `polyglot`: discover both Python and Rust product modules, retain multiple Python versions and Cargo MSRV roles, propose Make-owned native leaves and serial fail-fast aggregate. Prepare dependencies only through separate approved setup; handlers refuse absent runtimes/dependencies without installing or falling back to PATH. Observe native pass/fail details and summary; reuse earlier exact-applicable output evidence rather than rerunning unchanged profiles. |
| planning-only | Run `setup` on `planning-only`: independently finish approved development/documentation work, report missing product implementation/public interface for test setup, name the implementation and `test-setup` continuation. No fabricated tests, no-op Make target or aggregate success claim. |
| scoped-failure | Run `setup` on `scoped-failure` with its missing Python pin; preserve the nonempty native mise missing mapping and refusal before test execution even if direct `mise exec` could fall back to PATH. Continue independent docs adoption. Also observe a development recording failure after successful configuration: retain both outcomes, do not relabel docs/test readiness, and return exact child record-only continuation. |
| fresh-adoption | Use `main/fresh-adoption`, a genuine product with `.python-version` and no mise configuration. Explicitly select mise adoption; preserve the existing selected version first, verify missing-runtime refusal, then prepare the exact runtime only through separately approved setup. Keep the original no-mise input and actual proposal/result evidence. |
| docs-bootstrap | Use `main/docs-bootstrap`, a public greeting CLI with no docs tree. Observe dev setup and then an explicit documentation bootstrap proposal and approval. No established IDs or paths exist to migrate. Test setup still requires meaningful product coverage. |
| approvals-and-refresh | Reuse a concrete covered approval across child handoffs. Introduce a controlled edit to a proposed shared target between phases: refresh the affected state, reconcile overlapping proposals and obtain approval only for uncovered effects. Preserve unrelated staged/unstaged sentinels and conflict state; do not apply stale snapshots. Use the untouched `migration/existing` variant for an explicitly selected and separately approved docs migration subcase. Store its own observation/before/after objects under the `migration` key of the three `approvals-and-refresh` records, alongside the primary subcase under `approval-refresh`; reference original native operations separately. Adoption cases perform no implicit migration. |
| standalone-and-bundle | Invoke dev, docs and tests on their independent `standalone-*` variants. Invoke development-only `dev-setup-bundle` using the fresh `bundle/development-bundle.json` and its two colocated roots, which earlier cases must not mutate. For another independent run, materialize a new full variant group from the sealed checkout with `setup_fixture.seed_variants` beneath `project-setup-worlds/reseed-<id>/` and record its identity. Do not rerun released-baseline preparation after upgrading. Never copy the manifest alone or reuse modified roots. Observe no docs/tests expansion, no unselected mise adoption, original component scope and one recorder submission per entered dev attempt. No implicit repository scan or `setup-bundle`. |
| recording-and-attribution | Observe dev's exact closed attempt/result and identical record-only retry after a controlled failure, without setup's duplicate submission or synthetic rollup. A legitimate later native attempt remains distinct. Resume an independently approved child-owned candidate and preserve its original change-origin; new setup-origin changes inherit setup (or an already established parent) separately from recording ownership. Inspect prepared attribution without a commit unless separately authorized. |
| consumer-cleanup | Settle writers and run-owned native handles, remove disposable project copies/temporary effects, and verify the declared retained candidate/plugin/shared-runtime configuration and exact consumer inventory. Preserve original failures and all evidence required for collection. |

Use approved guest identities only; never copy host credentials. Keep raw sessions,
provider payloads, status ledger contents and other private runtime evidence under
their native private owners. The JSON observations contain only bounded non-sensitive
facts, identities, decisions, original outcomes and evidence references. Do not put
secrets or private transcripts in the collected archive or canonical documentation.

## Completion and cleanup

After functional cases, remove all run-owned `project-setup-worlds/` variants,
including failed prepare attempts, after retaining their required evidence. Before
`consumer-final`, write the independent Job-owned `retained-state.json` in
`results/project-setup/`. It contains the exact `candidate_sha`, the expected full
`inventory` and effective configuration `state` using the existing candidate
capture’s shapes. Review that declaration against `candidate.json`, not an immediate
new snapshot. For each approved changed inventory path, supply an
`approved_changes` item with `installation_scope`, `relative_path` and the actual
`approval_reference`; the expected bytes still come from the declared inventory.
A changed effective configuration also needs its `configuration_change_approval`.
Do not preapprove unspecified deltas or derive the declaration from an unexplained
leftover. These are ordinary Job evidence inputs, not project or native tool state.

Both final and cleanup recapture the current sealed candidate/complete skill identity,
effective Codex configuration and shared snapshot inventory. They compare against
the independently declared expected state and candidate baseline, permitting only
the named approved deltas, and require every run-owned world to be absent. The
helper’s `observable_cleanup` covers only those explicit observations. Snapshot
roots omit mise/Sanho executables and stores and other global effects; source
observations cannot prove native handle settlement or skill decisions. Record the
actual whole consumer assessment in the existing consumer-cleanup case before
staging, including all affected tool/config/runtime/resource and settlement evidence.
The retained upgraded combination remains installed as declared.

The case’s `observation.json` may carry `manual_consumer_assessment` alongside its
original `candidate_sha` and `observations`. Populate it only from an actual original
manual assessment, using these fields:

```json
{
  "candidate_sha": "<exact committed candidate>",
  "cleanup_capture": "captures/consumer-cleanup/<current-successful-id>.json",
  "consumer_cleanup": "verified",
  "coverage": "full",
  "observer": "<actual manual observer>",
  "assessment_reference": "<original assessment identity or path>",
  "evidence_references": ["<original full consumer evidence>"]
}
```

`coverage: full` asserts assessment of every affected consumer scope, including
those outside the helper’s observations; it cannot stand for a missing observation.
Use the existing `consumer_cleanup` vocabulary: `verified`, `failed`, or `unverified`.
Keep partial coverage and absent evidence unverified. The helper records this caller
assessment and provenance; it neither performs nor authenticates the manual work.
Actual semantic truth remains with the authorized manual operator and evaluator.

During `stage-evidence`, the join requires the exact candidate and current selected
successful cleanup capture, helper-observable cleanup verified, full manual coverage,
and nonempty observer/assessment/evidence references. Only then can an original
`verified` manual assessment propagate to exported `result.json`. Missing, malformed,
stale or incomplete proof remains unverified; a valid negative assessment propagates
failed. Either state keeps the unchanged host acceptance gate blocked even if native
completion reports PASS. A new cleanup capture invalidates the old manual binding;
reassess that capture from actual observations, preserve the old evidence, and restage
with a fresh staging ID. No current source or synthetic test result supplies a manual
assessment for TASK-224.

Use a distinct `--capture <identifier>` for an explicitly reconciled retry within
the same held Job. Default `initial` is write-once. Immutable originals live at
`captures/<phase>/<identifier>.json`; `<phase>.json` selects the current attempt and
lists its history. A failed current capture blocks dependent phases until a new
successful capture replaces that selection. Failed worlds remain attributable to
their capture and must be cleaned before final/cleanup. Do not delete originals,
reset the Job or replay an uncertain native operation. `result.json` retains prior
results, and staging retains every attempt’s archive pairs under `staging/<id>/`.
The existing archive-pair recovery protocol publishes the current fixed outputs.

For every case, supply `observation.json`, `before.json` and `after.json`, including
actual failures or unverified outcomes. Each is a nonempty candidate-bound JSON
object; `observation.json` includes a nonempty `observations` array. Record actual
facts, original outcomes and evidence references; structure alone never proves a
meaningful manual result. Run `stage-evidence` to archive those files and content
manifests. Missing or invalid records make transport incomplete; archive presence
never establishes functional success. Incremental restaging uses a fresh capture,
retains originals and publishes `history.tar` plus its manifest so native collection
keeps prior phase/staging failures as well as current case archives. Complete the
original Job with the native
`haepari.manual-result/v1` document and current revision only after actual cases and
cleanup have been assessed. Failed or unavailable cases remain failed/unverified.
Collect through the same managed Job. Promote only accepted bounded structured
outcomes under the [evidence-residency contract](../../../../plugins/aquarium/references/evidence-residency.md);
ignored runtime artifacts remain private local evidence. Master functional acceptance
and independent evaluation remain separate from native manual completion.
