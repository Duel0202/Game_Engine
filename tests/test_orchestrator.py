"""Tests for the orchestrator agent — registration, dispatch, and pipeline."""

import asyncio
import pytest

from agents.orchestrator.agent import OrchestratorAgent
from agents.design.agent import DesignAgent
from agents.programming.agent import ProgrammingAgent
from agents.art.agent import ArtAgent
from agents.integration.agent import IntegrationAgent
from agents.qa.agent import QAAgent
from shared.messages import TaskMessage, TaskStatus, Priority
from shared.state import ProjectState


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _build_orchestrator() -> OrchestratorAgent:
    """Create an orchestrator with all agents registered."""
    state = ProjectState()
    orch = OrchestratorAgent(project_state=state)
    orch.register_agent(DesignAgent())
    orch.register_agent(ProgrammingAgent())
    orch.register_agent(ArtAgent())
    orch.register_agent(IntegrationAgent())
    orch.register_agent(QAAgent())
    return orch


# ---------------------------------------------------------------------------
# Tests
# ---------------------------------------------------------------------------

class TestAgentRegistration:
    """Verify agents register correctly and are retrievable by role."""

    def test_all_agents_registered(self) -> None:
        orch = _build_orchestrator()
        expected_roles = {"design", "programming", "art", "integration", "qa"}
        assert set(orch._agents.keys()) == expected_roles

    def test_get_agent_by_role(self) -> None:
        orch = _build_orchestrator()
        agent = orch.get_agent("design")
        assert agent is not None
        assert agent.role == "design"

    def test_get_unknown_role_returns_none(self) -> None:
        orch = _build_orchestrator()
        assert orch.get_agent("nonexistent") is None


class TestSingleDispatch:
    """Dispatch a single task to one agent and verify the result."""

    @pytest.mark.asyncio
    async def test_dispatch_to_design_agent(self) -> None:
        orch = _build_orchestrator()
        task = TaskMessage(
            role="design",
            description="Create a GDD for a puzzle game",
            priority=Priority.HIGH,
        )
        result = await orch.dispatch_task(task)

        assert result.task_id == task.task_id
        assert result.status == TaskStatus.SUCCESS
        assert result.data["agent"] == "design"

    @pytest.mark.asyncio
    async def test_dispatch_to_missing_role_fails(self) -> None:
        orch = _build_orchestrator()
        task = TaskMessage(
            role="audio",
            description="Generate background music",
        )
        result = await orch.dispatch_task(task)

        assert result.status == TaskStatus.FAILURE
        assert "No agent registered" in (result.error or "")


class TestFullPipeline:
    """Run the orchestrator's own execute() with a full sub-task pipeline."""

    @pytest.mark.asyncio
    async def test_pipeline_dispatches_all_agents(self) -> None:
        orch = _build_orchestrator()

        pipeline_task = TaskMessage(
            role="orchestrator",
            description="Full game generation pipeline",
            priority=Priority.HIGH,
            payload={
                "sub_tasks": [
                    {
                        "role": "design",
                        "description": "Create GDD",
                        "priority": "critical",
                    },
                    {
                        "role": "programming",
                        "description": "Write code",
                        "priority": "high",
                    },
                    {
                        "role": "art",
                        "description": "Create assets",
                        "priority": "high",
                    },
                    {
                        "role": "integration",
                        "description": "Merge assets into code",
                        "priority": "medium",
                    },
                    {
                        "role": "qa",
                        "description": "Test the game",
                        "priority": "low",
                    },
                ],
            },
        )

        orch.receive_task(pipeline_task)
        await orch.execute()
        result = orch.send_result()

        assert result.status == TaskStatus.SUCCESS
        assert result.data["dispatched"] == 5
        assert result.data["succeeded"] == 5
        assert result.data["failed"] == 0

    @pytest.mark.asyncio
    async def test_pipeline_records_results_in_state(self) -> None:
        orch = _build_orchestrator()

        pipeline_task = TaskMessage(
            role="orchestrator",
            description="Pipeline with state tracking",
            payload={
                "sub_tasks": [
                    {"role": "design", "description": "GDD", "priority": "high"},
                    {"role": "qa", "description": "Test", "priority": "low"},
                ],
            },
        )

        orch.receive_task(pipeline_task)
        await orch.execute()

        # Both sub-task results should be recorded in project state
        results = orch.project_state.get_results()
        assert len(results) == 2
        assert all(r.status == TaskStatus.SUCCESS for r in results)


class TestPriorityOrdering:
    """Verify that sub-tasks are dispatched in priority order."""

    @pytest.mark.asyncio
    async def test_critical_dispatched_before_low(self) -> None:
        orch = _build_orchestrator()

        # Submit tasks in reverse priority order
        pipeline_task = TaskMessage(
            role="orchestrator",
            description="Priority ordering test",
            payload={
                "sub_tasks": [
                    {"role": "qa", "description": "Low task", "priority": "low"},
                    {"role": "design", "description": "Critical task", "priority": "critical"},
                    {"role": "art", "description": "Medium task", "priority": "medium"},
                ],
            },
        )

        orch.receive_task(pipeline_task)
        await orch.execute()

        # All should succeed regardless of input order
        results = orch.project_state.get_results()
        assert len(results) == 3

        # The first result recorded should be from the critical task (design)
        assert results[0].data["agent"] == "design"
