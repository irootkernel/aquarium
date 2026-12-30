"""Version inventory behavior, with isolated executables and HTTP responses."""

import importlib.util
import json
import shutil
import subprocess
import sys
import urllib.error
from pathlib import Path

import pytest

pytestmark = pytest.mark.legacy_v01_adaptive

ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "plugins/aquarium/skills/version/scripts/inspect_versions.py"
spec = importlib.util.spec_from_file_location("version_inspection", SCRIPT)
versions = importlib.util.module_from_spec(spec)
spec.loader.exec_module(versions)


def stable(tag="v9.0.0"):
    return {"tag_name": tag, "draft": False, "prerelease": False}


def test_plugin_uses_exact_package_not_cwd(tmp_path, monkeypatch):
    path = tmp_path / ".codex-plugin/plugin.json"
    path.parent.mkdir()
    path.write_text(json.dumps({"name": "aquarium", "version": "1.2.3"}))
    monkeypatch.chdir("/")
    assert versions.local_plugin(tmp_path)["version"] == "1.2.3"
    path.write_text("{}")
    assert versions.local_plugin(tmp_path)["status"] == "invalid_metadata"
    path.unlink()
    assert versions.local_plugin(tmp_path)["status"] == "unavailable"


@pytest.mark.parametrize(
    "name",
    [
        "sanho",
        "dolgorae",
        "mulgae",
        "gaori",
        "sorage",
        "podway",
        "haepari",
        "herdr",
        "ouroboros",
    ],
)
def test_only_native_version_commands(name, monkeypatch):
    selected = []

    def which(name):
        selected.append(name)
        return "/bin/tool"

    monkeypatch.setattr(versions.shutil, "which", which)
    calls = []

    def run(args, **kwargs):
        calls.append(args)
        assert kwargs["cwd"] == "/"
        assert kwargs["timeout"] == 10
        payload = {"name": name, "version": "v1.2.3"}
        if name == "haepari":
            payload = {
                "schema": "haepari.envelope/v1",
                "ok": True,
                "operation": "version",
                "data": {"version": "v1.2.3"},
            }
        output = (
            f"{name} version 1.2.3\n"
            if name in {"herdr", "ouroboros"}
            else json.dumps(payload)
        )
        return subprocess.CompletedProcess(args, 0, output, "")

    monkeypatch.setattr(versions.subprocess, "run", run)
    assert versions.local_cli(name)["version"].removeprefix("v") == "1.2.3"
    expected = (
        ["--version"] if name in {"herdr", "ouroboros"} else ["version", "--json"]
    )
    if name == "podway":
        expected = ["--contract-generation", "2", *expected]
    assert calls == [["/bin/tool", *expected]]
    assert selected == ["ooo" if name == "ouroboros" else name]


@pytest.mark.parametrize("version", ["v0.2.17", "v0.2.19", "v0.2.20"])
def test_podway_observes_the_native_summary_without_filtering_the_floor(
    monkeypatch, version
):
    monkeypatch.setattr(versions.shutil, "which", lambda _: "/fixture/podway")

    def run(args, **_):
        assert args == [
            "/fixture/podway",
            "--contract-generation",
            "2",
            "version",
            "--json",
        ]
        return subprocess.CompletedProcess(
            args, 0, json.dumps({"name": "podway", "version": version}), ""
        )

    monkeypatch.setattr(versions.subprocess, "run", run)
    assert versions.local_cli("podway")["version"] == version


def test_podway_summary_requires_the_named_product(monkeypatch):
    monkeypatch.setattr(versions.shutil, "which", lambda _: "/fixture/podway")
    monkeypatch.setattr(
        versions.subprocess,
        "run",
        lambda args, **_: subprocess.CompletedProcess(
            args,
            0,
            '{"product":"podway","version":"v0.2.19"}',
            "",
        ),
    )
    assert versions.local_cli("podway")["status"] == "invalid_response"


@pytest.mark.parametrize(
    "failure,status",
    [
        ("exit", "command_failed"),
        ("timeout", "timeout"),
        ("json", "invalid_response"),
        ("shape", "invalid_response"),
        ("os", "command_failed"),
    ],
)
def test_cli_failure_is_reported(monkeypatch, failure, status):
    monkeypatch.setattr(versions.shutil, "which", lambda _: "/bin/tool")

    def run(args, **kwargs):
        if failure == "timeout":
            raise subprocess.TimeoutExpired(args, 10)
        if failure == "os":
            raise OSError("unavailable")
        return subprocess.CompletedProcess(
            args, int(failure == "exit"), "[]" if failure == "shape" else "bad", ""
        )

    monkeypatch.setattr(versions.subprocess, "run", run)
    assert versions.local_cli("gaori")["status"] == status


def test_missing_cli_does_not_execute(monkeypatch):
    monkeypatch.setattr(versions.shutil, "which", lambda _: None)
    monkeypatch.setattr(
        versions.subprocess, "run", lambda *a, **k: pytest.fail("unexpected process")
    )
    assert versions.local_cli("gaori")["status"] == "not_installed"


@pytest.fixture
def herdr_zcode_bin(tmp_path, monkeypatch):
    monkeypatch.setenv("HOME", str(tmp_path))
    executable = tmp_path / ".local/bin/herdr-zcode"
    executable.parent.mkdir(parents=True)
    executable.touch()
    executable.chmod(0o755)
    monkeypatch.setenv("PATH", str(executable.parent))
    return executable


