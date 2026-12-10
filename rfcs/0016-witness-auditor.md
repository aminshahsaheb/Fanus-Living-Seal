# RFC-0016: Witness Auditor (Epistemic Auditor)

> **Status: specification only in code.** This RFC had no document: its text existed only as the docstring of `fanus/cognitive/witness_auditor.py`. That module is not reachable from any entry point (`docs/REALITY_MAP.md`), and nothing shows that it changes any outcome (`docs/ROADMAP.md`, the Witness gate). RFC-0017 cites it as RFC-0016. The text below is that docstring, unchanged.

## Original text (module docstring)

RFC-0016 — Witness Auditor (Epistemic Auditor)
Version: 3.2.1 — The Honest Auditor
Part of Fanus Project

This module implements the Witness Auditor as a SEPARATE entity from the Ayaneh Witness.
It audits narratives against cognitive traces to detect inconsistencies.

Key improvements in v3.2.1:
- State-aware alignment (no longer keyword-based)
- Witness statement generation
- Temporal mismatch based on frame timestamps
- Semantic drift detection via state history

## What the code defines (from `fanus/cognitive/witness_auditor.py`)

- `Violation`: `NARRATIVE_INFLATION`, `NARRATIVE_SUPPRESSION`, `TEMPORAL_MISMATCH` or `SEMANTIC_DRIFT`, with a severity from 0.0 to 1.0.
- `AuditReport`: a consistency score from 0.0 to 1.0 and a verdict of `CONSISTENT`, `PARTIAL_INCONSISTENCY`, `WITNESS_FAILURE` or `NO_TIMELINE`.
