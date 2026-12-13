"""The model is configurable (GROQ_MODEL) and the LLM's health is visible: a key or a model that stops working must show in /status."""
import types

import pytest
from fastapi.testclient import TestClient

from fanus.api import auth
from fanus.api.server import app

SECRET_TEXT = "401 invalid api key gsk_abcdefghijklmnopqrstuvwxyz0123456789 for model groq/compound"


@pytest.fixture(autouse=True)
def fresh(monkeypatch):
    from fanus.adapters.groq_adapter import GroqAdapter
    monkeypatch.setattr(GroqAdapter, "health", {"last_ok": None, "last_error": None, "last_error_at": None})
    monkeypatch.delenv("GROQ_MODEL", raising=False)


def adapter_that(behaviour):
    from fanus.adapters.groq_adapter import GroqAdapter
    adapter = GroqAdapter("placeholder")
    adapter.client = types.SimpleNamespace(chat=types.SimpleNamespace(completions=types.SimpleNamespace(create=behaviour)))
    return adapter


def answer(text):
    return lambda **kwargs: types.SimpleNamespace(choices=[types.SimpleNamespace(message=types.SimpleNamespace(content=text))])


def explode(error):
    def raiser(**kwargs):
        raise error
    return raiser


def test_the_model_comes_from_GROQ_MODEL_and_falls_back_to_the_default(monkeypatch):
    from fanus.adapters.groq_adapter import DEFAULT_MODEL, GroqAdapter, configured_model
    assert configured_model() == DEFAULT_MODEL
    monkeypatch.setenv("GROQ_MODEL", "  some/model-1  ")
    assert configured_model() == "some/model-1" and GroqAdapter("p").model == "some/model-1"
    monkeypatch.setenv("GROQ_MODEL", "   ")
    assert configured_model() == DEFAULT_MODEL


def test_the_state_is_unknown_until_the_first_call_then_ok_then_failing_then_ok_again():
    from fanus.adapters.groq_adapter import llm_state
    assert llm_state()["state"] == "unknown"
    assert adapter_that(answer("ok")).generate("s", "u") == "ok" and llm_state()["state"] == "ok"
    with pytest.raises(RuntimeError):
        adapter_that(explode(RuntimeError(SECRET_TEXT))).generate("s", "u")
    failing = llm_state()
    assert failing["state"] == "failing" and failing["last_error"] == "RuntimeError"
    adapter_that(answer("ok again")).generate("s", "u")
    assert llm_state()["state"] == "ok" and llm_state()["last_error"] is None


def test_status_shows_the_llm_state_publicly_and_never_the_error_text():
    from fanus.adapters.groq_adapter import llm_state
    before = TestClient(app).get("/status").json()
    assert before["llm"]["state"] == "unknown" and "model" in before["llm"]
    with pytest.raises(RuntimeError):
        adapter_that(explode(RuntimeError(SECRET_TEXT))).generate("s", "u")
    after = TestClient(app).get("/status")
    assert after.status_code == 200
    body = after.json()
    assert body["llm"]["state"] == "failing" and body["llm"]["last_error"] == "RuntimeError"
    assert "gsk_" not in after.text and "invalid api key" not in after.text.lower()


@pytest.mark.parametrize("works, expected_ok, expected_error", [(True, True, None), (False, False, "NotFoundError")])
def test_llm_check_makes_one_real_call_and_reports_only_the_error_class(monkeypatch, works, expected_ok, expected_error):
    import fanus.api.llm as llm_api

    class NotFoundError(Exception):
        pass

    class _Fake:
        model = "some/model"

        def generate(self, system_prompt, user_message):
            if not works:
                raise NotFoundError(SECRET_TEXT)
            return "ok"

    monkeypatch.setattr(llm_api, "GroqAdapter", _Fake)
    monkeypatch.setattr(auth, "VALID_KEYS", {"k"})
    reply = TestClient(app).post("/llm/check", headers={"X-API-Key": "k"})
    assert reply.status_code == 200
    body = reply.json()
    assert body["ok"] is expected_ok and body["error"] == expected_error and "gsk_" not in reply.text and "invalid api key" not in reply.text.lower()


def test_llm_check_needs_the_api_key(monkeypatch):
    monkeypatch.setattr(auth, "VALID_KEYS", {"k"})
    assert TestClient(app).post("/llm/check").status_code == 401


def test_the_cli_says_which_model_it_will_use(monkeypatch, tmp_path, capsys):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("GROQ_API_KEY", "placeholder")
    monkeypatch.setenv("GROQ_MODEL", "my/chosen-model")
    from fanus.main import FanusSystem
    system = FanusSystem()
    monkeypatch.setattr("builtins.input", lambda prompt="": "exit")
    system.run_interactive()
    assert "[setup] model: my/chosen-model" in capsys.readouterr().err


