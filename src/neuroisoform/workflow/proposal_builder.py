"""Build researcher-facing workflow proposals from completed assessments."""

from neuroisoform.workflow.models import (
    ExecutionStatus,
    ImplementationStatus,
    PlannedStage,
    WorkflowPlan,
)
from neuroisoform.workflow.proposal import (
    ProposalRecommendation,
    RecommendationCategory,
    WorkflowProposal,
)
from neuroisoform.workflow.registry import StageDefinition
from neuroisoform.workflow.stage_assessment import StageAssessment
from neuroisoform.workflow.workflow_assessment import (
    WorkflowAssessment,
    order_stage_definitions,
)


def _recommendations_for_stage(
    definition: StageDefinition,
    assessment: StageAssessment,
) -> tuple[ProposalRecommendation, ...]:
    """Generate recommendations grounded in one stage's assessment."""
    stage_id = assessment.stage_id
    recommendations: list[ProposalRecommendation] = []

    if assessment.implementation_status is ImplementationStatus.PLANNED:
        recommendations.append(
            ProposalRecommendation(
                category=RecommendationCategory.IMPLEMENTATION_GAP,
                stage_id=stage_id,
                explanation="This stage is planned but is not currently implemented.",
                suggested_action="Review the implementation gap before including this stage.",
            )
        )

    for capability in assessment.capability_assessment.missing_capabilities:
        recommendations.append(
            ProposalRecommendation(
                category=RecommendationCategory.UNRESOLVED,
                stage_id=stage_id,
                explanation=(
                    f"Required capability '{capability}' has not been declared available."
                ),
                suggested_action=(
                    f"Determine how capability '{capability}' can be made available."
                ),
                capability_name=capability,
            )
        )

    for input_format in assessment.input_compatibility.planned_formats:
        recommendations.append(
            ProposalRecommendation(
                category=RecommendationCategory.IMPLEMENTATION_GAP,
                stage_id=stage_id,
                explanation=(f"Input format '{input_format}' is planned but is not yet supported."),
                suggested_action=(
                    f"Wait for or develop support for '{input_format}' before using this stage."
                ),
            )
        )

    for input_format in assessment.input_compatibility.unsupported_formats:
        recommendations.append(
            ProposalRecommendation(
                category=RecommendationCategory.UNRESOLVED,
                stage_id=stage_id,
                explanation=f"Input format '{input_format}' is not supported by this stage.",
                suggested_action=(
                    f"Identify a supported input format or an appropriate alternative workflow "
                    f"for '{input_format}'."
                ),
            )
        )

    dependency_result = assessment.dependency_assessment

    for prerequisite_id in dependency_result.missing_stage_ids:
        recommendations.append(
            ProposalRecommendation(
                category=RecommendationCategory.UPSTREAM_STAGE,
                stage_id=stage_id,
                explanation=(f"Required prerequisite stage '{prerequisite_id}' was not selected."),
                suggested_action=(
                    f"Consider including prerequisite stage '{prerequisite_id}' in the workflow."
                ),
                prerequisite_stage_id=prerequisite_id,
            )
        )

    for prerequisite_id in dependency_result.not_ready_stage_ids:
        recommendations.append(
            ProposalRecommendation(
                category=RecommendationCategory.UPSTREAM_STAGE,
                stage_id=stage_id,
                explanation=(f"Selected prerequisite stage '{prerequisite_id}' is not ready."),
                suggested_action=(
                    f"Resolve the readiness blockers for prerequisite stage '{prerequisite_id}'."
                ),
                prerequisite_stage_id=prerequisite_id,
            )
        )

    return tuple(recommendations)


def build_workflow_proposal(
    selected_stages: tuple[StageDefinition, ...] | list[StageDefinition],
    assessment: WorkflowAssessment,
) -> WorkflowProposal:
    """Build an unapproved, non-executing proposal from a completed assessment."""
    definitions = tuple(selected_stages)
    selected_ids = tuple(item.stage.stage_id for item in definitions)

    if len(selected_ids) != len(set(selected_ids)):
        raise ValueError("Selected workflow stage IDs must be unique")

    if set(selected_ids) != set(assessment.assessed_stage_ids):
        raise ValueError("Selected stages must match the stage IDs in the workflow assessment")

    assessments_by_id = {item.stage_id: item for item in assessment.stage_assessments}

    if len(assessments_by_id) != len(assessment.stage_assessments) or set(assessments_by_id) != set(
        selected_ids
    ):
        raise ValueError("Workflow assessment records must match the selected stage IDs")

    ordered_definitions = order_stage_definitions(definitions)

    planned_stages: list[PlannedStage] = []
    recommendations: list[ProposalRecommendation] = []

    for definition in ordered_definitions:
        stage_assessment = assessments_by_id[definition.stage.stage_id]
        dependency_result = stage_assessment.dependency_assessment

        unmet_dependencies = tuple(
            dict.fromkeys(
                (
                    *dependency_result.missing_stage_ids,
                    *dependency_result.not_ready_stage_ids,
                )
            )
        )

        planned_stages.append(
            PlannedStage(
                stage=definition.stage,
                readiness=stage_assessment.readiness,
                execution=ExecutionStatus.NOT_STARTED,
                missing_capabilities=(stage_assessment.capability_assessment.missing_capabilities),
                unmet_dependencies=unmet_dependencies,
                limitations=stage_assessment.implementation_limitations,
            )
        )

        recommendations.extend(_recommendations_for_stage(definition, stage_assessment))

    plan = WorkflowPlan(stages=tuple(planned_stages), approved=False)

    return WorkflowProposal(
        assessment=assessment,
        plan=plan,
        recommendations=tuple(recommendations),
    )
