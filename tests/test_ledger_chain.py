"""Box 2: the ledger is a hash chain with a stored head-hash baseline (F-70)."""
import json
import os

import pytest
from fastapi.testclient import TestClient

from fanus.core.identity import FanusIdentity
from fanus.memory import chain
from fanus.memory.ledger import MemoryLedger
from fanus.memory.pipeline import MemoryPipeline

STATE, HEAD = "fanus_state.json", "fanus_state.json.head"


@pytest.fixture(autouse=True)
def workdir(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)


def make(n=4):
    pipeline = MemoryPipeline()
    for i in range(n):
        pipeline.process(f"claim number {i} about the weekly meeting", "user", 1.0)
    return pipeline


def load_state():
    with open(STATE, encoding="utf-8") as handle:
        return json.load(handle)


def save_state(state):
    with open(STATE, "w", encoding="utf-8") as handle:
        json.dump(state, handle, ensure_ascii=False)


def head():
    with open(HEAD, encoding="utf-8") as handle:
        return json.load(handle)


def test_entries_are_linked_from_a_genesis_value():
    ledger = MemoryLedger()
    for text in ("a", "b", "c"):
        ledger.record("user", text, 1.0)
    entries = ledger.get_all()
    assert entries[0]["prev_hash"] == chain.GENESIS
    assert entries[1]["prev_hash"] == entries[0]["hash"] and entries[2]["prev_hash"] == entries[1]["hash"]
    assert ledger.verify_chain()["status"] == "OK" and ledger.head_hash() == entries[-1]["hash"]


def test_the_verified_flag_is_mutable_and_does_not_break_the_chain():
    ledger = MemoryLedger()
    ledger.record("user", "x", 1.0)
    ledger.verify(1)
    assert ledger.verify_chain()["status"] == "OK"


def test_persisting_writes_a_baseline_and_a_reload_is_trusted():
    pipeline = make()
    assert head()["head_hash"] == pipeline.ledger.head_hash() and head()["length"] == 4
    reloaded = MemoryPipeline()
    assert reloaded.integrity["status"] == "OK" and reloaded.integrity["trusted"] and reloaded.integrity["baseline"] == "same"


def test_a_changed_text_is_detected_and_the_baseline_does_not_move():
    make()
    before = head()
    state = load_state()
    state["ledger"][1]["content"] = "claim number 1 about a budget of five hundred thousand"
    save_state(state)
    pipeline = MemoryPipeline()
    assert pipeline.integrity["status"] == "BROKEN" and pipeline.integrity["broken_at"] == 1 and not pipeline.integrity["trusted"]
    pipeline.process("a new message after the tampering", "user", 1.0)
    assert head() == before                       # tampering never becomes the new baseline by itself


def test_reordered_entries_are_detected():
    make()
    state = load_state()
    state["ledger"][1], state["ledger"][2] = state["ledger"][2], state["ledger"][1]
    save_state(state)
    assert MemoryPipeline().integrity["status"] == "BROKEN"


def test_an_entry_deleted_from_the_middle_is_detected():
    make()
    state = load_state()
    del state["ledger"][1]
    save_state(state)
    assert MemoryPipeline().integrity["status"] == "BROKEN"


def test_an_entry_deleted_from_the_start_is_detected():
    make()
    state = load_state()
    del state["ledger"][0]
    save_state(state)
    pipeline = MemoryPipeline()
    assert pipeline.integrity["status"] == "BROKEN" and pipeline.integrity["broken_at"] == 0


def test_a_truncated_tail_is_invisible_to_the_chain_but_caught_by_the_baseline():
    make()
    before = head()
    state = load_state()
    state["ledger"] = state["ledger"][:-1]
    save_state(state)
    assert chain.verify_chain(state["ledger"])["status"] == "OK"        # the chain alone cannot see it
    pipeline = MemoryPipeline()
    assert pipeline.integrity["status"] == "DIVERGED" and not pipeline.integrity["trusted"]
    pipeline.process("another message", "user", 1.0)
    assert head() == before


def test_an_entirely_emptied_ledger_is_diverged_when_a_baseline_exists():
    make()
    state = load_state()
    state["ledger"] = []
    save_state(state)
    assert MemoryPipeline().integrity["status"] == "DIVERGED"


def test_appending_after_the_baseline_is_a_legitimate_extension():
    pipeline = make(2)
    pipeline.process("a third claim", "user", 1.0)
    assert MemoryPipeline().integrity["status"] == "OK"


