from fastapi.testclient import TestClient

from fanus.api import auth
from fanus.api.server import app


def test_status_reports_only_non_secret_configuration_flags(monkeypatch):
    monkeypatch.setenv("FANUS_MEMORY_PROMPT", "1")
    monkeypatch.setenv("GROQ_API_KEY", "gsk_test_secret_value")
    monkeypatch.setattr(auth, "VALID_KEYS", {"fanus_test_secret_value"})

    response = TestClient(app).get("/status")

    assert response.status_code == 200
    configuration = response.json()["configuration"]
    assert configuration == {
        "memory_prompt_enabled": True,
        "groq_api_key_configured": True,
        "fanus_api_key_configured": True,
    }
    assert all(type(value) is bool for value in configuration.values())
    assert "gsk_test_secret_value" not in response.text
    assert "fanus_test_secret_value" not in response.text


def test_status_configuration_flags_are_read_at_request_time(monkeypatch):
    monkeypatch.delenv("FANUS_MEMORY_PROMPT", raising=False)
    monkeypatch.delenv("GROQ_API_KEY", raising=False)
    monkeypatch.setattr(auth, "VALID_KEYS", set())

    client = TestClient(app)
    first = client.get("/status")
    assert first.status_code == 200
    assert first.json()["configuration"] == {
        "memory_prompt_enabled": False,
        "groq_api_key_configured": False,
        "fanus_api_key_configured": False,
    }

    monkeypatch.setenv("FANUS_MEMORY_PROMPT", "1")
    monkeypatch.setenv("GROQ_API_KEY", "configured-but-not-disclosed")
    second = client.get("/status")
    assert second.json()["configuration"] == {
        "memory_prompt_enabled": True,
        "groq_api_key_configured": True,
        "fanus_api_key_configured": False,
    }
    assert "configured-but-not-disclosed" not in second.text


def test_status_reports_the_keys_the_auth_layer_holds_not_one_variable(monkeypatch):
    """F-79: auth also accepts FANUS_API_KEY_2. Hermetic on purpose: a .env file can set FANUS_API_KEY on a developer's machine."""
    monkeypatch.delenv("FANUS_API_KEY", raising=False)
    monkeypatch.setattr(auth, "VALID_KEYS", {"secondary-only-key"})
    response = TestClient(app).get("/status")
    assert response.json()["configuration"]["fanus_api_key_configured"] is True
    assert "secondary-only-key" not in response.text


def test_status_does_not_claim_a_key_the_auth_layer_does_not_hold(monkeypatch):
    monkeypatch.setenv("FANUS_API_KEY", "set-after-start")
    monkeypatch.setattr(auth, "VALID_KEYS", set())
    assert TestClient(app).get("/status").json()["configuration"]["fanus_api_key_configured"] is False
