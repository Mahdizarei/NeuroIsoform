from dataclasses import FrozenInstanceError

import pytest

from neuroisoform.workflow.models import Capability
from neuroisoform.workflow.requirements import (
    RequirementGroup,
    RequirementMode,
    StageRequirements,
)


def test_any_requirement_group():
    group = RequirementGroup(
        "alignment",
        (Capability("bam"), Capability("cram")),
        RequirementMode.ANY,
    )
    assert group.mode is RequirementMode.ANY
    assert len(group.capabilities) == 2


def test_all_requirement_group():
    group = RequirementGroup(
        "reference",
        (Capability("genome_reference"), Capability("genome_assembly")),
        RequirementMode.ALL,
    )
    assert group.mode is RequirementMode.ALL


def test_requirement_group_defaults_to_all():
    group = RequirementGroup("metadata", (Capability("sample_metadata"),))
    assert group.mode is RequirementMode.ALL


def test_requirement_group_rejects_empty_name():
    with pytest.raises(ValueError, match="name"):
        RequirementGroup(" ", (Capability("bam"),))


def test_requirement_group_rejects_empty_capabilities():
    with pytest.raises(ValueError, match="must contain"):
        RequirementGroup("alignment", ())


def test_requirement_group_rejects_duplicate_capabilities():
    with pytest.raises(ValueError, match="unique"):
        RequirementGroup(
            "alignment",
            (Capability("bam"), Capability("bam")),
        )


def test_stage_requirements_accepts_multiple_groups():
    requirements = StageRequirements(
        (
            RequirementGroup("alignment", (Capability("bam"),), RequirementMode.ANY),
            RequirementGroup("reference", (Capability("genome_reference"),)),
        )
    )
    assert len(requirements.groups) == 2


def test_stage_requirements_rejects_duplicate_group_names():
    group = RequirementGroup("reference", (Capability("genome_reference"),))
    with pytest.raises(ValueError, match="unique"):
        StageRequirements((group, group))


def test_stage_requirements_allows_no_groups():
    assert StageRequirements(()).groups == ()


def test_requirement_group_is_immutable():
    group = RequirementGroup("alignment", (Capability("bam"),))
    with pytest.raises(FrozenInstanceError):
        group.name = "changed"
