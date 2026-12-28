"""Unit and isolated CLI tests for plugins/aquarium/shared/herdr_core_pane.py."""

from __future__ import annotations

import importlib.util
import json
import os
import re
import subprocess
import sys
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest

ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "plugins/aquarium/shared/herdr_core_pane.py"
CORE_SLUG_RE = re.compile(r"^c-(rev|ee|te|to|so|co|ex|tether)-[a-z0-9_-]{1,28}$")
SECRET_SOCK = "/tmp/SECRET_SOCKET_PATH_554433.sock"


def _load_pane_module():
    spec = importlib.util.spec_from_file_location("herdr_core_pane_unit_mod", SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    prev = sys.dont_write_bytecode
    sys.dont_write_bytecode = True
    try:
        spec.loader.exec_module(module)
    finally:
        sys.dont_write_bytecode = prev
    return module


pane = _load_pane_module()


def _ready_probe(
    *,
    socket_source: str = "default",
    core_id: str = "core-test-1",
):
    def _probe(_argv: list[str], *, env: Any = None) -> tuple[dict[str, Any], int]:
        return (
            {
                "schema": "aquarium.herdr-core-probe/v1",
                "status": "ready",
                "socket_source": socket_source,
                "core_id": core_id,
            },
            0,
        )

    return _probe


def _ls_proc(spaces: list[dict[str, Any]]) -> SimpleNamespace:
    return SimpleNamespace(
        returncode=0, stdout=json.dumps({"spaces": spaces, "recent": []}), stderr=""
    )


def _ok_proc() -> SimpleNamespace:
    return SimpleNamespace(returncode=0, stdout="", stderr="")


def _fail_proc(returncode: int = 1) -> SimpleNamespace:
    return SimpleNamespace(returncode=returncode, stdout="", stderr="boom")


@pytest.mark.parametrize(
    "role,token,expected_slug,expected_title",
    [
        ("rev", "TASK-334", "c-rev-task-334", "[C] rev-task-334"),
        ("ee", "wave_1", "c-ee-wave_1", "[C] ee-wave_1"),
        ("te", "Alpha/Beta!", "c-te-alpha-beta", "[C] te-alpha-beta"),
        ("to", "seat 02", "c-to-seat-02", "[C] to-seat-02"),
        ("so", "triage.1", "c-so-triage-1", "[C] so-triage-1"),
        ("co", "init-001", "c-co-init-001", "[C] co-init-001"),
        ("ex", "1234abcd", "c-ex-1234abcd", "[C] ex-1234abcd"),
        ("tether", "adhoc-9", "c-tether-adhoc-9", "[C] tether-adhoc-9"),
    ],
)
def test_normalize_all_eight_roles(
    role: str, token: str, expected_slug: str, expected_title: str
) -> None:
    payload, code = pane.run_cli(["normalize", "--role", role, "--id", token])
    assert code == 0
    assert payload == {
        "schema": "aquarium.herdr-core-pane/v1",
        "status": "ok",
        "role": role,
        "core_slug": expected_slug,
        "ui_title": expected_title,
        "is_child": False,
        "owner": None,
        "labels": ["subagent_pane=1"],
    }
    assert len(payload["core_slug"]) <= 32
    assert CORE_SLUG_RE.fullmatch(payload["core_slug"]) is not None


def test_normalize_seat_child_and_truncation_preserves_seat() -> None:
    payload, code = pane.run_cli(
        [
            "normalize",
            "--role",
            "rev",
            "--id",
            "very-long-identifier-exceeding-slug-budget",
            "--seat",
            "security",
        ]
    )
    assert code == 0
    slug = payload["core_slug"]
    assert len(slug) <= 32
    assert slug.startswith("c-rev-")
    assert slug.endswith("-security")
    assert CORE_SLUG_RE.fullmatch(slug) is not None
    assert payload["ui_title"] == slug
    assert payload["is_child"] is True


def test_normalize_truncates_top_level_slug_and_ex_suffix_within_32() -> None:
    payload, code = pane.run_cli(["normalize", "--role", "tether", "--id", "x" * 60])
    assert code == 0
    assert payload["core_slug"] == "c-tether-" + ("x" * 23)
    assert len(payload["core_slug"]) == 32
    assert payload["ui_title"] == "[C] tether-" + ("x" * 23)

    ex_payload, ex_code = pane.run_cli(["normalize", "--role", "ex", "--id", "a" * 40])
    assert ex_code == 0
    assert ex_payload["core_slug"] == "c-ex-" + ("a" * 27)
    assert len(ex_payload["core_slug"]) == 32


def test_normalize_owner_tether_and_invalid_owner() -> None:
    payload, code = pane.run_cli(
        ["normalize", "--role", "ex", "--id", "deadbeef", "--owner", "tether"]
    )
    assert code == 0
    assert payload["owner"] == "tether"
    assert payload["labels"] == ["subagent_pane=1", "owner=tether"]

    bad, bad_code = pane.run_cli(
        ["normalize", "--role", "ex", "--id", "deadbeef", "--owner", "other"]
    )
    assert bad_code == 2
    assert bad["status"] == "invalid_arguments"
    assert bad["reason"] == "invalid_owner"


@pytest.mark.parametrize(
    "argv,expected_reason",
    [
        (["normalize", "--role", "unknown", "--id", "abc"], "invalid_role"),
        (["normalize", "--role", "rev", "--id", ""], "invalid_id"),
        (["normalize", "--role", "rev", "--id", "   "], "invalid_id"),
        (["normalize", "--role", "rev", "--id", "///---___!!!"], "invalid_id"),
        (["normalize", "--role", "rev", "--id", "abc\nxyz"], "invalid_id"),
        (
            ["normalize", "--role", "rev", "--id", "abc", "--seat", "!!!"],
            "invalid_seat",
        ),
        (
            ["normalize", "--role", "tether", "--id", "abc", "--seat", "s" * 22],
            "seat_too_long",
        ),
    ],
)
def test_normalize_invalid_inputs_exit_2(argv: list[str], expected_reason: str) -> None:
    payload, code = pane.run_cli(argv)
    assert code == 2
    assert payload["schema"] == "aquarium.herdr-core-pane/v1"
    assert payload["status"] == "invalid_arguments"
    assert payload["reason"] == expected_reason


def test_plan_spawn_space_matching_exact_ancestor_and_ignores_remote(
    tmp_path: Path,
) -> None:
    parent_dir = tmp_path / "repo"
    child_dir = parent_dir / "packages" / "app"
    child_dir.mkdir(parents=True)
    parent_real = os.path.realpath(parent_dir)
    child_real = os.path.realpath(child_dir)

    spaces = [
        {"id": "sp-root", "folder": os.path.realpath(tmp_path), "machine": None},
        {"id": "sp-parent", "folder": parent_real, "machine": None},
        {"id": "sp-remote", "folder": child_real, "machine": "remote-box"},
    ]

    # Longest local ancestor beats shorter ancestor and ignores remote exact match.
    payload, code = pane.run_cli(
        ["plan-spawn", "--role", "rev", "--id", "42", "--cwd", str(child_dir)],
        env={},
        probe_fn=_ready_probe(),
        which_fn=lambda _name: "/usr/local/bin/herdr-app",
        runner=lambda *_a, **_kw: _ls_proc(spaces),
        tab_id_factory=lambda: "tb" + "0" * 32,
    )
    assert code == 0
    assert payload["status"] == "ok"
    assert payload["ui_adoption_mode"] == "herdr_app_space_tab"
    assert payload["space_id"] == "sp-parent"
    assert payload["tab_id"] == "tb" + "0" * 32
    assert payload["hc_argv"] == [
        "hc",
        "run",
        "--bg",
        "--json",
        "--no-parent",
        "--no-notify",
        "--name",
        "c-rev-42",
        "--cwd",
        child_real,
        "--label",
        "subagent_pane=1",
        "--label",
        "herdr.space=sp-parent",
        "--label",
        "herdr.tab=tb" + "0" * 32,
    ]

    # Local exact match beats local ancestor.
    spaces.append({"id": "sp-exact", "folder": child_real, "machine": None})
    exact_payload, exact_code = pane.run_cli(
        [
            "plan-spawn",
            "--role",
            "ex",
            "--id",
            "abcd1234",
            "--cwd",
            str(child_dir),
            "--owner",
            "tether",
        ],
        env={},
        probe_fn=_ready_probe(),
        which_fn=lambda _name: "/usr/local/bin/herdr-app",
        runner=lambda *_a, **_kw: _ls_proc(spaces),
        tab_id_factory=lambda: "tb" + "a" * 32,
    )
    assert exact_code == 0
    assert exact_payload["space_id"] == "sp-exact"
    assert exact_payload["labels"] == [
        "subagent_pane=1",
        "owner=tether",
        "herdr.space=sp-exact",
        "herdr.tab=tb" + "a" * 32,
    ]


def test_plan_spawn_parent_child_and_headless_noop_cases(tmp_path: Path) -> None:
    repo = tmp_path / "repo"
    repo.mkdir()
    repo_real = os.path.realpath(repo)
    spaces = [{"id": "sp-repo", "folder": repo_real, "machine": None}]

    # --parent + --seat disables Space/Tab adoption and emits --parent.
    child_payload, child_code = pane.run_cli(
        [
            "plan-spawn",
            "--role",
            "rev",
            "--id",
            "100",
            "--seat",
            "perf",
            "--parent",
            "c-rev-100",
            "--cwd",
            str(repo),
        ],
        env={},
        probe_fn=_ready_probe(),
        which_fn=lambda _name: "/usr/local/bin/herdr-app",
        runner=lambda *_a, **_kw: pytest.fail("must not call herdr-app for child"),
    )
    assert child_code == 0
    assert child_payload["is_child"] is True
    assert child_payload["ui_adoption_mode"] == "headless_noop"
    assert child_payload["space_id"] is None
    assert child_payload["tab_id"] is None
    assert child_payload["ui_title"] == "c-rev-100-perf"
    assert "--parent" in child_payload["hc_argv"]
    assert "c-rev-100" in child_payload["hc_argv"]
    assert "--no-parent" not in child_payload["hc_argv"]

    # --parent without --seat is allowed and still marks is_child=True.
    parent_only, parent_only_code = pane.run_cli(
        [
            "plan-spawn",
            "--role",
            "rev",
            "--id",
            "100",
            "--parent",
            "t99",
            "--cwd",
            str(repo),
        ],
        env={},
        probe_fn=_ready_probe(),
        which_fn=lambda _name: "/usr/local/bin/herdr-app",
        runner=lambda *_a, **_kw: pytest.fail("must not call herdr-app for child"),
    )
    assert parent_only_code == 0
    assert parent_only["is_child"] is True
    assert parent_only["ui_title"] == "[C] rev-100"
    assert parent_only["ui_adoption_mode"] == "headless_noop"

    # --seat without --parent fails exit 2.
    bad_seat, bad_seat_code = pane.run_cli(
        [
            "plan-spawn",
            "--role",
            "rev",
            "--id",
            "100",
            "--seat",
            "perf",
            "--cwd",
            str(repo),
        ],
        env={},
        probe_fn=_ready_probe(),
    )
    assert bad_seat_code == 2
    assert bad_seat["reason"] == "seat_requires_parent"

    # Non-default socket_source (custom --session or --socket) -> headless_noop + pin hint (no raw socket path).
    for extra_argv, source, expected_key in (
        (["--session", "custom"], "cli_session", "HC_SESSION"),
        (["--socket", SECRET_SOCK], "cli_socket", "HC_SOCKET"),
    ):
        payload, code = pane.run_cli(
            [
                "plan-spawn",
                "--role",
                "to",
                "--id",
                "1",
                "--cwd",
                str(repo),
                *extra_argv,
            ],
            env={},
            probe_fn=_ready_probe(socket_source=source),
            which_fn=lambda _name: "/usr/local/bin/herdr-app",
            runner=lambda *_a, **_kw: pytest.fail("must not call herdr-app"),
        )
        assert code == 0
        assert payload["ui_adoption_mode"] == "headless_noop"
        assert payload["endpoint_pin_required"] is True
        assert payload["endpoint_env_key"] == expected_key
        assert SECRET_SOCK not in json.dumps(payload)

    # Explicit --session default plans Herdr.app Space/Tab adoption + HC_SESSION pin hint.
    p_def, c_def = pane.run_cli(
        [
            "plan-spawn",
            "--role",
            "to",
            "--id",
            "def",
            "--cwd",
            str(repo),
            "--session",
            "default",
        ],
        env={"HC_SESSION": "alt"},
        probe_fn=_ready_probe(socket_source="cli_session"),
        which_fn=lambda _name: "/usr/local/bin/herdr-app",
        runner=lambda *_a, **_kw: _ls_proc(spaces),
        tab_id_factory=lambda: "tb" + "a" * 32,
    )
    assert c_def == 0
    assert p_def["ui_adoption_mode"] == "herdr_app_space_tab"
    assert p_def["endpoint_pin_required"] is True
    assert p_def["endpoint_env_key"] == "HC_SESSION"

    # Invalid session name exits 2 in both plan-spawn and adopt-ui.
    p_bad_sess, c_bad_sess = pane.run_cli(
        [
            "plan-spawn",
            "--role",
            "to",
            "--id",
            "bad",
            "--cwd",
            str(repo),
            "--session",
            "a/b",
        ],
        env={},
        probe_fn=_ready_probe(),
    )
    assert c_bad_sess == 2 and p_bad_sess["reason"] == "invalid_session_name"

    # Missing, nonzero, timeout, or invalid-JSON herdr-app -> headless_noop.
    payload_missing, code_missing = pane.run_cli(
        ["plan-spawn", "--role", "to", "--id", "2", "--cwd", str(repo)],
        env={},
        probe_fn=_ready_probe(),
        which_fn=lambda _name: None,
    )
    assert code_missing == 0 and payload_missing["ui_adoption_mode"] == "headless_noop"

    for bad_runner in (
        lambda *_a, **_kw: _fail_proc(1),
        lambda *_a, **_kw: SimpleNamespace(returncode=0, stdout="{bad", stderr=""),
        lambda *_a, **_kw: (_ for _ in ()).throw(
            subprocess.TimeoutExpired(["herdr-app", "ls"], 5.0)
        ),
    ):
        payload_bad, code_bad = pane.run_cli(
            ["plan-spawn", "--role", "to", "--id", "3", "--cwd", str(repo)],
            env={},
            probe_fn=_ready_probe(),
            which_fn=lambda _name: "/usr/local/bin/herdr-app",
            runner=bad_runner,
        )
        assert code_bad == 0 and payload_bad["ui_adoption_mode"] == "headless_noop"

    # Non-matching Space folder -> headless_noop.
    other = tmp_path / "other"
    other.mkdir()
    payload_nomatch, code_nomatch = pane.run_cli(
        ["plan-spawn", "--role", "to", "--id", "4", "--cwd", str(other)],
        env={},
        probe_fn=_ready_probe(),
        which_fn=lambda _name: "/usr/local/bin/herdr-app",
        runner=lambda *_a, **_kw: _ls_proc(spaces),
    )
    assert code_nomatch == 0 and payload_nomatch["ui_adoption_mode"] == "headless_noop"


def test_plan_spawn_cwd_and_probe_failures(tmp_path: Path) -> None:
    rel_payload, rel_code = pane.run_cli(
        ["plan-spawn", "--role", "rev", "--id", "1", "--cwd", "relative/path"],
        probe_fn=_ready_probe(),
    )
    assert rel_code == 2 and rel_payload["reason"] == "cwd_not_absolute"

    missing_dir = tmp_path / "does-not-exist"
    miss_payload, miss_code = pane.run_cli(
        ["plan-spawn", "--role", "rev", "--id", "1", "--cwd", str(missing_dir)],
        probe_fn=_ready_probe(),
    )
    assert miss_code == 1
    assert miss_payload["status"] == "unavailable"
    assert miss_payload["reason"] == "cwd_not_found"

    existing = tmp_path / "repo"
    existing.mkdir()

    def _down_probe(_argv: list[str], *, env: Any = None) -> tuple[dict[str, Any], int]:
        return (
            {
                "schema": "aquarium.herdr-core-probe/v1",
                "status": "unavailable",
                "reason": "socket_missing",
                "socket_source": "default",
                "core_id": None,
            },
            1,
        )

    down_payload, down_code = pane.run_cli(
        ["plan-spawn", "--role", "rev", "--id", "1", "--cwd", str(existing)],
        env={},
        probe_fn=_down_probe,
    )
    assert down_code == 1
    assert down_payload["status"] == "unavailable"
    assert down_payload["reason"] == "socket_missing"
    assert down_payload["probe_status"] == "unavailable"
    assert down_payload["core_id"] is None


def test_adopt_ui_retries_and_renames_without_focus() -> None:
    calls: list[list[str]] = []
    sleeps: list[float] = []
    ls_sequence = [
        _ls_proc([{"id": "sp1", "tabs": []}]),
        _ls_proc(
            [
                {
                    "id": "sp1",
                    "tabs": [
                        {
                            "id": "tb-new",
                            "terminals": [
                                {
                                    "terminal": "t77",
                                    "name": "c-rev-9",
                                    "pane": "p88",
                                }
                            ],
                        }
                    ],
                }
            ]
        ),
    ]

    def fake_runner(argv: list[str], **_kw: Any) -> SimpleNamespace:
        calls.append(list(argv))
        if argv[:2] == ["herdr-app", "ls"]:
            return ls_sequence.pop(0)
        return _ok_proc()

    payload, code = pane.run_cli(
        [
            "adopt-ui",
            "--terminal",
            "c-rev-9",
            "--ui-title",
            "[C] rev-9",
            "--tab-id",
            "tb-new",
            "--retries",
            "3",
            "--retry-delay",
            "0.1",
        ],
        env={},
        which_fn=lambda _name: "/usr/local/bin/herdr-app",
        runner=fake_runner,
        sleep_fn=sleeps.append,
    )
    assert code == 0
    assert payload == {
        "schema": "aquarium.herdr-core-pane/v1",
        "status": "adopted",
        "terminal": "t77",
        "tab_id": "tb-new",
        "pane_id": "p88",
        "ui_title": "[C] rev-9",
        "tab_renamed": True,
        "pane_renamed": True,
    }
    assert sleeps == [0.1]
    assert calls == [
        ["herdr-app", "ls"],
        ["herdr-app", "ls"],
        ["herdr-app", "do", "tab.rename", "--id", "tb-new", "--name", "[C] rev-9"],
        ["herdr-app", "do", "pane.rename", "--pane", "p88", "--name", "[C] rev-9"],
    ]
    assert all("focus" not in arg for cmd in calls for arg in cmd)


def test_adopt_ui_headless_noop_variants() -> None:
    # Non-default endpoint variants never invoke herdr-app.
    cases = [
        (["--session", "custom"], {}),
        (["--socket", SECRET_SOCK], {}),
        ([], {"HC_SOCKET": SECRET_SOCK}),
        ([], {"HC_SESSION": "alt"}),
    ]
    for extra_argv, env in cases:
        payload, code = pane.run_cli(
            [
                "adopt-ui",
                "--terminal",
                "t1",
                "--ui-title",
                "[C] rev-1",
                *extra_argv,
            ],
            env=env,
            which_fn=lambda _name: "/usr/local/bin/herdr-app",
            runner=lambda *_a, **_kw: pytest.fail("must not call herdr-app"),
        )
        assert code == 0
        assert payload["status"] == "headless_noop"
        assert payload["reason"] == "non_default_endpoint"
        assert SECRET_SOCK not in json.dumps(payload)

    # Explicit --session default overrides HC_SESSION=alt and ambient HC_SOCKET.
    for override_env in ({"HC_SESSION": "alt"}, {"HC_SOCKET": SECRET_SOCK}):
        default_calls: list[list[str]] = []
        p_def, c_def = pane.run_cli(
            [
                "adopt-ui",
                "--terminal",
                "t1",
                "--ui-title",
                "[C] rev-1",
                "--session",
                "default",
            ],
            env=override_env,
            which_fn=lambda _name: "/usr/local/bin/herdr-app",
            runner=lambda argv, _calls=default_calls, **_kw: (
                _calls.append(list(argv))
                or _ls_proc(
                    [
                        {
                            "id": "sp1",
                            "tabs": [
                                {
                                    "id": "tb1",
                                    "terminals": [{"terminal": "t1", "pane": None}],
                                }
                            ],
                        }
                    ]
                )
                if argv[:2] == ["herdr-app", "ls"]
                else _ok_proc()
            ),
        )
        assert (
            c_def == 0
            and p_def["status"] == "adopted"
            and p_def["pane_renamed"] is False
        )
        assert default_calls[0] == ["herdr-app", "ls"]

    # Missing herdr-app -> headless_noop.
    p_miss, c_miss = pane.run_cli(
        ["adopt-ui", "--terminal", "t1", "--ui-title", "[C] rev-1"],
        env={},
        which_fn=lambda _name: None,
    )
    assert c_miss == 0 and p_miss["reason"] == "herdr_app_unavailable"

    # Present but unreachable / bad-JSON / timed-out herdr-app -> headless_noop.
    for bad_runner in (
        lambda *_a, **_kw: _fail_proc(1),
        lambda *_a, **_kw: SimpleNamespace(returncode=0, stdout="{bad", stderr=""),
        lambda *_a, **_kw: (_ for _ in ()).throw(
            subprocess.TimeoutExpired(["herdr-app", "ls"], 5.0)
        ),
    ):
        p_bad, c_bad = pane.run_cli(
            ["adopt-ui", "--terminal", "t1", "--ui-title", "[C] rev-1"],
            env={},
            which_fn=lambda _name: "/usr/local/bin/herdr-app",
            runner=bad_runner,
        )
        assert c_bad == 0 and p_bad["status"] == "headless_noop"
        assert p_bad["reason"] == "herdr_app_unavailable"

    # Remote Space and mismatched --tab-id are skipped rather than falsely renamed.
    p_remote, c_remote = pane.run_cli(
        [
            "adopt-ui",
            "--terminal",
            "c-rev-1",
            "--ui-title",
            "[C] rev-1",
            "--tab-id",
            "tb-target",
            "--retries",
            "1",
        ],
        env={},
        which_fn=lambda _name: "/usr/local/bin/herdr-app",
        runner=lambda argv, **_kw: (
            _ls_proc(
                [
                    {
                        "id": "sp-remote",
                        "machine": "vps-1",
                        "tabs": [
                            {
                                "id": "tb-target",
                                "terminals": [
                                    {"terminal": "t9", "name": "c-rev-1", "pane": "p9"}
                                ],
                            }
                        ],
                    },
                    {
                        "id": "sp-local",
                        "machine": None,
                        "tabs": [
                            {
                                "id": "tb-other",
                                "terminals": [
                                    {"terminal": "t1", "name": "c-rev-1", "pane": "p1"}
                                ],
                            }
                        ],
                    },
                ]
            )
            if argv[:2] == ["herdr-app", "ls"]
            else pytest.fail("must not rename remote or mismatched tab")
        ),
    )
    assert c_remote == 0 and p_remote["status"] == "headless_noop"
    assert p_remote["reason"] == "terminal_not_adopted"

    # Invalid session name exits 2 in adopt-ui.
    p_bad_sess, c_bad_sess = pane.run_cli(
        [
            "adopt-ui",
            "--terminal",
            "t1",
            "--ui-title",
            "[C] rev-1",
            "--session",
            "a/b",
        ],
        env={},
    )
    assert c_bad_sess == 2 and p_bad_sess["reason"] == "invalid_session_name"

    # Unadopted after retries -> headless_noop.
    sleeps: list[float] = []
    p_unadopted, c_unadopted = pane.run_cli(
        [
            "adopt-ui",
            "--terminal",
            "t-missing",
            "--ui-title",
            "[C] rev-1",
            "--retries",
            "2",
            "--retry-delay",
            "0.05",
        ],
        env={},
        which_fn=lambda _name: "/usr/local/bin/herdr-app",
        runner=lambda *_a, **_kw: _ls_proc([]),
        sleep_fn=sleeps.append,
    )
    assert c_unadopted == 0 and p_unadopted["reason"] == "terminal_not_adopted"
    assert sleeps == [0.05]


def test_adopt_ui_rename_failures_return_exit_1() -> None:
    ls = _ls_proc(
        [
            {
                "id": "sp1",
                "tabs": [
                    {
                        "id": "tb1",
                        "terminals": [{"terminal": "t1", "pane": "p1"}],
                    }
                ],
            }
        ]
    )

    def tab_fail(argv: list[str], **_kw: Any) -> SimpleNamespace:
        return ls if argv[:2] == ["herdr-app", "ls"] else _fail_proc(1)

    p_tab, c_tab = pane.run_cli(
        ["adopt-ui", "--terminal", "t1", "--ui-title", "[C] rev-1", "--retries", "1"],
        env={},
        which_fn=lambda _name: "/usr/local/bin/herdr-app",
        runner=tab_fail,
    )
    assert c_tab == 1
    assert p_tab["status"] == "rename_failed"
    assert p_tab["reason"] == "tab_rename_failed"
    assert p_tab["tab_renamed"] is False
    assert p_tab["pane_renamed"] is False

    def pane_fail(argv: list[str], **_kw: Any) -> SimpleNamespace:
        if argv[:2] == ["herdr-app", "ls"]:
            return ls
        if argv[:3] == ["herdr-app", "do", "tab.rename"]:
            return _ok_proc()
        return _fail_proc(1)

    p_pane, c_pane = pane.run_cli(
        ["adopt-ui", "--terminal", "t1", "--ui-title", "[C] rev-1", "--retries", "1"],
        env={},
        which_fn=lambda _name: "/usr/local/bin/herdr-app",
        runner=pane_fail,
    )
    assert c_pane == 1
    assert p_pane["status"] == "rename_failed"
    assert p_pane["reason"] == "pane_rename_failed"
    assert p_pane["tab_renamed"] is True
    assert p_pane["pane_renamed"] is False


def test_blackbox_isolated_cli_execution(tmp_path: Path) -> None:
    def run_cmd(
        *args: str, env: dict[str, str] | None = None
    ) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            [sys.executable, "-I", "-S", "-B", str(SCRIPT), *args],
            cwd=str(tmp_path),
            env={"HOME": str(tmp_path), "PATH": ""} if env is None else env,
            capture_output=True,
            text=True,
            timeout=10.0,
            check=False,
        )

    ok = run_cmd("normalize", "--role", "rev", "--id", "TASK-334")
    assert ok.returncode == 0
    assert ok.stderr == ""
    data = json.loads(ok.stdout)
    assert data["core_slug"] == "c-rev-task-334"
    assert data["ui_title"] == "[C] rev-task-334"

    bad = run_cmd("normalize", "--role", "bogus", "--id", "x")
    assert bad.returncode == 2
    assert bad.stderr == ""
    assert json.loads(bad.stdout)["status"] == "invalid_arguments"

    # plan-spawn imports probe_herdr_core cleanly under -I -S -B without leaking socket path.
    plan_fail = run_cmd(
        "plan-spawn",
        "--role",
        "rev",
        "--id",
        "334",
        "--cwd",
        str(tmp_path),
        "--socket",
        SECRET_SOCK,
    )
    assert plan_fail.returncode == 1
    assert plan_fail.stderr == ""
    assert SECRET_SOCK not in plan_fail.stdout
    assert json.loads(plan_fail.stdout)["status"] == "unavailable"

    # adopt-ui on custom socket exits 0 headless_noop without leaking socket path.
    noop = run_cmd(
        "adopt-ui",
        "--terminal",
        "t1",
        "--ui-title",
        "[C] rev-1",
        "--socket",
        SECRET_SOCK,
    )
    assert noop.returncode == 0
    assert noop.stderr == ""
    assert SECRET_SOCK not in noop.stdout
    assert json.loads(noop.stdout)["reason"] == "non_default_endpoint"


