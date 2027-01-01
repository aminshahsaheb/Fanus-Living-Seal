import logging
from fastapi import APIRouter, Request
from pydantic import BaseModel
import json
from collections import defaultdict

from fastapi import HTTPException
from pydantic import Field
import time

router = APIRouter(prefix="/demo", tags=["demo"])

# Simple rate limiter: 10 requests per IP per hour
rate_store = defaultdict(list)
RATE_LIMIT = 10
WINDOW = 3600
MAX_TRACKED = 10000
LIMITS = {"prompt": 4000, "response": 8000, "context": 8000}


async def read_verify_body(request):
    """Any content type is accepted (browsers often post JSON as text/plain); the shape and the size are checked (F-87)."""
    try:
        data = json.loads(await request.body() or b"{}")
    except (ValueError, RecursionError):
        raise HTTPException(status_code=422, detail="the body must be a JSON object")
    if not isinstance(data, dict):
        raise HTTPException(status_code=422, detail="the body must be a JSON object")
    fields = {}
    for name, limit in LIMITS.items():
        value = data.get(name) or ""
        if not isinstance(value, str) or len(value) > limit:
            raise HTTPException(status_code=422, detail=f"{name} must be text of at most {limit} characters")
        fields[name] = value
    return fields

def check_rate_limit(ip: str) -> bool:
    now = time.time()
    if len(rate_store) >= MAX_TRACKED:      # F-87: forget addresses with nothing left in the window
        for key in [key for key, seen in rate_store.items() if not seen or now - seen[-1] >= WINDOW]:
            del rate_store[key]
    rate_store[ip] = [t for t in rate_store[ip] if now - t < WINDOW]
    if len(rate_store[ip]) >= RATE_LIMIT:
        return False
    rate_store[ip].append(now)
    return True

class DemoRequest(BaseModel):
    message: str = Field(max_length=4000)

@router.post("/chat")
async def demo_chat(req: DemoRequest, request: Request):
    import os
    from fanus.core.identity import FanusIdentity
    from fanus.runtime.loop import FanusLoop
    from fanus.adapters.groq_adapter import GroqAdapter, LLM_UNAVAILABLE_MESSAGE, describe_error
    from fanus.memory.recall import build_context_block, memory_prompt_enabled, relevant_items
    from fanus.memory.pipeline import MemoryPipeline
    from fanus.adapters.knowledge_gateway import KnowledgeGateway
    from fanus.cognitive.guardian_pipeline import run_guardians

    ip = request.client.host
    if not check_rate_limit(ip):
        return {
            "response": "Rate limit reached. Max 10 demo requests per hour.",
            "mode": "stable_core_state",
            "stability": 1.0,
            "negar": False,
            "hayrat_score": 0.0,
            "fi_score": 0,
            "sources": 0,
            "rate_limited": True
        }

    llm = GroqAdapter(os.environ.get("GROQ_API_KEY", ""))
    loop = FanusLoop()
    memory = MemoryPipeline(persist=False)  # public, anonymous input must never reach persisted memory
    gateway = KnowledgeGateway()
    # guardians unified via fanus.cognitive.guardian_pipeline

    memory.process(req.message, "user", 1.0)
    knowledge = gateway.quick_search(req.message)
    # F-38: removed loop._tick() here — it added a ~155ms delay per
    # request while its return value was always discarded anyway (the
    # cognitive loop's tick is meant for the standalone runtime process,
    # not per-HTTP-request). identity.evaluate() alone gives the same data.
    identity = loop.identity.evaluate()
    system_prompt = FanusIdentity().system_prompt()
    enriched = system_prompt + " [sources: " + str(knowledge["total_results"]) + "]"
    items = relevant_items(req.message, knowledge.get("items", [])) if memory_prompt_enabled() else []      # an anonymous visitor has no stored memory, only sources
    block = build_context_block([], items)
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
    hayrat = {"hayrat_score": guardians["hayrat_score"], "arrogance_detected": guardians["arrogance"], "uncertainty_required": guardians["uncertainty_required"]}
    fi = {"Fi_score": guardians["fi_score"], "Fi_type": guardians["fi_type"]}

    return {
        "response": response,
        "llm_error": llm_error,
        "mode": identity["mode"],
        "stability": identity["stability"],
        "negar": guardians["negar"],
        "hayrat_score": hayrat["hayrat_score"],
        "arrogance": hayrat["arrogance_detected"],
        "fi_score": fi["Fi_score"],
        "fi_type": fi["Fi_type"],
        "sources": knowledge["total_results"],
        "sources_shown": len(items),
        "rate_limited": False
    }

@router.post("/verify")
async def demo_verify(request: Request):
    data = await read_verify_body(request)
    ip = request.client.host
    if not check_rate_limit(ip):
        return {"error": "Rate limit reached. Max 10 demo requests per hour.", "rate_limited": True}
    from fanus.audit.audit_engine import AuditEngine
    audit = AuditEngine()
    result = audit.verify(
        data.get("prompt", ""),
        data.get("response", ""),
        data.get("context", "")
    )
    result["rate_limited"] = False
    return result

@router.post("/verify/deep")
async def demo_verify_deep(request: Request):
    data = await read_verify_body(request)
    ip = request.client.host
    if not check_rate_limit(ip):
        return {"error": "Rate limit reached. Max 10 demo requests per hour.", "rate_limited": True}
    from fanus.audit.audit_engine import AuditEngine
    from fanus.adapters.knowledge_gateway import KnowledgeGateway
    audit = AuditEngine()
    gateway = KnowledgeGateway()
    knowledge = gateway.search_all(data.get("prompt", ""), limit=3)
    sources_text = ""
    for source, items in knowledge.items():
        if isinstance(items, list) and items:
            sources_text += items[0].get("title", "") + " "
    result = audit.verify(data.get("prompt", ""), data.get("response", ""), sources_text)
    result["deep"] = True
    result["knowledge_sources"] = knowledge
    result["rate_limited"] = False
    return result

@router.get("/status")
async def demo_status():
    from fanus.cognitive.identity_kernel import IdentityKernel
    ik = IdentityKernel()
    identity = ik.evaluate()
    return {
        "name": "Fanus",
        "version": "1.0.0",
        "status": "alive",
        "mode": identity["mode"],
        "stability": identity["stability"]
    }
