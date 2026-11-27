from fastapi import APIRouter
from pydantic import BaseModel
from fanus.memory.pipeline import MemoryPipeline
from fanus.memory.knowledge_graph import KnowledgeGraph
from fanus.memory.belief_layer import BeliefLayer
from fanus.memory.knowledge_versioning import KnowledgeVersioning
from fanus.api.auth import verify_api_key
from fastapi import Depends

router = APIRouter(prefix="/memory", tags=["memory"], dependencies=[Depends(verify_api_key)])
pipeline = MemoryPipeline()
graph = KnowledgeGraph()
versioning = KnowledgeVersioning()

class StoreRequest(BaseModel):
    content: str
    source: str = "user"
    confidence: float = 1.0

class VersionRequest(BaseModel):
    key: str
    content: str
    confidence: float = 1.0

@router.post("/store")
def store(req: StoreRequest, _: bool = Depends(verify_api_key)):
    result = pipeline.process(req.content, req.source, req.confidence)
    return result

@router.get("/ledger")
def get_ledger(_: bool = Depends(verify_api_key)):
    return {"entries": pipeline.ledger.get_all()[-20:], "size": pipeline.ledger.size()}

@router.get("/beliefs")
def get_beliefs():
    return {"stats": pipeline.beliefs.stats()}

@router.get("/graph")
def get_graph(_: bool = Depends(verify_api_key)):
    return graph.snapshot()

@router.post("/version")
def add_version(req: VersionRequest, _: bool = Depends(verify_api_key)):
    return versioning.add(req.key, req.content, req.confidence)

@router.get("/version/{key}")
def get_version(key: str):
    return {"latest": versioning.latest(key), "history": versioning.history(key)}
