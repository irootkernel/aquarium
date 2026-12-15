from __future__ import annotations

import importlib.util
import json
import os
import shlex
import subprocess
import sys
from collections.abc import Callable
from pathlib import Path
from typing import Any

import pytest

ROOT = Path(__file__).resolve().parents[1]
HOOK = ROOT / "plugins/aquarium/hooks/task_commit_gate.py"


def load_hook_module() -> Any:
    spec = importlib.util.spec_from_file_location("task_commit_gate_subject", HOOK)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def configure_identity(
    repo: Path,
    *,
    name: str = "Repository User",
    email: str = "repository@example.invalid",
    scope: str = "--local",
) -> None:
    subprocess.run(
        ["git", "-C", str(repo), "config", scope, "user.name", name], check=True
    )
    subprocess.run(
        ["git", "-C", str(repo), "config", scope, "user.email", email], check=True
    )


def run_hook(
    cwd: Path, command: str, env: dict[str, str] | None = None
) -> dict[str, Any] | None:
    payload = {"tool_input": {"command": command}, "cwd": str(cwd)}
    process_env = os.environ.copy()
    if env:
        process_env.update(env)
    result = subprocess.run(
        [sys.executable, str(HOOK)],
        input=json.dumps(payload),
        text=True,
        capture_output=True,
        check=True,
        env=process_env,
    )
    assert result.stderr == ""
    return json.loads(result.stdout) if result.stdout else None


def run_raw_hook(
    raw_stdin: str, env: dict[str, str] | None = None
) -> subprocess.CompletedProcess[str]:
    process_env = os.environ.copy()
    if env:
        process_env.update(env)
    return subprocess.run(
        [sys.executable, str(HOOK)],
        input=raw_stdin,
        text=True,
        capture_output=True,
        check=False,
        env=process_env,
    )


def assert_denied(result: dict[str, Any] | None) -> None:
    assert result is not None
    output = result["hookSpecificOutput"]
    assert output["permissionDecision"] == "deny"
    assert output["permissionDecisionReason"].strip()


@pytest.fixture
def make_repo(tmp_path: Path) -> Callable[[str | None], Path]:
    counter = 0

    def _factory(roadmap: str | None = None) -> Path:
        nonlocal counter
        repo = tmp_path / f"repo-{counter}"
        counter += 1
        repo.mkdir()
        subprocess.run(["git", "init", "-q", str(repo)], check=True)
        (repo / "app.txt").write_text("content\n", encoding="utf-8")
        subprocess.run(["git", "-C", str(repo), "add", "app.txt"], check=True)
        if roadmap is not None:
            path = repo / "docs/product-roadmap.md"
            path.parent.mkdir()
            path.write_text(roadmap, encoding="utf-8")
            subprocess.run(
                ["git", "-C", str(repo), "add", "docs/product-roadmap.md"],
                check=True,
            )
        return repo

    return _factory


def test_direct_commit_in_roadmap_repository_is_denied(
    make_repo: Callable[[str | None], Path],
) -> None:
    repo = make_repo("TASK-1 | In Progress\n")
    configure_identity(repo)
    result = run_hook(repo, "git commit -m 'work'")
    assert_denied(result)


def test_gate_marker_allows_task_commit(
    make_repo: Callable[[str | None], Path],
) -> None:
    repo = make_repo("TASK-1 | In Review\n")
    configure_identity(repo)
    result = run_hook(
        repo,
        "AQUARIUM_COMMIT_GATE=task-commit-v1 git commit -m 'work'",
    )
    assert result is None


def test_gate_marker_rejects_global_only_identity(
    make_repo: Callable[[str | None], Path],
) -> None:
    repo = make_repo("TASK-1 | In Review\n")
    global_config = repo / "global.gitconfig"
    global_config.write_text(
        "[user]\n\tname = Global User\n\temail = global@example.invalid\n",
        encoding="utf-8",
    )
    result = run_hook(
        repo,
        "AQUARIUM_COMMIT_GATE=task-commit-v1 git commit -m work",
        {"GIT_CONFIG_GLOBAL": str(global_config)},
    )
    assert_denied(result)