def test_the_model_listing_script_prints_the_ids_sorted():
    import importlib.util
    import pathlib
    path = pathlib.Path(__file__).resolve().parents[1] / "scripts" / "groq_models.py"
    spec = importlib.util.spec_from_file_location("groq_models", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    client = types.SimpleNamespace(models=types.SimpleNamespace(list=lambda: types.SimpleNamespace(data=[types.SimpleNamespace(id="b/model"), types.SimpleNamespace(id="a/model")])))
    printed = []
    assert module.main(client=client, out=printed.append) == ["a/model", "b/model"] and printed == ["a/model", "b/model"]


def test_the_server_can_list_the_models_its_key_can_use(monkeypatch):
    import fanus.api.llm as llm_api
    monkeypatch.setattr(auth, "VALID_KEYS", {"k"})
    monkeypatch.setattr(llm_api, "list_models", lambda: ["b/model", "a/model"])
    body = TestClient(app).get("/llm/models", headers={"X-API-Key": "k"}).json()
    assert body == {"ok": True, "models": ["b/model", "a/model"], "error": None}


def test_listing_models_reports_only_the_error_class(monkeypatch):
    import fanus.api.llm as llm_api

    class PermissionDeniedError(Exception):
        pass

    def refuse():
        raise PermissionDeniedError(SECRET_TEXT)

    monkeypatch.setattr(auth, "VALID_KEYS", {"k"})
    monkeypatch.setattr(llm_api, "list_models", refuse)
    reply = TestClient(app).get("/llm/models", headers={"X-API-Key": "k"})
    assert reply.json() == {"ok": False, "models": [], "error": "PermissionDeniedError"} and "gsk_" not in reply.text


def test_models_listing_needs_the_api_key(monkeypatch):
    monkeypatch.setattr(auth, "VALID_KEYS", {"k"})
    assert TestClient(app).get("/llm/models").status_code == 401


def test_llm_check_can_try_a_named_model_without_a_redeploy(monkeypatch):
    import fanus.api.llm as llm_api
    tried = []

    class _Fake:
        model = "default/model"

        def generate(self, system_prompt, user_message):
            tried.append(self.model)
            return "ok"

    monkeypatch.setattr(llm_api, "GroqAdapter", _Fake)
    monkeypatch.setattr(auth, "VALID_KEYS", {"k"})
    body = TestClient(app).post("/llm/check", params={"model": "meta/some-model-1"}, headers={"X-API-Key": "k"}).json()
    assert tried == ["meta/some-model-1"] and body["model"] == "meta/some-model-1" and body["ok"] is True


@pytest.mark.parametrize("bad", ["a b", "x;rm -rf", "../../etc", "a" * 101, "model\nname"])
def test_llm_check_refuses_a_model_id_that_does_not_look_like_one(monkeypatch, bad):
    import fanus.api.llm as llm_api
    monkeypatch.setattr(llm_api, "GroqAdapter", lambda: pytest.fail("the model must not be called"))
    monkeypatch.setattr(auth, "VALID_KEYS", {"k"})
    assert TestClient(app).post("/llm/check", params={"model": bad}, headers={"X-API-Key": "k"}).status_code == 422


@pytest.mark.parametrize("good", ["groq/compound", "llama-3.3-70b-versatile", "openai/gpt-oss-120b", "meta-llama/llama-4-scout-17b-16e-instruct", "qwen/qwen3-32b", "model:v1.5"])
def test_llm_check_accepts_the_shapes_real_model_ids_have(monkeypatch, good):
    import fanus.api.llm as llm_api

    class _Fake:
        model = "default/model"

        def generate(self, system_prompt, user_message):
            return "ok"

    monkeypatch.setattr(llm_api, "GroqAdapter", _Fake)
    monkeypatch.setattr(auth, "VALID_KEYS", {"k"})
    assert TestClient(app).post("/llm/check", params={"model": good}, headers={"X-API-Key": "k"}).status_code == 200


def test_trying_another_model_does_not_change_the_reported_health():
    """/llm/check?model=<id> exists to try candidates; a failing candidate must not make /status say the chat model is failing."""
    from fanus.adapters.groq_adapter import llm_state
    candidate = adapter_that(explode(RuntimeError("candidate is gone")))
    candidate.model = "some/other-model"
    with pytest.raises(RuntimeError):
        candidate.generate("s", "u")
    assert llm_state()["state"] == "unknown"
    working = adapter_that(answer("ok"))
    working.model = "some/other-model"
    working.generate("s", "u")
    assert llm_state()["state"] == "unknown"
    with pytest.raises(RuntimeError):
        adapter_that(explode(RuntimeError("the configured model is gone"))).generate("s", "u")
    assert llm_state()["state"] == "failing"
