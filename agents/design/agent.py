"""Design agent — generates and refines Game Design Documents (GDDs)."""

from __future__ import annotations

from datetime import datetime, timezone

from agents.base_agent import Agent
from shared.messages import ResultMessage, TaskStatus
from shared.utilities import get_logger

logger = get_logger(__name__)


class DesignAgent(Agent):
    """Responsible for creating and iterating on game design documents.

    Takes high-level game concepts and produces structured GDDs including
    mechanics, narrative, level design, and progression systems.
    """

    def __init__(self) -> None:
        super().__init__(name="design-agent", role="design")

    async def execute(self) -> None:
        task = self._ensure_task()
        logger.info("DesignAgent executing task: %s", task.description)

        # TODO: Integrate with LLM to generate/refine GDD content.
        # Placeholder — echo the task back as a successful result.
        self._result = ResultMessage(
            task_id=task.task_id,
            status=TaskStatus.SUCCESS,
            data={
                "agent": self.role,
                "description": task.description,
                "output": "GDD placeholder — implement LLM integration",
            },
        )
