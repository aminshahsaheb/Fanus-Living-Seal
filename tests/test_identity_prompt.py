"""F-76: the prompt says to answer in Persian only, and a model asked to do that transliterated the creator's Latin name into a misspelling."""
from fanus.api import server
from fanus.core.identity import FanusIdentity


def test_the_prompt_keeps_the_creators_name_in_latin_letters():
    prompt = FanusIdentity().system_prompt()
    assert "built by Amin Shahsaheb" in prompt
    assert "exactly as Amin Shahsaheb, in Latin letters" in prompt and "never transliterate" in prompt


def test_the_other_language_rules_are_unchanged():
    prompt = FanusIdentity().system_prompt()
    assert "Always respond in Persian only" in prompt and "Never use Arabic" in prompt


def test_the_server_builds_its_prompt_from_the_identity():
    assert server.SYSTEM_PROMPT == FanusIdentity().system_prompt() and "never transliterate" in server.SYSTEM_PROMPT
