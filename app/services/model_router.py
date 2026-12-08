
from app.core.config import MODELS, ROUTES
from app.core.database import get_model_routing_metrics


def _get_model_history(metrics, model, task_type):
    model_metrics = metrics.get(model, {})

    # Prefer task-specific history when available.
    if task_type in model_metrics:
        return model_metrics[task_type]

    # Otherwise aggregate the model's historical performance.
    total_requests = 0
    successes = 0
    latency_total = 0.0
    latency_count = 0

    for item in model_metrics.values():
        requests = item["requests"]
        total_requests += requests
        successes += item["successes"]

        if item["avg_latency_ms"] > 0 and item["successes"] > 0:
            latency_total += (
                item["avg_latency_ms"] * item["successes"]
            )
            latency_count += item["successes"]

    return {
        "requests": total_requests,
        "successes": successes,
        "success_rate": (
            successes / total_requests
            if total_requests else 0.5
        ),
        "avg_latency_ms": (
            latency_total / latency_count
            if latency_count else 0
        ),
        "avg_cost": 0
    }


def select_models(task_type):
    """
    Dynamically rank eligible models.

    Returns an ordered list of model names.
    The first model is the preferred choice.
    Remaining models are fallback candidates.
    """

    candidates = ROUTES.get(
        task_type,
        ROUTES["general"]
    )

    metrics = get_model_routing_metrics()

    model_data = []

    for model in candidates:
        if model not in MODELS:
            continue

        history = _get_model_history(
            metrics,
            model,
            task_type
        )

        capabilities = MODELS[model]["capabilities"]

        capability_score = (
            1.0 if task_type in capabilities else 0.0
        )

        # Cold-start models receive a neutral reliability score.
        reliability_score = (
            history["success_rate"]
            if history["requests"] > 0
            else 0.5
        )

        model_data.append({
            "model": model,
            "capability": capability_score,
            "reliability": reliability_score,
            "latency": history["avg_latency_ms"],
            "cost": MODELS[model]["cost_per_1k"]
        })

    if not model_data:
        return []

    latencies = [
        item["latency"]
        for item in model_data
        if item["latency"] > 0
    ]

    costs = [item["cost"] for item in model_data]

    min_latency = min(latencies) if latencies else 0
    max_latency = max(latencies) if latencies else 0

    min_cost = min(costs)
    max_cost = max(costs)

    for item in model_data:

        # Lower latency receives a higher score.
        if item["latency"] <= 0 or max_latency == min_latency:
            latency_score = 0.5
        else:
            latency_score = (
                (max_latency - item["latency"])
                / (max_latency - min_latency)
            )

        # Lower simulated cost receives a higher score.
        if max_cost == min_cost:
            cost_score = 0.5
        else:
            cost_score = (
                (max_cost - item["cost"])
                / (max_cost - min_cost)
            )

        item["score"] = (
            0.55 * item["capability"]
            + 0.20 * item["reliability"]
            + 0.15 * latency_score
            + 0.10 * cost_score
        )

    ranked_models = sorted(
        model_data,
        key=lambda item: item["score"],
        reverse=True
    )

    return [
        item["model"]
        for item in ranked_models
    ]
