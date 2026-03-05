# Multi-Agent Task Orchestration System

A lightweight platform where multiple AI agents collaborate to complete a complex task — planning, researching, writing, and reviewing a report — with a live progress UI.

---

## Stack

| Layer    | Technology            |
|----------|-----------------------|
| Backend  | Python · FastAPI      |
| Frontend | Next.js · Tailwind CSS |

---

## Architecture

```
User Request
     │
     ▼
┌─────────────┐
│  Planner    │  Breaks the query into discrete sub-tasks
└──────┬──────┘
       │
       ▼
┌─────────────┐
│  Researcher │  Gathers information for each sub-task
└──────┬──────┘
       │
       ▼
┌─────────────┐
│   Writer    │◄──────────────────────┐
└──────┬──────┘                       │ revision
       │                              │
       ▼                              │
┌─────────────┐   needs revision?     │
│  Reviewer   │───── yes ─────────────┘
└──────┬──────┘
       │ approved
       ▼
  Final Report
```

Each agent has a consistent `run(input, iteration) → AgentResult` interface. The **Orchestrator** sequences them, passes outputs between agents, and handles the review feedback loop (Reviewer can send the draft back to Writer once). Task state is stored in-memory and exposed via REST API.

---

## Project Structure

```
/
├── backend/
│   ├── main.py          # FastAPI app — endpoints, CORS, SSE
│   ├── agents.py        # BaseAgent ABC + 4 agent implementations
│   ├── orchestrator.py  # Pipeline runner (async, background task)
│   ├── models.py        # Pydantic models & status enums
│   └── requirements.txt
├── frontend/
│   └── app/
│       └── page.tsx     # Single-page UI — submit, progress, report
└── README.md
```

---

## API Endpoints

| Method | Path                   | Description                              |
|--------|------------------------|------------------------------------------|
| POST   | `/tasks`               | Submit a new task, returns task object   |
| GET    | `/tasks/{id}`          | Poll task status, logs, and final report |
| GET    | `/tasks/{id}/stream`   | SSE stream — pushes updates in real time |
| GET    | `/tasks`               | List all tasks (newest first)            |

### Task Status Flow

```
pending → planning → researching → writing → reviewing → [revising → reviewing] → done
```

---

## Getting Started

### Prerequisites

- Python 3.10+
- Node.js 18+

### 1. Backend

```bash
cd backend
python -m venv .venv && source .venv/bin/activate   # optional but recommended
pip install -r requirements.txt
uvicorn main:app --reload --port 8000
```

API is live at **http://localhost:8000**  
Interactive docs at **http://localhost:8000/docs**

### 2. Frontend

```bash
cd frontend
npm install
npm run dev
```

UI is live at **http://localhost:3000**

---

## Design Decisions & Trade-offs

### Why FastAPI?
Async-first, minimal boilerplate, and built-in OpenAPI docs. Fits the 2–4 hour scope better than Django.

### Polling vs. WebSockets vs. SSE
- **Polling** (`GET /tasks/{id}` every 2 s) is the frontend's primary approach — simple, stateless, zero extra infra.
- **SSE** (`GET /tasks/{id}/stream`) is provided as a bonus for clients that prefer push. SSE is unidirectional (server → client) which is all we need here, and lighter than WebSockets.

### Sync vs. Async agents
Agents themselves are synchronous (`run()` returns immediately with a hardcoded result). The orchestrator wraps them with `asyncio.sleep` to simulate async I/O and runs as a FastAPI `BackgroundTask`, keeping the POST endpoint non-blocking.

### In-memory state
No database. A plain Python `dict` keyed by task UUID. Acceptable for a take-home; with more time I'd add Redis or SQLite for persistence and restart resilience.

### Review feedback loop
`MAX_REVISION_LOOPS = 1` — the Reviewer requests one revision on iteration 1 and approves on iteration 2. This is configurable without touching agent logic.

### What I'd add with more time
- Real LLM integration (OpenAI / Anthropic) behind the same `BaseAgent` interface
- Persistent task history (SQLite + SQLAlchemy)
- Parallel researcher sub-tasks with `asyncio.gather`
- Unit tests for the orchestrator loop and API endpoints
- Better error recovery (per-agent retry with exponential backoff)
- Agent configuration via the UI (skip review, add Fact-Checker, etc.)

---

## Assumptions

- No real LLM is needed; agents return hardcoded/templated responses. The focus is the orchestration layer.
- A single-page UI is sufficient; no auth or multi-user isolation required.
- In-memory state is acceptable; data is lost on server restart.
