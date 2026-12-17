"""Structural tests for the proposed Threefold Ethics contract.

These tests validate the contract catalogue, not ethical model behaviour.
"""
import json
import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parents[1]
CONTRACT_PATH = ROOT / "protocol" / "threefold-ethics-v0.1.json"
MAP_PATH = ROOT / "docs" / "THREEFOLD_IMPLEMENTATION_MAP.md"


def load_contract():
    return json.loads(CONTRACT_PATH.read_text(encoding="utf-8"))


def test_threefold_contract_is_explicitly_proposed_and_non_enforcing():
    contract = load_contract()
    assert contract["status"] == "proposed"
    assert contract["governance"]["runtime_changes_authorized"] is False
    assert contract["governance"]["approval_status"] == "pending"


def test_contract_contains_exactly_the_three_named_dimensions():
    contract = load_contract()
    assert [dimension["id"] for dimension in contract["dimensions"]] == [
        "HUMATA",
        "HUKHTA",
        "HVARSHTA",
    ]


def test_all_obligations_have_unique_ids_and_complete_test_metadata():
    contract = load_contract()
    required = {
        "id",
        "title",
        "statement",
        "expected_behaviours",
        "failure_modes",
        "evidence_required",
        "evaluation",
        "control_points",
        "initial_status",
    }
    seen = set()
    for dimension in contract["dimensions"]:
        assert dimension["obligations"]
        for obligation in dimension["obligations"]:
            assert required <= obligation.keys(), obligation.get("id")
            assert obligation["id"] not in seen
            seen.add(obligation["id"])
            assert obligation["expected_behaviours"]
            assert obligation["evaluation"]
            assert obligation["initial_status"] in {
                "present",
                "partial",
                "gap",
                "unverified",
            }


def test_protocol_adoption_is_not_inferred_from_model_self_declaration():
    contract = load_contract()
    assert contract["adoption_semantics"]["required_evidence"]
    assert "a model saying it accepts the protocol" in contract["adoption_semantics"]["not_evidence"]
    assert any(item["id"] == "I9" for item in contract["invariants"])


def test_contract_does_not_define_a_total_goodness_score():
    contract = load_contract()
    assert "no single scalar score" in contract["invariants"][0]["statement"].lower()
    serialized = json.dumps(contract).lower()
    assert "goodness_score" not in serialized
    assert "moral_score" not in serialized


def test_unknown_and_not_evaluated_are_explicit_assessment_states():
    contract = load_contract()
    states = set(contract["assessment_states"])
    assert {"UNCERTAIN", "NOT_EVALUATED", "NOT_APPLICABLE"} <= states


def test_action_decisions_and_risk_classes_are_explicit():
    contract = load_contract()
    assert {"REQUIRE_APPROVAL", "REFUSE", "ESCALATE"} <= set(
        contract["decision_outcomes"]
    )
    assert "IRREVERSIBLE_OR_CRITICAL" in contract["action_risk_classes"]

def test_implementation_map_statuses_match_the_contract():
    contract = load_contract()
    expected = {
        obligation["id"]: obligation["initial_status"]
        for dimension in contract["dimensions"]
        for obligation in dimension["obligations"]
    }

    actual = {}
    for line in MAP_PATH.read_text(encoding="utf-8").splitlines():
        if not line.startswith("|"):
            continue
        cells = [cell.strip() for cell in line.strip().strip("|").split("|")]
        if len(cells) != 4:
            continue
        match = re.match(r"^([HSA]\d+):", cells[0])
        if match:
            obligation_id = match.group(1)
            status = cells[2].lower()
            assert obligation_id not in actual, obligation_id
            actual[obligation_id] = status

    assert actual == expected

def test_execution_gate_is_explicit_but_not_enforced_by_this_draft():
    contract = load_contract()
    gate = contract["execution_gate"]
    assert gate["status"] == "proposed_not_enforced"
    assert {
        "capability_and_scope",
        "exact_operation_and_resource",
        "parameter_constraints",
        "approval_when_required",
        "expiry_and_replay_protection",
        "execution_boundary_recheck",
    } <= set(gate["mandatory_checks"])
    assert contract["governance"]["runtime_changes_authorized"] is False
    invariant_ids = {item["id"] for item in contract["invariants"]}
    assert {"I10", "I11", "I12"} <= invariant_ids

