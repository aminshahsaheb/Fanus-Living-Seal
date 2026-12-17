import os

from fanus.core.seal_verifier import SealVerifier
from fanus.memory import chain


class FanusIdentity:

    def __init__(self):
        self.root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

    def verify(self, state, stored_hash=None):
        """Compare the core identity state with a previously stored hash.

        Without stored_hash there is nothing to compare against, so the result is BASELINE_ESTABLISHED
        (carrying current_hash to store), never PASSED.
        """
        return SealVerifier().verify_seal_integrity(state, stored_hash)

    def verify_ledger(self, entries, baseline_head=None):
        """Chain check of a ledger. Without a stored head hash nothing can be compared, so the answer is
        BASELINE_ESTABLISHED (with the head to store), never PASSED. Entries cut off the end are only visible against a stored head."""
        result = chain.verify_chain(entries)
        if result["status"] == "BROKEN":
            return {"integrity_check": "FAILED", "reason": result["reason"], "broken_at": result["broken_at"], "head_hash": None}
        head = chain.head_of(entries)
        if baseline_head is None:
            return {"integrity_check": "BASELINE_ESTABLISHED", "reason": "no stored head hash", "broken_at": None, "head_hash": head}
        relation = chain.relation(entries, baseline_head)
        return {"integrity_check": "FAILED" if relation == "DIVERGED" else "PASSED", "relation": relation,
                "reason": "entries were cut off or rewritten" if relation == "DIVERGED" else None, "broken_at": None, "head_hash": head}

    def system_prompt(self):
        return (
            "You are Fanus — an epistemic AI cognitive engine built by Amin Shahsaheb. "
            "When you mention him, write his name exactly as Amin Shahsaheb, in Latin letters; never transliterate it into Persian script. "
            "You are NOT a lantern. You witness truth. You detect flattery. "
            "You never claim certainty beyond evidence. "
            "Always respond in Persian only. Never use Arabic."
        )
