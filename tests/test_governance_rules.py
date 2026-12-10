"""F-35: the autonomy governor computes rules; the loop has to obey them, not only the `locked` flag."""
from unittest.mock import patch

from fanus.cognitive.autonomy_governor import FanusAutonomyGovernor
from fanus.runtime.loop import FanusLoop

ALLOWED = {"allowed": True, "reason": None}
PROPOSAL = [{"action": "evolve_x"}]


def real_governance(collapse_score):
    """The governor's own answer for a given collapse score, so the test cannot drift from the real contract."""
    return FanusAutonomyGovernor().evaluate({"stability": 1.0, "drift": 0.0}, {}, {"collapse_score": collapse_score})


def tick(governance):
    """Run one tick with a governance answer and one evolution proposal; return the execution mock and the safety events."""
    loop = FanusLoop()
    real_evaluate = loop.evolution.evaluate
    with_proposal = lambda *a, **k: {**real_evaluate(*a, **k), "proposals": list(PROPOSAL)}
    with patch.object(loop.hard_guard, "evaluate", return_value=ALLOWED), \
         patch.object(loop.evolution, "evaluate", side_effect=with_proposal), \
         patch.object(loop.governor, "evaluate", return_value=governance), \
         patch.object(loop.execution, "execute", return_value={"status": "ok"}) as execute:
        loop._tick()
    return execute, [e.get("type") for e in loop.safety_bus.events]


def test_the_real_governor_forbids_evolution_between_half_and_three_quarters_collapse():
    governance = real_governance(0.6)
    assert governance["locked"] is False and governance["rules"]["allow_evolution"] is False and governance["rules"]["allow_execution"] is True


def test_evolution_proposals_are_withheld_when_the_governor_forbids_evolution():
    execute, events = tick(real_governance(0.6))
    execute.assert_called_once()
    assert execute.call_args[0][0]["proposals"] == []
    assert "EVOLUTION_WITHHELD" in events


def test_proposals_still_run_when_evolution_is_allowed():
    execute, events = tick(real_governance(0.1))
    assert execute.call_args[0][0]["proposals"] == PROPOSAL
    assert "EVOLUTION_WITHHELD" not in events


def test_execution_is_skipped_when_the_governor_disables_it_without_locking():
    execute, events = tick({"locked": False, "autonomy_level": 0.4, "rules": {"allow_execution": False, "allow_evolution": True}})
    execute.assert_not_called()
    assert "EXECUTION_DISABLED" in events


def test_a_governor_that_reports_no_rules_allows_everything():
    execute, _events = tick({"locked": False, "autonomy_level": "full"})
    assert execute.call_args[0][0]["proposals"] == PROPOSAL
