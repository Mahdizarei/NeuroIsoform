"""Tests for aggregate workflow readiness assessment."""

import pytest

from neuroisoform.workflow.dependencies import (
    DependencyGroup,
    DependencyMode,
    StageDependencies,
)
from neuroisoform.workflow.models import (
    ImplementationStatus,
    ReadinessStatus,
    WorkflowStage,
)
from neuroisoform.workflow.registry import StageDefinition
from neuroisoform.workflow.workflow_assessment import assess_workflow


def make_definition(
    stage_id,
    *,
    optional=False,
    status=ImplementationStatus.IMPLEMENTED,
    dependencies=StageDependencies(()),
    limitations=(),
):
    return StageDefinition(
        stage=WorkflowStage(stage_id=stage_id, name=stage_id, optional=optional),
        implementation_status=status,
        dependencies=dependencies,
        implementation_limitations=limitations,
    )


def test_empty_selection_is_not_applicable():
    result = assess_workflow((), ())
    assert result.readiness is ReadinessStatus.NOT_APPLICABLE
    assert result.stage_assessments == ()


def test_ready_required_stage_produces_ready_workflow():
    result = assess_workflow((make_definition("source"),), ())
    assert result.readiness is ReadinessStatus.READY


def test_planned_required_stage_blocks_workflow():
    result = assess_workflow((make_definition("planned", status=ImplementationStatus.PLANNED),), ())
    assert result.readiness is ReadinessStatus.BLOCKED
    assert result.blocking_stage_ids == ("planned",)
    assert result.blocking_reasons


def test_optional_blocked_stage_does_not_block_ready_workflow():
    required = make_definition("required")
    optional = make_definition("optional", optional=True, status=ImplementationStatus.PLANNED)
    result = assess_workflow((required, optional), ())
    assert result.readiness is ReadinessStatus.READY
    assert result.stage_assessments[1].readiness is ReadinessStatus.BLOCKED


def test_optional_only_selection_is_not_applicable():
    optional = make_definition("optional", optional=True, status=ImplementationStatus.PLANNED)
    result = assess_workflow((optional,), ())
    assert result.readiness is ReadinessStatus.NOT_APPLICABLE
    assert result.stage_assessments[0].readiness is ReadinessStatus.BLOCKED


def test_required_stage_depending_on_blocked_optional_stage_is_blocked():
    optional = make_definition(
        "optional_source", optional=True, status=ImplementationStatus.PLANNED
    )
    required = make_definition(
        "required_analysis",
        dependencies=StageDependencies((DependencyGroup("source", ("optional_source",)),)),
    )
    result = assess_workflow((required, optional), ())
    assert result.readiness is ReadinessStatus.BLOCKED
    assert result.blocking_stage_ids == ("required_analysis",)
    assert result.stage_assessments[0].dependency_assessment.not_ready_stage_ids == (
        "optional_source",
    )


def test_missing_unselected_prerequisite_blocks_required_stage():
    required = make_definition(
        "analysis",
        dependencies=StageDependencies((DependencyGroup("source", ("unselected_source",)),)),
    )
    result = assess_workflow((required,), ())
    assert result.readiness is ReadinessStatus.BLOCKED
    assert result.stage_assessments[0].dependency_assessment.missing_stage_ids == (
        "unselected_source",
    )


def test_dependency_order_preserves_original_selection_order():
    source = make_definition("source")
    downstream = make_definition(
        "downstream",
        dependencies=StageDependencies((DependencyGroup("source", ("source",)),)),
    )
    result = assess_workflow((downstream, source), ())
    assert result.assessed_stage_ids == ("downstream", "source")
    assert tuple(item.stage_id for item in result.stage_assessments) == (
        "downstream",
        "source",
    )
    assert result.readiness is ReadinessStatus.READY


