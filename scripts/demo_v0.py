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
SKIPPED = []


def skip(part, why):
    SKIPPED.append(part)
    print(f"  skipped ({why})")


def scene(title):
    print(f"\n=== {title} ===")
    os.chdir(tempfile.mkdtemp(prefix="fanus-demo-"))


def check(what, ok):
    print(f"  [{'ok' if ok else 'UNEXPECTED'}] {what}")
    if not ok:
        FAILED.append(what)


def prompt_block(pipeline, question):
    block = build_context_block(recall(pipeline, question), [])
    for line in block.splitlines():
        if line.startswith("- "):
            print(f"  line built for the prompt: {line}")
    return block


def scene_1():
    scene("1. A claim the caller says comes from Nature")
    memory = MemoryPipeline()
    memory.process("The Aurora project deadline was moved to Sunday", "Nature", 1.0)
    print("  the caller chose source='Nature' and confidence=1.0; nothing checked either")
    stored = memory.beliefs.beliefs[-1]["type"]
    print(f"  stored as: {stored}   (the caller's numbers make no FACT; the source name itself is still unchecked)")
    check("the caller's source and confidence do not make it a FACT", stored == "HYPOTHESIS")
    block = prompt_block(memory, "When is the Aurora project deadline?")
    check("that line says DECLARED source and unverified, with no FACT label (no model is called here)",
          "declared source Nature; unverified" in block and "[FACT" not in block)


def scene_2():
    scene("2. Results returned by real sources")
    if OFFLINE:
        skip("scene 2 (sources)", "offline: no source is invented")
        return
    query = "hash chain tamper evidence"
    try:
        from fanus.adapters.knowledge_gateway import KnowledgeGateway
        items = KnowledgeGateway().quick_search(query)["items"][:3]
    except Exception as error:
        skip("scene 2 (sources)", f"not reachable: {type(error).__name__}")
        return
    if not items:
        skip("scene 2 (sources)", "no result available; the gateway does not say why")
        return
    print(f"  search words: {query}")
    from fanus.memory.recall import relevant_items
    related = relevant_items(query, items)
    for item in items:
        if item not in related:
            print("  (the next one would NOT be given to the model: too few words shared with the search)")
        print(f"  [{item.get('source')}] {str(item.get('title'))[:70]}\n      {item.get('url') or '(this source returned no URL)'}")
    print("  RETRIEVED, NOT ASSESSED: shared words are a crude filter, not a judgement of relevance. A URL is a reference the source returned,")
    print("  not proof that the page was fetched, that the publisher is authentic, or that it supports any claim")


def scene_3():
    scene("3. A stored note goes into a real model request")
    memory = MemoryPipeline()
    memory.process("پروژه‌ی من اسمش Aurora ئه و ددلاین جمعه‌ست", "user", 1.0)
    question = "پروژه‌ی من اسمش چی بود و ددلاینش کی بود؟"
    block = prompt_block(memory, question)
    check("the note reaches the prompt labelled unverified", "the user said earlier; unverified" in block)
    if OFFLINE:
        skip("scene 3 (model reply)", "offline: nothing is simulated")
        return
    try:
        from fanus.adapters.groq_adapter import GroqAdapter
        reply = GroqAdapter().generate(FanusIdentity().system_prompt() + block, question)
    except Exception as error:
        skip("scene 3 (model reply)", f"the model is not reachable: {type(error).__name__}; nothing is simulated")
        return
    print(f"  model reply: {reply.strip()[:400]}")
    print("  sent straight to the model, not through /chat. The note was in the request; whether the reply used it, and")
    print("  qualified THIS claim rather than mentioning caution in general, is for you to judge")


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
            check("known limit still holds: the forged text is used", used == [forged])
            if used == [forged]:
                print("  NOT PREVENTED: closing this needs an anchor the attacker cannot write")
        else:
            check("detected as BROKEN and nothing stored is used", memory.integrity["status"] == "BROKEN" and used == [])


def scene_5():
    scene("5. Comparing two stored states")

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
                                    ("rewritten", other, "UNDECIDABLE"), ("last entry removed", cut, "DIVERGED")):
        sound = [chain.verify_chain(item["ledger"])["status"] for item in (first, second)]
        report = compare_states(first, second)
        print(f"  {label:<18} chain check {sound} -> {report.verdict}")
        for note in report.notes:
            if "attested" not in note and "behaviour" not in note:
                print(f"      {note[:120]}")
        check(f"{label}: {expected}", report.verdict == expected)
        check("behaviour is reported as unmeasured", "unmeasured" in str(dataclasses.asdict(report)).lower())
    print("  always: source labels are declared, not attested; behaviour is unmeasured")
    print("  chain check = the hashes inside one state agree; it does not compare with a stored baseline, so a shortened chain passes")
    print("  the labels name what this script did; a verdict says how the states differ, not why")
    print("  a verdict compares stored records under declared transformations: it proves neither identity nor truth")


def main():
    for step in (scene_1, scene_2, scene_3, scene_4, scene_5):
        step()
    print()
    if SKIPPED:
        print("NOT RUN: " + "; ".join(SKIPPED))
    print("every check that ran was as expected" if not FAILED else f"UNEXPECTED: {FAILED}")
    return 1 if FAILED else 0


if __name__ == "__main__":
    sys.exit(main())
