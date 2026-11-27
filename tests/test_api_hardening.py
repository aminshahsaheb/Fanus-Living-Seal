"""A2 (F-63, F-64, F-65 and the duplicate router): secure by default, bounded per-tick state, honest LLM errors."""
import re
import warnings

import pytest
from fastapi.testclient import TestClient

from fanus.api import auth, demo, server
from fanus.api.server import app

PUBLIC = {("get", "/"), ("get", "/status")}          # everything under /demo/ is public as well


def _operations():
    for path, ops in app.openapi()["paths"].items():
        for method in ops:
            if method in {"get", "post", "put", "delete", "patch"}:
                yield method, path


def test_every_endpoint_outside_the_public_list_requires_a_key(monkeypatch):
    """F-63: thirteen GET endpoints answered without a key. New endpoints must be protected by default."""
    monkeypatch.setattr(auth, "VALID_KEYS", {"test-key"})
    client = TestClient(app)
    open_endpoints = []
    for method, path in _operations():
        if (method, path) in PUBLIC or path.startswith("/demo/"):
            continue
        url = re.sub(r"\{[^}]+\}", "x", path)
        kwargs = {} if method == "get" else {"json": {}}
        status = getattr(client, method)(url, **kwargs).status_code
        if status != 401:
            open_endpoints.append((method, path, status))
    assert not open_endpoints, f"readable without a key: {open_endpoints}"


def test_the_public_list_names_endpoints_that_exist():
    assert PUBLIC <= set(_operations())


def test_no_route_is_registered_twice():
    from fastapi.openapi.utils import get_openapi
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        get_openapi(title="t", version="1", routes=app.routes)
    assert not [w for w in caught if "Duplicate" in str(w.message)]


def test_per_tick_containers_are_bounded():
    """F-64: four containers grew by one entry per runtime tick, and every /chat request triggers a tick.
    (A full 1,000-tick run takes over a minute, so the bound is checked directly, plus a few real ticks.)"""
    from collections import deque

    from fanus.runtime.loop import FanusLoop
    loop = FanusLoop()
    for container in (loop.self_model.observation_history, loop.execution.applied, loop.observer.logs, loop.safety_bus.events):
        assert isinstance(container, deque) and container.maxlen == 500
    for _ in range(5):
        loop._tick()
    assert loop.observer.export()["total_ticks"] == 5       # the counter, not the bounded list, counts ticks


class _FakeGateway:
    def quick_search(self, query):
        return {"total_results": 0}


class _FailingLLM:
    def __init__(self, *args, **kwargs):
        pass

    def generate(self, system_prompt, user_message):
        raise RuntimeError("secret-internal-detail")


class _WorkingLLM(_FailingLLM):
    def generate(self, system_prompt, user_message):
        return "یک پاسخ عادی و بدون ادعای قطعی."


@pytest.fixture
def chat_env(monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(auth, "VALID_KEYS", {"test-key"})
    monkeypatch.setattr(server, "gateway", _FakeGateway())
    return TestClient(app), {"X-API-Key": "test-key"}


def test_an_llm_error_is_not_stored_as_a_claim_and_its_text_is_not_returned(chat_env, monkeypatch):
    """F-65: the exception text became the reply, was stored with confidence 0.9 and went through the guards."""
    client, headers = chat_env
    monkeypatch.setattr(server, "llm", _FailingLLM())
    before = server.memory.ledger.size()
    reply = client.post("/chat", json={"message": "سلام"}, headers=headers).json()
    assert reply["llm_error"] is True and "secret-internal-detail" not in str(reply)
    assert server.memory.ledger.size() - before == 1          # only the user's message, not the error text


def test_a_working_llm_still_stores_both_sides(chat_env, monkeypatch):
    client, headers = chat_env
    monkeypatch.setattr(server, "llm", _WorkingLLM())
    before = server.memory.ledger.size()
    reply = client.post("/chat", json={"message": "سلام"}, headers=headers).json()
    assert not reply.get("llm_error") and server.memory.ledger.size() - before == 2


def test_the_demo_chat_hides_exception_text_and_keeps_its_schema(monkeypatch):
    """demo.py imports the adapter and the gateway inside the handler, so the modules that define them are patched."""
    import fanus.adapters.groq_adapter as groq_module
    import fanus.adapters.knowledge_gateway as gateway_module
    monkeypatch.setattr(groq_module, "GroqAdapter", _FailingLLM)
    monkeypatch.setattr(gateway_module, "KnowledgeGateway", _FakeGateway)
    reply = TestClient(app).post("/demo/chat", json={"message": "سلام"}).json()
    assert reply["llm_error"] is True and "secret-internal-detail" not in str(reply)
    for key in ("response", "negar", "hayrat_score", "fi_score", "sources", "rate_limited"):
        assert key in reply
