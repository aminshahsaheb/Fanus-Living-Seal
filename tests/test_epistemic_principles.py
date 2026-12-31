"""Principles from the continuity research note (docs/CONTINUITY_CLAIM.md), checked against the real pipeline."""
import json

import pytest
from fastapi.testclient import TestClient

from fanus.api import auth
from fanus.api.server import app
from fanus.memory.pipeline import MemoryPipeline


@pytest.mark.parametrize("source", ["user", "fanus", "groq", "blog"])
def test_own_output_and_unsupported_assertions_are_never_facts(source):
    """No component certifies itself: the system's own output and a user's bare assertion stay hypotheses, even at full confidence."""
    assert MemoryPipeline(persist=False).process("Drug X cures every disease", source, 1.0)["belief_type"] != "FACT"


def test_repetition_is_not_evidence():
    p = MemoryPipeline(persist=False)
    seen = {p.process("This supplement cures all diseases", "blog", 0.3)["belief_type"] for _ in range(30)}
    assert seen == {"HYPOTHESIS"}


@pytest.mark.parametrize("source", ["Nature", "pubmed", "arxiv", "wikipedia", "crossref"])
def test_no_source_name_the_caller_sends_makes_a_fact(source):
    """F-85: source and confidence are the caller's words. Until a source is attested, nothing sent in is a FACT."""
    assert MemoryPipeline(persist=False).process("Water boils at 100 C at sea level", source, 1.0)["belief_type"] == "HYPOTHESIS"


def test_the_api_cannot_be_talked_into_a_fact(monkeypatch):
    monkeypatch.setattr(auth, "VALID_KEYS", {"k"})
    reply = TestClient(app).post("/memory/store", json={"content": "Water is dry", "source": "Nature", "confidence": 1.0},
                                 headers={"X-API-Key": "k"})
    assert reply.status_code == 200 and "FACT" not in reply.text


def test_a_fact_stored_by_an_older_version_is_not_kept_as_a_fact(monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path)
    MemoryPipeline().process("Water boils at 100 C", "pubmed", 1.0)
    with open("fanus_state.json", encoding="utf-8") as handle:
        state = json.load(handle)
    state["beliefs"][0]["type"] = "FACT"
    with open("fanus_state.json", "w", encoding="utf-8") as handle:
        json.dump(state, handle)
    assert MemoryPipeline().beliefs.beliefs[0]["type"] == "HYPOTHESIS"
