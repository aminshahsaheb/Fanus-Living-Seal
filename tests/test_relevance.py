"""F-86: retrieved sources went into the prompt whether or not they had anything to do with the question."""
from fastapi.testclient import TestClient

from fanus.api import auth, server
from fanus.api.server import SYSTEM_PROMPT, app
from fanus.memory.recall import relevant_items

# titles as the demo printed them for the search "hash chain tamper evidence" (cut at 70 characters)
TITLES = ["Constructions and bounds for separating hash families",
          "EditGuard: Versatile Image Watermarking for Tamper Localization and Co",
          "Chain-Hash Audit Framework with Trusted Anchoring for Tamper-Evident E"]
ITEMS = [{"source": "arxiv", "title": title, "snippet": "", "url": ""} for title in TITLES]


def test_only_a_source_that_shares_words_with_the_question_is_kept():
    assert [item["title"] for item in relevant_items("hash chain tamper evidence", ITEMS)] == [TITLES[2]]


def test_words_in_the_snippet_count_and_an_empty_question_keeps_nothing():
    item = {"source": "x", "title": "A report", "snippet": "on the Aurora deadline", "url": ""}
    assert relevant_items("Aurora deadline", [item]) == [item]
    assert relevant_items("", ITEMS) == [] and relevant_items(None, ITEMS) == []


def test_a_persian_question_over_english_titles_keeps_nothing():
    """The known cost: word overlap cannot judge relevance across languages, so nothing unjudged is added."""
    assert relevant_items("زنجیره‌ی هش چطور دست‌کاری را نشان می‌دهد؟", ITEMS) == []


def test_chat_gives_the_model_only_the_related_source_and_counts_it(monkeypatch, tmp_path):
    class Capture:
        prompts = []

        def generate(self, system_prompt, user_message):
            self.prompts.append(system_prompt)
            return "ok"

    class Gateway:
        def quick_search(self, query):
            return {"total_results": 3, "sources": ["arxiv"], "items": ITEMS}

    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(auth, "VALID_KEYS", {"k"})
    monkeypatch.setenv("FANUS_MEMORY_PROMPT", "1")
    server.memory.ledger.ledger.clear()
    server.memory.beliefs.beliefs.clear()
    monkeypatch.setattr(server, "llm", Capture())
    monkeypatch.setattr(server, "gateway", Gateway())
    reply = TestClient(app).post("/chat", json={"message": "hash chain tamper evidence"}, headers={"X-API-Key": "k"}).json()
    added = Capture.prompts[-1][len(SYSTEM_PROMPT):]
    assert TITLES[2] in added and TITLES[0] not in added and TITLES[1] not in added
    assert reply["sources_shown"] == 1


def test_question_words_do_not_count_as_the_subject():
    """"What is water?" is about water: requiring the word "what" in a source would drop every source for a simple question."""
    water = {"source": "wikipedia", "title": "Water", "snippet": "Water is an inorganic compound", "url": ""}
    for question in ("What is water?", "How does water boil?", "Can you tell me about water?"):
        assert relevant_items(question, [water]) == [water], question
    assert relevant_items("Why is the sky blue?", [water]) == []
