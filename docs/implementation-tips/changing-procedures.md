# Changing Procedures

Procedure assets are installed source artifacts, not examples. A graph change can alter active lifecycle behavior, recovery compatibility, and the evidence expected by owning skills.

## Ownership

The canonical files are under [`plugins/aquarium/assets/podway/procedures/`](../../plugins/aquarium/assets/podway/procedures/). Each Procedure declares its stable ID and integer version. The owning skill and shared Podway contract define how that graph is selected, installed, activated, observed, and advanced.

Do not edit an installed copy in a target repository as the source change. Update the plugin Base, Group or binding as applicable and then prove installation or compatibility separately where the workflow requires it.

This repository is also a target. Its `.podway/procedures/` copies follow the Aquarium release installed on the host, so do not copy changed assets into them. After the new release is installed, update the copies through an authorized `$aquarium:dev-setup` managed update. `tests/validate.rb` accepts only copies that match a released package source.

## Change Checklist

1. Map the changed node, transition, result, or guard to the owning skill behavior.
2. Increase the Procedure version when the installed graph contract changes. Keep the stable Procedure ID unless a genuinely separate lifecycle is being introduced.
3. Update every skill, reference, fixture, validator assertion, and public claim that depends on the prior graph or version.
4. Check recovery paths for sessions created by the previously supported Podway release. Never translate unknown interrupted work into an automatic replay.
5. Verify the serialized asset bytes and relevant Podway compatibility scenarios.

Repository setup reports each installed managed file's `source_state` separately
from `handler_contract_status` and `handler_contract_reasons`. Native validation
establishes that Podway accepts a same-ID customization; it does not establish
that current Aquarium handlers can supply and consume its required nodes,
evidence items, and routes. An incompatible customization remains untouched and
keeps setup degraded until its owner approves an exact update.

Use the [Herdr migration runbook](../ops/herdr-migration.md) for Orca-era sources
and snapshots. Updating source files affects successors only; preserve old
evidence and custom bytes, reject retired dispatch, and establish a legacy
executor's safe state before an authorized transition. Current source identity,
native validity, handler compatibility and route membership remain separate.

## Author a v3 Base and Group

Use the pinned `create-podway-procedure` authoring skill and explicit
`--contract-generation 2`. `procedure scaffold --template minimal` emits
`custom-procedure-v3` with its own digest. Declare the Base's unskippable
`execution_group.anchor`, `success_return`, ordered `plan_inputs`,
`result_items` and `replan_decisions` (empty if unused). Its Anchor's
static `next` is `success_return`. Order the Group's `plan_inputs` to match
and place the result items on its unique `terminal: true` Action. Keep
approval, approved application, commit and final outcome gates in the Base.
Keep Aquarium's exact binding and fragments outside the native documents.

Run strict check and preview on each exact member, then qualify the join
and independent current suitability.

~~~bash
podway --contract-generation 2 --json procedure check --warnings-as-errors <file>
podway --contract-generation 2 --json procedure preview <file>
~~~

Preview and `start --procedure` accept absolute paths contained in the
worktree. New worktree `init` omits `default_preset`. Human `status` and
`next` summarize guidance. Automation consumes the Gen2 JSON result.
Inspect expected and actual digests and refresh recipes in dry-run
`podway.procedure-digest-mismatch-details/v3` before rechecking current
approval and fences.

For full selected values, `evidence read --source <node|@plan|@execution-result> --item <id>`
in the exact Gen2 JSON workspace returns `podway.scoped-evidence-read-result/v1`.
Match current consumer, source attempt, revision and digest across pages.
The compatibility harness and installed acceptance procedures cover
the runtime qualification.

### Managed exemplars

Every filename below resolves under `plugins/aquarium/assets/podway/procedures/`.
The five managed graphs account for 50 Base and 67 Group nodes.

