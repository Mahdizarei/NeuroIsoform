"""Tests for researcher-facing workflow proposal construction."""

import pytest

from neuroisoform.workflow.dependencies import DependencyGroup, StageDependencies
from neuroisoform.workflow.models import (
    ExecutionStatus,
    ImplementationStatus,
    ReadinessStatus,
    WorkflowStage,
)
from neuroisoform.workflow.proposal import RecommendationCategory
from neuroisoform.workflow.proposal_builder import build_workflow_proposal
from neuroisoform.workflow.registry import StageDefinition
from neuroisoform.workflow.workflow_assessment import assess_workflow


def make_definition(
    stage_id,
    *,
    optional=False,
    status=ImplementationStatus.IMPLEMENTED,
    dependencies=StageDependencies(()),
    supported_inputs=(),
    planned_inputs=(),
    limitations=(),
    requirements=(),
):
    from neuroisoform.workflow.requirements import StageRequirements

    return StageDefinition(
        stage=WorkflowStage(
            stage_id=stage_id,
            name=stage_id.replace("_", " ").title(),
            optional=optional,
        ),
        implementation_status=status,
        dependencies=dependencies,
        supported_inputs=supported_inputs,
        planned_inputs=planned_inputs,
        implementation_limitations=limitations,
        requirements=StageRequirements(requirements),
    )


def build(definitions, capabilities=(), input_formats=()):
    assessment = assess_workflow(definitions, capabilities, input_formats)
    return build_workflow_proposal(definitions, assessment)


def test_plan_is_dependency_ordered_but_assessment_preserves_selection_order():
    source = make_definition("source")
    downstream = make_definition(
        "downstream",
        dependencies=StageDependencies((DependencyGroup("source", ("source",)),)),
    )

    proposal = build((downstream, source))

    assert tuple(item.stage.stage_id for item in proposal.plan.stages) == (
        "source",
        "downstream",
    )
    assert proposal.assessment.assessed_stage_ids == ("downstream", "source")
    assert tuple(item.stage_id for item in proposal.assessment.stage_assessments) == (
        "downstream",
        "source",
    )


def test_plan_preserves_blocked_optional_and_partial_stages():
    required = make_definition("required")
    optional = make_definition(
        "optional",
        optional=True,
        status=ImplementationStatus.PLANNED,
    )
    partial = make_definition(
        "partial",
        status=ImplementationStatus.PARTIAL,
        limitations=("Only STAR junction tables are supported.",),
    )

    proposal = build((required, optional, partial))
    planned = {item.stage.stage_id: item for item in proposal.plan.stages}

    assert planned["required"].readiness is ReadinessStatus.READY
    assert planned["optional"].readiness is ReadinessStatus.BLOCKED
    assert planned["partial"].readiness is ReadinessStatus.READY_WITH_LIMITATIONS
    assert planned["partial"].limitations == ("Only STAR junction tables are supported.",)
    assert proposal.assessment.readiness is ReadinessStatus.READY_WITH_LIMITATIONS


def test_missing_capability_generates_unresolved_recommendation():
    from neuroisoform.workflow.models import Capability
    from neuroisoform.workflow.requirements import RequirementGroup, RequirementMode

    definition = make_definition(
        "import",
        requirements=(
            RequirementGroup(
                "required_evidence",
                (Capability("star_sj_file"),),
                RequirementMode.ALL,
            ),
        ),
    )

    proposal = build((definition,))
    recommendation = proposal.recommendations[0]

    assert recommendation.category is RecommendationCategory.UNRESOLVED
    assert recommendation.stage_id == "import"
    assert recommendation.capability_name == "star_sj_file"
    assert "star_sj_file" in recommendation.explanation
    assert proposal.plan.stages[0].missing_capabilities == ("star_sj_file",)


def test_input_formats_generate_grounded_recommendation_categories():
    definition = make_definition(
        "import",
        supported_inputs=("STAR_SJ_OUT_TAB",),
        planned_inputs=("BAM",),
    )

    proposal = build(
        (definition,),
        input_formats=("BAM", "GTF"),
    )

    planned = next(item for item in proposal.recommendations if "BAM" in item.explanation)
    unsupported = next(item for item in proposal.recommendations if "GTF" in item.explanation)

    assert planned.category is RecommendationCategory.IMPLEMENTATION_GAP
    assert unsupported.category is RecommendationCategory.UNRESOLVED
    assert proposal.plan.stages[0].readiness is ReadinessStatus.BLOCKED


def test_missing_and_not_ready_prerequisites_generate_upstream_recommendations():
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
                ),
            )
        ),
    )

    proposal = build((downstream, unavailable))

    upstream = [
        item
        for item in proposal.recommendations
        if item.category is RecommendationCategory.UPSTREAM_STAGE
    ]

    assert {(item.stage_id, item.prerequisite_stage_id) for item in upstream} == {
        ("downstream", "unavailable_source"),
        ("downstream", "unselected_source"),
    }

    downstream_plan = next(
        item for item in proposal.plan.stages if item.stage.stage_id == "downstream"
    )
    assert downstream_plan.unmet_dependencies == (
        "unselected_source",
        "unavailable_source",
    )


def test_satisfied_any_group_does_not_recommend_missing_alternative():
    source = make_definition("available_source")
    downstream = make_definition(
        "downstream",
        dependencies=StageDependencies(
            (
                DependencyGroup(
                    "source_alternatives",
                    ("available_source", "unselected_source"),
                    mode="any",
                ),
            )
        ),
    )

    proposal = build((downstream, source))

    assert not any(
        item.prerequisite_stage_id == "unselected_source" for item in proposal.recommendations
    )
    assert proposal.plan.stages[1].readiness is ReadinessStatus.READY


def test_proposal_is_unapproved_and_all_stages_are_not_started():
    definitions = (
        make_definition("first"),
        make_definition("second"),
    )

    proposal = build(definitions)

    assert proposal.plan.approved is False
    assert all(item.execution is ExecutionStatus.NOT_STARTED for item in proposal.plan.stages)


def test_builder_rejects_selection_that_does_not_match_assessment():
    definition = make_definition("selected")
    assessment = assess_workflow((definition,), ())

    with pytest.raises(ValueError, match="must match"):
        build_workflow_proposal((), assessment)


def test_builder_rejects_duplicate_selected_stage_ids():
    definition = make_definition("duplicate")
    assessment = assess_workflow((definition,), ())

    with pytest.raises(ValueError, match="must be unique"):
        build_workflow_proposal((definition, definition), assessment)
