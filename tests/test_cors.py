"""A3 (F-68): the browser origins come from the environment, and the API accepts only the headers and methods it uses."""
from fastapi.testclient import TestClient

from fanus.api.server import app, cors_origins

PREFLIGHT = {"Origin": "https://site.example", "Access-Control-Request-Method": "POST"}


def test_the_default_origin_list_is_unchanged_and_the_environment_can_restrict_it(monkeypatch):
    monkeypatch.delenv("FANUS_CORS_ORIGINS", raising=False)
    assert cors_origins() == ["*"]
    monkeypatch.setenv("FANUS_CORS_ORIGINS", "https://a.example, https://b.example ,")
    assert cors_origins() == ["https://a.example", "https://b.example"]
    monkeypatch.setenv("FANUS_CORS_ORIGINS", " , ")
    assert cors_origins() == ["*"]


def test_a_preflight_for_the_headers_the_api_uses_succeeds():
    reply = TestClient(app).options("/status", headers={**PREFLIGHT, "Access-Control-Request-Headers": "x-api-key, content-type"})
    assert reply.status_code == 200 and "x-api-key" in reply.headers["access-control-allow-headers"].lower()


def test_a_preflight_for_other_headers_or_methods_is_refused():
    client = TestClient(app)
    assert client.options("/status", headers={**PREFLIGHT, "Access-Control-Request-Headers": "authorization"}).status_code == 400
    assert client.options("/status", headers={**PREFLIGHT, "Access-Control-Request-Method": "DELETE"}).status_code == 400
