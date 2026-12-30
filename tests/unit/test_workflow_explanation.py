"""Tests for structured workflow proposal explanations."""

from dataclasses import replace

import pytest

from neuroisoform.workflow.dependencies import (
    DependencyGroup,
    DependencyMode,
    StageDependencies,
)
from neuroisoform.workflow.explanation import (
    explain_workflow_proposal,
)
from neuroisoform.workflow.models import (
    Capability,
    ImplementationStatus,
    ReadinessStatus,
    WorkflowStage,
)
from neuroisoform.workflow.proposal import RecommendationCategory
from neuroisoform.workflow.proposal_builder import build_workflow_proposal
from neuroisoform.workflow.registry import StageDefinition
from neuroisoform.workflow.requirements import (
    RequirementGroup,
    RequirementMode,
    StageRequirements,
)
from neuroisoform.workflow.workflow_assessment import assess_workflow


def make_definition(
    stage_id,
    *,
    name=None,
    optional=False,
    status=ImplementationStatus.IMPLEMENTED,
    dependencies=StageDependencies(()),
    supported_inputs=(),
    planned_inputs=(),
    limitations=(),
    requirements=(),
):
    return StageDefinition(
        stage=WorkflowStage(
            stage_id=stage_id,
            name=name or stage_id.replace("_", " ").title(),
            optional=optional,
        ),
        implementation_status=status,
        dependencies=dependencies,
        supported_inputs=supported_inputs,
        planned_inputs=planned_inputs,
        implementation_limitations=limitations,
        requirements=StageRequirements(requirements),
    )


def make_proposal(definitions, capabilities=(), input_formats=()):
    assessment = assess_workflow(
        definitions,
        capabilities,
        input_formats,
    )
    return build_workflow_proposal(definitions, assessment)


def test_explanations_follow_plan_order_and_match_assessments_by_id():
    source = make_definition("source")
    downstream = make_definition(
        "downstream",
        dependencies=StageDependencies((DependencyGroup("source", ("source",)),)),
    )

    proposal = make_proposal((downstream, source))
    explanation = explain_workflow_proposal(proposal)

    assert tuple(item.stage_id for item in explanation.stage_explanations) == (
        "source",
        "downstream",
    )
    assert explanation.stage_explanations[0].stage_name == "Source"
    assert explanation.stage_explanations[1].stage_name == "Downstream"
    assert explanation.readiness is ReadinessStatus.READY


def test_explanation_preserves_missing_capabilities_and_input_formats():
    definition = make_definition(
        "import",
        supported_inputs=("STAR_SJ_OUT_TAB",),
        planned_inputs=("BAM",),
        requirements=(
            RequirementGroup(
                "required_evidence",
                (Capability("star_sj_file"),),
                RequirementMode.ALL,
            ),
        ),
    )

    proposal = make_proposal(
        (definition,),
        input_formats=("BAM", "GTF"),
    )
    explanation = explain_workflow_proposal(proposal)
    stage = explanation.stage_explanations[0]

    assert stage.missing_capabilities == ("star_sj_file",)
    assert stage.planned_input_formats == ("BAM",)
    assert stage.unsupported_input_formats == ("GTF",)
    assert stage.readiness is ReadinessStatus.BLOCKED


def test_explanation_distinguishes_missing_and_not_ready_prerequisites():
    unavailable = make_definition(
        "unavailable_source",
        status=ImplementationStatus.PLANNED,
    )
    downstream = make_definition(
        "downstream",
        dependencies=StageDependencies(
            (
                DependencyGroup(
                    "required_sources",
                    ("unavailable_source", "unselected_source"),
                    DependencyMode.ALL,
                ),
            )
        ),
    )

    proposal = make_proposal((downstream, unavailable))
    explanation = explain_workflow_proposal(proposal)

    downstream_explanation = next(
        item for item in explanation.stage_explanations if item.stage_id == "downstream"
    )

    assert downstream_explanation.missing_prerequisites == ("unselected_source",)
    assert downstream_explanation.not_ready_prerequisites == ("unavailable_source",)
    assert len(explanation.missing_prerequisites) == 1
    assert explanation.missing_prerequisites[0].prerequisite_stage_id == ("unselected_source")
    assert explanation.missing_prerequisites[0].dependency_mode is (DependencyMode.ALL)


