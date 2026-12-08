
OLLAMA_URL = "http://localhost:11434"
CHAT_ENDPOINT = f"{OLLAMA_URL}/api/chat"
DATABASE_NAME = "gateway.db"

MODELS = {
    "qwen2.5-coder:1.5b": {
        "tier": "coder",
        "cost_per_1k": 0.0005,
        "capabilities": [
            "code",
            "debugging",
            "explanation"
        ]
    },
    "llama3.2:3b": {
        "tier": "general",
        "cost_per_1k": 0.0002,
        "capabilities": [
            "general",
            "summarization",
            "reasoning",
            "explanation"
        ]
    }
}

# These lists establish the eligible models for each task.
# The adaptive router will reorder them using performance data.
ROUTES = {
    "code": [
        "qwen2.5-coder:1.5b",
        "llama3.2:3b"
    ],
    "reasoning": [
        "llama3.2:3b",
        "qwen2.5-coder:1.5b"
    ],
    "summarization": [
        "llama3.2:3b",
        "qwen2.5-coder:1.5b"
    ],
    "general": [
        "llama3.2:3b",
        "qwen2.5-coder:1.5b"
    ],

    # Backward-compatible aliases for older task labels.
    "complex": [
        "llama3.2:3b",
        "qwen2.5-coder:1.5b"
    ],
    "simple": [
        "llama3.2:3b",
        "qwen2.5-coder:1.5b"
    ]
}

REQUEST_TIMEOUT = 120.0
DAILY_BUDGET = 0.01