def test_gate_marker_rejects_command_scope_identity(
    make_repo: Callable[[str | None], Path],
) -> None:
    repo = make_repo("TASK-1 | In Review\n")
    result = run_hook(
        repo,
        "AQUARIUM_COMMIT_GATE=task-commit-v1 git commit -m work",
        {
            "GIT_CONFIG_COUNT": "2",
            "GIT_CONFIG_KEY_0": "user.name",
            "GIT_CONFIG_VALUE_0": "Command User",
            "GIT_CONFIG_KEY_1": "user.email",
            "GIT_CONFIG_VALUE_1": "command@example.invalid",
        },
    )
    assert_denied(result)


@pytest.mark.parametrize(
    ("key", "value"),
    [
        ("user.name", "Repository User"),
        ("user.email", "repository@example.invalid"),
        ("user.name", ""),
        ("user.email", ""),
    ],
)
def test_gate_marker_rejects_partial_or_empty_local_identity(
    make_repo: Callable[[str | None], Path], key: str, value: str
) -> None:
    repo = make_repo("TASK-1 | In Review\n")
    subprocess.run(
        ["git", "-C", str(repo), "config", "--local", key, value],
        check=True,
    )
    assert_denied(
        run_hook(
            repo,
            "AQUARIUM_COMMIT_GATE=task-commit-v1 git commit -m work",
        )
    )


def test_gate_marker_allows_worktree_identity(
    make_repo: Callable[[str | None], Path],
) -> None:
    repo = make_repo("TASK-1 | In Review\n")
    subprocess.run(
        ["git", "-C", str(repo), "config", "extensions.worktreeConfig", "true"],
        check=True,
    )
    configure_identity(repo, scope="--worktree")
    assert (
        run_hook(
            repo,
            "AQUARIUM_COMMIT_GATE=task-commit-v1 git commit -m work",
        )
        is None
    )


def test_pinned_identity_ignores_environment_and_config_overrides(
    make_repo: Callable[[str | None], Path],
) -> None:
    repo = make_repo("TASK-1 | In Review\n")
    expected_name = "Repository User"
    expected_email = "repository@example.invalid"
    configure_identity(repo, name=expected_name, email=expected_email)
    global_config = repo / "global.gitconfig"
    global_config.write_text(
        "[author]\n"
        "\tname = Wrong Config Author\n"
        "\temail = wrong-config-author@example.invalid\n"
        "[committer]\n"
        "\tname = Wrong Config Committer\n"
        "\temail = wrong-config-committer@example.invalid\n",
        encoding="utf-8",
    )
    command = " ".join(
        [
            "env",
            "-u GIT_AUTHOR_NAME",
            "-u GIT_AUTHOR_EMAIL",
            "-u GIT_COMMITTER_NAME",
            "-u GIT_COMMITTER_EMAIL",
            "AQUARIUM_COMMIT_GATE=task-commit-v1",
            "git",
            f"-c user.name={shlex.quote(expected_name)}",
            f"-c user.email={shlex.quote(expected_email)}",
            f"-c author.name={shlex.quote(expected_name)}",
            f"-c author.email={shlex.quote(expected_email)}",
            f"-c committer.name={shlex.quote(expected_name)}",
            f"-c committer.email={shlex.quote(expected_email)}",
            "commit -qm work",
        ]
    )
    assert run_hook(repo, command) is None
    process_env = os.environ.copy()
    process_env.update(
        {
            "GIT_CONFIG_GLOBAL": str(global_config),
            "GIT_AUTHOR_NAME": "Wrong Author",
            "GIT_AUTHOR_EMAIL": "wrong-author@example.invalid",
            "GIT_COMMITTER_NAME": "Wrong Committer",
            "GIT_COMMITTER_EMAIL": "wrong-committer@example.invalid",
        }
    )
    subprocess.run(command, cwd=repo, shell=True, check=True, env=process_env)
    identity = (
        subprocess.run(
            ["git", "-C", str(repo), "show", "-s", "--format=%an%x00%ae%x00%cn%x00%ce"],
            check=True,
            stdout=subprocess.PIPE,
        )
        .stdout.rstrip(b"\n")
        .split(b"\0")
    )
    assert identity == [
        expected_name.encode(),
        expected_email.encode(),
        expected_name.encode(),
        expected_email.encode(),
    ]


def test_repository_without_roadmap_is_untouched(
    make_repo: Callable[[str | None], Path],
) -> None:
    repo = make_repo(None)
    assert run_hook(repo, "git commit -m 'work'") is None


