from fastapi.testclient import TestClient

from fanus.api.server import app


def test_status_reports_only_non_secret_configuration_flags(monkeypatch):
    monkeypatch.setenv("FANUS_MEMORY_PROMPT", "1")
    monkeypatch.setenv("GROQ_API_KEY", "gsk_test_secret_value")
    monkeypatch.setenv("FANUS_API_KEY", "fanus_test_secret_value")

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
    monkeypatch.delenv("FANUS_API_KEY", raising=False)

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
