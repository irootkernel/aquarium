# Tier-1 Gates, Pre-Validation Hold, Tier-2 Cross-Project E2E, and Closeout

This reference defines the verification, pre-Validation holding, cross-project E2E, owning-repo remediation, and final closeout sequence for [initiative-commander](../SKILL.md).

## 1. Tier-1 Per-Epic Full-Test Gate and Exact-SHA Reuse

Every participating child Epic MUST pass its owning repository's full Tier-1 verification gate before Commander admits that Epic into Tier-2 cross-project E2E (on `aquarium-test-contract/v2` repositories, require mandatory outer-layer `$use-gaori` `full` and `deploy` per [gaori-integration.md](../../../references/gaori-integration.md#three-tier-v2-lifecycle-gate-matrix)):

- **Required Tier-1 evidence:** Exact check command(s), exit code `0`, candidate repository tree SHA (or committed `HEAD` SHA), relevant dependency revisions/digests (including upstream producer commits or pinned binaries), and execution environment facts.
- **Dependency-aware exact-SHA reuse:** Reuse a prior passing Tier-1 result **only** when all four invariants are verifiably unchanged (aligned with [host-runtime-adapter.md](../../../references/host-runtime-adapter.md#whole-candidate-gate-reuse-vs-bounded-delta-slice-check-reuse) and [adaptive-execution.md](../../../references/adaptive-execution.md#reuse-verification-evidence)):
  1. Exact candidate repository tree SHA,
  2. Relevant dependency revisions and artifact digests,
  3. Exact check command and arguments, and
  4. Execution environment (toolchain, required environment variables, `cwd`, and platform).
- If any of the four invariants changed — including an upstream producer repository advancing its commit SHA or a pinned binary digest changing — rerun the affected Tier-1 suite fresh. Never reuse a failed, incomplete, or `unknown`-dependency run.

## 2. Pre-Validation `In Review` Child Hold

Do **NOT** run child Epic Validation or final child Epic closeout before Tier-2 cross-project E2E passes. Instead, hold each implementation-complete child Epic in **`In Review` strictly BEFORE starting Epic Validation**:

1. **All member Tasks committed:** Every planned member Task in the child Epic is implemented, reviewed, verified, and committed cleanly in its owning repository's Git history.
2. **Final member-Task Goal settlement:**
   - **Podway-active path:** The child Epic's final member-Task Goal Podway session reaches `completed` and records its verified `handed_off` terminal disposition (pinning the exact final Task commit SHA per [podway-integration.md](../../../references/podway-integration.md#finalize-before-reporting-completion)), and is left **unarchived** so the next approved eligible `start` automatically archives it per [adaptive-execution.md](../../../references/adaptive-execution.md). Because no Validation session is running in `<repo>/.podway/`, any subsequent Epic in the same repository (for example Stage 3 follow-on work in the same repo) can start cleanly without deadlocking the `.podway/` slot.
   - **Podway opt-out parity:** When Podway is explicitly opted out, zero Podway sessions exist; settle the pre-Validation hold from Master approval records, exact committed member-Task SHAs, verification results, and ordinary handoff records without requiring a Podway session ID or terminal disposition.
3. **Tier-1 gate recorded:** Record the child Epic's verified Tier-1 pass, final member-Task commit SHA, and — on the Podway-active path only — disposed Goal session identity and `handed_off` disposition in Commander's `DIRWS` runtime metadata (or ordinary opt-out handoff records under Podway opt-out) before advancing to dependent stages or Tier-2.

## 3. Tier-2 Isolated Cross-Project E2E Verification

Once all required participating Epics reach their pre-Validation `In Review` hold with passing Tier-1 gates, Commander executes Tier-2 cross-project E2E verification defined in [initiative-sot.md](initiative-sot.md):

- **Strict lane separation:** Keep automated test lanes strictly separate from isolated demo/manual E2E lanes (`Demo` / `Demo-E2E` vs. `Canary` / `Production`). Run Tier-2 strictly inside an isolated environment (disposable temp homes, dedicated non-colliding ports, pinned real builds vs. explicitly declared fakes). **NEVER** mutate live user state, host configs, user tool homes, or production services.
- **Scenario and negative coverage:** Execute and verify:
  - All numbered happy-path cross-repo scenarios (`S1..Sn`),
  - Negative, security, and privacy checks (unauthorized/invalid inputs, boundary enforcement, secret/PII redaction), and
  - Absence, busy, and incompatibility states (missing tools/services, occupied ports/locks, incompatible versions/schemas).
- **Service PID/log lifecycle and mandatory cleanup ([artifact-cleanup.md](../../../references/artifact-cleanup.md)):**
  - Record every started background service's PID, bound port, isolated data/home directory, and log location before exercising scenarios.
  - Tear down all started processes, confirm port release and process exit (including descendant process groups), and remove owned disposable test/demo directories, cross-stage artifacts retained specifically for Tier-2 (such as Stage 1 dev binaries or fixtures whose retention end condition is Tier-2 completion), and disposable Sorage local staging files immediately after collecting bounded diagnostics.
  - Report cleanup outcomes **separately** from Tier-2 scenario pass/fail verdicts: a passing scenario never proves cleanup, and unresolved cleanup leftovers block post-Tier-2 child Validation and closeout until resolved.
- **Explicit `unverified` / `live-unverified` carryover:** Any environment, external integration, or live production/canary behavior outside the isolated Tier-2 lane MUST be recorded explicitly as `unverified` or `live-unverified` carryover — never silently omitted or promoted to `passed`.

## 4. Owning-Repo Defect Triage and `pre-validation-remediation`

When Tier-2 E2E exposes a cross-repository integration defect:

1. **Triage ownership — never hand-patch across repos:** Commander inspects failure evidence, identifies the owning repository and child Epic responsible for the defect, and **NEVER** edits product code directly across repositories.
2. **Escalate scope changes:** If fixing the defect requires changing the Initiative SOT, adding unapproved repositories, or altering cross-repo contracts beyond the approved envelope, stop and escalate to Master first.
3. **Dispatch scoped remediation into the owning child Epic:** Within the approved envelope, dispatch scoped remediation into the owning child Epic (still held `In Review` pre-Validation) under an explicit correction grant. The owning child Coordinator delegates diagnosis and repair to `TO`, completes required review and commit, and settles the remediation cleanly: on the **Podway-active path**, via the existing **`pre-validation-remediation` Goal** finalized with `completed` + `handed_off` disposition; under **Podway opt-out parity**, via the same scoped review, exact remediation commit SHA, verification results, and ordinary handoff records with zero Podway session operations.
4. **Re-verify Tier-1 and affected Tier-2:**
   - Re-run Tier-1 in the remediated repository (and in any downstream dependent repository whose dependency SHA or pinned binary digest changed, honoring Section 1's four-invariant reuse rule).
   - Re-run all Tier-2 scenarios affected by the defect (plus full Tier-2 when shared contracts or startup paths changed), remove any disposable remediation reproducers and stale scratch/binary outputs from the superseded round under [artifact-cleanup.md](../../../references/artifact-cleanup.md), and verify clean teardown again.

## 5. Post-Tier-2 Child Validation, Master Acceptance, and Closeout

Only after Tier-2 E2E passes cleanly with verified teardown and zero open defects:

1. **Run child Epic Validation per participating Epic:**
   - **Podway-active direct-start path (last approved member matches current live cursor):** When the repository's current live workspace session still matches this Epic's last approved member Task's disposed `handed_off` Goal session, the child Epic's Validation `start` archives that session directly under the approved Validation envelope.
   - **Podway-active archived-predecessor path (last approved member already archived):** Whenever this Epic's last approved member Task's Goal session no longer matches the current live workspace cursor — whether because another Epic executed in the same repository in between or because a `pre-validation-remediation` Goal for an earlier Task archived that session — Validation `start` admits from this Epic's **pinned archived terminal session, `handed_off` disposition, and verified commit proof** while preserving both the archived last-member proof and the separate remediation record without losing audit continuity.
   - **Podway opt-out parity:** When Podway is explicitly opted out, zero Podway sessions exist; child Epic Validation runs directly from Master approval records, exact committed member-Task and remediation SHAs, Tier-1/Tier-2 verification results, and ordinary handoff records without requiring any Podway session ID, disposition, or archive proof.
2. **Escalate child Epic final closeouts to Master (`source == "user"`):** For each participating child Epic, present the exact Validation summary, commit SHAs, plan path, and `plan_sha256` to Master. Deliver Master's `source == "user"` final acceptance and closeout decision directly in the child session OR via verbatim Master-response relay with explicit provenance ([commander-orchestration.md](commander-orchestration.md#2-upfront-envelope-vs-mandatory-master-escalations-v1-non-breaking)).
3. **Verify Level-2-before-Level-1 pane teardown:** Confirm every child's Level-2 Squad/reviewer panes are settled and closed before closing each Level-1 child Coordinator pane.
4. **Obtain Master's final Initiative acceptance (`master-final-acceptance` & `closeout`):**
   - Present per-repository final commit SHAs, child Epic closeout outcomes, Tier-1 and Tier-2 evidence summaries, cleanup verification status, and explicit `unverified`/`live-unverified` carryover.
   - Obtain Master's final Initiative acceptance plus separate explicit grants for:
     - Promoting remaining durable Initiative content, `Next Initiative Handoff`, and `unverified`/`live-unverified` carryover, inventorying and updating canonical backlinks, updating `initiatives/README.md` (`Completed` row preserved for monotonic ID reservation with `Detail SOT` replaced by `Canonical Outcomes` links), and **deleting the retired `INIT-NNN-<slug>.md` dossier** under Master's explicit destructive/deletion grant (or retaining it and synchronizing its legacy status header after `initiatives/README.md` under a declared `legacy-adopt` retention policy per [initiative-sot.md](initiative-sot.md#6-initiative-dossier-closeout-canonical-promotion-and-retirement)), committed via [task-commit](../../task-commit/SKILL.md) under [commit-attribution.md](../../../references/commit-attribution.md),
     - Any remote `git push`, PR, tag, or release action,
     - Post-closeout `$use-podway` `workspace remove` of the selected Initiative `DIRWS` workspace's `.podway/` tree (`~/.aquarium/initiative_podways/<INITIATIVE_ID>/.podway/`) after verifying exact workspace root and workspace UUID (preserving sibling Initiatives and any files outside `.podway/`), and
     - Post-removal cleanup of Commander-owned non-`.podway/` runtime metadata/staging files inside `~/.aquarium/initiative_podways/<INITIATIVE_ID>/` and removal of the empty `<INITIATIVE_ID>/` directory once `.podway/` removal succeeds and zero unrelated files remain.
5. **Finalize `DIRWS` session:** Complete `closeout`, verify `completed` lifecycle and conservative terminal disposition (`handed_off` or `not_required` per [podway-integration.md](../../../references/podway-integration.md#record-terminal-disposition-conservatively)), and perform **caller-owned post-closeout `archive` outside the `closeout` node** (skipped cleanly under Podway opt-out).
