"""F-87: the public demo API turned a malformed body into a server error and never forgot an address."""
import pytest
from fastapi.testclient import TestClient

from fanus.api import demo
from fanus.api.server import app


@pytest.fixture
def client(monkeypatch):
    monkeypatch.setattr(demo, "rate_store", type(demo.rate_store)(list))
    return TestClient(app, raise_server_exceptions=False)


@pytest.mark.parametrize("path", ["/demo/verify", "/demo/verify/deep"])
@pytest.mark.parametrize("body", [b"{not json", b"[1, 2]", b'{"response": 5}', b'{"response": "' + b"x" * 9000 + b'"}'],
                         ids=["not-json", "a-list", "not-text", "too-long"])
def test_a_bad_body_is_refused_not_a_server_error(client, path, body):
    assert client.post(path, content=body, headers={"Content-Type": "application/json"}).status_code == 422


def test_a_post_without_a_json_content_type_still_works(client):
    reply = client.post("/demo/verify", content=b'{"response": "2 + 2 = 4", "context": null}', headers={"Content-Type": "text/plain"})
    assert reply.status_code == 200 and reply.json()["claim_support"] == "supported"


def test_an_overlong_chat_message_is_refused(client):
    assert client.post("/demo/chat", json={"message": "x" * 4001}).status_code == 422


def test_addresses_with_nothing_left_in_the_window_are_forgotten(monkeypatch):
    store = type(demo.rate_store)(list)
    monkeypatch.setattr(demo, "rate_store", store)
    monkeypatch.setattr(demo, "MAX_TRACKED", 5)
    for number in range(20):
        store[f"10.0.0.{number}"] = [0.0]
    assert demo.check_rate_limit("203.0.113.1") is True and list(store) == ["203.0.113.1"]
