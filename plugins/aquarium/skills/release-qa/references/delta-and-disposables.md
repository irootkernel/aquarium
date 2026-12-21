# Design Gates, Release Delta Matrix, Disposable Projects, and Scenario Agents

Read this reference before auditing Design Gate enrollment, constructing the release-delta matrix, preparing `/tmp` disposable fixtures, or dispatching fresh scenario executors.

## Establish Design Gate Enrollment

Read [design-gates.md](../../../references/design-gates.md). Resolve the authoritative current and retired registry paths from repository authority, using `docs/gating-rules.md` and `docs/gating-rules-retired.md` only as defaults, and determine enrollment from candidate history, not only the current tree.

- If no Design Gate registry has ever existed in reachable history, run the release-delta matrix alone and report `Design Gate not enrolled`. This gradual opt-in is not a finding and does not block `PASS` when delta coverage is otherwise complete.
- If a registry existed in history but the candidate is missing its authoritative current path, record a contract finding. Never reinterpret deletion as opt-out.
- When the registry exists, parse every active gate and require its stable ID, concise title, invariant, scope, positive and failure scenario, local offline source-read-only procedure, declared disposable outputs, objective pass condition, revalidation triggers, sources, and owner. A malformed active entry is a contract finding; an unexecutable required gate or missing evidence makes the result `INCOMPLETE`.
- Exercise every active gate against the exact candidate, including gates unchanged in the release delta, under the disposable-project isolation regime below. Redirect its declared outputs and caches into the evidence root, compare source-repository status before and after each gate, and stop with `INCOMPLETE` on mutation. The coordinator inventories every active gate from the registry and assigns its positive and failure scenarios to fresh executors. Keep its command, controlled environment, positive and failure outcomes, pass condition, and evidence path in an active Design Gate matrix linked to retained executor scenario IDs under the [Design Gate evidence contract](../../../references/design-gates.md#release-qa-evidence). A verified active-gate failure is a finding.

Gate additions, changes, reactivations, retirements, current tombstones, and retired-registry changes also belong to the release-delta matrix. Confirm that every retirement leaves a current tombstone in the resolved current registry and preserves the full retired body and rationale in the resolved retired registry. Confirm that every reactivation restores the same ID as one active current body, removes its current tombstone, retains retired history, and appends a reactivation record.

Do not invoke providers or network services for a gate. A gate that requires either violates the Design Gate contract and cannot supply executable release evidence.

## Build the Release Delta Matrix

Read the commit list, complete diff, current public documentation, changed skills and instructions, runtime entrypoints, and relevant existing tests. Do not treat commit subjects as sufficient evidence.

Map every commit and material changed surface to one or more release-delta scenarios:

- an existing-behavior regression scenario derived from the previous release contract;
- a new-behavior success and failure scenario derived from the candidate contract;
- a changed-skill representative, boundary, or misuse prompt;
- a documentation, example, link, installation, or cross-file consistency inspection.

Give every user-visible or operationally risky change at least one executable scenario. Static inspection is sufficient only when the changed contract has no executable behavior. Record exclusions with exact evidence instead of silently sampling them away.

When release notes are enrolled, apply the shared release-notes settlement criteria whether invoked directly or by release-handler. Map every open-section entry to the exact delta surfaces it describes and every material final user-visible, compatibility, security, privacy, or operational outcome to a concise entry.

Several commits may map to one entry; entry order need not follow commit order. Keep every commit and material changed surface in the release-delta matrix even when its note is merged or omitted.

Verify that omissions are supported by evidence: the change is internal-only, or it was superseded or fully reverted within this cycle with no remaining independent shipped outcome. Check final behavior against the previous release, or the current public surface for a confirmed first release.

Preserve required user actions and all material remaining impacts. Confirm that completed release sections are byte-identical to the baseline and the open section contains no stale intermediate claim or claim outside the candidate delta.

Report incorrect shipped claims, material omissions, lost required user actions, or changes to completed release text as findings. Suggest consolidation for redundant entries that remain accurate without making wording or ordering preferences findings. The structural inspector does not establish semantic correctness.

Do not edit the changelog during QA. A substantive note edit after `PASS` creates a new candidate; only the enclosing release workflow may later change the open heading to the publication date without changing entry bytes.

Do not run existing automated tests, `make test`, test runners, test scripts, linters, formatters, validators, generators, snapshot updates, CI commands, Gaori, Mulgae, or provider reviews as release-delta scenarios. Existing tests may be read as specifications, but their presence or prior success does not prove the release scenarios. The sole exception is an exact local offline procedure registered by an active Design Gate; execute it only in the Design Gate matrix and do not count the same run as release-delta scenario coverage.

## Exercise Disposable Projects

1. Create one evidence root with `mktemp -d /tmp/release-qa.XXXXXX`, immediately resolve that directory with `pwd -P`, and use only the resulting physical absolute path for fixtures and candidate commands. Create a separate fixture directory for each scenario and record the physical root. Retain required scenario evidence for user inspection; disposable fixture and build contents follow the cleanup contract below.
2. Use the current repository's candidate binaries, source entrypoints, scripts, skills, documentation, and other resources by exact path. Do not clone or execute the previous release. Keep the source repository read-only and confirm its Git status is unchanged after every scenario group.
3. Redirect `HOME`, XDG directories, temporary state, build outputs, and language or tool caches into the evidence root wherever applicable. Never write user-global state or rely on ambient credentials.
4. Prefer an existing candidate artifact. When execution requires a build, run only the smallest non-test build whose outputs and caches can be isolated under `/tmp`; do not permit network access or global installation. Record an evidence gap when a safe isolated build is impossible.
5. Keep scenarios offline and local by default. Do not contact live services, authenticate, start a persistent daemon, or send repository content externally. Record the blocked scenario as an evidence gap unless the user separately authorizes the exact external action.
6. Capture the command, working directory, controlled environment, exit status, output, and material resulting files. Stop local background processes before completing the scenario.

Read [artifact cleanup](../../../references/artifact-cleanup.md) and distinguish
disposable fixture/build paths from retained evidence. Executors clean owned
non-referenced build/fixture leftovers immediately after each scenario finishes
(and CO removes collected AGY `swarm` auxiliary `/tmp` files once recorded) and
return cleanup or retained-output handoffs through the existing report. The
Coordinator verifies those results before completion. Preserve frozen records,
claims, admissions, cluster results and every referenced evidence file through
confirmation and recovery; do not delete a referenced fixture as disposable or
add fields to closed helper schemas. State the explicit retention end condition
for the retained `/tmp/release-qa.*` evidence root: under `release-handler`, the
enclosing Coordinator removes it after verified publication completion or
explicit release cancellation ([publication-recovery.md](../../release-handler/references/publication-recovery.md#independent-completion-and-bounded-continuation));
on standalone `release-qa`, remove it once the user finishes inspecting findings
or remediation and confirms no confirmation pass remains.

## Dispatch Fresh Scenario Agents

Use the available agent delegation surface to dispatch fresh subagents for independent risk clusters. On Antigravity (AGY), use `invoke_subagent(TypeName="research")` only for auxiliary static inspection that fills no required cluster or scenario coverage, and dispatch every `release-qa` scenario cluster (including static-only clusters, each writing `aquarium-release-qa-cluster-result/v1` JSON files) via narrowed `define_subagent(EnableWriteTools=true, EnableMCPTools=false, EnableSubagentTools=false)` + `invoke_subagent(Workspace="inherit")` (falling back to `self`; mutating only each cluster's assigned `/tmp` fixture with `HOME`/tool home redirected under `/tmp`); call `swarm` only when Master invokes `/swarm` or explicitly approves CO's `swarm` proposal for Master-directed model pinning or broad parallel board coordination, enforcing all worker controls and `/tmp` JSON result isolation in [aquarium-agy-runtime.md](../../../rules/aquarium-agy-runtime.md) (never `plugins/aquarium/agents/` or `/teamwork`). Give each executor only the exact candidate paths, raw baseline contract and delta relevant to its cluster, assigned `/tmp` fixture, and scenario objective. Do not disclose suspected findings, expected defects, intended fixes, or another executor's output.

Require every executor to avoid existing test commands except the exact registered offline procedure assigned in the separate Design Gate matrix, source-repository writes, network access, credentials, global state, remediation, release-readiness decisions, and next-action recommendations. An executor may mutate only its assigned fixture and must return commands, observations, evidence paths, and source-repository status; the coordinator alone assigns final severity and status.

Each executor must also write one bounded `aquarium-release-qa-cluster-result/v1` JSON file beneath its assigned physical evidence root. It records the exact candidate, stable cluster ID, source status before and after, and every stable scenario ID with sources, procedure, controlled environment, expected and observed outcomes, `pass`, `finding`, or `gap`, regular non-symlink evidence files, and verified finding identities. Cluster and scenario IDs are globally unique for the pass.

Do not replace an unavailable, failed, or timed-out fresh executor with coordinator execution or static review. Mark its required coverage as missing and return `INCOMPLETE`. Parallelize independent clusters when capacity allows without weakening isolation.

Adjudicate every executor report against the release contract and candidate. Reproduce a suspected defect in a clean sibling fixture or confirm it directly from deterministic evidence before accepting it. Put unreproduced, environment-dependent, or authority-dependent claims under evidence gaps, not findings.
