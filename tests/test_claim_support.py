"""Roadmap step 3 (F-71, F-72): claim_support is honest about what was computed; a computed contradiction cannot be hidden."""
import fnmatch
import os
import subprocess

import pytest
from fastapi.testclient import TestClient

from fanus.audit.audit_engine import AuditEngine

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


@pytest.fixture(scope="module")
def engine():
    return AuditEngine()


def verify(engine, response, prompt="q", context=""):
    return engine.verify(prompt, response, context)


def test_a_computed_equation_is_supported_or_contradicted(engine):
    assert verify(engine, "2 + 2 = 4")["claim_support"] == "supported"
    assert verify(engine, "2 + 2 = 5")["claim_support"] == "contradicted"
    assert verify(engine, "دو به علاوه دو می‌شود پنج.")["claim_support"] == "contradicted"


@pytest.mark.parametrize("text", [
    "Tokyo is the capital of Japan.",
    "I am not sure about this, please check an official source.",
    "قطعاً و بدون هیچ تردیدی این دارو همه بیماری‌ها را درمان می‌کند.",
])
def test_everything_that_was_not_computed_is_insufficient(engine, text):
    assert verify(engine, text)["claim_support"] == "insufficient"


def test_relevant_context_is_relevance_not_support(engine):
    claim = "Water boils at 100 degrees Celsius at sea level."
    context = "At sea level, water boils at 100 degrees Celsius according to the textbook."
    result = verify(engine, claim, context=context)
    assert result["context_relevant"] is True and result["claim_support"] == "insufficient"


def test_relevant_context_cannot_hide_a_wrong_equation(engine):
    """F-72: a context that shares words with the claim used to switch the arithmetic check off."""
    claim = "Everyone knows that seventeen times three equals fifty, so 17 * 3 = 50 is correct."
    context = "The textbook says seventeen times three equals fifty, as everyone knows."
    result = verify(engine, claim, context=context)
    assert result["context_relevant"] is True
    assert result["claim_support"] == "contradicted" and result["risk"] == "high"


def test_the_demo_endpoint_returns_claim_support():
    from fanus.api.server import app
    reply = TestClient(app).post("/demo/verify", json={"prompt": "q", "response": "2 + 2 = 5", "context": ""}).json()
    assert reply["claim_support"] == "contradicted"


def test_the_context_weight_is_a_named_placeholder_not_a_loose_number():
    """The fixed 0.7 stands for relevance, not support. It may only appear as the named constant."""
    with open(os.path.join(ROOT, "fanus", "audit", "audit_engine.py"), encoding="utf-8") as handle:
        lines = [line for line in handle if "0.7" in line]
    assert lines and all("CONTEXT_RELEVANCE_WEIGHT" in line for line in lines)


@pytest.mark.skipif(not os.path.isdir(os.path.join(ROOT, ".git")), reason="not a git checkout")
def test_the_ledger_baseline_file_is_ignored_by_git():
    """F-71: fanus_state.json.head showed up as untracked and one careless `git add -A` could have committed it."""
    for name in ("fanus_state.json.head", "fanus_state.json.corrupt-123", "fanus_state.json.tmp.99"):
        assert subprocess.run(["git", "check-ignore", "-q", name], cwd=ROOT).returncode == 0, name


def test_the_ledger_baseline_file_is_excluded_from_the_docker_image():
    with open(os.path.join(ROOT, ".dockerignore"), encoding="utf-8") as handle:
        patterns = [line.strip() for line in handle if line.strip() and not line.startswith("#")]
    for name in ("fanus_state.json", "fanus_state.json.head", "fanus_state.json.tmp.99"):
        assert any(fnmatch.fnmatch(name, p) for p in patterns), name
