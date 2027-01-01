import logging
import threading

from fanus.memory import chain
from fanus.memory.ledger import MemoryLedger
from fanus.memory.knowledge_graph import KnowledgeGraph
from fanus.memory.evidence_engine import EvidenceEngine
from fanus.memory.scientific_validator import ScientificValidator
from fanus.memory.belief_layer import BeliefLayer
from fanus.memory.source_ranking import SourceRanking
from fanus.memory.persistence import PersistenceLayer


class MemoryPipeline:

    def __init__(self, persist=True):
        self.persist = persist
        self._lock = threading.RLock()
        self.ledger = MemoryLedger()
        self.graph = KnowledgeGraph()
        self.evidence = EvidenceEngine()
        self.validator = ScientificValidator()
        self.beliefs = BeliefLayer()
        self.ranking = SourceRanking()
        self.persistence = PersistenceLayer() if persist else None
        self.loaded_as = "NOT_PERSISTED"
        self.integrity = {"status": "NOT_PERSISTED", "trusted": True, "baseline": "none"}
        if persist:
            self._restore()
            for belief in self.beliefs.beliefs:      # F-85: a stored FACT or THEORY was promoted from a caller's words
                if belief.get("type") in ("FACT", "THEORY"):
                    belief["type"] = "HYPOTHESIS"

    def _restore(self):
        saved_ledger = self.persistence.get("ledger", [])
        saved_beliefs = self.persistence.get("beliefs", [])
        if saved_ledger:
            self.ledger.ledger = saved_ledger
        if saved_beliefs:
            self.beliefs.beliefs = saved_beliefs
        self.integrity = chain.assess(self.ledger.ledger, chain.head_path(self.persistence.path))
        self.loaded_as = self.integrity["status"]      # what this process found on disk; a later save does not erase it (F-82)
        if not self.integrity["trusted"]:
            logging.getLogger("fanus.integrity").warning("ledger integrity: %s (%s); the baseline is not moved",
                                                          self.integrity["status"], self.integrity["reason"])
        elif self.integrity["status"] in ("LEGACY_RECHAINED", "BASELINE_ESTABLISHED"):
            logging.getLogger("fanus.integrity").warning("ledger accepted without a prior baseline: %s", self.loaded_as)
            self._persist()        # write the baseline now, not at the next message

    def _persist(self):
        if not self.persist:
            return
        self.persistence.save({
            "ledger": self.ledger.ledger,
            "beliefs": self.beliefs.beliefs
        })
        if self.integrity["trusted"]:      # a broken or diverged ledger never moves the baseline
            try:
                chain.write_head(chain.head_path(self.persistence.path), self.ledger.head_hash(), self.ledger.size())
            except OSError as error:       # a baseline that cannot be written must not take a chat request down
                logging.getLogger("fanus.integrity").warning("could not write the ledger baseline: %s", error)
                self.integrity.update(baseline="unwritable")
            else:
                self.integrity.update(status="OK", head_hash=self.ledger.head_hash(), length=self.ledger.size(), baseline="same")

    def accept_current_state_as_baseline(self, rechain=False):
        """Owner decision after an investigation. A broken chain is only accepted if the entries are re-sealed (rechain=True)."""
        with self._lock:
            if not self.persist:
                raise ValueError("this pipeline is not persisted")
            result = chain.verify_chain(self.ledger.ledger)
            if result["status"] == "BROKEN" and not rechain:
                raise ValueError("the chain is broken; pass rechain=True to re-seal the entries and accept them")
            if result["status"] in ("BROKEN", "LEGACY"):
                chain.rechain(self.ledger.ledger)
            self.integrity = {"status": "BASELINE_ESTABLISHED", "trusted": True, "baseline": "none"}
            self._persist()
            return self.integrity

    def process(self, content, source="user", confidence=1.0):
        with self._lock:
            return self._process(content, source, confidence)

    def _process(self, content, source="user", confidence=1.0):
        source_rank = self.ranking.get(source)
        evidence = self.evidence.evaluate(content, [{"source": source, "confidence": confidence}])
        validation = self.validator.validate(content, evidence["confidence"], source_rank)
        # F-85: source and confidence are the caller's words; no score made from them is grounds for more than a hypothesis
        belief_type = "HYPOTHESIS"
        self.beliefs.add(content, belief_type, validation["final_score"], source)
        self.graph.add_entity(content, belief_type, validation["final_score"])
        entry = self.ledger.record(source, content, validation["final_score"])
        self._persist()
        return {
            "accepted": validation["status"] == "ACCEPTED",
            "belief_type": belief_type,
            "score": validation["final_score"],
            "ledger_id": entry["id"]
        }