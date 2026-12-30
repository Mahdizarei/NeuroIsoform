import pytest

from neuroisoform.workflow.models import (
    Capability,
    ExecutionStatus,
    ImplementationStatus,
    PlannedStage,
    ReadinessStatus,
    WorkflowPlan,
    WorkflowStage,
)


def test_capability_accepts_name_and_description():
    capability = Capability("junction_counts", "Read-supported splice junctions")
    assert capability.name == "junction_counts"
    assert capability.description == "Read-supported splice junctions"


def test_capability_rejects_empty_name():
    with pytest.raises(ValueError, match="Capability name"):
        Capability("   ")


def test_workflow_stage_accepts_identity_capabilities_and_optionality():
    stage = WorkflowStage(
        stage_id="splicing",
        name="Alternative splicing",
        requires=(Capability("junction_counts"),),
        optional=True,
    )
    assert stage.stage_id == "splicing"
    assert stage.name == "Alternative splicing"
    assert {item.name for item in stage.requires} == {"junction_counts"}
    assert stage.optional is True


@pytest.mark.parametrize(
    ("stage_id", "name"),
    [("", "Import"), ("import", "   ")],
)
def test_workflow_stage_rejects_empty_identity(stage_id, name):
    with pytest.raises(ValueError, match="Stage ID and name"):
        WorkflowStage(stage_id=stage_id, name=name)


def test_workflow_plan_is_unapproved_by_default():
    stage = WorkflowStage(stage_id="import", name="Import")
    plan = WorkflowPlan(stages=(PlannedStage(stage=stage, readiness=ReadinessStatus.READY),))
    assert plan.approved is False
    assert plan.stages[0].readiness is ReadinessStatus.READY
    assert plan.stages[0].execution is ExecutionStatus.NOT_STARTED


def test_workflow_plan_rejects_duplicate_stage_ids():
    stage = WorkflowStage(stage_id="import", name="Import")
    planned = PlannedStage(stage=stage, readiness=ReadinessStatus.READY)
    with pytest.raises(ValueError, match="stage IDs must be unique"):
        WorkflowPlan(stages=(planned, planned))


@pytest.mark.parametrize(
    ("status", "expected"),
    [
        (ImplementationStatus.IMPLEMENTED, "implemented"),
        (ImplementationStatus.PARTIAL, "partial"),
        (ImplementationStatus.PLANNED, "planned"),
    ],
)
def test_implementation_status_values(status, expected):
    assert status.value == expected


def test_readiness_and_execution_are_independent():
    stage = WorkflowStage(stage_id="analysis", name="Analysis")
    planned = PlannedStage(
        stage=stage,
        readiness=ReadinessStatus.READY_WITH_LIMITATIONS,
        execution=ExecutionStatus.NOT_STARTED,
        limitations=("No biological replicates",),
    )
    assert planned.readiness is ReadinessStatus.READY_WITH_LIMITATIONS
    assert planned.execution is ExecutionStatus.NOT_STARTED
    assert planned.limitations == ("No biological replicates",)


def test_blocked_stage_can_remain_unstarted():
    stage = WorkflowStage(stage_id="analysis", name="Analysis")
    planned = PlannedStage(
        stage=stage,
        readiness=ReadinessStatus.BLOCKED,
    )
    assert planned.execution is ExecutionStatus.NOT_STARTED
