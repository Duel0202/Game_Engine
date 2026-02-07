"""Base agent class for the multi-agent game engine."""

from abc import ABC, abstractmethod
from typing import Any, Optional

from shared.messages import TaskMessage, ResultMessage, TaskStatus


class Agent(ABC):
    """Abstract base class for all agents in the game engine pipeline.

    Every agent must implement three core methods:
        - receive_task(): Accept and validate an incoming task.
        - execute(): Perform the agent's primary work.
        - send_result(): Package and return the result of execution.
    """

    def __init__(self, name: str, role: str) -> None:
        self.name = name
        self.role = role
        self.current_task: Optional[TaskMessage] = None
        self._result: Optional[ResultMessage] = None

    def receive_task(self, task: TaskMessage) -> None:
        """Accept an incoming task and store it for execution.

        Args:
            task: The task message to process.
        """
        self.current_task = task
        self._result = None

    @abstractmethod
    async def execute(self) -> None:
        """Execute the current task.

        Subclasses must implement this with their domain-specific logic.
        Sets self._result upon completion.

        Raises:
            RuntimeError: If no task has been received.
        """
        ...

    def send_result(self) -> ResultMessage:
        """Return the result of the most recent execution.

        Returns:
            The result message from the last execute() call.

        Raises:
            RuntimeError: If execute() has not been called or produced no result.
        """
        if self._result is None:
            raise RuntimeError(
                f"Agent '{self.name}' has no result to send. "
                "Call execute() before send_result()."
            )
        return self._result

    def _ensure_task(self) -> TaskMessage:
        """Guard that ensures a task has been received before execution.

        Returns:
            The current task.

        Raises:
            RuntimeError: If no task is assigned.
        """
        if self.current_task is None:
            raise RuntimeError(
                f"Agent '{self.name}' has no task. "
                "Call receive_task() before execute()."
            )
        return self.current_task

    def __repr__(self) -> str:
        return f"<{self.__class__.__name__} name={self.name!r} role={self.role!r}>"