@pytest.mark.parametrize("override", ["/absolute/override", "relative/override"])
def test_herdr_zcode_uses_hardened_native_version_call(
    herdr_zcode_bin, monkeypatch, override
):
    executable = herdr_zcode_bin
    for name in (
        "NVM_DIR",
        "HERDR_ZCODE_APP_BUNDLE",
        "NODE_OPTIONS",
        "NODE_PATH",
        "ELECTRON_RUN_AS_NODE",
        "npm_config_registry",
    ):
        monkeypatch.setenv(name, override)
    monkeypatch.setenv("PATH", f":relative:{executable.parent}")

    def run(args, **kwargs):
        assert args == [str(executable), "--version", "--json"]
        assert kwargs["cwd"] == "/" and kwargs["timeout"] == 10
        environment = kwargs["env"]
        assert environment["HOME"] == str(executable.parents[2])
        assert environment["PATH"] == str(executable.parent)
        assert override not in environment.values()
        assert environment["NPM_CONFIG_UPDATE_NOTIFIER"] == "false"
        assert (
            environment["MISE_AUTO_INSTALL"]
            == environment["MISE_EXEC_AUTO_INSTALL"]
            == "0"
        )
        return subprocess.CompletedProcess(
            args, 0, b'{"name":"herdr-zcode","version":"0.2.1+build.1"}', None
        )

    monkeypatch.setattr(versions.subprocess, "run", run)
    assert versions.local_cli("herdr-zcode") == {
        "status": "observed",
        "version": "0.2.1+build.1",
        "path": "~/.local/bin/herdr-zcode",
    }


def test_herdr_zcode_version_rejects_relative_path(herdr_zcode_bin, monkeypatch):
    monkeypatch.chdir(herdr_zcode_bin.parents[2])
    monkeypatch.setenv("PATH", ":.local/bin")
    monkeypatch.setattr(
        versions.subprocess, "run", lambda *a, **k: pytest.fail("unexpected process")
    )
    assert versions.local_cli("herdr-zcode")["status"] == "not_installed"


def test_herdr_zcode_version_refuses_unsafe_canonical_launcher_via_path_alias(
    herdr_zcode_bin, tmp_path, monkeypatch
):
    unauthorized = tmp_path / "unauthorized-executable"
    herdr_zcode_bin.rename(unauthorized)
    herdr_zcode_bin.symlink_to(unauthorized)
    alias = tmp_path / "alias"
    alias.symlink_to(herdr_zcode_bin.parent, target_is_directory=True)
    monkeypatch.setenv("PATH", str(alias))
    monkeypatch.setattr(
        versions.subprocess, "run", lambda *a, **k: pytest.fail("unexpected process")
    )

    assert versions.local_cli("herdr-zcode") == {
        "status": "command_failed",
        "reason": "unsafe_executable",
        "version": None,
        "path": None,
    }


@pytest.mark.parametrize("canonical_parent_loops", [False, True])
def test_herdr_zcode_version_accepts_path_when_canonical_parent_is_unavailable(
    herdr_zcode_bin, tmp_path, monkeypatch, canonical_parent_loops
):
    path_bin = tmp_path / "other-bin"
    canonical_bin = herdr_zcode_bin.parent
    canonical_bin.rename(path_bin)
    if canonical_parent_loops:
        canonical_bin.symlink_to(canonical_bin.name, target_is_directory=True)
    monkeypatch.setenv("PATH", str(path_bin))

    def run(args, **kwargs):
        assert args == [str(path_bin / "herdr-zcode"), "--version", "--json"]
        return subprocess.CompletedProcess(
            args, 0, b'{"name":"herdr-zcode","version":"0.2.1"}', None
        )

    monkeypatch.setattr(versions.subprocess, "run", run)
    assert versions.local_cli("herdr-zcode") == {
        "status": "observed",
        "version": "0.2.1",
        "path": None,
    }


@pytest.mark.parametrize(
    "response,status",
    [
        ((0, b'{"version":"0.2.1"}'), "invalid_response"),
        ((0, b'{"name":"another-tool","version":"0.2.1"}'), "invalid_response"),
        ((0, b'{"name":{},"version":"0.2.1"}'), "invalid_response"),
        ((0, b'{"name":"herdr-zcode","version":[]}'), "invalid_response"),
        ((0, b"[]"), "invalid_response"),
        ((0, b"\xff"), "invalid_response"),
        (
            (0, b'{"name":"herdr-zcode","version":"0.2.1","version":"9.9.9"}'),
            "invalid_response",
        ),
        (
            (0, b'{"name":"herdr-zcode","version":"0.2.1","ignored":1e309}'),
            "invalid_response",
        ),
        ((7, b"SECRET_STDOUT"), "command_failed"),
        (subprocess.TimeoutExpired("SECRET_COMMAND", 10), "timeout"),
    ],
)
def test_herdr_zcode_local_version_failure_is_bounded(
    herdr_zcode_bin, monkeypatch, response, status
):
    def run(args, **kwargs):
        if isinstance(response, Exception):
            raise response
        code, output = response
        return subprocess.CompletedProcess(args, code, output, b"SECRET_STDERR")

    monkeypatch.setattr(versions.subprocess, "run", run)
    result = versions.local_cli("herdr-zcode")
    assert result["status"] == status
    assert result["version"] is None
    assert "SECRET_" not in json.dumps(result)
    if status == "command_failed":
        assert result["exit_code"] == 7


