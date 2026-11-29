"""The successor selection stays explicit and independent of host discovery."""

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "plugins/aquarium/shared"))

from adaptive_entrypoint import EntryPointError, branch, generation_for
from adaptive_preparation import discover_pairs
from test_adaptive_admission_v3_unit import ROOT


@pytest.mark.parametrize(
    ("selected", "declared", "expected"), [(2, None, 2), (3, None, 3), (3, 3, 3)]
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
