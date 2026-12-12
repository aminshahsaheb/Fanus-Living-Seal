import os
import re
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


class GroqAdapter:

    def __init__(self, api_key=None):
        key = api_key or os.environ.get("GROQ_API_KEY", "")
        self.client = Groq(api_key=key, timeout=20.0, max_retries=1)
        self.model = "groq/compound"

    def generate(self, system_prompt, user_message):
        response = self.client.chat.completions.create(
            model=self.model,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_message}
            ]
        )
        return response.choices[0].message.content