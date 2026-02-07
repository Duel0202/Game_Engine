"""FastAPI entry point for the multi-agent game engine."""

from __future__ import annotations

from contextlib import asynccontextmanager
from datetime import datetime, timezone
from typing import Any, Dict, List

from fastapi import FastAPI
from pydantic import BaseModel, Field

from agents.orchestrator.agent import OrchestratorAgent
from agents.design.agent import DesignAgent
from agents.programming.agent import ProgrammingAgent
from agents.art.agent import ArtAgent
from agents.integration.agent import IntegrationAgent
from agents.qa.agent import QAAgent
from shared.messages import TaskMessage, Priority, TaskStatus
from shared.state import ProjectState
from shared.utilities import load_config, get_logger

logger = get_logger(__name__)

# ---------------------------------------------------------------------------
# Shared instances (created during lifespan)
# ---------------------------------------------------------------------------

project_state = ProjectState()
orchestrator = OrchestratorAgent(project_state=project_state)


def _register_agents() -> None:
    """Instantiate and register every agent with the orchestrator."""
    orchestrator.register_agent(DesignAgent())
    orchestrator.register_agent(ProgrammingAgent())
    orchestrator.register_agent(ArtAgent())
    orchestrator.register_agent(IntegrationAgent())
    orchestrator.register_agent(QAAgent())


# ---------------------------------------------------------------------------
# Lifespan
# ---------------------------------------------------------------------------

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Startup / shutdown hook — loads config and wires up agents."""
    load_config()
    _register_agents()
    logger.info("Game Engine started — all agents registered")
    yield
    logger.info("Game Engine shutting down")


# ---------------------------------------------------------------------------
# App
# ---------------------------------------------------------------------------

app = FastAPI(
    title="Game Engine — Multi-Agent Platform",
    description="Generate complete games through coordinated AI agents.",
    version="0.1.0",
    lifespan=lifespan,
)


# ---------------------------------------------------------------------------
# Request / Response schemas
# ---------------------------------------------------------------------------

class GenerateRequest(BaseModel):
    """Body for the POST /generate endpoint."""

    concept: str = Field(
        ...,
        description="High-level game concept to generate (e.g. '2D platformer with gravity mechanics').",
        min_length=1,
    )
    priority: str = Field(
        default="medium",
        description="Task priority: critical, high, medium, or low.",
    )


class GenerateResponse(BaseModel):
    """Response from a game generation request."""

    task_id: str
    status: str
    dispatched: int
    succeeded: int
    failed: int


class ProjectStatusResponse(BaseModel):
    """Snapshot of the current project state."""

    gdd: Dict[str, Any]
    asset_count: int
    pending_tasks: int
    completed_tasks: int
    completed_task_ids: List[str]


class HealthResponse(BaseModel):
    """Basic health check response."""

    status: str
    registered_agents: List[str]
    timestamp: str


# ---------------------------------------------------------------------------
# Endpoints
# ---------------------------------------------------------------------------

@app.post("/generate", response_model=GenerateResponse)
async def generate_game(request: GenerateRequest) -> GenerateResponse:
    """Accept a game concept and dispatch it through the full agent pipeline.

    The orchestrator creates sub-tasks for each agent role (design first,
    then programming + art in parallel conceptually, integration, and QA)
    and dispatches them in priority order.
    """
    priority = Priority(request.priority)

    # Build the pipeline as orchestrator sub-tasks
    pipeline_task = TaskMessage(
        role="orchestrator",
        description=f"Generate game from concept: {request.concept}",
        priority=priority,
        payload={
            "sub_tasks": [
                {
                    "role": "design",
                    "description": f"Create GDD for concept: {request.concept}",
                    "priority": "critical",
                    "payload": {"concept": request.concept},
                },
                {
                    "role": "programming",
                    "description": "Generate game code from GDD",
                    "priority": "high",
                    "payload": {},
                },
                {
                    "role": "art",
                    "description": "Generate art assets from GDD",
                    "priority": "high",
                    "payload": {},
                },
                {
                    "role": "integration",
                    "description": "Merge art assets into game code",
                    "priority": "medium",
                    "payload": {},
                },
                {
                    "role": "qa",
                    "description": "Test and validate the generated game",
                    "priority": "medium",
                    "payload": {},
                },
            ],
        },
    )

    orchestrator.receive_task(pipeline_task)
    await orchestrator.execute()
    result = orchestrator.send_result()

    return GenerateResponse(
        task_id=result.task_id,
        status=result.status.value,
        dispatched=result.data.get("dispatched", 0),
        succeeded=result.data.get("succeeded", 0),
        failed=result.data.get("failed", 0),
    )


@app.get("/status", response_model=ProjectStatusResponse)
async def get_status() -> ProjectStatusResponse:
    """Return a snapshot of the current project state."""
    return ProjectStatusResponse(
        gdd=project_state.get_gdd(),
        asset_count=len(project_state.asset_manifest),
        pending_tasks=len(project_state.task_queue),
        completed_tasks=len(project_state.completed_tasks),
        completed_task_ids=[r.task_id for r in project_state.get_results()],
    )


@app.get("/health", response_model=HealthResponse)
async def health_check() -> HealthResponse:
    """Basic health check — confirms the service is running and agents are registered."""
    return HealthResponse(
        status="healthy",
        registered_agents=list(orchestrator._agents.keys()),
        timestamp=datetime.now(timezone.utc).isoformat(),
    )
