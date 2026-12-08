
import re


TASK_HINTS = {
    "code": {
        "strong": [
            "write code",
            "debug this",
            "fix this bug",
            "implement a function",
            "write a program",
            "code in python",
            "code in javascript",
            "stack trace",
            "syntax error",
            "runtime error"
        ],
        "normal": [
            "python",
            "javascript",
            "programming",
            "function",
            "class ",
            "def ",
            "compile",
            "debug",
            "algorithm",
            "leetcode",
            "api endpoint",
            "sql query"
        ]
    },

    "summarization": {
        "strong": [
            "summarize this",
            "give me a summary",
            "summarise this",
            "key takeaways",
            "main points",
            "summarize the following"
        ],
        "normal": [
            "summary",
            "summarize",
            "summarise",
            "shorten this",
            "in brief",
            "condense",
            "extract the main points"
        ]
    },

    "reasoning": {
        "strong": [
            "compare and evaluate",
            "analyze in detail",
            "step by step reasoning",
            "design an architecture",
            "evaluate the tradeoffs",
            "explain why",
            "solve this complex problem"
        ],
        "normal": [
            "analyze",
            "analyse",
            "compare",
            "evaluate",
            "reason",
            "architecture",
            "trade-off",
            "tradeoff",
            "optimize",
            "optimise",
            "derive",
            "prove",
            "why does",
            "how does"
        ]
    }
}


def _contains_phrase(text, phrase):
    return phrase in text


def classify_with_details(prompt):
    text = prompt.lower().strip()

    scores = {
        "code": 0,
        "reasoning": 0,
        "summarization": 0
    }

    matched_hints = {
        "code": [],
        "reasoning": [],
        "summarization": []
    }

    for task, groups in TASK_HINTS.items():

        for phrase in groups["strong"]:
            if _contains_phrase(text, phrase):
                scores[task] += 3
                matched_hints[task].append(phrase)

        for phrase in groups["normal"]:
            if _contains_phrase(text, phrase):
                scores[task] += 1
                matched_hints[task].append(phrase)

    # Code-related syntax is a strong indicator.
    if re.search(r"```|^\s*def\s+\w+|^\s*class\s+\w+", prompt, re.MULTILINE):
        scores["code"] += 3
        matched_hints["code"].append("code syntax detected")

    # Longer prompts with no specific category are often more involved.
    if len(text) > 1200 and max(scores.values()) == 0:
        scores["reasoning"] += 1
        matched_hints["reasoning"].append("long prompt")

    best_task = max(scores, key=scores.get)
    best_score = scores[best_task]

    if best_score == 0:
        task_type = "general"
        reason = "No strong task-specific indicators found."
        confidence = 0.50
    else:
        task_type = best_task
        reason = "Matched: " + ", ".join(matched_hints[best_task])

        total_score = sum(scores.values())
        confidence = best_score / total_score if total_score else 0.50

        # A small margin means the prompt may contain multiple task types.
        sorted_scores = sorted(scores.values(), reverse=True)
        if len(sorted_scores) > 1 and sorted_scores[0] == sorted_scores[1]:
            confidence = min(confidence, 0.60)

    return {
        "task_type": task_type,
        "confidence": round(confidence, 2),
        "reason": reason,
        "scores": scores
    }


def classify(prompt):
    """
    Backward-compatible function.
    Existing API code can continue calling classify(prompt).
    """
    return classify_with_details(prompt)["task_type"]
