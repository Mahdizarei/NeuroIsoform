"""Non-executing assessment of selected workflow stages."""

from collections.abc import Iterable
from dataclasses import dataclass

from neuroisoform.workflow.dependencies import DependencyMode, StageDependencies
from neuroisoform.workflow.graph_validation import validate_dependency_graph
from neuroisoform.workflow.models import ReadinessStatus
from neuroisoform.workflow.registry import StageDefinition
from neuroisoform.workflow.stage_assessment import StageAssessment, assess_stage


@dataclass(frozen=True, slots=True)
class MissingPrerequisite:
    """A missing prerequisite required by a selected workflow stage."""

    dependent_stage_id: str
    prerequisite_stage_id: str
    dependency_group: str
    dependency_mode: DependencyMode


@dataclass(frozen=True, slots=True)
class WorkflowAssessment:
    """Aggregate readiness assessment for a researcher-selected workflow."""

    stage_assessments: tuple[StageAssessment, ...]
    readiness: ReadinessStatus
    assessed_stage_ids: tuple[str, ...]
    blocking_stage_ids: tuple[str, ...]
    optional_blocked_stage_ids: tuple[str, ...]
    missing_prerequisites: tuple[MissingPrerequisite, ...]
    limited_stage_ids: tuple[str, ...]
    blocking_reasons: tuple[str, ...]


def order_stage_definitions(
    definitions: tuple[StageDefinition, ...],
) -> tuple[StageDefinition, ...]:
    """Return selected definitions in prerequisite-first order."""
    by_id = {item.stage.stage_id: item for item in definitions}
    dependencies = {item.stage.stage_id: item.dependencies for item in definitions}

    # Add temporary leaves for unselected prerequisites. They remain missing
    # during readiness assessment but do not prevent cycle validation.
    external_ids = {
        prerequisite
        for item in definitions
        for group in item.dependencies.groups
        for prerequisite in group.stage_ids
        if prerequisite not in by_id
    }
    for stage_id in external_ids:
        dependencies[stage_id] = StageDependencies(())

    validate_dependency_graph(dependencies)

    ordered_ids: list[str] = []
    visited: set[str] = set()

    def visit(stage_id: str) -> None:
        if stage_id in visited or stage_id not in by_id:
            return

        visited.add(stage_id)
        definition = by_id[stage_id]

        for group in definition.dependencies.groups:
            for prerequisite in group.stage_ids:
                visit(prerequisite)

        ordered_ids.append(stage_id)

    for definition in definitions:
        visit(definition.stage.stage_id)

    return tuple(by_id[stage_id] for stage_id in ordered_ids)


def assess_workflow(
    selected_stages: Iterable[StageDefinition],
    available_capabilities: Iterable[str],
    requested_input_formats: Iterable[str] = (),
) -> WorkflowAssessment:
    """Assess selected stages without inspecting files or executing analyses."""
    definitions = tuple(selected_stages)
    stage_ids = tuple(item.stage.stage_id for item in definitions)

    if len(stage_ids) != len(set(stage_ids)):
        raise ValueError("Selected workflow stage IDs must be unique")

    ordered_definitions = order_stage_definitions(definitions)

    # Materialize iterables once so every stage receives identical inputs.
    capabilities = tuple(available_capabilities)
    input_formats = tuple(requested_input_formats)

    readiness_by_id: dict[str, ReadinessStatus] = {}
    assessments_by_id: dict[str, StageAssessment] = {}

    for definition in ordered_definitions:
        result = assess_stage(
            definition,
            capabilities,
            readiness_by_id,
            input_formats,
        )
        assessments_by_id[result.stage_id] = result
        readiness_by_id[result.stage_id] = result.readiness

    # Return results in the researcher's original selection order.
    stage_assessments = tuple(assessments_by_id[item] for item in stage_ids)

    required_assessments = tuple(
        result
        for definition, result in zip(definitions, stage_assessments, strict=True)
        if not definition.stage.optional
    )

    blocking_stage_ids = tuple(
        result.stage_id
        for result in required_assessments
        if result.readiness is ReadinessStatus.BLOCKED
    )
    optional_blocked_stage_ids = tuple(
        result.stage_id
        for definition, result in zip(definitions, stage_assessments, strict=True)
        if definition.stage.optional and result.readiness is ReadinessStatus.BLOCKED
    )

    missing_prerequisites = tuple(
        MissingPrerequisite(
            dependent_stage_id=result.stage_id,
            prerequisite_stage_id=prerequisite_id,
            dependency_group=group.name,
            dependency_mode=group.mode,
        )
        for result in stage_assessments
        for group in result.dependency_assessment.group_assessments
        if not group.satisfied
        for prerequisite_id in group.missing_stage_ids
    )

    limited_stage_ids = tuple(
        result.stage_id
        for result in stage_assessments
        if result.readiness is ReadinessStatus.READY_WITH_LIMITATIONS
    )

    blocking_reasons = tuple(
        f"{result.stage_id}: {reason}"
        for result in required_assessments
        if result.readiness is ReadinessStatus.BLOCKED
        for reason in result.blocking_reasons
    )

    if not required_assessments:
        readiness = ReadinessStatus.NOT_APPLICABLE
    elif blocking_stage_ids:
        readiness = ReadinessStatus.BLOCKED
    elif any(
        result.readiness is ReadinessStatus.READY_WITH_LIMITATIONS
        for result in required_assessments
    ):
        readiness = ReadinessStatus.READY_WITH_LIMITATIONS
    else:
        readiness = ReadinessStatus.READY

    return WorkflowAssessment(
        stage_assessments=stage_assessments,
        readiness=readiness,
        assessed_stage_ids=stage_ids,
        blocking_stage_ids=blocking_stage_ids,
        optional_blocked_stage_ids=optional_blocked_stage_ids,
        missing_prerequisites=missing_prerequisites,
        limited_stage_ids=limited_stage_ids,
        blocking_reasons=blocking_reasons,
    )
