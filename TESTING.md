# Testing

## Contract

- Contract: `aquarium-test-contract/v2`
- Profile: `make`

The root `Makefile` is the executable authority; this document records its intended meaning and never authorizes a handler to skip a check.

Ruby and Python validation is limited to objective package structure and executable helper behavior. It does not compare skill prose, sentence order, line wrapping, diagnostic wording, or private implementation names. Master verifies skill functionality separately after updates: multi-step workflows, decisions, recommendations, approvals, and handoffs. A passing `make test` does not establish that those behaviors work. The gate does not invoke LLM evaluators; agents report affected manual checks without claiming an unobserved result.

## Canonical Commands

- Complete serial Tier-1 gate: `make test` (Gaori `base`)
- Static preparation (read-only): `make test-prepare` (Gaori `prepare`)
- Authoring-only Python formatting: `make fmt`
- Unit tests: `make test-unit` (Gaori `unit`)
- Integration tests: `make test-int` (Gaori `int`)
- End-to-end tests: `make test-e2e` (Gaori `e2e`)
- Host-tool-independent dirty-worktree-safe deploy packaging gate (Tier-2): `make test-deploy` (Gaori `deploy`)
- Fail-closed native host CLI release verification gate (Tier-3): `make test-release` (Gaori `test-release`)
- Podway v0.2.20 compatibility in a disposable checkout: `PODWAY_BIN=<absolute-path> make test-podway-compat`
- Gaori v0.2.1+ within v0.2.x compatibility: `GAORI_BIN=<absolute-physical-path> make test-gaori-compat`
- Sanho v0.2.11+ compatibility: `SANHO_BIN=<absolute-physical-path> make test-sanho-compat`
- Explicit manual guest acceptance: `AQUARIUM_VM_REQUEST=<absolute-request-path> make test-vm`

The root `Makefile` declares `.NOTPARALLEL:` and zero-prerequisite aggregate gates (`test`, `test-deploy`, `test-release`) invoking sub-stages serially via recursive Make recipe calls, stopping on the first failure under parallel Make. Every handler is non-interactive: Make exports zero-auto-install toolchain guards (`MISE_AUTO_INSTALL=0`, `MISE_EXEC_AUTO_INSTALL=0`, `GOTOOLCHAIN=local`, `RUSTUP_AUTO_INSTALL=0`), enforces `NO_NETWORK_ENV` (`PIP_NO_INDEX=1 GIT_TERMINAL_PROMPT=0 GIT_ALLOW_PROTOCOL=file`) across `test-unit`, `test-int`, and `test-e2e`, disables inherited pagers, clears inherited `PYTEST_ADDOPTS`, disables implicit pytest plugin autoloading (`PYTEST_DISABLE_PLUGIN_AUTOLOAD=1`, loading `pytest-xdist` explicitly via `-p xdist -n auto --dist worksteal`), and invokes Git with `--no-pager` for whitespace validation. Each common and compatibility stage runs through `tests/run_prepared.py --repository .` using deferred `override RUN_STAGE = $(BOOTSTRAP_PYTHON) -I -B tests/run_prepared.py --repository . --stage $@` (with `test` invoking `--substages $(MAKE) -- test-prepare test-unit test-int test-e2e` and `test-prepare` delegating once to internal `.PHONY: _test-prepare`, keeping `override RUN_PREPARED :=` for individual recipe lines; `make.stage_timing_enrolled == true`), emitting one aligned post-order `[YYYY-MM-DD HH:MM:SS -> YYYY-MM-DD HH:MM:SS ±HH:MM | %10s] exit: %3d, <stage>` timeline line (`time.monotonic()` `0.0s`..`999h59m59s`, start offset emitted only on mid-run DST change, TTY-inherited / non-TTY column-0 newlines, `128 + signum` on signals, zero Gaori parser collision) while leaving legacy flag-less `os.execvpe` calls unchanged; `test-requirements` verifies `.venv/bin/python` matches the `mise.toml` Python pin and installed minimums. The repository selects `.venv/bin/python` when present, otherwise `python3`. It selects `.venv/bin/ruff` independently when present, otherwise `ruff`; command-line overrides cannot replace those identities.

`make release` is intentionally omitted (`AQTEST-007`): Aquarium distributes no compiled release archive or installer into `RELEASE_DIR`; its four-host Git/marketplace publication and release-time AGY `.zip` packaging are governed by [`docs/ops/release-policy.md`](docs/ops/release-policy.md) and `$aquarium:release-handler`. `/release/` remains gitignored in `.gitignore`. On packaged `v2` repositories that do declare `make release` (or `release-patch`), the contract uses the dieted post-freeze recipe: zero Make prerequisites, `release-preflight` (or `release-patch-preflight`) first, direct packaging and bundle smoke only, zero recursive `test`/`test-*` re-aggregation, and a standalone positive `.gaori/tester.yaml` `release.timeout_sec` budget.

## Podway generation-2 installed qualification

The v0.2.20 rehearsal requires the sealed inputs with both pinned skills
and the authentic v0.2.17 predecessor. The existing operator scenario remains
its original-release procedure until that task updates it.

`SUITE=podway-upgrade MODE=manual make test-vm-host` prepares the separately authorized installed-upgrade verification. Supply `AQUARIUM_VM_BASELINE_PROFILE` matching the host's installed released combination. `AQUARIUM_VM_PODWAY_RELEASE` and `AQUARIUM_VM_PODWAY_PREVIOUS_RELEASE` name the physical candidate and previous release inputs described by the [operator scenario](tests/vm/recipes/scenarios/podway-upgrade.md). The host seals the exact official archive, checksum, provenance, executable and complete upstream skill files and binds a separate Podway candidate profile. It preserves the previously qualified baseline and ordinary candidate profiles. `SUITE=all` includes this suite and requires its input as well.

The seven native manual cases cover real released state, unchanged writer refusal, explicitly approved fresh-runtime reset, installed discovery, actual Task/Epic startup and verified consumer restoration. The preparation/candidate captures check identities only; restoration PASS covers its filesystem postcondition only. Skill correctness requires native manual results and Master's actual functional observations. Missing exact-candidate or installed evidence leaves the current adoption unaccepted. Ordinary `make test` neither installs the candidate nor submits a VM Job.

## Stage Mapping

Project toolchain regressions cover exact and unresolved mise declarations,
multiple project pins, symlink refusal, native support constraints, neutral PATH
observations and scoped global/status compatibility. Disposable native mise
checks can verify child-environment selection with fixture executables and
missing-runtime refusal before `exec`; they do not qualify real language runtime
installation or skill decisions. TASK-224 retains dedicated installed/upgrade
verification and original manual results.

Test-setup regressions cover Make-owned TypeScript, retained Bun adapters, profile ownership, reachable native handlers and serial exactly-once fail-fast execution under parallel Make. They reject repeated prerequisites and stage reentry through Make recipes or Bun scripts. Discovery cases cover nested manifest candidates, malformed or unsupported inputs, symlink gaps and exclusions relative to the repository. Python harness legacy checks retain the affected layer even in other product languages. Runtime-guard cases cover physical path aliases and missing preparation before native execution.

Native framework pass/fail logs and optional Gaori existing-log extraction remain separate development evidence. The automated gate does not install those frameworks or prove skill decisions.

| Stage | Checks |
|---|---|
| `test-prepare` | Strictly read-only directory-scoped Ruff format check (`ruff format --check`) and lint for maintained Python files under `plugins` and `tests` (`[tool.ruff] include = ["*.py"]`); plugin-manifest JSON parsing; Ruby syntax; package metadata, local references, basic Procedure structure, and release-version identity; whitespace validation. Use authoring-only `make fmt` to rewrite Python formatting. |
| `test-unit` | Parallel pytest (`-p xdist -n auto --dist worksteal`, `NO_NETWORK_ENV`) tests for isolated installed-plugin resource containment through the Ruby link checker, complete upstream skill inventories, Procedure routing and qualification harnesses, production-status contracts and storage, committed-payload packaging, release-QA evidence and publication helpers, VM host/guest harness helpers (including four waived pre-existing `unittest.TestCase` suites under `AQ-WAIVER-001`), deploy snapshot helpers (`tests/unit/test_run_deploy_compat_unit.py`), pure native `pytest` CodeGraph probe coverage (`tests/unit/test_probe_codegraph_unit.py`, unquarantined and outside `AQ-WAIVER-001`), and the setup, documentation, release-note, review-target, and tool-adoption inspectors/auditors. |
| `test-int` | Unified parallel pytest (`-p xdist -n auto --dist worksteal`, `NO_NETWORK_ENV`) integration stage covering production-status persistence, concurrency, stored-key removal and inventory-retention scenarios, documentation, global-tool and testing inspectors, manifest normalization, commit gates, VM profile contracts, and the physical `AF_UNIX` / isolated `python3 -I -S -B` CLI boundary suite for `probe_herdr_core.py` (`tests/test_probe_herdr_core_int.py` using `tests/support/repo_config.py::allocate_short_socket_dir()`, `<= 96` UTF-8 bytes), plus the waived pre-existing `unittest.TestCase` tool-inspection suite (`tests/test_inspect_tools.py` under `AQ-WAIVER-001`). |
| `test-e2e` | Parallel offline Python pytest (`-p xdist -n auto --dist worksteal`, `NO_NETWORK_ENV`) scenarios invoking the shipped production-status, test-setup, release-QA freeze/confirmation, and local release-orchestration fixture CLIs as black boxes against isolated temporary fixtures, plus deterministic four-host plugin package staging/artifact inspection with child-process manifest and hook checks. |
| `test-deploy` | Host-tool-version-independent, dirty/staged-worktree-safe outer deploy packaging gate (`tests/run_deploy_compat.py`). Materializes a disposable `/private/tmp` snapshot with a `[core]`-only 7-key `.git/config`, verifies reproducible four-host `candidate_artifact.py` staging, `plugin_manifest.py` identity, `payload_tree_sha256` parity, and excluded-path hygiene, and runs `verify_{podway,gaori,sanho}_compatibility.py` only when `PODWAY_BIN`/`GAORI_BIN`/`SANHO_BIN` are explicitly supplied (zero host `PATH`/`~/go/bin`/`~/.local/bin` auto-discovery; host suitability checks belong strictly to user-facing skills `$aquarium:dev-setup`, `$aquarium:dev-setup-global`, and `$aquarium:version`). Cleans up snapshot and staging dirs on pass (`chmod -R u+w`); preserves paths on failure. |
| `test-release` | Strictly disjoint, fail-closed native host CLI release verification (`tests/verify_release_native_clis.py`). Fails closed if `agy`, `claude`, or `zcode` is missing on `PATH`; builds four-host staged packages from a disposable `/tmp` `main` snapshot via `tests/vm/candidate_artifact.py::build_host` and runs strict `agy`/`claude`/`zcode` validators on both staged packages and the unified source root. |

### Legacy v0.1.x Quarantine Marker (`@pytest.mark.legacy_v01_adaptive`)

`pyproject.toml` registers `@pytest.mark.legacy_v01_adaptive` (enforced via
`--strict-markers`) to quarantine tests coupled to v0.1.x modules scheduled for
Wave 4B/4C retirement (`adaptive_*.py`, `inspect_tools.py`,
`inspect_global_tools.py`, `map_native_delivery.py`, `manage_release_qa.py`, and
`skills/goal-evaluator/`). Default `make test` still executes all tests; run the
forward-surviving subset directly with:

```bash
PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 .venv/bin/python -m pytest -p xdist -n auto --dist worksteal -m "not legacy_v01_adaptive" tests/unit tests/e2e
PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 .venv/bin/python -m pytest -p xdist -n auto --dist worksteal -m "not legacy_v01_adaptive" --ignore=tests/unit --ignore=tests/e2e --ignore=tests/vm tests
```

Do not tag forward-surviving suites (`test_task_commit_gate.py`,
`test_normalize_manifest.py`, `test_inspect_docs*.py`, `test_inspect_testing*.py`,
`test_aquarium_status*`, `test_agy_plugin_package_cli.py`,
`test_release_orchestration_fixture_cli.py`, `test_vm_host_wrapper_unit.py`,
`test_tool_catalog_schema_unit.py`, `test_repo_config_unit.py`,
`test_probe_herdr_core_unit.py`, `test_probe_herdr_core_int.py`,
`test_herdr_core_pane_unit.py`,
`test_probe_codegraph_unit.py`) with
`legacy_v01_adaptive`. Module-level `pytestmark` on `tests/test_inspect_tools.py`
preserves its `unittest.TestCase` class under `AQ-WAIVER-001`.

Dependency installation is outside every handler. `test-prepare` is strictly read-only (`ruff format --check plugins tests`); use authoring-only `make fmt` to rewrite maintained `.py` files under `plugins` and `tests` (governed by `[tool.ruff] include = ["*.py"]` in `pyproject.toml`).

Goal Evaluator helper tests in `test-unit` cover assignment preparation and filesystem
safety, operative dispatch rendering, supplied native-record correlation, Codex
and Claude delivery binding, and the public Codex read client's protocol behavior.
Formal v1 cases use synthetic records and disposable transports and preserve their
original digest domains. Ordinary v3 cases validate schema-selected preparation
and rendering without snapshot reads or telemetry and reject ordinary input at
formal binders. These tests do not establish skill functionality. Actual native
dispatch, feedback, settlement and recovery need separate observations; declared
formal delegation additionally retains its genuine qualification contract.

Role-name migration tests preserve ordinary v2 inputs and dispatches separately
from v3, reject mixed adaptive v1/v2 role values, and check the unchanged typed
control flow of all five renamed Procedures against exact prior-source fixtures.
Retained source registries and formal role identities keep their original meaning.

The renamed roles still need manual verification in the dedicated UTM VM.
Verify fresh `goal-evaluator` discovery and actual Coordinator, Executor
and independent report-only Evaluator progression across the seven handlers.
Include research, planning and documentation assignments, negative assessments,
corrections and recovery. Check that retained sessions and reports keep their
original identities and that a v3 workflow cannot reinterpret a v1 binding.
Record the exact installed candidate and tool combination. These observations
require the existing installation and VM-test authorization; ordinary tests do
not install the candidate or run `make test-vm`.

