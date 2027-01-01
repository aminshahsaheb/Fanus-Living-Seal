import logging
import os
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from fanus.cognitive.guardian_pipeline import run_guardians
from fanus.core.identity import FanusIdentity
from fanus.runtime.loop import FanusLoop
from fanus.adapters.groq_adapter import GroqAdapter, LLM_UNAVAILABLE_MESSAGE, describe_error, llm_state
from fanus.memory.pipeline import MemoryPipeline
from fanus.memory.recall import build_context_block, memory_prompt_enabled, recall, relevant_items
from fanus.adapters.knowledge_gateway import KnowledgeGateway
from fanus.cognitive.orchestrator import CognitiveOrchestrator
from fanus.cognitive.negar_detector import NegarDetector

from fanus.api.knowledge import router as knowledge_router
from fanus.api.auth import verify_api_key
from fanus.api import auth as _auth
from fastapi import Depends, BackgroundTasks
from fanus.api.reasoning import router as reasoning_router
from fanus.api.research import router as research_router
from fanus.api.memory import router as memory_router
from fanus.api.decision import router as decision_router
from fanus.api.automation import router as auto_router
from fanus.api.demo import router as demo_router
from fanus.api.verify import router as verify_router
from fanus.api.llm import router as llm_router
app = FastAPI(title="Fanus API", version="1.0.0")

app.include_router(knowledge_router)
app.include_router(reasoning_router)
app.include_router(research_router)
app.include_router(memory_router)
app.include_router(decision_router)
app.include_router(auto_router)
app.include_router(demo_router)
app.include_router(verify_router)
app.include_router(llm_router)


def cors_origins():
    """Browser origins allowed to call the API: FANUS_CORS_ORIGINS, a comma-separated list. Unset keeps the old default, any origin."""
    origins = [origin.strip() for origin in os.environ.get("FANUS_CORS_ORIGINS", "*").split(",") if origin.strip()]
    return origins or ["*"]


app.add_middleware(
    CORSMiddleware,
    allow_origins=cors_origins(),
    allow_methods=["GET", "POST", "OPTIONS"],      # the API has nothing else; "*" used to echo back whatever a preflight asked for
    allow_headers=["Content-Type", "X-API-Key"],
)

SYSTEM_PROMPT = FanusIdentity().system_prompt()
loop = FanusLoop()
llm = GroqAdapter(os.environ.get("GROQ_API_KEY", ""))
from fanus.api.memory import pipeline as memory  # one shared, persisted memory for the whole API
gateway = KnowledgeGateway()
orchestrator = CognitiveOrchestrator()
negar = NegarDetector()

class ChatRequest(BaseModel):
    message: str

@app.get("/")
def root():
    return {"name": "Fanus", "version": "1.0.0", "status": "alive"}

@app.get("/status")
def status():
    identity = loop.identity.evaluate()
    return {
        "mode": identity["mode"],
        "stability": identity["stability"],
        "safety": not loop.hard_guard.locked,
        "memory_size": memory.ledger.size(),
        "ledger_integrity": memory.integrity["status"],
        "ledger_loaded_as": memory.loaded_as,
        "configuration": {
            # Operational flags only; never expose key values or fingerprints.
            "memory_prompt_enabled": memory_prompt_enabled(),
            "groq_api_key_configured": bool(os.environ.get("GROQ_API_KEY")),
            "fanus_api_key_configured": bool(_auth.VALID_KEYS)      # what verify_api_key accepts (F-79)
        },
        "llm": llm_state()
    }

@app.post("/chat")
def chat(req: ChatRequest, background_tasks: BackgroundTasks, _: bool = Depends(verify_api_key)):
    use_context = memory_prompt_enabled()
    notes = recall(memory, req.message) if use_context else []     # before the new message is stored, or it would be "remembered"
    memory.process(req.message, "user", 1.0)
    knowledge = gateway.quick_search(req.message)
    # F-38/F-43: loop._tick() moved to a background task (runs AFTER the
    # response is sent, via BackgroundTasks) instead of either blocking
    # the request (~155ms, the original F-38 problem) or being removed
    # entirely (which silently stopped the cognitive loop -- Governor,
    # HardGuard, Evolution, Collapse, SelfModel, Observer -- from ever
    # running on real chat traffic). identity.evaluate() alone is enough
    # for THIS response; the full tick still happens, just not on the
    # request's critical path.
    identity = loop.identity.evaluate()
    enriched = SYSTEM_PROMPT + " [sources: " + str(knowledge["total_results"]) + "]"
    items = relevant_items(req.message, knowledge.get("items", [])) if use_context else []
    block = build_context_block(notes, items) if use_context else ""
    if block:
        enriched += "\n\n" + block
    llm_error = False
    try:
        response = llm.generate(enriched, req.message)
    except Exception as error:
        logging.getLogger("fanus.llm").warning("LLM call failed: %s", describe_error(error))
        llm_error = True
        response = LLM_UNAVAILABLE_MESSAGE
    if not llm_error:
        memory.process(response, "fanus", 0.9)
    guardians = run_guardians(req.message, response)
    background_tasks.add_task(loop._tick)
    return {
        "response": response,
        "llm_error": llm_error,
        "mode": identity["mode"],
        "stability": identity["stability"],
        "negar": guardians["negar"],
        "hayrat_score": guardians["hayrat_score"],
        "arrogance": guardians["arrogance"],
        "fi_score": guardians["fi_score"],
        "fi_type": guardians["fi_type"],
        "sources": knowledge["total_results"],
        "recalled": len(notes),
        "sources_shown": len(items)
    }

@app.get("/memory")
def get_memory(_: bool = Depends(verify_api_key)):
    return {"ledger": memory.ledger.get_all()[-10:]}

@app.get("/goals")
def get_goals(_: bool = Depends(verify_api_key)):
    return {"goals": orchestrator.goals.active()}
