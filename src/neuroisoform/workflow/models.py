from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum


class ImplementationStatus(StrEnum):
    IMPLEMENTED = "implemented"
    PARTIAL = "partial"
    PLANNED = "planned"


class ReadinessStatus(StrEnum):
    READY = "ready"
    READY_WITH_LIMITATIONS = "ready_with_limitations"
    BLOCKED = "blocked"
    NOT_APPLICABLE = "not_applicable"


class ExecutionStatus(StrEnum):
    NOT_STARTED = "not_started"
    RUNNING = "running"
    COMPLETED = "completed"
    SKIPPED = "skipped"
    FAILED = "failed"


@dataclass(frozen=True, slots=True)
class Capability:
    """Evidence or resource required to perform an analysis stage."""

    name: str
    description: str = ""

    def __post_init__(self) -> None:
        if not self.name.strip():
            raise ValueError("Capability name must not be empty")


@dataclass(frozen=True, slots=True)
class WorkflowStage:
    """A single processing or analysis stage."""

    stage_id: str
    name: str
    description: str = ""
    requires: tuple[Capability, ...] = ()
    optional: bool = False

    def __post_init__(self) -> None:
        if not self.stage_id.strip() or not self.name.strip():
            raise ValueError("Stage ID and name must not be empty")


@dataclass(frozen=True, slots=True)
class PlannedStage:
    """A workflow stage with independent readiness and execution states."""

    stage: WorkflowStage
    readiness: ReadinessStatus
    execution: ExecutionStatus = ExecutionStatus.NOT_STARTED
    missing_capabilities: tuple[str, ...] = ()
    unmet_dependencies: tuple[str, ...] = ()
    limitations: tuple[str, ...] = ()


@dataclass(frozen=True, slots=True)
class WorkflowPlan:
    """Researcher-reviewable plan; creation does not execute any stage."""

    stages: tuple[PlannedStage, ...]
    approved: bool = False
    plan_version: str = "0.1.0"

    def __post_init__(self) -> None:
        stage_ids = [item.stage.stage_id for item in self.stages]
        if len(stage_ids) != len(set(stage_ids)):
            raise ValueError("Workflow plan stage IDs must be unique")
