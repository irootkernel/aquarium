"""Guard reachability, proof satisfaction, and scope cut behavior."""

import sys
from pathlib import Path

import pytest

pytestmark = pytest.mark.legacy_v01_adaptive

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "plugins/aquarium/shared"))

from adaptive_predicates import (
    ABSENT,
    check_domain,
    evaluate_v3,
    rework_trace,
    satisfies_check,
    scoped_endpoint,
)
from test_adaptive_admission_v3_unit import DIGEST


@pytest.mark.parametrize(
    ("kind", "value", "condition", "expected"),
    [
        ("choice", "success", {"equals": "success"}, True),
        ("choice", "success", {"not_equals": "success"}, False),
        ("choice", ABSENT, {"not_equals": "success"}, False),
        ("text", "", {"empty": True}, True),
        ("list", [], {"non_empty": True}, False),
        ("integer", 79, {"at_least": 80}, False),
        ("integer", 80, {"at_least": 80}, True),
        ("integer", 3, {"at_most": 3}, True),
        ("integer", 4, {"at_most": 3}, False),
    ],
)
def test_native_predicate_domains(kind, value, condition, expected):
    assert evaluate_v3({"type": kind}, value, condition) is expected


@pytest.mark.parametrize(
    ("record", "outcome", "reachable"),
    [
        (
            {
                "operation_id": "test",
                "operation_digest": "sha256:" + "0" * 64,
                "outcome": "pass",
            },
            "pass",
            True,
        ),
        (
            {"operation_id": "test", "operation_digest": DIGEST, "outcome": "fail"},
            "fail",
            True,
        ),
        (ABSENT, "pass", False),
    ],
)
def test_optional_native_check_guard_and_proof_are_distinct(record, outcome, reachable):
    spec = {
        "type": "check_result",
        "operation_id": "test",
        "operation_digest": DIGEST,
        "accepted_outcomes": ["pass"],
        "required": False,
    }
    assert (
        evaluate_v3(spec, record, {"field": "outcome", "equals": outcome}) is reachable
    )
    assert satisfies_check(spec, record) is False
    assert ("fail", True) in check_domain(spec)
    assert check_domain({**spec, "required": True}) == [("pass", True)]


@pytest.mark.parametrize(
    "predicate",
    [
        {"at_most": True},
        {"field": "outcome", "equals": "pass"},
        {"equals": 4, "not_equals": 3},
    ],
)
def test_malformed_guard_rejected(predicate):
    with pytest.raises(ValueError):
        evaluate_v3({"type": "integer"}, 4, predicate)


def test_scope_and_trace_cut_preserve_distinct_current_evidence():
    evidence = {"scope": "local", "node": "check", "item": "result"}
    assert scoped_endpoint("base", evidence) != scoped_endpoint("group", evidence)
    assert scoped_endpoint(
        "group", {"scope": "plan", "item": "result"}
    ) != scoped_endpoint("base", {"scope": "execution_result", "item": "result"})
    trace = (
        (("group", "seed"), "advance"),
        (("group", "check"), "advance"),
        (("group", "refine"), "advance"),
    )
    assert rework_trace(trace, ("group", "check")) == trace[:1]
    with pytest.raises(ValueError, match="live attempt"):
        rework_trace(trace, ("base", "check"))
