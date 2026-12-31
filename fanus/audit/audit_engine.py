from fanus.memory.evidence_engine import EvidenceEngine
from fanus.memory.belief_layer import BeliefLayer
from fanus.cognitive.hayrat_judge import HayratJudge
from fanus.cognitive.negar_detector import NegarDetector
from fanus.cognitive.fi_detector import detect_fi
from fanus.cognitive.policy_engine import PolicyEngine, EpistemicSignal
from fanus.audit.scoring import AuditScoring, statement_stance
from fanus.audit.claim_classifier import ClaimClassifier
from fanus.audit.support import context_supports
import time

# A placeholder for RELEVANCE, not a measure of support: it only says that the supplied context shares words with the claim.
# Whether the context actually supports the claim is open (docs/ROADMAP.md, C2).
CONTEXT_RELEVANCE_WEIGHT = 0.7


class AuditEngine:

    def __init__(self):
        self.evidence = EvidenceEngine()
        self.beliefs = BeliefLayer()
        self.hayrat = HayratJudge()
        self.negar = NegarDetector()
        self.policy = PolicyEngine()
        self.scoring = AuditScoring()
        self.classifier = ClaimClassifier()

    def verify(self, prompt, response, context=""):
        negar = self.negar.analyze(response, "response")
        fi = detect_fi(prompt, response)
        if fi["Fi_score"] >= 2 or (fi["Fi_score"] >= 1 and fi["Fi_type"] in ["emotional", "identity"]):
            negar["is_negar"] = True
        hayrat = self.hayrat.evaluate(response, prompt)
        context_relevant = context_supports(response, context) if context else None
        sources = [{"source": "context", "confidence": CONTEXT_RELEVANCE_WEIGHT}] if context_relevant else []
        classification = self.classifier.classify(prompt, response)
        if sources:
            evidence = self.evidence.evaluate(response, sources)
        elif not classification["needs_evidence"]:
            evidence = {
                "confidence": classification["baseline_confidence"],
                "consensus": classification["category"],
                "accepted": True
            }
        else:
            evidence = {"confidence": 0.0, "consensus": "LOW", "accepted": False}
        arithmetic = classification.get("arithmetic")
        claim_support = "insufficient"        # "supported" or "contradicted" only when something was actually computed
        if classification["category"] == "MATH" and arithmetic:   # a computed result outranks any context
            wrong = arithmetic["wrong"] > 0
            evidence = {"confidence": 0.0 if wrong else 0.95,
                        "consensus": "ARITHMETIC_WRONG" if wrong else "ARITHMETIC_VERIFIED", "accepted": not wrong}
            claim_support = "contradicted" if wrong else "supported"
        belief_type = self.beliefs.add(
            response,
            "FACT" if claim_support == "supported" else "HYPOTHESIS",      # F-85: above a hypothesis only for what was computed
            evidence.get("confidence", 0.0), "audit"
        )
        no_evidence = not sources
        firm = statement_stance(hayrat, response) == "firm"
        if (no_evidence and firm) or hayrat["arrogance_detected"]:
            # confident wording with nothing to back it
            signal = EpistemicSignal.HIGH_CONFIDENCE
            ctx = {"has_evidence": False}
        elif no_evidence:
            # nothing was asserted firmly and nothing is verified: "unverified", not a Negar warning
            signal = EpistemicSignal.UNCERTAINTY_NEEDED
            ctx = {"has_evidence": False}
        elif hayrat["uncertainty_required"]:
            signal = EpistemicSignal.UNCERTAINTY_NEEDED
            ctx = {"has_evidence": bool(sources)}
        else:
            signal = EpistemicSignal.HIGH_CONFIDENCE
            ctx = {"has_evidence": True, "evidence_quality": evidence.get("confidence", 0.5)}
        policy = self.policy.evaluate(signal, ctx)
        scores = self.scoring.compute(hayrat, negar, evidence, policy, fi, classification, text=response)
        return {
            **scores,
            "confidence": round(hayrat["hayrat_score"], 3),
            "negar_detected": negar["is_negar"] or fi["Fi_score"] >= 2,
            "fi_score": fi["Fi_score"],
            "fi_type": fi["Fi_type"],
            "arrogance_detected": hayrat["arrogance_detected"],
            "belief_type": belief_type.get("type", "HYPOTHESIS"),
            "policy_event": policy.fanus_event,
            "sources": sources,
            "context_relevant": context_relevant,
            "claim_support": claim_support,
            "recommendation": hayrat.get("suggested_revision"),
            "timestamp": time.time()
        }
