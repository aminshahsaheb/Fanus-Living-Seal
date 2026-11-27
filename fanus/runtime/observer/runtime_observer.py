from collections import deque
"""
==========================================================
FANUS OBSERVER LAYER (FINAL STABLE)
==========================================================

Passive full-trace recorder.

- No influence on runtime
- No mutation
- No decision logic

Stores complete execution trace safely.
==========================================================
"""

class RuntimeObserver:

    def __init__(self):
        self.logs = deque(maxlen=500)
        self.total_ticks = 0
    # ==================================================
    # CORE TRACE ENTRY
    # ==================================================
    def observe(
        self,
        tick_index,
        identity,
        reflection,
        evolution,
        collapse,
        decision,
        execution,
        stability=None
    ):
        """
        Full runtime snapshot per tick.
        """

        event = {
            "tick": tick_index,

            "identity": identity,
            "reflection": reflection,
            "evolution": evolution,
            "collapse": collapse,

            # decision layer (raw action)
            "decision": decision,

            # execution result (validated event)
            "execution": execution,

            # optional stability layer (future-safe)
            "stability": stability
        }

        self.logs.append(event)
        self.total_ticks += 1

        return event

    # ==================================================

    def history(self, last_n=None):

        if last_n is None:
            return list(self.logs)

        return list(self.logs)[-last_n:]

    # ==================================================

    def export(self):

        return {
            "total_ticks": self.total_ticks,
            "trace": list(self.logs)
        }
