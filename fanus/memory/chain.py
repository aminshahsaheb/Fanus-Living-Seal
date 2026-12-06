"""A hash chain for the ledger (box 2 of docs/ROADMAP.md).

Each entry stores prev_hash and hash = sha256(prev_hash + canonical(entry)). That detects changed text, reordered
entries and deletion at the start or in the middle. It cannot see entries cut off the END: for that the head hash is
also written to a baseline file next to the state file, and a later state has to contain it.

Limits, on purpose: whoever can rewrite both the state file and the baseline file can forge a history, so a real
guarantee needs the head hash registered somewhere else. The `verified` flag is mutable by design and is not covered.
"""
import hashlib
import json
import os
import time

GENESIS = "0" * 64
HASHED_FIELDS = ("id", "timestamp", "source", "content", "confidence")


def entry_hash(prev_hash: str, entry: dict) -> str:
    body = {key: entry.get(key) for key in HASHED_FIELDS}
    payload = prev_hash + "\n" + json.dumps(body, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def seal(entry: dict, prev_hash: str) -> dict:
    entry["prev_hash"] = prev_hash
    entry["hash"] = entry_hash(prev_hash, entry)
    return entry


def rechain(entries: list) -> None:
    prev = GENESIS
    for entry in entries:
        seal(entry, prev)
        prev = entry["hash"]


def head_of(entries: list) -> str:
    return entries[-1].get("hash", GENESIS) if entries else GENESIS


def verify_chain(entries: list) -> dict:
    """Recompute the chain. status: EMPTY, LEGACY (no hashes at all), OK, or BROKEN with the index and the reason."""
    if not entries:
        return {"status": "EMPTY", "length": 0, "head_hash": GENESIS, "broken_at": None, "reason": None}
    if all("hash" not in e and "prev_hash" not in e for e in entries):
        return {"status": "LEGACY", "length": len(entries), "head_hash": GENESIS, "broken_at": None, "reason": "entries carry no hashes"}
    prev = GENESIS
    for index, entry in enumerate(entries):
        if "hash" not in entry or "prev_hash" not in entry:
            return {"status": "BROKEN", "length": len(entries), "head_hash": None, "broken_at": index, "reason": "entry without hash"}
        if entry["prev_hash"] != prev:
            return {"status": "BROKEN", "length": len(entries), "head_hash": None, "broken_at": index,
                    "reason": "link broken: an entry before this one was changed, moved or removed"}
        if entry_hash(prev, entry) != entry["hash"]:
            return {"status": "BROKEN", "length": len(entries), "head_hash": None, "broken_at": index, "reason": "entry content was changed"}
        prev = entry["hash"]
    return {"status": "OK", "length": len(entries), "head_hash": prev, "broken_at": None, "reason": None}


def relation(entries: list, baseline_head: str, baseline_length=None) -> str:
    """SAME, EXTENDED (the baseline is an earlier point of this chain) or DIVERGED (history was cut or rewritten)."""
    hashes = [e.get("hash") for e in entries]
    head = hashes[-1] if hashes else GENESIS
    if head == baseline_head:
        return "SAME"
    if baseline_head in hashes and (baseline_length is None or hashes.index(baseline_head) + 1 == baseline_length):
        return "EXTENDED"
    return "DIVERGED"


def head_path(state_path: str) -> str:
    return f"{state_path}.head"


def read_head(path: str):
    """None if there is no baseline, {"unreadable": True} if the file is damaged, else the stored baseline."""
    if not os.path.exists(path):
        return None
    try:
        with open(path, encoding="utf-8") as handle:
            data = json.load(handle)
        if not (isinstance(data, dict) and isinstance(data.get("head_hash"), str) and isinstance(data.get("length"), int)):
            raise ValueError("unexpected baseline shape")
        return data
    except (OSError, ValueError):
        return {"unreadable": True}


def write_head(path: str, head_hash: str, length: int) -> None:
    tmp = f"{path}.tmp.{os.getpid()}"
    try:
        with open(tmp, "w", encoding="utf-8") as handle:
            json.dump({"head_hash": head_hash, "length": length, "updated": time.time()}, handle)
        os.replace(tmp, path)
    finally:
        if os.path.exists(tmp):
            os.remove(tmp)


def assess(entries: list, path: str) -> dict:
    """What a pipeline should believe about its ledger when it loads: chain check plus comparison with the stored baseline.

    `trusted` is False for BROKEN, DIVERGED and BASELINE_UNREADABLE; the baseline is then not moved, so tampering never
    becomes the new normal by itself.
    """
    chain = verify_chain(entries)
    baseline = read_head(path)
    out = {"status": None, "trusted": False, "length": chain["length"], "head_hash": chain["head_hash"],
           "broken_at": chain["broken_at"], "reason": chain["reason"], "baseline": "none"}
    if baseline is not None and baseline.get("unreadable"):
        out.update(status="BASELINE_UNREADABLE", baseline="unreadable", reason="the baseline file is damaged")
    elif chain["status"] == "BROKEN":
        out.update(status="BROKEN")
    elif chain["status"] == "LEGACY":
        if baseline is None:
            rechain(entries)
            out.update(status="LEGACY_RECHAINED", trusted=True, head_hash=head_of(entries),
                       reason="entries had no hashes; tamper evidence starts now, not before")
        else:
            out.update(status="DIVERGED", baseline="diverged", reason="a baseline exists but the entries carry no hashes")
    elif chain["status"] == "EMPTY":
        if baseline is None or baseline["head_hash"] == GENESIS:
            out.update(status="EMPTY", trusted=True)
        else:
            out.update(status="DIVERGED", baseline="diverged", reason="the ledger is empty but a baseline records entries")
    elif baseline is None:
        out.update(status="BASELINE_ESTABLISHED", trusted=True)
    else:
        rel = relation(entries, baseline["head_hash"], baseline.get("length"))
        if rel == "DIVERGED":
            out.update(status="DIVERGED", baseline="diverged", reason="the stored baseline is not part of this chain: entries were cut off or rewritten")
        else:
            out.update(status="OK", trusted=True, baseline=rel.lower())
    return out
