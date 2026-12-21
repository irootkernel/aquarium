# Confirmation Admission, Verdict Convergence, and Reporting

Read this reference before admitting `confirmation` mode, freezing a full-pass confirmation record, settling a confirmation run, classifying or reporting findings, or handling post-QA remediation and user confirmation stops.

## Select Full or Confirmation Mode

Use `full` mode unless the enclosing release workflow supplies a confirmation manifest under `/tmp` that records all of the following exact facts:

- the intended version, explicit baseline mode, previous release and baseline SHA (both null for a first release), current candidate SHA, and previous full-pass candidate SHA;
- the retained previous evidence root and the non-empty remediation commit range ending at the current candidate;
- the frozen cluster and scenario matrix from the previous full pass, including every stable cluster and scenario identifier, its Design Gate or release-delta source, command or inspection procedure, controlled environment, expected and previous observed outcomes, and retained evidence location;
- every verified finding reproduction scenario, every source surface changed by remediation, and the mapping from each changed surface to one or more retained scenarios or finding reproductions;
- `confirmation_attempt: 1`, with evidence that no earlier confirmation pass was started for this full-pass candidate and remediation range.

Before accepting `confirmation`, reconcile the manifest's complete frozen inventory against the authoritative full-pass confirmation record retained beneath the previous evidence root. Require the exact same set of cluster and scenario identifiers, cluster assignments, sources, procedures, controlled environments, expected and previous observed outcomes, and retained evidence locations.

A missing, extra, reassigned, or altered entry makes the result `INCOMPLETE`; never accept a manifest reconstructed from only the remediation diff, findings, or selected scenarios.

Reject `confirmation` as `INCOMPLETE` if that exact reconciliation, the manifest, retained evidence, exact Git objects, ancestry, remediation range, or one-attempt fact cannot be established. The confirmation candidate must still satisfy the clean and unambiguous committed-`main` rules in [SKILL.md](../SKILL.md). A confirmation manifest is disposable workflow evidence, never repository authority; do not copy its date, intermediate candidate SHA, or evidence path into repository documentation.

In `full` mode, follow every phase in [SKILL.md](../SKILL.md) and [delta-and-disposables.md](delta-and-disposables.md) and explore the complete Design Gate and release-delta matrices. In `confirmation` mode, do not rebuild or broaden those matrices. Preserve the project-derived cluster boundaries and scenario inventory from the frozen previous full-pass matrix, and dispatch fresh executors for every retained cluster.

Do not admit confirmation from prose or a hand-copied manifest. Resolve this skill's directory and run `<skill-directory>/scripts/manage_release_qa.py begin-confirmation --input <begin.json>` before dispatch. The helper validates the canonical record and manifest, Git ancestry, exact clean local-main candidate, physical evidence roots, and atomically creates the sole claim. Preserve the returned claim path and digest; `finish-confirmation` requires both.

Before a settlement admission exists, an identical repeated begin verifies the existing artifact and returns the same successful claim receipt for recovery without replacing it. Once an admission exists, begin fails with `confirmation_already_started` so it cannot authorize another executor dispatch. A conflicting claim is invalid. Any nonzero result is `INCOMPLETE` and starts no executor.

For each cluster, rerun every retained scenario and every verified finding reproduction. Require every remediation-changed surface to map to at least one retained scenario or finding reproduction, and return `INCOMPLETE` when that mapping or its evidence is missing because confirmation cannot add new coverage.

Existing tests and validators remain prohibited as release-delta scenario evidence; the active Design Gate exception still applies during confirmation, including unchanged gates. Capture the same command, controlled environment, outcome, resulting files, executor identity, and source-repository status required for a full pass, but write all new evidence beneath a fresh confirmation evidence root.

Follow [confirmation-bindings.md](confirmation-bindings.md) for fresh fixture paths, candidate identity and declared native helper roots. Preserve the frozen record, manifest and scenario conditions. Capture actual commands, environments and fresh executor identity in the new evidence.

Confirmation is a fixed verification pass, not a new edge-case search. Do not invent additional inputs, variants, paths, or scenarios beyond the frozen matrix and verified finding reproductions. Do not turn a limitation that the candidate publicly documents and the previous full pass accepted into a release blocker. A directly observed failure of a retained scenario remains a finding; this restriction only forbids expanding the scenario inventory.