@pytest.mark.parametrize(
    "raw,version,reason",
    [
        (b'{"tag_name":"v0.2.0","draft":false,"prerelease":false}', "v0.2.0", None),
        (
            b'{"tag_name":"v9.0.0+build.1","draft":false,"prerelease":false}',
            "v9.0.0+build.1",
            None,
        ),
        (
            b'{"tag_name":"v0.2.0-rc.1","draft":false,"prerelease":false}',
            None,
            "invalid_stable_release",
        ),
        (
            b'{"tag_name":"v0.2.0","draft":false,"draft":false,"prerelease":false}',
            None,
            "invalid_json",
        ),
        (
            b'{"tag_name":"v0.2.0","draft":false,"prerelease":false,"extra":NaN}',
            None,
            "invalid_json",
        ),
        (b"\xff", None, "invalid_json"),
        (b"broken", None, "invalid_json"),
    ],
)
def test_herdr_zcode_uses_strict_github_json(monkeypatch, raw, version, reason):
    import io

    def fetch(request, **kwargs):
        assert (
            request.full_url
            == "https://api.github.com/repos/irootkernel/herdr-zcode/releases/latest"
        )
        assert "Authorization" not in request.headers
        assert kwargs == {"timeout": 10}
        return io.BytesIO(raw)

    monkeypatch.setattr(versions.urllib.request, "urlopen", fetch)
    result = versions.latest("herdr-zcode")
    assert result["version"] == version
    assert result.get("reason") == reason
    assert result["status"] == ("observed" if version else "lookup_failed")


def test_herdr_zcode_version_decoding_isolates_recursion_errors(
    herdr_zcode_bin, monkeypatch
):
    import io

    def decode(_):
        raise RecursionError("SECRET_RECURSION")

    monkeypatch.setattr(versions.parsers, "strict_json_loads", decode)
    monkeypatch.setattr(
        versions.subprocess,
        "run",
        lambda args, **kwargs: subprocess.CompletedProcess(args, 0, b"{}", None),
    )
    monkeypatch.setattr(
        versions.urllib.request, "urlopen", lambda *args, **kwargs: io.BytesIO(b"{}")
    )
    local = versions.local_cli("herdr-zcode")
    remote = versions.latest("herdr-zcode")
    assert local["status"] == "invalid_response"
    assert remote == {
        "status": "lookup_failed",
        "reason": "invalid_json",
        "version": None,
    }
    assert "SECRET_" not in json.dumps([local, remote])


@pytest.mark.parametrize(
    "rows,status,reason",
    [
        (
            [{**stable("v0.2.0-rc.1"), "prerelease": True}],
            "no_release",
            "no_stable_release",
        ),
        ([stable("v0.2.0")], "lookup_failed", "latest_release_unavailable"),
        ([stable("v0.2.0-rc.1")], "lookup_failed", "invalid_release_list"),
    ],
)
def test_herdr_zcode_latest_404_preserves_release_distinctions(
    monkeypatch, rows, status, reason
):
    calls = []

    def fetch(repository, suffix):
        assert repository == "irootkernel/herdr-zcode"
        calls.append(suffix)
        if suffix == "releases/latest":
            raise urllib.error.HTTPError("url", 404, "missing", {}, None)
        return rows

    monkeypatch.setattr(versions, "github_json", fetch)
    result = versions.latest("herdr-zcode")
    assert result["status"] == status and result["reason"] == reason
    assert calls == ["releases/latest", "releases?per_page=100&page=1"]


def test_herdr_zcode_comparison_failure_preserves_both_observations_and_siblings(
    monkeypatch,
):
    huge = "9" * 5000 + ".1.0"
    real_comparison = versions.comparison

    def compare(local, remote):
        if local.get("version") == huge:
            raise ValueError("SECRET_COMPARISON")
        return real_comparison(local, remote)

    monkeypatch.setattr(versions, "comparison", compare)
    monkeypatch.setattr(
        versions,
        "local_cli",
        lambda name: {
            "status": "observed",
            "version": huge if name == "herdr-zcode" else "1.0.0",
        },
    )
    monkeypatch.setattr(
        versions, "local_skills", lambda _: {"status": "not_installed", "version": None}
    )
    monkeypatch.setattr(
        versions, "latest", lambda _: {"status": "observed", "version": "v1.0.0"}
    )
    report = versions.report()
    rows = {row["name"]: row for row in report["components"]}
    assert report["schema"] == "aquarium-version-report/v1"
    assert len(rows) == 19
    assert rows["herdr-zcode"] == {
        "name": "herdr-zcode",
        "repository": "https://github.com/irootkernel/herdr-zcode",
        "local": {"status": "observed", "version": huge},
        "latest": {"status": "observed", "version": "v1.0.0"},
        "comparison": "unverifiable",
    }
    assert rows["gaori"]["comparison"] == "current"
    assert "SECRET_" not in json.dumps(report)


def test_skill_versions_and_ambiguous_copies(tmp_path, monkeypatch):
    monkeypatch.setenv("CODEX_HOME", str(tmp_path / "active"))
    monkeypatch.setattr(versions.Path, "home", lambda: tmp_path)
    path = tmp_path / "active/skills/humanizer/SKILL.md"
    path.parent.mkdir(parents=True)
    path.write_text('---\nname: humanizer\nmetadata:\n  version: "3.1.0"\n---\n')
    assert versions.local_skills("humanizer")["version"] == "3.1.0"
    other = tmp_path / ".agents/skills/humanizer/SKILL.md"
    other.parent.mkdir(parents=True)
    other.write_text(path.read_text())
    assert versions.local_skills("humanizer")["status"] == "version_unverifiable"
    other.unlink()
    path.write_text("---\nname: humanizer\n---\nLatest version 9.9.9")
    assert versions.local_skills("humanizer")["version"] is None
    path.unlink()
    assert versions.local_skills("humanizer")["status"] == "not_installed"


