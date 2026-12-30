"""Assessment of workflow requirements against available capabilities."""

from collections.abc import Iterable
from dataclasses import dataclass

from neuroisoform.workflow.requirements import (
    RequirementMode,
    StageRequirements,
)


@dataclass(frozen=True, slots=True)
class RequirementGroupAssessment:
    """Assessment result for one requirement group."""

    name: str
    satisfied: bool
    satisfied_capabilities: tuple[str, ...] = ()
    missing_capabilities: tuple[str, ...] = ()


@dataclass(frozen=True, slots=True)
class CapabilityAssessment:
    """Overall assessment of a stage's capability requirements."""

    satisfied: bool
    group_assessments: tuple[RequirementGroupAssessment, ...]
    satisfied_capabilities: tuple[str, ...] = ()
    missing_capabilities: tuple[str, ...] = ()
    unsatisfied_groups: tuple[str, ...] = ()


def assess_requirements(
    requirements: StageRequirements,
    available_capabilities: Iterable[str],
) -> CapabilityAssessment:
    """Evaluate requirement groups against explicitly available capabilities."""
    available = set(available_capabilities)
    if any(not item.strip() for item in available):
        raise ValueError("Available capability names must not be empty")

    group_results = []
    satisfied_names = []
    missing_names = []
    unsatisfied_groups = []

    for group in requirements.groups:
        required = tuple(item.name for item in group.capabilities)
        present = tuple(name for name in required if name in available)
        missing = tuple(name for name in required if name not in available)

        if group.mode is RequirementMode.ANY:
            group_satisfied = bool(present)
            group_missing = () if group_satisfied else missing
        else:
            group_satisfied = not missing
            group_missing = missing

        group_results.append(
            RequirementGroupAssessment(
                name=group.name,
                satisfied=group_satisfied,
                satisfied_capabilities=present,
                missing_capabilities=group_missing,
            )
        )

        satisfied_names.extend(present)
        missing_names.extend(group_missing)

        if not group_satisfied:
            unsatisfied_groups.append(group.name)

    return CapabilityAssessment(
        satisfied=not unsatisfied_groups,
        group_assessments=tuple(group_results),
        satisfied_capabilities=tuple(dict.fromkeys(satisfied_names)),
        missing_capabilities=tuple(dict.fromkeys(missing_names)),
        unsatisfied_groups=tuple(unsatisfied_groups),
    )