def test_roadmap_without_lifecycle_vocabulary_is_untouched(
    make_repo: Callable[[str | None], Path],
) -> None:
    repo = make_repo("Ideas for later\n")
    assert run_hook(repo, "git commit -m 'work'") is None


def test_lowercase_prose_is_not_lifecycle_evidence(
    make_repo: Callable[[str | None], Path],
) -> None:
    repo = make_repo(
        "Milestones completed in 2024; blocked upstream work is discussed.\n"
    )
    assert run_hook(repo, "git commit -m work") is None


def test_quoted_git_text_is_not_treated_as_a_commit(
    make_repo: Callable[[str | None], Path],
) -> None:
    repo = make_repo("TASK-1 | Completed\n")
    assert run_hook(repo, "echo 'git commit -m work'") is None


def test_multiline_commit_message_is_denied(
    make_repo: Callable[[str | None], Path],
) -> None:
    repo = make_repo("TASK-1 | In Progress\n")
    assert_denied(run_hook(repo, 'git commit -m "subject\nbody"'))


def test_quoted_heredoc_marker_in_multiline_message_is_not_masked(
    make_repo: Callable[[str | None], Path],
) -> None:
    repo = make_repo("TASK-1 | In Progress\n")
    command = 'git commit -m "subject\n<<EOF\nbody\nEOF\nclosing"'
    assert_denied(run_hook(repo, command))


def test_line_continued_commit_is_denied(
    make_repo: Callable[[str | None], Path],
) -> None:
    repo = make_repo("TASK-1 | In Review\n")
    assert_denied(run_hook(repo, "git \\\ncommit -m work"))


def test_commit_after_command_newline_is_denied(
    make_repo: Callable[[str | None], Path],
) -> None:
    repo = make_repo("TASK-1 | Deferred\n")
    assert_denied(run_hook(repo, "echo ready\ngit commit -m work"))


def test_commit_with_heredoc_message_is_denied(
    make_repo: Callable[[str | None], Path],
) -> None:
    repo = make_repo("TASK-1 | Completed\n")
    command = "git commit -F - <<'EOF'\nsubject\nbody\nEOF\n"
    assert_denied(run_hook(repo, command))


def test_git_commit_text_inside_heredoc_is_ignored(
    make_repo: Callable[[str | None], Path],
) -> None:
    repo = make_repo("TASK-1 | Completed\n")
    command = "cat <<'EOF'\ngit commit -m not-real\nEOF\n"
    assert run_hook(repo, command) is None


def test_command_substitution_text_inside_heredoc_is_ignored(
    make_repo: Callable[[str | None], Path],
) -> None:
    repo = make_repo("TASK-1 | Completed\n")
    command = "cat <<'EOF'\n$(git commit -m not-real)\nEOF\n"
    assert run_hook(repo, command) is None


def test_command_substitution_inside_expanding_heredoc_is_denied(
    make_repo: Callable[[str | None], Path],
) -> None:
    repo = make_repo("TASK-1 | Completed\n")
    command = "cat <<EOF\n$(git commit -m real)\nEOF\n"
    assert_denied(run_hook(repo, command))


def test_command_substitution_inside_backslash_quoted_heredoc_is_ignored(
    make_repo: Callable[[str | None], Path],
) -> None:
    repo = make_repo("TASK-1 | Completed\n")
    command = "cat <<\\EOF\n$(git commit -m not-real)\nEOF\n"
    assert run_hook(repo, command) is None


@pytest.mark.parametrize("marker", ('E"OF"', "'E'OF"))
def test_commit_after_mixed_quoted_heredoc_is_denied(
    make_repo: Callable[[str | None], Path], marker: str
) -> None:
    repo = make_repo("TASK-1 | Completed\n")
    command = f"cat <<{marker}\nnot a command\nEOF\ngit commit -m real\n"
    assert_denied(run_hook(repo, command))


@pytest.mark.parametrize(
    ("marker", "delimiter"),
    [
        ('"E\\OF"', "E\\OF"),
        ("$'EOF'", "EOF"),
        ('$"EOF"', "EOF"),
    ],
)
def test_commit_after_extended_quoted_heredoc_is_denied(
    make_repo: Callable[[str | None], Path], marker: str, delimiter: str
) -> None:
    repo = make_repo("TASK-1 | Completed\n")
    command = f"cat <<{marker}\nnot a command\n{delimiter}\ngit commit -m real\n"
    assert_denied(run_hook(repo, command))


