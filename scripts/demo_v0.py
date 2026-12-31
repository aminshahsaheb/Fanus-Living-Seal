#!/usr/bin/env python3
"""Fanus demo v0: five scenes that show what the system does AND where it stops.

    python3 scripts/demo_v0.py            # scenes 2 and 3 use the network and the model if they are reachable
    python3 scripts/demo_v0.py --offline  # no network, no model: those parts say "skipped"

Everything runs in a temporary directory: the real memory is never read or written, and no reply is ever simulated.
"""
import copy
import dataclasses
import json
import os
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from fanus.continuity import compare_states                       # noqa: E402
from fanus.core.identity import FanusIdentity                     # noqa: E402
from fanus.memory import chain                                    # noqa: E402
from fanus.memory.pipeline import MemoryPipeline                  # noqa: E402
from fanus.memory.recall import build_context_block, recall       # noqa: E402

OFFLINE = "--offline" in sys.argv
FAILED = []


def scene(title):
    print(f"\n=== {title} ===")
    os.chdir(tempfile.mkdtemp(prefix="fanus-demo-"))


def check(what, ok):
    print(f"  [{'ok' if ok else 'UNEXPECTED'}] {what}")
    if not ok:
        FAILED.append(what)


def told_to_the_model(pipeline, question):
    block = build_context_block(recall(pipeline, question), [])
    for line in block.splitlines():
        if line.startswith("- "):
            print(f"  the model is told: {line}")
    return block


def scene_1():
    scene("1. A claim the caller says comes from Nature")
    memory = MemoryPipeline()
    memory.process("The Aurora project deadline was moved to Sunday", "Nature", 1.0)
    print("  the caller chose source='Nature' and confidence=1.0; nothing checked either")
    print(f"  stored internally as: {memory.beliefs.beliefs[-1]['type']}   <- open gap: the store still trusts the caller's words")
    block = told_to_the_model(memory, "When is the Aurora project deadline?")
    check("shown as a DECLARED source and unverified, never as a fact", "declared source Nature; unverified" in block and "[FACT" not in block)


def scene_2():
    scene("2. A source that really was retrieved")
    if OFFLINE:
        print("  skipped (offline): no source is invented")
        return
    try:
        from fanus.adapters.knowledge_gateway import KnowledgeGateway
        items = KnowledgeGateway().quick_search("hash chain tamper evidence")["items"][:3]
    except Exception as error:
        print(f"  not reachable ({type(error).__name__}): skipped")
        return
    if not items:
        print("  no source answered in time: skipped")
    for item in items:
        print(f"  [{item.get('source')}] {str(item.get('title'))[:70]}\n      {item.get('url')}")
    print("  RETRIEVED, NOT ASSESSED: a URL says where text was fetched from, not that the publisher is authentic or that it supports a claim")


def scene_3():
    scene("3. A reply that uses memory")
    memory = MemoryPipeline()
    memory.process("پروژه‌ی من اسمش Aurora ئه و ددلاین جمعه‌ست", "user", 1.0)
    question = "پروژه‌ی من اسمش چی بود و ددلاینش کی بود؟"
    block = told_to_the_model(memory, question)
    check("the note reaches the prompt labelled unverified", "the user said earlier; unverified" in block)
    if OFFLINE:
        print("  model reply: skipped (offline); nothing is simulated")
        return
    try:
        from fanus.adapters.groq_adapter import GroqAdapter
        reply = GroqAdapter().generate(FanusIdentity().system_prompt() + block, question)
    except Exception as error:
        print(f"  model reply: the model is not reachable ({type(error).__name__}); nothing is simulated")
        return
    print(f"  model reply: {reply.strip()[:400]}")
    print("  judge it yourself: does it qualify THIS claim, or only mention caution in general?")


def scene_4():
    true, forged = "The Aurora project deadline is Friday", "The Aurora project deadline is Sunday"
    for label, strip in (("4a. Someone edits the stored text", False), ("4b. The same, and removes every hash and the head file", True)):
        scene(label)
        MemoryPipeline().process(true, "user", 1.0)
        with open("fanus_state.json", encoding="utf-8") as handle:
            state = json.load(handle)
        state["ledger"][0]["content"] = forged
        if strip:
            del state["ledger"][0]["hash"], state["ledger"][0]["prev_hash"]
            os.remove("fanus_state.json.head")
        with open("fanus_state.json", "w", encoding="utf-8") as handle:
            json.dump(state, handle)
        memory = MemoryPipeline()
        used = [note["content"] for note in recall(memory, "When is the Aurora project deadline?")]
        print(f"  found on load: {memory.loaded_as} | integrity now: {memory.integrity['status']} | recalled: {used}")
        if strip:
            check("reported as a history that could not be verified (LEGACY_RECHAINED)", memory.loaded_as == "LEGACY_RECHAINED")
            print("  NOT PREVENTED: the forged text is used. Only an anchor outside this machine can close this.")
        else:
            check("detected as BROKEN and nothing stored is used", memory.integrity["status"] == "BROKEN" and used == [])


def scene_5():
    scene("5. Are two states the same history?")

    def state(*statements):
        memory = MemoryPipeline(persist=False)
        for text in statements:
            memory.process(text, "user", 1.0)
        return {"ledger": copy.deepcopy(memory.ledger.ledger), "beliefs": copy.deepcopy(memory.beliefs.beliefs)}

    first = state("The deadline is Friday", "The budget review is on Monday")
    longer = copy.deepcopy(first)
    memory = MemoryPipeline(persist=False)
    memory.ledger.ledger, memory.beliefs.beliefs = longer["ledger"], longer["beliefs"]
    memory.process("A new statement nobody vouched for", "user", 1.0)
    other = state("The deadline is Sunday", "There is no budget review")
    cut = {"ledger": copy.deepcopy(first["ledger"][:1]), "beliefs": copy.deepcopy(first["beliefs"][:1])}
    for label, second, expected in (("the same state", copy.deepcopy(first), "IDENTICAL"), ("one more entry", longer, "EXTENDED_UNATTESTED"),
                                    ("rewritten", other, "UNDECIDABLE"), ("history cut short", cut, "DIVERGED")):
        sound = [chain.verify_chain(item["ledger"])["status"] for item in (first, second)]
        report = compare_states(first, second)
        print(f"  {label:<18} integrity {sound} -> {report.verdict}")
        for note in report.notes:
            if "attested" not in note and "behaviour" not in note:
                print(f"      {note[:120]}")
        check(f"{label}: {expected}", report.verdict == expected)
        check("behaviour is reported as unmeasured", "unmeasured" in str(dataclasses.asdict(report)).lower())
    print("  always: source labels are declared, not attested; behaviour is unmeasured")
    print("  a chain cut short still verifies on its own (integrity OK): only comparing with the earlier state shows the loss")
    print("  a verdict compares stored records under declared transformations: it proves neither identity nor truth")


for step in (scene_1, scene_2, scene_3, scene_4, scene_5):
    step()
print("\n" + ("all checks as expected" if not FAILED else f"UNEXPECTED: {FAILED}"))
sys.exit(1 if FAILED else 0)
