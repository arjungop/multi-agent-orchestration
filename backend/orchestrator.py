from __future__ import annotations

import asyncio
import time
from datetime import datetime
from typing import Dict

from agents import PlannerAgent, ResearcherAgent, WriterAgent, ReviewerAgent
from models import AgentLog, AgentStatus, Task, TaskStatus

# Shared in-memory task store (injected via main.py)
tasks: Dict[str, Task] = {}

MAX_REVISION_LOOPS = 1  # Reviewer can send back for revision at most once


def _now() -> datetime:
    return datetime.utcnow()


def _update(task: Task, **kwargs) -> None:
    """Mutate task fields and refresh updated_at."""
    for k, v in kwargs.items():
        setattr(task, k, v)
    task.updated_at = _now()


def _agent_log(task: Task, agent_name: str, inp: str, out: str,
               status: AgentStatus, iteration: int) -> None:
    task.agent_logs.append(
        AgentLog(
            agent=agent_name,
            status=status,
            input=inp,
            output=out,
            iteration=iteration,
        )
    )
    task.updated_at = _now()


async def run_pipeline(task_id: str) -> None:
    """
    Full agent pipeline:
        Planner → Researcher → Writer → Reviewer (→ Writer revision → Reviewer re-review)

    Runs in a background asyncio task so the API remains non-blocking.
    Each agent step has a small artificial delay to simulate async work.
    """
    task = tasks.get(task_id)
    if task is None:
        return

    planner = PlannerAgent()
    researcher = ResearcherAgent()
    writer = WriterAgent()
    reviewer = ReviewerAgent()

    try:
        # ── 1. PLANNING ────────────────────────────────────────────────────
        _update(task, status=TaskStatus.planning)
        await asyncio.sleep(0.5)
        plan_result = planner.run(task.query, iteration=1)
        _agent_log(task, planner.name, task.query, plan_result.output,
                   AgentStatus.done, iteration=1)

        # ── 2. RESEARCH ─────────────────────────────────────────────────────
        _update(task, status=TaskStatus.researching)
        await asyncio.sleep(0.8)
        research_result = researcher.run(plan_result.output, iteration=1)
        _agent_log(task, researcher.name, plan_result.output,
                   research_result.output, AgentStatus.done, iteration=1)

        # ── 3. WRITE (+ optional revision loop) ────────────────────────────
        writer_input = research_result.output
        iteration = 1

        while iteration <= MAX_REVISION_LOOPS + 1:
            # Write (or revise)
            status = TaskStatus.writing if iteration == 1 else TaskStatus.revising
            _update(task, status=status)
            await asyncio.sleep(0.8)
            write_result = writer.run(writer_input, iteration=iteration)
            _agent_log(task, writer.name, writer_input, write_result.output,
                       AgentStatus.done, iteration=iteration)

            # Review
            _update(task, status=TaskStatus.reviewing)
            await asyncio.sleep(0.5)
            review_result = reviewer.run(write_result.output, iteration=iteration)
            _agent_log(task, reviewer.name, write_result.output,
                       review_result.output, AgentStatus.done, iteration=iteration)

            if not review_result.needs_revision or iteration > MAX_REVISION_LOOPS:
                # Approved (or max iterations hit) — set final report
                _update(task, status=TaskStatus.done,
                        final_report=write_result.output)
                break

            # Reviewer requested changes — loop back to writer
            writer_input = review_result.output  # pass feedback as new input
            iteration += 1

    except Exception as exc:  # noqa: BLE001
        _update(task, status=TaskStatus.failed, error=str(exc))
