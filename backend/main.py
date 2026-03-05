from __future__ import annotations

import asyncio
from typing import Dict

from fastapi import BackgroundTasks, FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse

import orchestrator as orch
from models import Task, TaskSubmit

# ---------------------------------------------------------------------------
# App setup
# ---------------------------------------------------------------------------

app = FastAPI(title="Multi-Agent Orchestration API", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],          # tighten for production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Shared in-memory store — wired into the orchestrator module
tasks: Dict[str, Task] = {}
orch.tasks = tasks  # share the same dict reference


# ---------------------------------------------------------------------------
# Routes
# ---------------------------------------------------------------------------

@app.post("/tasks", response_model=Task, status_code=202)
async def submit_task(body: TaskSubmit, background_tasks: BackgroundTasks):
    """Submit a new orchestration task. Returns the task immediately (status: pending)."""
    task = Task(query=body.query)
    tasks[task.id] = task
    background_tasks.add_task(orch.run_pipeline, task.id)
    return task


@app.get("/tasks/{task_id}", response_model=Task)
async def get_task(task_id: str):
    """Poll current task state, agent logs, and final report."""
    task = tasks.get(task_id)
    if task is None:
        raise HTTPException(status_code=404, detail="Task not found")
    return task


@app.get("/tasks/{task_id}/stream")
async def stream_task(task_id: str):
    """
    SSE endpoint — pushes task JSON whenever the status changes.
    Connect with EventSource in the frontend.
    """
    if task_id not in tasks:
        raise HTTPException(status_code=404, detail="Task not found")

    async def event_generator():
        last_status = None
        last_log_count = 0
        while True:
            task = tasks.get(task_id)
            if task is None:
                break

            current_log_count = len(task.agent_logs)
            if task.status != last_status or current_log_count != last_log_count:
                last_status = task.status
                last_log_count = current_log_count
                yield f"data: {task.model_dump_json()}\n\n"

            if task.status in ("done", "failed"):
                break

            await asyncio.sleep(0.3)

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no",  # disable nginx buffering
        },
    )


@app.get("/tasks", response_model=list[Task])
async def list_tasks():
    """Return all tasks (newest first)."""
    return sorted(tasks.values(), key=lambda t: t.created_at, reverse=True)


# ---------------------------------------------------------------------------
# Entry point (dev)
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)