@pytest.mark.parametrize(
    "left,right,result",
    [
        ("1.2.3", "v1.2.3", "current"),
        ("0.1.9", "0.2.0", "update_available"),
        ("2.0.0", "1.0.0", "local_newer"),
        ("1.0.0-rc.1", "1.0.0", "unverifiable"),
        ("1.0.0+dev", "1.0.0", "unverifiable"),
        (None, "1.0.0", "unverifiable"),
    ],
)
def test_version_comparison(left, right, result):
    assert (
        versions.comparison({"status": "observed", "version": left}, {"version": right})
        == result
    )


def test_latest_is_not_limited_to_supported_line(monkeypatch):
    monkeypatch.setattr(versions, "github_json", lambda *a: stable("v99.0.0"))
    assert versions.latest("gaori")["version"] == "v99.0.0"


@pytest.mark.parametrize(
    "payload", [stable("nightly"), {**stable(), "prerelease": True}, [], {}]
)
def test_invalid_release_is_not_latest(monkeypatch, payload):
    monkeypatch.setattr(versions, "github_json", lambda *a: payload)
    assert versions.latest("aquarium")["status"] == "lookup_failed"


@pytest.mark.parametrize(
    "code,empty,status",
    [
        (404, True, "no_release"),
        (404, False, "lookup_failed"),
        (403, False, "lookup_failed"),
        (429, False, "lookup_failed"),
    ],
)
def test_release_absence_and_access_failures(monkeypatch, code, empty, status):
    def fetch(repository, suffix):
        if suffix == "releases?per_page=100&page=1" and empty:
            return []
        raise urllib.error.HTTPError("https://api.github.com", code, "error", {}, None)

    monkeypatch.setattr(versions, "github_json", fetch)
    assert versions.latest("aquarium")["status"] == status


def test_tag_pagination_and_commit_fallback(monkeypatch):
    def fetch(repository, suffix):
        if suffix.endswith("page=1"):
            return [{"name": "v0.1.0"}] * 100
        return [{"name": "v2.0.0"}, {"name": "v3.0.0-rc.1"}]

    monkeypatch.setattr(versions, "github_json", fetch)
    assert versions.latest("lora")["version"] == "v2.0.0"
    monkeypatch.setattr(
        versions,
        "github_json",
        lambda repository, suffix: (
            [] if suffix.startswith("tags?") else {"sha": "a" * 40}
        ),
    )
    for name in ("lora", "deslop"):
        remote = versions.latest(name)
        assert remote["kind"] == "commit"
        assert remote["version"] is None


def test_offline_and_partial_report(monkeypatch):
    monkeypatch.setattr(
        versions, "local_cli", lambda _: {"status": "timeout", "version": None}
    )
    monkeypatch.setattr(
        versions,
        "local_skills",
        lambda _: {"status": "version_unverifiable", "version": None},
    )
    monkeypatch.setattr(
        versions, "latest", lambda _: pytest.fail("offline contacted network")
    )
    report = versions.report(offline=True)
    assert len(report["components"]) == 19
    assert all(
        row["latest"]["status"] == "not_requested" for row in report["components"]
    )
    monkeypatch.setattr(
        versions, "latest", lambda _: {"status": "lookup_failed", "version": None}
    )
    assert len(versions.report()["components"]) == 19


def test_cli_offline_with_empty_path_does_not_write(tmp_path):
    import os

    environment = {
        **os.environ,
        "PATH": str(tmp_path),
        "HOME": str(tmp_path),
        "CODEX_HOME": str(tmp_path / "codex"),
        "PYTHONDONTWRITEBYTECODE": "1",
    }
    package = tmp_path / "package"
    script_copy = package / "skills/version/scripts/inspect_versions.py"
    inspector_copy = package / "skills/dev-setup/scripts/inspect_tools.py"
    for target, source in (
        (script_copy, SCRIPT),
        (
            package / "shared/plugin_manifest.py",
            ROOT / "plugins/aquarium/shared/plugin_manifest.py",
        ),
        (
            package / "tools/aquarium-status/plugin_manifest.py",
            ROOT / "plugins/aquarium/tools/aquarium-status/plugin_manifest.py",
        ),
        (
            inspector_copy,
            ROOT / "plugins/aquarium/skills/dev-setup/scripts/inspect_tools.py",
        ),
        (
            inspector_copy.with_name("project_toolchains.py"),
            ROOT / "plugins/aquarium/skills/dev-setup/scripts/project_toolchains.py",
        ),
    ):
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source, target)
    environment.pop("PYTHONDONTWRITEBYTECODE", None)
    before = list(tmp_path.rglob("*"))
    run = subprocess.run(
        [sys.executable, str(script_copy), "--offline"],
        env=environment,
        cwd=tmp_path,
        capture_output=True,
        check=False,
        text=True,
        timeout=20,
    )
    assert run.returncode == 0, run.stderr
    assert json.loads(run.stdout)["schema"] == "aquarium-version-report/v1"
    assert list(tmp_path.rglob("*")) == before


def test_http_request_is_public_metadata_only(monkeypatch):
    import io

    calls = []

    def open_request(request, **kwargs):
        calls.append((request, kwargs))
        return io.BytesIO(json.dumps(stable()).encode())

    monkeypatch.setattr(versions.urllib.request, "urlopen", open_request)
    assert versions.latest("aquarium")["version"] == "v9.0.0"
    request, kwargs = calls[0]
    assert (
        request.full_url
        == "https://api.github.com/repos/irootkernel/aquarium/releases/latest"
    )
    assert request.get_method() == "GET"
    assert request.data is None
    assert "Authorization" not in request.headers
    assert kwargs == {"timeout": 10}


