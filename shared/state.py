"""Shared project state — the central memory all agents read from and write to."""

from __future__ import annotations

import threading
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional

from shared.messages import TaskMessage, ResultMessage, Priority


@dataclass
class ProjectState:
    """Thread-safe shared state for the game-generation pipeline.

    Attributes:
        gdd: The current Game Design Document (GDD) as a dictionary.
        asset_manifest: Registry of art/audio assets and their file paths.
        task_queue: Pending tasks ordered by priority.
        completed_tasks: Results from tasks that have finished.
    """

    gdd: Dict[str, Any] = field(default_factory=dict)
    asset_manifest: Dict[str, str] = field(default_factory=dict)
    task_queue: List[TaskMessage] = field(default_factory=list)
    completed_tasks: List[ResultMessage] = field(default_factory=list)
    _lock: threading.Lock = field(default_factory=threading.Lock, repr=False)

    # -- GDD helpers --------------------------------------------------------

    def update_gdd(self, section: str, content: Any) -> None:
        """Update a section of the Game Design Document."""
        with self._lock:
            self.gdd[section] = content

    def get_gdd(self, section: Optional[str] = None) -> Any:
        """Retrieve the full GDD or a specific section."""
        with self._lock:
            if section is None:
                return dict(self.gdd)
            return self.gdd.get(section)

    # -- Asset manifest helpers ---------------------------------------------

    def register_asset(self, asset_name: str, file_path: str) -> None:
        """Register an asset in the manifest."""
        with self._lock:
            self.asset_manifest[asset_name] = file_path

    def get_asset(self, asset_name: str) -> Optional[str]:
        """Look up an asset path by name."""
        with self._lock:
            return self.asset_manifest.get(asset_name)

    # -- Task queue helpers -------------------------------------------------

    _PRIORITY_ORDER = {
        Priority.CRITICAL: 0,
        Priority.HIGH: 1,
        Priority.MEDIUM: 2,
        Priority.LOW: 3,
    }

    def enqueue_task(self, task: TaskMessage) -> None:
        """Add a task to the queue, maintaining priority order."""
        with self._lock:
            self.task_queue.append(task)
            self.task_queue.sort(
                key=lambda t: self._PRIORITY_ORDER.get(t.priority, 99)
            )

    def dequeue_task(self) -> Optional[TaskMessage]:
        """Pop the highest-priority task from the queue, or None if empty."""
        with self._lock:
            return self.task_queue.pop(0) if self.task_queue else None

    # -- Completed task helpers ---------------------------------------------

    def record_result(self, result: ResultMessage) -> None:
        """Store a completed task result."""
        with self._lock:
            self.completed_tasks.append(result)

    def get_results(self, task_id: Optional[str] = None) -> List[ResultMessage]:
        """Return all results, or filter by task_id."""
        with self._lock:
            if task_id is None:
                return list(self.completed_tasks)
            return [r for r in self.completed_tasks if r.task_id == task_id]
