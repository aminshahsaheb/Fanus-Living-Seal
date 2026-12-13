import os
import re
import time

from groq import Groq

LLM_UNAVAILABLE_MESSAGE = "پاسخ‌دهی مدل زبانی در حال حاضر ممکن نیست؛ کمی بعد دوباره تلاش کنید."
from dotenv import load_dotenv

load_dotenv()


def describe_error(error) -> str:
    """An LLM error as one short line for an operator's log or console: the class and the message, with anything that looks like
    a secret removed. It is never sent to a client (F-65)."""
    text = " ".join(f"{type(error).__name__}: {error}".split())
    text = re.sub(r"\b(?:gsk|sk|xai|ghp|pypi)[-_][A-Za-z0-9_-]{8,}", "[redacted]", text)
    return re.sub(r"[A-Za-z0-9_-]{32,}", "[redacted]", text)[:300]


DEFAULT_MODEL = "groq/compound"      # not every account can use it: set GROQ_MODEL (scripts/groq_models.py lists the ones a key can)


def configured_model() -> str:
    return os.environ.get("GROQ_MODEL", "").strip() or DEFAULT_MODEL


def list_models(client=None):
    """The model ids the current key can use, sorted. The caller decides what to do with an error (it carries no secret of its own)."""
    client = client or Groq(api_key=os.environ.get("GROQ_API_KEY", ""), timeout=20.0)
    return sorted(model.id for model in client.models.list().data)


class GroqAdapter:
    # Shared by every adapter in the process (/demo/chat builds a new one per request). Only a timestamp and an error CLASS are kept,
    # never the message, because the state is shown by the public /status.
    health = {"last_ok": None, "last_error": None, "last_error_at": None}

    def __init__(self, api_key=None):
        key = api_key or os.environ.get("GROQ_API_KEY", "")
        self.client = Groq(api_key=key, timeout=20.0, max_retries=1)
        self.model = configured_model()

    def generate(self, system_prompt, user_message):
        try:
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_message}
                ]
            )
            text = response.choices[0].message.content
        except Exception as error:
            if self.model == configured_model():          # health describes the model /chat really uses, not a candidate being tried
                GroqAdapter.health.update(last_error=type(error).__name__, last_error_at=time.time())
            raise
        if self.model == configured_model():
            GroqAdapter.health["last_ok"] = time.time()
        return text


def llm_state() -> dict:
    """ok, failing (with the error class) or unknown (no call since the process started): what /status shows."""
    health = GroqAdapter.health
    ok, failed = health["last_ok"], health["last_error_at"]
    state = "unknown" if ok is None and failed is None else ("failing" if failed is not None and (ok is None or failed > ok) else "ok")
    return {"state": state, "model": configured_model(), "last_error": health["last_error"] if state == "failing" else None, "last_ok": ok}