def test_commit_after_heredoc_is_denied(
    make_repo: Callable[[str | None], Path],
) -> None:
    repo = make_repo("TASK-1 | Completed\n")
    command = "cat <<'EOF'\nnot a command\nEOF\ngit commit -m real\n"
    assert_denied(run_hook(repo, command))


def test_commit_prefix_before_lexical_error_is_denied(
    make_repo: Callable[[str | None], Path],
) -> None:
    repo = make_repo("TASK-1 | Completed\n")
    assert_denied(run_hook(repo, 'git commit -m "unfinished'))


def test_git_dash_c_and_cd_are_resolved(
    make_repo: Callable[[str | None], Path],
) -> None:
    repo = make_repo("TASK-1 | Deferred\n")
    parent = repo.parent
    assert_denied(run_hook(parent, f"git -C {repo.name} commit -m work"))
    assert_denied(run_hook(parent, f"cd {repo.name} && git commit -m work"))
    assert_denied(run_hook(repo, "cd definitely-missing || git commit -m work"))
    assert run_hook(repo, "cd . || git commit -m work") is None
    assert run_hook(repo, "cd definitely-missing && echo skipped && git commit") is None
    assert run_hook(repo, "cd . || echo skipped || git commit") is None


def test_env_chdir_and_git_worktree_retargeting_are_resolved(
    make_repo: Callable[[str | None], Path],
) -> None:
    repo = make_repo("TASK-1 | In Progress\n")
    outside = repo.parent

    assert_denied(run_hook(outside, f"env -C {repo} git commit -m work"))
    assert_denied(run_hook(outside, f"env -u LC_ALL -C {repo} git commit -m work"))
    assert_denied(run_hook(outside, f"env -P /usr/bin -C {repo} git commit -m work"))
    assert_denied(run_hook(outside, f"env -S 'git -C {repo} commit -m work'"))
    assert_denied(run_hook(outside, f"env -C{repo} git commit -m work"))
    assert_denied(run_hook(outside, f"env -iC{repo} git commit -m work"))
    assert_denied(run_hook(outside, f"env '-Sgit -C {repo} commit -m work'"))
    assert_denied(run_hook(repo, "exec git commit -m work"))
    assert_denied(run_hook(repo, "time git commit -m work"))
    assert_denied(
        run_hook(
            outside,
            f"git --git-dir={repo / '.git'} --work-tree={repo} commit -m work",
        )
    )
    assert_denied(
        run_hook(
            outside,
            f"git --work-tree={repo.name} --git-dir={repo.name}/.git commit -m work",
        )
    )
    assert_denied(
        run_hook(
            outside,
            f"GIT_DIR={repo / '.git'} GIT_WORK_TREE={repo} git commit -m work",
        )
    )
    assert_denied(
        run_hook(
            outside,
            f"env GIT_DIR={repo / '.git'} GIT_WORK_TREE={repo} git commit -m work",
        )
    )
    assert_denied(
        run_hook(
            outside,
            f"env GIT_DIR={repo / '.git'} GIT_WORK_TREE={repo} env git commit",
        )
    )
    git_link = outside / "roadmap-git-link"
    git_link.symlink_to(repo / ".git")
    assert_denied(run_hook(outside, f"git --git-dir={git_link} commit -m work"))
    assert_denied(
        run_hook(outside, f"git -C {repo.name} --git-dir=.git commit -m work")
    )
    assert_denied(run_hook(outside, f"git -C {repo.name} --work-tree=. commit -m work"))


@pytest.mark.parametrize(
    "command",
    [
        "{ git commit -m work; }",
        "( git commit -m work )",
        "(git commit -m work)",
        "! git commit -m work",
        "if true; then git commit -m work; fi",
        "case x in x) git commit -m work;; esac",
        "case x in x)git commit -m work;;esac",
        "commit_now() { git commit -m work; }; commit_now",
        'f() { git commit -m work; }; echo "$(f)"',
        "function commit_now { git commit -m work; }; commit_now",
        "function commit_now() ( git commit -m work ); commit_now",
        "echo `git commit -m work`",
        "echo <(git commit -m work)",
        "diff <(command git commit -m $(echo work)) expected",
        r"echo `echo \`git commit -m work\``",
    ],
)
def test_shell_construct_commit_is_denied(
    make_repo: Callable[[str | None], Path], command: str
) -> None:
    repo = make_repo("TASK-1 | In Progress\n")
    assert_denied(run_hook(repo, command))


