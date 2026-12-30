"""Unified, non-executing assessment of an individual workflow stage."""

from collections.abc import Iterable, Mapping
from dataclasses import dataclass

from neuroisoform.workflow.assessment import (
    CapabilityAssessment,
    assess_requirements,
)
from neuroisoform.workflow.dependency_assessment import (
    DependencyAssessment,
    assess_dependencies,
)
from neuroisoform.workflow.input_compatibility import (
    InputCompatibilityAssessment,
    assess_input_compatibility,
)
from neuroisoform.workflow.models import (
    ImplementationStatus,
    ReadinessStatus,
)
from neuroisoform.workflow.registry import StageDefinition


@dataclass(frozen=True, slots=True)
class StageAssessment:
    """Combined readiness assessment for one registered workflow stage."""

    stage_id: str
    readiness: ReadinessStatus
    capability_assessment: CapabilityAssessment
    input_compatibility: InputCompatibilityAssessment
    dependency_assessment: DependencyAssessment
    implementation_status: ImplementationStatus
    executor_key: str | None
    implementation_limitations: tuple[str, ...]
    blocking_reasons: tuple[str, ...]


def assess_stage(
    definition: StageDefinition,
    available_capabilities: Iterable[str],
    included_stage_readiness: Mapping[str, ReadinessStatus],
    requested_input_formats: Iterable[str] = (),
) -> StageAssessment:
    """Assess stage readiness without inspecting files or executing workflows."""
    capability_result = assess_requirements(
        definition.requirements,
        available_capabilities,
    )
    input_result = assess_input_compatibility(
        definition.supported_inputs,
        definition.planned_inputs,
        requested_input_formats,
    )
    dependency_result = assess_dependencies(
        definition.dependencies,
        included_stage_readiness,
    )

    blockers: list[str] = []

    if definition.implementation_status is ImplementationStatus.PLANNED:
        blockers.append("Stage implementation is planned and is not currently available.")

    if capability_result.missing_capabilities:
        blockers.append(
            "Missing required capabilities: "
            + ", ".join(capability_result.missing_capabilities)
            + "."
        )

    if input_result.planned_formats:
        blockers.append(
            "Requested input formats are planned but not yet supported: "
            + ", ".join(input_result.planned_formats)
            + "."
        )

    if input_result.unsupported_formats:
        blockers.append(
            "Requested input formats are unsupported: "
            + ", ".join(input_result.unsupported_formats)
            + "."
        )

    if dependency_result.unsatisfied_groups:
        blockers.append(
            "Unsatisfied prerequisite groups: "
            + ", ".join(dependency_result.unsatisfied_groups)
            + "."
        )

    if dependency_result.missing_stage_ids:
        blockers.append(
            "Missing prerequisite stages: " + ", ".join(dependency_result.missing_stage_ids) + "."
        )

    if dependency_result.not_ready_stage_ids:
        blockers.append(
            "Prerequisite stages are not ready: "
            + ", ".join(dependency_result.not_ready_stage_ids)
            + "."
        )

    if blockers:
        readiness = ReadinessStatus.BLOCKED
    elif definition.implementation_status is ImplementationStatus.PARTIAL:
        readiness = ReadinessStatus.READY_WITH_LIMITATIONS
    else:
        readiness = ReadinessStatus.READY

    return StageAssessment(
        stage_id=definition.stage.stage_id,
        readiness=readiness,
        capability_assessment=capability_result,
        input_compatibility=input_result,
        dependency_assessment=dependency_result,
        implementation_status=definition.implementation_status,
        executor_key=definition.executor_key,
        implementation_limitations=definition.implementation_limitations,
        blocking_reasons=tuple(blockers),
    )
