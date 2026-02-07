"""Orchestrator agent — dispatches and coordinates tasks across all agents."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Dict, Optional

from agents.base_agent import Agent
from shared.messages import TaskMessage, ResultMessage, TaskStatus, Priority
from shared.state import ProjectState
from shared.utilities import get_logger

logger = get_logger(__name__)


class OrchestratorAgent(Agent):
    """Central coordinator that manages the agent registry and task dispatch.

    The orchestrator maintains a registry of agents keyed by role name.  When a
    task (or batch of sub-tasks) arrives, it sorts them by priority and
    dispatches each one to the appropriate agent.
    """

    def __init__(self, project_state: Optional[ProjectState] = None) -> None:
        super().__init__(name="orchestrator", role="orchestrator")
        self._agents: Dict[str, Agent] = {}
        self.project_state = project_state or ProjectState()

    # -- Registry -----------------------------------------------------------

    def register_agent(self, agent: Agent) -> None:
        """Register an agent so the orchestrator can dispatch tasks to it.

        Args:
            agent: An Agent instance. Its ``role`` attribute is used as the
                   lookup key.
        """
        self._agents[agent.role] = agent
        logger.info("Registered agent: %s (role=%s)", agent.name, agent.role)

    def get_agent(self, role: str) -> Optional[Agent]:
        """Retrieve a registered agent by role."""
        return self._agents.get(role)

    # -- Dispatch -----------------------------------------------------------

    async def dispatch_task(self, task: TaskMessage) -> ResultMessage:
        """Send a single task to the agent matching ``task.role``.

        The method looks up the target agent, calls ``receive_task`` and
        ``execute`` on it, records the result in the shared project state,
        and returns the ``ResultMessage``.

        Args:
            task: The task to dispatch.

        Returns:
            The result produced by the target agent.
        """
        agent = self._agents.get(task.role)
        if agent is None:
            error_msg = f"No agent registered for role '{task.role}'"
            logger.error(error_msg)
            result = ResultMessage(
                task_id=task.task_id,
                status=TaskStatus.FAILURE,
                error=error_msg,
            )
            self.project_state.record_result(result)
            return result

        logger.info(
            "Dispatching task %s to %s (priority=%s)",
            task.task_id[:8],
            agent.name,
            task.priority.value,
        )

        agent.receive_task(task)
        await agent.execute()
        result = agent.send_result()

        self.project_state.record_result(result)
        return result

    # -- Core Agent interface -----------------------------------------------

    async def execute(self) -> None:
        """Execute the orchestrator's own task.

        The orchestrator interprets its task payload as a list of sub-tasks,
        sorts them by priority, and dispatches each one sequentially.

        Expected payload format::

            {
                "sub_tasks": [
                    {"role": "design", "description": "...", "priority": "high", "payload": {...}},
                    ...
                ]
            }
        """
        task = self._ensure_task()
        sub_tasks_raw = task.payload.get("sub_tasks", [])
        results = []

        # Build TaskMessage objects from the raw sub-task dicts
        priority_order = {
            Priority.CRITICAL: 0,
            Priority.HIGH: 1,
            Priority.MEDIUM: 2,
            Priority.LOW: 3,
        }
        sub_tasks = []
        for st in sub_tasks_raw:
            sub_task = TaskMessage(
                role=st["role"],
                description=st.get("description", ""),
                payload=st.get("payload", {}),
                priority=Priority(st.get("priority", "medium")),
            )
            sub_tasks.append(sub_task)

        # Sort by priority before dispatching
        sub_tasks.sort(key=lambda t: priority_order.get(t.priority, 99))

        for sub_task in sub_tasks:
            result = await self.dispatch_task(sub_task)
            results.append(result)

        # Summarise
        failures = [r for r in results if r.status == TaskStatus.FAILURE]
        overall_status = TaskStatus.FAILURE if failures else TaskStatus.SUCCESS

        self._result = ResultMessage(
            task_id=task.task_id,
            status=overall_status,
            data={
                "dispatched": len(results),
                "succeeded": len(results) - len(failures),
                "failed": len(failures),
            },
        )

    def send_result(self) -> ResultMessage:
        if self._result is None:
            raise RuntimeError("Orchestrator has no result. Call execute() first.")
        return self._result
