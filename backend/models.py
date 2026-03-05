from __future__ import annotations

from enum import Enum
from typing import List, Optional
from datetime import datetime
from pydantic import BaseModel, Field
import uuid


class TaskStatus(str, Enum):
    pending = "pending"
    planning = "planning"
    researching = "researching"
    writing = "writing"
    reviewing = "reviewing"
    revising = "revising"
    done = "done"
    failed = "failed"


class AgentStatus(str, Enum):
    idle = "idle"
    running = "running"
    done = "done"
    failed = "failed"


class AgentLog(BaseModel):
    agent: str
    status: AgentStatus = AgentStatus.idle
    input: Optional[str] = None
    output: Optional[str] = None
    iteration: int = 1


class Task(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    query: str
    status: TaskStatus = TaskStatus.pending
    agent_logs: List[AgentLog] = []
    final_report: Optional[str] = None
    error: Optional[str] = None
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)


class TaskSubmit(BaseModel):
    query: str
