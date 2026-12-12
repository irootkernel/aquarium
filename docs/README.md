# Aquarium Documentation

This index adopts one canonical documentation model for the Aquarium repository without moving or duplicating its established code-adjacent authorities.

## Audience and Version Scope

This tree is written for Aquarium maintainers and workflow authors. The root [`README.md`](../README.md) remains the user-facing product overview, while [`README.ko.md`](../README.ko.md) remains its maintained Korean translation.

The synchronized four-host plugin manifests own the current package version, the root CHANGELOG owns release history and the one open candidate when present, and the roadmap owns later planned releases. Maintainer documents describe the current checkout and distinguish planned behavior from implemented behavior without duplicating release state.

## Profile and Scope

- Profile: `single-scope`
- Delivery scope: `Aquarium`
- Canonical roadmap: `docs/roadmap/README.md`
- Roadmap namespace: `docs/roadmap/README.md`

## Role Ownership

| Role | Canonical owner | Purpose |
| --- | --- | --- |
| Specifications | `docs/specs/README.md` | Current requirements, implemented behavior, durable contracts, and their exact owning sources |
| Architecture | `docs/architecture/README.md` | Current components, boundaries, data flow, and responsibilities |
| Architecture decision records | `docs/architecture-decision-records/README.md` | Accepted, superseded, deprecated, and rejected decisions with rationale |
| Implementation tips | `docs/implementation-tips/README.md` | Non-normative development, verification, and release guidance |
| Operations | `docs/ops/README.md` | Environment setup, deployment, configuration, diagnosis, recovery, and first-aid runbooks |
| Roadmap | `docs/roadmap/README.md` | Adopted epic and task identity, ordering, dependencies, lifecycle vocabulary, and status |
| TODO and work dossiers | `docs/todo/README.md` | Future epic-sized candidates plus optional detailed scope and acceptance dossiers referenced by complex adopted epics or standing-group tasks |
| Deferred feedback | `docs/deferred-feedback/README.md` | Small actionable findings intentionally postponed from current work |

## Maintainer Navigation