@pytest.mark.parametrize(
    "command",
    [
        "case x in y) git commit -m work;; esac",
        "if false; then git commit -m work; fi",
        "while false; do git commit -m work; done",
        "until true; do git commit -m work; done",
        "commit_now() { git commit -m work; }",
        "function commit_now { git commit -m work; }",
        "echo '`git commit -m work`'",
        "echo '<(git commit -m work)'",
        'echo "<(git commit -m work)"',
        r"echo \`git commit -m work\`",
        r"echo \<\(git commit -m work\)",
    ],
)
def test_unreachable_or_quoted_shell_commit_is_allowed(
    make_repo: Callable[[str | None], Path], command: str
) -> None:
    repo = make_repo("TASK-1 | In Progress\n")
    assert run_hook(repo, command) is None


@pytest.mark.parametrize(
    "template",
    [
        "exec env -C {repo} git commit -m work",
        "time env -C {repo} git commit -m work",
        "nohup env -C {repo} git commit -m work",
        "time command git -C {repo} commit -m work",
    ],
)
def test_wrapped_env_chdir_commit_is_denied(
    make_repo: Callable[[str | None], Path], template: str
) -> None:
    repo = make_repo("TASK-1 | In Progress\n")
    assert_denied(run_hook(repo.parent, template.format(repo=repo)))


def test_marker_text_outside_git_environment_does_not_bypass(
    make_repo: Callable[[str | None], Path],
) -> None:
    repo = make_repo("TASK-1 | In Progress\n")
    command = "echo AQUARIUM_COMMIT_GATE=task-commit-v1; git commit -m work"
    assert_denied(run_hook(repo, command))


@pytest.mark.parametrize(
    "command",
    [
        "AQUARIUM_COMMIT_GATE=task-commit-v1 env -i git commit",
        "AQUARIUM_COMMIT_GATE=task-commit-v1 env -u AQUARIUM_COMMIT_GATE git commit",
        "AQUARIUM_COMMIT_GATE=task-commit-v1 env AQUARIUM_COMMIT_GATE=wrong git commit",
        "AQUARIUM_COMMIT_GATE=task-commit-v1 AQUARIUM_COMMIT_GATE=wrong git commit",
    ],
)
def test_removed_or_overridden_gate_marker_does_not_bypass(
    make_repo: Callable[[str | None], Path], command: str
) -> None:
    repo = make_repo("TASK-1 | In Progress\n")
    assert_denied(run_hook(repo, command))


def test_tracked_roadmap_symlink_is_not_followed(
    make_repo: Callable[[str | None], Path], tmp_path: Path
) -> None:
    repo = make_repo(None)
    external = tmp_path / "external"
    external.mkdir()
    target = external / "external-roadmap.md"
    target.write_text("TASK-1 | In Review\n", encoding="utf-8")
    symlink = repo / "roadmap.md"
    symlink.symlink_to(target)
    subprocess.run(["git", "-C", str(repo), "add", "roadmap.md"], check=True)
    assert run_hook(repo, "git commit -m work") is None


def test_is_agy_payload_and_unit_extraction(
    make_repo: Callable[[str | None], Path],
) -> None:
    gate = load_hook_module()
    assert gate.is_agy_payload({"toolCall": {"args": {}}}) is True
    assert gate.is_agy_payload({"toolCall": None}) is False
    assert gate.is_agy_payload({"tool_input": {"command": "echo ok"}}) is False

    repo = make_repo("TASK-1 | In Progress\n")
    configure_identity(repo)
    assert (
        gate.denial_reason(
            {
                "toolCall": {
                    "args": {"CommandLine": "git commit -m work", "Cwd": str(repo)}
                }
            }
        )
        == gate.MISSING_GATE_REASON
    )
    assert (
        gate.denial_reason(
            {
                "toolCall": {"args": {"command": "git commit -m work"}},
                "cwd": str(repo),
            }
        )
        == gate.MISSING_GATE_REASON
    )
    assert gate.denial_reason({"toolCall": {"args": "malformed"}}) is None
    assert gate.denial_reason({"toolCall": {"args": {"CommandLine": 123}}}) is None
    assert gate.denial_reason({"tool_input": "malformed"}) is None
    assert gate.denial_reason({"tool_input": {"command": 123}}) is None


