"""Tests for workflow capability assessment."""

import pytest

from neuroisoform.workflow.assessment import assess_requirements
from neuroisoform.workflow.models import Capability
from neuroisoform.workflow.requirements import (
    RequirementGroup,
    RequirementMode,
    StageRequirements,
)


def test_any_group_satisfied_by_one_available_capability():
    requirements = StageRequirements(
        (
            RequirementGroup(
                "alignment_input",
                (Capability("bam"), Capability("cram")),
                RequirementMode.ANY,
            ),
        )
    )

    result = assess_requirements(requirements, {"bam"})

    assert result.satisfied
    assert result.satisfied_capabilities == ("bam",)
    assert result.missing_capabilities == ()
    assert result.unsatisfied_groups == ()


def test_any_group_blocked_when_no_alternative_is_available():
    requirements = StageRequirements(
        (
            RequirementGroup(
                "alignment_input",
                (Capability("bam"), Capability("cram")),
                RequirementMode.ANY,
            ),
        )
    )

    result = assess_requirements(requirements, set())

    assert not result.satisfied
    assert result.missing_capabilities == ("bam", "cram")
    assert result.unsatisfied_groups == ("alignment_input",)


def test_all_group_requires_every_capability():
    requirements = StageRequirements(
        (
            RequirementGroup(
                "reference",
                (Capability("genome_reference"), Capability("genome_assembly")),
            ),
        )
    )

    result = assess_requirements(
        requirements,
        {"genome_reference"},
    )

    assert not result.satisfied
    assert result.satisfied_capabilities == ("genome_reference",)
    assert result.missing_capabilities == ("genome_assembly",)


def test_all_group_satisfied_when_every_capability_is_available():
    requirements = StageRequirements(
        (
            RequirementGroup(
                "reference",
                (Capability("genome_reference"), Capability("genome_assembly")),
            ),
        )
    )

    result = assess_requirements(
        requirements,
        {"genome_reference", "genome_assembly"},
    )

    assert result.satisfied
    assert result.missing_capabilities == ()


def test_multiple_groups_are_combined_with_all_logic():
    requirements = StageRequirements(
        (
            RequirementGroup(
                "input",
                (Capability("bam"), Capability("cram")),
                RequirementMode.ANY,
            ),
            RequirementGroup(
                "reference",
                (Capability("genome_assembly"),),
            ),
        )
    )

    result = assess_requirements(
        requirements,
        {"bam"},
    )

    assert not result.satisfied
    assert result.unsatisfied_groups == ("reference",)


def test_empty_requirements_are_satisfied():
    result = assess_requirements(StageRequirements(()), set())

    assert result.satisfied
    assert result.group_assessments == ()
    assert result.missing_capabilities == ()


def test_duplicate_available_capabilities_do_not_duplicate_results():
    requirements = StageRequirements(
        (
            RequirementGroup(
                "input",
                (Capability("bam"),),
            ),
        )
    )

    result = assess_requirements(requirements, ["bam", "bam"])

    assert result.satisfied
    assert result.satisfied_capabilities == ("bam",)


def test_empty_available_capability_is_rejected():
    requirements = StageRequirements(())

    with pytest.raises(ValueError, match="must not be empty"):
        assess_requirements(requirements, {""})


def test_group_assessment_reports_each_group():
    requirements = StageRequirements(
        (
            RequirementGroup("first", (Capability("bam"),)),
            RequirementGroup("second", (Capability("cram"),)),
        )
    )

    result = assess_requirements(requirements, {"bam"})

    assert len(result.group_assessments) == 2
    assert result.group_assessments[0].satisfied
    assert not result.group_assessments[1].satisfied
    assert result.group_assessments[1].missing_capabilities == ("cram",)
