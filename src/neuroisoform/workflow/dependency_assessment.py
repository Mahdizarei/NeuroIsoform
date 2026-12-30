"""Assess whether prerequisite workflow stages are ready."""

from collections.abc import Mapping
from dataclasses import dataclass

from neuroisoform.workflow.dependencies import (
    DependencyMode,
    StageDependencies,
)
from neuroisoform.workflow.models import ReadinessStatus


@dataclass(frozen=True, slots=True)
class DependencyGroupAssessment:
    """Assessment of one prerequisite group."""

    name: str
    mode: DependencyMode
    satisfied: bool
    satisfied_stage_ids: tuple[str, ...]
    missing_stage_ids: tuple[str, ...]
    not_ready_stage_ids: tuple[str, ...]


@dataclass(frozen=True, slots=True)
class DependencyAssessment:
    """Combined assessment of a stage's prerequisite groups."""

    satisfied: bool
    group_assessments: tuple[DependencyGroupAssessment, ...]
    satisfied_stage_ids: tuple[str, ...]
    missing_stage_ids: tuple[str, ...]
    not_ready_stage_ids: tuple[str, ...]
    unsatisfied_groups: tuple[str, ...]


_SATISFYING_READINESS = frozenset(
    {
        ReadinessStatus.READY,
        ReadinessStatus.READY_WITH_LIMITATIONS,
    }
)


def assess_dependencies(
    dependencies: StageDependencies,
    included_stage_readiness: Mapping[str, ReadinessStatus],
) -> DependencyAssessment:
    """Assess prerequisite readiness without executing any workflow stages."""

    group_assessments: list[DependencyGroupAssessment] = []

    for group in dependencies.groups:
        satisfied_ids = tuple(
            stage_id
            for stage_id in group.stage_ids
            if included_stage_readiness.get(stage_id) in _SATISFYING_READINESS
        )
        missing_ids = tuple(
            stage_id for stage_id in group.stage_ids if stage_id not in included_stage_readiness
        )
        not_ready_ids = tuple(
            stage_id
            for stage_id in group.stage_ids
            if stage_id in included_stage_readiness
            and included_stage_readiness[stage_id] not in _SATISFYING_READINESS
        )

        if group.mode is DependencyMode.ALL:
            group_satisfied = len(satisfied_ids) == len(group.stage_ids)
        else:
            group_satisfied = bool(satisfied_ids)

        group_assessments.append(
            DependencyGroupAssessment(
                name=group.name,
                mode=group.mode,
                satisfied=group_satisfied,
                satisfied_stage_ids=satisfied_ids,
                missing_stage_ids=missing_ids,
                not_ready_stage_ids=not_ready_ids,
            )
        )

    unsatisfied = tuple(assessment for assessment in group_assessments if not assessment.satisfied)

    return DependencyAssessment(
        satisfied=not unsatisfied,
        group_assessments=tuple(group_assessments),
        satisfied_stage_ids=tuple(
            dict.fromkeys(
                stage_id
                for assessment in group_assessments
                for stage_id in assessment.satisfied_stage_ids
            )
        ),
        missing_stage_ids=tuple(
            dict.fromkeys(
                stage_id for assessment in unsatisfied for stage_id in assessment.missing_stage_ids
            )
        ),
        not_ready_stage_ids=tuple(
            dict.fromkeys(
                stage_id
                for assessment in unsatisfied
                for stage_id in assessment.not_ready_stage_ids
            )
        ),
        unsatisfied_groups=tuple(assessment.name for assessment in unsatisfied),
    )
