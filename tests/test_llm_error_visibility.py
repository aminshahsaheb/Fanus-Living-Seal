"""An LLM failure stays out of the reply (F-65) but must not vanish: the operator needs the reason, without any secret in it."""
import logging

import pytest
from fastapi.testclient import TestClient

from fanus.api import auth, server
from fanus.api.server import app

SECRET = "gsk_abcdefghijklmnopqrstuvwxyz0123456789"
REASON = "model groq/compound not found"


class _FakeGateway:
    def quick_search(self, query):
        return {"total_results": 0}


class _FailingLLM:
    def __init__(self, *args, **kwargs):
        pass

    def generate(self, system_prompt, user_message):
        raise RuntimeError(f"401 invalid api key {SECRET}; {REASON}")


def test_describe_error_names_the_class_and_removes_anything_secret_looking():
    from fanus.adapters.groq_adapter import describe_error
    text = describe_error(RuntimeError(f"bad key {SECRET}\nand more"))
    assert text.startswith("RuntimeError: bad key") and SECRET not in text and "[redacted]" in text and "\n" not in text


def test_describe_error_is_bounded():
    from fanus.adapters.groq_adapter import describe_error
    assert len(describe_error(ValueError("word " * 2000))) <= 300


def test_chat_logs_the_reason_for_the_operator_and_never_the_secret(monkeypatch, tmp_path, caplog):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(auth, "VALID_KEYS", {"k"})
    monkeypatch.setattr(server, "gateway", _FakeGateway())
    monkeypatch.setattr(server, "llm", _FailingLLM())
    with caplog.at_level(logging.WARNING, logger="fanus.llm"):
        reply = TestClient(app).post("/chat", json={"message": "hello"}, headers={"X-API-Key": "k"}).json()
    logged = " ".join(record.getMessage() for record in caplog.records)
    assert "RuntimeError" in logged and REASON in logged and SECRET not in logged
    assert reply["llm_error"] is True and REASON not in str(reply)          # the client still gets nothing


def test_demo_chat_logs_the_reason_too(monkeypatch, caplog):
    import fanus.adapters.groq_adapter as groq_module
    import fanus.adapters.knowledge_gateway as gateway_module
    monkeypatch.setattr(groq_module, "GroqAdapter", _FailingLLM)
    monkeypatch.setattr(gateway_module, "KnowledgeGateway", _FakeGateway)
    with caplog.at_level(logging.WARNING, logger="fanus.llm"):
        reply = TestClient(app).post("/demo/chat", json={"message": "hello"}).json()
    logged = " ".join(record.getMessage() for record in caplog.records)
    assert REASON in logged and SECRET not in logged and REASON not in str(reply)


def test_the_cli_prints_the_reason_to_stderr(monkeypatch, tmp_path, capsys):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("GROQ_API_KEY", "placeholder")
    from fanus.adapters.groq_adapter import LLM_UNAVAILABLE_MESSAGE
    from fanus.main import FanusSystem
    system = FanusSystem()
    system.llm, system.gateway = _FailingLLM(), _FakeGateway()
    response = system.run_once("hello")[0]
    captured = capsys.readouterr()
    assert response == LLM_UNAVAILABLE_MESSAGE
    assert "[model error]" in captured.err and "RuntimeError" in captured.err and REASON in captured.err and SECRET not in captured.err


@pytest.mark.parametrize("key, warns", [("", True), ("placeholder", False)])
def test_the_cli_says_at_start_when_the_key_is_missing(monkeypatch, tmp_path, capsys, key, warns):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("GROQ_API_KEY", key)
    from fanus.main import FanusSystem
    system = FanusSystem()
    monkeypatch.setattr("builtins.input", lambda prompt="": "exit")
    system.run_interactive()
    assert ("GROQ_API_KEY is not set" in capsys.readouterr().err) is warns


def test_a_short_prefixed_key_is_redacted_by_its_prefix():
    from fanus.adapters.groq_adapter import describe_error
    assert "sk-abcdefgh12" not in describe_error(RuntimeError("rejected key sk-abcdefgh12 for this model"))


def test_a_long_token_without_any_prefix_is_redacted_by_its_length():
    from fanus.adapters.groq_adapter import describe_error
    token = "Zx9QabcdefghijklmnopqrstuvwxyzABCD0123"
    text = describe_error(RuntimeError(f"bearer {token} rejected"))
    assert token not in text and "[redacted]" in text and text.endswith("rejected")
