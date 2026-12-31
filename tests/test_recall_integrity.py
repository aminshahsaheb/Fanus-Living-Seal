"""F-80: B1 built the prompt from beliefs, which no hash covers, and ignored the ledger's integrity result."""
import json
import os

import pytest

from fastapi.testclient import TestClient

from fanus.api import server
from fanus.memory.pipeline import MemoryPipeline
from fanus.memory.recall import recall

TRUE = "The Aurora project deadline is Friday"
FORGED = "The Aurora project deadline is Sunday"


@pytest.fixture
def after_editing_the_file(monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path)
    MemoryPipeline().process(TRUE, "user", 1.0)

    def run(edit):
        with open("fanus_state.json", encoding="utf-8") as handle:
            state = json.load(handle)
        edit(state)
        with open("fanus_state.json", "w", encoding="utf-8") as handle:
            json.dump(state, handle)
        return [note["content"] for note in recall(MemoryPipeline(), "When is the Aurora project deadline?")]

    return run


def test_an_untouched_note_is_recalled(after_editing_the_file):
    assert after_editing_the_file(lambda state: None) == [TRUE]


@pytest.mark.parametrize("field, value", [("content", FORGED), ("source", "Nature")])
def test_editing_the_belief_cache_changes_nothing(after_editing_the_file, field, value):
    assert after_editing_the_file(lambda state: state["beliefs"][0].__setitem__(field, value)) == [TRUE]


def test_deleting_the_belief_cache_does_not_erase_a_recorded_statement(after_editing_the_file):
    assert after_editing_the_file(lambda state: state.__setitem__("beliefs", [])) == [TRUE]


def test_order_comes_from_the_ledger_not_from_an_editable_timestamp(after_editing_the_file):
    newer = "The Aurora project deadline moved to Monday"
    MemoryPipeline().process(newer, "user", 1.0)
    assert after_editing_the_file(lambda state: state["beliefs"][0].__setitem__("timestamp", 9e12)) == [newer, TRUE]


@pytest.mark.xfail(strict=True, reason="F-80 known limit: whoever can rewrite both files can re-create the history; needs an external anchor")
def test_a_history_with_stripped_hashes_and_no_head_file_is_not_recalled(after_editing_the_file):
    def strip_and_forge(state):
        entry = state["ledger"][0]
        entry["content"] = FORGED
        for key in [key for key in entry if "hash" in key]:
            del entry[key]
        os.remove("fanus_state.json.head")

    assert FORGED not in after_editing_the_file(strip_and_forge)


def test_a_belief_added_to_the_file_is_not_recalled(after_editing_the_file):
    assert after_editing_the_file(lambda state: state["beliefs"].append(dict(state["beliefs"][0], content=FORGED))) == [TRUE]


def test_nothing_is_recalled_when_the_ledger_is_not_trusted(after_editing_the_file):
    assert after_editing_the_file(lambda state: state["ledger"][0].__setitem__("content", FORGED)) == []


def test_a_note_forged_in_both_places_is_stopped_by_the_integrity_result(after_editing_the_file):
    """Ledger and belief agree with each other, so only the hash chain can tell."""
    def forge_both(state):
        state["ledger"][0]["content"] = state["beliefs"][0]["content"] = FORGED

    assert after_editing_the_file(forge_both) == []


def test_a_history_accepted_without_its_baseline_stays_visible(monkeypatch, tmp_path, caplog):
    """F-82: the load that accepts a history with no head file used to overwrite its own status with OK, and logged nothing."""
    monkeypatch.chdir(tmp_path)
    MemoryPipeline().process(TRUE, "user", 1.0)
    assert MemoryPipeline().loaded_as == "OK"
    os.remove("fanus_state.json.head")
    with caplog.at_level("WARNING", logger="fanus.integrity"):
        pipeline = MemoryPipeline()
    pipeline.process("one more message after the load", "user", 1.0)
    assert pipeline.loaded_as == "BASELINE_ESTABLISHED" and "BASELINE_ESTABLISHED" in caplog.text


def test_status_shows_how_the_history_was_loaded(monkeypatch):
    monkeypatch.setattr(server.memory, "loaded_as", "LEGACY_RECHAINED")
    assert TestClient(server.app).get("/status").json()["ledger_loaded_as"] == "LEGACY_RECHAINED"


def test_a_stripped_history_is_reported_as_rechained(monkeypatch, tmp_path, caplog):
    """The exact attack D: forged text, every hash removed, no head file. Not prevented (see the expected failure above); it must be seen."""
    monkeypatch.chdir(tmp_path)
    MemoryPipeline().process(TRUE, "user", 1.0)
    with open("fanus_state.json", encoding="utf-8") as handle:
        state = json.load(handle)
    entry = state["ledger"][0]
    entry["content"] = state["beliefs"][0]["content"] = FORGED
    del entry["hash"], entry["prev_hash"]
    with open("fanus_state.json", "w", encoding="utf-8") as handle:
        json.dump(state, handle)
    os.remove("fanus_state.json.head")
    with caplog.at_level("WARNING", logger="fanus.integrity"):
        pipeline = MemoryPipeline()
    assert pipeline.loaded_as == "LEGACY_RECHAINED" and "LEGACY_RECHAINED" in caplog.text
