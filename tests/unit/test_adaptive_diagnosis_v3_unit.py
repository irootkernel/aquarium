"""War Room routing uses recorded cause evidence."""

import sys
from pathlib import Path

import pytest

pytestmark = pytest.mark.legacy_v01_adaptive

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "plugins/aquarium/shared"))

from adaptive_bundles import BundleError
from adaptive_diagnosis import scoped_cause_route


@pytest.mark.parametrize(
    "direction,scope,refs,route",
    [
        ("continue", "in-scope", [], "reinvestigate"),
        ("continue", "in-scope", ["original"], "diagnosis-only"),
        ("escalate", "out-of-scope", [], "escalate"),
    ],
)
def test_required_recorded_list_selects_cause_route(direction, scope, refs, route):
    assert (
        scoped_cause_route(
            direction, scope, refs, originals={ref: {"id": ref} for ref in refs}
        )
        == route
    )


def test_nonempty_cause_refs_need_exact_original():
    with pytest.raises(BundleError, match="original verified research"):
        scoped_cause_route(
            "continue",
            "in-scope",
            ["original"],
            originals={"original": {"id": "other"}},
        )


def test_escalation_requires_recorded_empty_or_nonempty_list():
    with pytest.raises(BundleError, match="unrecorded"):
        scoped_cause_route("escalate", "out-of-scope", None)
    with pytest.raises(BundleError):
        scoped_cause_route("escalate", "out-of-scope", [""])
