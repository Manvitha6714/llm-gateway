
import time

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from app.core.config import MODELS, DAILY_BUDGET
from typing import Optional

from app.core.database import (
    log_request,
    get_stats,
    get_cached_response,
    save_cached_response,
    get_daily_spend,
    get_overall_stats,
    create_conversation,
    conversation_exists,
    add_message,
    get_conversations,
    get_conversation,
    delete_conversation
)

from app.services.classifier import classify
from app.services.model_router import select_models
from app.services.ollama_service import call_ollama
from app.services.cache_service import generate_cache_key

router = APIRouter()


class Query(BaseModel):
    prompt: str = Field(min_length=1, max_length=50000)
    temperature: float = Field(default=0.0, ge=0.0, le=2.0)
    conversation_id: Optional[str] = None


class ConversationCreate(BaseModel):
    title: str = Field(default="New Conversation", max_length=200)


# =========================================
# COMPLETE PROMPT
# =========================================

@router.post("/v1/complete")
def complete(q: Query):

    task_type = classify(q.prompt)

    # Validate conversation if one was supplied.
    if q.conversation_id:
        if not conversation_exists(q.conversation_id):
            raise HTTPException(
                status_code=404,
                detail="Conversation not found"
            )

        add_message(
            conversation_id=q.conversation_id,
            role="user",
            content=q.prompt
        )

    cache_key = generate_cache_key(
        q.prompt,
        q.temperature
    )

    cached_result = get_cached_response(cache_key)

    # CACHE HIT
    if cached_result:

        log_request(
            task_type=task_type,
            model=cached_result["model"],
            success=True,
            latency_ms=0,
            prompt_tokens=cached_result["prompt_tokens"],
            completion_tokens=cached_result["completion_tokens"],
            cost=0.0,
            cached=1
        )

        if q.conversation_id:
            add_message(
                conversation_id=q.conversation_id,
                role="assistant",
                content=cached_result["response"],
                model=cached_result["model"],
                metadata={
                    "task_type": task_type,
                    "cached": True,
                    "cost": 0.0
                }
            )

        daily_spend = get_daily_spend()

        return {
            "response": cached_result["response"],
            "task_type": task_type,
            "model_used": cached_result["model"],
            "cached": True,
            "fallbacks_tried": [],
            "latency_ms": 0,
            "prompt_tokens": cached_result["prompt_tokens"],
            "completion_tokens": cached_result["completion_tokens"],
            "total_tokens": (
                cached_result["prompt_tokens"]
                + cached_result["completion_tokens"]
            ),
            "cost": 0.0,
            "daily_spend": daily_spend,
            "daily_budget": DAILY_BUDGET,
            "budget_reached": daily_spend >= DAILY_BUDGET,
            "conversation_id": q.conversation_id
        }

    # CACHE MISS
    daily_spend = get_daily_spend()
    budget_reached = daily_spend >= DAILY_BUDGET

    model_chain = select_models(task_type)

    if budget_reached:
        model_chain = sorted(
            model_chain,
            key=lambda model: MODELS[model]["cost_per_1k"]
        )

    attempts = []

    # MODEL EXECUTION WITH FALLBACK
    for model in model_chain:

        start = time.perf_counter()

        try:
            data = call_ollama(
                model,
                q.prompt,
                q.temperature
            )

            latency = (
                time.perf_counter() - start
            ) * 1000

            prompt_tokens = data.get(
                "prompt_eval_count", 0
            )

            completion_tokens = data.get(
                "eval_count", 0
            )

            cost = (
                (prompt_tokens + completion_tokens) / 1000
                * MODELS[model]["cost_per_1k"]
            )

            answer = data["message"]["content"]

            # LOG SUCCESS
            log_request(
                task_type=task_type,
                model=model,
                success=True,
                latency_ms=latency,
                prompt_tokens=prompt_tokens,
                completion_tokens=completion_tokens,
                cost=cost,
                cached=0
            )

            # SAVE CACHE
            save_cached_response(
                cache_key=cache_key,
                response=answer,
                task_type=task_type,
                model=model,
                prompt_tokens=prompt_tokens,
                completion_tokens=completion_tokens,
                cost=cost
            )

            # SAVE ASSISTANT MESSAGE
            if q.conversation_id:
                add_message(
                    conversation_id=q.conversation_id,
                    role="assistant",
                    content=answer,
                    model=model,
                    metadata={
                        "task_type": task_type,
                        "cached": False,
                        "latency_ms": round(latency, 2),
                        "prompt_tokens": prompt_tokens,
                        "completion_tokens": completion_tokens,
                        "cost": round(cost, 8),
                        "fallbacks_tried": attempts
                    }
                )

            daily_spend = get_daily_spend()

            return {
                "response": answer,
                "task_type": task_type,
                "model_used": model,
                "cached": False,
                "fallbacks_tried": attempts,
                "latency_ms": round(latency, 2),
                "prompt_tokens": prompt_tokens,
                "completion_tokens": completion_tokens,
                "total_tokens": (
                    prompt_tokens + completion_tokens
                ),
                "cost": round(cost, 8),
                "daily_spend": daily_spend,
                "daily_budget": DAILY_BUDGET,
                "budget_reached": daily_spend >= DAILY_BUDGET,
                "conversation_id": q.conversation_id
            }

        except Exception as e:

            latency = (
                time.perf_counter() - start
            ) * 1000

            error_message = str(e)

            log_request(
                task_type=task_type,
                model=model,
                success=False,
                latency_ms=latency,
                error=error_message,
                cached=0
            )

            attempts.append({
                "model": model,
                "error": error_message
            })

    raise HTTPException(
        status_code=502,
        detail={
            "message": "All available models failed",
            "attempts": attempts
        }
    )


# =========================================
# CONVERSATION ENDPOINTS
# =========================================

@router.post("/v1/conversations")
def new_conversation(q: ConversationCreate):
    return create_conversation(q.title)


@router.get("/v1/conversations")
def list_conversations():
    return get_conversations()


@router.get("/v1/conversations/{conversation_id}")
def retrieve_conversation(conversation_id: str):

    conversation = get_conversation(conversation_id)

    if not conversation:
        raise HTTPException(
            status_code=404,
            detail="Conversation not found"
        )

    return conversation


@router.delete("/v1/conversations/{conversation_id}")
def remove_conversation(conversation_id: str):

    deleted = delete_conversation(conversation_id)

    if not deleted:
        raise HTTPException(
            status_code=404,
            detail="Conversation not found"
        )

    return {
        "message": "Conversation deleted successfully",
        "conversation_id": conversation_id
    }


# =========================================
# ANALYTICS
# =========================================

@router.get("/v1/stats")
def stats():
    return get_stats()


@router.get("/v1/analytics")
def analytics():
    return {
        "overall": get_overall_stats(),
        "model_performance": get_stats(),
        "daily_spend": get_daily_spend(),
        "daily_budget": DAILY_BUDGET
    }