Confirmation may run exactly once after one full pass and its bounded remediation. It returns `PASS` only when every retained scenario succeeds and no evidence gap remains. On `FINDINGS` or `INCOMPLETE`, stop the release without remediation, another confirmation, or another automatic full pass.

Route any additional same-family hardening or newly discovered edge case to a separately authorized change, or require an explicit user risk-acceptance decision outside release QA. A confirmation `PASS` ends release QA for that candidate; do not run another release-qa pass before the already-authorized release gate.

## Report and Enforce the Convergence Boundary

Choose one overall result in this order across both matrices:

1. `INCOMPLETE` when any required release fact, active-gate execution or evidence, delta scenario, fresh-executor result, or safe execution prerequisite is missing, even when verified findings also exist.
2. `FINDINGS` when both applicable matrices are complete and at least one verified active-gate or release-delta defect remains.
3. `PASS` only when the active Design Gate matrix, when enrolled, and the release-delta matrix are both complete and no verified defect remains.

Unresolved disposable-output cleanup makes the workflow `INCOMPLETE`. Report it separately from scenario outcomes and the helper's calculated record verdict; cleanup does not authorize another QA pass.

### Freeze Full-Pass Evidence

In `full` mode, store beneath the retained evidence root and return an authoritative frozen confirmation record containing the exact cluster decomposition and every stable cluster and scenario identifier, source matrix, procedure, controlled environment, expected and observed outcomes, and retained evidence location. This record, not a later reconstruction, is the inventory authority for any permitted confirmation pass.

Before reporting the full verdict or applying remediation, run `<skill-directory>/scripts/manage_release_qa.py freeze-full --input <full-pass.json> --output <evidence-root>/confirmation-record.json`. The closed `aquarium-release-qa-full-pass/v2` input supplies the explicit baseline mode, every executor result, the exact ordered commit matrix, every changed-path surface mapping (every current path for a first release), Design Gate state, `active_design_gates`, and `design_gate_matrix`. The helper checks inventory and reference consistency; the coordinator remains responsible for complete registry discovery and the truth of execution evidence.

Older full-pass inputs, records, and manifests are not admitted by these schemas. Keep their evidence intact and request an authorized new full pass when needed; do not upgrade a frozen record by inventing baseline or Gate evidence.

A nonzero result makes the pass `INCOMPLETE`; never reconstruct the record after remediation. The helper computes `INCOMPLETE` before `FINDINGS` before `PASS`, writes the create-once canonical `aquarium-release-qa-confirmation-record/v3` with private permissions, and freezes even a complete `FINDINGS` pass.

### Settle Confirmation Evidence

After an admitted confirmation finishes, run `<skill-directory>/scripts/manage_release_qa.py finish-confirmation --input <finish.json> --output <confirmation-root>/confirmation-result.json`.

It authenticates the matching claim path and digest before consuming the attempt, then creates one claim-keyed `aquarium-release-qa-confirmation-settlement-admission/v1` artifact that freezes the canonical finish request and submitted evidence digests. Validation reads each cluster once, verifies that byte sequence against the admission, and uses those verified bytes to compute the terminal verdict.

It requires every retained cluster and stable scenario ID exactly once with no extras, independent of scenario array order, plus each exact frozen finding-to-scenario pair, fresh in-root evidence, and the unchanged clean candidate.

Physical output normalization resolves the parent once, rejects empty, dot, and parent-directory basenames, applies a 240-byte limit to the terminal basename, and reserves the admission filename without case sensitivity so the terminal path cannot alias its admission artifact.

The admission converges on one create-once `aquarium-release-qa-confirmation-result/v2` terminal record with `PASS`, `FINDINGS`, `INCOMPLETE`, or `REJECTED`. A rejected admitted submission consumes the claim. A changed request or divergent concurrent contender receives `settlement_pending` while the admitted request has no terminal record and `settlement_replay` after settlement; neither can replace the admission or terminal record.

