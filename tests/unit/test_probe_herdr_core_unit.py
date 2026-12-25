"""Unit tests for plugins/aquarium/shared/probe_herdr_core.py (in-memory only).

No AF_UNIX sockets and no product CLI subprocesses per AQTEST-004 and AQTEST-010.
"""

from __future__ import annotations

import errno
import importlib.util
import io
import json
import sys
from pathlib import Path
from typing import Any

import pytest

ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "plugins/aquarium/shared/probe_herdr_core.py"


def _load_probe_module():
    spec = importlib.util.spec_from_file_location("probe_herdr_core_unit_mod", SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    prev = sys.dont_write_bytecode
    sys.dont_write_bytecode = True
    try:
        spec.loader.exec_module(module)
    finally:
        sys.dont_write_bytecode = prev
    return module


probe = _load_probe_module()

SECRET_SENTINEL = "SECRET_PATH_TOKEN_98765"


def _default_hello(
    *,
    generation: Any = 1,
    version: Any = "0.1.23",
    core_id: Any = "core-abc-123",
    core_name: Any = "test-host",
    methods: Any = None,
) -> dict[str, Any]:
    return {
        "generation": generation,
        "version": version,
        "core": {"id": core_id, "name": core_name},
        "framed": False,
        "methods": list(probe.DEFAULT_REQUIRED_METHODS) if methods is None else methods,
        "features": ["status"],
    }


def _default_status(
    *,
    core_id: Any = "core-abc-123",
    pid: Any = 4242,
    live: Any = 3,
    finished: Any = 1,
    uptime_ms: Any = 12345,
) -> dict[str, Any]:
    return {
        "core": {"id": core_id, "name": "test-host"},
        "pid": pid,
        "live": live,
        "finished": finished,
        "uptime_ms": uptime_ms,
        "version": "0.1.23",
        "holders": [],
    }


class FakeRpcClient:
    """In-memory fake RPC transport recording calls and closing cleanly."""

    def __init__(
        self,
        responses: dict[str, Any],
        *,
        recorded: list[tuple[str, float, str, dict[str, Any]]] | None = None,
        socket_path: str = "",
        timeout: float = 0.0,
    ) -> None:
        self._responses = responses
        self._recorded = recorded
        self._socket_path = socket_path
        self._timeout = timeout
        self.closed = False

    def call(self, method: str, params: dict[str, Any]) -> dict[str, Any]:
        if self._recorded is not None:
            self._recorded.append(
                (self._socket_path, self._timeout, method, dict(params))
            )
        value = self._responses[method]
        if isinstance(value, Exception):
            raise value
        return value

    def close(self) -> None:
        self.closed = True


def _make_factory(
    hello: Any = None,
    status: Any = None,
    *,
    recorded: list[tuple[str, float, str, dict[str, Any]]] | None = None,
    clients: list[FakeRpcClient] | None = None,
):
    responses = {
        "hello": _default_hello() if hello is None else hello,
        "server.status": _default_status() if status is None else status,
    }

    def factory(socket_path: str, timeout: float) -> FakeRpcClient:
        client = FakeRpcClient(
            responses,
            recorded=recorded,
            socket_path=socket_path,
            timeout=timeout,
        )
        if clients is not None:
            clients.append(client)
        return client

    return factory


def _assert_no_leak(payload: dict[str, Any], *secrets: str) -> None:
    serialized = json.dumps(payload)
    for secret in secrets:
        if secret:
            assert secret not in serialized


def test_ready_happy_path_and_schema_shape(tmp_path: Path) -> None:
    home = tmp_path / "home"
    default_sock = home / ".local/state/herdr-core/default/default.sock"
    recorded: list[tuple[str, float, str, dict[str, Any]]] = []
    clients: list[FakeRpcClient] = []
    env = {
        "HOME": str(home),
        "HC_TERMINAL_ID": "t40",
        "HC_TERMINAL_SOCKET": str(default_sock),
    }
    payload, code = probe.run_probe(
        [],
        env=env,
        home=home,
        rpc_factory=_make_factory(recorded=recorded, clients=clients),
    )
    assert code == 0
    assert payload["schema"] == "aquarium.herdr-core-probe/v1"
    assert payload["status"] == "ready"
    assert "reason" not in payload
    assert payload["socket_source"] == "default"
    assert payload["core_id"] == "core-abc-123"
    assert payload["core_name"] == "test-host"
    assert payload["pid"] == 4242
    assert payload["version"] == "0.1.23"
    assert payload["generation"] == 1
    assert payload["methods_verified"] == list(probe.DEFAULT_REQUIRED_METHODS)
    assert payload["missing_methods"] == []
    assert payload["live"] == 3
    assert payload["finished"] == 1
    assert payload["uptime_ms"] == 12345
    assert payload["caller_context"] == {
        "herdr_env_enabled": False,
        "tui_identity_claim_present": False,
        "hc_terminal_id_present": True,
        "hc_terminal_socket_present": True,
        "hc_terminal_socket_matches_resolved": True,
    }
    assert recorded == [
        (str(default_sock), 3.0, "hello", {"generation": 1}),
        (str(default_sock), 3.0, "server.status", {}),
    ]
    assert len(clients) == 1 and clients[0].closed is True
    _assert_no_leak(payload, str(home), str(default_sock), "t40")


def test_five_level_socket_precedence(tmp_path: Path) -> None:
    home = tmp_path / "home"
    state_home = tmp_path / "state"
    cli_sock = str(tmp_path / f"cli-{SECRET_SENTINEL}.sock")
    env_sock = str(tmp_path / f"env-{SECRET_SENTINEL}.sock")

    full_env = {
        "HOME": str(home),
        "XDG_STATE_HOME": str(state_home),
        "HC_SOCKET": env_sock,
        "HC_SESSION": "env-sess",
        "HC_TERMINAL_SOCKET": str(tmp_path / "term.sock"),
    }

    # Level 1: --socket beats everything
    rec: list[tuple[str, float, str, dict[str, Any]]] = []
    payload, code = probe.run_probe(
        ["--socket", cli_sock],
        env=full_env,
        home=home,
        rpc_factory=_make_factory(recorded=rec),
    )
    assert code == 0 and payload["socket_source"] == "cli_socket"
    assert rec[0][0] == cli_sock
    assert payload["caller_context"]["hc_terminal_socket_matches_resolved"] is False
    _assert_no_leak(payload, cli_sock, env_sock, SECRET_SENTINEL)

    # Level 2: --session beats HC_SOCKET, HC_SESSION, default
    rec = []
    payload, code = probe.run_probe(
        ["--session", "cli-sess"],
        env=full_env,
        home=home,
        rpc_factory=_make_factory(recorded=rec),
    )
    assert code == 0 and payload["socket_source"] == "cli_session"
    assert rec[0][0] == str(state_home / "herdr-core/cli-sess/cli-sess.sock")
    _assert_no_leak(payload, str(state_home), env_sock)

    # Level 3: HC_SOCKET beats HC_SESSION, default
    rec = []
    payload, code = probe.run_probe(
        [],
        env=full_env,
        home=home,
        rpc_factory=_make_factory(recorded=rec),
    )
    assert code == 0 and payload["socket_source"] == "env_socket"
    assert rec[0][0] == env_sock
    _assert_no_leak(payload, env_sock, SECRET_SENTINEL)

    # Level 4: HC_SESSION beats default and is never overridden by HC_TERMINAL_SOCKET
    rec = []
    env_no_sock = {k: v for k, v in full_env.items() if k != "HC_SOCKET"}
    payload, code = probe.run_probe(
        [],
        env=env_no_sock,
        home=home,
        rpc_factory=_make_factory(recorded=rec),
    )
    assert code == 0 and payload["socket_source"] == "env_session"
    assert rec[0][0] == str(state_home / "herdr-core/env-sess/env-sess.sock")
    assert payload["caller_context"]["hc_terminal_socket_present"] is True
    assert payload["caller_context"]["hc_terminal_socket_matches_resolved"] is False

    # Level 5: implicit default
    rec = []
    env_default = {"HOME": str(home), "XDG_STATE_HOME": str(state_home)}
    payload, code = probe.run_probe(
        [],
        env=env_default,
        home=home,
        rpc_factory=_make_factory(recorded=rec),
    )
    assert code == 0 and payload["socket_source"] == "default"
    assert rec[0][0] == str(state_home / "herdr-core/default/default.sock")


def test_hc_terminal_socket_ambiguity_and_symlink_equivalence(tmp_path: Path) -> None:
    home = tmp_path / "home"
    default_dir = home / ".local/state/herdr-core/default"
    default_dir.mkdir(parents=True)
    default_sock = default_dir / "default.sock"
    link_sock = tmp_path / "alias.sock"
    link_sock.symlink_to(default_sock)

    # Symlink resolving to the same real path passes corroboration.
    payload, code = probe.run_probe(
        [],
        env={"HOME": str(home), "HC_TERMINAL_SOCKET": str(link_sock)},
        home=home,
        rpc_factory=_make_factory(),
    )
    assert code == 0
    assert payload["status"] == "ready"
    assert payload["caller_context"]["hc_terminal_socket_matches_resolved"] is True

    # Different path on implicit default fails closed with terminal_socket_ambiguity.
    other_sock = str(tmp_path / f"other-{SECRET_SENTINEL}.sock")
    payload, code = probe.run_probe(
        [],
        env={"HOME": str(home), "HC_TERMINAL_SOCKET": other_sock},
        home=home,
        rpc_factory=lambda *_: pytest.fail("must not connect on ambiguity"),
    )
    assert code == 1
    assert payload["status"] == "mismatch"
    assert payload["reason"] == "terminal_socket_ambiguity"
    assert payload["socket_source"] == "default"
    assert payload["caller_context"]["hc_terminal_socket_present"] is True
    assert payload["caller_context"]["hc_terminal_socket_matches_resolved"] is False
    _assert_no_leak(payload, other_sock, SECRET_SENTINEL)


@pytest.mark.parametrize(
    "bad_name",
    [
        "",
        "   ",
        "..",
        "a..b",
        "a/b",
        "a\\b",
        "a.b",
        "a:b",
        "a*b",
        "a?b",
        'a"b',
        "a<b",
        "a>b",
        "a|b",
        "a\x00b",
        "a\nb",
        "a\x7fb",
        "a\u009bb",
    ],
)
def test_unsafe_session_name_rejected(tmp_path: Path, bad_name: str) -> None:
    home = tmp_path / "home"
    # CLI --session -> invalid_arguments (exit 2)
    payload_cli, code_cli = probe.run_probe(
        ["--session", bad_name],
        env={"HOME": str(home)},
        home=home,
        rpc_factory=lambda *_: pytest.fail("must not connect on bad session"),
    )
    assert code_cli == 2
    assert payload_cli["status"] == "invalid_arguments"
    assert payload_cli["reason"] == "invalid_session_name"

    # Env HC_SESSION (non-empty) -> unavailable (exit 1)
    if bad_name:
        payload_env, code_env = probe.run_probe(
            [],
            env={"HOME": str(home), "HC_SESSION": bad_name},
            home=home,
            rpc_factory=lambda *_: pytest.fail("must not connect on bad env session"),
        )
        assert code_env == 1
        assert payload_env["status"] == "unavailable"
        assert payload_env["reason"] == "invalid_session_name"


@pytest.mark.parametrize(
    "config_text,expected_reason",
    [
        ('socket = "/custom/path.sock"\n', "config_socket_override"),
        ('[server]\nsocket = "/nested/path.sock"\n', "config_socket_override"),
        ("socket = 123\n", "config_unreadable"),
        ("not valid toml = = [\n", "config_unreadable"),
    ],
)
def test_config_toml_fail_closed_and_explicit_bypass(
    tmp_path: Path, config_text: str, expected_reason: str
) -> None:
    home = tmp_path / "home"
    cfg_home = tmp_path / "config"
    cfg_file = cfg_home / "herdr-core/config.toml"
    cfg_file.parent.mkdir(parents=True)
    cfg_file.write_text(config_text, encoding="utf-8")
    env = {"HOME": str(home), "XDG_CONFIG_HOME": str(cfg_home)}

    # Implicit default, HC_SESSION, and --session all fail closed.
    for argv, extra_env in (
        ([], {}),
        (["--session", "work"], {}),
        ([], {"HC_SESSION": "work"}),
    ):
        payload, code = probe.run_probe(
            argv,
            env={**env, **extra_env},
            home=home,
            rpc_factory=lambda *_: pytest.fail("must not connect when config blocks"),
        )
        assert code == 1
        assert payload["status"] == "unavailable"
        assert payload["reason"] == expected_reason
        _assert_no_leak(
            payload, "/custom/path.sock", "/nested/path.sock", str(cfg_home)
        )

    # Explicit --socket and HC_SOCKET bypass the guard.
    explicit = str(tmp_path / "explicit.sock")
    payload, code = probe.run_probe(
        ["--socket", explicit],
        env=env,
        home=home,
        rpc_factory=_make_factory(),
    )
    assert code == 0 and payload["status"] == "ready"
    payload, code = probe.run_probe(
        [],
        env={**env, "HC_SOCKET": explicit},
        home=home,
        rpc_factory=_make_factory(),
    )
    assert code == 0 and payload["status"] == "ready"


def test_config_toml_empty_socket_and_comments_allowed(tmp_path: Path) -> None:
    home = tmp_path / "home"
    cfg_file = home / ".config/herdr-core/config.toml"
    cfg_file.parent.mkdir(parents=True)
    cfg_file.write_text('# comment\nsocket = ""\nnotes = false\n', encoding="utf-8")
    payload, code = probe.run_probe(
        [],
        env={"HOME": str(home)},
        home=home,
        rpc_factory=_make_factory(),
    )
    assert code == 0 and payload["status"] == "ready"


def test_config_toml_dangling_symlink_unreadable(tmp_path: Path) -> None:
    home = tmp_path / "home"
    cfg_file = home / ".config/herdr-core/config.toml"
    cfg_file.parent.mkdir(parents=True)
    cfg_file.symlink_to(tmp_path / "does-not-exist.toml")
    payload, code = probe.run_probe(
        [],
        env={"HOME": str(home)},
        home=home,
        rpc_factory=lambda *_: pytest.fail("must not connect on unreadable config"),
    )
    assert code == 1
    assert payload["status"] == "unavailable"
    assert payload["reason"] == "config_unreadable"


@pytest.mark.parametrize(
    "config_text,expected_status,expected_reason",
    [
        ("# just comments\n\n", "ready", None),
        ('socket = "/alt.sock"\n', "unavailable", "config_socket_override"),
        ("notes = false\n", "unavailable", "config_unreadable"),
    ],
)
def test_config_toml_pre_311_fallback(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    config_text: str,
    expected_status: str,
    expected_reason: str | None,
) -> None:
    monkeypatch.setattr(probe, "tomllib", None)
    home = tmp_path / "home"
    cfg_file = home / ".config/herdr-core/config.toml"
    cfg_file.parent.mkdir(parents=True)
    cfg_file.write_text(config_text, encoding="utf-8")
    payload, code = probe.run_probe(
        [],
        env={"HOME": str(home)},
        home=home,
        rpc_factory=_make_factory(),
    )
    assert payload["status"] == expected_status
    assert payload.get("reason") == expected_reason
    assert code == (0 if expected_status == "ready" else 1)


def test_xdg_runtime_dir_fail_closed_and_explicit_bypass(tmp_path: Path) -> None:
    home = tmp_path / "home"
    runtime_dir = str(tmp_path / f"rt-{SECRET_SENTINEL}")
    env = {"HOME": str(home), "XDG_RUNTIME_DIR": runtime_dir}

    for argv, extra_env in (
        ([], {}),
        (["--session", "dev"], {}),
        ([], {"HC_SESSION": "dev"}),
    ):
        payload, code = probe.run_probe(
            argv,
            env={**env, **extra_env},
            home=home,
            rpc_factory=lambda *_: pytest.fail("must not connect with XDG_RUNTIME_DIR"),
        )
        assert code == 1
        assert payload["status"] == "unavailable"
        assert payload["reason"] == "xdg_runtime_dir_ambiguous"
        _assert_no_leak(payload, runtime_dir, SECRET_SENTINEL)

    explicit = str(tmp_path / "explicit.sock")
    payload, code = probe.run_probe(
        ["--socket", explicit], env=env, home=home, rpc_factory=_make_factory()
    )
    assert code == 0 and payload["status"] == "ready"
    payload, code = probe.run_probe(
        [],
        env={**env, "HC_SOCKET": explicit},
        home=home,
        rpc_factory=_make_factory(),
    )
    assert code == 0 and payload["status"] == "ready"


@pytest.mark.parametrize(
    "hello,status,expected_status,expected_reason",
    [
        (
            _default_hello(generation=2),
            None,
            "incompatible",
            "unsupported_generation",
        ),
        (
            _default_hello(generation=True),
            None,
            "incompatible",
            "unsupported_generation",
        ),
        (
            _default_hello(version=""),
            None,
            "incompatible",
            "invalid_hello",
        ),
        (
            _default_hello(core_id=""),
            None,
            "incompatible",
            "invalid_hello",
        ),
        (
            _default_hello(methods="not-a-list"),
            None,
            "incompatible",
            "invalid_hello",
        ),
        (
            _default_hello(methods=["hello", "server.status"]),
            None,
            "incompatible",
            "missing_methods",
        ),
        (
            None,
            _default_status(core_id="different-core"),
            "mismatch",
            "core_id_mismatch",
        ),
        (
            None,
            _default_status(pid=0),
            "incompatible",
            "invalid_status",
        ),
        (
            None,
            _default_status(pid=True),
            "incompatible",
            "invalid_status",
        ),
        (
            None,
            _default_status(live=-1),
            "incompatible",
            "invalid_status",
        ),
        (
            None,
            "not-a-dict",
            "incompatible",
            "invalid_status",
        ),
        (
            probe.ProbeError("incompatible", "unsupported_generation", exit_code=1),
            None,
            "incompatible",
            "unsupported_generation",
        ),
        (
            probe.ProbeError("incompatible", "rpc_error", exit_code=1),
            None,
            "incompatible",
            "rpc_error",
        ),
        (
            probe.ProbeError("incompatible", "malformed_response", exit_code=1),
            None,
            "incompatible",
            "malformed_response",
        ),
    ],
)
def test_protocol_validation_matrix(
    tmp_path: Path,
    hello: Any,
    status: Any,
    expected_status: str,
    expected_reason: str,
) -> None:
    home = tmp_path / "home"
    payload, code = probe.run_probe(
        [],
        env={"HOME": str(home)},
        home=home,
        rpc_factory=_make_factory(hello=hello, status=status),
    )
    assert code == 1
    assert payload["status"] == expected_status
    assert payload["reason"] == expected_reason
    if expected_reason == "missing_methods":
        assert "terminal.run" in payload["missing_methods"]
        assert payload["methods_verified"] == ["hello", "server.status"]


def test_custom_require_method_and_continuity_guards(tmp_path: Path) -> None:
    home = tmp_path / "home"
    env = {"HOME": str(home)}

    # Missing custom method fails incompatible.
    payload, code = probe.run_probe(
        ["--require-method", "custom.op", "--require-method", "hello"],
        env=env,
        home=home,
        rpc_factory=_make_factory(),
    )
    assert code == 1
    assert payload["status"] == "incompatible"
    assert payload["reason"] == "missing_methods"
    assert payload["missing_methods"] == ["custom.op"]

    # Present custom method passes alongside matching continuity guards.
    hello = _default_hello(methods=[*probe.DEFAULT_REQUIRED_METHODS, "custom.op"])
    payload, code = probe.run_probe(
        [
            "--require-method",
            "custom.op",
            "--expected-core-id",
            "core-abc-123",
            "--expected-pid",
            "4242",
        ],
        env=env,
        home=home,
        rpc_factory=_make_factory(hello=hello),
    )
    assert code == 0 and payload["status"] == "ready"
    assert "custom.op" in payload["methods_verified"]

    # Wrong --expected-core-id -> endpoint_drift
    payload, code = probe.run_probe(
        ["--expected-core-id", "other-core"],
        env=env,
        home=home,
        rpc_factory=_make_factory(),
    )
    assert code == 1
    assert payload["status"] == "mismatch"
    assert payload["reason"] == "endpoint_drift"

    # Wrong --expected-pid -> daemon_pid_drift
    payload, code = probe.run_probe(
        ["--expected-pid", "9999"],
        env=env,
        home=home,
        rpc_factory=_make_factory(),
    )
    assert code == 1
    assert payload["status"] == "mismatch"
    assert payload["reason"] == "daemon_pid_drift"


@pytest.mark.parametrize(
    "argv,expected_reason",
    [
        (["--socket", "/tmp/a.sock", "--session", "dev"], "mutually_exclusive_args"),
        (["--unknown-flag", SECRET_SENTINEL], "invalid_arguments"),
        (["--timeout", "0"], "invalid_timeout"),
        (["--timeout", "-1"], "invalid_timeout"),
        (["--timeout", "30.1"], "invalid_timeout"),
        (["--timeout", "nan"], "invalid_timeout"),
        (["--timeout", "inf"], "invalid_timeout"),
        (["--timeout", "abc"], "invalid_timeout"),
        (["--expected-pid", "0"], "invalid_expected_pid"),
        (["--expected-pid", "-5"], "invalid_expected_pid"),
        (["--expected-pid", "+5"], "invalid_expected_pid"),
        (["--expected-pid", "abc"], "invalid_expected_pid"),
        (["--expected-core-id", "   "], "invalid_expected_core_id"),
        (["--require-method", "   "], "invalid_require_method"),
        (["--socket", "   "], "invalid_socket_path"),
    ],
)
def test_invalid_cli_arguments_exit_2_without_leaking(
    tmp_path: Path, argv: list[str], expected_reason: str
) -> None:
    payload, code = probe.run_probe(
        argv,
        env={"HOME": str(tmp_path)},
        home=tmp_path,
        rpc_factory=lambda *_: pytest.fail("must not connect on invalid args"),
    )
    assert code == 2
    assert payload["status"] == "invalid_arguments"
    assert payload["reason"] == expected_reason
    _assert_no_leak(payload, SECRET_SENTINEL, "/tmp/a.sock")


def test_caller_context_booleans_for_tui_and_core(tmp_path: Path) -> None:
    home = tmp_path / "home"
    env = {
        "HOME": str(home),
        "HERDR_ENV": "1",
        "HERDR_PANE_ID": f"pane-{SECRET_SENTINEL}",
        "HC_TERMINAL_ID": f"t-{SECRET_SENTINEL}",
        "HC_TERMINAL_SOCKET": str(
            home / ".local/state/herdr-core/default/default.sock"
        ),
    }
    payload, code = probe.run_probe([], env=env, home=home, rpc_factory=_make_factory())
    assert code == 0
    assert payload["caller_context"] == {
        "herdr_env_enabled": True,
        "tui_identity_claim_present": True,
        "hc_terminal_id_present": True,
        "hc_terminal_socket_present": True,
        "hc_terminal_socket_matches_resolved": True,
    }
    _assert_no_leak(payload, SECRET_SENTINEL, str(home))


@pytest.mark.parametrize(
    "exc",
    [
        PermissionError(errno.EACCES, "denied"),
        OSError(errno.ELOOP, "loop"),
    ],
)
def test_config_toml_lstat_error_fails_closed_with_explicit_bypass(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, exc: OSError
) -> None:
    home = tmp_path / "home"
    cfg_path = home / ".config/herdr-core/config.toml"
    real_lstat = probe.os.lstat

    def failing_lstat(path: Any, *args: Any, **kwargs: Any) -> Any:
        if Path(path) == cfg_path:
            raise exc
        return real_lstat(path, *args, **kwargs)

    monkeypatch.setattr(probe.os, "lstat", failing_lstat)
    payload, code = probe.run_probe(
        [],
        env={"HOME": str(home)},
        home=home,
        rpc_factory=lambda *_: pytest.fail("must not connect on lstat error"),
    )
    assert code == 1
    assert payload["status"] == "unavailable"
    assert payload["reason"] == "config_unreadable"

    explicit = str(tmp_path / "explicit.sock")
    payload_bypass, code_bypass = probe.run_probe(
        ["--socket", explicit],
        env={"HOME": str(home)},
        home=home,
        rpc_factory=_make_factory(),
    )
    assert code_bypass == 0 and payload_bypass["status"] == "ready"


class _StubSock:
    def sendall(self, _data: bytes) -> None:
        return None

    def close(self) -> None:
        return None


@pytest.mark.parametrize(
    "method,raw_reply,expected_reason",
    [
        ("hello", b"NOT_JSON\n", "malformed_response"),
        ("hello", b"[" * 2000 + b"]" * 2000 + b"\n", "malformed_response"),
        (
            "hello",
            (
                json.dumps({"jsonrpc": "2.0", "id": 1, "result": {}, "error": None})
                + "\n"
            ).encode("utf-8"),
            "malformed_response",
        ),
        (
            "hello",
            (json.dumps({"jsonrpc": "2.0", "id": 1}) + "\n").encode("utf-8"),
            "malformed_response",
        ),
        (
            "hello",
            (
                json.dumps(
                    {
                        "jsonrpc": "2.0",
                        "id": 1,
                        "error": {
                            "code": -32000,
                            "data": {"kind": "unsupported_generation"},
                        },
                    }
                )
                + "\n"
            ).encode("utf-8"),
            "unsupported_generation",
        ),
        (
            "server.status",
            (
                json.dumps(
                    {
                        "jsonrpc": "2.0",
                        "id": 1,
                        "error": {"code": -32601, "message": "not found"},
                    }
                )
                + "\n"
            ).encode("utf-8"),
            "rpc_error",
        ),
    ],
)
def test_rpc_client_decodes_and_classifies_errors_in_memory(
    method: str, raw_reply: bytes, expected_reason: str
) -> None:
    client = probe.UnixSocketRpcClient("/unused.sock", 1.0)
    client._sock = _StubSock()
    client._reader = io.BytesIO(raw_reply)
    try:
        with pytest.raises(probe.ProbeError) as exc_info:
            client.call(method, {})
        assert exc_info.value.status == "incompatible"
        assert exc_info.value.reason == expected_reason
        assert exc_info.value.exit_code == 1
    finally:
        client.close()


def test_reflected_socket_path_redacted_or_rejected_in_hello(tmp_path: Path) -> None:
    home = tmp_path / "home"
    explicit = str(tmp_path / f"sock-{SECRET_SENTINEL}.sock")
    term_sock = str(tmp_path / f"term-{SECRET_SENTINEL}.sock")
    env = {"HOME": str(home), "HC_TERMINAL_SOCKET": term_sock}

    # core.name reflecting resolved socket path is dropped on ready...
    payload, code = probe.run_probe(
        ["--socket", explicit],
        env=env,
        home=home,
        rpc_factory=_make_factory(hello=_default_hello(core_name=f"host:{explicit}")),
    )
    assert code == 0 and payload["status"] == "ready"
    assert payload["core_name"] is None
    _assert_no_leak(payload, explicit, term_sock, SECRET_SENTINEL)

    # ...and on subsequent failures (e.g., missing_methods).
    payload_fail, code_fail = probe.run_probe(
        ["--socket", explicit],
        env=env,
        home=home,
        rpc_factory=_make_factory(
            hello=_default_hello(
                core_name=f"host:{term_sock}", methods=["hello", "server.status"]
            )
        ),
    )
    assert code_fail == 1 and payload_fail["reason"] == "missing_methods"
    assert payload_fail["core_name"] is None
    _assert_no_leak(payload_fail, explicit, term_sock, SECRET_SENTINEL)

    # core.id or version reflecting socket paths fails closed without leaking.
    for bad_hello in (
        _default_hello(core_id=explicit),
        _default_hello(version=f"0.1.23 ({term_sock})"),
    ):
        payload_bad, code_bad = probe.run_probe(
            ["--socket", explicit],
            env=env,
            home=home,
            rpc_factory=_make_factory(hello=bad_hello),
        )
        assert code_bad == 1
        assert payload_bad["status"] == "incompatible"
        assert payload_bad["reason"] == "invalid_hello"
        assert payload_bad["core_id"] is None
        assert payload_bad["version"] is None
        _assert_no_leak(payload_bad, explicit, term_sock, SECRET_SENTINEL)


def test_oversized_expected_pid_returns_invalid_arguments_deterministically(
    tmp_path: Path,
) -> None:
    previous = sys.get_int_max_str_digits()
    try:
        sys.set_int_max_str_digits(640)
        payload, code = probe.run_probe(
            ["--expected-pid", "9" * 641],
            env={"HOME": str(tmp_path)},
            home=tmp_path,
            rpc_factory=lambda *_: pytest.fail("must not connect on invalid pid"),
        )
    finally:
        sys.set_int_max_str_digits(previous)
    assert code == 2
    assert payload["status"] == "invalid_arguments"
    assert payload["reason"] == "invalid_expected_pid"


def test_short_relative_socket_does_not_falsely_reject_handshake(
    tmp_path: Path,
) -> None:
    home = tmp_path / "home"
    explicit = str(tmp_path / "core.sock")

    # Shadowed bare HC_SOCKET="0" must not collide with version "0.1.23".
    payload_shadowed, code_shadowed = probe.run_probe(
        ["--socket", explicit],
        env={"HOME": str(home), "HC_SOCKET": "0"},
        home=home,
        rpc_factory=_make_factory(hello=_default_hello(version="0.1.23")),
    )
    assert code_shadowed == 0
    assert payload_shadowed["status"] == "ready"
    assert payload_shadowed["version"] == "0.1.23"

    # Active bare relative --socket "0" allows normal version/core_id while
    # still redacting exact reflection in core.name.
    payload_rel, code_rel = probe.run_probe(
        ["--socket", "0"],
        env={"HOME": str(home)},
        home=home,
        rpc_factory=_make_factory(
            hello=_default_hello(
                version="0.1.23+0", core_id="core-abc-123", core_name="0"
            )
        ),
    )
    assert code_rel == 0
    assert payload_rel["status"] == "ready"
    assert payload_rel["version"] == "0.1.23+0"
    assert payload_rel["core_id"] == "core-abc-123"
    assert payload_rel["core_name"] is None


def test_bare_relative_socket_filename_redacted_as_token(tmp_path: Path) -> None:
    home = tmp_path / "home"
    bare = "private.sock"

    payload_ok, code_ok = probe.run_probe(
        ["--socket", bare],
        env={"HOME": str(home)},
        home=home,
        rpc_factory=_make_factory(hello=_default_hello(core_name=f"host:{bare}")),
    )
    assert code_ok == 0 and payload_ok["status"] == "ready"
    assert payload_ok["core_name"] is None
    _assert_no_leak(payload_ok, bare)

    payload_miss, code_miss = probe.run_probe(
        ["--socket", bare],
        env={"HOME": str(home)},
        home=home,
        rpc_factory=_make_factory(
            hello=_default_hello(
                core_name=f"host:{bare}", methods=["hello", "server.status"]
            )
        ),
    )
    assert code_miss == 1 and payload_miss["reason"] == "missing_methods"
    assert payload_miss["core_name"] is None
    _assert_no_leak(payload_miss, bare)

    for bad_hello in (
        _default_hello(version=f"0.1.23 ({bare})"),
        _default_hello(core_id=f"id:{bare}"),
    ):
        payload_bad, code_bad = probe.run_probe(
            ["--socket", bare],
            env={"HOME": str(home)},
            home=home,
            rpc_factory=_make_factory(hello=bad_hello),
        )
        assert code_bad == 1
        assert payload_bad["status"] == "incompatible"
        assert payload_bad["reason"] == "invalid_hello"
        _assert_no_leak(payload_bad, bare)
