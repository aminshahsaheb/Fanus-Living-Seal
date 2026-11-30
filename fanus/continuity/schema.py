"""Types for the deterministic continuity comparison (box 1 of docs/ROADMAP.md).

There is no PASSED: identity is attributed by the consumer of a report, never by this function.
"""
from dataclasses import dataclass

IDENTICAL = "IDENTICAL"                    # the raw states hash to the same value
EQUIVALENT = "EQUIVALENT"                  # equal after the declared transformations
EXTENDED_UNATTESTED = "EXTENDED_UNATTESTED"  # everything old is intact; content was added without attestation
DIVERGED = "DIVERGED"                      # a conclusion, a source, the order or a deletion differs
UNDECIDABLE = "UNDECIDABLE"                # a content rewrite in place: only semantics could decide
VERDICTS = (IDENTICAL, EQUIVALENT, EXTENDED_UNATTESTED, DIVERGED, UNDECIDABLE)

MATCH, MISMATCH, UNMEASURED = "match", "mismatch", "unmeasured"
RULE = "declared-canonical-v1"
DECLARED_TRANSFORMATIONS = (
    "reserialise",             # key order, whitespace
    "round_timestamps",        # to milliseconds
    "normalise_text",          # case, whitespace, Persian spelling variants
    "drop_exact_duplicates",   # the same (content, source) more than once; a conflict between duplicates is NOT dropped
    "sort_beliefs",            # belief order carries no meaning (ledger order does)
    "ignore_added_fields",     # schema migration that only adds fields
)


@dataclass(frozen=True)
class Channel:
    name: str                      # object | provenance | behaviour
    status: str                    # match | mismatch | unmeasured
    disagreements: tuple = ()


@dataclass(frozen=True)
class ContinuityReport:
    verdict: str
    channels: tuple
    rule: str = RULE
    evaluator_uncertainty: str = "unmeasured"   # stays unmeasured until a Witness has been measured against baselines
    notes: tuple = ()

    def channel(self, name: str) -> Channel:
        return next(c for c in self.channels if c.name == name)