@pytest.mark.parametrize("error", [TimeoutError(), ValueError("invalid JSON")])
def test_network_failure_preserves_local_result(monkeypatch, error):
    def fetch(*args):
        raise error

    monkeypatch.setattr(versions, "github_json", fetch)
    assert versions.latest("aquarium")["status"] == "lookup_failed"


@pytest.mark.parametrize("stream", ["stdout", "stderr"])
def test_ouroboros_uses_existing_multiline_parser(monkeypatch, stream):
    monkeypatch.setattr(
        versions.shutil, "which", lambda name: "/bin/ooo" if name == "ooo" else None
    )
    output = "runtime 9.9.9\nOuroboros version 1.0.0\n"

    def run(args, **kwargs):
        return subprocess.CompletedProcess(
            args,
            0,
            output if stream == "stdout" else "",
            output if stream == "stderr" else "",
        )

    monkeypatch.setattr(versions.subprocess, "run", run)
    assert versions.local_cli("ouroboros")["version"] == "1.0.0"


def test_relative_path_executable_stays_selected(tmp_path, monkeypatch):
    binary = tmp_path / "bin/gaori"
    binary.parent.mkdir()
    binary.write_text(
        "#!" + sys.executable + '\nprint(\'{"name":"gaori","version":"v1.2.3"}\')\n'
    )
    binary.chmod(0o755)
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("PATH", "bin")
    result = versions.local_cli("gaori")
    assert result["version"] == "v1.2.3"
    assert result["path"] == str(binary)


@pytest.mark.parametrize("home", ["", "relative", "shared"])
def test_existing_root_rules(tmp_path, monkeypatch, home):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(versions.Path, "home", lambda: tmp_path)
    chosen = {
        "": tmp_path / ".codex",
        "relative": tmp_path / "relative",
        "shared": tmp_path / ".agents",
    }[home]
    monkeypatch.setenv("CODEX_HOME", str(chosen) if home == "shared" else home)
    path = chosen / "skills/humanizer/SKILL.md"
    path.parent.mkdir(parents=True)
    path.write_text('---\nname: humanizer\nversion: "3.1.0"\n---\n')
    result = versions.local_skills("humanizer")
    assert result["version"] == "3.1.0"
    assert result["installations"] == [
        {"skill": "humanizer", "path": str(path), "version": "3.1.0"}
    ]


@pytest.mark.parametrize(
    "error",
    [
        PermissionError("private-path"),
        RuntimeError("home unavailable"),
        RecursionError("nested JSON"),
    ],
)
def test_local_inspection_failure_keeps_other_rows(monkeypatch, error):
    def inspect(name):
        if name == "humanizer":
            raise error
        return {"status": "not_installed", "version": None}

    monkeypatch.setattr(versions, "local_skills", inspect)
    monkeypatch.setattr(
        versions, "local_cli", lambda name: {"status": "not_installed", "version": None}
    )
    report = versions.report(offline=True)
    rows = {row["name"]: row for row in report["components"]}
    assert len(rows) == 19
    assert rows["humanizer"]["local"]["status"] == "inspection_failed"
    assert rows["im-not-ai"]["local"]["status"] == "not_installed"
    assert "private-path" not in json.dumps(report)


@pytest.mark.parametrize("kind", ["empty", "prerelease", "later_stable", "invalid"])
def test_latest_404_checks_complete_release_list(monkeypatch, kind):
    calls = []

    def fetch(repository, suffix):
        calls.append(suffix)
        if suffix == "releases/latest":
            raise urllib.error.HTTPError("url", 404, "missing", {}, None)
        if kind == "invalid":
            return [{}]
        if kind == "empty":
            return []
        if suffix.endswith("page=1"):
            return [{"draft": False, "prerelease": True}] * 100
        return [stable()] if kind == "later_stable" else []

    monkeypatch.setattr(versions, "github_json", fetch)
    result = versions.latest("aquarium")
    assert result["status"] == (
        "no_release" if kind in {"empty", "prerelease"} else "lookup_failed"
    )
    if kind == "prerelease":
        assert calls[-1].endswith("page=2")
        assert result["reason"] == "no_stable_release"
    if kind == "later_stable":
        assert result["reason"] == "latest_release_unavailable"


def test_lora_rejects_noncanonical_tags(monkeypatch):
    monkeypatch.setattr(
        versions,
        "github_json",
        lambda *a: [
            {"name": "v1.02.0"},
            {"name": "v01.2.0"},
            {"name": "v2.0.0-rc.1"},
            {"name": "v1.2.0"},
        ],
    )
    assert versions.latest("lora")["version"] == "v1.2.0"


@pytest.mark.parametrize(
    "error,reason",
    [
        (TimeoutError("secret"), "timeout"),
        (versions.socket.gaierror("secret"), "dns_error"),
        (versions.ssl.SSLError("secret"), "tls_error"),
        (RecursionError("secret"), "invalid_json"),
        (urllib.error.URLError(TimeoutError("secret")), "timeout"),
        (json.JSONDecodeError("secret", "", 0), "invalid_json"),
        (ValueError("response_too_large"), "response_too_large"),
        (ValueError("invalid_stable_release"), "invalid_stable_release"),
        (ValueError("secret"), "invalid_metadata"),
        (urllib.error.HTTPError("secret", 429, "secret", {}, None), "rate_limited"),
        (
            urllib.error.HTTPError(
                "secret", 403, "secret", {"X-RateLimit-Remaining": "0"}, None
            ),
            "rate_limited",
        ),
        (urllib.error.HTTPError("secret", 403, "secret", {}, None), "http_error"),
    ],
)
def test_safe_lookup_reason(error, reason):
    result = versions.lookup_failure(error)
    assert result["reason"] == reason
    assert "secret" not in json.dumps(result)