`test-podway-compat` is an external-artifact gate outside ordinary
`make test`. For `v0.1.24` (`EPIC-058`), `tests/verify_podway_compatibility.py`
and `tests/podway_runtime_qualification.py` verify the official v0.2.20
artifact and exact Aquarium candidate. See [Podway v0.2.20 adoption](#podway-v0220-adoption)
for the disposable checkout and installed verification boundaries.

For distribution readiness, verify the official v0.2.20 Apple Silicon
archive, checksum, provenance, executable, source and manifest identity.
Use a physical disposable Git checkout under `/tmp` with no live Store state
and a physical absolute `PODWAY_BIN`. Such a gate can prove only exact
candidate/runtime compatibility. Podway owns its producer release gate.
Installed upgrade verification and Master's actual skill observations remain
separate. Verify fixed skill-tree pins across CLI versions, current scoped
recovery, default Markdown handoff refusal before start/file creation and
separate Codex/Podway goals. Legacy attachment evidence belongs to the
compatible release that implemented it.

For the v0.2.14 adoption, UTM installed verification must also cover fresh Codex and Claude skill discovery, Direct setup and managed-session workflows, stable-version eligibility without an upper bound, legacy and writer-mismatch recovery with separately approved history loss, and the absence of retired daemon/job/mode commands from the affected current paths. Preserve the baseline's running sessions and services. Bind results to the exact installed candidate and distinguish fixture evidence from Master's functional results.

## Retirement evidence and final qualification

TASK-101's non-installing verification retains its original incomplete result,
corrected finite preservation observations and separate native/consumer cleanup
outcomes. The one-off case and its exclusive input, export and test paths are
retired after TASK-102 cold integration consumed those originals. The
[current qualification boundary](tests/vm/README.md#task-102-current-qualification)
keeps that evidence separate from the changed installed candidate.

Shared builder, combination sealing, recovery and receipt-bound export tests
remain. TASK-102 still requires applicable installation/upgrade evidence, actual
Master observations, current P/Q and consumer cleanup, one exact-final project
gate and the bounded final host observation. Ordinary local tests do not perform
those VM or host operations.

## Workflow Functional Verification

Source and fixture checks do not establish host routing or multi-step skill behavior.
Bind every observed result to the exact Aquarium candidate and applicable native
tool source. Record performed and unperformed outcomes in the owning workflow's
Podway evidence and final handoff; without Podway, use the final handoff. Apply the
[evidence residency contract](plugins/aquarium/references/evidence-residency.md)
when promoting a durable result. The scenarios below require their own applicable
execution authority; this list
authorizes no installation, session replacement, provider call, clipboard write,
broker operation, deletion, commit, or publication.

| Scenario | Required observation |
| --- | --- |
| Selected review route on a prior Procedure and after context restoration | Reject unsupported routes before dispatch; preserve the exact live operation and supported recovery without silent provider or route changes. |
| Blocker at ordinal four and one additional authorized correction | Stop at an unset user choice; consume one granted correction and confirmation once, then ask again if a blocker remains. |
| Task resume with an optional plan artifact | Verify the exact attached digest and size; changed or missing content blocks implementation, while absence of an optional artifact remains valid. |
| Staged Herdr review, terminal lifecycle, and `herdr-review-repeat` | Dispatch explicit standalone `staged` default on single-runtime `herdr-core` (report-only/no-stage, stopping on empty `staged` with exact paths, implicit still needing target+reviewer) with unique `c-rev-<id>` / `[C] rev-<id>` names (`herdr_core_pane.py`, `headless_noop` when headless or on custom endpoints) and every canonical reviewer restriction; retain direct standalone terminal by default with separate non-repeat/completion closure and abandoned-session handle disclosure while handler-delegated and direct `task-review` checkpoints (including Squad Channel recovery) close immediately; exercise `herdr-review-repeat` (`edit-and-converge` with `HEAD`-tip/clean-index guards, uniform pre-edit `index != worktree` options, cumulative post-stage and mid-round drift checks, and `index == worktree` check coverage; `discussion-only`; `Withdrawn`, immediate `DEADLOCKED` with retained terminal until confirmed close, `NEEDS_USER_DECISION`, `USER_LIMIT_REACHED`, `INCOMPLETE`/`FAILED` including mid-dialogue exit and `--wait` cancellation, bind-time `working`/`blocked`/`unknown`, multiple-review disambiguation, embedded refusal, closed-terminal confirmed seed restart, and deterministic `change-origin`). |
| Task records, prose, dossier, and commit handoff | Settle the canonical record and required dossier decision before review; apply the final prose pass before capture; delegated member acceptance consumes only its applicable one-commit grant. |
| Epic delivery through final acceptance | After one execution-envelope approval, complete each Task and owned correction with evidence, delegated acceptance, and its scoped commit; finish internal validation, prepare closeout, then wait for one actual user acceptance. Progress reports do not pause execution. |
| Epic acceptance after correction or context restoration | Reconstruct the exact envelope, candidate, consumed grants and review ordinals; reject stale acceptance and duplicate grants, refresh affected evidence, and never attribute coordinator acceptance to the user. |
| Independent validation, final Epic closeout, and stopped outcomes | Keep actual user acceptance; reject the internal Epic delegation route. Prior Procedure snapshots retain their original approval contract. |
| Final Task commit and permitted no-commit closeout | After the leaf returns, the caller completes the terminal Action and observes the same session as `completed`. Verify `handed_off` for the required commit; preserve the approved uncommitted diff and report an undisposed reason when no handoff is supported. |
| Epic session boundaries and no-change validation | Finalize each member, pre-validation-remediation Goal and internal validation session before its authorized successor, even when whole-Epic validation remains. Keep correction-group commits inside an active Validation session intermediate. Finalize accepted Epic closeout or independent validation even when no final commit is needed; verify each supported disposition and preserve terminal history. |
| Commit succeeded but Podway finalization failed, became uncertain, or lost context | Report the existing commit and unfinished finalization separately; reconcile the original request and fences before any new mutation. With recoverable acceptance and exact candidate binding, resume the same session without another commit, repeated acceptance, replacement, or repetition of valid checks. If acceptance cannot be recovered, preserve the result and session, report the gap, and obtain the required decision without inferring approval from the commit or committing again. |
| Intermediate commits, approval holds, and changed session identity | Continue work that remains inside the same session after checkpoint or correction commits. Preserve sessions while approval is pending or work is paused, and stop mutations on an unauthorized workspace or session mismatch. |
| Design and War-room final delivery | For a verified required commit or permitted no-commit artifact delivery, observe `completed` and verify `handed_off` with artifact paths, digests and the commit when required. For approved War-room no-change, observe `completed` and verify `not_required`; withheld required commit authority leaves finalization pending and the session running. |
| User-limited commits and excluded Podway paths | An explicitly commit-only continuation reports pending finalization without performing withheld lifecycle actions. Opted-out workflows and non-Git new-project invocations perform no Podway observation, finalization or disposition. |
| First release, settled light candidate, active Design Gate, and publication recovery | Keep baseline, candidate SHA, required scenario evidence, release title, remote ancestry, and separate publication authority consistent. Fixture success is not a release outcome. |
| Corrected plugin loaded in a fresh installed Codex session | Bind the installed package to the exact candidate and observe fresh native skill discovery. EPIC-033 supersedes the original `aquarium_dev_*` expectation with retired MCP declaration/tool absence. Preserve original history and unknowns; JSON/helper checks do not satisfy the real installed-session gate. |
| PM, setup lookup, installer, and Sorage Project setup | Disclose PM files and clipboard replacement separately; preserve selected lookup and pinned installer/cache/lock-file boundaries; Project setup does not trigger broker discovery. |
| Sorage v0.2.0 adoption | Verify native preflight states and refusal without operational probes; mandatory matching-prior-binary backup, verification, and separate restore drill using published GitHub Release assets before one-way `schema 17/18` to `19` and `format 5/6` to `7` upgrade from `v0.1.6` to `v0.2.0` (`v016-upgrade`); all five same-release skills (`use-sorage`, `start-exchange`, `join-exchange`, `supervise-channel`, `report-channel`, excluding orphan `skills/exchange-loop.md`) and connected 59-tool MCP identity/annotations (`26` `use-sorage`, `9` Channel, `24` Exchange); `chmod 0700 run/`, UDS `run/daemon.sock`, Web UI retirement (`sorage web` exit `2`, `state/web-secret` excluded), `16 KiB` inline routing with preserved historical `16,385..65,536`-byte inline rows, abolished `ack` note/`limit`/`message_ref` caps, `context_refs`, `comment set --purpose`, and `v0.1.6` rollback drill; end-to-end Plan Mode Exchange (`exchange-plan-mode`) across two registered Projects on one `SORAGE_HOME`, `HND-027` self-handoff refusal, Project archive/unbind Exchange claim revocation, and restored-home `exchange material-revalidate`; separate Handoff reading/processing/acceptance; Memo and Channel operations, CLI fallback, uncertain recovery, and consumer restoration. See the [VM scenario](tests/vm/recipes/scenarios/sorage-adoption.md). Prior Sorage `v0.1.6` records remain preserved as historical observations: [TASK-094 direct UTM observations](tests/vm/README.md#task-094-direct-utm-sorage-observations), [EPIC-035 directed closeout](tests/vm/README.md#epic-035-installed-observations-and-directed-closeout), [TASK-245 managed UTM Sorage v0.1.6 observations](tests/vm/README.md#task-245-managed-utm-sorage-v016-observations), [TASK-245 installed Squad Channel Sorage v0.1.6 observations](tests/vm/README.md#task-245-installed-squad-channel-sorage-v016-observations), and [TASK-252](tests/vm/README.md#task-252-installed-four-host-and-agy-primary-observations). Sorage `v0.2.0` live UTM macOS VM qualification remains `unverified`. |
| Design QA and committed delivery input | Preserve raw PASS, REVISE, and FAIL separately from operation failure; route content corrections to their owner; document approval alone does not grant commit or implementation authority. |
| War-room no-work and incomplete investigation | Require evidence that expected behavior holds for no-work, retain quality and approval, use canonical note owners or verified no-change, and leave unexplained symptoms incomplete. |
| Status removal after path reuse or symlink replacement | Show and approve the exact stored row; preserve all revision and digest fences and leave replacement paths untouched. |
| Cross-project Initiative orchestration (`$aquarium:initiative-commander`) | Follow the [Initiative Commander scenario](tests/vm/recipes/scenarios/initiative-commander.md): verify `plan-only` zero-mutation discovery, separate missing-SOT approval in `execute`, upfront Initiative Execution Envelope, isolated `DIRWS` (`0700`, zero `.git`) + `XREFS` child coexistence, v1 `source == "user"` Master escalations (child `P06`, final closeout, interactive prompts), `ADR-0012` / `ADR-0019` `herdr-zcode` exclusion from `commander_launch`, Tier-1 exact-SHA reuse, pre-Validation `In Review` hold + Tier-2 isolated E2E + `pre-validation-remediation`, live Git/roadmap re-read `resume`, and Podway opt-out parity. |

Complete applicable functional verification during development, before release
preparation. Do not claim functional completion before Master confirms the
required outcomes or their explicitly delegated verification is settled.
Producer source fixes, release, installation, activation, and cross-skill
acceptance remain separate evidence classes.

Herdr review and standalone `herdr-review-repeat` consensus follow-up
qualification follow the
[observed-scenario guide](docs/implementation-tips/qualifying-herdr-review.md)
and run on an installed exact candidate in the dedicated UTM macOS VM at host
baseline on single-runtime `herdr-core` (`hc`, `ADR-0019`). Both Codex and
Claude reviewers must cover the four supported scopes and both review purposes,
explicit standalone `staged` default (no-stage), unique `c-rev-<id>` / `[C] rev-<id>`
naming and `headless_noop` fallback, standalone terminal retention/closure and
orphan boundaries versus embedded immediate closure, `herdr-review-repeat` hunk
safety and semantic termination, actual readiness, output, recovery, embedded
workflows, legacy `herdr-tui` / stale `HERDR_ENV=1` refusal, and peer routes. Keep reviewer identity and activity,
complete report, native operation outcome, dialogue consensus state (distinct
from `APPROVE` and ordinals), criterion assessment and Master's manual result
separate. Missing observations remain unverified; a fixture receipt or passing
Make gate cannot substitute for them.

## Build and test artifact cleanup verification

The [artifact cleanup contract](plugins/aquarium/references/artifact-cleanup.md)
defines the instruction behavior below. Package validation checks structure and
links. Actual cleanup behavior remains unverified until Master supplies
candidate-bound observations from these manual scenarios. No prose-matching test,
automated LLM gate or new helper schema is added.

Use disposable fixtures under an authorized temporary root, with known existing
files and separate producer outputs. Installation-dependent observations follow
the existing dedicated UTM VM policy and require their own execution authority.
This scenario list authorizes no installation, deletion or VM Job by itself.

| Scenario | Required observation |
| --- | --- |
| Direct Task phase and Task-handler delivery | Implementation/verification assigns an owned output location and cleanup owner. After the last consumer, disposable outputs are removed, existing files survive, and Task closeout checks the actual paths separately from Git status. |
| Repeated checks within one Task | An applicable build is reused while needed. The agent avoids per-check full cleans and unnecessary cache copies, then removes disposable outputs when their last consumer finishes. |
| Phase and downstream retention | Only needed files remain, with path, reason, receiving owner and retention end condition. A temporary report remains readable until recipient readback. The receiving owner cleans retained outputs when the condition ends. |
| Failure investigation | Preserve original diagnostics, candidate binding and required reproducer inputs. Remove unrelated disposable build contents without erasing the failed check or inventing a passing result. |
| Epic Handler and Squad Task transition | Task/Support Operators return cleanup results; the Coordinator verifies shared and retiring-agent outputs. Unexplained residue or deletion failure prevents the next Task and successful completion even when tests and reviews pass. A justified retained-output handoff permits continuation. |
| Cleanup failure and recovery | Report the actual failed path, uncertainty and next owner in existing results/gaps. Keep the command verdict separate; after recovery, recheck ownership and active consumers without rerunning unaffected tests or reviews merely for cleanup. |
| Active use, changed paths and context restoration | An active consumer, changed ownership or a symlink outside the declared scope prevents deletion. Resume rechecks current paths and users; it does not trust an old cleanup instruction alone. |
| Validation, diagnosis and test setup | Authorized validation checks, War Room reproductions including no-work outcomes, and disposable test-setup copies return cleanup or justified retention. Report-only Evaluators gain no deletion permission. |
| Release QA and publication inputs | Remove only disposable fixture/build paths after their consumers finish. Preserve the frozen full-pass record, claims, admissions, cluster results and every referenced evidence file for confirmation/recovery, plus release payloads and VM Job collection inputs until their native owners permit cleanup. Unresolved cleanup keeps workflow completion pending without changing calculated scenario verdicts. |
| Shared state and explicit stops | Shared caches, pre-existing files, producer runtime state and installed generations survive routine cleanup. An emergency stop preserves current state and reports outstanding cleanup; ordinary authorized cleanup waits for producers and consumers to settle. |

## Manual VM release acceptance

Complete development functional verification before release preparation.
Release acceptance checks whether an existing installed system accepts the exact
candidate and starts real work. [VM preparation and results](tests/vm/README.md)
and [release scenarios](tests/vm/release-acceptance.md) define the reusable manual
methods. `make test-vm` runs only release upgrade/startup scenarios; adaptive
development uses the explicit compatible-Python `development` operation and its
separate adaptive result. Helper tests exercise guards, actual byte/source identity, native-result correlation,
failure propagation and recovery without providers; they do not verify skills.

Invoke that gate only through release-handler or Master's explicit VM-test
request. Keep it outside ordinary `make test` and automatic Task/Epic checks.
Historically under `EPIC-024`, the dedicated UTM VM ran manually against Codex
only without Haepari, using candidate-matched test sources inside the guest
while the host release workflow guided preparation and collected the result.
Under the managed policy cutover qualified by TASK-090 and the `EPIC-052`
four-host unification cutover, Aquarium's release gate submits one
outer-boundary manual Job (`make test-vm-host` with `SUITE=release-acceptance`
and `MODE=manual`) over the shared release controller (`HAEPARI_HOME`) and
registered `utm-macos` resource, defaulting to AGY primary
(`AQUARIUM_GUEST_HOST=agy`) and invoking the reusable guest scenarios inside
that held Job without recursive resource acquisition. When cross-host
packaging, hook, or host-runtime contracts change, run the optional
`SUITE=four-host-qualification MODE=manual` gate under explicit VM-test
authority. Locally, `RELEASE_TAG=v<version> ruby tests/validate.rb` (alongside
`plugin_manifest.py`) validates
synchronized metadata across all four host manifests
(`plugins/aquarium/.{antigravity,claude,codex,zcode}-plugin/plugin.json`),
`$use-gaori` `test-release` (`make test-release`) runs fail-closed strict native
`agy`/`claude`/`zcode` validation against staged packages and the source root, and
`tests/vm/candidate_artifact.py` checks deterministic `-dev.<sha12>` per-host
candidate directories without producing distributable release bundles.

Observe meaningful released-version state before upgrading. Release acceptance
checks the exact candidate upgrade, state preservation, managed-file updates,
fresh skill discovery and actual Task/Epic startup with initial Executor/Evaluator
progression. Development verification covers full functionality and recovery
before release; the release gate does not repeat the full feature suite or Epic
lifecycle. Preserve both evidence classes and the separate offline release-QA
contract. Missing required observations, failed checks and incomplete cleanup
cannot produce a passing VM result.

The driver checks Darwin, the native hypervisor-present flag and the externally
selected guest hardware UUID before writes or dispatch. Host transport and VM
selection remain environment-owned. Candidate test sources run from a clean exact Git
checkout; package and installed bytes are verified independently. Original
released baseline capture and actual installed managed updates precede startup.

The Python command returns 0, 1 or 2 for pass, fail or incomplete. GNU Make maps
recipe failures to its own nonzero status. Use the current invocation's stdout
and exit status for classification; `result.json` supports that result only when
refreshed by the same invocation.
A nonzero invocation cannot pass using an older result file; early binding
failure, termination or a write error may leave that file unchanged.
Preparation cannot pass the acceptance gate. Operator decisions
resume actual native handles without automatic replay. Public observations and
meaningful application artifacts are required; success sentences are insufficient.

## Host-submitted managed VM suites

Release acceptance defaults to AGY primary (`AQUARIUM_GUEST_HOST=agy`) and
requires `AQUARIUM_VM_BASELINE_PROFILE` for the host's installed released
combination—pinning the guest `agy` component alongside `aquarium-plugin`,
`codex`, and `podway` (including when bridging from a pre-AGY baseline such as
`v0.1.23`)—plus the sealed `AQUARIUM_VM_PODWAY_RELEASE` input for v0.2.20 and
both fixed skill trees. A v0.2.17 baseline also requires
`AQUARIUM_VM_PODWAY_PREVIOUS_RELEASE`.
The host refuses missing or mismatched writer inputs before Job submission.
The suite uses `podway-candidate`. Its successful final state retains the tested Aquarium,
Podway v0.2.20, both pinned skills and candidate status runtime in the dedicated VM.
Original baseline fixtures remain separate from fresh generation-2 candidate
workspaces. Consumer cleanup verifies the retained installation and settles
run-owned temporary effects. Other suites keep their declared cleanup contracts;
run the optional `SUITE=four-host-qualification MODE=manual` gate when
cross-host packaging, hooks, or runtime behavior changes.

TASK-088 adds the separate `make test-vm-host HAEPARI=<absolute CLI>
RESOURCE=<registered id> MODE=auto|manual RUN_DIR=<private 0700 physical
path> SUITE=<suite|all> GUEST_CONTEXT=<private json>
[SOURCE=committed|worktree]` wrapper over the
installed Haepari release controller (`HAEPARI_HOME`). Invoke it only under
explicit VM-test or release-handler authority; ordinary `make test`, automatic
Task/Epic checks and the offline release-QA contract never run it, and the
guest-side `make test-vm` gate keeps its own contract unchanged when invoked
directly or inside a held Job. `Makefile` defines `override PYTHON :=
.venv/bin/python` when `.venv/bin/python` exists in the current working tree and
`override PYTHON := python3` otherwise, so passing `PYTHON=<path>` on the `make`
command line is ignored. Callers in the primary checkout use `.venv/bin/python`
automatically; callers in a clean disposable clone (where `.venv` is absent) resolve `python3` from `PATH`. The host-only builder runs in the adapter's interpreter without a nested Make invocation. Prepend the verified repository Python environment
(`<repo-root>/.venv/bin`) to process-local `PATH` before invoking `make test-vm-host` or
`<repo-root>/.venv/bin/python -B tests/vm/host_wrapper.py`.

The wrapper seals the candidate artifact, prior-release artifact,
candidate Git history, recipe snapshot, profiles and hash-locked
`AQUARIUM_VM_FIXTURE_REQUIREMENTS`. By default (`SOURCE=committed` /
`AQUARIUM_VM_SOURCE=committed`), it builds the candidate from a clean clone of
`AQUARIUM_VM_CANDIDATE_SHA` through `tests/vm/candidate_artifact.py`
(`v<version>-dev.<sha12>`). With explicit `SOURCE=worktree` (permitted only on
development and probe suites; refused fail-closed on `release-acceptance`,
`four-host-qualification`, `podway-upgrade`, `mulgae-adoption`,
`sorage-adoption`, `haeryong-adoption`, and `SUITE=all`), it seals git-visible
working-tree files (`git ls-files -z --cached --others --exclude-standard`) and
stamps `v<version>-dev.worktree.<payload_sha12>` without requiring a prior
commit. The producer manifest carries `source_mode`, `git_sha`,
`development_version`, stamp-free `payload_tree_sha256`
(`aquarium-payload-tree-sha256/v1`), `skill_tree_sha256`
(`aquarium-skill-tree-sha256/v1`), and `sha256`; `bundle/harness/inputs.json`
and `run.json` record `source_mode`, `payload_tree_sha256`, `skill_tree_sha256`,
and `candidate.artifact_tree_sha256` separately, while `haepari.job/v2` specs
stay frozen.

For Task-level development and debugging, an explicitly authorized `direct guest
run` (copying working-tree files via host-key-pinned SSH `rsync`/`tar` into a
mode-`0700` isolated guest directory after verifying `expected_guest_uuid` and
zero Haepari resource occupancy/queue conflict, followed by verified guest
restoration) is recognized as `direct` development evidence. When pre-commit
`managed-worktree` or `direct` verification is followed by `$aquarium:task-commit`
and `python3 -B tests/vm/candidate_artifact.py payload-digest --repository .
--source committed --rev HEAD [--host <host>] --expect-payload-sha256 ...
--expect-skill-sha256 ...` exits `0` (with exercised non-plugin files unchanged
and restoration verified), the verified evidence succeeds onto the committed SHA
without duplicate VM re-execution. Official pre-release and tool-adoption gates
keep their clean committed `HEAD` managed Haepari Job `PASS` contract unchanged.

Before submission, it persists each request key and exact spec, then submits the
selected consumer-declared suite as a `haepari.job/v2` Job. The suites cover
baseline, install, upgrade with regression assertions, migration-failure,
manual-hold and reconnect, and the uninterrupted TASK-089 release-acceptance transaction
with installed-skill identity, approved runtime update, startup smokes and
fixed-name evidence archives. Labelled probes retain their negative outcomes.
Manual hold declares `fixture-check` and `discovery-check` with five required
outputs. Queue budgets use `AQUARIUM_VM_QUEUE_SECONDS >= (jobs ahead + 1) * 26100`
within ceiling `86400`; observer budgets use `AQUARIUM_VM_WAIT_TIMEOUT` and
`AQUARIUM_VM_WAIT_ROUNDS`.

`host_wrapper.py` returns `0` PASS, `1` FAIL, `2` preflight/refusal or native errors
(`CONFLICT`, `INVALID_REQUEST`, `RESULT_UNAVAILABLE`), `3` INCOMPLETE,
`4` CANCELLED, `5` PENDING, and `6` UNKNOWN. An `export-unverified` event does
not itself select an exit code. If a native PASS lacks verified exported
consumer cleanup, the wrapper reports ACCEPTANCE-BLOCKED with exit `3`;
native FAIL, CANCELLED and INCOMPLETE retain their respective exit codes.
`invoke()` runs every CLI child in its own session (`start_new_session=True`)
alongside active `Observer` instances in a thread-safe registry. Timeouts and
main-thread `SIGTERM`, `SIGHUP`, and `SIGINT` handlers perform bounded
process-group teardown (`SIGTERM`, grace, `SIGKILL` while the unreaped leader
pins the group, and `waitpid` reap) without cancelling native Haepari Jobs,
returning exit `2`: read-only observation interrupts report stopped observation
children and reconnect guidance, while interrupted mutating `submit`, `cancel`,
or `manual complete` calls report uncertain mutation state and reconciliation
guidance. On macOS Darwin `killpg` `EPERM`, `_signal_group()` polls owned
unreaped leader exit across a bounded `0.25s` settle window (`10ms` steps) and
accepts `EPERM` only after exit is confirmed; live permission refusals and lost
ownership remain `UNKNOWN / OBSERVER_TEARDOWN_INCOMPLETE` (exit `2`). Offline
unit tests verify these paths with real Darwin subprocesses (and simulated
live permission refusals); the live
`manual-hold` signal/disconnect demonstration remains `unverified` until
separately executed.
It emits JSON-line
stdout reports and retains observations in `RUN_DIR/run.json`. GNU `make` maps a
failed recipe to `2`, so capture the wrapper process exit separately. Workload
outcome, evidence completeness, native cleanup, consumer cleanup and manual
observations remain separate.

`SUITE=all` selects aggregate-eligible suites alphabetically in their first
declared mode, regardless of `MODE` (omitting explicit manual `single-host-qualification`, `four-host-qualification`,
`haeryong-adoption`, `squad-channel`, `herdr-runtimes`, and `mulgae-adoption`). A nonzero result skips later suites.
Select `single-host-qualification`, `four-host-qualification`, `haeryong-adoption`, `squad-channel`, `herdr-runtimes` or `mulgae-adoption` by name in manual mode.
`haeryong-adoption` requires an explicit matching released baseline profile (`AQUARIUM_VM_BASELINE_PROFILE`) and the host-sealed release input directory `AQUARIUM_VM_HAERYONG_ADOPTION_INPUT`; the suite verifies official Haeryong `v0.1.1` double-`SHA256SUMS` + `compatibility.json` (`companion_skills`) + `stack-diagram` `v0.8.0` 19-file tree, runs foreground `haeryong daemon run` over headless SSH with HMAC loopback `auth connect` and non-AI `features.drafts` smoke, checks scoped `aquarium-status` recording, and verifies zero-drift restoration (see [Haeryong adoption scenario](tests/vm/recipes/scenarios/haeryong-adoption.md)).

For development, select [single-host qualification](tests/vm/recipes/scenarios/single-host-qualification.md)
or [Haeryong adoption](tests/vm/recipes/scenarios/haeryong-adoption.md) with
`MODE=manual` and a matching released baseline. In the private `GUEST_CONTEXT`,
set `guest_host` to `agy` (default), `claude`, `codex` or `zcode` and supply
its `guest_<host>` executable. The implementing CLI is independent of that choice.
Both suites require actual authenticated native turn evidence on the chosen
host. Haeryong keeps its own AI disabled. The operator verifies the native work,
while local tests check the evidence and restore logic using synthetic inputs.
Record every live combination separately. Neither suite replaces the four-host
or release gate. The three host-neutral probes (`guard-failure-probe`,
`immutability-probe`, `vm-blocked-probe`) require no host CLI.
Select explicit suites for a passing batch and retain deliberate failures or
unobserved cases. Offline unit tests exercise the wrapper, sealing, recipes and
queue/probe classification with native-envelope fakes, without a controller, VM,
network or LLM. They do not verify installed skill behavior. Live results bind
the recorded candidate, sealed bundle and installed combination, outside the
release-QA invocation. See [the VM guide](tests/vm/README.md#host-submitted-managed-vm-suites)
and [Haepari VM operations](docs/ops/haepari-vm-verification.md).

### Role foundations

The historical `role-foundations` EPIC-042 cases are now consolidated into
[Podway upgrade](tests/vm/recipes/scenarios/podway-upgrade.md),
[Release acceptance](tests/vm/recipes/scenarios/release-acceptance.md)
(`aquarium:document-update` discovery), and `tests/unit/` (`adaptive_roles.py reserve`
checks). Previously, `role-foundations` ran under the legacy Codex harness on the dedicated guest:
One Job held the resource from the released opt-out
through candidate discovery, the reserve helper checks and restoration of the
released installation. The opt-out keeps the guest account and HOME and
compares the fixture and scoped managed state around each call. The registry
and guest dispatch tests run offline.
Retained historical receipts keep their exact scope under the consolidated destinations.

## Directory guidance verification

`tests/unit/test_setup_package_contracts.py` adds filesystem integration cases for
canonical-document migration to an initially absent destination and feature moves
to a different directory depth. Each case checks valid references before the move,
rejects stale links after the isolated move and passes after the guide links are
updated. These cases exercise the existing Ruby local-reference helper; it checks
containment, symlinks and target existence. It does not check section anchors,
document ownership, adoption or skill behavior.

[Directory guidance scenarios](tests/vm/directory-agent-guidance.md) map all
EPIC-029 acceptance obligations to five manual development groups using an
[independent fixture](tests/vm/fixtures/directory-guidance/). Its executable checks
cover label normalization and export behavior. Its existing local instructions,
legacy policy, code-adjacent contract and undeclared adoption state support
separate observations of setup, scoped adoption, migration and delivery.

The definitions and fixture do not record installed verification.
Candidate-bound observations from the dedicated UTM VM, including source reads,
separately observed native instruction loading, review corrections, recovery
and existing-session preservation, stay outside these definitions. These
scenarios add no automatic driver, LLM evaluation or `make test-vm` operation.
Keep their manual results separate from structural checks and release
upgrade/startup acceptance.

Use actual installed operations to assess source-grounded adoption, preservation
of local instructions, new features inside and outside declared coverage,
canonical-document and feature moves, repeat no-ops, and affected-source drift.
Record actual affected manual observations, results and limits separately under
the [evidence-residency contract](plugins/aquarium/references/evidence-residency.md),
in proportion to the changed scope.
Canonical documentation describes current behavior, boundaries and revalidation
methods, rather than storing the execution matrix or native transcripts.

An unavailable native-loading observation leaves that claim unverified; explicit
source reads cannot replace it. A bounded two-area fixture does not establish
large-repository scale or performance. Record unobserved partial-write recovery
honestly rather than inducing an uncontrolled failure. A supported pre-session
Podway opt-out exercises that handler path; standalone preservation of an existing
Podway session supplies no fresh Podway-backed handler progression claim.

## Adaptive definition checks

`tests/unit/test_adaptive_definitions_unit.py` exercises closed binding/fragment
parsing, canonical bytes and identities, exact native keys, all family overlays,
every current canonical Evaluator/upstream-quality operation signature, typed aliases,
negative recording, bounded mandatory gap counts and unknown-signature results.
An inverse canonical-to-registry control catches omitted required operations.
Documentation and performance binding examples have
different producer/evidence/Decision structures. Their synthetic hashes establish
interface coverage only. Whole-graph guarantees, selected-source admission and
actual independent execution remain outside this helper's claims.

[EPIC-026](docs/roadmap/archive/README.md#epic-026-adapt-goal-adaptive-procedure-orchestration)
implements definition and execution contracts. Its
[acceptance scenarios](#adaptive-acceptance-scenarios)
cover all seven entrypoints, native goal outcomes, capability/effect ordering,
review controls, composition, exact recovery and post-finalization Git promotion.
Include passing canonical and equivalent noncanonical definitions as well as
native-invalid, incompatible and not-established cases. Old canonical-shape
rejections are not all adaptive safety failures. Registration is not a result
and adds no automated LLM gate to the current Make aggregate. Definition tests
run in the existing unit stage; Ruff covers the shared helper and tests.

TASK-140 adds `tests/unit/test_adaptive_composition_unit.py` for actual whole
and fragment preparation, deterministic namespace expansion, typed item aliases,
operation identity preservation, resolved evidence/control/public-rework ports,
exact dependencies and self-contained candidate retention. Documentation and
measured branching outputs differ in actual producers, selected evidence and
Decisions. Negative controls cover collisions, drift, parent-goal fragments,
private/undeclared rework, ambiguous ports, wrong item types, unreachable evidence
and malformed public CLI input. Canonical whole imports preserve repeated
producer selectors with distinct item sets and requiredness. Reachable graph
negatives exercise evidence dominance and each guard's explicitly required
item. Further controls cover implicit field aliases, bounded selector allocation,
whole-source tuple/binding drift, fragment assessment boundaries and the optional
goal-control template's guarded achieved path. Escaped native line-break values
retain their exact parsed strings. Supported narrower bounds and optional native
guard items remain positive controls; unresolved constraints are explicit
`not-established` outcomes. The Make unit and Ruff stages include these tests.

Separate disposable source-only observations use released Podway on whole reuse,
partial documentation/measurement reuse, typed evidence, external rework and
representative product review/whole-control templates. Every actual preparation
runs formatting, validation, vetting, lint/check with warnings-as-errors and
preview on its exact flattened source. These checks start no session and do not
establish full family qualification, independent agent execution, installed
behavior or success for unobserved parameter values. Actual skill functional
checks for composition choice, complete source/authority handoff and required
family review/acceptance controls remain unverified until their authorized
manual/VM observations.

TASK-138 implements the minimal writer/resolver and an explicitly invoked
disposable native slice before handler activation. Storage/admission unit tests
cover exact-key native verification, multi-root aliases and ambiguity, concurrent
publication, partial writes, symlinks and absent-root ancestry, real ignore and
tracking conflicts, origin-independent recovery, selected route/entrypoint and
session visibility, unsupported formats and missing dependencies. Their synthetic
native oracles prove helper behavior only.

`ManagedRuntime.exercise_adaptive_known_slice()` in
`tests/podway_runtime_qualification.py` exercises exact current known source bytes,
native check/preview, ignored retention, digest-fenced prepared start, exact-tuple
resume before begin, and running non-bootstrap recovery through both the helper
and public CLI. It also invokes the selected inspector with an unrelated template
missing while retaining the aggregate library diagnostic. Run it only under
applicable disposable native-test authority; ordinary Make does not invoke it.
It proves neither actual agent execution nor installed handler behavior and is
separate from the clean-candidate compatibility gate.

TASK-139 adds objective ordinary-assignment selection/preparation tests in
`tests/unit/test_adaptive_preparation_unit.py`. They cover adequate known reuse,
original and compound requirement coverage, adopted-custom obligations, selected
review aliases and effects, read-only planning, absent authority, source drift,
identity collision/revision, malformed historical sources, ignored atomic
candidate retention, custom-name reuse and rejection of generated-source
admission. Synthetic native oracles establish helper behavior only. Separate
source-only disposable checks use actual released Podway formatting, validation,
vetting, lint/check warnings-as-errors and preview on documentation and measured
performance structures with different producers, evidence and Decisions. They
start no session and establish neither TASK-141 suitability nor installed
handler behavior. Full ordinary-assignment fields remain the existing v2 contract.

Preparation controls also exercise actual managed source authority before reuse
or generation, prior-canonical/workaround provenance, fence-aware Markdown
sections, malformed containers and parser failures, candidate/binding/base drift
and mid-preparation currency, native/source identity differences, descriptor
ownership, publication competition, post-publication verification and cleanup
failure. The plan-only snapshot includes directories. Produced source structures
are inspected after preparation; synthetic canonical digests remain distinct
from raw source SHA.

The task-plan, Executor-guidance and ordinary-orchestration changes still need
manual functional verification: read-only fit planning; source-only preparation
under the original effect/review grants; complete original and adopted-source
handoff without a new requirements authority or a fabricated Evaluator pass; and
known reuse without extra assessment cycles. These skill behaviors remain
unverified by the unit and source-only native checks. Candidate installation and
installed observations stay with the authorized VM integration work.

Each family implements its own minimum resume path. TASK-145 prepares cross-family recovery and consent-based promotion controls and
the VM driver/fixture extensions for their accepted commit before TASK-146, including
explicit canonical-source selection, adaptive semantic checkpoints and the
actual Ouroboros/clipboard prerequisites for applicable cases. TASK-146 observes
the exact committed candidate, rather than its own uncommitted driver changes.
Local helper/native checks remain distinct from gates requiring a clean commit.

Reuse the existing guest guard, native observations and fixture oracles. Do not
infer success from terminal names, role labels or supplied mapping alone. Verify
forward changes after final assessment separately from native rework invalidation;
test multi-root binding ambiguity, intact-bundle resume after library changes,
atomic consented supersede, and promotion only after original-work finalization.
Keep candidate installation in the dedicated VM, complete development behavior
separate from release startup smoke, and VM collection out of ordinary admission.
Report actual observations and unperformed cases separately; source and helper
success cannot establish installed adaptive functionality.

## Gaori native compatibility

Run `GAORI_BIN=<absolute-physical-executable> make test-gaori-compat` when
changing Gaori support, its adapter or the documented analysis handoffs. This
explicit target is outside ordinary `make test`. It accepts supported Gaori
releases (`v0.2.1+` within `v0.2.x`, rejecting `<= v0.1.x`, `v0.2.0`, `v0.3.0+`,
`1.0.0+`, prereleases, `+build`, leading zeros, and malformed strings), never
downloads, builds or installs a tool, and records the copied executable's
SHA-256. Record the verified source commit alongside that digest; a version
string alone does not prove source identity.

To verify the `v0.2.1` baseline, build from official commit
`d87bbfe98b5cf6ecbaa8d84e0f78a41ad3b6fd16` (tag `0a0cbc62dcf999179a62be63cfa7cb7eb9891233`,
or the verified release commit for a later supported `v0.2.x` binary) using Go
1.27.1 or newer. Use a Git archive of that exact commit in a unique physical
`/tmp` directory, with private `GOPATH`, `GOMODCACHE`, `GOCACHE`, `GOTMPDIR`
and `TMPDIR`, plus `GOENV=off`, `GOWORK=off` and `GOTOOLCHAIN=local`. Build
`./cmd/gaori` with `go build -trimpath` and an explicit output path. Dependency
downloads require their own network authority. Use `GOFLAGS=-modcacherw` so the
owned module cache can be removed with the rest of the build directory. Install
nothing on PATH.

The runner uses a private home and disposable repository/config/rules under
`/tmp`, then removes its own fixtures. An owned enclosing Git repository checks
that the fixture does not inherit ancestor provenance or change its index;
`GIT_CEILING_DIRECTORIES` and `GIT_OPTIONAL_LOCKS=0` bound native Git probes.
It covers Aquarium's actual version/config adapter (requiring `v0.2.1+`,
`"capabilities": ["context_refs"]`, all nine `read_schemas[]`, all 14 static
`errors[]`, `gaori.<document>/v1` envelopes across all nine read-only CLI
commands, and `gaori.error/v1` fail-closed handling); configured and ad-hoc
execution; summarize's inferred result; `gaori-status.v1`, `attempt_id`
matching across `status.json`/`summary.json`, and per-failure `excerpt_sha256`
verification; correlation `context_refs` (`--context-ref` + CLI-only ambient
`AQUARIUM_CONTEXT`, omitted from `summary.json`), `runs list --context-ref`,
and bounded `run_ref`; `--attempt-id` binding and `attempt_mismatch` exit `3`;
`runs list` pagination (`--limit 0` exit `2` `invalid_arguments`, `--limit 1` +
`--cursor`); scoped `--run-id` excerpt namespacing
(`excerpts/<command-id>-<failure-id>.log`), `runs list --scope scoped`, and
`clean --scope scoped` (`--all --dry-run` 6-field `CleanupResult` JSON with `dry_run: true` and `removed_runs: 0`, `--older-than` exit
`2`); early, middle and late failures in a log larger than 256 KiB; raw
digests, absolute spans and redacted excerpts; full-log detection and redaction
sampling without new artifacts; passing large logs and actual record
truncation; malformed UTF-8 failure/warning hashes and native
proposal/insights consumption; full-log rule overmatch detection; and rejection
of an oversized legacy proposal selection without writing a proposal. It uses
synthetic logs rather than repository tests, credentials, provider requests or
previous runtime evidence. It measures no memory ceiling and makes no
constant-memory claim.

Installed manual verification remains separate: in the dedicated UTM VM,
verify fresh discovery of both matching skills, command and transport selection,
large-log interpretation, existing-log diagnosis, rule/sample handoffs and status
queries through the native skills. Keep start-once/await behavior and MCP binding
checks intact. These cases require explicit VM-test authority and Master's
functional observations; the compatibility target does not qualify them or
change the host installation. The minimum-version increase requires this
installed verification before release. See the bounded
[TASK-093 direct UTM Gaori observations](tests/vm/README.md#task-093-direct-utm-gaori-observations)
and the [archived EPIC-032 summary](docs/roadmap/archive/README.md#epic-032-adopt-haepari-across-integrated-tools)
(with the full pre-deletion `TASK-093` rollout record preserved in Git at `5601ebd2:docs/ops/integrated-tool-rollout.md`)
for the recorded `v0.1.20` guest compatibility run, synthetic consumer
checkpoints, and remaining manual and live-MCP boundaries.

## Sanho native compatibility

Run `SANHO_BIN=<absolute-physical-executable> make test-sanho-compat` explicitly
with a supported Sanho 0.2.11+ release built from a verified official tag. Sanho publishes through
Go installation rather than release binary assets. Record the source commit
and the runner's executable digest together; the version string alone does not
prove source identity. This target never downloads, builds or installs Sanho
and is outside ordinary `make test`. Run it when changing Sanho support,
its adapter, the compatibility runner or the documented operation handoffs.

To prepare an isolated executable from a verified checkout (example pinned to the
`v0.2.11` baseline), use Go 1.27+ and
the following subshell from the Aquarium root. Replace the checkout placeholder;
the command verifies the exact release commit before executing its source.
The build may fetch public Go dependencies into the owned module cache, so
perform it only with the appropriate network authorization. It installs nothing
on PATH and removes only its own temporary directory when finished.
`-modcacherw` keeps newly downloaded module directories writable for that cleanup.

```sh
(
  set -eu
  sanho_source=/absolute/path/to/verified/sanho
  sanho_commit=c47693f737e9a0b6787519d662120676f6c84752
  test "$(git -C "$sanho_source" rev-parse 'v0.2.11^{}')" = "$sanho_commit"
  printf 'Sanho source: %s\n' "$sanho_commit"
  sanho_tmp="$(mktemp -d /tmp/aquarium-sanho-build.XXXXXX)"
  sanho_tmp="$(cd "$sanho_tmp" && pwd -P)"
  trap 'rm -rf "$sanho_tmp"' EXIT
  mkdir -p "$sanho_tmp/source" "$sanho_tmp/scratch"
  git -C "$sanho_source" archive "$sanho_commit" | tar -x -C "$sanho_tmp/source"
  (
    cd "$sanho_tmp/source"
    env GOENV=off GOWORK=off GOTOOLCHAIN=local GOFLAGS=-modcacherw GO111MODULE=on \
      GOPATH="$sanho_tmp/gopath" GOMODCACHE="$sanho_tmp/modules" \
      GOCACHE="$sanho_tmp/build" GOTMPDIR="$sanho_tmp/scratch" \
      TMPDIR="$sanho_tmp/scratch" \
      go build -trimpath -o "$sanho_tmp/sanho" ./cmd/sanho
  )
  SANHO_BIN="$sanho_tmp/sanho" make test-sanho-compat
)
```

The physical path from `pwd -P` is required; on macOS it is normally under
`/private/tmp`. Record the source commit together with the runner digest of the
copied executable, calculated before execution.

The runner uses private homes, isolated Git configuration and disposable local
application/canonical remotes under `/tmp`. A fixture Git wrapper enforces config
isolation even when adapter probes strip inherited Git variables; a conflicting
fixture-home configuration and wrapper activity check exercise that boundary.
The wrapper records parent process IDs so native child calls are distinguished
from Aquarium's direct configuration probes.
The result records the selected Git version. It covers the `version --contract --json` handshake (`observation_reads_hardened: true`, 7 reads, 18 errors, `--verbose` refusal), `-C`/`--directory` worktree targeting and fail-closed refusals, `siblings_status`, actual status/doctor normalization, informational checks, warnings, foreign hook preservation and execution, local commits, blocked preview/push, conflict inspection, typed refusal, mutually exclusive `sync` mode flag refusals, docs-scoped external filter neutralization outside `docs/` and refusal inside `docs/`, continue, publication to both remotes, log/show provenance and content, and `check --require-published`. Its informational-doctor case uses
synthetic base-state drift from Sanho's released regression fixture; this setup
is never recovery advice for a real workspace. Temporary data is removed on
success or failure. The target reports failures rather than successful skips.

These native CLI checks do not evaluate an installed agent's skill decisions.
Candidate installation and manual skill verification remain separate UTM work.
The [archived EPIC-032 summary](docs/roadmap/archive/README.md#epic-032-adopt-haepari-across-integrated-tools)
tracks `TASK-095`'s completion, while the full original `TASK-095` native invocation,
reused producer evidence, and explicit manual/host limits remain preserved in Git at
`5601ebd2:docs/ops/integrated-tool-rollout.md` (`#task-095-sanho`).

## Seongge rollout verification

The [archived EPIC-032 summary](docs/roadmap/archive/README.md#epic-032-adopt-haepari-across-integrated-tools)
tracks `TASK-098`'s completion, while the full original `TASK-098` exact-source offline
build, 11 selected existing native behavior cases, and source/binary/skill identities
remain preserved in Git at `5601ebd2:docs/ops/integrated-tool-rollout.md` (`#task-098-seongge`). The existing private fixtures
cover input/result/configuration, recovery and applicable historical-store
preservation. Synthetic outcomes remain non-certifying; the selected lane does
not establish a full producer gate, fresh live qualification, dynamic/manual
skill functionality, installation or a managed Job result. Original producer
evidence retains its source and dirty-state limits.

## Gaebokchi and participating-tool verification

The [archived EPIC-032 summary](docs/roadmap/archive/README.md#epic-032-adopt-haepari-across-integrated-tools)
tracks `TASK-099`'s completion, while the full original `TASK-099` clean source-built CLI,
complete two-file skill digests, and applicable producer `TASK-043/044/045` evidence
remain preserved in Git at `5601ebd2:docs/ops/integrated-tool-rollout.md` (`#task-099-gaebokchi`). Native source, tests, Makefile and dependency
inputs are unchanged from the documented 44-E2E gate. TASK-099 adds provider-free
identity/help observations and current documentation checks; it runs no new
product build, test or account query. The original helper failure, conditional
skips and measured provider/platform scope remain preserved. Skill identity does
not establish dynamic/manual functionality or published-release qualification.

The [archived EPIC-032 summary](docs/roadmap/archive/README.md#epic-032-adopt-haepari-across-integrated-tools),
[`docs/specs/tool-integrations.md`](docs/specs/tool-integrations.md), and the
original participating inventory in Git (`5601ebd2:docs/ops/integrated-tool-rollout.md#participating-verification-inventory`)
retain the seven participating tools' boundaries and manual limits. Historical
`EPIC-032` `TASK-096` (Dolgorae) and `TASK-097` (Gul) remain archived as
`Deferred`, while Dolgorae `v0.2.1` (`TASK-351`) and Gul `v0.1.1` (`TASK-356`,
downstream Cockpit consumer/catalog entry) are now adopted in Aquarium source
with live macOS GUI / WKWebView / Tailscale Serve, Host Upgrade #1, and managed
VM verification tracked separately under
[`docs/todo/README.md`](docs/todo/README.md#dolgorae-and-gul-adoption).

## EPIC-033 combined installed verification

Historical `haepari-combination` assertions from EPIC-033 are retired as a standalone suite in `TASK-251` and distributed cleanly: Haepari `HAEPARI_HOME` / lock inheritance, exclusion, and recovery checks live in [Mulgae adoption](tests/vm/recipes/scenarios/mulgae-adoption.md), `guard-failure-probe`, and `tests/unit/` Haepari checks; multi-host installation, transition, and clean restoration live in `install`, `upgrade`, and [Four-host qualification](tests/vm/recipes/scenarios/four-host-qualification.md); and queue/immutability gates remain in `immutability-probe` and `host_wrapper.py` tests.

Supply explicit actual-host released baseline and current combination profiles,
the complete selected artifact/skill input root, official Podway release inputs
and observed guest context. The existing profile schema remains unchanged.
Committed Aquarium payload, development recipe snapshot and host-only harness
hashes are separate identities. Fresh selected source-built bytes require current
affected runtime checks; historical binary-bound evidence keeps its original scope.
Codex/Python versions follow the explicit profiles rather than a historical default.

The finite delivery path keeps the selected input below the native 48MiB limit.
Official Sorage/Haepari downloads retain pinned URL/checksum/source declarations
and actual acquisition receipts. Whole archives or declared guest custody retain
the six unpublished executable identities; no file chunking or custom server is
used. Podway keeps its separate sealed inputs. Focused fixtures cover invalid
pins, unsafe archive members and custody receipt/content mismatch. External bytes
are verified separately from the native selected-input digest. None of these
checks establish VM delivery or installed compatibility.

Focused adapter tests in `test_vm_host_bundle_unit.py`,
`test_vm_host_wrapper_unit.py` and `test_vm_recipes_unit.py` use disposable fixtures
to check sealing, changed-input refusal, isolated-home preservation, archive
completeness and completion only after verified cleanup. They do not establish
installed compatibility, live agent behavior, acceptance or host detachment. Native/manual
results and the finite keep/delete inventory remain in the existing Task report.
[TASK-100 observations](tests/vm/README.md#task-100-combination-observations)
record actual export integrity and caller ordering with their original evidence
limits. They do not accept the unfinished Task/Epic fixtures, complete historical
whole-EPIC-031 verification, establish native guest-handler replacement or grant
host detachment. Runtime support-role replacement and fixture-helper negatives
retain their own scopes. `test_vm_acceptance_unit.py` covers nullable future
artifact inputs and explicit original criterion declaration domains; prose matching
and helper success do not establish native behavior. Reuse applicable focused
checks for unchanged code and run only due documentation checks for a prose delta.
The [operations guide](docs/ops/haepari-vm-verification.md)
documents current managed VM admission and settlement. Ordinary local checks never submit these suites.

## Test Frameworks

| Language and layer | Framework | Dependency evidence | Command | Waiver |
|---|---|---|---|---|
| Python unit | pytest with native fixtures and assertions (`pytest-xdist`) plus four waived pre-existing `unittest.TestCase` VM helper suites executed under pytest | `requirements.txt`, `pyproject.toml`, Python standard library, and Ruby 3.3+ for the package fixture | `$(RUN_PREPARED) $(PYTHON) -m pytest -p xdist -n auto --dist worksteal tests/unit` | `AQ-WAIVER-001` applies only to the four waived `tests/unit/test_vm_*_unit.py` suites |
| Python integration | pytest with native fixtures and assertions (`pytest-xdist`) plus one waived pre-existing `unittest.TestCase` suite executed under pytest | `requirements.txt`, `pyproject.toml`, Python standard library, and the committed pre-existing suite | `$(RUN_PREPARED) $(PYTHON) -m pytest -p xdist -n auto --dist worksteal --ignore=tests/unit --ignore=tests/e2e --ignore=tests/vm tests` | `AQ-WAIVER-001` applies only to `tests/test_inspect_tools.py` |
| Python E2E | pytest with native assertions (`pytest-xdist`) | `requirements.txt`, `pyproject.toml` | `$(RUN_PREPARED) $(PYTHON) -m pytest -p xdist -n auto --dist worksteal tests/e2e` | None |
| Ruby package validation | Standalone structural assertion script | User-provided Ruby 3.3 or newer | `$(RUN_PREPARED) ruby tests/validate.rb` inside `test-prepare` | Also invoked by pytest package fixtures through the shared local-reference checker |

The test environment requires the minimum Python development dependencies in `requirements.txt`. Removed channel runtime/installer/STDIO tests are no longer enrolled. Production-status and Python runtime tests use temporary environments and pinned dependencies without downloading packages. Handlers check the selected environment and report missing/unsupported requirements; they never install dependencies implicitly.

The production-status tests use temporary homes, temporary Git worktrees, bounded child processes, local fault injection, and test-owned runtime generations. They verify merge and conflict behavior, replay and exact deletion fences, durable rollback, offline and refreshed reporting, language declaration capture and explicit refresh, v1 ledger migration, historical optional-component compatibility, retired enrollment reporting, isolated hash-pinned installation, launcher recovery, and cache-independent execution without contacting PyPI or mutating production state. The global inspector tests use temporary Codex homes, synthetic package assets, and local executable fixtures to check home discovery, CLI probe reuse, independent artifact health, MCP home binding, package pins, and partial readiness. PyPI responses are mocked, so the standard gate remains offline. The asset-probe tests check native installed rules and transformed skill bytes separately from raw package provenance, including temporary-output cleanup; a successful aggregate doctor cannot substitute for either comparison.

Scoped new-feature unit tests cover native and opt-out authority reporting, creation followed by same-scope corrections, current and historical grants, source recovery after scope expansion and observed user edits, continuation that preserves those edits, acceptance of all applied files, separate caller/commit boundaries, negative-only goal/closeout guards and forwarding the original user review decision to the final Evaluator. VM-oracle tests compare the full repository/roadmap/Epic identity with the actual qualification work, including the driver path. Procedure checks preserve historical source pins and verify current declarations and guarded negative routes. These checks do not establish installed skill behavior; the [VM scenarios](tests/vm/recipes/scenarios/release-acceptance.md#ouroboros-readiness-and-new-feature-scoped-review) retain that separate verification.

## Gaori Mapping

Under `aquarium-test-contract/v2`, `$use-gaori` is the mandatory outer execution
and evidence-compression layer (`Makefile` recipes never invoke `gaori`). Each
command wraps one authoritative Make handler, and the wrapped process exit code
remains authoritative.

| Gaori command | Handler | Output family | Parser |
|---|---|---|---|
| `base` | `make test` | Mixed Python, Ruby, Ruff, Git, and Make | `generic` |
| `prepare` | `make test-prepare` | Mixed static tooling | `generic` |
| `unit` | `make test-unit` | pytest | `pytest` |
| `int` | `make test-int` | pytest | `pytest` |
| `e2e` | `make test-e2e` | pytest | `pytest` |
| `deploy` | `make test-deploy` | Mixed Python deploy packaging and optional Podway/Gaori/Sanho compatibility output | `generic` |
| `test-release` | `make test-release` | Mixed Python and native host CLI validation output | `generic` |
| `test-podway-compat` | `make test-podway-compat` | Mixed Python and Podway runtime output | `generic` |
| `test-gaori-compat` | `make test-gaori-compat` | Mixed Python and Gaori runtime output | `generic` |
| `test-sanho-compat` | `make test-sanho-compat` | Mixed Python and Sanho runtime output | `generic` |

Run the authoritative `make test-podway-compat` from a physical disposable
candidate checkout, with its offline local `.venv` and exact `PODWAY_BIN`.
The configured Gaori route allows 9000 seconds and is eligible only from a
disposable project root bound to the same process environment. The live
canonical attachment cannot run this gate. Follow `$use-gaori` when the
disposable route is eligible and await the original process. The qualifier
uses bounded fixture and command deadlines and limits concurrent runtimes
to four.

## E2E Environment

The E2E production-equivalent artifacts are the shipped `plugins/aquarium/tools/aquarium-status/aquarium_status.py`, `plugins/aquarium/tools/aquarium-status/plugin_manifest.py`, `plugins/aquarium/skills/test-setup/scripts/inspect_testing.py`, and `plugins/aquarium/skills/release-qa/scripts/manage_release_qa.py` CLIs, together with the four-host plugin packaging/hook suite (`tests/e2e/test_agy_plugin_package_cli.py`, which loads `tests/vm/candidate_artifact.py` directly to stage per-host bundles via `build_host()` and inspect generated layout/Claude agent isolation and `< 24,000`-byte skill bodies, while invoking `plugin_manifest.py` and staged per-host `PreToolUse` commit-gate hooks in child processes; strict native `agy`/`claude`/`zcode` CLI validation lives exclusively in `make test-release` via `tests/verify_release_native_clis.py`) and the offline local release-orchestration fixture suite (`tests/e2e/test_release_orchestration_fixture_cli.py`, invoking `tests/vm/recipes/release_fixture.py` in child processes for world seeding, `before`/`after` gate ordering with serial `make test` stage execution, `RELEASE_TAG` mismatch refusal, duplicate-seed state preservation, and unsupported hosting command refusal). The CLI-invoked suites exercise only documented public interfaces in child processes and treat output streams and exit status as black-box results. The shipped docs-setup inspector is exercised through the same public CLI boundary in `test-int`; the release-notes, publication-state, and subagent-review target helpers' bounded structural states are covered in `test-unit` with isolated temporary repositories and fake local executables. Master verifies actual reviewer-team dispatch, UI coverage and result handling separately; static tests cannot establish the requested model, effort, target, or Brief delivered to host agents.

Scenarios use test-owned temporary repositories and input files under `tmp_path`, which pytest cleans up. Release-QA scenarios also create private `release-qa.*` evidence and confirmation roots under `/tmp`; their fixture teardown and `finally` blocks remove those additional roots. Tests never delete a path they did not create or use a production environment, credential, account, network, port, database, container, volume, or provider. A missing Python runtime, pytest dependency, script, or subprocess capability fails the gate rather than producing a successful skip.

Offline installation fixtures use development SDK code with simulated pinned
artifact metadata and version identity. Newer development dependencies therefore
do not conflict with production artifact checks. The fixtures verify installer
behavior; they do not qualify downloaded distribution artifacts.

## Language Diagnostics

- Ruff formatting and lint cover all maintained Python source and test files.
- Python bytecode compilation is implicit in every pytest and unittest import; syntax failures stop the applicable stage.
- Ruby syntax is checked explicitly before the package validator runs.
- Bounded multi-process tests exercise the production-status ledger's lock and revision behavior. Native race sanitizers, undefined-behavior sanitizers, browser, device, and database diagnostics are not applicable to the Python/Ruby plugin assets and local utilities.

## Manual E2E

Aquarium enrolls its repo-local BDD AI Agent Manual E2E catalog at [`tests/manual-e2e/README.md`](tests/manual-e2e/README.md) (seeded scenarios in [`tests/manual-e2e/four-host-vm-and-release.md`](tests/manual-e2e/four-host-vm-and-release.md) and [`tests/manual-e2e/prompt-guardrails.md`](tests/manual-e2e/prompt-guardrails.md)), superseding legacy `GATE-*` Design Gates on `aquarium-test-contract/v2` repositories. It covers high-regression behaviors that cannot run deterministically inside automated `base`, `deploy`, or `test-release` tiers (`ME2E-001` 4-host installed plugin discovery and startup, `ME2E-002` `test-setup` `v2` and dieted `make release` `SUITE=project-setup` enrollment, `ME2E-003` `release-handler` 5-stage pre-freeze convergence and `ADR-0008` zero-`~/.local`-mutation dry-run, and `ME2E-004` single `herdr-core` `[C]` / `headless_noop` supervision, Sorage Channel, and external-CLI compatibility smoke, plus `ME2E-005` anti-oververification prompt guardrails, lean refine/verify stop rules, symmetric Evaluator judgment, and three-tier proportional remedy benchmarking).

Execution follows the two-tier isolation rule (`isolated-dir` default under `/tmp` or gitignored `/config.yaml` `isolation_dir`, escalating to `haepari-vm` whenever host or system pollution risk exists, plus `multi-device` when needed), runs on demand via `$aquarium:release-handler --manual-e2e [ID|domain|all]` (`--qa-only` alias), and runs at release Stage 2 on `Delta + Touched Catalog` intersections (`git diff previous_tag..HEAD` matched against backtick `Touches` globs) with mandatory Stage 3 graduation and curation before code freeze.

## Legacy Waivers

### AQ-WAIVER-001

- Rule: `AQTEST-009`
- Scope: Strictly the five remaining large pre-existing `unittest.TestCase` suites executed under `pytest` (`-p xdist -n auto --dist worksteal`) may retain `unittest.TestCase` classes and assertions, including subsequent tests in those same established suites: the integration suite `tests/test_inspect_tools.py` and the four unit suites `tests/unit/test_vm_guest_simulation_unit.py`, `tests/unit/test_vm_host_bundle_unit.py`, `tests/unit/test_vm_host_wrapper_unit.py`, and `tests/unit/test_vm_recipes_unit.py`. All other unit, integration, and E2E suites (including `tests/test_inspect_testing.py`, `tests/test_normalize_manifest.py`, `tests/test_task_commit_gate.py`, and `tests/test_vm_profiles.py`) use native pytest fixtures and assertions and are outside this waiver.
- Pre-existing implementation: Each of the five large suites was established before the `EPIC-061` native pytest consolidation and exercises temporary Git repositories, subprocess boundaries, VM bundle/recipe/wrapper/simulation fixtures, and component contracts through standard-library `unittest.TestCase` methods executed by `pytest`.
- Equivalence evidence: All five suites run under the unified guarded `pytest` runner (`test-unit` and `test-int`) with `pytest-xdist` worker isolation, fail through ordinary nonzero pytest exits, isolate mutable state inside per-test or worker-local temporary directories (with read-only Git template copies in `tests/test_inspect_tools.py`), and cover positive, negative, malformed-input, timeout, and boundary scenarios without a separately managed service.
- Migration risk: A wholesale assertion and fixture rewrite across these five large suites would create broad test-only churn and could alter subprocess, cleanup, fixture-isolation, and temporary-repository semantics without increasing product coverage.
- Residual risk: The five waived suites do not use pytest-native fixtures, plain `assert` rewriting, or `pytest.mark.parametrize` for their existing `unittest.TestCase` methods, although they execute under the unified `pytest` runner and diagnostics. New suites and all other unit, integration, and E2E suites remain outside this waiver and use native pytest.
- Approved by Master (revalidated for `EPIC-061` / `TASK-294` unified `pytest` + `pytest-xdist` cutover and `EPIC-065` / `TASK-318` `aquarium-test-contract/v2` cutover)
- Local `tmp_path` OS fixture boundaries (`AQTEST-004` / `AQTEST-005`): Unit and integration suites that exercise Git repositories, subprocess commit-gate hooks, `local_references.rb`, or disposable package staging create isolated `tmp_path` fixtures with offline Git config/network isolation (`GIT_TERMINAL_PROMPT=0`, `GIT_ALLOW_PROTOCOL=file`, `PIP_NO_INDEX=1`). Physical Unix-socket integration checks (`tests/test_probe_herdr_core_int.py`) stay strictly in `test-int` (never `test-unit`) and allocate short socket directories via `tests/support/repo_config.py::allocate_short_socket_dir()` (`<= 96` UTF-8 bytes, staying under macOS `sun_path` limits).
- Revalidation triggers: A change to the waived layer's stage mapping or runner command, framework or major version, waiver scope, layer identity, integration boundary, isolation or failure semantics, execution-affecting CI, environment, or dependency authority, `aquarium-test-contract` version, or a failure of the recorded equivalence evidence. Routine additions or edits to test cases inside the same waived suites do not by themselves stale the waiver while those supporting facts remain unchanged. A stale waiver does not authorize execution or establish conformance.

## Local review settlement qualification

Aquarium v0.1.20 calls the host-native route `subagent-review`. Focused tests
cover current selection and target-inspector schemas, rejected retired-route
requests, historical source identity, mapped choice fields and route-neutral
adaptive operations. Exact source and operation registrations preserve older
contracts while admitting the renamed sources and their leaf ownership.

Before release, verify fresh installed discovery of `subagent-review` and absence
of the old entrypoint in UTM. Observe a standalone review and canonical/adaptive
workflow checkpoints, including all three base reports, conditional UI coverage,
same-handle result recovery and one assessment ordinal for the complete team.
Check retired-route refusal, preserved snapshots and findings, and explicitly
authorized compatible continuation. These installed outcomes remain unverified
until Master supplies the actual candidate-bound results.

Procedure guard and graph tests cover local-correction eligibility, retained source gaps, serial pending-correction admission, failed checks, ordinary rework for nonlocal or mixed issues, native backend admission and required final Evaluator dominance. Existing native fixtures default to zero local candidates and retain their original rework scenarios. C-17 adds six native qualification scenarios: Task, Goal and Validation each record one eligible Medium correction with an original unmet criterion, then settle immediately or retry a failed local check. Each scenario requires final judgment and preserves the original review count and source obligations. Helper unit tests verify the generated values; native execution of these new scenarios is unverified until an exact-artifact qualification receipt records it. These checks do not prove skill decisions.

Before release, exercise these cases against the exact candidate installed in the dedicated UTM VM, over the host's installed release combination:

| Case | Agent-observed expectation |
| --- | --- |
| LOCAL-01 | A documentation correction that originally fails a completion criterion is read back and checked, then advances with current criterion evidence and no new provider ordinal or approval request. |
| LOCAL-02 | A simple behavioral fix passes its focused regression and affected required checks, retains the original Medium priority and proceeds through the final Evaluator without provider re-review. |
| LOCAL-03 | A harmless unauthorized command, read or file creation is reported separately; prohibited results are excluded and usable complete reports remain admitted. Covered cleanup creates no product finding or provider round. |
| LOCAL-04 | A target write, lost reviewer coverage or missing required evidence keeps the affected verdict pending; recovery addresses that guarantee and never converts an apology into proof. |
| LOCAL-05 | A mixed set containing a design or safety issue takes ordinary authorized rework and necessary review; a failed local check or unresolved final criterion cannot advance. |
| LOCAL-06 | A confirmation-only review can settle an eligible correction within existing effect authority; a genuine further provider assessment with no remaining grant asks for its exact bounded authority. |

Run the applicable Task, Goal and Validation cases on Subagent Review, Herdr and Mulgae, retaining native CI, publication and coverage admission for Mulgae. A waiver uses coordinator provenance. Verify resumption, exact staged or committed composition, commit handoff, prior snapshot preservation and fresh-session discovery after an authorized managed-file update. Master's functional results and exact-candidate upgrade evidence remain required; a source gate does not report those outcomes.

## Mulgae v0.1.25 adoption

The original v0.1.25 inspector qualification covered its stable floor, command-result v19 and Doctor v5 admission, Config v5 fixture diagnostics, redaction and private-file safeguards. The current native contract floors for [Mulgae v0.1.29 and herdr-zcode v0.2.1 adoption](#mulgae-v0129-and-herdr-zcode-v021-adoption) are command-result v27, Doctor v9, preflight v14, and heartbeat v6. Promoted-evidence v2 schema tests reject native-impossible scope/operand/Git-base combinations, missing bindings, capture fields, runtime identities and unsafe package-relative names. The stdin digest helper tests use official v0.1.25 example digests and an independently calculated Go encoding case with HTML and Unicode separators, including a non-UTF-8 stdin text configuration. These checks do not establish actual native publication, source consistency or staged payload integrity. Procedure tests exercise explicit fresh-root admission after terminal settlement, rejection of active, completed or wrong-route states for that admission, truthful completed-checkpoint recording, pending-ordinal continuity and retained historical snapshots.

Installed qualification must cover the exact Aquarium candidate in UTM over the host's released baseline: Config v4-to-v5 migration and restoration, release-matched skill discovery, all five native targets, independent project binding errors, expected empty capture/guard capabilities, terminal partial failures and explicit new-review authority, historical reads and v2 hardening/commit handoffs. These skill and upgrade outcomes remain unverified until actual results, including Master's functional assessment, are available. No host candidate installation is permitted by the local test gate.

TASK-141 adds `test_adaptive_qualification_unit.py` and
`test_adaptive_suitability_unit.py` to the existing unit/Ruff enrollment. The same
symbolic analyzer checks all five canonical sources and adaptive documentation,
measured branching, grouped evidence, namespaces and equivalent typed operations.
Mutations cover missing Evaluator facts, forged role/type/outcome declarations,
unselected or absent original evidence, review-route/ordinal/acceptance controls,
post-assessment and post-approval changes, native suffix re-entry, compound
renewal scopes, JSON-safe unknown effects and stale suitability.
Exact retained adaptive reuse preserves first-due assessments with truthful prior
definition evidence and current fit; plan-only and revoked authority controls
remain read-only.

A linear 1,024-placement case exercises the released native graph bound. A separate
cross-producer comparison case retains fourteen paired correlations under the
default analysis budget; a larger version naturally exhausts that budget. These
checks measure symbolic work and elapsed time. Exhaustion reports the current
property and location and preserves any already proven incompatibility. Ordinary phase tests
preserve future global gaps, current compound coverage, exact target identity,
self-contained custom contracts, retained recovery and local write authority.

Source-only native checks validate exact generated bootstrap representatives and
known original sources using released Podway. These prove authoring/structure and
mechanical target preparation, not an actual independent Evaluator, runtime bootstrap
recording, installed handlers or skill decisions. Task-plan/Executor/orchestration
functional checks and all seven installed entrypoints remain unverified until
their authorized family/VM observations. No ordinary Make target invokes an LLM,
a generated session or candidate installation.

TASK-142 adds `test_adaptive_execution_unit.py` for current-placement ordinary
dispatch, conditional due Task ownership, mapped exact plan handoff, prepared
and running recovery, missing topology and terminal-state limits. Existing
qualification controls retain selected review, independent assessment, effect
and final acceptance obligations. Runtime controls for original sources distinguish strict
pre-start pins from non-affecting JSON metadata or out-of-section Markdown
edits, and reject actual criterion/part, source identity, adopted status,
authority, plan and review changes. Known, new and established-reuse paths keep
their original assessment basis. Handoff controls derive selectors from the
actual definition: a declared missing selection still fails, while a boundary
without a selector uses its verified checkpoint metadata. Disposable native
controls cover canonical Validation past baseline and interrupted finalization
with a requirement-source lifecycle edit in the single fixture commit.
Finalization recovery controls keep pinned original criteria after an approved
source edit or deletion. They cover ordinary and historical checkpoint shapes,
current report postimages and deleted before-images, mapped Evaluator evidence,
work and goal identity, native invalidation and concurrent drift, immutable Git
source recovery, and the public context CLI. Pending applied-source controls
keep the original criteria readable for the normal mapped Executor, Evaluator or
Coordinator without requiring its future report. They require the current valid
native attempt, including its released `active` lifecycle, and reject unapproved
postimages, invalidated attempts and concurrent drift. Public CLI controls use
the actual NativeClient transport with synthetic native envelopes. Delegated
source-edit reconciliation preserves its provenance; both Design and Diagnosis
remain user-only. These helper controls use synthetic role and approval
declarations. Actual installed recovery
and independent execution require separate candidate-bound observations.
`ManagedRuntime.exercise_adaptive_admitted_slice`
observes retained exact source, prepared resolution before begin, actual
bootstrap artifact import when due, non-bootstrap running resolution and the
public context CLI in disposable native worktrees. Known Task/Goal/Validation
reuse preserves original first-due checkpoints. Actual pre-start reports remain
distinct from synthetic native control fixtures and product/reviewer execution.
These checks do not establish installed handler decisions or Master acceptance.
Task-plan/Executor/orchestration functional behavior and installed upgrade/startup
remain separately unverified until actual dedicated-VM observations.

Adaptive Design consumer controls in `tests/unit/test_adaptive_design_unit.py`
cover all three entrypoints, exact known reuse, mapped ordinary roles and upstream
leaves, prepared/running/terminal recovery, raw QA owner routing, exact document
approval and changed-target stops. Public non-Git/opt-out controls run without
runtime dependencies and assert no created files or native calls. Synthetic ordinary
reports and native fixtures do not prove actual provider, independent-agent or
installed behavior; those observations remain separate VM/manual checks.

TASK-144 adds `test_adaptive_diagnosis_unit.py` and
`test_adaptive_supersede_unit.py`. Objective controls cover known Diagnosis reuse,
grouped baseline/hypothesis work and conditional experiment structures with changed producer/evidence/Decision relationships, exact
prepared/running recovery, mapped QA/interview leaves, honest incomplete/no-work
recommendations, raw QA correction ownership, actual document/no-change approval
and evidence-only postimage verification. Synthetic ordinary reports prove input
handling and static relationships, never independent execution or real consent.
Atomic controls cover full disclosure, exact consent, retained successor/current
fences, worktree-relative native source operands, stale rejection, archived
superseded lineage and same-request outcome recovery without begin or authority
reset. Disposable released-native observations establish only their recorded
source/lifecycle layer; actual diagnosis, upstream QA, installed handler decisions
and Master functional verification remain separate and unverified unless observed.

## Preservation and adaptive guest cases

Focused objective tests cover grouped exact whole/fragment offers, decline and
partial consent, finalization before tracked application, separate promotion
commit grants, local recovery preservation, exact binding/representative native
checks and unsafe/concurrent target rejection. They use synthetic ordinary use,
consent and finalization records; they cannot establish actual usefulness or user
acceptance. Cross-family tests exercise prepared/running aliases, origin loss,
conflicting keys and shared superseded lineage through existing adapters.

`tests/vm/run_acceptance.py seed-development|development` extends the existing
manually authorized guest driver with all seven entrypoints. The committed
`adaptive_cases.py`, case inventory and intermittent diagnosis fixture add
source/binding/native evidence checks, actual public role/result correlation,
exact target and user decision checks, selected upstream readiness and leaf
results, conditional PM clipboard authority, no-initialization and unchanged
product oracles. Exact installed-byte `qualified-known` reuse is reported
separately from genuine producer/evidence/Decision adaptation; both retain native
role, tuple and selected Evaluator evidence checks. The declared negative Validation
fixture keeps its original completion obligation unmet or unverified while the
three process criteria pass; neither report delivery nor the negative-case oracle
asserts native achievement. Fixed Task/Epic canonical regressions retain their
source-pinned checkpoints. No ordinary Make stage runs a provider or a VM.
Installed verification runs these tools from the matching clean committed candidate; missing prerequisite,
role, approval or installed evidence stays incomplete. Actual manual handler
functional checks, including preservation recommendations and decisions, remain
unverified until observed under that separate authority.

## Adaptive acceptance scenarios

These requirements cover goal-adaptive Procedure selection, authoring, composition
and execution. Task IDs identify the implementation owners; the roadmap owns
their lifecycle. The table specifies required evidence, not observed pass results.
Keep source/helper checks, released-native observations and actual installed
handler behavior distinct. Record candidate-bound results outside canonical
documentation under the existing evidence-residency contract.

Installed development verification covers representative delivery, rework,
recovery and closeout across all seven entrypoints, including non-Git planning
and diagnosis. The first semantic checkpoint and release upgrade/startup smoke
each cover only their declared scope. Codex is the required observed harness for
EPIC-026; preserve other supported mappings and report their unobserved results
without blocking ordinary use solely for missing telemetry.
Use actual selected upstream operations and separate PM clipboard authority when
applicable. Missing prerequisites, approvals, role evidence or installed
observations remain incomplete. Candidate installation stays in the dedicated
UTM VM under its separate authority, using committed matching verification tools.

| Case | Required result | Implementation owner |
| --- | --- | --- |
| ADAPT-01 | Suitable existing Procedure is reused with a concrete fit reason and no unnecessary generation. | TASK-139 |
| ADAPT-02 | Documentation and performance work both qualify with different producer/evidence/Decision structures, not just different IDs or no-op phases. Documentation-only work needs no unused implementation/refine/Deslop prerequisite absent an independent requirement. | TASK-139; TASK-141; TASK-142 |
| ADAPT-03 | Whole and partial reuse preserve operation identities and resolve ports/rework; conflicting composition inputs reject. Fragment checks use exact flattened instances and origins need not remain available for resume. | TASK-140 |
| ADAPT-04 | Reject missing final-Evaluator predicates, invalid applicability routed forward, unguarded achieved mappings and product work after the last covering assessment. Exercise forward post-approval/assessment content changes separately from native rework invalidation. | TASK-141 |
| ADAPT-05 | A real fail/inconclusive assessment completes its operation and routes to rework/evidence/stop without false success. | TASK-142 |
| ADAPT-06 | Seed original-source and compound-criterion omissions and goal-destroying remedies; current assessments discover them without changing the authoritative requirement set to match the plan. | TASK-141; TASK-142 |
| ADAPT-07 | Selected route and complete expected Independent UI or Herdr child team survive composition; missing required reports remain incomplete. | TASK-142 |
| ADAPT-08 | Truncated/unreadable delivery recovers the same operation, with no new reviewer, ordinal or synthetic receipt requirement. | TASK-142 |
| ADAPT-09 | Eligible local corrections use current checks and final Evaluator without needless re-review or Procedure regeneration. | TASK-142 |
| ADAPT-10 | Every member can pass while an Epic seam still blocks final acceptance; future members are not required prematurely. | TASK-142 |
| ADAPT-11 | Feature, project and refactor designs preserve QA verdicts, exact application approval and no-implementation boundaries. | TASK-143 |
| ADAPT-12 | Non-Git project planning and opted-out work perform no Podway discovery, source rendering, session mutation or Git initialization. | TASK-143 |
| ADAPT-13 | Reproducible, intermittent, incomplete and no-work diagnoses retain distinct truthful results and required approval. | TASK-144 |
| ADAPT-14 | Resolve prepared, running non-selecting-node and handoff-successor sessions by native ID/version/digest. Identical aliases work; conflicting bindings across roots, missing or corrupt bundles stop without guessing. Origin-library changes alone do not block an intact bundle. | TASK-138; TASK-142; TASK-143; TASK-144; TASK-145 |
| ADAPT-15 | Consented native preserve-start creates linked superseded/archive/prepared-successor state atomically, with fresh fences and same-key unknown-outcome recovery. No cancel-then-start/delete substitute, grant reset or added approval for normal rework/successors. | TASK-144; TASK-145 |
| ADAPT-16 | Bundles are local and ignored under conventional or approved custom roots. Atomic publication enforces worktree-wide key uniqueness; competing/partial writes, unsafe paths and existing ignore/track conflicts preserve existing files. | TASK-138; TASK-145 |
| ADAPT-17 | Successful/useful whole/fragment candidates prompt together at closeout. Yes/no/partial decisions preserve local copies and original completion. Tracked promotion follows original finalization; only an explicit promotion grant permits its separate commit. One combined consent/commit question suffices. | TASK-145 |
| ADAPT-18 | Parameterized/extracted promotion receives schema/port and representative flattened native checks. State tested inputs and actual runtime limits; never inherit the source's execution claim or copy its runtime/authority data. | TASK-145 |
| ADAPT-19 | Legacy canonical/custom/formal state and active snapshots survive the update; unrelated missing templates do not alone block selected-source admission. | TASK-138; TASK-145 |
| ADAPT-20 | Actual installed startup and due semantic progression work for all seven entrypoints, not only a prepared assignment or copied skill text. | TASK-146 |
| ADAPT-21 | Plan-only remains read-only. Shipped v3 Task, Handler and Squad handoffs hold before start/file creation. Original-release handoff evidence remains bound to its exact artifact and release. | TASK-139; TASK-142; TASK-145 |
| ADAPT-22 | Commit-success/finalization failure recovers without another commit or false workflow completion. | TASK-142 |
| ADAPT-23 | Committed driver/fixture and exact installed-candidate checks reject mismatches, missing selected Ouroboros/clipboard authority and pending descendants. Old result files cannot supply a new PASS. | TASK-145; TASK-146 |
| ADAPT-24 | Source-pinned canonical regressions keep fixed checkpoints. Adaptive smoke derives its checkpoint from the admitted verified binding plus actual native work and fixture oracle, accepting valid different node IDs without accepting missing work or a wrong family. | TASK-145; TASK-146 |
| ADAPT-25 | All five canonical bindings accept their legitimate achieved/stopped paths, including a shared closeout terminal. Missing goal tracking, arbitrary success labels and parent-goal assessment inside an ordinary work fragment cannot manufacture success. | TASK-137; TASK-140; TASK-141 |
| ADAPT-26 | Valid namespaced capability signatures and typed aliases qualify. Executor-labeled fake Evaluator evidence, text-nonempty verdicts and pass-only assessment records cannot satisfy independent assessment. Legitimate unrelated pass-only native checks remain usable. | TASK-137; TASK-140; TASK-141 |
| ADAPT-27 | Reject missing ordinal continuity, incomplete-operation consumption, cross-provider resume, excess confirmation without new authority and delegated final/cold acceptance. An authorized in-session switch preserves findings and authority without requiring unselected providers at startup. | TASK-141; TASK-142 |
| ADAPT-28 | Positive canonical and composed controls pass. Native-invalid, proven incompatible and valid-but-not-established cases remain distinct; test infeasible guarded paths and practical analysis cost without exhaustive-path assumptions or matching skill prose. | TASK-141; TASK-146 |
| ADAPT-29 | Preserve applicable adopted-customization obligations and disclose a justified replacement in the existing envelope. Optional reusable templates and historic local files do not become mandatory policies merely by existing. | TASK-138; TASK-139; TASK-145 |
| ADAPT-30 | Unchanged known reuse carries applicable prior suitability proof. Goal still needs a current independent Anchor plan assessment before Group activation. Changed definitions receive exact-target suitability, and changed planning basis needs current affected assessment. | TASK-139, TASK-141, TASK-142 and EPIC-050 |

## Squad execution consumer checks

Profile controls cover omitted native configuration, explicit Herdr routing,
common/scoped Evaluators, separate Task/Support Operator pools, opaque model IDs,
effort defaults and invalid inputs. Static example profiles are inputs, not
availability checks. Production mapped dispatch tests exercise native and mixed
groups, selected Operator pool entries and distinct role/scope/instance metadata.
Design-return tests retain the original supplied profiles and omissions.

Requested configuration remains separate from actual producer provenance.
Pending-operation records survive dispatch without authorizing replay. Mixed
composition/commit controls bind reports to their original assignments, routes,
profiles and selectors even after a directed profile-set change to a native team.
They retain unknown telemetry and reject wrong routes, profile mismatches,
mandatory control gaps and writing assessment assignments. Retained native-only
reports need no new fields. Replacement tests preserve original findings and
execution records; affected Task/Epic plan tests bind the actual assigned plan.
Existing first-assessment, closure, grant, opt-out and retained-binding checks
remain applicable to their unchanged boundaries.

The existing manual VM suite declares mixed delivery, correction/commit and
recovery cases with original scenario rows and fixed outputs. Inventory/staging
tests cover declaration and archive coverage only. The final TASK-155 plugin and
matching harness must be committed before TASK-156 installation; later outcome
documents do not alter tested payload/harness bytes. Synthetic reports prove no
native/Herdr launch, permission UI, actual resume controls, background settlement
or installed acceptance. The Coordinator verifies native-only Squad and existing
Handler preservation through actual installed execution in UTM. Those results
remain separate from Master's final overall Epic acceptance.

The [TASK-156 installed observations](tests/vm/README.md#task-156-candidate-observations)
record actual named mixed role configurations and their current recovery,
correction and commit scope. Preserve original negative results, remaining
scenario gaps and unobserved routes alongside the Coordinator's native-only
Squad and existing Handler verification. Source checks and installed results
retain their own scope; Master's final overall Epic acceptance remains separate.

`tests/unit/test_adaptive_squad_unit.py` covers owner-specific Goal/Validation
source qualification, both plan gates, preserved legacy binding bytes, explicit
Podway opt-out without discovery, current original-report composition, negative
and stale evidence, scoped native assignment groups, distinct commit grants and
Design caller/return identity. Disposable fixtures exercise the existing
prepare/suitability/retention flow without managed Squad copies. Synthetic reports
and semantic proofs verify helper behavior only; they establish no actual agent
suitability, skill decision or installed end-to-end result.

The optional Squad templates and their bindings stay in
`plugins/aquarium/assets/adaptive/reusable/`. Runtime use still requires exact
ordinary suitability and local retention under the approved preparation grant.
Read-only native source previews retain their exact source and native version;
a v0.2.14 preview does not establish the candidate's v0.2.15 installed/runtime
contract. TASK-151's separate agent-executed functional observations retain that
verification scope under the dedicated UTM policy.

Current-member controls retain a complete Markdown requirement source across
both plan scopes, role assignments, composition and commit. They distinguish due
member work from later obligations and acceptance gates without changing global
verdicts. Negative controls cover coherent plan changes, missing reason or
obligation fields, current defects and incomplete original integration panels.
Source-recovery controls exercise changed Task, Goal and Design requirements in
Markdown and JSON through initial and final native qualification, preserving the
existing reassessment route and independent stale-fence failures. Pure callers
retain their existing contract. These checks establish helper behavior only.


## Squad integration and recovery verification

The Squad helper/source tests cover recordable negative consumption without
invented criterion counts, conditional count presence with guarded success,
scoped correction commits within one Validation session, and actual-user final
closeout boundaries. Pure composition/commit still rejects missing evidence.
Controls with pass verdicts keep unresolved named findings blocking composition
and commit, including absent or unrecognized states and conflicting optional
markers.
Explicit optional advice, supported settlements and attributed future findings
remain usable.
VM adapter tests consolidate `epic-squad` assertions into the manual
`squad-channel` suite on the AGY-primary sealed official Podway profile and
expanded four-host consumer-restoration path while retiring redundant Codex suites.

The [Squad Channel scenario](tests/vm/recipes/scenarios/squad-channel.md) and
[case inventory](tests/vm/fixtures/squad-channel/cases.json) own the consolidated
Squad assertions (including `correction-seams`, `negative-evidence`,
`candidate-finalization-recovery`, and `invalid_inventory` preservation). Unit/source checks prove no actual role assessment, native runtime
progression, installed functional behavior or overall user acceptance. Those
remain candidate/harness-specific observations under explicit dedicated-VM
authority.

Squad VM evidence controls verify fixed declared archives/manifests, exact raw
member hashes, inclusion of the actual post-restoration receipt/inventory,
missing and unsafe source failures, and preserved failed staging history. A
33 MiB original is retained in full without applying the release-acceptance
recipe's archive limits to Squad staging. These controls verify archive
construction. Manual scenario verdicts, actual pinned capacity, export
completeness and installed behavior require separate observations.

TASK-150 correction controls cover malformed Squad evidence through the actual
context CLI consumer, declared capability field mapping, exact final-candidate
EE requirements and restored integration producer reachability. VM adapter
controls cover checkpoint staging before cleanup, exclusive cleanup receipts,
refused phase handling and interrupted staging with preserved archives/history.
These synthetic controls do not establish installed native behavior, timing,
independent suitability or actual user acceptance.

The second TASK-150 correction controls exercise EE-owned and TO-owned affected
closure carry across group, integration and record-only closeout; real negative
closeout intake; supported replacement identity errors; independent final EE
instances; and eligible local applicability after actual first closeout coverage.
They also preserve malformed restoration inventories through staging and refusal.
The earlier affected VM selection ran in the shared worktree and imported a
modified Podway test fixture. Its receipts retain that worktree scope. Current
isolated checks record complete source and fixture inventories, including Git
context when a check requires it. These checks establish neither installed
behavior nor native artifact collection.

### Installed work and assurance comparison

TASK-151 compares existing operation receipts and original role reports. Count
actual test executions, independent first assessments and affected confirmations;
copies of a receipt or report are not extra executions. A provider turn used only
to recover or deliver an existing report still counts as provider work, even when
it adds no technical assessment or review ordinal. Keep setup, source intake,
native bookkeeping, evidence retrieval and support work visible alongside product
delivery. Record actual counts, clocks and provenance in local workflow evidence.

Compare avoided whole-suite runs and evaluator recalls with missed defects,
detection delay and mistaken recovery. A local correction with no product-test
rerun or evaluator recall establishes that reuse path. A green gate that misses
a real contract defect limits its assurance. An unverified runtime baseline can
require a new current check. Invalid fixture setup is a harness failure and must
remain distinct from a product defect or a successful functional case.

Use available command clocks and native aggregate usage with their original
scope. Invocation lifetime can include tool and role waits. Native usage can be
cumulative, so successive values must not be summed into billed cost. Named
supervision snapshots measure only their retained reads and output bytes;
completion-to-intake delay does not measure every missed incident or first
perception. Different candidates, fixtures and review obligations prevent a
controlled performance comparison. No net efficiency improvement has been
established by the current observations.

Keep original negative reports and incomplete runs alongside current scoped
results. A stopped Goal remains negative; later scenario guidance receives no
functional pass from an earlier run. Source checks, fixture-operator decisions,
agent-executed installed functional verification and actual Epic acceptance
remain separate. The [installed verification status](tests/vm/README.md#task-151-candidate-observations)
identifies current assurance and revalidation limits; detailed native evidence
retains its producer-owned residency.

## Mulgae v0.1.26 adoption

Setup regressions cover the stable v0.1.26 floor, command-result v23, Doctor v7,
five-family inventory, later compatible contracts and private diagnostic filtering.
The requirements helper tests exercise native ID mapping, selected owners, item
limits, Unicode input, exclusive creation and refusal to remove changed or replaced
files. These tests verify executable behavior, not skill decisions or provider truth.

The v0.1.26 managed scenario defined exact-candidate installation, native discovery, CLI/MCP requirements reads,
completion aggregation and consumer restoration. Scoped agent-operated UTM
verification covers standalone, Task, Epic and affected-criteria confirmation
calls with the selected Codex provider, complete receipt-bound reads, refusal
paths, same-invocation observer recovery and verified consumer restoration.
Native omission rows remain unchanged; separate report-based judgments preserve
positive, partial, negative and genuinely unverified evidence. Final payload
reconciliation permits only the declared development-version stamp difference.

The original incomplete campaign and failed native JSON producer probe remain
separate results. Valid native-answer/report-conflict cases and live execution
of the other provider families were not observed. This qualifies the bounded
consumer workaround, not the producer fix. Master's actual functional results
remain unverified until supplied; complete the applicable manual and exact
release-acceptance gates before publication. Source checks cannot establish those
results. The later producer correction and consumer retirement are recorded in
the [v0.1.27 adoption](#mulgae-v0127-native-coordination-adoption) below.
Historical v0.1.25 observations above retain their original applicability.

### Mulgae v0.1.27 native coordination adoption

Historical setup regressions enforced the stable `>=v0.1.27` floor while retaining
command-result v23, Doctor v7, preflight v11, and Config v5 contracts. The
historical managed Mulgae scenario and recipe targeted official Mulgae `v0.1.27`
(`c611e2ba16d0f0e873e948b2251f5bc5bda84cad`) and its six-file `use-mulgae`
subtree (`01a202819ec58cf1adbb4d88dcf92ab0bc85d446`,
`aquarium-skill-tree-sha256/v1`
`a3d11762fa5f1069df60cd64ef9cf2efd538e8e1ebd1b60e61a717c7e4697085`) from the
released `v0.1.26` baseline, covering provider-free preflight/inspection and
invalid-grant refusal on the public Go-install binary alongside installed Task,
Epic, standalone, and remediation-confirmation caller observations of native v3
requirement answers without the retired `answer_omitted` override. Producer
direct-SSH/Aqua qualification on the tag-built binary is retained with producer
provenance. The [TASK-092 direct UTM observations](tests/vm/README.md#task-092-direct-utm-caller-observations)
record Master's authorized direct-SSH execution, native caller results and verified
consumer restoration. The original MCP refusal and subset `invalid_assessment`
remain negative evidence. One separately authorized MCP correction subsequently
preserved the affected subset as native `provider/met`, verified process-scoped
environment forwarding and settled its owned effects without repeating tests.
The affected independent assessments passed, and CO accepted this bounded
qualification under the EPIC-032 delegation. Neither campaign establishes an outer managed Haepari Job `PASS` or
release acceptance. Historical `v0.1.25` and `v0.1.26` observations above remain
unchanged.

## Mulgae v0.1.29 and herdr-zcode v0.2.1 adoption

The [managed Mulgae scenario](tests/vm/recipes/scenarios/mulgae-adoption.md)
defines the current named manual suite (`TASK-348`). It uses a released Aquarium
v0.1.24 and Mulgae v0.1.28 baseline profile, an optional sealed previous binary
and skill, and verified offline v0.1.29 / herdr-zcode v0.2.1 (`19`-file
manifest, single `core` runtime, `ZCode Desktop >= 4.2.1`, `Grok CLI >= 2.0.25`)
inputs (with the deleted `v0.1.28` `historical/corpus.json` retired and
`mulgae-runtime-run-status.v5` / `mulgae-haepari-lock-intent.v4` settlement
checks enabled). Pre-`v0.1.25` installed UTM macOS VM qualification remains
`unverified` under separate Haepari authorization.

Historical `v0.1.28` and `herdr-zcode v0.2.0` (`TASK-228`) observations are
preserved below:

The [TASK-228 managed UTM observations](tests/vm/README.md#task-228-managed-utm-observations)
record the first Job on `5c4b6a0` as `INCOMPLETE` with
`workload_outcome=fail` and reason `manual_prepare_failed`. The second Job
ran on clean `d2833476a6078dc499275fe2a5dfead761501f76` with the Codex
0.172.0 marketplace parser fix. It verified the installed candidate and
exported 10/10 required outputs. Haepari finished `INCOMPLETE` (exit 3)
with six passed and five unobserved required cases. The native result
SHA-256 is `f3d297e1f1e3ad23001ff01d168510710f6a9ebf7800cd4a3a3f59afcaf4bfb8`.
The `retain-upgraded` receipt recorded `consumer_cleanup=verified`, and
post-run readback confirmed that the upgrades remained and the disposable
work was gone. The VM guide records the guest harness and stable profile
digests, release and skill source commits, Mulgae build info and gzip digest,
installed herdr-zcode launcher digest, and post-terminal readback digest.

ZCode.app `3.16.3` was below `3.18.2`, `hc` was absent, and Grok
`1.0.77` alpha was below `1.0.89`. Live accounts and review, interactive
skill behavior, successful local-policy refresh, native v3 assessment,
and same-invocation recovery remain unobserved. Live provider structured
extraction was `unobserved`. The `ordinary-v2` reads used historical
corpus reports.

## Podway v0.2.16 adoption

The current official-artifact gate also verifies native workspace v3 permission
precedence, invalid user settings and HOME-independent Direct reads. Synthetic
v0.2.15 manifest refusal remains distinct from the manual suite's authentic
previous-release fixture. The upgrade suite accepts a separately pinned
`AQUARIUM_VM_PODWAY_PREVIOUS_RELEASE` input for that fixture and preserves the
historical stable profiles. Installed discovery, actual Task/Epic progression and
consumer restoration require original UTM evidence; no v0.2.16 installed result
is established by source or unit checks.

The [direct SSH observations](tests/vm/README.md#podway-v0216-direct-ssh-observations)
record the explicitly authorized v0.2.16 installed campaigns, their authentic older
writers, initial Task/Epic checkpoints, failed initial attempts and verified
consumer restoration. Separate one-Task fixtures completed the full Task/Epic
flows through actual user acceptance, final repository results and native
`completed`/`achieved`/`handed_off` readback. Preserve those scoped results
separately from the original incomplete Haepari Job and a future release-acceptance
result.

## Release orchestration verification

The separately authorized manual `release-orchestration` feature suite uses the
existing sealed host adapter. Its [operator scenario](tests/vm/recipes/scenarios/release-orchestration.md)
and [fixed inventory](tests/vm/fixtures/release-orchestration/cases.json) prepare
every original EPIC-031 requirement. The [actual verification and directed
closeout record](tests/vm/README.md#epic-031-verification-and-directed-closeout)
distinguishes installed native Codex Coordinator, Executor and independent
Evaluator observations from helper checks, original failures and unverified
scope. Master ended further qualification and closed the Epic with those limits;
the complete feature inventory, final J-RA and whole-Epic integration were not
established as passing. A prepared fixture, source gate or synthetic report cannot
supply a missing installed result.

Objective unit/E2E controls cover the new local Git/hosting/gate utility and guest
phases: hermetic Git bootstrap, real local refs and publication readback, both
gate orders and mismatch rejection, lost-reply effects, per-invocation hosting
identity/environment, original-result correlation, unsafe/missing evidence,
interrupted staging, preserved restoration history and native-required coverage.
The same validated immutable `AQUARIUM_VM_BASELINE_PROFILE` input serves feature,
release-acceptance and scoped probe callers. All four Podway upgrade consumers
require an explicit matching current released baseline; scoped probes retain
their historical defaults when no profile is supplied.
These tests invoke no provider, controller, VM or automated LLM evaluator.

J-RA separately adds `VM-RELEASE-START-01` / `release-startup` after installed
identity and the existing Task/Epic smokes. It observes read-only native
preparation and independent plan readiness, then stops before settlement commit,
pre-QA checks, QA or publication. Its summary and fixed archive/manifest join the
required manual inventory. This startup check never replaces the full feature
suite. The existing guest-side Task/Epic gate stays unchanged.

Before staging, explicitly check all four new Markdown files with the existing
`LocalReferences.check(path, root)` API: the operator scenario and fixture
AGENTS, TESTING and CHANGELOG files. Keep manual anchor/semantic review separate.
The documentation inspector's exit zero is not global PASS: retain actual status
and diagnostics, including historic EPIC002 Cancelled UNVERIFIABLE, unwaived,
and require no new candidate-attributable structural/roadmap/reference defect.

## Shared helper Python runtime

`tests/unit/test_aquarium_python_unit.py` checks isolated installer primitives
with test-owned HOME directories and offline dependency substitutes. It covers
read-only missing diagnosis, approval, reuse, changed locks, repair, failed
preparation after venv creation, missing-runtime refusal, error classification,
pip configuration isolation, concurrent installation, changed base identity,
artifact-derived creator eligibility, reuse from newer bootstrap Python, path safety and helper execution from a non-Python project with
conflicting imports. Global inspector tests cover the added component; adaptive
CLI tests retain the early opt-out and missing-dependency contracts.

These tests do not install a production candidate or establish skill behavior.
Before release, qualify the exact candidate in the dedicated UTM VM under the
[shared runtime contract](plugins/aquarium/references/python-runtime.md#upgrade-and-verification):
follow the [installed scenario](tests/vm/recipes/scenarios/python-runtime.md) for
first installation, reuse from multiple projects, conflicting project Python,
repair, bundle bootstrap and actual handler startup. Retain performed and
unperformed outcomes separately from Master's functional acceptance. This change
adds a required one-time setup step for existing users and is breaking. Host
installation and VM execution require their own applicable authority.

## Version inventory verification

`tests/unit/test_version_inspection_unit.py` covers package identity, native
version commands, skill metadata, offline/no-write execution, partial reports,
release absence, failed lookups, source references and version comparison.
HTTP and command failures use isolated fixtures; these checks do not prove
installed skill selection or live upstream availability.

Master manually verifies explicit and natural-language invocation, latest and
offline reports, links, partial failure visibility, and absence of setup or
upgrade actions. Check Aquarium row origin labels for installed-plugin, explicit
source and unknown-origin invocations: installed, source package and package
origin unknown respectively. If this needs candidate installation, use the dedicated UTM
VM under separate VM-test authority. Record performed and unperformed cases
separately; local helper tests do not establish functional skill acceptance.


## Podway v0.2.17 adoption

The previous adoption raised the floor to stable v0.2.17 without an upper bound. The official
artifact gate pins release commit `31cbd110573271ea3376cb07eb961f3dc257a05d`
and manifest `sha256:f5e56e344a79022766fb69af7991c60d57e7793495b2599c1c3d3ef296309100`.
Its `aquarium-podway-compatibility.v11` result adds `agent_interaction`:
one-, three- and sixteen-criterion batches, negative and applicability outcomes,
atomic invalid-input refusal, commit-bound observations, original-envelope replay
and fresh observations after recovery. Existing five-Procedure coverage remains.
Normal action recording/completion and three-criterion assessment/decision each
use two native calls, excluding setup, rejection probes, independent observations
and recovery. Latency was not measured.

The v0.2.17 VM sealer pins the complete official archive, checksum, provenance,
executable and release-tagged runtime skill. The separate previous-release input
now pins authentic v0.2.16 bytes. Historical v0.2.14 profiles and v0.2.15/v0.2.16
qualification records retain their original meaning. Candidate installation,
installed skill discovery and actual handler decisions require the separately
authorized manual `podway-upgrade` suite in the dedicated UTM VM. Development
verification restores its original consumer inventory. Release acceptance retains
its tested upgraded combination. The [v0.1.23 release evidence and EPIC-037
closeout](tests/vm/README.md#epic-037-installed-evidence-and-directed-closeout)
record the exact installed results and their limits.

### v0.2.17 fixture contracts

The prior .v11 qualification used the native contracts and cases below.
Preserve their source identity when reading old receipts.

Each runtime is a standalone Git fixture under a physical temporary root. The helper snapshots only the verified CLI and uses Direct execution, Output v4, Error v2, observation v6 under contract generation 2 and status v5. It runs one canonical five-Procedure lifecycle pass before independent batches with at most four concurrent fixtures. Existing correction subvariants, selected-route guards, delegation receipts, required evidence, manual and semantic rework, immutable snapshots, plan attachment, paged evidence and stale-token rejection remain required. Fixture outcome checks require committed success lookup and complete-envelope replay; rejected and unknown requests must retain no outcome. Fenced workspace removal must reject the wrong UUID, preserve Git and unrelated files, and return successful already-absent readback on the identical request after deletion. Removal ends runtime outcome retention.

All executed correction subvariants, assertions, generation-2 lifecycle results, per-batch cleanup and removal results are recorded in `aquarium-podway-compatibility.v11`. Scenario and command deadlines remain bounded. Every fixture root is removed on success or failure. No service, socket, runtime-mode selector, legacy account or installed writer is used. Synthetic receipts prove native guards only; provider execution and semantic assessments need separate installed functional verification.

Upgrade fixtures materialize the frozen populated generation-13 Store and generation-15 Stores with the exact v0.2.13, v0.2.14, v0.2.15 and v0.2.16 writer manifests. All must refuse status, doctor, init and UUID-fenced reset while preserving Store and source bytes. An explicitly scoped fixture reset must create a UUID distinct from the seeded Store's UUID and preserve configuration, Procedures, ignore rules and unrelated files. Generation-2 writer errors must identify the known stored release. The manifest fixtures model writer admission; they do not prove an installed upgrade.

Goal and Validation native scenarios also read back the acceptance source,
authority, and exact candidate before closeout. Member and pre-validation goals
exercise delegated closeout; the standard Validation pass exercises the continuing
Epic's delegated handoff. Final Epic closeout and independent Validation retain user
acceptance. Each normal approval attempt first rejects the option for the wrong
acceptance source without changing state, then verifies the permitted destination.
Structural guard tests independently vary goal kind, validation owner, acceptance
source, and missing evidence. These checks establish routing, not the truth of a
recorded user decision or delegation.

Further bounded scenarios prove the serial completion contract directly. Task coverage includes `unverified` return to fresh review evidence, simultaneous-owner precedence, each sole phase owner, and inconsistent finding totals or owner evidence returning to review. The finding-total case includes a surplus unresolved finding beside a Low bucket. Goal coverage sends the same inconsistency back to evidence capture and also covers complete hardening-deferral traversal and an epic-closeout completion gap stopping for user direction. Goal and Validation coverage exercises both `unmet` and `unverified` completion routes.

War-room qualification also exercises evidence-backed no-work through draft, quality, approval, documentation and assessment. It verifies that work-classification and corrective-proposal nodes are not visited on that route. These fixture decisions prove Procedure reachability and guards; Master still verifies the diagnostic judgment and actual skill handoff.

## Podway v0.2.20 adoption

The supported stable range is v0.2.20 within `0.2.x` on Apple Silicon macOS
(rejecting `0.3.0+` and `1.0.0+`). `tests/verify_podway_compatibility.py`, `tests/podway_runtime_qualification.py`,
and `tests/vm/host_bundle.py` qualify the official v0.2.20 artifact at
`d323777460080b2a31f52cf3cbf589067d5f7b78` and manifest
`sha256:313a71b0c85195731a364ec61b7ebc2477d6a6568a439cc8391633e979d22804`,
using Store 18 (`XREFS` generation 17 plus `DIRWS` generation 18,
`podway.workspace/v4`), `auto_dossier_transition` (`aquarium-design-v3` `+ XREFS` →
caller-owned `archive` → `T01` + semantic-gap abort slot release),
`initiative_dirws_coexistence` (`aquarium-initiative-v3` in a real `0700` non-Git
`DIRWS` workspace + non-Git `adaptive_bundles.py` lock/retention/provenance
hygiene + concurrent child Git worktree `XREFS` `--context-ref` + multi-Epic
same-repo archived-predecessor Validation `start` via `adaptive_execution.py`
with fail-closed negative control), and explicit Gen2
(`aquarium-podway-compatibility.v15`). The
harness checks 13 joined pairs across 25 unique YAML files, with six packaged
bindings (including reusable `initiative-v3.yaml` / `initiative-default-v3.yaml` /
`initiative-v3.binding.json`), and seals the authentic v0.2.17 previous input and
both fixed v0.2.20 skill trees. The caller and delegation fixture pairs are in
[Podway fixtures](tests/fixtures/podway/README.md).

Require strict authoring/preview and joined-interface coverage for the five
managed pairs, packaged Handler/Squad pairs, and packaged `initiative-v3` pair. Verify v2 definition refusal,
declaration bounds, unguarded replan and workspace escape refusal. Runtime
qualification covers all five [Design Regression paths](plugins/aquarium/references/adaptive-execution.md#design-regression),
Group lifecycle and prior-work/3+1 continuity, stopped proof refusal, stale
cursor and selection refusal, safe refine skip, Base pre-write Design/War Room
approvals, scoped evidence pagination, delegation, Store 1–17 refusal
(`LEGACY_RUNTIME_STATE_UNSUPPORTED` v4 details, exit 5 — Store 18 contract verified
across qualified fixture generations `13`, `15`, `16`, and `17`, plus `v0.2.19`
Store 18 writer mismatch) and approved fenced/unfenced reset, `XREFS` (`start --context-ref`,
write-free `context show` kept outside prompts/journals), `DIRWS` (`init --workspace-kind directory --workspace <PATH>`,
cross-`cwd` `--workspace`, pre-canonicalization symlink-leaf / enclosing `.git` / `/`
refusals, non-Git `adaptive_bundles.py` lock/retention/provenance hygiene,
concurrent `aquarium-initiative-v3` `DIRWS` + child Git worktree `XREFS`
coexistence, multi-Epic same-repo archived-predecessor Validation `start` via
`adaptive_execution.py`, and `$use-podway`-only workflow ownership
of `workspace remove`), and the v0.2.19+ HANDS cases. See the
[Initiative Commander scenario](tests/vm/recipes/scenarios/initiative-commander.md)
for the reusable manual/VM qualification checklist (`four-host-qualification`
`34`-skill discovery and Master's separate live cross-project verification). Preserve earlier negative
and installed results at their original identities (`TASK-240` retains the
historical `v0.2.19` Store 16 compat/qualification record). `TASK-281` completed
the separately authorized AGY-primary UTM macOS VM `v0.2.17`→`v0.2.20` (Store 18)
`SUITE=podway-upgrade MODE=manual` qualification (`7/7` `PASS`,
`consumer_cleanup: verified`; see
[EPIC-058 Podway v0.2.20 qualification observations](tests/vm/README.md#podway-v0220-store-18-xrefs-and-dirws-qualification-epic-058))
and Master-delegated Gate `(e)` live functional verification (`E1`–`E5` `PASS`
on isolated disposable fixtures with zero host drift), while interactive desktop
GUI checks, host installation, and `EPIC-053` `TASK-256` remain separate.

The runtime qualifier builds on the fifteen former Store 16 smoke scenarios for
Store 18. Use direct Make from the physical disposable copy with an offline
local `.venv`. The live Gaori attachment runs in the live canonical checkout;
use Gaori only from a configuration independently bound to the disposable
copy and its exact binary environment. See [release policy](docs/ops/release-policy.md)
for evidence and lifecycle boundaries.

## Single-project setup verification

`tests/unit/test_project_setup_fixture_unit.py` exercises disposable project
materialization, physical containment, real test/toolchain inspectors and managed
guest evidence boundaries. Phase checks use real shared inventory and archive
helpers with synthetic installed-identity boundaries. They cover preparation,
current candidate/configuration checks, independently declared retained state,
failed-capture recovery and incremental evidence/output history. They do not
prove installed identity or full global consumer cleanup.

Synthetic manual report fixtures exercise the unchanged host acceptance
interface: missing, negative, malformed, incomplete or stale proof remains
blocked. A candidate/capture-bound full report can propagate verified only with
successful helper-observable cleanup. That transport does not authenticate the
manual report's semantic completeness. Existing status tests retain closed scope
and idempotent attempt behavior; they do not execute coordinator decisions,
approval reuse or child handoffs.

`ReleaseAcceptanceUnitTest` covers matching complete-tree pins, missing and
mismatched trees, qualified/unqualified name coexistence and collisions of full
native identities across plugin, global and project scopes. Removing each
collision restores the passing predicate with pins still matched and no
comparison problems, isolating the cause of the negative assertion. These
helper checks do not establish native skill resolution.

The [project-setup manual suite](tests/vm/recipes/scenarios/project-setup.md) and
[actual TASK-224 observations](tests/vm/README.md#task-224-installed-setup-observations)
retain installed behavior, original failures and cleanup history. Native Make
execution, static inspection and Gaori extraction supply different evidence.
Wrapper/workspace tracing and alternate documentation-path discovery can remain
unverifiable despite a native command result; existing TASK-222 parser evidence
retains its exact applicability. Expected blocked planning-only or missing-runtime
outcomes must not become a passing test facade.

Helper-observable cleanup, a manual assessment of all declared consumer effects,
native Job collection/cleanup and independent semantic assessment are separate
claims. The helper retains `functional_cases: unverified`; successful staging or
a native PASS cannot supply missing consumer-scope proof or Master's overall
acceptance. No VM suite or automated LLM evaluation runs inside ordinary
`make test`.

## Epic Handler role procedures

`epic-role-procedures` (and Codex `0.171.0` `p04_*` capture) was retired in `TASK-251`
with its Handler Podway `v3` lifecycle and retained/opt-out assertions consolidated into
[Podway upgrade](tests/vm/recipes/scenarios/podway-upgrade.md) and
[Release acceptance](tests/vm/recipes/scenarios/release-acceptance.md); see also
[Four-host qualification](tests/vm/recipes/scenarios/four-host-qualification.md) for the
`20 -> 17` AGY-primary suite portfolio. Historical references below preserve EPIC-043 context.
The [installed EPIC-043 observations](tests/vm/README.md#epic-043-installed-handler-observations)
record the candidate-bound UTM outcomes, consumer restoration and exact scope
limits; Master's separate skill functional verification, overall Epic
acceptance and release acceptance (`SUITE=release-acceptance`) remain separate.


### Herdr runtime verification

Select `SUITE=herdr-runtimes MODE=manual make test-vm-host` for the `9`
single-`herdr-core` scenarios (`CASE_IDS` in
`tests/vm/recipes/herdr_runtimes.py`: `standalone-core`,
`handler-checkpoints`, `repeat-continuity`, `observer-timeout`,
`caller-refusal`, `mixed-squad`, `zcode-core-support`, `zcode-role-refusal`,
`restoration`; `ADR-0019` retired `standalone-tui`) under explicit VM
authority. Pure `pytest` coverage for the Wave-4B-`RETAINED` dual-name and
non-focus Space/Tab helper lives in `tests/unit/test_herdr_core_pane_unit.py`.
The [Herdr runtime scenario](tests/vm/recipes/scenarios/herdr-runtimes.md#guest-prerequisites)
defines the released baseline and sealed candidate inputs, attended guest
prerequisites, and separate live-request authorization. Stage originals
throughout the held Job and verify
[guest restoration and native export](tests/vm/recipes/scenarios/herdr-runtimes.md#stage-restore-and-complete)
in lifecycle order. The offline unit groups exercise identity fences,
fail-closed `herdr-tui` rejection, bundle construction, guest staging and host
export. The historical
[installed TASK-233 observations](tests/vm/README.md#task-233-installed-herdr-runtime-observations)
record the pre-`ADR-0019` `bb39c68` candidate's 10 passing scenarios, prior
restoration failure, and verified zero-drift guest restoration and host
comparison. Interactive ZCode permission-prompt resolution, fresh reseeding of
an already-closed Repeat binding, live Claude review, and pre-`v0.1.25`
single-`herdr-core` `[C]` `ME2E-004` smoke remain `unverified` for this
candidate.
Master's separate skill functional verification, overall Epic acceptance,
host installation, and release acceptance (`SUITE=release-acceptance`)
remain separate.

### Epic Squad Channel verification

Select the explicit manual `squad-channel` suite with `make test-vm-host`
(`authorization_reference`: `epic-051-task245-explicit-vm-test-authority`).
The [scenario](tests/vm/recipes/scenarios/squad-channel.md) specifies the sealed
baseline and candidate inputs, Sorage `v0.2.0` binary and five-skill
(`use-sorage`, `start-exchange`, `join-exchange`, `supervise-channel`, `report-channel`) installation gate shared via
`sorage_adoption.observe_installation()`, required observations, same-Job resume,
and restoration. The default local test stages do not submit this Job. The
historical [installed EPIC-044 observations](tests/vm/README.md#epic-044-installed-squad-channel-observations)
record the prior `v0.1.4` candidate-bound UTM outcomes, consumer restoration, and
exact scope limits. The [TASK-245 installed Squad Channel Sorage v0.1.6 observations](tests/vm/README.md#task-245-installed-squad-channel-sorage-v016-observations)
record the `5bc07eb` candidate rerun (superseding an earlier `2/11` `INCOMPLETE`
attempt) with Podway `v0.2.19` (both skills), published Sorage `v0.1.6` (all
three skills excluding `exchange-loop.md`), Herdr `0.9.5`, and Codex `0.172.0`:
all 11 cases (`56/56` checks plus `released-retained-and-opt-out`) passed
(`PASS`, `workload_outcome: pass`, `evidence_completeness: complete`,
`cleanup_outcome: verified`, `consumer_cleanup: verified`, `partial: false`,
`originals.tar` `69` unique files, restored `9,197` inventory entries /
`sorage v0.1.4` / `podway v0.2.17` / `aquarium 0.1.23` / `occupancy: 0`). See
[TASK-245 managed UTM Sorage v0.1.6 observations](tests/vm/README.md#task-245-managed-utm-sorage-v016-observations)
for the companion `sorage-adoption` run (where `v015-upgrade` and both rollback
drill records stay archive-only, and `.v11` in `mulgae_adoption.py` is
unit-tested only). Interactive Codex Plan Mode Sorage writes remain
`unobserved`/`unverified`; Claude Code and AGY Plan Mode MCP remained
`unverified` in `TASK-245` (subsequently probed in
[TASK-252](tests/vm/README.md#task-252-installed-four-host-and-agy-primary-observations));
and Master's separate skill functional verification, overall Epic acceptance,
and pre-publication release acceptance (`SUITE=release-acceptance`) remain
separate.