def test_a_crash_between_saving_the_state_and_the_baseline_is_not_an_alarm():
    """The state is written first and the baseline second, so a stale baseline is an earlier point of the same chain."""
    pipeline = make(3)
    stale = {"head_hash": pipeline.ledger.get_all()[1]["hash"], "length": 2}
    with open(HEAD, "w", encoding="utf-8") as handle:
        json.dump(stale, handle)
    reloaded = MemoryPipeline()
    assert reloaded.integrity["status"] == "OK" and reloaded.integrity["baseline"] == "extended"


def test_a_state_from_before_the_chain_existed_is_rechained_once():
    legacy = [{"id": 1, "timestamp": 1.0, "source": "user", "content": "old entry", "confidence": 0.6, "verified": False},
              {"id": 2, "timestamp": 2.0, "source": "user", "content": "older entry", "confidence": 0.6, "verified": False}]
    save_state({"ledger": legacy, "beliefs": [], "goals": [], "knowledge": {}})
    pipeline = MemoryPipeline()
    assert pipeline.integrity["status"] in ("LEGACY_RECHAINED", "OK") and pipeline.integrity["trusted"]
    assert os.path.exists(HEAD) and MemoryPipeline().integrity["status"] == "OK"


def test_removing_the_chain_when_a_baseline_exists_is_diverged_not_legacy():
    make()
    state = load_state()
    for entry in state["ledger"]:
        entry.pop("hash"), entry.pop("prev_hash")
    save_state(state)
    assert MemoryPipeline().integrity["status"] == "DIVERGED"


def test_a_damaged_baseline_file_is_reported_and_not_overwritten():
    make()
    with open(HEAD, "w", encoding="utf-8") as handle:
        handle.write("{ not json")
    pipeline = MemoryPipeline()
    assert pipeline.integrity["status"] == "BASELINE_UNREADABLE" and not pipeline.integrity["trusted"]
    pipeline.process("another", "user", 1.0)
    with open(HEAD, encoding="utf-8") as handle:
        assert handle.read() == "{ not json"


def test_the_owner_can_accept_a_state_but_a_broken_chain_needs_an_explicit_rechain():
    make()
    state = load_state()
    state["ledger"][1]["content"] = "changed"
    save_state(state)
    pipeline = MemoryPipeline()
    with pytest.raises(ValueError):
        pipeline.accept_current_state_as_baseline()
    pipeline.accept_current_state_as_baseline(rechain=True)
    assert MemoryPipeline().integrity["status"] == "OK"


def test_a_pipeline_that_is_not_persisted_says_so():
    assert MemoryPipeline(persist=False).integrity["status"] == "NOT_PERSISTED"


def test_the_hash_covers_the_confidence_not_only_the_text():
    make()
    state = load_state()
    state["ledger"][2]["confidence"] = 0.999
    save_state(state)
    assert MemoryPipeline().integrity["status"] == "BROKEN"


def test_the_status_endpoint_reports_the_ledger_integrity():
    from fanus.api.server import app
    assert TestClient(app).get("/status").json()["ledger_integrity"] in (
        "OK", "EMPTY", "BASELINE_ESTABLISHED", "LEGACY_RECHAINED", "NOT_PERSISTED")


def test_identity_verify_ledger_never_says_passed_without_a_baseline():
    ledger = MemoryLedger()
    for text in ("a", "b", "c"):
        ledger.record("user", text, 1.0)
    identity = FanusIdentity()
    first = identity.verify_ledger(ledger.get_all())
    assert first["integrity_check"] == "BASELINE_ESTABLISHED"
    stored = first["head_hash"]
    assert identity.verify_ledger(ledger.get_all(), stored)["integrity_check"] == "PASSED"
    ledger.record("user", "d", 1.0)                                       # a legitimate extension
    assert identity.verify_ledger(ledger.get_all(), stored)["integrity_check"] == "PASSED"
    truncated = ledger.get_all()[:1]                                       # cut off the end: a valid chain, but the baseline is gone
    assert identity.verify_ledger(truncated, stored)["integrity_check"] == "FAILED"
    ledger.get_all()[1]["content"] = "changed"
    assert identity.verify_ledger(ledger.get_all(), stored)["integrity_check"] == "FAILED"


def test_a_baseline_that_cannot_be_written_does_not_break_the_request(monkeypatch):
    pipeline = make(1)

    def refuse(*args, **kwargs):
        raise OSError("read-only file system")

    monkeypatch.setattr(chain, "write_head", refuse)
    pipeline.process("a message while the disk refuses the baseline", "user", 1.0)     # must not raise
    assert pipeline.integrity["baseline"] == "unwritable"