def test_failed_command_retains_exit_code(monkeypatch):
    monkeypatch.setattr(versions.shutil, "which", lambda _: "/bin/tool")
    monkeypatch.setattr(
        versions.subprocess,
        "run",
        lambda *a, **k: subprocess.CompletedProcess(a, 7, "private", "private"),
    )
    assert versions.local_cli("gaori") == {
        "path": "/bin/tool",
        "version": None,
        "status": "command_failed",
        "reason": "nonzero_exit",
        "exit_code": 7,
    }


@pytest.mark.parametrize("value", ["1.2.3-rc.1", "1.2.3+build.7", "1.2.3-rc.1+build.7"])
def test_ouroboros_preserves_full_version_identity(value):
    assert (
        versions.ouroboros_version(f"runtime 9.9.9\nOuroboros version {value}\n")
        == value
    )
    assert (
        versions.comparison(
            {"status": "observed", "version": value}, {"version": "1.2.3"}
        )
        == "unverifiable"
    )


@pytest.mark.parametrize("bad", ["dangling", "loop", "non-executable"])
def test_herdr_zcode_skips_unselected_path_leaf_and_uses_safe_successor(
    herdr_zcode_bin, tmp_path, monkeypatch, bad
):
    canonical = herdr_zcode_bin
    if bad == "non-executable":
        canonical.chmod(0o644)
    else:
        canonical.unlink()
        canonical.symlink_to("missing" if bad == "dangling" else canonical.name)

    def run(args, **kwargs):
        pytest.fail(f"unsafe launcher was executed: {args[0]}")

    monkeypatch.setattr(versions.subprocess, "run", run)
    assert versions.local_cli("herdr-zcode")["status"] == "not_installed"
    clean = tmp_path / "safe"
    clean.mkdir()
    successor = clean / canonical.name
    successor.touch()
    successor.chmod(0o755)
    monkeypatch.setenv("PATH", f"{canonical.parent}:{clean}")

    def run_safe(args, **kwargs):
        assert args == [str(successor), "--version", "--json"]
        return subprocess.CompletedProcess(
            args, 0, b'{"name":"herdr-zcode","version":"0.2.0"}', b""
        )

    monkeypatch.setattr(versions.subprocess, "run", run_safe)
    assert versions.local_cli("herdr-zcode")["status"] == "observed"


def test_local_plugin_checks_all_present_host_manifests_and_fails_closed(tmp_path):
    for rel in (
        ".antigravity-plugin/plugin.json",
        ".claude-plugin/plugin.json",
        ".codex-plugin/plugin.json",
        ".zcode-plugin/plugin.json",
    ):
        path = tmp_path / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps({"name": "aquarium", "version": "1.2.3"}))

    observed = versions.local_plugin(tmp_path)
    assert observed["status"] == "observed"
    assert observed["version"] == "1.2.3"

    (tmp_path / ".zcode-plugin/plugin.json").write_text(
        json.dumps({"name": "aquarium", "version": "1.2.4"})
    )
    mismatch = versions.local_plugin(tmp_path)
    assert mismatch["status"] == "invalid_metadata"
    assert mismatch["version"] is None

    (tmp_path / ".zcode-plugin/plugin.json").unlink()
    (tmp_path / ".zcode-plugin/plugin.json").symlink_to(
        tmp_path / ".codex-plugin/plugin.json"
    )
    symlinked = versions.local_plugin(tmp_path)
    assert symlinked["status"] == "invalid_metadata"
    assert symlinked["version"] is None


@pytest.mark.parametrize(
    "payload,expected_status,expected_version",
    [
        (
            {
                "data": {
                    "binary": "0.1.0",
                    "target": "darwin/arm64",
                    "skill": "1.2.0",
                    "skill_sha256": "a" * 64,
                },
                "error": None,
                "request_id": "req-1",
            },
            "observed",
            "0.1.0",
        ),
        (
            {
                "data": {"binary": "0.1.1", "target": "darwin/arm64"},
                "error": None,
                "request_id": "req-2",
                "warnings": ["additive"],
            },
            "observed",
            "0.1.1",
        ),
        (
            {
                "data": {"version": "0.1.0", "target": "darwin/arm64"},
                "error": None,
                "request_id": "req-no-binary",
            },
            "invalid_response",
            None,
        ),
        (
            {
                "data": {"binary": "0.1.0", "target": "linux/amd64"},
                "error": None,
                "request_id": "req-wrong-target",
            },
            "invalid_response",
            None,
        ),
        (
            {
                "data": {"binary": "0.1.0", "target": "darwin/arm64"},
                "error": {"code": "ERR", "message": "failed"},
                "request_id": "req-error",
            },
            "invalid_response",
            None,
        ),
        (
            {
                "data": {"binary": "0.1.0", "target": "darwin/arm64"},
                "error": None,
            },
            "invalid_response",
            None,
        ),
    ],
)
def test_local_cli_haeryong_envelope_parsing(
    tmp_path, monkeypatch, payload, expected_status, expected_version
):
    fake = tmp_path / "haeryong"
    fake.touch()
    fake.chmod(0o755)
    monkeypatch.setattr(
        versions.shutil, "which", lambda name: str(fake) if name == "haeryong" else None
    )
    monkeypatch.setattr(
        versions.subprocess,
        "run",
        lambda args, **kwargs: subprocess.CompletedProcess(
            args, 0, json.dumps(payload), ""
        ),
    )
    result = versions.local_cli("haeryong")
    assert result["status"] == expected_status
    assert result["version"] == expected_version


