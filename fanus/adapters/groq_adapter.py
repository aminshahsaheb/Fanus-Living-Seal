import os
from groq import Groq

LLM_UNAVAILABLE_MESSAGE = "پاسخ‌دهی مدل زبانی در حال حاضر ممکن نیست؛ کمی بعد دوباره تلاش کنید."
from dotenv import load_dotenv

load_dotenv()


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