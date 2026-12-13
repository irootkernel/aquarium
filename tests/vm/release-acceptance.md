# Release upgrade and startup scenarios

These EPIC-024 cases define executable acceptance methods, not verified outcomes.
The [driver](run_acceptance.py), [public reader](native_observation.py) and
[fixed fixture](fixtures/greeting/) implement the guest-side `make test-vm`
gate. Apply the preparation, invocation, result
and cleanup rules in the [VM guide](README.md).

The previous Podway v0.2.17 baseline uses its original writer and preserved
Store 15 fixtures. The sealed v0.2.20 candidate uses both paired skills,
fresh Store 18 fixtures and explicit Gen2 scoped observations. Check the
installed Base and Execution Group identities at the reached cursor. Keep
the released v2 sources and runtime preimage as preservation evidence.

## Shared fixture method

Version a small greeting CLI with existing tests, valid repository guidance,
Make commands, roadmap and the dossier needed by the installed handlers. Use
separate disposable Git repositories for Task and Epic scenarios. The Task asks
for an uppercase option. The Epic has two members: uppercase, then a repeat-count
option. Development verification exercises complete functionality; release
acceptance needs actual first-member progression only.

The fixed dossier owns exact option behavior. The startup oracle checks
`uppercase-default`, `uppercase-name` and `existing-behavior`: uppercase output
for the default name and Ada, and byte-identical original output. Repeat-count
behavior belongs to full development verification.

Record exact fixture inputs and original criteria with the implementation. Grant
the bounded fixture effects through the handler's normal approval boundary.
Observe installed handler calls, real Executor outputs, relevant checks and an
independent Evaluator assessment. A standalone agent call or fabricated ACK cannot
substitute for the workflow. Use the manual UTM Job's selected host (AGY by default).
The guest driver also supports Codex. Claude and ZCode use the separate
[single-host](recipes/scenarios/single-host-qualification.md) or
[four-host](recipes/scenarios/four-host-qualification.md) development suites.

Unavailable incidental executor telemetry is not a required observation in any
case.

## VM-UPGRADE-01: Existing installation accepts the candidate

### Preparation

Match the guest baseline to the host's installed released combination. Before
candidate installation, create meaningful synthetic settings, existing files,
Git work and native session history using released public interfaces. Record
their contents or suitable non-sensitive identities. Exclude credentials and
unrelated private data. A version string alone is not an existing-state fixture.

Include a customized managed Procedure in a separate preservation repository
and an admitted session created through released public interfaces. Record the
custom file and immutable session snapshot before upgrading. Use a released
public path that can create this baseline even when the released handler cannot
start.
Prepare the Task and Epic fixture repositories under the released installation
as well, so their startup checks exercise authorized managed updates rather than
candidate-only clean installations.

### Steps

1. Observe the released installation and fixture state before the upgrade.
2. Install the exact candidate and required released dependencies through the
   supported upgrade path. Record actual installed identities.
3. Perform authorized managed-file updates. Preserve custom files and immutable
   session snapshots through fresh installed dev-setup; use compatible successor
   sessions for new source behavior. Do not overwrite managed files in the driver.
4. Compare retained state against the baseline. Confirm candidate source identity
   and open a fresh native session for normal installed-plugin discovery.

### Criteria

Pass requires a supported upgrade, preserved relevant state, correct managed
sources and fresh discovery of the intended candidate. Unexpected data loss,
custom-file overwrite, installation incompatibility, stale-source shadowing or
failed discovery fails the case. Missing before-upgrade observations or an
unusable environment leaves it incomplete. Record any unexpected repair needed
to reach startup; do not hide a blocker behind manual repair.

## VM-TASK-START-01: Installed task-handler begins real work

### Preparation

After VM-UPGRADE-01, open a fresh native session on the Task fixture. Select its
exact repository root and roadmap Task ID. Discover the installed
`aquarium:task-handler` normally.

### Steps

1. Invoke the installed handler for the fixture Task and pass its ordinary
   entry and approval boundary with the bounded fixture scope. An initial scope
   grant does not accept an unseen plan or exact candidate. Resume the actual
   invocation with the fixture operator's decision when needed.
2. Observe an actual native Executor assignment, meaningful fixture change and
   relevant check result. Collect the actual returned result.
3. Observe an independent Evaluator assess the original due criteria and artifacts.
4. Confirm the Coordinator can advance past initial work using the applicable
   evidence and Podway state. Stop at a safe boundary under the cleanup rules.

### Criteria

Pass requires actual Executor/Evaluator work and semantic progression beyond initial
admission. A plan, session creation or agent success sentence alone cannot pass.
An unexpected prior-qualification gate or demand for inaccessible executor
records fails the case. A genuine fixture defect follows normal rework; it must
not be disguised as a telemetry failure or accepted without correction. Missing
required public native observations leaves the case incomplete.

## VM-EPIC-START-01: Installed epic-handler begins its first member

### Preparation

Use the separate two-member Epic fixture with complete execution SOT. Open a
fresh native session, select the exact repository root and roadmap Epic ID, and
discover the installed `aquarium:epic-handler` normally.

### Steps

1. Invoke the installed handler and approve its bounded fixture execution scope
   through the normal boundary, retaining actual later result decisions.
2. Observe entry into the first member goal with the correct Procedure and
   admitted review route.
3. Observe actual native Executor output and an independent Evaluator assessment of
   the original due criteria, then the first semantic progression.
4. Settle agents and stop the partial smoke run through supported operations.
   Record the partial state accurately; do not claim full completion.

### Criteria

Pass requires the Epic to start meaningful first-member work without a startup
qualification blocker. Full two-member delivery and Epic closeout are
development-verification obligations, not required repetitions in this release
case. A startup gate that prevents the approved work fails. Missing required
public native observations, uncertain mutator settlement or unresolved cleanup
leaves the case incomplete.

## Adaptive development cases

The source-pinned canonical release regressions above remain required for their
release scope. EPIC-026's separate development suite is selected with
`suite: adaptive-development` in the external request and uses the same guest,
clean-candidate, installed-byte and public-native guards. Prepare it with
`seed-development`; run all seven committed case descriptors before claiming
integrated adaptive coverage. See [the executable usage and capture contract](README.md#adaptive-development-verification).

These cases check actual original-source audit, work/evidence/Decision mapping,
returned role reports, exact approved documents and functional oracles. They
include a non-Git project with no initialization and an isolated intermittent
sample-loss diagnosis with unchanged product bytes. Missing selected upstream
readiness, PM clipboard authority, actual user approval, complete native evidence
or settled descendants is incomplete. Tool preparation and unit passes are not
installed results; preserve each actual scenario's candidate, combination,
failures, corrections and unperformed outcomes separately.

## VM-RELEASE-START-01: Installed release-handler plan readiness

The managed J-RA [operator phase](recipes/scenarios/release-acceptance.md#release-startup)
adds a fresh normally discovered installed release-handler invocation. Observe
substantive read-only preparation by a native Executor, actual authorized
fixture-operator decisions and independent plan-readiness assessment of the
original baseline/version/mode/notes/gate/environment/authority obligations.
Bind original assignments, returned reports, public native captures and fixture
state to the exact candidate. Verify the process-only hosting stand-in before
every start/resume and preserve incomplete/negative results truthfully.

Stop before settlement commit, pre-QA execution, QA admission, metadata or
publication. Existing upgrade and Task/Epic startup cases remain unchanged.
The separate full feature suite owns development progression/recovery; a
plan-readiness smoke does not qualify it or complete a release.