def test_local_skills_stack_diagram_without_frontmatter_version(tmp_path, monkeypatch):
    monkeypatch.setenv("CODEX_HOME", str(tmp_path / "codex"))
    monkeypatch.setattr(versions.Path, "home", lambda: tmp_path)
    assert versions.local_skills("stack-diagram")["status"] == "not_installed"
    skill_md = tmp_path / ".agents/skills/stack-diagram/SKILL.md"
    skill_md.parent.mkdir(parents=True)
    skill_md.write_text(
        "---\nname: stack-diagram\ndescription: Diagrams\nlicense: MIT\n---\n",
        encoding="utf-8",
    )
    result = versions.local_skills("stack-diagram")
    assert result["status"] == "version_unverifiable"
    assert result["version"] is None
    assert len(result["installations"]) == 1


@pytest.mark.parametrize(
    "payload,expected_ok,expected_error",
    [
        ("not-a-dict", False, "invalid_envelope"),
        ([], False, "invalid_envelope"),
        ({"data": {}, "error": None}, False, "invalid_envelope"),
        ({"data": {}, "request_id": "r1"}, False, "invalid_envelope"),
        ({"data": {}, "error": None, "request_id": ""}, False, "invalid_request_id"),
        ({"data": {}, "error": None, "request_id": 123}, False, "invalid_request_id"),
        (
            {"data": {}, "error": None, "request_id": "r1", "extra": 1},
            False,
            "invalid_envelope",
        ),
        (
            {"data": {}, "error": None, "request_id": "r1", "warnings": "bad"},
            False,
            "invalid_warnings",
        ),
        (
            {"data": None, "error": "plain-error", "request_id": "r1"},
            False,
            "haeryong_error",
        ),
        (
            {"data": None, "error": {"code": "E_FAIL"}, "request_id": "r1"},
            False,
            "E_FAIL",
        ),
        (
            {"data": "not-dict", "error": None, "request_id": "r1"},
            False,
            "invalid_data",
        ),
        (
            {
                "data": {"binary": "0.1.0", "target": "darwin/arm64"},
                "error": None,
                "request_id": "r1",
                "warnings": ["w1"],
            },
            True,
            None,
        ),
    ],
)
def test_parse_haeryong_envelope_direct(payload, expected_ok, expected_error):
    ok, data, error = versions.parsers.parse_haeryong_envelope(payload)
    assert ok is expected_ok
    assert error == expected_error
    assert (data is not None) is expected_ok


@pytest.mark.parametrize(
    "payload,expected_binary",
    [
        (
            {
                "data": {"binary": "0.1.0", "target": "darwin/arm64"},
                "error": None,
                "request_id": "r1",
                "warnings": ["additive"],
            },
            "0.1.0",
        ),
        (
            {
                "data": {"binary": 123, "target": "darwin/arm64"},
                "error": None,
                "request_id": "r1",
            },
            None,
        ),
        (
            {
                "data": {"target": "darwin/arm64"},
                "error": None,
                "request_id": "r1",
            },
            None,
        ),
        (
            {
                "data": {"binary": "0.1.0", "target": "linux/amd64"},
                "error": None,
                "request_id": "r1",
            },
            None,
        ),
        ("not-a-dict", None),
    ],
)
def test_haeryong_version_from_envelope_direct(payload, expected_binary):
    parsed = versions.parsers.haeryong_version_from_envelope(payload)
    if expected_binary is None:
        assert parsed is None
    else:
        assert parsed is not None
        assert parsed["binary"] == expected_binary
        assert parsed["target"] == "darwin/arm64"


@pytest.mark.parametrize(
    "payload,expected_status,expected_version",
    [
        (
            {
                "name": "gaori",
                "version": "v0.1.21",
                "read_schemas": [
                    {"command": "runs show", "schema": "gaori.runs-show/v1"},
                    {"command": "excerpt", "schema": "gaori.excerpt/v1"},
                ],
                "errors": [
                    {"code": "publish_in_progress", "retryable": True},
                    {"code": "run_not_found", "retryable": False},
                ],
            },
            "observed",
            "v0.1.21",
        ),
        (
            {
                "name": "gaori",
                "version": "v0.2.0",
                "read_schemas": [
                    {"command": "config check", "schema": "gaori.config-check/v1"},
                ],
                "errors": [{"code": "publish_in_progress", "retryable": True}],
            },
            "observed",
            "v0.2.0",
        ),
        (
            {
                "name": "gaori",
                "version": "v0.2.1",
                "capabilities": ["context_refs"],
                "read_schemas": [
                    {"command": "config check", "schema": "gaori.config-check/v1"},
                ],
                "errors": [{"code": "publish_in_progress", "retryable": True}],
            },
            "observed",
            "v0.2.1",
        ),
        (
            {
                "schema": "gaori.error/v1",
                "tool_version": "v0.2.1",
                "error": {"code": "internal_error", "retryable": False},
            },
            "invalid_response",
            None,
        ),
    ],
)
def test_gaori_version_handles_additive_read_schemas_and_errors(
    monkeypatch, payload, expected_status, expected_version
):
    monkeypatch.setattr(versions.shutil, "which", lambda _: "/bin/gaori")
    monkeypatch.setattr(
        versions.subprocess,
        "run",
        lambda args, **kwargs: subprocess.CompletedProcess(
            args, 0, json.dumps(payload), ""
        ),
    )
    result = versions.local_cli("gaori")
    assert result["status"] == expected_status
    assert result["version"] == expected_version