def test_any_dependency_accepts_one_ready_selected_alternative():
    source = make_definition("available_source")
    downstream = make_definition(
        "downstream",
        dependencies=StageDependencies(
            (
                DependencyGroup(
                    "alternatives",
                    ("available_source", "unselected_source"),
                    DependencyMode.ANY,
                ),
            )
        ),
    )
    result = assess_workflow((downstream, source), ())
    assert result.readiness is ReadinessStatus.READY
    assert result.stage_assessments[0].dependency_assessment.satisfied


def test_required_partial_stage_produces_ready_with_limitations():
    partial = make_definition(
        "partial",
        status=ImplementationStatus.PARTIAL,
        limitations=("Some formats are not supported.",),
    )
    result = assess_workflow((partial,), ())
    assert result.readiness is ReadinessStatus.READY_WITH_LIMITATIONS
    assert result.limited_stage_ids == ("partial",)


def test_duplicate_selected_stage_ids_are_rejected():
    definition = make_definition("duplicate")
    with pytest.raises(ValueError, match="must be unique"):
        assess_workflow((definition, definition), ())


def test_selected_dependency_cycle_is_rejected():
    first = make_definition(
        "first",
        dependencies=StageDependencies((DependencyGroup("second", ("second",)),)),
    )
    second = make_definition(
        "second",
        dependencies=StageDependencies((DependencyGroup("first", ("first",)),)),
    )
    with pytest.raises(ValueError, match="Circular workflow dependency"):
        assess_workflow((first, second), ())


def test_optional_partial_stage_does_not_downgrade_workflow_readiness():
    required = make_definition("required")
    optional_partial = make_definition(
        "optional_partial",
        optional=True,
        status=ImplementationStatus.PARTIAL,
        limitations=("Some formats are not supported.",),
    )

    result = assess_workflow((required, optional_partial), ())

    assert result.readiness is ReadinessStatus.READY
    assert result.limited_stage_ids == ("optional_partial",)
    assert result.stage_assessments[1].readiness is (ReadinessStatus.READY_WITH_LIMITATIONS)


def test_missing_prerequisite_is_reported_with_dependent_and_group():
    required = make_definition(
        "analysis",
        dependencies=StageDependencies((DependencyGroup("source_data", ("missing_source",)),)),
    )

    result = assess_workflow((required,), ())

    assert len(result.missing_prerequisites) == 1
    missing = result.missing_prerequisites[0]
    assert missing.dependent_stage_id == "analysis"
    assert missing.prerequisite_stage_id == "missing_source"
    assert missing.dependency_group == "source_data"
    assert missing.dependency_mode is DependencyMode.ALL


def test_missing_alternative_in_satisfied_any_group_is_not_reported():
    source = make_definition("available_source")
    downstream = make_definition(
        "downstream",
        dependencies=StageDependencies(
            (
                DependencyGroup(
                    "source_alternatives",
                    ("available_source", "missing_source"),
                    DependencyMode.ANY,
                ),
            )
        ),
    )

    result = assess_workflow((downstream, source), ())

    assert result.readiness is ReadinessStatus.READY
    assert result.missing_prerequisites == ()


def test_blocked_optional_stage_is_reported_separately():
    required = make_definition("required")
    optional = make_definition(
        "optional",
        optional=True,
        status=ImplementationStatus.PLANNED,
    )

    result = assess_workflow((required, optional), ())

    assert result.readiness is ReadinessStatus.READY
    assert result.blocking_stage_ids == ()
    assert result.optional_blocked_stage_ids == ("optional",)


def test_shared_missing_prerequisite_is_reported_for_each_dependent():
    first = make_definition(
        "first_analysis",
        dependencies=StageDependencies((DependencyGroup("source", ("missing_source",)),)),
    )
    second = make_definition(
        "second_analysis",
        dependencies=StageDependencies((DependencyGroup("source", ("missing_source",)),)),
    )

    result = assess_workflow((first, second), ())

    assert tuple(
        (item.dependent_stage_id, item.prerequisite_stage_id)
        for item in result.missing_prerequisites
    ) == (
        ("first_analysis", "missing_source"),
        ("second_analysis", "missing_source"),
    )
