# Verification Architecture

Aquarium verification is local and layered. Each layer has a bounded claim, and a higher-level workflow must not present one layer as proof of another.

TASK-101's original non-installing observations retain their finite host-route and retained-guest scope, including incomplete and corrected results. The [retirement record](../ops/haepari-vm-verification.md#task-101-observed-retirement-scope) preserves those limits after the one-off case is retired. TASK-102 qualifies the changed installation and upgrade through the current combination suite. Source checks and preparation supply neither host-detachment nor VM acceptance evidence.

## Layers

| Layer | Main authority | Claim |
| --- | --- | --- |
| Package structure validation | [`tests/validate.rb`](../../tests/validate.rb) | Four-host manifests (`plugin_manifest.py`), isolated host hooks, `< 24,000`-byte skill bodies, absence of `plugins/aquarium/agents/`, valid local references, Procedure structure, optional native CLI strict validators (`AQUARIUM_VALIDATE_NATIVE_CLIS=1`), and release version parity |
| Python unit tests | `tests/test_*.py`, `tests/unit/` | Inspector, normalizer, observer, bytecode-free loader, and helper logic behaves in isolated cases |
| Python E2E tests | `tests/e2e/` | Four-host package builds (`test_agy_plugin_package_cli.py`, 4-manifest `test_aquarium_status_cli.py`) and local scripts behave correctly against black-box repository fixtures |
| Approved legacy integration suites | [`tests/test_inspect_tools.py`](../../tests/test_inspect_tools.py), [`tests/test_task_commit_gate.py`](../../tests/test_task_commit_gate.py), [`tests/test_normalize_manifest.py`](../../tests/test_normalize_manifest.py) | Executable inspection, four-host commit-gate payloads, and bundle-normalization boundaries remain compatible |
| Aggregate development gate | [`Makefile`](../../Makefile) | The enrolled preparation, unit, integration, and E2E stages pass for the candidate |
| External-artifact compatibility gates | `make test-podway-compat`, `make test-gaori-compat`, `make test-sanho-compat` | Official external CLI artifacts (targeting pinned `Podway v0.2.20` Store 18 `v3` Procedures, Store 16/17 refusal, `XREFS`, and `DIRWS` in a disposable `/tmp` checkout once `TASK-280` upgrades the currently `v0.2.19`-pinned compat/qualification scripts) satisfy candidate runtime contracts without touching live `.podway/runtime/` or host state |
| Host-submitted managed VM suites | [`tests/vm/host_wrapper.py`](../../tests/vm/host_wrapper.py), [`tests/vm/profiles/`](../../tests/vm/profiles/), [`tests/vm/recipes/`](../../tests/vm/recipes/) | Runs 19 suites against sealed inputs without resetting the guest (targeting `podway-upgrade` from the released `v0.2.17` baseline to `v0.2.20` Store 18 once `TASK-280` updates the currently `v0.2.19`-pinned sealer/recipes and `TASK-281` executes the VM run). AGY is the default. [Single-host qualification](../../tests/vm/recipes/scenarios/single-host-qualification.md) and [Haeryong adoption](../../tests/vm/recipes/scenarios/haeryong-adoption.md) select one of four native hosts per Job. Four-host qualification and release acceptance remain independent. |
| Exact release gate | Repository release policy | Version metadata, release notes, candidate SHA, compatibility artifacts, installed VM acceptance, and publication state satisfy the selected release mode |

[`TESTING.md`](../../TESTING.md) owns the meaning, environment, frameworks, diagnostic mapping, and waivers for these stages.

The testing inspector retains its v1 schema and adds conservative workspace manifest candidates. It defaults new configurations to Make ownership, preserves compatible explicit profiles and inspects aggregate and leaf reentry independently of language. TypeScript coverage follows reachable Make/Bun commands, while Python harness waivers retain their layer scope even in other product languages. Declared profiles must match the actual aggregate mode; unresolved workspace roles do not erase proven single-format output evidence.

The runtime guard for approved commands is separate from read-only discovery: it refuses missing mise selections before native execution and forwards the selected command result. Static wrapper recognition can remain unverifiable; source review must establish the guarded leaf command and its output family.

Ruby and Python checks cover package structure and executable helper behavior. Master separately verifies skill behavior after skill updates; the automated gate does not evaluate skill prose or run LLM evaluations.

## Determinism and Effects

Structural inspectors are intentionally read-only, local, and conservative. They avoid project-code execution, credentials, ignored runtime evidence, and network access. A conforming result means the inspected structure satisfied the encoded rules; semantic review is still required.

Tests that start containers, contact providers, use credentials, publish data, or otherwise create external effects require the separate approval named by their workflow. Optional Gaori integration may compress evidence but does not replace the underlying test exit status or repository test authority.

## Candidate Identity

Verification attaches to exact content. A code or substantive documentation change after a release-QA confirmation creates a new candidate. Development checks can support contract readiness, but only the release workflow can establish distribution readiness through exact artifact and remote-state observation.

Release-QA confirmation has a machine-validated evidence lifecycle. A full pass atomically freezes its exact matrix before remediation; preparation binds the frozen inventory to the Git-derived remediation range and changed surfaces; admission uses an exclusive claim keyed by the frozen-record digest; and completion requires one fresh result for every retained scenario. Prose summaries and reconstructed manifests cannot authorize confirmation.

The repository does not use GitHub Actions as release authority. The selected local release gate and ordered publication observations remain authoritative.

The managed policy qualified by TASK-090 requires an installed-system release result from one uninterrupted managed manual Job. It binds the committed pre-metadata candidate, sealed plugin tree, test/profile inputs and actual observations; workload outcome, evidence completeness, native Job cleanup and recipe-owned consumer restoration remain separate. The guest-side gate runs inside the held allocation. [ADR-0010](../architecture-decision-records/0010-haepari-vm-verification-and-advisory-locks.md) records adoption and its limits. The [final distribution contract](../../plugins/aquarium/references/haepari-integration.md#final-distribution-identity) separately requires release-payload identity to the tested inputs, with only the declared version-stamp difference. A passing local Make gate alone does not check that payload equivalence.
