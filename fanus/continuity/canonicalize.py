"""The declared transformations, as small pure functions. Both states go through the same canonicalisation."""
import hashlib
import json
import re
from collections import defaultdict

from fanus.cognitive.fa_text import normalize_fa


def normalise_text(text) -> str:
    return re.sub(r"\s+", " ", normalize_fa(str(text)).lower().strip())


def round_timestamp(value) -> float:
    return round(float(value), 3)


def raw_hash(state: dict) -> str:
    return hashlib.sha256(json.dumps(state, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")).hexdigest()


def check_entries(state: dict):
    for key in ("ledger", "beliefs"):
        for entry in state.get(key) or []:
            if not isinstance(entry, dict) or "content" not in entry:
                raise ValueError(f"every {key} entry needs a 'content' field")


def ledger_order(ledger) -> list:
    """Contents in order of first occurrence, ordered by (rounded timestamp, id). Order is provenance, so it is kept."""
    seen, order = set(), []
    for entry in sorted(ledger or [], key=lambda e: (round_timestamp(e.get("timestamp", 0)), e.get("id", 0))):
        content = normalise_text(entry["content"])
        if content not in seen:
            seen.add(content)
            order.append(content)
    return order


def profile(state: dict) -> dict:
    """What is compared: contents, who they came from, the stored conclusions, and the order of the ledger."""
    check_entries(state)
    ledger, beliefs = state.get("ledger") or [], state.get("beliefs") or []
    sources = defaultdict(set)
    types, confidences = defaultdict(set), defaultdict(set)
    for entry in ledger:
        sources[normalise_text(entry["content"])].add(str(entry.get("source", "")))
    for belief in beliefs:                       # conflicts between duplicates are kept as sets, never silently resolved
        content = normalise_text(belief["content"])
        sources[content].add(str(belief.get("source", "")))
        types[content].add(str(belief.get("type")))
        confidences[content].add(round(float(belief.get("confidence", 0)), 2))
    order = ledger_order(ledger)
    return {
        "order": order,
        "contents": set(order) | set(types),
        "sources": {c: frozenset(s) for c, s in sources.items()},
        "conclusions": {c: (tuple(sorted(types[c])), tuple(sorted(confidences[c]))) for c in types},
        "attested": any(e.get("attested") is True for e in list(ledger) + list(beliefs)),
    }
