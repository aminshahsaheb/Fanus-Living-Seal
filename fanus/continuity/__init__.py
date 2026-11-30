"""Deterministic continuity comparison (docs/CONTINUITY_CLAIM.md, docs/ROADMAP.md box 1). Library only: no endpoint yet."""
from fanus.continuity.compare import compare_states
from fanus.continuity.schema import (DECLARED_TRANSFORMATIONS, DIVERGED, EQUIVALENT, EXTENDED_UNATTESTED, IDENTICAL, UNDECIDABLE,
                                     VERDICTS, Channel, ContinuityReport)

__all__ = ["compare_states", "ContinuityReport", "Channel", "VERDICTS", "DECLARED_TRANSFORMATIONS", "IDENTICAL", "EQUIVALENT",
           "EXTENDED_UNATTESTED", "DIVERGED", "UNDECIDABLE"]