def test_agy_allow_deny_and_missing_identity_via_subprocess(
    make_repo: Callable[[str | None], Path],
) -> None:
    gate = load_hook_module()
    repo = make_repo("TASK-1 | In Progress\n")
    configure_identity(repo)
    gated = "AQUARIUM_COMMIT_GATE=task-commit-v1 git commit -m 'work'"
    direct = "git commit -m 'work'"

    # AGY: CommandLine + Cwd and fallback command + payload cwd
    for payload_fn in (
        lambda cmd: {
            "toolCall": {
                "name": "run_command",
                "args": {"CommandLine": cmd, "Cwd": str(repo)},
            }
        },
        lambda cmd: {
            "toolCall": {"name": "run_command", "args": {"command": cmd}},
            "cwd": str(repo),
        },
    ):
        denied = run_raw_hook(json.dumps(payload_fn(direct)))
        assert denied.returncode == 0
        assert denied.stderr == ""
        assert json.loads(denied.stdout) == {
            "decision": "deny",
            "reason": gate.MISSING_GATE_REASON,
        }
        assert len(denied.stdout.splitlines()) == 1

        allowed = run_raw_hook(json.dumps(payload_fn(gated)))
        assert allowed.returncode == 0
        assert allowed.stdout == ""
        assert allowed.stderr == ""

        non_commit = run_raw_hook(json.dumps(payload_fn("echo ok")))
        assert non_commit.returncode == 0
        assert non_commit.stdout == ""
        assert non_commit.stderr == ""

    # AGY missing repository identity emits PreToolUse deny JSON + exit 0
    no_identity_repo = make_repo("TASK-1 | In Progress\n")
    missing_identity = run_raw_hook(
        json.dumps(
            {"toolCall": {"args": {"CommandLine": gated, "Cwd": str(no_identity_repo)}}}
        )
    )
    assert missing_identity.returncode == 0
    assert missing_identity.stderr == ""
    assert json.loads(missing_identity.stdout) == {
        "decision": "deny",
        "reason": gate.MISSING_IDENTITY_REASON,
    }
    assert len(missing_identity.stdout.splitlines()) == 1


@pytest.mark.parametrize("host", ("claude", "codex", "zcode"))
def test_non_agy_host_allow_and_deny_contracts_via_subprocess(
    make_repo: Callable[[str | None], Path], host: str
) -> None:
    gate = load_hook_module()
    repo = make_repo("TASK-1 | In Progress\n")
    configure_identity(repo)
    gated = "AQUARIUM_COMMIT_GATE=task-commit-v1 git commit -m 'work'"
    direct = "git commit -m 'work'"

    def build_payload(cmd: str) -> dict[str, Any]:
        return {
            "hook_event_name": "PreToolUse",
            "tool_name": "Bash",
            "tool_input": {"command": cmd},
            "cwd": str(repo),
        }

    denied = run_raw_hook(json.dumps(build_payload(direct)))
    assert denied.returncode == 0, host
    assert denied.stderr == ""
    assert json.loads(denied.stdout) == {
        "hookSpecificOutput": {
            "hookEventName": "PreToolUse",
            "permissionDecision": "deny",
            "permissionDecisionReason": gate.MISSING_GATE_REASON,
        }
    }
    assert len(denied.stdout.splitlines()) == 1

    allowed = run_raw_hook(json.dumps(build_payload(gated)))
    assert allowed.returncode == 0, host
    assert allowed.stdout == ""
    assert allowed.stderr == ""


@pytest.mark.parametrize(
    "raw_builder",
    [
        lambda _repo: "{not-json",
        lambda _repo: "[]",
        lambda _repo: json.dumps({"toolCall": {"args": "malformed"}}),
        lambda _repo: json.dumps({"toolCall": {"args": {"CommandLine": 123}}}),
        lambda repo: json.dumps({"tool_input": "malformed", "cwd": str(repo)}),
        lambda repo: json.dumps({"tool_input": {"command": 123}, "cwd": str(repo)}),
    ],
)
def test_malformed_payloads_exit_cleanly_across_hosts(
    make_repo: Callable[[str | None], Path],
    raw_builder: Callable[[Path], str],
) -> None:
    repo = make_repo("TASK-1 | In Progress\n")
    configure_identity(repo)
    result = run_raw_hook(raw_builder(repo))
    assert result.returncode == 0
    assert result.stdout == ""
    assert result.stderr == ""
