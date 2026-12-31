"""FastAPI tool-calling agent: Ollama LLM + the Part 1 churn prediction API."""
from __future__ import annotations

from collections import OrderedDict
from hashlib import sha256
import json
import logging
import os
import time
from typing import Any

import requests
from fastapi import FastAPI, HTTPException, Response
from pydantic import BaseModel, Field, ValidationError
from prometheus_client import CONTENT_TYPE_LATEST, Counter, Histogram, generate_latest
from opentelemetry import trace

from evaluation.guardrails import check_input
from agent.tracing import tracer

logging.basicConfig(level=os.getenv("LOG_LEVEL", "INFO"))
logger = logging.getLogger("ai381.agent")

OLLAMA_BASE_URL = os.getenv("OLLAMA_BASE_URL", "http://host.minikube.internal:11434").rstrip("/")
OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "qwen2.5:3b")
PART1_PREDICT_URL = os.getenv(
    "PART1_PREDICT_URL", "http://churn-api.churn.svc.cluster.local/predict"
)
OLLAMA_TIMEOUT_SECONDS = int(os.getenv("OLLAMA_TIMEOUT_SECONDS", "180"))
CACHE_TTL_SECONDS = int(os.getenv("CACHE_TTL_SECONDS", "120"))
CACHE_MAX_ITEMS = int(os.getenv("CACHE_MAX_ITEMS", "128"))

REQUESTS = Counter("llm_agent_requests", "Agent requests", ["status"])
REQUEST_DURATION = Histogram(
    "llm_agent_request_duration_seconds", "Agent end-to-end request duration",
    buckets=(0.1, 0.25, 0.5, 1, 2.5, 5, 10, 20, 30, 60, 120, 180),
)
PROMPT_TOKENS = Counter("llm_agent_prompt_tokens", "Prompt tokens reported by Ollama")
COMPLETION_TOKENS = Counter("llm_agent_completion_tokens", "Completion tokens reported by Ollama")
TOOL_CALLS = Counter("llm_agent_tool_calls", "Part 1 tool calls", ["tool", "status"])
CACHE_HITS = Counter("llm_agent_cache_hits", "Responses served from the in-memory cache")
GUARDRAIL_BLOCKS = Counter("llm_agent_guardrail_blocks", "Requests blocked by input guardrails", ["category"])


class CustomerFeatures(BaseModel):
    tenure_months: int = Field(ge=0, le=120)
    monthly_charges: float = Field(gt=0, le=1000)
    contract: str = Field(pattern="^(month-to-month|one-year|two-year)$")
    internet_service: str = Field(pattern="^(dsl|fiber|none)$")
    support_calls: int = Field(ge=0, le=50)


class AgentRequest(BaseModel):
    message: str = Field(min_length=1, max_length=4000)
    use_cache: bool = True


app = FastAPI(title="AI381 Part 2 LLM Agent", version="1.0.0")
_RESPONSE_CACHE: OrderedDict[str, tuple[float, dict[str, Any]]] = OrderedDict()

SYSTEM_PROMPT = (
    "You are an assistant for a customer churn MLOps demonstration. "
    "Answer in the same language as the user, including Arabic when appropriate. "
    "You have a predict_churn tool connected to the project's real Part 1 model. "
    "When a user asks for a customer's churn probability, call predict_churn only "
    "after all five required customer fields are available. Never invent customer values "
    "or prediction results. If fields are missing, ask for the missing fields. "
    "When the tool returns a result, explain the probability and model version plainly. "
    "For general questions, answer briefly without calling the tool."
)

TOOLS = [{
    "type": "function",
    "function": {
        "name": "predict_churn",
        "description": "Call the real Part 1 FastAPI model to obtain a customer's churn probability.",
        "parameters": {
            "type": "object",
            "properties": {
                "tenure_months": {"type": "integer", "minimum": 0, "maximum": 120},
                "monthly_charges": {"type": "number", "exclusiveMinimum": 0, "maximum": 1000},
                "contract": {"type": "string", "enum": ["month-to-month", "one-year", "two-year"]},
                "internet_service": {"type": "string", "enum": ["dsl", "fiber", "none"]},
                "support_calls": {"type": "integer", "minimum": 0, "maximum": 50}
            },
            "required": ["tenure_months", "monthly_charges", "contract", "internet_service", "support_calls"]
        }
    }
}]


