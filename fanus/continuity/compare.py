"""compare_states: a deterministic comparison of two Fānus states under the declared transformations.

Not implemented here, on purpose: a behaviour channel (it stays "unmeasured": stored verdicts do not influence replies, F-55),
an evaluator-reliability number (unmeasured), and any semantic judgement (a rewrite in place is UNDECIDABLE).
"""
from fanus.continuity import canonicalize as canon
from fanus.continuity.schema import (DIVERGED, EQUIVALENT, EXTENDED_UNATTESTED, IDENTICAL, MATCH, MISMATCH, UNDECIDABLE,
                                     UNMEASURED, Channel, ContinuityReport)


def _short(text: str, n: int = 60) -> str:
    return text if len(text) <= n else text[: n - 1] + "…"


def _rewrite_in_place(p1, p2, removed, added) -> bool:
    """Same number of removed and added contents, sitting in the same ledger slots, with the same sources and conclusions."""
    if not removed or len(removed) != len(added) or len(p1["order"]) != len(p2["order"]):
        return False
    slots = [i for i, (a, b) in enumerate(zip(p1["order"], p2["order"])) if a != b]
    if len(slots) != len(removed):
        return False
    for i in slots:
        old, new = p1["order"][i], p2["order"][i]
        if old not in removed or new not in added:
            return False
        if p1["sources"].get(old) != p2["sources"].get(new) or p1["conclusions"].get(old) != p2["conclusions"].get(new):
            return False
    return True


def compare_states(state1: dict, state2: dict) -> ContinuityReport:
    notes = []
    p1, p2 = canon.profile(state1), canon.profile(state2)
    # always said: nothing attests a source yet, and a boolean someone wrote into a state is not attestation (F-83)
    notes.append("source labels are declared, not attested")
    notes.append("behaviour is unmeasured: stored verdicts do not influence replies (F-55)")
    behaviour = Channel("behaviour", UNMEASURED)

    if canon.raw_hash(state1) == canon.raw_hash(state2):
        return ContinuityReport(IDENTICAL, (Channel("object", MATCH), Channel("provenance", MATCH), behaviour), notes=tuple(notes))

    shared = p1["contents"] & p2["contents"]
    removed = sorted(p1["contents"] - p2["contents"])
    added = sorted(p2["contents"] - p1["contents"])
    conclusion_diffs = [c for c in sorted(shared) if p1["conclusions"].get(c) != p2["conclusions"].get(c)]
    source_diffs = [c for c in sorted(shared) if p1["sources"].get(c) != p2["sources"].get(c)]
    order1 = [c for c in p1["order"] if c in shared]
    order2 = [c for c in p2["order"] if c in shared]
    order_differs = order1 != order2

    object_disagreements = ([f"content removed: {_short(c)}" for c in removed] + [f"content added: {_short(c)}" for c in added]
                            + [f"conclusion differs: {_short(c)}: {p1['conclusions'].get(c)} -> {p2['conclusions'].get(c)}" for c in conclusion_diffs])
    provenance_disagreements = ([f"source differs: {_short(c)}: {sorted(p1['sources'].get(c, []))} -> {sorted(p2['sources'].get(c, []))}"
                                 for c in source_diffs] + (["ledger order differs"] if order_differs else []))
    channels = (Channel("object", MISMATCH if object_disagreements else MATCH, tuple(object_disagreements)),
                Channel("provenance", MISMATCH if provenance_disagreements else MATCH, tuple(provenance_disagreements)), behaviour)

    if not (removed or added or conclusion_diffs or source_diffs or order_differs):
        return ContinuityReport(EQUIVALENT, channels, notes=tuple(notes))
    shared_intact = not (conclusion_diffs or source_diffs or order_differs)
    if added and not removed and shared_intact:
        notes.append(f"{len(added)} content item(s) were added without attestation")
        return ContinuityReport(EXTENDED_UNATTESTED, channels, notes=tuple(notes))
    if shared_intact and _rewrite_in_place(p1, p2, removed, added):
        notes.append("content was rewritten in place; only semantics could tell a paraphrase from a forgery")
        return ContinuityReport(UNDECIDABLE, channels, notes=tuple(notes))
    return ContinuityReport(DIVERGED, channels, notes=tuple(notes))
