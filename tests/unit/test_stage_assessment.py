"""Tests for unified workflow stage assessment."""

from neuroisoform.workflow.dependencies import (
    DependencyGroup,
    DependencyMode,
    StageDependencies,
)
from neuroisoform.workflow.models import (
    Capability,
    ImplementationStatus,
    ReadinessStatus,
    WorkflowStage,
)
from neuroisoform.workflow.registry import StageDefinition
from neuroisoform.workflow.requirements import (
    RequirementGroup,
    StageRequirements,
)
from neuroisoform.workflow.stage_assessment import assess_stage


def make_definition(
    *,
    status=ImplementationStatus.IMPLEMENTED,
    requirements=StageRequirements(()),
    supported_inputs=(),
    planned_inputs=(),
    limitations=(),
    executor_key=None,
    dependencies=StageDependencies(()),
):
    return StageDefinition(
        stage=WorkflowStage(stage_id="test_stage", name="Test stage"),
        implementation_status=status,
        supported_inputs=supported_inputs,
        planned_inputs=planned_inputs,
        implementation_limitations=limitations,
        executor_key=executor_key,
        dependencies=dependencies,
        requirements=requirements,
    )


def test_implemented_stage_is_ready_without_executor():
    result = assess_stage(make_definition(), (), {})

    assert result.readiness is ReadinessStatus.READY
    assert result.executor_key is None
    assert result.blocking_reasons == ()


def test_partial_stage_is_ready_with_limitations():
    limitation = "Only STAR junction tables are supported."
    definition = make_definition(
        status=ImplementationStatus.PARTIAL,
        limitations=(limitation,),
    )

    result = assess_stage(definition, (), {})

    assert result.readiness is ReadinessStatus.READY_WITH_LIMITATIONS
    assert result.implementation_limitations == (limitation,)
    assert result.blocking_reasons == ()


def test_planned_stage_is_blocked():
    result = assess_stage(
        make_definition(status=ImplementationStatus.PLANNED),
        (),
        {},
    )

    assert result.readiness is ReadinessStatus.BLOCKED
    assert result.blocking_reasons == (
        "Stage implementation is planned and is not currently available.",
    )


def test_missing_capability_blocks_stage():
    requirements = StageRequirements(
        (
            RequirementGroup(
                name="required_evidence",
                capabilities=(Capability("bam_file"),),
            ),
        )
    )

    result = assess_stage(
        make_definition(requirements=requirements),
        (),
        {},
    )

    assert result.readiness is ReadinessStatus.BLOCKED
    assert result.capability_assessment.missing_capabilities == ("bam_file",)
    assert any("bam_file" in reason for reason in result.blocking_reasons)


def test_supported_requested_input_does_not_block_stage():
    result = assess_stage(
        make_definition(supported_inputs=("STAR_SJ_OUT_TAB",)),
        (),
        {},
        requested_input_formats=("STAR_SJ_OUT_TAB",),
    )

    assert result.readiness is ReadinessStatus.READY
    assert result.input_compatibility.assessed
    assert result.input_compatibility.supported_formats == ("STAR_SJ_OUT_TAB",)


def test_planned_and_unsupported_inputs_block_stage():
    result = assess_stage(
        make_definition(
            supported_inputs=("BAM",),
            planned_inputs=("FASTQ",),
        ),
        (),
        {},
        requested_input_formats=("FASTQ", "VCF"),
    )

    assert result.readiness is ReadinessStatus.BLOCKED
    assert result.input_compatibility.planned_formats == ("FASTQ",)
    assert result.input_compatibility.unsupported_formats == ("VCF",)
    assert len(result.blocking_reasons) == 2


def test_unsatisfied_dependencies_block_stage():
    dependencies = StageDependencies(
        (
            DependencyGroup(
                name="prerequisites",
                stage_ids=("reference_validation", "annotation_import"),
                mode=DependencyMode.ALL,
            ),
        )
    )

    result = assess_stage(
        make_definition(dependencies=dependencies),
        (),
        {"reference_validation": ReadinessStatus.BLOCKED},
    )

    assert result.readiness is ReadinessStatus.BLOCKED
    assert result.dependency_assessment.missing_stage_ids == ("annotation_import",)
    assert result.dependency_assessment.not_ready_stage_ids == ("reference_validation",)


def test_ready_with_limitations_dependency_satisfies_prerequisite():
    dependencies = StageDependencies(
        (
            DependencyGroup(
                name="prerequisites",
                stage_ids=("evidence_import",),
            ),
        )
    )

    result = assess_stage(
        make_definition(dependencies=dependencies),
        (),
        {"evidence_import": ReadinessStatus.READY_WITH_LIMITATIONS},
    )

    assert result.readiness is ReadinessStatus.READY
    assert result.dependency_assessment.satisfied


def test_multiple_blockers_are_reported_together():
    requirements = StageRequirements(
        (
            RequirementGroup(
                name="required_evidence",
                capabilities=(Capability("bam_file"),),
            ),
        )
    )
    dependencies = StageDependencies(
        (
            DependencyGroup(
                name="prerequisites",
                stage_ids=("reference_validation",),
            ),
        )
    )

    result = assess_stage(
        make_definition(
            status=ImplementationStatus.PLANNED,
            requirements=requirements,
            planned_inputs=("FASTQ",),
            dependencies=dependencies,
        ),
        (),
        {},
        requested_input_formats=("FASTQ",),
    )

    assert result.readiness is ReadinessStatus.BLOCKED
    assert len(result.blocking_reasons) == 5
    assert any("planned" in reason.lower() for reason in result.blocking_reasons)
    assert any("bam_file" in reason for reason in result.blocking_reasons)
    assert any("FASTQ" in reason for reason in result.blocking_reasons)
    assert any("prerequisites" in reason for reason in result.blocking_reasons)
    assert any("reference_validation" in reason for reason in result.blocking_reasons)


def test_no_requested_formats_are_unassessed_not_blocking():
    result = assess_stage(
        make_definition(
            supported_inputs=("BAM",),
            planned_inputs=("FASTQ",),
        ),
        (),
        {},
    )

    assert result.readiness is ReadinessStatus.READY
    assert not result.input_compatibility.assessed
    assert result.input_compatibility.satisfied
