"""Physical AF_UNIX and isolated CLI integration tests for probe_herdr_core.py.

Keeps payload and continuity-guard branch matrices in
tests/unit/test_probe_herdr_core_unit.py (AQTEST-004, AQTEST-005, AQTEST-010).
"""

from __future__ import annotations

import importlib.util
import json
import shutil
import socket
import subprocess
import sys
import threading
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "plugins/aquarium/shared/probe_herdr_core.py"
sys.path.insert(0, str(ROOT / "tests/support"))

from repo_config import allocate_short_socket_dir


def _load_probe_module():
    spec = importlib.util.spec_from_file_location("probe_herdr_core_int_mod", SCRIPT)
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


def _default_handler(method: str, _params: dict[str, Any]) -> dict[str, Any]:
    if method == "hello":
        return {
            "generation": 1,
            "version": "0.1.23",
            "core": {"id": "int-core-001", "name": "int-host"},
            "framed": False,
            "methods": list(probe.DEFAULT_REQUIRED_METHODS),
            "features": ["status"],
        }
    if method == "server.status":
        return {
            "core": {"id": "int-core-001", "name": "int-host"},
            "pid": 13579,
            "live": 2,
            "finished": 0,
            "uptime_ms": 5000,
            "version": "0.1.23",
            "holders": [],
        }
    raise ValueError(f"unexpected method: {method}")


class _FakeUnixDaemon:
    """Minimal threaded AF_UNIX newline-delimited JSON-RPC 2.0 server."""

    def __init__(self, sock_path: Path, mode: str = "ready") -> None:
        self.sock_path = sock_path
        self.mode = mode
        self._stop = threading.Event()
        self._sock = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        self._sock.bind(str(sock_path))
        self._sock.listen(4)
        self._sock.settimeout(0.1)
        self._thread = threading.Thread(target=self._serve, daemon=True)

    def start(self) -> None:
        self._thread.start()

    def _serve(self) -> None:
        while not self._stop.is_set():
            try:
                conn, _ = self._sock.accept()
            except TimeoutError:
                continue
            except OSError:
                break
            with conn:
                if self.mode == "stall":
                    self._stop.wait(timeout=2.0)
                    continue
                if self.mode == "malformed":
                    try:
                        reader = conn.makefile("rb")
                        reader.readline()
                        conn.sendall(b"NOT_JSON\n")
                        reader.close()
                    except OSError:
                        pass
                    continue
                try:
                    reader = conn.makefile("rb")
                    while not self._stop.is_set():
                        line = reader.readline()
                        if not line:
                            break
                        req = json.loads(line.decode("utf-8"))
                        result = _default_handler(req["method"], req.get("params", {}))
                        reply = (
                            json.dumps(
                                {
                                    "jsonrpc": "2.0",
                                    "id": req["id"],
                                    "result": result,
                                }
                            )
                            + "\n"
                        )
                        conn.sendall(reply.encode("utf-8"))
                    reader.close()
                except OSError:
                    pass

    def close(self) -> None:
        self._stop.set()
        try:
            self._sock.close()
        except OSError:
            pass
        self._thread.join(timeout=2.0)


def test_live_unix_socket_ready_and_malformed_wire_failure() -> None:
    with allocate_short_socket_dir() as sock_dir:
        sock_path = Path(sock_dir) / "s.sock"
        daemon = _FakeUnixDaemon(sock_path, mode="ready")
        daemon.start()
        try:
            payload, code = probe.run_probe(
                ["--socket", str(sock_path)],
                env={"HC_TERMINAL_SOCKET": str(sock_path)},
            )
            assert code == 0
            assert payload["status"] == "ready"
            assert payload["core_id"] == "int-core-001"
            assert payload["pid"] == 13579
            assert payload["caller_context"]["hc_terminal_socket_matches_resolved"]
            assert str(sock_path) not in json.dumps(payload)
        finally:
            daemon.close()

    with allocate_short_socket_dir() as sock_dir:
        sock_path = Path(sock_dir) / "s.sock"
        daemon = _FakeUnixDaemon(sock_path, mode="malformed")
        daemon.start()
        try:
            payload, code = probe.run_probe(["--socket", str(sock_path)], env={})
            assert code == 1
            assert payload["status"] == "incompatible"
            assert payload["reason"] == "malformed_response"
        finally:
            daemon.close()


