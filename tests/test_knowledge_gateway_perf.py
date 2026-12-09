"""F-39 and F-73: the gateway queries its six sources in parallel and honours a deadline.

The sources are replaced by fakes: a unit test must not depend on arXiv, PubMed or GitHub being up, fast and reachable.
A single optional smoke test against the live services runs only with FANUS_NETWORK_TESTS=1.
"""
import os
import time

import pytest

from fanus.adapters.knowledge_gateway import KnowledgeGateway

NAMES = ("arxiv", "crossref", "pubmed", "wikipedia", "github", "hn")


class _Fake:
    def __init__(self, delay=0.0, items=None, fail=False):
        self.delay, self.items, self.fail = delay, items if items is not None else [{"title": "t"}], fail

    def _run(self):
        time.sleep(self.delay)
        if self.fail:
            raise RuntimeError("source is down")
        return list(self.items)

    def search(self, query, limit=3):
        return self._run()

    search_repos = search


class _FakeWikipedia(_Fake):
    def search(self, query):
        time.sleep(self.delay)
        return {"title": "t"}


def gateway(delays=None, failing=()):
    gw = KnowledgeGateway()
    delays = delays or {}
    for name in NAMES:
        fake = _FakeWikipedia(delays.get(name, 0.0)) if name == "wikipedia" else _Fake(delays.get(name, 0.0), fail=name in failing)
        setattr(gw, name, fake)
    return gw


def test_search_all_returns_all_six_sources():
    """F-39 regression: parallelization must not drop any source."""
    results = gateway().search_all("q")
    assert set(results) == set(NAMES)
    assert all(results[name] for name in NAMES)


def test_search_all_runs_concurrently_not_sequentially():
    """Six sources of 0.3 s each take about 0.3 s together, not 1.8 s."""
    start = time.time()
    gateway({name: 0.3 for name in NAMES}).search_all("q")
    assert time.time() - start < 0.9


def test_a_slow_source_cannot_hold_the_request_past_the_deadline():
    """F-73: a source that hung used to hold the whole request however short the per-result timeout was."""
    gw = gateway({"hn": 2.0})
    start = time.time()
    results = gw.search_all("q", deadline=0.4)
    assert time.time() - start < 1.2
    assert results["hn"] == [] and results["arxiv"] and results["github"]      # the default for the slow one, real answers for the rest


def test_a_failing_source_gives_its_default_and_does_not_break_the_others():
    results = gateway(failing=("pubmed",)).search_all("q")
    assert results["pubmed"] == [] and results["arxiv"] and results["hn"]


def test_the_default_deadline_is_the_documented_eight_seconds():
    assert KnowledgeGateway.DEADLINE_SECONDS == 8


def test_quick_search_summarises_the_fake_sources():
    result = gateway().quick_search("q")
    assert result["total_results"] == 6 and set(result["sources"]) == set(NAMES)


@pytest.mark.skipif(os.environ.get("FANUS_NETWORK_TESTS") != "1", reason="live services: set FANUS_NETWORK_TESTS=1 to run")
def test_live_smoke_quick_search_has_the_expected_shape():
    result = KnowledgeGateway().quick_search("water")
    assert "total_results" in result and "sources" in result
