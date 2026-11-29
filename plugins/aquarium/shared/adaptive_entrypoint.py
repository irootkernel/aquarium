"""Choose Podway applicability before importing native or source helpers."""

from pathlib import Path

ENTRYPOINTS = {"new-feature", "new-project", "refactor", "epic-squad"}


class EntryPointError(ValueError):
    code = "invalid-arguments"


def generation_for(selected=2, declaration=None):
    """Choose an explicit Aquarium contract independently of the Podway wire generation."""
    if type(selected) is not int or selected not in {2, 3}:
        raise EntryPointError("Unsupported Aquarium generation")
    if declaration is not None and (
        type(declaration) is not int or declaration != selected
    ):
        raise EntryPointError("Declared Aquarium generation differs from selection")
    return selected


def branch(repository, entrypoint, *, opt_out=False):
    """Run before native imports, inspection, source rendering or initialization."""
    if not isinstance(entrypoint, str) or entrypoint not in ENTRYPOINTS:
        if opt_out:
            raise EntryPointError(
                "Podway opt-out on this helper requires a Design entrypoint"
            )
        return None
    scope = Path(repository).expanduser().resolve()
    if entrypoint == "epic-squad":
        if not opt_out:
            return None
        return {
            "status": "podway-inapplicable",
            "reason": "explicit-opt-out",
            "entrypoint": entrypoint,
            "dispatch": None,
            "next_owner": "Coordinator",
            "requirements": [
                "Original Epic/Task criteria, both independent plan scopes and first result coverage",
                "One Active Writer, current evidence composition and unresolved obligations",
                "Exact delegated member/correction acceptance and separate unconsumed commit grants",
                "Independent assembled-Epic validation and actual user acceptance before final closeout",
            ],
        }
    git_backed = any((parent / ".git").exists() for parent in (scope, *scope.parents))
    if opt_out or (entrypoint == "new-project" and not git_backed):
        return {
            "status": "podway-inapplicable",
            "reason": "explicit-opt-out" if opt_out else "non-git-new-project",
            "entrypoint": entrypoint,
            "dispatch": None,
            "next_owner": "Coordinator",
            "document_write_mode": "scoped-worktree"
            if entrypoint == "new-feature"
            else "exact-diff",
            "requirements": [
                "Original entrypoint artifacts and independent grouped assessment",
                "Approved upstream leaves and separate PM clipboard authority",
                (
                    "Actual document scope, current target snapshots, same-scope corrections and final applied-content acceptance"
                    if entrypoint == "new-feature"
                    else "Exact document diff approval and current target snapshots"
                ),
                "Separate delivery-input commit authority; no product implementation",
            ],
        }
    return None
