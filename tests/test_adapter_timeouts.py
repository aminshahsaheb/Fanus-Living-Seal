"""F-73: no adapter may make an HTTP request without a timeout."""
import pathlib
import re

import requests

from fanus.adapters import _http

ADAPTERS = pathlib.Path(__file__).resolve().parents[1] / "fanus" / "adapters"


def test_the_helper_adds_a_timeout_and_lets_a_caller_override_it(monkeypatch):
    seen = {}
    monkeypatch.setattr(requests, "get", lambda url, **kwargs: seen.update(kwargs) or "ok")
    assert _http.get("https://example.org", params={"q": 1}) == "ok"
    assert seen["timeout"] == _http.HTTP_TIMEOUT and seen["params"] == {"q": 1}
    _http.get("https://example.org", timeout=3)
    assert seen["timeout"] == 3


def test_no_adapter_calls_requests_get_directly():
    offenders = [path.name for path in ADAPTERS.glob("*.py") if path.name != "_http.py" and re.search(r"\brequests\.get\(", path.read_text(encoding="utf-8"))]
    assert not offenders, f"these adapters bypass the timeout helper: {offenders}"