- Start with the [capability specifications](specs/README.md) to identify current behavior and its exact owner.
- Use the [architecture map](architecture/README.md) to trace components, workflow runtime, state, evidence, and verification.
- Read the [accepted decisions](architecture-decision-records/README.md) for durable rationale behind current boundaries.
- Follow the [implementation tips](implementation-tips/README.md) when changing skills, Procedures, inspectors, tests, or releases.
- Use the [operations runbooks](ops/README.md) for environment setup, deployment, recurring failures, recovery, and other operator-facing first aid.
- Use the [artifact lifecycle](specs/workflow-contracts.md#disposable-build-and-test-outputs) for disposable build/test cleanup ownership, retention handoffs and Task-transition checks.
- Use the [roadmap](roadmap/README.md) for delivery identity and state, its linked [TODO and work dossiers](todo/README.md) for detailed planned scope and acceptance, and [deferred feedback](deferred-feedback/README.md) for smaller postponed findings rather than adding future behavior to current specifications.

## Epic Squad collaboration

The [Squad entrypoint](../plugins/aquarium/skills/epic-squad/SKILL.md),
[role coordination instructions](../plugins/aquarium/references/epic-squad-native.md)
and [collaboration contract](../plugins/aquarium/references/epic-squad-collaboration.md)
own native, Herdr and mixed role execution, readiness, first assessments,
correction and recovery. The [execution consumer](../plugins/aquarium/references/epic-squad-execution.md)
connects qualified Goal/Validation sources, original evidence and commit/design
handoffs. The original Epic/Task requirements still come from the target
repository's execution SOT. The [workflow specification](specs/workflow-contracts.md#squad-collaboration)
and [orchestration specification](specs/agent-orchestration.md#native-epic-squad-collaboration-source)
map the implemented contracts and their owners.

The shared roles are Coordinator, Epic Evaluator, Task Evaluator, Task Operator
and optional factual Support Operator. Distinct direct EE/TE and author/reviewer
instances follow their assigned native or Herdr routes. Omitted profiles inherit
the current Coordinator's native configuration; explicit CLI/model profiles use
Herdr, including same-CLI sessions, with default effort `high` only when effort
is omitted. Operator pools remain separate from optional support. Profile input
resolution establishes no account/model availability or actual launch.

Each Task retains both plan scopes, its independent first panels and scoped EE
contribution. Corrections use direct checks, eligible local closure and affected
judgment while preserving original findings and evidence applicability. The
Coordinator owns product review, sole Writer transfers, delegated acceptance and
exact commit grants. Fresh Task contexts, continuous EE, fair same-operation
supervision, complete result intake and settled descendants preserve those
boundaries through recovery. Original assignments retain their selected profiles
and requested/applied/observed/unconfirmed settings across directed team changes.
No new native telemetry gate or host configuration audit is added.

The [packaged Handler](../plugins/aquarium/references/epic-orchestration.md#mapped-handler-roles-and-evidence)
uses independent Task and Epic Evaluators and assigns Support Operators to
selected factual work. Retained and opted-out Handler execution uses one logical
Epic Evaluator. Retained bindings, machine report identities and the independent
Validator follow their original contracts. The
[roadmap](roadmap/README.md) owns delivery status. The
[installed native observations](../tests/vm/README.md#task-151-candidate-observations)
and [Squad Channel scenario](../tests/vm/recipes/scenarios/squad-channel.md)
define checks and consolidated execution (incorporating the former `epic-squad`
manual cases). The [installed mixed observations](../tests/vm/README.md#task-156-candidate-observations)
record named same-CLI role arrangements on the committed TASK-155 payload and
matching harness, with original recovery and correction evidence. Unavailable
CLIs and remaining scenario gaps stay explicit. The Coordinator's native-only
Squad and existing Handler checks remain separate from Master's final overall
Epic acceptance.

## Four-host plugin delivery (`EPIC-052`)

[EPIC-052](roadmap/README.md#epic-052-unify-aquarium-across-agy-claude-code-codex-and-zcode)
supersedes cancelled
[EPIC-030](roadmap/README.md#epic-030-unify-aquarium-delivery-across-five-agent-hosts)
and unifies single-repository delivery (`irootkernel/aquarium`) for **AGY (1st / Primary)**,
**Claude Code (2nd)**, **Codex (3rd)**, and **ZCode/GLM (4th)** ahead of `EPIC-045`, retiring
legacy `aquarium-for-*` repositories without mirrors or redirects under planned
[EPIC-053](roadmap/README.md#epic-053-release-aquarium-v0124-and-retire-legacy-aquarium-for--repositories).
Promoted canonical contracts cover [four-host unification](architecture-decision-records/0013-single-repo-four-host-plugin-unification.md),
[AGY Invoke-First native delegation with selective swarm](architecture-decision-records/0014-agy-two-track-native-delegation.md),
[unified four-host runtime adapter](architecture-decision-records/0015-unified-four-host-runtime-adapter.md),
[capabilities](specs/capabilities.md), [workflow contracts](specs/workflow-contracts.md#cross-host-skill-invocation-commit-gate-and-manifest-contracts),
[tool integrations](specs/tool-integrations.md), [local interfaces](specs/local-interfaces.md),
[verification architecture](architecture/verification.md), [release policy](ops/release-policy.md),
and [TASK-252 VM observations](../tests/vm/README.md#task-252-installed-four-host-and-agy-primary-observations).
Its accepted [Canonical Outcomes](roadmap/README.md#epic-052-unify-aquarium-across-agy-claude-code-codex-and-zcode) own the settled four-host delivery contracts.

## Haepari adoption and planned release delivery

The [roadmap](roadmap/README.md) orders four complete Epics so each can finish through `epic-handler` before the next begins formal execution. Podway, Dolgorae, Gaori and Sanho may perform their tool-owned aquarium-dev cleanup before or alongside EPIC-031; EPIC-032 later reuses the existing cleanup exchanges and verifies their applicability during its formal rollout.

| Epic | Outcome and canonical scope |
| --- | --- |
| EPIC-019 | [Accepted Haepari adoption](architecture-decision-records/0010-haepari-vm-verification-and-advisory-locks.md): published v0.1.0 CLI/skill setup, fixed profiles, managed VM adapter and the qualified installed policy cutover. |
| EPIC-031 | [Release contract](../plugins/aquarium/skills/release-handler/references/release-orchestration.md) and [preparation/QA handoffs](../plugins/aquarium/skills/release-handler/references/release-preparation.md); implemented [post-QA gates](../plugins/aquarium/skills/release-handler/references/gate-convergence.md) and [publication assessments/recovery](../plugins/aquarium/skills/release-handler/references/publication-recovery.md); [actual UTM verification and directed closeout](../tests/vm/README.md#epic-031-verification-and-directed-closeout) record the exercised behavior, failures and unverified scope; Master closed the Epic before full qualification. |
| EPIC-032 | [Integrated-tool rollout](ops/integrated-tool-rollout.md): Accepted Aquarium-owned Haepari guidance, native Mulgae lock adoption and seven participating tool scopes. Dolgorae/Gul are Deferred to a [future adoption Epic](todo/README.md#dolgorae-and-gul-adoption) and do not block this rollout. |
| EPIC-033 | [Combined qualification and retirement](../tests/vm/README.md#task-102-current-qualification): simplify and qualify the participating installed/upgrade combination, then safely retire shared legacy infrastructure. Actual legacy references from deferred products still require detachment or verified absence. |

TASK-101 removed shared-channel source and relocated committed-payload packaging to the host-only VM adapter. Its [finite retirement observations](ops/haepari-vm-verification.md#task-101-observed-retirement-scope) preserve the original host and retained-guest scope after the one-off case's source consumers finish. The [current TASK-102 qualification boundary](../tests/vm/README.md#task-102-current-qualification) keeps changed installed evidence, actual delegated functional observations, Master overall acceptance and final settlement distinct. Its [bounded host observation](ops/haepari-vm-verification.md#task-102-bounded-host-observation) preserves the dated released-host combination without claiming a host upgrade. Historical ADR/dossier and schema references retain their original meaning.

The [v0.1.23 release prerequisite](roadmap/README.md#v0123-release-prerequisite) requires completed and verified aquarium-dev retirement, including actual acceptance and approved shared host cleanup. It applies to both full and light releases. Early tool cleanup or a passing test gate alone does not satisfy it.

Haepari v0.1.0 is published; the repository implements setup registration, consumer profiles, host-submitted VM suites (`make test-vm-host`), the uninterrupted `release-acceptance` manual suite (`J-RA`), and qualifies the `TASK-090` policy cutover through [Haepari integration](../plugins/aquarium/references/haepari-integration.md), [tool integrations](specs/tool-integrations.md#haepari), [workflow contracts](specs/workflow-contracts.md#release-a-stable-version), [Haepari VM operations](ops/haepari-vm-verification.md), [TESTING.md](../TESTING.md#host-submitted-managed-vm-suites), and [tests/vm/README.md](../tests/vm/README.md#host-submitted-managed-vm-suites).

EPIC-031's source implements bounded Executor delivery and all four independent release assessments, including post-QA gate/commit binding and original-evidence publication recovery. TASK-175 prepared the integrated scenarios. TASK-176 exercised installed Codex roles in the dedicated UTM VM; its [closeout record](../tests/vm/README.md#epic-031-verification-and-directed-closeout) preserves partial results and unverified scope after Master stopped further qualification for a separate redesign Epic. The [roadmap](roadmap/README.md) owns delivery status and the successor Epics. The guest-side `make test-vm` gate executes inside the held managed Job. [ADR-0010](architecture-decision-records/0010-haepari-vm-verification-and-advisory-locks.md) and the [VM qualification record](../tests/vm/README.md#qualified-pilot-and-limits) preserve the accepted scope and limits. Haepari owns managed Job execution and files; recipes own guest installation/assertions and cleanup. The persistent VM is not reset. Release roles grant no additional execution or publication authority.

Each Epic promotes its accepted durable contracts, obtains actual overall acceptance and settles its own dossier at closeout. Later Epics consume Canonical Outcomes instead of retaining earlier dossiers. EPIC-033 alone retains the historical legacy dossier until its reference and deletion obligations are resolved. Publication and host activation remain separate operations.

## Directory agent guidance

The [shared contract](../plugins/aquarium/references/directory-agent-guidance.md)
defines scoped canonical-document links, explicit adoption coverage, preservation
and affected maintenance. `dev-setup` now includes basic discovery and maintenance
rules in its root guidance source. `new-project` creates initial documentation
without adopting directory guides. `docs-setup` now defines source-grounded audit,
bootstrap, adoption and migration with explicit coverage and preserved local
instructions. Task and Epic delivery now read sources for affected paths,
maintain canonical documents and guides before review, and preserve the accepted
candidate through commit. [Testing authority](../TESTING.md#directory-guidance-verification)
now links cross-workflow path regressions and independent manual VM scenarios.
The [workflow specification](specs/workflow-contracts.md#directory-agent-guidance)
explains these boundaries, the [component map](architecture/components.md#directory-documentation-flow)
traces their ownership, and [maintenance guidance](implementation-tips/changing-skills.md#maintain-directory-guidance)
covers affected source and link changes. The
[roadmap](roadmap/README.md#epic-029-add-directory-agentsmd-documentation-indexes)
owns delivery status. These contracts do not adopt directory guides in this
repository or update its installed managed guidance.

## Adaptive Procedure work

[Adaptive Procedure contracts](../plugins/aquarium/references/adaptive-procedures.md)
cover goal-specific selection, bounded authoring, whole/fragment composition,
qualification and local retention across all eight entrypoints. Exact v3 Base
and Group sources, raw bytes and the v3 binding establish definition identity. The
[mapped execution contract](../plugins/aquarium/references/adaptive-execution.md)
preserves ordinary Executor/Evaluator reports, selected review and authority through
native execution and exact recovery. Unexpected running-session replacement uses
explicit consent and native atomic preserve-start. Optional
[reusable preservation](../plugins/aquarium/references/procedure-promotion.md)
needs specific content consent. Candidates are normally offered at closeout;
application follows original finalization. A commit needs a separate matching
grant.

[TESTING](../TESTING.md#adaptive-acceptance-scenarios) owns the durable acceptance
scenarios and separates source checks from installed observations. The
[roadmap](roadmap/README.md#epic-026-adapt-goal-adaptive-procedure-orchestration)
tracks delivery status, integrated verification and actual acceptance.
Installed skills and managed sources change only through their authorized update.

## Source-of-Truth Precedence

- `docs/roadmap/README.md` alone owns delivery identity and lifecycle state; TODO and deferred feedback never act as competing status authorities.
- The [Epic Execution SOT contract](../plugins/aquarium/references/epic-execution-sot.md) decides when complex work needs a dossier. A referenced `docs/todo/TODO-*.md` is the temporary development SOT for its consumer epics or linked standing-group tasks, covering detailed goals, scope, approach, task boundaries, and acceptance, but never owns ID, ordering, dependencies, or lifecycle status. Each task promotes accepted durable information to the appropriate canonical role; small epics use their roadmap and canonical documents directly.
- `docs/specs/README.md` owns the specification catalog and declares the exact repository files that own each detailed product contract; the index does not restate those contracts.
- `docs/architecture/README.md` and architecture decision records own current structure and durable design rationale without overriding executable behavior.
- `docs/implementation-tips/README.md` owns guidance for changing, verifying, and releasing Aquarium; `docs/ops/README.md` separately owns environment operation, diagnosis, and recovery guidance, and `docs/ops/release-policy.md` (designated by root `AGENTS.md`) owns Aquarium's normative repository release policy and gates.
- The synchronized four-host plugin manifests own the published version, skill entrypoints and linked references own workflow behavior, `plugins/aquarium/references/development-contract.md` and its linked tool code own development-manager behavior, bundled Procedure files own installed Procedure source bytes, and `Makefile` with `TESTING.md` owns executable test behavior and its meaning.
- `CHANGELOG.md` owns cumulative release notes and the planned stable version; `README.md`, `PRIVACY.md`, and `TERMS.md` own the public product, privacy, and authority contracts.
- `tests/vm/` owns reusable manual VM acceptance scenarios and methods referenced by `TESTING.md`. Scenario definitions are distinct from actual candidate-bound execution results.
- A conflict is corrected at the exact domain owner first, followed by any affected index or summary; generated output and ignored runtime evidence never become canonical documentation.

## Roadmap Identity

- Epic IDs match `EPIC-[0-9]{3,}` and task IDs match `TASK-[0-9]{3,}`.
- Epic and task sequences are independent and monotonic within the canonical roadmap, including archives and migration records.
- Task numbering does not restart for each epic, and a number is never reused after deletion, deferral, completion, archival, or migration.
- Identity does not encode execution order; roadmap order and explicit dependencies do.
- `docs/roadmap/README.md` is the namespace. A machine-readable cross-scope reference must use `scope:ID` if another delivery scope is introduced later.

## Language

English is canonical for repository documentation and artifacts. `README.ko.md` is the established Korean translation of the public product overview and must remain aligned with `README.md`.

## Documentation Checks

Run these non-writing checks from the canonical Git root:

```bash
python3 plugins/aquarium/skills/docs-setup/scripts/inspect_docs.py --repository "$(pwd -P)"
ruby -c tests/validate.rb
ruby tests/validate.rb
git --no-pager diff --check
```

The inspector proves conservative structure and roadmap-reference rules only. Semantic review must separately confirm that the indexes match current implementation and authority.

## Release-role verification methods

[Full release-orchestration scenarios](../tests/vm/recipes/scenarios/release-orchestration.md)
and their [fixed inventory](../tests/vm/fixtures/release-orchestration/cases.json)
prepare integrated development verification. The separate
[managed release startup](../tests/vm/recipes/scenarios/release-acceptance.md#release-startup)
stops at plan readiness. [Testing authority](../TESTING.md#release-orchestration-verification)
distinguishes objective helper checks, fixture effects and actual installed
native results still due under TASK-176. This navigation adopts no directory
agent guides and records no functional acceptance.

## Role and Podway orchestration plan

[Shared foundations (EPIC-042)](roadmap/README.md#epic-042-establish-shared-role-aware-execution-foundations),
[native Epic Procedures (EPIC-043)](roadmap/README.md#epic-043-adopt-common-epic-procedures-and-native-handler-execution),
and [Channel-backed Epic Squad (EPIC-044)](roadmap/README.md#epic-044-integrate-channel-backed-epic-squad-collaboration)
completed the first three stages for v0.1.24. The remaining planned stage, after the v0.1.24 release,
is [Release Procedures and Squad (EPIC-045)](roadmap/README.md#epic-045-adopt-common-release-procedures-and-release-squad).
Each owns its verification and closeout. [EPIC-046](roadmap/README.md#epic-046-improve-podway-orchestration-across-task-validation-design-and-diagnosis-workflows)
reserves six later workflows without a release commitment.

[EPIC-057](roadmap/README.md#epic-057-establish-unified-four-host-runtime-adapter-and-align-epic-handler-and-epic-squad)
is completed for `v0.1.24` and promotes its unified four-host runtime adapter
and `ADR-0015` Canonical Outcomes without blocking `EPIC-045`.

Three planned Epics extend this orchestration roadmap (distinct from currently implemented specifications until delivered):
[EPIC-058](roadmap/README.md#epic-058-adopt-podway-v0220-store-18-xrefs-and-dirws-standalone-directory-workspaces)
([dossier](todo/TODO-PODWAY-V0.2.20.md), ahead of `EPIC-053` in `v0.1.24`) adopts `Podway v0.2.20` (`Store 18`, `XREFS`, and `DIRWS` standalone directory workspaces);
[EPIC-059](roadmap/README.md#epic-059-implement-auto-dossier-creation-independent-review-and-commit-podway-v3-workflow)
([dossier](todo/TODO-AUTO-DOSSIER.md)) adds `execute`-only in-flow Auto-Dossier continuation reusing `aquarium-design-v3` (zero new Podway Procedure family); and
[EPIC-060](roadmap/README.md#epic-060-add-initiative-commander-skill-and-cross-project-initiative-governance)
([dossier](todo/TODO-INITIATIVE-COMMANDER.md)) introduces `$aquarium:initiative-commander` and cross-project Initiative governance on `DIRWS`, `adaptive_bundles.py`, and `XREFS`.

## Project setup unification

[EPIC-047](roadmap/README.md#epic-047-standardize-project-setup-and-test-interfaces)
includes [project-local mise diagnosis and adoption](../plugins/aquarium/references/project-toolchains.md),
with separate global preparation, preserved project versions and existing status
recording. [Common Make test entrypoints and native output](../plugins/aquarium/skills/test-setup/references/profiles.md)
cover new configurations across languages and preserve existing Bun adapters.
The [single-project coordinator](../plugins/aquarium/skills/setup/SKILL.md) delegates
development, documentation and testing in order, with
[phase handoffs](../plugins/aquarium/references/setup-orchestration.md) and separate
area outcomes. Individual skills and development-only `dev-setup-bundle` retain
their entrypoints.

The [installed TASK-224 observations](../tests/vm/README.md#task-224-installed-setup-observations),
[testing boundaries](../TESTING.md#single-project-setup-verification) and
[operations guidance](ops/haepari-vm-verification.md#project-setup-installed-qualification)
record released-baseline and candidate behavior, expected blocked outcomes,
original failures and the Coordinator-selected supplemental helper source.
Project environments remain separate from Aquarium's shared Python runtime. These observations do not
establish release qualification or Master's overall Epic acceptance. The
[canonical roadmap outcomes](roadmap/README.md#epic-047-standardize-project-setup-and-test-interfaces)
link the settled contracts and verification boundaries; the roadmap owns delivery state.
No target release is assigned.
