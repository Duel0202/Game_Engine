"""Art agent — generates visual and audio assets for the game."""

from __future__ import annotations

from datetime import datetime, timezone

from agents.base_agent import Agent
from shared.messages import ResultMessage, TaskStatus
from shared.utilities import get_logger

logger = get_logger(__name__)


class ArtAgent(Agent):
    """Responsible for generating sprites, tilesets, UI elements, and audio.

    Works from GDD art direction to produce assets that match the game's
    visual style and tone.
    """

    def __init__(self) -> None:
        super().__init__(name="art-agent", role="art")

    async def execute(self) -> None:
        task = self._ensure_task()
        logger.info("ArtAgent executing task: %s", task.description)

        # TODO: Integrate with image-generation APIs for asset creation.
        self._result = ResultMessage(
            task_id=task.task_id,
            status=TaskStatus.SUCCESS,
            data={
                "agent": self.role,
                "description": task.description,
                "output": "Asset generation placeholder — implement API integration",
            },
        )
