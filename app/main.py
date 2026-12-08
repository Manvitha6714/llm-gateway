
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.core.database import init_db
from app.api.routes import router

app = FastAPI(
    title="MindPilot",
    description="Intelligent Multi-Model LLM Gateway",
    version="1.0.0"
)

# Allow the React frontend to communicate with FastAPI
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173"
    ],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("startup")
def startup():
    init_db()


@app.get("/")
def home():
    return {
        "message": "Welcome to MindPilot",
        "status": "running",
        "available_models": [
            "qwen2.5-coder:1.5b",
            "llama3.2:3b"
        ]
    }


@app.get("/health")
def health():
    return {"status": "healthy", "service": "MindPilot"}


app.include_router(router)