| Base | Default Group | Feature and placement |
| --- | --- | --- |
| [aquarium-goal-v3.yaml](../../plugins/aquarium/assets/podway/procedures/aquarium-goal-v3.yaml) | [aquarium-goal-default-v3.yaml](../../plugins/aquarium/assets/podway/procedures/aquarium-goal-default-v3.yaml) | 10 + 15. Goal tracking and `session_goal`, `record-goal-plan`, plan-scoped review carryover, guarded Group `replan` and Base `approve-closeout` replan. |
| [aquarium-validation-v3.yaml](../../plugins/aquarium/assets/podway/procedures/aquarium-validation-v3.yaml) | [aquarium-validation-default-v3.yaml](../../plugins/aquarium/assets/podway/procedures/aquarium-validation-default-v3.yaml) | 10 + 17. `confirm`, independent audit and remediation return by `effect: rework`, final review and Base commit proof. |
| [aquarium-task-v3.yaml](../../plugins/aquarium/assets/podway/procedures/aquarium-task-v3.yaml) | [aquarium-task-default-v3.yaml](../../plugins/aquarium/assets/podway/procedures/aquarium-task-default-v3.yaml) | 10 + 17. Integer review ordinals, `refine` with `skip: {allowed: true, reason_required: true}`, optional downstream refinement evidence and minimal `manual_rework`. |
| [aquarium-design-v3.yaml](../../plugins/aquarium/assets/podway/procedures/aquarium-design-v3.yaml) | [aquarium-design-default-v3.yaml](../../plugins/aquarium/assets/podway/procedures/aquarium-design-default-v3.yaml) | 10 + 9. `required_when`, bounded lists, pinned `check_result` and `field: outcome`. Read-only drafts precede Base `approve-diff`. Unchanged pair also serves `execute`-mode in-flow Auto-Dossier `DOSSIER_PREP` (omitting `target.design.caller`, optional `XREFS` `--context-ref`, caller-owned post-completion `archive`, zero 6th family). |
| [aquarium-war-room-v3.yaml](../../plugins/aquarium/assets/podway/procedures/aquarium-war-room-v3.yaml) | [aquarium-war-room-default-v3.yaml](../../plugins/aquarium/assets/podway/procedures/aquarium-war-room-default-v3.yaml) | 10 + 9. Artifact and list evidence, `decide-cause-and-scope` empty/nonempty guards, product non-modification and approved Base diagnostic records. |
| [Delegated example Base](../../tests/fixtures/podway/delegated-example-v3.yaml) | [Delegated example Group](../../tests/fixtures/podway/delegated-example-default-v3.yaml) | Covers `binding_ref`, `role_ref`, `role_snapshot_digest`, `max_rounds`, `after_accept` and delegation acceptance/receipts. |

Alongside the five managed single-repo pairs above (which remain byte-identical, as does `.podway/procedures/`), Aquarium ships the additive reusable `initiative` family under `plugins/aquarium/assets/adaptive/reusable/`: [`initiative-v3.yaml`](../../plugins/aquarium/assets/adaptive/reusable/initiative-v3.yaml) (`aquarium-initiative-v3`, 7 nodes), [`initiative-default-v3.yaml`](../../plugins/aquarium/assets/adaptive/reusable/initiative-default-v3.yaml) (`aquarium-initiative-default-v3`, 5 nodes), and [`initiative-v3.binding.json`](../../plugins/aquarium/assets/adaptive/reusable/initiative-v3.binding.json) (`"family": "initiative"`, `"entrypoints": ["initiative-commander"]`, registered in `known-sources-v3.json` and `operation-contracts-v3.json`). Keep this pair strictly isolated to non-Git `DIRWS` workspaces (`workspace_kind: directory`, `0700`/`0600` under `~/.aquarium/initiative_podways/`) with `review_route: "not-applicable"`, `source == "user"` `master-final-acceptance` and record-only `achieved` closeout gates, guarded `group.return` verification, and multi-Epic same-repo archived-predecessor Validation `start` verification. Never install `initiative-v3.yaml` into a Git repository's `.podway/procedures/`.

Use reusable `node_definitions`, Action and Decision-local items and Decision
`reason: {required: true, prompt: ...}`. Keep required conditional controllers
unconditionally required and before their dependent `required_when` items.
The five pairs illustrate all seven types: `confirm`, `text`, `choice`,
`integer`, `list`, `artifact` and `check_result`. Pin `operation_id`,
`operation_digest` and `accepted_outcomes` on checks. Bound lists with
`max_item_length` and `max_total_length`. See Goal review for `equals`,
`at_least` and `at_most`, Design for `not_equals` and `field: outcome`,
and War Room for `empty` and `non_empty`. Declare
`scope: local|plan|execution_result` in evidence and guards. Use
`required: false` only when the consumer can operate without that evidence.
Native `block`, `unblock` and `retry` are runtime commands and use the
[current native contract](../../plugins/aquarium/references/podway-integration.md).
Their presence in the CLI does not establish a workflow authority.