An exact retry must reuse the admitted `--output`. For a terminal result without a diagnostic, it verifies the retained admitted evidence and independently derives the clusters and verdict before returning the result as-is. Changed or missing evidence, or a result that differs from those derived values, returns `result_invalid` without replacing the admission or terminal record. Diagnostic terminal results preserve the recorded rejection or evidence-change outcome. Before a terminal exists, an exact retry may resume an interrupted settlement only while every admitted evidence byte remains unchanged and its freshly derived snapshot still matches the admission; unavailable or changed bytes settle as `INCOMPLETE`, while a fresh snapshot that conflicts with the canonical admission settles as `REJECTED`.

A non-canonical admission fails without creating a terminal record. A canonical admission with a malformed snapshot shape settles as `REJECTED`; that terminal requires a new full release QA pass. An unexpected transient helper failure leaves the admission pending for the same exact retry instead of persisting a terminal `REJECTED` result.

A malformed request that cannot authenticate the exact claim is rejected before admission. Any nonzero helper result is `INCOMPLETE` for the release workflow even when its immutable terminal record says `REJECTED`.

### Reporting, Findings Classification, and Post-QA Remediation

For user-facing QA reports, lead with the QA goal targeted and overall verdict (`INCOMPLETE`, `FINDINGS`, or `PASS`), the concrete outcome (including verified findings or evidence gaps), and any remaining next step naming who acts, while keeping verdict precedence, frozen records, enclosing-handler handoffs, and closed helper schemas unchanged. Return the intended version, previous release or confirmed first-release state, candidate SHA, commit range, Design Gate enrollment state, active-gate matrix, commit-to-scenario release-delta matrix, authoritative frozen confirmation record, scenario commands and outcomes, source-repository status, retained `/tmp` evidence root (with its cleanup owner and retention end condition under [delta-and-disposables.md](delta-and-disposables.md#exercise-disposable-projects)), verified findings, and evidence gaps.

Classify verified findings as:

- **Critical**: security, privacy, data loss, or broadly destructive behavior;
- **High**: a core regression or promised new capability that is unusable;
- **Medium**: a bounded functional, skill, or documentation defect with material user impact;
- **Low**: a reproducible non-cosmetic inconsistency or minor usability defect.

For each finding give the violated baseline or candidate contract, reproduction steps, expected and actual behavior, impact, exact source and evidence locations, and confidence. Exclude style preferences, praise, speculative risks, duplicate symptoms, and claims the coordinator could not verify.

When the result is `PASS`, return the evidence and allow an already-authorized enclosing release workflow to continue its normal release procedure without another QA confirmation. `PASS` does not itself authorize staging, commits, pushes, tags, or publication.

For a full-mode result of `FINDINGS`, complete the current QA report first, then leave QA mode. The remediating agent (the single correction Executor under `release-handler`, or the Coordinator for standalone invocation) implements only the smallest safe fixes for the verified findings. Add or adjust focused regression coverage when the finding is executable, run only the focused checks needed to verify the edits, and preserve unrelated work. Do not broaden remediation into general hardening, accept speculative edge cases as new scope, update evidence documents merely to bind an intermediate candidate SHA, stage, commit, push, or start another QA pass.

A confirmation-mode result never authorizes remediation; apply the stop and escalation rule in the confirmation contract instead.

After remediation, report the findings, why each required correction, the exact files changed, focused checks and outcomes, remaining uncertainty, and current Git state. Then stop and ask for explicit user confirmation before preparing a new committed candidate or running release QA again. The original release request, prior confirmation, silence, or a successful focused check is not confirmation for another QA pass.

When the result is `INCOMPLETE`, report the missing prerequisite or evidence and stop. Do not reinterpret incomplete coverage as a finding-remediation cycle and do not retry automatically.

After the user explicitly confirms the one bounded confirmation review, prepare a clean exact candidate only through the enclosing repository workflow and begin one new release-qa invocation with the required confirmation manifest. Do not substitute another full pass or a looser delta review. If confirmation does not pass, stop under its escalation rule; never enter an automatic review-remediation loop.

Version metadata may be committed before or after a passing QA run; its timing never narrows the original full-pass delta or substitutes for scenario evidence.