def cache_key(message: str) -> str:
    """Hash the prompt so cache keys never store the raw user message."""
    normalized = " ".join(message.casefold().split())
    return sha256(normalized.encode("utf-8")).hexdigest()


def _cache_get(key: str) -> dict[str, Any] | None:
    item = _RESPONSE_CACHE.get(key)
    if item is None:
        return None
    created_at, payload = item
    if time.time() - created_at > CACHE_TTL_SECONDS:
        _RESPONSE_CACHE.pop(key, None)
        return None
    _RESPONSE_CACHE.move_to_end(key)
    return dict(payload)


def _cache_put(key: str, payload: dict[str, Any]) -> None:
    _RESPONSE_CACHE[key] = (time.time(), dict(payload))
    _RESPONSE_CACHE.move_to_end(key)
    while len(_RESPONSE_CACHE) > CACHE_MAX_ITEMS:
        _RESPONSE_CACHE.popitem(last=False)


def call_part1_predict(arguments: dict[str, Any]) -> dict[str, Any]:
    """Validate tool arguments and call the existing Part 1 /predict endpoint."""
    customer = CustomerFeatures.model_validate(arguments)
    with tracer.start_as_current_span("tool.part1.predict") as span:
        span.set_attribute("tool.name", "predict_churn")
        try:
            response = requests.post(
                PART1_PREDICT_URL, json=customer.model_dump(), timeout=(5, 20)
            )
            response.raise_for_status()
            result = response.json()
            if "churn_probability" not in result or "model_version" not in result:
                raise ValueError("Part 1 response is missing required prediction fields")
            span.set_attribute("tool.status", "success")
            TOOL_CALLS.labels("predict_churn", "success").inc()
            return result
        except Exception as exc:
            span.set_attribute("tool.status", "error")
            span.record_exception(exc)
            TOOL_CALLS.labels("predict_churn", "error").inc()
            raise


def _ollama_chat(messages: list[dict[str, Any]]) -> dict[str, Any]:
    with tracer.start_as_current_span("llm.ollama.chat") as span:
        span.set_attribute("llm.system", "ollama")
        span.set_attribute("llm.request.model", OLLAMA_MODEL)
        response = requests.post(
            f"{OLLAMA_BASE_URL}/api/chat",
            json={
                "model": OLLAMA_MODEL,
                "messages": messages,
                "tools": TOOLS,
                "stream": False,
                "options": {"temperature": 0.1, "num_predict": 384}
            },
            timeout=(5, OLLAMA_TIMEOUT_SECONDS),
        )
        response.raise_for_status()
        data = response.json()
        prompt_count = int(data.get("prompt_eval_count") or 0)
        completion_count = int(data.get("eval_count") or 0)
        PROMPT_TOKENS.inc(prompt_count)
        COMPLETION_TOKENS.inc(completion_count)
        span.set_attribute("llm.usage.prompt_tokens", prompt_count)
        span.set_attribute("llm.usage.completion_tokens", completion_count)
        return data


@app.middleware("http")
async def record_http_metrics(request, call_next):
    started = time.perf_counter()
    status = "500"
    try:
        response = await call_next(request)
        status = str(response.status_code)
        return response
    finally:
        if request.url.path != "/metrics":
            REQUESTS.labels(status).inc()
            REQUEST_DURATION.observe(time.perf_counter() - started)


@app.get("/health")
def health():
    return {"status": "ok", "model": OLLAMA_MODEL, "service": "ai381-agent"}


