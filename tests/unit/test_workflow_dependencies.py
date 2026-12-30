"""Tests for workflow dependency models."""

import pytest

from neuroisoform.workflow.dependencies import (
    DependencyGroup,
    DependencyMode,
    StageDependencies,
)


def test_dependency_group_defaults_to_all():
    group = DependencyGroup("input", ("bam_import", "reference_check"))

    assert group.mode is DependencyMode.ALL


def test_any_dependency_group():
    group = DependencyGroup(
        "alignment_input",
        ("bam_import", "cram_import"),
        DependencyMode.ANY,
    )

    assert group.mode is DependencyMode.ANY
    assert len(group.stage_ids) == 2


def test_all_dependency_group():
    group = DependencyGroup(
        "reference",
        ("genome_check", "annotation_check"),
        DependencyMode.ALL,
    )

    assert group.mode is DependencyMode.ALL


def test_empty_group_name_is_rejected():
    with pytest.raises(ValueError, match="name must not be empty"):
        DependencyGroup(" ", ("bam_import",))


def test_empty_stage_ids_are_rejected():
    with pytest.raises(ValueError, match="must contain stage IDs"):
        DependencyGroup("input", ())


def test_blank_stage_id_is_rejected():
    with pytest.raises(ValueError, match="must not be empty"):
        DependencyGroup("input", ("bam_import", " "))


def test_duplicate_stage_ids_are_rejected():
    with pytest.raises(ValueError, match="must be unique"):
        DependencyGroup("input", ("bam_import", "bam_import"))


def test_stage_dependencies_accept_multiple_groups():
    dependencies = StageDependencies(
        (
            DependencyGroup("input", ("bam_import", "star_import"), DependencyMode.ANY),
            DependencyGroup("reference", ("reference_check",)),
        )
    )

    assert len(dependencies.groups) == 2


def test_duplicate_group_names_are_rejected():
    with pytest.raises(ValueError, match="group names must be unique"):
        StageDependencies(
            (
                DependencyGroup("input", ("bam_import",)),
                DependencyGroup("input", ("star_import",)),
            )
        )


def test_empty_stage_dependencies_are_allowed():
    dependencies = StageDependencies(())

    assert dependencies.groups == ()


def test_dependency_group_is_immutable():
    group = DependencyGroup("input", ("bam_import",))

    with pytest.raises(AttributeError):
        group.name = "changed"
