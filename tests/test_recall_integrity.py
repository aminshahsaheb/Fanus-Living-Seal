"""F-80: B1 built the prompt from beliefs, which no hash covers, and ignored the ledger's integrity result."""
import json

import pytest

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
def test_a_belief_that_no_longer_matches_the_ledger_is_not_recalled(after_editing_the_file, field, value):
    assert after_editing_the_file(lambda state: state["beliefs"][0].__setitem__(field, value)) == []


def test_a_belief_added_to_the_file_is_not_recalled(after_editing_the_file):
    assert after_editing_the_file(lambda state: state["beliefs"].append(dict(state["beliefs"][0], content=FORGED))) == [TRUE]


def test_nothing_is_recalled_when_the_ledger_is_not_trusted(after_editing_the_file):
    assert after_editing_the_file(lambda state: state["ledger"][0].__setitem__("content", FORGED)) == []


def test_a_note_forged_in_both_places_is_stopped_by_the_integrity_result(after_editing_the_file):
    """Ledger and belief agree with each other, so only the hash chain can tell."""
    def forge_both(state):
        state["ledger"][0]["content"] = state["beliefs"][0]["content"] = FORGED

    assert after_editing_the_file(forge_both) == []
