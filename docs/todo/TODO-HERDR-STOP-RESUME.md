# Stop and resume Aquarium work across projects

Let users invoke `aquarium:stop-herdr` from any local project before an Aquarium
upgrade or host reboot. The command coordinates running Aquarium workflows
across the user's local `herdr-core` (`hc`) sessions. After maintenance,
`aquarium:resume-herdr` continues those workflows in their original projects and
worktrees. [`EPIC-069`](../roadmap/README.md#epic-069-retire-herdr-tui-and-dev-herdr-and-unify-supervision-on-single-herdr-core-c-prefixed-non-focus-agent-panes)
(retiring `herdr-tui` / `dev-herdr` and unifying supervision on single
`herdr-core` `[C]` agent panes) precedes this candidate.

## Scope and recovery record

The initial scope is the main agent of each local Task, Epic or Release Handler
and Epic or Release Squad workflow. The workflow marks its main agent when it
starts, so users can launch work normally in any project. A visible attachment
to a managed terminal counts as a view of the same agent. If Aquarium work is
visible but automation cannot verify its main or stop confirmation, report the
gap and withhold the shutdown-ready result.

Create a user-private record for each stop request at
`~/.aquarium/herdr/stop/<UTC timestamp>-<unique ID>/data.json` (or under
`${ROOT_KERNEL_HOME:-~/.root-kernel}/aquarium/` when adopted post-Wave 4B).
Save the selected targets before dispatching requests and update the record
atomically as each target responds. For each main, retain the original project
and worktree, workflow owner and durable session identity, `herdr-core` runtime
address (`endpoint` `core.id` and `terminal`), stop and resume status, and the
handoff reference when one is needed. Use the work session to match an agent
after restoration, since `core.id` and terminal identifiers change across daemon
restarts. Git, Podway and the original tool still supply current work state when
resuming. [Project-state authority](../architecture-decision-records/0003-no-central-aquarium-state.md)

## Tasks and acceptance

1. **Discover main agents across local projects.** Identify the workflow's
   actual main across reachable `herdr-core` sessions (`default` and custom
   `HC_SESSION` sockets) and associate it with its durable session and original
   worktree. Test two `herdr-core` sessions with overlapping terminal names, a
   `[C]` supervised child/Coordinator main, and a second view of an existing
   main. The project invoking the command has no effect on the target set.
2. **Stop at a confirmed checkpoint.** Open one host-wide stop request and
   hold new Aquarium workflow starts before fixing the target set. Existing
   mains check for the request before new assignments or effects. They wait for
   their helpers, receive their results, and settle pending external work
   through its owning tool. Each main records the next safe action and any needed
   handoff before acknowledging the stop. The initiating pane reports each
   project's outcome and says shutdown is safe only after every target is
   confirmed. Approval waits and uncertain work remain visible. Reinvocation
   reads the open request and continues waiting.
3. **Resume the same workflows.** Read the open stop record from any project.
   Resume confirmed targets after checking their current worktree and retained
   session state. Reuse a matching restored main when present. Otherwise
   continue the original workflow through its native resume and handoff
   contract. Start fresh `[C]` helpers only for work that is still due. Record
   resumption per main and reconcile an uncertain launch before retrying it,
   so a repeated request cannot start a second main. Report mismatches and
   leave the affected target pending. Close the request and allow new workflow
   starts once all targets have resumed.
4. **Rehearse multi-project maintenance.** In the dedicated UTM VM, start work
   across multiple projects and `herdr-core` sessions while `[C]` helpers are
   active, then stop from another project. Confirm result collection, durable
   acknowledgement and shutdown readiness. After an upgrade or user-controlled
   reboot, confirm that one resume invocation continues each original workflow.
   Exercise an approval wait, interrupted stop, already restored main, and
   changed worktree or session. Keep the observed outcomes with the exact
   installed candidate.

The user's shutdown and reboot remain separate operations. For retained
workflows that cannot acknowledge a stop, use the owning workflow's existing
handoff and show them as unresolved in the aggregate result. Adoption assigns
roadmap IDs and a target release. Record the accepted scope and ownership of
the per-request record in an ADR.

- [Existing stop and resume rules](../../plugins/aquarium/references/podway-integration.md#handle-in-progress-stop-requests)
- [Existing handoff evidence](../../plugins/aquarium/references/plan-handoff.md#report-the-handoff)
- [Role identity and assignment recovery](../../plugins/aquarium/references/workflow-roles.md)