@app.get("/ready")
def ready():
    """Readiness checks for both the LLM server and the Part 1 tool."""
    try:
        llm = requests.get(f"{OLLAMA_BASE_URL}/api/tags", timeout=3)
        llm.raise_for_status()
        part1 = requests.get(PART1_PREDICT_URL.rsplit("/predict", 1)[0] + "/health", timeout=3)
        part1.raise_for_status()
        return {"status": "ready", "ollama": "reachable", "part1": "reachable"}
    except requests.RequestException as exc:
        raise HTTPException(status_code=503, detail="A required upstream service is unavailable") from exc


@app.get("/metrics")
def metrics():
    return Response(generate_latest(), media_type=CONTENT_TYPE_LATEST)


@app.post("/agent")
def run_agent(request: AgentRequest):
    guardrail = check_input(request.message)
    if not guardrail.allowed:
        GUARDRAIL_BLOCKS.labels(guardrail.category or "invalid_input").inc()
        logger.warning("request blocked by guardrail category=%s", guardrail.category)
        raise HTTPException(status_code=422, detail={"reason": guardrail.reason, "category": guardrail.category})

    key = cache_key(request.message)
    if request.use_cache:
        cached = _cache_get(key)
        if cached is not None:
            with tracer.start_as_current_span("agent.request.cache") as cache_span:
                CACHE_HITS.inc()
                cache_span.set_attribute("agent.cache_hit", True)
                context = trace.get_current_span().get_span_context()
                cached["cache_hit"] = True
                # No LLM tokens are consumed on a cache hit; keep FinOps counters honest.
                cached["usage"] = {"prompt_tokens": 0, "completion_tokens": 0}
                cached["trace_id"] = format(context.trace_id, "032x") if context.is_valid else None
                return cached

    with tracer.start_as_current_span("agent.request") as root_span:
        root_span.set_attribute("agent.model", OLLAMA_MODEL)
        prompt_tokens = 0
        completion_tokens = 0
        messages: list[dict[str, Any]] = [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": request.message}
        ]
        try:
            first = _ollama_chat(messages)
            prompt_tokens += int(first.get("prompt_eval_count") or 0)
            completion_tokens += int(first.get("eval_count") or 0)
            assistant_message = first.get("message") or {}
            tool_calls = assistant_message.get("tool_calls") or []
            tool_results: list[dict[str, Any]] = []

            if tool_calls:
                messages.append(assistant_message)
                for call in tool_calls:
                    function = call.get("function") or {}
                    if function.get("name") != "predict_churn":
                        raise ValueError("The model requested an unsupported tool")
                    arguments = function.get("arguments") or {}
                    if isinstance(arguments, str):
                        arguments = json.loads(arguments)
                    result = call_part1_predict(arguments)
                    tool_results.append(result)
                    messages.append({
                        "role": "tool",
                        "tool_name": "predict_churn",
                        "content": json.dumps(result, ensure_ascii=False)
                    })
                final = _ollama_chat(messages)
                prompt_tokens += int(final.get("prompt_eval_count") or 0)
                completion_tokens += int(final.get("eval_count") or 0)
                answer = (final.get("message") or {}).get("content", "")
            else:
                answer = assistant_message.get("content", "")

            context = trace.get_current_span().get_span_context()
            trace_id = format(context.trace_id, "032x") if context.is_valid else None
            payload = {
                "answer": answer or "I could not generate an answer. Please try again.",
                "tool_called": bool(tool_results),
                "tool_result": tool_results[0] if tool_results else None,
                "usage": {"prompt_tokens": prompt_tokens, "completion_tokens": completion_tokens},
                "cache_hit": False,
                "trace_id": trace_id
            }
            root_span.set_attribute("agent.tool_called", bool(tool_results))
            if request.use_cache and not tool_results:
                _cache_put(key, payload)
            return payload
        except (requests.RequestException, ValueError, ValidationError, json.JSONDecodeError) as exc:
            root_span.record_exception(exc)
            logger.error("agent request failed: %s", type(exc).__name__)
            raise HTTPException(status_code=502, detail="The LLM or prediction tool request failed") from exc