@pytest.mark.parametrize(
    "argv,expected_reason",
    [
        (
            [
                "plan-spawn",
                "--role",
                "rev",
                "--id",
                "1",
                "--cwd",
                "/tmp",
                "--session",
                "a",
                "--socket",
                "/tmp/a.sock",
            ],
            "mutually_exclusive_args",
        ),
        (
            [
                "adopt-ui",
                "--terminal",
                "t1",
                "--ui-title",
                "[C] rev-1",
                "--retries",
                "0",
            ],
            "invalid_retries",
        ),
        (
            [
                "adopt-ui",
                "--terminal",
                "t1",
                "--ui-title",
                "[C] rev-1",
                "--retries",
                "21",
            ],
            "invalid_retries",
        ),
        (
            [
                "adopt-ui",
                "--terminal",
                "t1",
                "--ui-title",
                "[C] rev-1",
                "--retry-delay",
                "-0.1",
            ],
            "invalid_retry_delay",
        ),
        (
            [
                "adopt-ui",
                "--terminal",
                "t1",
                "--ui-title",
                "[C] rev-1",
                "--retry-delay",
                "nan",
            ],
            "invalid_retry_delay",
        ),
    ],
)
def test_invalid_plan_and_adopt_cli_args_exit_2(
    argv: list[str], expected_reason: str
) -> None:
    payload, code = pane.run_cli(argv)
    assert code == 2
    assert payload["status"] == "invalid_arguments"
    assert payload["reason"] == expected_reason
