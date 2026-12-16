"""Choose Podway applicability before importing native or source helpers."""

import os
import re
import stat
from pathlib import Path

ENTRYPOINTS = {
    "new-feature",
    "new-project",
    "refactor",
    "epic-squad",
    "initiative-commander",
}
WORKSPACE_KINDS = ("git_worktree", "directory")


class EntryPointError(ValueError):
    def __init__(self, message, *, code="invalid-arguments"):
        super().__init__(message)
        self.code = code


def _raise_workspace_error(error_cls, code, message):
    if error_cls is None:
        raise EntryPointError(message, code=code)
    raise error_cls(code, message)


def _has_enclosing_git(resolved):
    for parent in (resolved, *resolved.parents):
        git_entry = parent / ".git"
        if git_entry.exists() or git_entry.is_symlink():
            return True
        if (
            (parent / "HEAD").is_file()
            and (parent / "objects").is_dir()
            and (parent / "refs").is_dir()
        ):
            return True
    return False


def validate_directory_workspace_path(path, *, error_cls=None):
    """Fail-closed pre-canonicalization guards for Podway v0.2.20 directory workspaces."""
    if not isinstance(path, (str, Path)):
        _raise_workspace_error(
            error_cls, "WORKSPACE_PATH_UNSAFE", "Directory workspace path is invalid"
        )
    raw = str(path)
    if not raw.strip() or "\x00" in raw:
        _raise_workspace_error(
            error_cls, "WORKSPACE_PATH_UNSAFE", "Directory workspace path is invalid"
        )
    candidate = Path(raw).expanduser()
    try:
        metadata = os.lstat(candidate)
    except OSError:
        _raise_workspace_error(
            error_cls,
            "WORKSPACE_PATH_UNSAFE",
            f"Directory workspace must be an existing real directory: {raw}",
        )
        raise  # pragma: no cover
    if stat.S_ISLNK(metadata.st_mode):
        _raise_workspace_error(
            error_cls,
            "WORKSPACE_PATH_UNSAFE",
            "Directory workspace path cannot be a symlink leaf",
        )
    if not stat.S_ISDIR(metadata.st_mode):
        _raise_workspace_error(
            error_cls,
            "WORKSPACE_PATH_UNSAFE",
            "Directory workspace must be an existing directory",
        )
    try:
        resolved = candidate.resolve(strict=True)
    except OSError:
        _raise_workspace_error(
            error_cls,
            "WORKSPACE_PATH_UNSAFE",
            f"Directory workspace path cannot be resolved: {raw}",
        )
        raise  # pragma: no cover
    if resolved == resolved.parent:
        _raise_workspace_error(
            error_cls,
            "WORKSPACE_PATH_UNSAFE",
            "Directory workspace cannot be filesystem root",
        )
    if _has_enclosing_git(resolved):
        _raise_workspace_error(
            error_cls,
            "WORKSPACE_PATH_UNSAFE",
            "Directory workspace cannot be inside a Git repository",
        )
    return resolved


def detect_workspace_kind(path):
    """Inspect .podway/config.yaml without mutating state or following symlinks."""
    try:
        candidate = Path(path).expanduser()
        if candidate.is_symlink() or not candidate.is_dir():
            return "git_worktree"
        podway_dir = candidate / ".podway"
        config_path = podway_dir / "config.yaml"
        if (
            podway_dir.is_symlink()
            or config_path.is_symlink()
            or not config_path.is_file()
        ):
            return "git_worktree"
        text = config_path.read_bytes()[:65536].decode("utf-8", errors="strict")
    except (OSError, UnicodeDecodeError, TypeError, ValueError):
        return "git_worktree"
    has_v4 = bool(
        re.search(
            r"^\s*schema\s*:\s*['\"]?podway\.workspace/v4['\"]?\s*(?:#.*)?$",
            text,
            re.MULTILINE,
        )
    )
    has_dir = bool(
        re.search(
            r"^\s*workspace_kind\s*:\s*['\"]?directory['\"]?\s*(?:#.*)?$",
            text,
            re.MULTILINE,
        )
    )
    return "directory" if (has_v4 and has_dir) else "git_worktree"


