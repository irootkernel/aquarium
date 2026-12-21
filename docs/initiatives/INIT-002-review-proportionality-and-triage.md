# INIT-002: Cross-Project Review Proportionality, Prompt Calibration, and Single-Ledger Triage (`mulgae` + `aquarium`)

> Lifecycle status for `INIT-002` is owned solely by [`docs/initiatives/README.md`](README.md). This detail file intentionally omits a duplicate status header per [`initiative-sot.md` §3](../../plugins/aquarium/skills/initiative-commander/references/initiative-sot.md#3-index-only-single-status-sot).
>
> **Authority boundary ([`ADR-0002`](../architecture-decision-records/0002-separate-workflow-authorities.md), [`ADR-0008`](../architecture-decision-records/0008-separate-development-and-production-environments.md), [`ADR-0016`](../architecture-decision-records/0016-cross-project-initiative-commander-and-dirws-runtime.md)):** `irootkernel/aquarium` acts as the hub-owned Initiative Home; `irootkernel/mulgae` remains Initiative-unaware and retains sole authority over its own `docs/roadmap/README.md`, commits, and `.podway/` slot. Tier-2 cross-project verification builds a disposable `/tmp` `mulgae` development binary from `mulgae:EPIC-023`'s committed `main` revision without overwriting `~/.local/bin/mulgae`, installing `$use-mulgae`, editing host MCP or project `.mulgae/config.yaml` files, mutating `~/.haepari*`, or cutting an official `mulgae` release. Member-Epic development and Tier-2 leave `~/.aquarium/status.yaml` and installed four-host plugins untouched (a Podway-active `$aquarium:initiative-commander` run uses only its authorized isolated `~/.aquarium/initiative_podways/INIT-002/` `DIRWS` slot per `ADR-0016` Decision 1, which is skipped completely under Podway opt-out).

## 1. Goal, Scope, and Non-Goals

**Goal:** Eliminate reviewer over-verification, uncalibrated `high+` / `partially_met` false positives, multi-round re-review churn, duplicate-ledger and duplicate-benchmark multi-role friction, and disputed Mulgae CI deadlocks end-to-end across **`irootkernel/mulgae`** (`mulgae:EPIC-023`) and **`irootkernel/aquarium`** (`aquarium:EPIC-064`), validating the committed `mulgae` candidate directly against Aquarium's updated review contracts via an isolated `/tmp` development binary in Tier-2 before closing both Epics.

**In Scope:**
- **`mulgae:EPIC-023` (`TASK-121` -> `TASK-122` in `irootkernel/mulgae`):** Calibrate embedded live-review prompts (`live-review/common.v1.txt`, `root-review/output-provider-review-wire.v1.txt:17`, `assets/roles.yaml`, `live-review/requirements.v1.txt`), regenerate `CHECKSUMS.sha256` idempotently, reconcile Mulgae canonical specs and `CHANGELOG.md` (`v0.1.29 - Unreleased`), and pass Mulgae's deterministic Tier-1 gates (including `resume_objective_mismatch` and `resume_policy_changed` verification in `./internal/app/reviewrun`).
- **`aquarium:EPIC-064` (`TASK-310` -> `TASK-311` -> `TASK-312` -> `TASK-313` in `irootkernel/aquarium`, tracked in [`docs/roadmap/README.md`](../roadmap/README.md#epic-064-enforce-proportional-review-scope-anti-oververification-guardrails-and-coordinator-triage-across-herdr-subagent-and-mulgae-reviews)):** Ship the route-differentiated Reviewer Reporting & Re-Review Block in dispatched prompts (`herdr-review`, `herdr-review-repeat`, `subagent-review`, Claude `subagent-reviewer.md`), the Single-Ledger Role Pipeline (`CO` initial Ledger without duplicate 3-step benchmarking -> report-only `TE`/`EE` confirmation -> `TO`/`EX` single 3-step optimal solution benchmark & checks -> `CO` product inspection, tie-breaking, effective priority / `Low` dispositions, and Decisions), `LintObjective`-safe `mulgae-review` Brief clauses with quote sanitization, the Podway `v3` in-Group `fix-and-review` Disputed Native CI / Verdict Escape Hatch qualified in `tests/podway_runtime_qualification.py` (Tier-1), and canonical Aquarium spec + [`TODO-UNIFIED-21-SKILL-AND-DEMOLITION-SPEC.md`](../todo/TODO-UNIFIED-21-SKILL-AND-DEMOLITION-SPEC.md) §1.5 synchronization.
- **Tier-2 Cross-Project Dev-Binary E2E:** Build `<scratch>/bin/mulgae` from `mulgae:EPIC-023`'s committed `HEAD` and verify Aquarium's `mulgae-review` Brief admission, quote sanitization, and 2-fixture recall/noise/rebuttal behavior via session-scoped CLI `PATH` binding alongside `subagent-review` and `herdr-review`.

**Non-Goals:**
- Flattening `mulgae-review`, `subagent-review`, and `herdr-review` (`+ herdr-review-repeat`) into identical workflows or weakening genuine defect, omission, or contract-contradiction recall.
- Mutating any of Aquarium's `23` shipped Podway `v3` YAML files, `9` reusable JSON files, or Mulgae's JSON wire schemas and `LintObjective` deterministic conflict classes.
- Cutting or globally installing `mulgae v0.1.29` on the host (`~/.local/bin/mulgae`), editing host MCP or repository `.mulgae/config.yaml` files, mutating `~/.aquarium/status.yaml` or installed four-host plugins, or raising Aquarium's shipped `mulgae >= v0.1.28` (`0.1.x`) minimum floor before `mulgae v0.1.29` is officially released.

## 2. Delivery Map & Predecessor Baseline Pins

| Repository | Role in `INIT-002` | Canonical Roadmap & Member Epic | Branch & Predecessor Baseline Pin | Host Production Pin (`ADR-0008`) |
| --- | --- | --- | --- | --- |
| `irootkernel/mulgae` | Producer (embedded live-review prompt calibration & dev binary source) | `mulgae/docs/roadmap/README.md` — `mulgae:EPIC-023` (`TASK-121`–`TASK-122`) | `main` @ `fdd97c370848cba26d53fe23abe2feae6a41a930` (`EPIC-023` registration commit atop predecessor `mulgae:EPIC-022` @ `f7032f490c7ca34f9421efde1ad66be18ef5f466`) | `~/.local/bin/mulgae` (`v0.1.28`), `$use-mulgae`, and repo `.mulgae/config.yaml` untouched; `v0.1.29` release binary deferred to release gate |
| `irootkernel/aquarium` | Hub & Consumer (`herdr`/`subagent`/`mulgae` review skills, single-ledger triage, Podway `v3` escape hatch) | [`docs/roadmap/README.md`](../roadmap/README.md) — [`EPIC-064`](../roadmap/README.md#epic-064-enforce-proportional-review-scope-anti-oververification-guardrails-and-coordinator-triage-across-herdr-subagent-and-mulgae-reviews) (`TASK-310`–`TASK-313`) | `main` (predecessor `aquarium:EPIC-063` @ `492fcbc43a38a469eadb7f7704f24e2bcd1525ea`; pre-`execute` `HEAD` is the `INIT-002`/`EPIC-064` registration commit atop it) | Installed four-host plugins, `~/.aquarium/status.yaml`, and `mulgae >= v0.1.28` (`0.1.x`) floor untouched (`DIRWS` isolated at `~/.aquarium/initiative_podways/INIT-002/` when Podway is active) |

**External read-only pins:** Official `Podway v0.2.20` (`PODWAY_BIN` per `TESTING.md` for `TASK-312` Tier-1 disposable `/tmp` runtime qualification) and official `Haepari v0.1.2` (launched only against an isolated `<scratch>/haepari-home` `HAEPARI_HOME` during live Tier-2 `mulgae` dev-binary execution, keeping `~/.haepari*` untouched).

## 3. Stage / Wave DAG & Pre-Start Design Verification

> Semicolon-separated entries (`;`) denote cross-repository parallel-eligible execution across distinct Git checkouts. Both child Epics pause in **`In Review` pre-Validation** (`cross-project-e2e.md` §2) until Tier-2 dev-binary E2E passes.

```text
[non-member predecessors]
  mulgae:EPIC-022 (f7032f49) + aquarium:EPIC-063 (492fcbc4)
  (plus committed EPIC-023 and INIT-002/EPIC-064 roadmap/SOT registrations before Commander execute)
        |
        v
Stage 1 (Parallel Distinct-Repo Wave):
  mulgae:EPIC-023 (TASK-121 -> TASK-122) ; aquarium:EPIC-064 (TASK-310 -> TASK-311 -> TASK-312 -> TASK-313)
        |   (both held In Review pre-Validation after Tier-1 passes, including
        |    mulgae reviewrun resume guards and aquarium podway_runtime_qualification.py)
        v
Tier-2 Cross-Project Dev-Binary E2E (S1 & S2 + Absence/Busy/Incompatibility Checks)
  (<scratch>/bin/mulgae built from committed mulgae:EPIC-023 HEAD + aquarium EPIC-064 skills/Briefs;
   reuses passing Tier-1 podway_runtime_qualification.py & reviewrun evidence by exact SHA;
   owning-repo pre-validation-remediation on any cross-repo defect)
        |
        v
Post-Tier-2 Child Epic Validation & Master Final Closeout
  (mulgae:EPIC-023 Validation/Closeout + aquarium:EPIC-064 Validation/Closeout + INIT-002 Completed)
```

### Pre-Start Design Verification Table (`D1`–`D4`)

| ID | Contract Check | Owning Sources | Gate Placement |
| --- | --- | --- | --- |
| `D1` | Mulgae live severity and requirement verdicts are fixed in live-loaded templates (`live-review/common.v1.txt`, `root-review/output-provider-review-wire.v1.txt:17`, `assets/roles.yaml`, `live-review/requirements.v1.txt`) without changing `mulgae-provider-review-output.v1`/`v3` JSON schemas | `mulgae` (`templates.go`, `live_template.go`) | Resolved pre-`Stage 1` |
| `D2` | Aquarium's `<= 500`-byte single-line `mulgae-review` focus clauses and sanitized `"..."` `Previous finding responses` excerpts respect `common.v1.txt:9` (`--objective` narrows focus only), `parser.go:1582-1583` (`<= 12,000` B single-line), and `objective.go:259-277` quote-pairing rules | `mulgae` + `aquarium` (`TASK-312`) | Resolved pre-`Stage 1`; verified in Tier-2 `S1` |
| `D3` | Aquarium keeps shipped `mulgae >= v0.1.28` (`0.1.x`) floor so `audit_tool_adoption.py --mode baseline` passes against stable host state while Tier-2 `S2` binds `<scratch>/bin/mulgae` via session-scoped CLI `PATH` | `aquarium` (`ADR-0008`, `TASK-312`, `TASK-313`) | Enforced across Tier-1 & Tier-2 |
| `D4` | All `23` Podway `v3` YAMLs and `9` reusable JSONs stay 100% byte-identical; `TASK-312` fail-closed Tier-1 qualification documents any unverified managed route-switch branch rather than mutating `v3` procedures | `aquarium` (`TASK-312`) | Verified in `aquarium` Tier-1 & reused by exact SHA |

## 4. Verification Environment, Lane Separation, and Declared Live-Provider Home Exception

- **Tier-1 (Automated Per-Repository Lane):**
  - `irootkernel/mulgae`: `make test-offline` (including `./internal/app/reviewrun` deterministic verification of `resume_objective_mismatch` and `resume_policy_changed` against partial-coverage parent-run fixtures) and `make test-release`, plus double-idempotent `./dev go generate ./internal/app/init && ./dev go generate ./internal/builtin`, `./dev go vet ./...`, `golangci-lint`, `./dev gofmt`, and `git diff --check`.
  - `irootkernel/aquarium`: `make test`, 3-layer `pytest -m "not legacy_v01_adaptive"`, disposable `/tmp` Podway `v0.2.20` runtime qualification (`tests/podway_runtime_qualification.py` under Master's disposable native-test authority per `TESTING.md`, verifying zero-diff next-ordinal `switch-route` and `waived` receipts on in-Group `fix-and-review`), `inspect_docs.py` (`conforming`, `0` findings), `audit_tool_adoption.py --mode baseline` (`status == "ok"`), `AQUARIUM_VALIDATE_NATIVE_CLIS=1 ruby tests/validate.rb`, and `git --no-pager diff --check`.
  - **Exact-SHA Tier-1 reuse (`cross-project-e2e.md` §1):** Passing Tier-1 results (including `tests/podway_runtime_qualification.py` and Mulgae `./internal/app/reviewrun` resume-guard proof) are reused across Tier-2 when candidate tree SHA, dependency revisions/digests, exact command, and execution environment are unchanged.
- **Tier-2 (Cross-Project Dev-Binary E2E Lane — `Demo-E2E`):**
  - Create a short mode-`0700` scratch root `<scratch>` under `TMPDIR` (keeping all Darwin UDS socket paths `< 103` bytes per `ADR-0018`).
  - Build the `mulgae` candidate binary from `mulgae:EPIC-023`'s committed `HEAD` into `<scratch>/bin/mulgae` via `./dev go build -trimpath -ldflags "-X main.buildVersion=v0.1.29-dev -X main.buildRevision=<mulgae_head_sha>"`.
  - **Execution-free `S1` isolation:** `mulgae review --preflight` opens neither the reviewer home nor provider accounts (`mulgae/internal/composition/review.go:132-149`) and performs zero operator-home writes (resolving protected-home deny boundaries read-only per `review.go:140` and `live_source.go:275-285, 335-336`).
  - **Declared live-provider operator-home exception for `S2` (matching `mulgae/Makefile:132-148` `make test-e2e`):** Because Mulgae production binaries bind the OS account home (`mulgae/internal/adapters/environment/native_user.go:15-28`; `buildNativeHomeOverride` supports fake-provider fixtures only and cannot access real ZCode/Grok credentials), the **live Mulgae leg of `S2` runs under the real operator home (`~/.mulgae/home` and host provider credentials) strictly under Master's explicit execution-time live-provider authorization**. Host isolation is enforced on every other plane: `~/.local/bin/mulgae`, `$use-mulgae`, host MCP server configurations, `~/.haepari*` (isolated via `HAEPARI_HOME="<scratch>/haepari-home"`), `~/.aquarium/status.yaml`, and tracked repository `.mulgae/config.yaml` files remain completely untouched, and all reviewed Git targets plus `.mulgae/` run publications exist solely inside `<scratch>/fixture-*` directories removed at teardown.
  - **Session-scoped CLI transport binding (`S2`):** Because installed `$use-mulgae` defaults to an attached host `v0.1.28` MCP server when present (`use-mulgae/SKILL.md:10-12`), `S2` explicitly selects the **CLI transport with `<scratch>/bin` prepended first on that session's `PATH` (`PATH="<scratch>/bin:$PATH"`)** without altering host MCP settings, and records `<scratch>/bin/mulgae version --json` (`version == "v0.1.29-dev"`, `mulgae/internal/entrypoint/mulgae/version.go:13-37`), the binary SHA-256 digest, and the published live run's `build_version` and `build_commit` fields (`mulgae/internal/artifactwire/publication_ordinary.go:73-77`) in the Tier-2 evidence summary.

## 5. Acceptance Criteria, Numbered E2E Scenarios, and Negative/Busy Checks

- **`S1` (Cross-Repo Objective Preflight Admission & Quote Sanitization):** Against `<scratch>/bin/mulgae` on a disposable `<scratch>/fixture-preflight` Git repo, run `mulgae review --stage --preflight --objective "<filled_brief>" --output json` for `ordinal 1` (`change` and `completion` with `--requirements`) and `ordinal 2` (carrying `Previous finding responses` whose double-quoted `"..."` excerpts strip internal `"` and avoid leading `'`), confirming `Accepted` admission (`0` `LintObjective` diagnostics) and verifying `<scratch>/bin/mulgae version --json` (`version == "v0.1.29-dev"`) alongside the Tier-2 handoff's committed `mulgae:EPIC-023` `HEAD` SHA and binary SHA-256 digest (while relying on `mulgae:EPIC-023` Tier-1 `./internal/app/reviewrun` exact-SHA evidence for partial-parent `resume_objective_mismatch` and `resume_policy_changed` enforcement).
- **`S2` (2-Fixture Recall, Proportional Noise Suppression, & Wrong-Rebuttal Discrimination Across Routes):** On two disposable `<scratch>/fixture-{1,2}` Git repos — **Fixture 1** (seeded un-specced wrong-result bug + cross-file Markdown contract contradiction/omission) and **Fixture 2** (caller-guarded internal helpers + `Previous finding responses` carrying one valid `non-goal`/caller-guard rebuttal and one wrong rebuttal on a real bug) — verify `subagent-review`, `herdr-review`, and `mulgae-review` (executed via session-scoped CLI `PATH="<scratch>/bin:$PATH"` against isolated `HAEPARI_HOME="<scratch>/haepari-home"` under Master's live-provider authorization, verifying `<scratch>/bin/mulgae version --json` `"v0.1.29-dev"` and the published live run's `build_version` and `build_commit` matching `mulgae:EPIC-023`'s committed `HEAD` SHA):
  - Fixture 1 reports both genuine defects at calibrated severity.
  - Fixture 2 avoids `high+` false-positive CI-blocking inflation on caller-guarded helpers, keeps the validly rebutted item omitted/withdrawn, and rejects the wrong rebuttal so the real bug remains reported.
- **Negative, security, privacy, absence, busy, and incompatibility checks:**
  - *Security / `LintObjective` boundary:* An unsanitized unquoted override phrase in `--objective` fails closed at `--preflight` (`instruction_override` / `authority_conflict`), proving trust boundaries remain intact.
  - *Absence:* Invoking live `<scratch>/bin/mulgae review` with `HAEPARI_HOME` pointing to an unstarted/missing isolated controller root fails closed before provider execution (while `--preflight` remains controller-free).
  - *Busy:* Capacity-1 `mulgae-review` lock contention against an occupied grant in isolated `HAEPARI_HOME="<scratch>/haepari-home"` fails closed or awaits cleanly within bounded timeout without corrupting fixture state.
  - *Incompatibility:* Malformed `--requirements` input or unsupported source symlink/conflict selection fails closed at admission before provider launch.
  - *Privacy & mandatory teardown (`artifact-cleanup.md`):* Confirm zero host credential/path leakage into tracked repository files, record and tear down any isolated `<scratch>/haepari-home` controller PID/socket/lock (`ESRCH` confirmed), remove `<scratch>`, verify `git status --porcelain` in both repositories, and report cleanup outcomes separately from scenario pass/fail verdicts.

## 6. Cross-Project Collaboration & Handoff Contract

- Recommend **Level-1 Initiative Channel** default during `$aquarium:initiative-commander` execution (with Direct Local Read for Phase 0 discovery, inactive lookups, or explicit Podway/Sorage opt-out per [`sorage-collaboration.md`](../../plugins/aquarium/references/sorage-collaboration.md)).
- Handoff from `mulgae:EPIC-023` into Tier-2 records exact committed `mulgae` `HEAD` SHA, built `<scratch>/bin/mulgae` SHA-256 digest and `mulgae version --json` (`version == "v0.1.29-dev"`) identity, `CHECKSUMS.sha256` tree digest, and Tier-1 pass summary. If Tier-2 `S1`/`S2` uncovers a prompt or Brief mismatch, Commander triages ownership and dispatches `pre-validation-remediation` into the owning pre-Validation Epic (`mulgae:EPIC-023` or `aquarium:EPIC-064`) rather than hand-patching across repositories.

## 7. Evidence, Carryover, and Progress Log

- **Carried forward as `live-unverified` at `INIT-002` closeout:** Official `mulgae v0.1.29` release tagging, UTM macOS guest release packaging (`test/vm`), global `~/.local/bin/mulgae` and `$use-mulgae` installation, non-exercised provider release matrices (`make test-grok` / `make test-mcp-clients` if not explicitly authorized during Tier-2), and raising Aquarium's minimum `mulgae` floor above `v0.1.28` remain owned by the separate `mulgae v0.1.29` release gate and subsequent `$aquarium:tool-adoption` pass.

### Progress Log

| Date | Milestone / Event | Recorded By | Notes |
| --- | --- | --- | --- |
| `2026-12-21` | `INIT-002` Execution SOT authored and registered (`Planned`) | Design session (with Master) | Paired `mulgae:EPIC-023` (`TASK-121`–`TASK-122`, starting `HEAD` `fdd97c37` atop predecessor `f7032f49`) and `aquarium:EPIC-064` (`TASK-310`–`TASK-313`, predecessor `492fcbc4`) with Tier-2 session-scoped `/tmp` dev-binary verification (`S1`–`S2`) and declared live-provider operator-home exception. |
| `2026-12-22` | `INIT-002` Completed & Closed (`mulgae:EPIC-023` `2db6828f`, `aquarium:EPIC-064` `cfc752e9`) | Initiative Coordinator (Master acceptance) | Completed `mulgae:EPIC-023` (`bca78f79`–`6fae488e` Tier-1 `make test-offline`/`make test-release` PASS, closeout `2db6828f`), `aquarium:EPIC-064` (`63abf596`–`51738f65` `make test` 8,319 passed / Podway `v0.2.20` qualification 15/15 PASS, closeout `cfc752e9` retiring temporary dossier), and Tier-2 `/tmp` dev-binary E2E (`v0.1.29-dev` `sha256:7d6ad12c...`: `S1` 3/3 PASS, `S2` Fixture 1/2 calibrated recall/noise/rebuttal PASS, 5/5 negative checks fail-closed, teardown verified). Pre-existing sporadic `mulgae` `DF-037` (`TestE2EZCodeIndexRequirementsInheritSessionSettings`) confirmed non-regression (reproduced PASS on `6fae488e`) and left for separate test-suite overhaul; `v0.1.29` release/UTM/install remain `live-unverified` per §7. |
