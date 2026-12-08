import time, sqlite3, hashlib
import httpx
from fastapi import FastAPI, HTTPException, Header
from pydantic import BaseModel

OLLAMA_URL = "http://localhost:11434/api/chat"

# ---------- config ----------
# Virtual prices per 1K tokens (local models are free; this mimics cloud pricing).
MODELS = {
    "llama3.2:3b":        {"tier": "cheap", "cost_per_1k": 0.0002},
    "qwen2.5-coder:1.5b": {"tier": "coder", "cost_per_1k": 0.0008},
}

ROUTES = {
    "code":    ["qwen2.5-coder:1.5b", "llama3.2:3b"],
    "complex": ["llama3.2:3b", "qwen2.5-coder:1.5b"],
    "simple":  ["llama3.2:3b", "qwen2.5-coder:1.5b"],
}

CHEAPEST = min(MODELS, key=lambda m: MODELS[m]["cost_per_1k"])

# api key -> daily budget (virtual dollars). Kept tiny so you can hit limits while testing.
API_KEYS = {
    "dev-key":  0.01,
    "free-key": 0.002,
}
SOFT_LIMIT = 0.8   # above 80% of budget -> only the cheapest model is allowed

app = FastAPI(title="LLM Gateway")

# ---------- storage ----------
db = sqlite3.connect("gateway.db", check_same_thread=False)
db.execute("""CREATE TABLE IF NOT EXISTS requests (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    ts REAL, api_key TEXT, task_type TEXT, model TEXT, success INTEGER,
    latency_ms REAL, prompt_tokens INTEGER, completion_tokens INTEGER,
    cost REAL, cached INTEGER DEFAULT 0, error TEXT)""")
db.execute("""CREATE TABLE IF NOT EXISTS cache (
    key TEXT PRIMARY KEY,
    response TEXT, task_type TEXT, model TEXT, created REAL)""")
db.commit()


def log(api_key, task_type, model, success, latency_ms,
        pt=0, ct=0, cost=0.0, cached=False, error=None):
    db.execute(
        "INSERT INTO requests (ts,api_key,task_type,model,success,latency_ms,"
        "prompt_tokens,completion_tokens,cost,cached,error) VALUES (?,?,?,?,?,?,?,?,?,?,?)",
        (time.time(), api_key, task_type, model, int(success), latency_ms,
         pt, ct, cost, int(cached), error))
    db.commit()


# ---------- classifier (rule-based for now) ----------
CODE_HINTS = ["code", "bug", "function", "error", "python", "javascript",
              "class ", "def ", "compile", "stack trace", "```"]
COMPLEX_HINTS = ["analyze", "compare", "design", "architecture", "step by step",
                 "explain why", "trade-off", "optimize"]


def classify(prompt: str) -> str:
    p = prompt.lower()
    if any(h in p for h in CODE_HINTS):
        return "code"
    if len(p) > 600 or any(h in p for h in COMPLEX_HINTS):
        return "complex"
    return "simple"


# ---------- cache ----------
def cache_key(prompt: str) -> str:
    return hashlib.sha256(prompt.strip().encode()).hexdigest()


def cache_get(key: str):
    return db.execute(
        "SELECT response, task_type, model FROM cache WHERE key=?", (key,)).fetchone()


def cache_put(key, response, task_type, model):
    db.execute("INSERT OR REPLACE INTO cache VALUES (?,?,?,?,?)",
               (key, response, task_type, model, time.time()))
    db.commit()


# ---------- budget ----------
def daily_spend(api_key: str) -> float:
    midnight = time.mktime(time.strptime(time.strftime("%Y-%m-%d"), "%Y-%m-%d"))
    row = db.execute("SELECT COALESCE(SUM(cost),0) FROM requests WHERE api_key=? AND ts>=?",
                     (api_key, midnight)).fetchone()
    return row[0]


# ---------- model call ----------
def call_ollama(model: str, prompt: str, temperature: float, timeout: float = 120.0) -> dict:
    r = httpx.post(OLLAMA_URL, timeout=timeout, json={
        "model": model,
        "messages": [{"role": "user", "content": prompt}],
        "stream": False,
        "options": {"temperature": temperature},
    })
    r.raise_for_status()
    return r.json()


# ---------- API ----------
class Query(BaseModel):
    prompt: str
    temperature: float = 0.0     # 0 = deterministic -> safe to cache
    use_cache: bool = True


@app.post("/v1/complete")
def complete(q: Query, x_api_key: str = Header(default="dev-key")):
    # 1. auth
    if x_api_key not in API_KEYS:
        raise HTTPException(401, "Unknown API key")

    task_type = classify(q.prompt)

    # 2. cache (only deterministic requests)
    cacheable = q.use_cache and q.temperature == 0
    key = cache_key(q.prompt)
    if cacheable:
        hit = cache_get(key)
        if hit:
            log(x_api_key, task_type, "cache", True, 0, cost=0.0, cached=True)
            return {
                "response": hit[0], "task_type": hit[1], "model_used": hit[2],
                "cached": True, "latency_ms": 0, "tokens": 0, "cost": 0.0,
            }

    # 3. budget
    limit = API_KEYS[x_api_key]
    spent = daily_spend(x_api_key)
    if spent >= limit:
        raise HTTPException(429, detail={
            "message": "Daily budget exhausted",
            "spent": round(spent, 6), "limit": limit})

    chain = ROUTES[task_type]
    budget_mode = "normal"
    if spent >= limit * SOFT_LIMIT:
        chain = [CHEAPEST]
        budget_mode = "downgraded_to_cheapest"

    # 4. execute with fallback
    attempts = []
    for model in chain:
        start = time.time()
        try:
            data = call_ollama(model, q.prompt, q.temperature)
            latency = (time.time() - start) * 1000
            pt, ct = data.get("prompt_eval_count", 0), data.get("eval_count", 0)
            cost = (pt + ct) / 1000 * MODELS[model]["cost_per_1k"]
            text = data["message"]["content"]
            log(x_api_key, task_type, model, True, latency, pt, ct, cost)
            if cacheable:
                cache_put(key, text, task_type, model)
            return {
                "response": text, "task_type": task_type, "model_used": model,
                "cached": False, "budget_mode": budget_mode,
                "fallbacks_tried": attempts, "latency_ms": round(latency),
                "tokens": pt + ct, "cost": round(cost, 6),
                "budget_remaining": round(limit - spent - cost, 6),
            }
        except Exception as e:
            latency = (time.time() - start) * 1000
            log(x_api_key, task_type, model, False, latency, error=str(e))
            attempts.append({"model": model, "error": str(e)})

    raise HTTPException(502, detail={"message": "All models failed", "attempts": attempts})


@app.get("/v1/stats")
def stats():
    rows = db.execute("""SELECT model, COUNT(*), SUM(success), AVG(latency_ms), SUM(cost)
                         FROM requests GROUP BY model""").fetchall()
    return [{"model": m, "requests": n, "successes": s, "avg_latency_ms": round(l or 0),
             "total_cost": round(c or 0, 6)} for m, n, s, l, c in rows]


@app.get("/v1/budget")
def budget(x_api_key: str = Header(default="dev-key")):
    if x_api_key not in API_KEYS:
        raise HTTPException(401, "Unknown API key")
    spent = daily_spend(x_api_key)
    return {"api_key": x_api_key, "limit": API_KEYS[x_api_key],
            "spent_today": round(spent, 6),
            "remaining": round(API_KEYS[x_api_key] - spent, 6)}