def test_satisfied_any_group_preserves_missing_alternative_without_blocking():
    available = make_definition("available_source")
    downstream = make_definition(
        "downstream",
        dependencies=StageDependencies(
            (
                DependencyGroup(
                    "source_alternatives",
                    ("available_source", "unselected_source"),
                    DependencyMode.ANY,
                ),
            )
        ),
    )

    proposal = make_proposal((downstream, available))
    explanation = explain_workflow_proposal(proposal)

    downstream_explanation = next(
        item for item in explanation.stage_explanations if item.stage_id == "downstream"
    )
    group = downstream_explanation.dependency_groups[0]

    assert group.mode is DependencyMode.ANY
    assert group.satisfied
    assert group.satisfied_stage_ids == ("available_source",)
    assert group.missing_stage_ids == ("unselected_source",)
    assert downstream_explanation.missing_prerequisites == ()
    assert explanation.readiness is ReadinessStatus.READY


def test_optional_blocked_stage_is_separate_from_workflow_blockers():
    required = make_definition("required")
    optional = make_definition(
        "optional",
        optional=True,
        status=ImplementationStatus.PLANNED,
    )

    proposal = make_proposal((required, optional))
    explanation = explain_workflow_proposal(proposal)

    assert explanation.readiness is ReadinessStatus.READY
    assert explanation.blocking_stage_ids == ()
    assert explanation.optional_blocked_stage_ids == ("optional",)
    assert (
        next(
            item for item in explanation.stage_explanations if item.stage_id == "optional"
        ).readiness
        is ReadinessStatus.BLOCKED
    )


def test_explanation_preserves_partial_implementation_limitations():
    partial = make_definition(
        "partial",
        status=ImplementationStatus.PARTIAL,
        limitations=("Only STAR junction tables are supported.",),
    )

    proposal = make_proposal((partial,))
    explanation = explain_workflow_proposal(proposal)
    stage = explanation.stage_explanations[0]

    assert explanation.readiness is ReadinessStatus.READY_WITH_LIMITATIONS
    assert explanation.limited_stage_ids == ("partial",)
    assert stage.implementation_status is ImplementationStatus.PARTIAL
    assert stage.limitations == ("Only STAR junction tables are supported.",)


def test_explanation_preserves_blocking_reasons_and_recommendations():
    planned = make_definition(
        "planned_stage",
        status=ImplementationStatus.PLANNED,
    )

    proposal = make_proposal((planned,))
    explanation = explain_workflow_proposal(proposal)

    assert explanation.readiness is ReadinessStatus.BLOCKED
    assert explanation.blocking_stage_ids == ("planned_stage",)
    assert explanation.blocking_reasons == proposal.assessment.blocking_reasons
    assert explanation.stage_explanations[0].blocking_reasons == (
        proposal.assessment.stage_assessments[0].blocking_reasons
    )
    assert explanation.recommendations is proposal.recommendations
    assert explanation.recommendations[0].category is (RecommendationCategory.IMPLEMENTATION_GAP)


def test_optional_only_workflow_preserves_not_applicable_readiness():
    optional = make_definition(
        "optional",
        optional=True,
    )

    proposal = make_proposal((optional,))
    explanation = explain_workflow_proposal(proposal)

    assert explanation.readiness is ReadinessStatus.NOT_APPLICABLE
    assert len(explanation.stage_explanations) == 1


def test_explanation_rejects_non_proposal_input():
    with pytest.raises(TypeError, match="WorkflowProposal"):
        explain_workflow_proposal(None)


def test_explanation_rejects_duplicate_stage_assessment_ids():
    definition = make_definition("stage")
    proposal = make_proposal((definition,))

    malformed_assessment = replace(
        proposal.assessment,
        stage_assessments=(
            *proposal.assessment.stage_assessments,
            *proposal.assessment.stage_assessments,
        ),
    )
    malformed_proposal = replace(
        proposal,
        assessment=malformed_assessment,
    )

    with pytest.raises(ValueError, match="must be unique"):
        explain_workflow_proposal(malformed_proposal)
