# MindPilot – Intelligent Multi-LLM Gateway

An intelligent gateway that connects multiple Large Language Models (LLMs) through a unified API, intelligently selects models based on task requirements and performance, and provides caching, fallback handling, budget-aware routing, and performance analytics.

## Overview

MindPilot is designed to simplify how applications interact with multiple LLMs.

Instead of integrating each model separately, developers can send requests to a single gateway. MindPilot classifies incoming prompts, selects an appropriate model, handles model failures, caches repeated requests, and monitors performance.

The platform currently integrates locally hosted models through **Ollama**.

## Key Features

### 1. Intelligent Task Classification
- Automatically identifies incoming requests as coding, reasoning, summarization, or general queries.
- Uses keyword- and phrase-based classification with confidence information.
- Helps identify suitable models for different tasks.

### 2. Adaptive Model Routing
- Dynamically selects models based on task requirements.
- Considers model capabilities, historical success rates, response latency, and simulated costs.
- Supports configurable model routing and fallback chains.

### 3. Automatic Model Fallback
- Automatically attempts an alternative model when the selected model fails.
- Records failed attempts and model execution details.
- Improves request reliability.

### 4. SHA-256-Based Response Caching
- Generates deterministic cache keys using prompt and temperature.
- Stores generated responses in SQLite.
- Retrieves previously generated responses for matching requests.
- Reduces redundant model inference and response latency.

### 5. Budget-Aware Routing
- Assigns virtual pricing to models based on token consumption.
- Tracks daily simulated spending.
- Reorders candidate models based on cost when the configured budget threshold is reached.
- Supports experimentation with cost-efficient model selection.

### 6. Performance Monitoring and Analytics
- Tracks total requests, successful requests, and failures.
- Monitors model usage and average response latency.
- Tracks prompt tokens and completion tokens.
- Calculates cache hit rate and simulated costs.
- Provides model-level performance analytics.

### 7. Conversation History
- Creates and manages conversations.
- Persists user prompts and model responses in SQLite.
- Allows users to reopen previous conversations.
- Supports conversation deletion.

### 8. Interactive AI Playground
- Provides a chat-based interface for testing LLM requests.
- Displays generated responses and execution metadata.
- Supports Markdown rendering and code copying.
- Includes temperature controls and conversation management.

## System Architecture

```text
                 User / Developer
                        |
                        v
              React Frontend
             Dashboard / Playground
                        |
                        v
                 FastAPI Gateway
                        |
              +---------+---------+
              |                   |
              v                   v
        Task Classifier      Cache Service
              |                   |
              +---------+---------+
                        |
                        v
                Adaptive Model Router
                        |
             +----------+----------+
             |                     |
             v                     v
        Qwen 2.5 Coder         Llama 3.2
             |                     |
             +----------+----------+
                        |
                 Automatic Fallback
                        |
                        v
                 Response Processing
                        |
             +----------+----------+
             |                     |
             v                     v
         SQLite DB             Analytics
      Conversations          Performance
      Request Logs            Monitoring
      Cached Responses
```

## Technology Stack

| Category | Technologies |
|---|---|
| Backend | Python, FastAPI |
| Frontend | React.js, Vite, JavaScript |
| Database | SQLite |
| LLM Runtime | Ollama |
| Language Models | Qwen 2.5 Coder 1.5B, Llama 3.2 3B |
| API Communication | REST API, HTTPX, Axios |
| Data Visualization | Recharts |
| Caching | SHA-256 |
| Response Rendering | React Markdown, Remark GFM |

## Models Integrated

| Model | Primary Use |
|---|---|
| Qwen 2.5 Coder 1.5B | Coding and debugging tasks |
| Llama 3.2 3B | General queries, reasoning, and summarization |

Models are hosted locally using Ollama.

## Project Structure

```text
llm-gateway/
│
├── app/
│   ├── main.py
│   │
│   ├── core/
│   │   ├── config.py
│   │   └── database.py
│   │
│   ├── services/
│   │   ├── classifier.py
│   │   ├── model_router.py
│   │   ├── ollama_service.py
│   │   └── cache_service.py
│   │
│   └── api/
│       └── routes.py
│
├── frontend/
│   ├── src/
│   │   ├── components/
│   │   │   └── Playground.jsx
│   │   ├── services/
│   │   │   └── api.js
│   │   ├── App.jsx
│   │   ├── App.css
│   │   └── main.jsx
│   │
│   └── package.json
│
├── tests/
├── requirements.txt
├── README.md
└── .gitignore
```

## Installation and Setup

### Prerequisites

Install the following:

