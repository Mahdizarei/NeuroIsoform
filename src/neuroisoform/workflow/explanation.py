"""Create structured researcher-facing explanations of workflow proposals."""

from dataclasses import dataclass

from neuroisoform.workflow.dependency_assessment import DependencyGroupAssessment
from neuroisoform.workflow.models import ImplementationStatus, ReadinessStatus
from neuroisoform.workflow.proposal import (
    ProposalRecommendation,
    WorkflowProposal,
)
from neuroisoform.workflow.workflow_assessment import MissingPrerequisite


@dataclass(frozen=True, slots=True)
class StageExplanation:
    """Structured explanation of one proposed workflow stage."""

    stage_id: str
    stage_name: str
    readiness: ReadinessStatus
    implementation_status: ImplementationStatus
    missing_capabilities: tuple[str, ...]
    planned_input_formats: tuple[str, ...]
    unsupported_input_formats: tuple[str, ...]
    missing_prerequisites: tuple[str, ...]
    not_ready_prerequisites: tuple[str, ...]
    dependency_groups: tuple[DependencyGroupAssessment, ...]
    limitations: tuple[str, ...]
    blocking_reasons: tuple[str, ...]


@dataclass(frozen=True, slots=True)
class WorkflowExplanation:
    """Structured explanation of an entire workflow proposal."""

    readiness: ReadinessStatus
    stage_explanations: tuple[StageExplanation, ...]
    blocking_stage_ids: tuple[str, ...]
    optional_blocked_stage_ids: tuple[str, ...]
    limited_stage_ids: tuple[str, ...]
    missing_prerequisites: tuple[MissingPrerequisite, ...]
    blocking_reasons: tuple[str, ...]
    recommendations: tuple[ProposalRecommendation, ...]


def explain_workflow_proposal(
    proposal: WorkflowProposal,
) -> WorkflowExplanation:
    """Explain an existing proposal without reassessing or executing it."""
    if not isinstance(proposal, WorkflowProposal):
        raise TypeError("proposal must be a WorkflowProposal")

    assessment = proposal.assessment

    assessments_by_id = {item.stage_id: item for item in assessment.stage_assessments}

    if len(assessments_by_id) != len(assessment.stage_assessments):
        raise ValueError("Stage assessment IDs must be unique")

    planned_ids = tuple(item.stage.stage_id for item in proposal.plan.stages)

    if set(assessments_by_id) != set(planned_ids):
        raise ValueError("Stage assessment records must match the proposed plan stages")

    stage_explanations: list[StageExplanation] = []

    for planned_stage in proposal.plan.stages:
        stage_id = planned_stage.stage.stage_id
        stage_assessment = assessments_by_id[stage_id]

        capability_result = stage_assessment.capability_assessment
        input_result = stage_assessment.input_compatibility
        dependency_result = stage_assessment.dependency_assessment

        stage_explanations.append(
            StageExplanation(
                stage_id=stage_id,
                stage_name=planned_stage.stage.name,
                readiness=stage_assessment.readiness,
                implementation_status=stage_assessment.implementation_status,
                missing_capabilities=capability_result.missing_capabilities,
                planned_input_formats=input_result.planned_formats,
                unsupported_input_formats=input_result.unsupported_formats,
                missing_prerequisites=dependency_result.missing_stage_ids,
                not_ready_prerequisites=dependency_result.not_ready_stage_ids,
                dependency_groups=dependency_result.group_assessments,
                limitations=stage_assessment.implementation_limitations,
                blocking_reasons=stage_assessment.blocking_reasons,
            )
        )

    return WorkflowExplanation(
        readiness=assessment.readiness,
        stage_explanations=tuple(stage_explanations),
        blocking_stage_ids=assessment.blocking_stage_ids,
        optional_blocked_stage_ids=assessment.optional_blocked_stage_ids,
        limited_stage_ids=assessment.limited_stage_ids,
        missing_prerequisites=assessment.missing_prerequisites,
        blocking_reasons=assessment.blocking_reasons,
        recommendations=proposal.recommendations,
    )
