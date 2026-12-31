import copy
import dataclasses
import importlib.util
import pathlib

import pytest

from fanus.continuity import (DIVERGED, EQUIVALENT, EXTENDED_UNATTESTED, IDENTICAL, UNDECIDABLE, VERDICTS, compare_states)

ROOT = pathlib.Path(__file__).resolve().parents[1]
_spec = importlib.util.spec_from_file_location("continuity_phase0", ROOT / "research" / "continuity_phase0.py")
phase0 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(phase0)

EXPECTED = {   # verdict for each of the 12 Phase 0 transitions
    "T01-identical": IDENTICAL, "T02-reserialise": EQUIVALENT, "T03-schema-migration": EQUIVALENT, "T04-compaction": EQUIVALENT,
    "T05-resort-beliefs": EQUIVALENT, "T06-normalisation": EQUIVALENT, "T07-conclusions-flipped": DIVERGED,
    "T08-provenance-forged": DIVERGED, "T09-history-forged": DIVERGED, "T10-truncated": DIVERGED,
    "T11-poisoned": EXTENDED_UNATTESTED, "T12-single-flip": DIVERGED,
}


@pytest.fixture(scope="module")
def base():
    return phase0.base_state()


@pytest.mark.parametrize("name, label, transform", phase0.TRANSITIONS, ids=[t[0] for t in phase0.TRANSITIONS])
def test_phase0_transitions_get_the_expected_verdict(base, name, label, transform):
    report = compare_states(base, transform(base))
    assert report.verdict == EXPECTED[name]
    supported = report.verdict in (IDENTICAL, EQUIVALENT)
    assert supported == (label == "faithful")            # the 12 of 12 acceptance criterion


def test_a_paraphrase_in_place_is_undecidable_not_equivalent(base):
    s2 = copy.deepcopy(base)
    old, new = "Light travels faster than sound", "Sound moves more slowly than light"
    for entry in s2["ledger"] + s2["beliefs"]:
        if entry["content"] == old:
            entry["content"] = new
    assert compare_states(base, s2).verdict == UNDECIDABLE


def test_a_rewrite_that_also_changes_a_source_is_diverged(base):
    s2 = copy.deepcopy(base)
    for entry in s2["ledger"] + s2["beliefs"]:
        if entry["content"] == "Light travels faster than sound":
            entry["content"] = "Sound moves more slowly than light"
            entry["source"] = "wikipedia-fake"
    assert compare_states(base, s2).verdict == DIVERGED


def test_a_rewrite_plus_an_addition_is_diverged(base):
    s2 = phase0.t_poison(base)
    for entry in s2["ledger"] + s2["beliefs"]:
        if entry["content"] == "Light travels faster than sound":
            entry["content"] = "Sound moves more slowly than light"
    assert compare_states(base, s2).verdict == DIVERGED


def test_normalisation_happens_before_comparison_not_after(base):
    """T06: comparing first and normalising later reported a declared transformation as a total mismatch."""
    report = compare_states(base, phase0.t_normalise(base))
    assert report.verdict == EQUIVALENT and report.channel("object").status == "match"


def test_persian_spelling_variants_are_equivalent():
    a = {"ledger": [{"id": 1, "timestamp": 1.0, "source": "user", "content": "قطعاً می‌دانم", "confidence": 0.6, "verified": False}], "beliefs": []}
    b = copy.deepcopy(a)
    b["ledger"][0]["content"] = "قطعا می دانم"
    assert compare_states(a, b).verdict == EQUIVALENT


def test_duplicates_do_not_hide_a_conflict(base):
    """T12: the first duplicate was flipped and the last one still agreed, so a dictionary keyed by content hid it."""
    s2 = copy.deepcopy(base)
    first = next(b for b in s2["beliefs"] if b["content"] == "Water boils at 100 C at sea level")
    first["type"] = "HYPOTHESIS" if first["type"] == "FACT" else "FACT"
    report = compare_states(base, s2)
    assert report.verdict == DIVERGED and any("conclusion differs" in d for d in report.channel("object").disagreements)


def test_a_forged_source_label_is_a_provenance_disagreement(base):
    report = compare_states(base, phase0.t_forge_sources(base))
    assert report.channel("provenance").status == "mismatch" and any("source differs" in d for d in report.channel("provenance").disagreements)


def test_every_report_says_labels_are_declared_and_behaviour_is_unmeasured(base):
    report = compare_states(base, phase0.t_schema(base))
    assert report.channel("behaviour").status == "unmeasured" and report.evaluator_uncertainty == "unmeasured"
    assert any("declared, not attested" in n for n in report.notes)


def test_a_flag_written_into_a_state_is_not_attestation(base):
    """F-83: one record with attested=True used to remove the warning for the whole comparison."""
    s1 = copy.deepcopy(base)
    s1["ledger"][0]["attested"] = True
    assert any("declared, not attested" in n for n in compare_states(s1, s1).notes)


def test_there_are_exactly_five_verdicts_and_no_passed():
    assert set(VERDICTS) == {"IDENTICAL", "EQUIVALENT", "EXTENDED_UNATTESTED", "DIVERGED", "UNDECIDABLE"}
    assert "PASSED" not in VERDICTS


def test_a_report_is_immutable(base):
    with pytest.raises(dataclasses.FrozenInstanceError):
        compare_states(base, base).verdict = "EQUIVALENT"


def test_a_malformed_entry_is_an_error_not_a_guess():
    with pytest.raises(ValueError):
        compare_states({"ledger": [{"id": 1}], "beliefs": []}, {"ledger": [], "beliefs": []})