def test_physical_socket_error_boundaries() -> None:
    with allocate_short_socket_dir() as sock_dir:
        base = Path(sock_dir)

        # Missing socket
        missing = base / "m.sock"
        payload, code = probe.run_probe(["--socket", str(missing)], env={})
        assert code == 1
        assert payload["status"] == "unavailable"
        assert payload["reason"] == "socket_missing"
        assert str(missing) not in json.dumps(payload)

        # Regular file instead of Unix socket
        regular = base / "f.sock"
        regular.write_text("not a socket", encoding="utf-8")
        payload, code = probe.run_probe(["--socket", str(regular)], env={})
        assert code == 1
        assert payload["status"] == "unavailable"
        assert payload["reason"] == "invalid_socket"

        # Stale bound socket with no listener (connection refused)
        stale = base / "c.sock"
        sock = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        sock.bind(str(stale))
        sock.close()
        payload, code = probe.run_probe(["--socket", str(stale)], env={})
        assert code == 1
        assert payload["status"] == "unavailable"
        assert payload["reason"] == "connection_refused"

        # Accepting daemon that never replies -> timeout
        stalled = base / "s.sock"
        daemon = _FakeUnixDaemon(stalled, mode="stall")
        daemon.start()
        try:
            payload, code = probe.run_probe(
                ["--socket", str(stalled), "--timeout", "0.15"],
                env={},
            )
            assert code == 1
            assert payload["status"] == "unavailable"
            assert payload["reason"] == "timeout"
        finally:
            daemon.close()


def test_isolated_cli_subprocess_exit_codes_and_zero_bytecode(tmp_path: Path) -> None:
    isolated_dir = tmp_path / "isolated"
    isolated_dir.mkdir()
    copied_script = isolated_dir / "probe_herdr_core.py"
    shutil.copyfile(SCRIPT, copied_script)

    with allocate_short_socket_dir() as sock_dir:
        sock_path = Path(sock_dir) / "s.sock"
        daemon = _FakeUnixDaemon(sock_path, mode="ready")
        daemon.start()
        try:
            # Exit 0 ready
            res_ok = subprocess.run(
                [
                    sys.executable,
                    "-I",
                    "-S",
                    "-B",
                    str(copied_script),
                    "--socket",
                    str(sock_path),
                ],
                cwd=tmp_path,
                env={"PATH": "/usr/bin:/bin", "HC_TERMINAL_SOCKET": str(sock_path)},
                capture_output=True,
                text=True,
                timeout=10,
                check=False,
            )
            assert res_ok.returncode == 0, res_ok.stderr
            assert res_ok.stderr == ""
            data_ok = json.loads(res_ok.stdout)
            assert data_ok["schema"] == "aquarium.herdr-core-probe/v1"
            assert data_ok["status"] == "ready"
            assert str(sock_path) not in res_ok.stdout

            # Exit 1 mismatch
            res_mismatch = subprocess.run(
                [
                    sys.executable,
                    "-I",
                    "-S",
                    "-B",
                    str(copied_script),
                    "--socket",
                    str(sock_path),
                    "--expected-core-id",
                    "wrong-core",
                ],
                cwd=tmp_path,
                env={"PATH": "/usr/bin:/bin"},
                capture_output=True,
                text=True,
                timeout=10,
                check=False,
            )
            assert res_mismatch.returncode == 1
            assert json.loads(res_mismatch.stdout)["reason"] == "endpoint_drift"
            assert str(sock_path) not in res_mismatch.stdout

            # Exit 2 invalid arguments
            res_bad = subprocess.run(
                [
                    sys.executable,
                    "-I",
                    "-S",
                    "-B",
                    str(copied_script),
                    "--timeout",
                    "0",
                ],
                cwd=tmp_path,
                env={"PATH": "/usr/bin:/bin"},
                capture_output=True,
                text=True,
                timeout=10,
                check=False,
            )
            assert res_bad.returncode == 2
            assert json.loads(res_bad.stdout)["status"] == "invalid_arguments"
            assert res_bad.stderr == ""
        finally:
            daemon.close()

    assert list(isolated_dir.rglob("*.pyc")) == []
    assert not (isolated_dir / "__pycache__").exists()