- Python 3.9 or later
- Node.js and npm
- Git
- Ollama

### Step 1: Clone the repository

```bash
git clone https://github.com/YOUR_USERNAME/MindPilot.git

cd MindPilot
```

### Step 2: Set up the Python environment

```bash
python3 -m venv .venv

source .venv/bin/activate
```

Install backend dependencies:

```bash
pip install -r requirements.txt
```

### Step 3: Set up Ollama

Install Ollama and make sure the Ollama service is running.

Pull the required models:

```bash
ollama pull qwen2.5-coder:1.5b

ollama pull llama3.2:3b
```

Verify installed models:

```bash
ollama list
```

### Step 4: Start the backend

From the project root:

```bash
uvicorn app.main:app --reload --port 8000
```

Backend URL:

```text
http://127.0.0.1:8000
```

FastAPI Swagger documentation:

```text
http://127.0.0.1:8000/docs
```

### Step 5: Set up the frontend

Open another terminal:

```bash
cd frontend

npm install
```

Start the frontend:

```bash
npm run dev
```

Frontend URL:

```text
http://localhost:5173
```

## API Endpoints

| Method | Endpoint | Description |
|---|---|---|
| GET | `/health` | Check gateway health |
| POST | `/v1/complete` | Submit a prompt for LLM completion |
| GET | `/v1/analytics` | Retrieve overall analytics |
| GET | `/v1/stats` | Retrieve model statistics |
| POST | `/v1/conversations` | Create a conversation |
| GET | `/v1/conversations` | List conversations |
| GET | `/v1/conversations/{id}` | Retrieve conversation history |
| DELETE | `/v1/conversations/{id}` | Delete a conversation |

### Example API Request

```http
POST /v1/complete
Content-Type: application/json
```

```json
{
  "prompt": "Write a Python function to reverse a string",
  "temperature": 0.2
}
```

The gateway processes the request and returns the generated response along with execution information.

Example response structure:

```json
{
  "response": "Generated model response",
  "model_used": "qwen2.5-coder:1.5b",
  "task_type": "code",
  "cached": false,
  "latency_ms": 1200,
  "prompt_tokens": 20,
  "completion_tokens": 50,
  "cost": 0.000035,
  "fallbacks_tried": [],
  "conversation_id": null
}
```

*The response values above are illustrative.*

## How Model Routing Works

1. A request arrives through the unified API.
2. The classifier identifies the task category.
3. The cache service checks whether a matching response exists.
4. If no cached response exists, the model router identifies suitable candidates.
5. Candidate models are evaluated using capabilities, historical reliability, latency, and simulated cost.
6. The selected model processes the request.
7. If the model fails, the gateway attempts an alternative model.
8. The response and execution metrics are recorded.
9. The frontend displays the generated response and relevant metadata.

## Future Enhancements

- More advanced semantic task classification.
- Model benchmarking and automated quality evaluation.
- More granular routing decision explanations.
- Support for additional local and cloud-based LLM providers.
- Streaming responses.
- Advanced cache invalidation and context-aware caching.
- Improved budget enforcement and cost optimization.
- Advanced observability and model performance comparisons.

## Important Notes

- Models currently run locally through Ollama.
- Model pricing is virtual and used for routing experiments; it does not represent actual Ollama API charges.
- Classification and routing use heuristic and performance-informed scoring rather than a trained machine-learning model.
- The budget mechanism currently prioritizes cheaper candidates when the configured threshold is reached; it is not a strict spending cap.

## Author

**MindPilot – Intelligent Multi-LLM Gateway**

Built to explore intelligent LLM orchestration, model routing, caching, reliability, and AI infrastructure.










# React + Vite

This template provides a minimal setup to get React working in Vite with HMR and some ESLint rules.

Currently, two official plugins are available:

- [@vitejs/plugin-react](https://github.com/vitejs/vite-plugin-react/blob/main/packages/plugin-react) uses [Oxc](https://oxc.rs)
- [@vitejs/plugin-react-swc](https://github.com/vitejs/vite-plugin-react/blob/main/packages/plugin-react-swc) uses [SWC](https://swc.rs/)

## React Compiler

The React Compiler is not enabled on this template because of its impact on dev & build performances. To add it, see [this documentation](https://react.dev/learn/react-compiler/installation).

## Expanding the ESLint configuration

If you are developing a production application, we recommend using TypeScript with type-aware lint rules enabled. Check out the [TS template](https://github.com/vitejs/vite/tree/main/packages/create-vite/template-react-ts) for information on how to integrate TypeScript and [`typescript-eslint`](https://typescript-eslint.io) in your project.