At Design `discover` and `quality` and War Room `investigate` and `quality`,
the Coordinator owns secondary `control-direction`, `control-scope` and
`control-direction-evidence` from exact scope and authority. The primary
Executor returns factual evidence. `assess-quality` is an independent Action.

## Adaptive Procedure maintenance

The [adaptive contract](../../plugins/aquarium/references/adaptive-procedures.md)
and [mapped execution contract](../../plugins/aquarium/references/adaptive-execution.md)
own selected-source admission and execution. Preserve canonical/custom/formal
sources and admitted snapshots under their original supported contracts. Managed
host assets still require their authorized update.

Derive success from native session-goal outcomes and verify due assessment,
review, acceptance and effect-order relationships. Capability signatures recognize
equivalent structures without authenticating agents or requiring canonical
layouts. Keep Aquarium binding/fragment metadata outside native schemas and
validate both members and their joined interface with Podway and Aquarium qualification.

Resolve adopted definitions by native ID/version/digest across approved roots.
Keep bundles atomic, local, ignored and self-contained so recovery does not need
mutable origin libraries. Preserve adopted customization obligations while
keeping optional templates distinct. Task phase applicability follows actual work
and repository requirements.

Unexpected active-topology replacement needs actual consent before native atomic
preserve-start with current fences and same-key outcome recovery. Normal rework
and approved terminal successors retain their existing authority. Never emulate
the atomic transition with cancel-then-start, reset or deletion.

Pin canonical sources in fixed VM regressions. Adaptive checks use the admitted
mapping, actual work and fixture oracle. Commit driver/fixture changes before
installed use; permitted local helper checks remain separate from clean-candidate
gates. Candidate installation stays guest-only. Follow the
[acceptance scenarios](../../TESTING.md#adaptive-acceptance-scenarios) and
[VM continuation methods](../../tests/vm/README.md#adaptive-development-verification)
through representative delivery, rework, recovery and closeout.

Offer useful whole/fragment preservation at closeout after successful use. Apply
only the specifically accepted library diff after original finalization. Content
consent and its separate promotion commit grant may be requested together; broad
or consumed original-work grants do not cover promotion. Revalidate transformed
definitions and state their runtime limits. Preservation adds no mandatory Evaluator
round.

## Compatibility Evidence

Run the official v0.2.20 compatibility gate against the exact Aquarium
candidate in a physical disposable Git checkout under `/tmp`. Provision an
offline local `.venv` and set `PODWAY_BIN` to the verified physical binary
path before running `make test-podway-compat`. The gate refuses the live
canonical checkout. Its Store 18 runtime suite qualifies `XREFS`, standalone
directory workspaces, all managed and packaged pairs, and the in-flow
Auto-Dossier transition (`aquarium-design-v3` with `--context-ref` ->
caller-owned post-completion `handed-off` + `archive` -> zero-collision
`T01` start on `epic-handler-goal-v3` and `epic-squad-goal-v3`, plus
semantic-gap `approve-diff` stop/`not-achieved` -> zero-edit `not-required`
+ `archive` slot release). A Gaori run is eligible only when its project root,
process environment and evidence all belong to the disposable copy. Use
`$use-gaori` for that route and await the original run. The distribution gate
requires the official archive and checksum. Installed VM and Master
verification remain separate.

### Maintaining the compatibility matrix

- Register each native scenario exactly once in the centralized wait or terminal inventory. The inventory unit test owns the exact scenario and runtime-root counts.
- Share a runtime only between scenarios that reach terminal disposition. A scenario that returns with an active or otherwise nonterminal session must keep its own runtime root.
- Before each scenario in a reused runtime, restore the canonical Procedure bytes, reset scenario-local state, and renew the scenario deadline. Preserve runtime-level command sequencing and accumulated correction-case evidence.
- Keep the four-runtime concurrency limit unless an official-artifact run proves a different bound and verifies cleanup on both success and failure. Keep the configured Gaori timeout above the observed worst-case duration.
- When receipt fields or their meaning change, increase the receipt schema and update `TESTING.md`, the local-interface catalog, and focused unit assertions in the same change.

Procedure validators prove declaration and graph invariants only. Native scenario
tests cover executable routing and rejection behavior. Agent-observed scenarios
separately cover semantic choices such as review admission, Low settlement,
context recovery, approval boundaries, and owner handoffs. Report these evidence
classes separately and list any unrun observed-agent scenarios.
