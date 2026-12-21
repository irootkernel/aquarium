---
name: document-update
description: "Maintain canonical documents and applicable guides within an explicit scope. Use when $aquarium:document-update is explicitly requested or assigned as due document work."
disable-model-invocation: true
---

# Document Update

Use the repository, approved scope, affected paths, original sources, language
and allowed document effects in the explicit request or current assignment.
A roadmap Task ID is optional. Resolve paths inside the named repository and
read the original sources before editing. Report any missing or conflicting
authority for the affected paths.

## Maintain the canonical sources

Use the repository's documentation index and
[documentation governance](../../references/documentation-governance.md) to
find the canonical source for each change. Check the requested language against
repository policy. Put durable details in the document that owns them.

Read applicable root, ancestor and local instructions. Use the
[directory guidance contract](../../references/directory-agent-guidance.md) to
maintain affected existing guides, including those outside adopted coverage.
Add guides for new feature boundaries within declared coverage when authorized.
Outside coverage, report missing guidance without backfilling it.

Apply only edits whose paths and effects are expressly permitted. Return the
exact proposed edits when permission is missing or the request calls for a
proposal. Route roadmap status changes to the workflow that owns lifecycle.
Route dossier deletion to the separately authorized last-consumer closeout
under the [execution SOT contract](../../references/epic-execution-sot.md).
Staging, commit, native workflow actions and publication require their own
authority. [Task Document](../task-document/SKILL.md) retains its existing
Task-handler and direct-resume contracts.

## Check and return the result

Resolve the repository's release-note enrollment and exact decision under the
[release notes contract](../../references/release-notes.md). Include the exact
approved entry only when its edit is authorized. If an entry is due and its
wording or edit is still pending approval, return the exact proposal.

Complete the required language-appropriate final prose pass and applicable
documentation checks for the delivered scope. Preserve source meaning,
identifiers, commands and approved text. Apply
[artifact cleanup](../../references/artifact-cleanup.md) to remove disposable
prose-pass and documentation-check scratch artifacts (including untracked
`$humanize-korean` `_workspace/` directories) before returning. Report any pass,
check, or unresolved cleanup still due.

Return the original sources and canonical owners, changed paths and effects or
the exact proposed edits, affected guide maintenance, the release-note decision
or proposal, the prose-pass result and checks, and any uncovered scope with
its owner or missing authority.