def resolve_cli_selector_syntax(
    *,
    repository=None,
    workspace=None,
    worktree=None,
    workspace_kind=None,
    error_cls=None,
):
    """Validate CLI selector syntax without filesystem probes or config reads."""
    if workspace is not None and worktree is not None:
        _raise_workspace_error(
            error_cls,
            "invalid-arguments",
            "--workspace and --worktree are mutually exclusive",
        )
    supplied = [v for v in (repository, workspace, worktree) if v is not None]
    if not supplied:
        _raise_workspace_error(
            error_cls,
            "invalid-arguments",
            "Supply --repository, --workspace, or --worktree",
        )
    if len(supplied) > 1:
        _raise_workspace_error(
            error_cls,
            "invalid-arguments",
            "Supply only one of --repository, --workspace, or --worktree",
        )
    if workspace_kind is not None and workspace_kind not in WORKSPACE_KINDS:
        _raise_workspace_error(
            error_cls, "invalid-arguments", "Unsupported workspace kind"
        )
    if workspace_kind == "directory" and worktree is not None:
        _raise_workspace_error(
            error_cls,
            "invalid-arguments",
            "Directory workspace requires --workspace, not --worktree",
        )
    if workspace is not None:
        raw_path = workspace
        selector_flag = "--workspace"
    elif worktree is not None:
        raw_path = worktree
        selector_flag = "--worktree"
    else:
        raw_path = repository
        selector_flag = "--worktree"
    if not isinstance(raw_path, str) or not raw_path.strip() or "\x00" in raw_path:
        _raise_workspace_error(
            error_cls, "invalid-arguments", "Workspace target path must be nonempty"
        )
    return raw_path, selector_flag


def resolve_cli_workspace_target(
    *,
    repository=None,
    workspace=None,
    worktree=None,
    workspace_kind=None,
    error_cls=None,
):
    """Resolve mutually exclusive --repository/--workspace/--worktree CLI selectors."""
    raw_path, selector_flag = resolve_cli_selector_syntax(
        repository=repository,
        workspace=workspace,
        worktree=worktree,
        workspace_kind=workspace_kind,
        error_cls=error_cls,
    )
    kind = workspace_kind
    if kind is None:
        if workspace is not None:
            candidate = Path(raw_path).expanduser()
            if candidate.is_symlink():
                try:
                    target = candidate.resolve(strict=True)
                except OSError:
                    _raise_workspace_error(
                        error_cls,
                        "WORKSPACE_PATH_UNSAFE",
                        "Workspace selector symlink target is unsafe",
                    )
                if not _has_enclosing_git(target):
                    _raise_workspace_error(
                        error_cls,
                        "WORKSPACE_PATH_UNSAFE",
                        "Directory workspace path cannot be a symlink leaf",
                    )
            kind = detect_workspace_kind(raw_path)
        else:
            kind = "git_worktree"
    if kind == "directory":
        resolved = validate_directory_workspace_path(raw_path, error_cls=error_cls)
        selector_flag = "--workspace"
    else:
        resolved = Path(raw_path).expanduser().resolve()
    return raw_path, resolved, kind, selector_flag


def generation_for(selected=3, declaration=None):
    """Choose an explicit Aquarium contract independently of the Podway wire generation."""
    if type(selected) is not int or selected != 3:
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
    if entrypoint == "initiative-commander":
        if not opt_out:
            return None
        return {
            "status": "podway-inapplicable",
            "reason": "explicit-opt-out",
            "entrypoint": entrypoint,
            "dispatch": None,
            "next_owner": "Commander",
            "requirements": [
                "Read-only cross-repo discovery, resolved Initiative Execution SOT and upfront Master Initiative Execution Envelope",
                "Per-repository roadmap sole authority, isolated Tier-1/Tier-2 verification and owning-repo remediation",
                "Master source == 'user' escalation for child Epic P06 plans, child closeouts, interactive CLI prompts and exact-diff commits",
                "Final Master Initiative acceptance, live Git/roadmap re-read on resume and zero ~/.aquarium/initiative_podways/ creation",
            ],
        }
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
