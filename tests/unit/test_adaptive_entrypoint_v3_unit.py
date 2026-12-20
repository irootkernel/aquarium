"""The successor selection stays explicit and independent of host discovery."""

import sys
from pathlib import Path

import pytest

pytestmark = pytest.mark.legacy_v01_adaptive

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "plugins/aquarium/shared"))

from adaptive_entrypoint import EntryPointError, branch, generation_for
from adaptive_preparation import discover_pairs
from test_adaptive_admission_v3_unit import ROOT


@pytest.mark.parametrize(
    ("selected", "declared", "expected"), [(3, None, 3), (3, 3, 3)]
)
def test_generation_requires_exact_authoring_choice(selected, declared, expected):
    assert ROOT.is_dir()
    assert generation_for(selected, declared) == expected


@pytest.mark.parametrize(
    ("selected", "declared"), [(2, 3), (3, 2), (1, None), (3, "3")]
)
def test_generation_mismatch_refused(selected, declared):
    with pytest.raises(EntryPointError):
        generation_for(selected, declared)


def test_v3_discovery_and_early_opt_out(tmp_path):
    assert branch(tmp_path, "new-project")["reason"] == "non-git-new-project"
    assert branch(tmp_path, "epic-squad", opt_out=True)["reason"] == "explicit-opt-out"
    entries, failures = discover_pairs(
        tmp_path,
        {
            "family": "task",
            "entrypoint": "task-handler",
            "discovery_roots": ["definitions"],
        },
    )
    assert not failures
    assert {row["base"]["id"] for row in entries} == {
        "aquarium-task-v3",
        "aquarium-task-goal-control-v3",
    }
    assert len({row["group"]["id"] for row in entries}) == 1


@pytest.mark.parametrize(
    ("entrypoint", "extra_flags"),
    [
        ("new-feature", ["--podway-opt-out"]),
        ("new-project", []),
    ],
)
def test_cli_opt_out_and_non_git_new_project_skip_workspace_discovery(
    monkeypatch, tmp_path, capsys, entrypoint, extra_flags
):
    import json

    import adaptive_entrypoint
    import manage_adaptive_procedure
    import prepare_adaptive_procedure

    target_dir = tmp_path / "standalone-dir"
    target_dir.mkdir()
    # Even a symlink workspace selector must not fail or read .podway/config.yaml when branch skips Podway.
    link_target = tmp_path / "symlink-workspace"
    link_target.symlink_to(target_dir)
    assignment_file = tmp_path / "assignment.json"
    assignment_file.write_text(
        json.dumps(
            {
                "target": {
                    "procedure_plan": {
                        "entrypoint": entrypoint,
                        "mode": "plan-only",
                    }
                }
            }
        )
    )

    monkeypatch.setattr(
        adaptive_entrypoint,
        "detect_workspace_kind",
        lambda *_a, **_kw: (_ for _ in ()).throw(
            AssertionError("detect_workspace_kind must not run on excluded paths")
        ),
    )

    monkeypatch.setattr(
        sys,
        "argv",
        [
            "manage_adaptive_procedure.py",
            "inspect",
            "--workspace",
            str(link_target),
            "--entrypoint",
            entrypoint,
            "--generation",
            "3",
            *extra_flags,
        ],
    )
    assert manage_adaptive_procedure.main() == 0
    managed = json.loads(capsys.readouterr().out)
    assert managed["status"] == "podway-inapplicable"

    monkeypatch.setattr(
        sys,
        "argv",
        [
            "prepare_adaptive_procedure.py",
            "--workspace",
            str(link_target),
            "--assignment",
            str(assignment_file),
            "--generation",
            "3",
            *extra_flags,
        ],
    )
    assert prepare_adaptive_procedure.main() == 0
    prepared = json.loads(capsys.readouterr().out)
    assert prepared["status"] == "podway-inapplicable"
