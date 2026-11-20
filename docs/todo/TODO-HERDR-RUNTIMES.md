# Herdr TUI and Core support

Pilot Herdr Core in `aquarium:herdr-review`, then reuse the execution path for
Epic Squad and Release Squad. The user can start an Aquarium workflow in Herdr
TUI or in a different terminal and use the same review or Squad entrypoint.

## Runtime selection

| Caller context for a new Herdr operation | Result |
| --- | --- |
| Verified caller in a compatible local Herdr TUI session | Use `herdr` and the existing caller and pane allocation rules. |
| Caller outside Herdr TUI | Use `hc` after checking the Core endpoint and selected agent. |
| TUI context or selected runtime readiness cannot be established | Report the prerequisite gap before dispatch. An environment hint alone does not prove the caller's identity or its absence. |

Record the runtime and its native operation handles with the original
assignment or review. Use those handles for submission, waiting, output and
recovery. A timeout or missing reply may leave work running. Reconcile that
operation before any redispatch. TUI retains the session, pane and observed
agent identity. Core retains the endpoint, terminal and observed agent
identity. A terminal status is lifecycle evidence. Read and match the complete
result before admitting it.

Mulgae owns the Core execution of its reviewers under the planned Mulgae
contract. Aquarium continues to use the original Mulgae run ID and result
contract when Mulgae is the review route.

## Tasks and acceptance

1. **Pilot in Herdr Review.** Add a shared runtime selector and Core execution
   path. Use the same exact review target, reviewer settings, Review Brief and
   report requirements in both runtimes. Complete one actual review in a
   verified TUI caller and one from outside TUI with Core. Recover the original
   review after an observer timeout in each runtime. Verify that uncertain TUI
   context or a missing prerequisite prevents dispatch. Handler checkpoints
   that select Herdr Review consume the same entrypoint.
2. **Apply to Epic Squad.** Use the selector for externally profiled roles
   after the EPIC-044 adoption. Omitted profiles still use native agents.
   Bind each role, assignment and report to the actual instance. Check
   independent evaluators, a single Writer, complete original result intake,
   and recovery through the same runtime. Verify native-only and mixed
   operation and the interpretation of retained TUI records.
3. **Apply to Release Squad.** Reuse the shared path after the EPIC-045
   adoption. Verify independent evaluation, fresh QA scenario assignments,
   one Writer, and same-operation recovery in actual mixed execution. Ordinary
   Handler roles continue through the Coordinator's native harness.

Use the exact installed candidate in the dedicated UTM VM for verification that
requires installation. Complete the review pilot before either Squad delivery.
Each Squad Task owns its affected installed observations. Retained operations
use the recorded runtime. Check released compatibility and adoption needs before
activation.

[Cross-project stop and resume](TODO-HERDR-STOP-RESUME.md) depends on this
candidate. Assign roadmap IDs and a target release at adoption. Record runtime
selection and ownership in an ADR after design acceptance.

- [Herdr review supervision](../../plugins/aquarium/references/herdr-supervision.md)
- [Epic Squad role execution](../../plugins/aquarium/references/epic-squad-native.md)
- [Epic Squad adoption](../roadmap/README.md#epic-044-integrate-channel-backed-epic-squad-collaboration)
- [Release Squad adoption](../roadmap/README.md#epic-045-adopt-common-release-procedures-and-release-squad)
