"""F-85: in Verify, a caller's own context, or a claim that merely looks mathematical, must not raise the epistemic label."""
import pytest

from fanus.audit.audit_engine import AuditEngine

FALSE_CLAIM = "Drinking seawater cures every disease"


@pytest.mark.parametrize("claim, context", [(FALSE_CLAIM, FALSE_CLAIM), ("The derivative of x squared is three x", None),
                                            ("All prime numbers are odd", None), (FALSE_CLAIM, None)])
def test_only_something_computed_is_labelled_above_a_hypothesis(claim, context):
    assert AuditEngine().verify("", claim, context)["belief_type"] == "HYPOTHESIS"


def test_computed_arithmetic_is_still_labelled_a_fact():
    assert AuditEngine().verify("", "2 + 2 = 4")["belief_type"] == "FACT"
