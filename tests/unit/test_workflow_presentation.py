"""Tests for researcher-facing workflow proposal presentation."""

import pytest

from neuroisoform.workflow.dependencies import (
    DependencyGroup,
    DependencyMode,
    StageDependencies,
)
from neuroisoform.workflow.explanation import explain_workflow_proposal
from neuroisoform.workflow.models import (
    Capability,
    ImplementationStatus,
    WorkflowStage,
)
from neuroisoform.workflow.presentation import render_workflow_explanation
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


def make_explanation(definitions, capabilities=(), input_formats=()):
    assessment = assess_workflow(
        definitions,
        capabilities,
        input_formats,
    )
    proposal = build_workflow_proposal(definitions, assessment)
    return explain_workflow_proposal(proposal)


def test_renderer_rejects_non_workflow_explanation():
    with pytest.raises(TypeError, match="WorkflowExplanation"):
        render_workflow_explanation(None)


def test_renderer_includes_workflow_status_and_execution_boundary():
    explanation = make_explanation((make_definition("source"),))

    rendered = render_workflow_explanation(explanation)

    assert "NEUROISOFORM WORKFLOW PROPOSAL" in rendered
    assert "Overall readiness: ready" in rendered
    assert "Approval status: NOT APPROVED" in rendered
    assert "Execution status: NOT STARTED" in rendered
    assert "No workflow stages have been executed." in rendered
    assert "Researcher approval is required before execution." in rendered


def test_renderer_preserves_dependency_order():
    source = make_definition("source")
    downstream = make_definition(
        "downstream",
        dependencies=StageDependencies((DependencyGroup("source", ("source",)),)),
    )

    rendered = render_workflow_explanation(make_explanation((downstream, source)))

    assert rendered.index("Source [source]") < rendered.index("Downstream [downstream]")


def test_renderer_preserves_any_group_semantics():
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

    rendered = render_workflow_explanation(make_explanation((downstream, available)))

    assert "source_alternatives (any): satisfied" in rendered
    assert "Satisfied prerequisites: available_source" in rendered
    assert "Missing prerequisites: unselected_source" in rendered
    assert "Required blocked stages:" in rendered
    assert "    None" in rendered


def test_renderer_distinguishes_required_and_optional_blocked_stages():
    required = make_definition(
        "required",
        status=ImplementationStatus.PLANNED,
    )
    optional = make_definition(
        "optional",
        optional=True,
        status=ImplementationStatus.PLANNED,
    )

    rendered = render_workflow_explanation(make_explanation((required, optional)))

    assert "Required blocked stages:" in rendered
    assert "    - required" in rendered
    assert "Optional blocked stages:" in rendered
    assert "    - optional" in rendered


def test_renderer_includes_missing_capabilities_and_input_formats():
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

    rendered = render_workflow_explanation(
        make_explanation(
            (definition,),
            input_formats=("BAM", "GTF"),
        )
    )

    assert "Missing capabilities:" in rendered
    assert "Planned input formats:" in rendered
    assert "BAM" in rendered
    assert "Unsupported input formats:" in rendered
    assert "GTF" in rendered


def test_renderer_includes_implementation_limitations():
    definition = make_definition(
        "partial",
        status=ImplementationStatus.PARTIAL,
        limitations=("Only STAR junction tables are supported.",),
    )

    rendered = render_workflow_explanation(make_explanation((definition,)))

    assert "Implementation limitations:" in rendered
    assert "Only STAR junction tables are supported." in rendered
    assert "Stages ready with limitations:" in rendered
    assert "    - partial" in rendered


def test_renderer_preserves_blocking_reasons_and_recommendations():
    definition = make_definition(
        "planned_stage",
        status=ImplementationStatus.PLANNED,
    )
    explanation = make_explanation((definition,))

    rendered = render_workflow_explanation(explanation)

    for reason in explanation.blocking_reasons:
        assert reason in rendered

    for recommendation in explanation.recommendations:
        assert recommendation.category.value in rendered
        assert recommendation.stage_id in rendered
        assert recommendation.explanation in rendered
        assert recommendation.suggested_action in rendered


def test_renderer_handles_empty_recommendations_and_optional_only_workflow():
    optional = make_definition("optional", optional=True)
    explanation = make_explanation((optional,))

    rendered = render_workflow_explanation(explanation)

    assert "Overall readiness: not_applicable" in rendered
    assert "No recommendations." in rendered
    assert "Optional blocked stages:" in rendered
    assert "    None" in rendered