def test_gaori_v02_version_comparison():
    assert (
        versions.comparison(
            {"status": "observed", "version": "v0.1.21"},
            {"status": "observed", "version": "v0.2.0"},
        )
        == "update_available"
    )
    assert (
        versions.comparison(
            {"status": "observed", "version": "v0.2.0"},
            {"status": "observed", "version": "v0.2.1"},
        )
        == "update_available"
    )
    assert (
        versions.comparison(
            {"status": "observed", "version": "v0.2.1"},
            {"status": "observed", "version": "v0.2.1"},
        )
        == "current"
    )
    assert (
        versions.comparison(
            {"status": "observed", "version": "v0.2.0"},
            {"status": "observed", "version": "v0.2.0"},
        )
        == "current"
    )


@pytest.mark.parametrize(
    "available,stdout,expected_status,expected_version",
    [
        (["hc", "herdr-core"], "hc 0.1.23\n", "observed", "0.1.23"),
        (["herdr-core"], "herdr-core version v0.1.22\n", "observed", "v0.1.22"),
        (["hc"], "\x1b[32mhc 0.1.20\x1b[0m\n", "observed", "0.1.20"),
        (["hc"], "hc 0.1.23-rc.1+build.7\n", "observed", "0.1.23-rc.1+build.7"),
        (["hc"], "hc invalid\n", "invalid_response", None),
        ([], "", "not_installed", None),
    ],
)
def test_local_cli_herdr_core_discovery_and_parsing(
    monkeypatch, available, stdout, expected_status, expected_version
):
    queried = []

    def which(name):
        queried.append(name)
        return f"/bin/{name}" if name in available else None

    calls = []

    def run(args, **kwargs):
        calls.append(args)
        assert kwargs["cwd"] == "/" and kwargs["timeout"] == 10
        return subprocess.CompletedProcess(args, 0, stdout, "")

    monkeypatch.setattr(versions.shutil, "which", which)
    monkeypatch.setattr(versions.subprocess, "run", run)
    result = versions.local_cli("herdr-core")
    assert result["status"] == expected_status
    assert result["version"] == expected_version
    if not available:
        assert calls == []
    elif "hc" in available:
        assert queried == ["hc"]
        assert calls == [["/bin/hc", "--version"]]
    else:
        assert queried == ["hc", "herdr-core"]
        assert calls == [["/bin/herdr-core", "--version"]]


def test_herdr_core_latest_uses_canonical_tags_without_commit_fallback(monkeypatch):
    calls = []

    def fetch(repository, suffix):
        assert repository == "herdrdev/herdr-core"
        calls.append(suffix)
        if suffix == "tags?per_page=100&page=1":
            return [{"name": "v0.1.14"}] * 100
        return [
            {"name": "v0.1.23"},
            {"name": "v0.2.0-rc.1"},
            {"name": "v0.01.99"},
            {"name": "nightly"},
        ]

    monkeypatch.setattr(versions, "github_json", fetch)
    remote = versions.latest("herdr-core")
    assert remote == {
        "status": "observed",
        "version": "v0.1.23",
        "kind": "tag",
        "url": "https://github.com/herdrdev/herdr-core/tree/v0.1.23",
    }
    assert calls == [
        "tags?per_page=100&page=1",
        "tags?per_page=100&page=2",
    ]
    assert (
        versions.comparison({"status": "observed", "version": "0.1.22"}, remote)
        == "update_available"
    )
    assert (
        versions.comparison({"status": "observed", "version": "0.1.23"}, remote)
        == "current"
    )

    # Empty tags -> no_release without commits/main fallback.
    empty_calls = []

    def fetch_empty(repository, suffix):
        empty_calls.append(suffix)
        assert not suffix.startswith("commits/")
        return [{"name": "v0.2.0-rc.1"}]

    monkeypatch.setattr(versions, "github_json", fetch_empty)
    assert versions.latest("herdr-core") == {
        "status": "no_release",
        "version": None,
        "reason": "no_stable_release",
    }
    assert empty_calls == ["tags?per_page=100&page=1"]

    # HTTP 404 on tags -> lookup_failed without release_absence fallback.
    err_calls = []

    def fetch_404(repository, suffix):
        err_calls.append(suffix)
        raise urllib.error.HTTPError("https://api.github.com", 404, "missing", {}, None)

    monkeypatch.setattr(versions, "github_json", fetch_404)
    failed = versions.latest("herdr-core")
    assert failed["status"] == "lookup_failed"
    assert failed["http_status"] == 404
    assert err_calls == ["tags?per_page=100&page=1"]


def test_codegraph_local_cli_uses_telemetry_off_and_neutral_cwd(tmp_path, monkeypatch):
    exe = tmp_path / "codegraph"
    exe.write_text("#!/bin/sh\necho codegraph 1.5.0\n", encoding="utf-8")
    exe.chmod(0o755)
    recorded = {}
    probe_module = versions._load_codegraph_probe()

    def fake_run(cmd, **kwargs):
        recorded["cmd"] = cmd
        recorded["cwd"] = kwargs.get("cwd")
        recorded["env"] = kwargs.get("env")
        return subprocess.CompletedProcess(cmd, 0, "codegraph 1.5.0\n", "")

    monkeypatch.setenv("PATH", str(tmp_path))
    monkeypatch.setattr(probe_module.subprocess, "run", fake_run)
    result = versions.local_cli("codegraph")
    assert result == {
        "status": "observed",
        "version": "1.5.0",
        "path": str(exe.absolute()),
    }
    assert recorded["cmd"] == [str(exe.absolute()), "version"]
    assert recorded["cwd"] == "/"
    assert recorded["env"]["DO_NOT_TRACK"] == "1"
    assert recorded["env"]["CODEGRAPH_TELEMETRY"] == "0"
