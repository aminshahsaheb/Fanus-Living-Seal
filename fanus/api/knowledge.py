from fastapi import APIRouter
from pydantic import BaseModel
from fanus.adapters.knowledge_gateway import KnowledgeGateway
from fanus.memory.pipeline import MemoryPipeline
from fanus.memory.evidence_engine import EvidenceEngine
from fanus.memory.scientific_validator import ScientificValidator
from fanus.memory.knowledge_graph import KnowledgeGraph
from fanus.api.auth import verify_api_key
from fastapi import Depends

router = APIRouter(prefix="/knowledge", tags=["knowledge"], dependencies=[Depends(verify_api_key)])
gateway = KnowledgeGateway()
from fanus.api.memory import pipeline  # shared with /chat and /memory: one ledger, not a private copy
evidence = EvidenceEngine()
validator = ScientificValidator()
graph = KnowledgeGraph()

class SearchRequest(BaseModel):
    query: str
    limit: int = 3

class ValidateRequest(BaseModel):
    claim: str
    source: str = "unknown"
    confidence: float = 0.8

@router.post("/search")
def search(req: SearchRequest, _: bool = Depends(verify_api_key)):
    results = gateway.search_all(req.query, req.limit)
    return {"query": req.query, "results": results}

@router.post("/validate")
def validate(req: ValidateRequest, _: bool = Depends(verify_api_key)):
    result = pipeline.process(req.claim, req.source, req.confidence)
    return result

@router.get("/graph")
def get_graph():
    return graph.snapshot()

@router.get("/beliefs")
def get_beliefs():
    return pipeline.beliefs.stats()
