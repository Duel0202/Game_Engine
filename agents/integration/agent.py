"""Integration agent — merges art assets into game source code."""

from __future__ import annotations

from datetime import datetime, timezone

from agents.base_agent import Agent
from shared.messages import ResultMessage, TaskStatus
from shared.utilities import get_logger

logger = get_logger(__name__)


class IntegrationAgent(Agent):
    """Bridges the art and programming agents by merging generated assets
    into the game codebase.

    Handles asset importing, path resolution, manifest updates, and
    ensures that code references to assets are valid.
    """

    def __init__(self) -> None:
        super().__init__(name="integration-agent", role="integration")

    async def execute(self) -> None:
        task = self._ensure_task()
        logger.info("IntegrationAgent executing task: %s", task.description)

        # TODO: Implement asset-to-code merging pipeline.
        # Steps:
        #   1. Read asset manifest from ProjectState.
        #   2. Copy/move assets into game-output/assets/.
        #   3. Update code references in game-output/src/.
        #   4. Validate all asset paths resolve correctly.
        self._result = ResultMessage(
            task_id=task.task_id,
            status=TaskStatus.SUCCESS,
            data={
                "agent": self.role,
                "description": task.description,
                "output": "Asset integration placeholder — implement merge pipeline",
            },
        )
