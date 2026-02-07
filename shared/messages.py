"""Message formats for inter-agent communication."""

from __future__ import annotations

import uuid
from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from typing import Any, Dict, Optional


# ---------------------------------------------------------------------------
# Enums
# ---------------------------------------------------------------------------

class TaskStatus(str, Enum):
    """Status of a completed task."""

    SUCCESS = "success"
    FAILURE = "failure"


class Priority(str, Enum):
    """Task priority levels — the orchestrator dispatches higher priorities first."""

    CRITICAL = "critical"
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"


# ---------------------------------------------------------------------------
# Messages
# ---------------------------------------------------------------------------

@dataclass
class TaskMessage:
    """A task dispatched to an agent.

    Attributes:
        role: The target agent role (e.g. "design", "programming").
        description: Human-readable summary of what needs to be done.
        payload: Arbitrary data the agent needs to complete the task.
        priority: How urgently this task should be processed.
        task_id: Unique identifier (auto-generated if omitted).
        created_at: UTC timestamp of creation.
    """

    role: str
    description: str
    payload: Dict[str, Any] = field(default_factory=dict)
    priority: Priority = Priority.MEDIUM
    task_id: str = field(default_factory=lambda: uuid.uuid4().hex)
    created_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))


@dataclass
class ResultMessage:
    """The result returned by an agent after task execution.

    Attributes:
        task_id: Matches the originating TaskMessage.task_id.
        status: Whether the task succeeded or failed.
        data: Arbitrary result data produced by the agent.
        error: Optional error detail when status is FAILURE.
        completed_at: UTC timestamp of completion.
    """

    task_id: str
    status: TaskStatus
    data: Dict[str, Any] = field(default_factory=dict)
    error: Optional[str] = None
    completed_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
