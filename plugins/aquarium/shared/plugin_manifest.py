"""Thin re-export wrapper for Aquarium's multi-host plugin manifest resolver."""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

_TARGET = (
    Path(__file__).resolve().parents[1] / "tools/aquarium-status/plugin_manifest.py"
)
_MODULE_NAME = "_aquarium_tools_plugin_manifest"


def _load_target():
    for candidate_name in ("plugin_manifest", _MODULE_NAME):
        existing = sys.modules.get(candidate_name)
        existing_file = getattr(existing, "__file__", None)
        if (
            existing is not None
            and existing_file is not None
            and Path(existing_file).resolve() == _TARGET
        ):
            return existing
    spec = importlib.util.spec_from_file_location(_MODULE_NAME, _TARGET)
    if spec is None or spec.loader is None:
        raise ImportError(f"cannot load plugin_manifest implementation: {_TARGET}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[_MODULE_NAME] = module
    previous_bytecode = sys.dont_write_bytecode
    sys.dont_write_bytecode = True
    try:
        spec.loader.exec_module(module)
    finally:
        sys.dont_write_bytecode = previous_bytecode
    return module


_impl = _load_target()

HOST_MANIFEST_PATHS = _impl.HOST_MANIFEST_PATHS
MAX_MANIFEST_BYTES = _impl.MAX_MANIFEST_BYTES
ManifestError = _impl.ManifestError
ResolvedPluginManifests = _impl.ResolvedPluginManifests
resolve_plugin_manifests = _impl.resolve_plugin_manifests
resolve_committed_manifests = _impl.resolve_committed_manifests
main = _impl.main

__all__ = [
    "HOST_MANIFEST_PATHS",
    "MAX_MANIFEST_BYTES",
    "ManifestError",
    "ResolvedPluginManifests",
    "main",
    "resolve_committed_manifests",
    "resolve_plugin_manifests",
]

if __name__ == "__main__":
    raise SystemExit(main())
