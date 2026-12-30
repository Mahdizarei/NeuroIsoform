from neuroisoform.workflow.dependencies import (
    DependencyGroup,
    DependencyMode,
    StageDependencies,
)
from neuroisoform.workflow.dependency_assessment import (
    assess_dependencies,
)
from neuroisoform.workflow.models import ReadinessStatus


def test_empty_dependencies_are_satisfied():
    result = assess_dependencies(StageDependencies(()), {})

    assert result.satisfied
    assert result.group_assessments == ()
    assert result.missing_stage_ids == ()
    assert result.not_ready_stage_ids == ()


def test_all_group_requires_every_stage_to_be_ready():
    dependencies = StageDependencies(
        (
            DependencyGroup(
                name="inputs",
                stage_ids=("input_validation", "reference_validation"),
                mode=DependencyMode.ALL,
            ),
        )
    )

    result = assess_dependencies(
        dependencies,
        {"input_validation": ReadinessStatus.READY},
    )

    assert not result.satisfied
    assert result.missing_stage_ids == ("reference_validation",)
    assert result.unsatisfied_groups == ("inputs",)


def test_any_group_passes_when_one_alternative_is_ready():
    dependencies = StageDependencies(
        (
            DependencyGroup(
                name="junction_source",
                stage_ids=("star_import", "bam_extraction"),
                mode=DependencyMode.ANY,
            ),
        )
    )

    result = assess_dependencies(
        dependencies,
        {"star_import": ReadinessStatus.READY},
    )

    assert result.satisfied
    assert result.missing_stage_ids == ()
    assert result.not_ready_stage_ids == ()
    assert result.group_assessments[0].missing_stage_ids == ("bam_extraction",)


def test_any_group_fails_when_no_alternative_is_ready():
    dependencies = StageDependencies(
        (
            DependencyGroup(
                name="junction_source",
                stage_ids=("star_import", "bam_extraction"),
                mode=DependencyMode.ANY,
            ),
        )
    )

    result = assess_dependencies(
        dependencies,
        {"star_import": ReadinessStatus.BLOCKED},
    )

    assert not result.satisfied
    assert result.not_ready_stage_ids == ("star_import",)
    assert result.missing_stage_ids == ("bam_extraction",)


def test_ready_with_limitations_satisfies_dependency():
    dependencies = StageDependencies(
        (
            DependencyGroup(
                name="analysis",
                stage_ids=("quality_control",),
            ),
        )
    )

    result = assess_dependencies(
        dependencies,
        {
            "quality_control": ReadinessStatus.READY_WITH_LIMITATIONS,
        },
    )

    assert result.satisfied


def test_not_applicable_does_not_satisfy_dependency():
    dependencies = StageDependencies(
        (
            DependencyGroup(
                name="analysis",
                stage_ids=("quality_control",),
            ),
        )
    )

    result = assess_dependencies(
        dependencies,
        {"quality_control": ReadinessStatus.NOT_APPLICABLE},
    )

    assert not result.satisfied
    assert result.not_ready_stage_ids == ("quality_control",)


def test_multiple_groups_are_combined_with_and():
    dependencies = StageDependencies(
        (
            DependencyGroup(
                name="input",
                stage_ids=("input_validation",),
            ),
            DependencyGroup(
                name="reference",
                stage_ids=("reference_validation",),
            ),
        )
    )

    result = assess_dependencies(
        dependencies,
        {"input_validation": ReadinessStatus.READY},
    )

    assert not result.satisfied
    assert result.unsatisfied_groups == ("reference",)
