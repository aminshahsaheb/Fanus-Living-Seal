import logging
import re
import time

from fastapi import APIRouter, Depends, HTTPException

from fanus.adapters.groq_adapter import GroqAdapter, configured_model, describe_error, list_models
from fanus.api.auth import verify_api_key

router = APIRouter(prefix="/llm", tags=["llm"], dependencies=[Depends(verify_api_key)])
MODEL_ID = re.compile(r"^[A-Za-z0-9][\w./:-]{0,99}$")      # real ids look like groq/compound or meta-llama/llama-4-scout-17b-16e-instruct


@router.get("/models")
def models():
    """The model ids the server's key can use, asked from the server's own network (a developer's machine may be blocked by the provider)."""
    try:
        return {"ok": True, "models": list_models(), "error": None}
    except Exception as error:
        logging.getLogger("fanus.llm").warning("LLM model listing failed: %s", describe_error(error))
        return {"ok": False, "models": [], "error": type(error).__name__}


@router.post("/check")
def check(model: str | None = None):
    """One real, tiny call to the model: is the key valid and is the model available? `model` tries a named model without a redeploy.
    The error CLASS is returned, never its text."""
    if model is not None and (not MODEL_ID.match(model) or ".." in model):
        raise HTTPException(status_code=422, detail="that does not look like a model id")
    started = time.time()
    adapter = GroqAdapter()
    if model:
        adapter.model = model
    error_name = None
    try:
        adapter.generate("Reply with the single word ok.", "ping")
    except Exception as error:
        logging.getLogger("fanus.llm").warning("LLM check failed: %s", describe_error(error))
        error_name = type(error).__name__
    return {"ok": error_name is None, "model": adapter.model if model else configured_model(), "error": error_name, "latency_s": round(time.time() - started, 2)}
