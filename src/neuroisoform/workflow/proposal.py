"""Researcher-facing workflow proposals and recommendations."""

from dataclasses import dataclass
from enum import StrEnum

from neuroisoform.workflow.models import WorkflowPlan
from neuroisoform.workflow.workflow_assessment import WorkflowAssessment


class RecommendationCategory(StrEnum):
    """Classification of actions suggested to the researcher."""

    RESEARCHER_INPUT = "researcher_input"
    EXTERNAL_RESOURCE = "external_resource"
    UPSTREAM_STAGE = "upstream_stage"
    IMPLEMENTATION_GAP = "implementation_gap"
    UNRESOLVED = "unresolved"


@dataclass(frozen=True, slots=True)
class ProposalRecommendation:
    """An actionable recommendation associated with a workflow stage."""

    category: RecommendationCategory
    stage_id: str
    explanation: str
    suggested_action: str
    capability_name: str | None = None
    prerequisite_stage_id: str | None = None

    def __post_init__(self) -> None:
        if not self.stage_id.strip():
            raise ValueError("Recommendation stage ID must not be empty")
        if not self.explanation.strip():
            raise ValueError("Recommendation explanation must not be empty")
        if not self.suggested_action.strip():
            raise ValueError("Recommendation suggested action must not be empty")
        if self.capability_name is not None and not self.capability_name.strip():
            raise ValueError("Recommendation capability name must not be empty")
        if self.prerequisite_stage_id is not None and not self.prerequisite_stage_id.strip():
            raise ValueError("Recommendation prerequisite stage ID must not be empty")


@dataclass(frozen=True, slots=True)
class WorkflowProposal:
    """A non-executing, researcher-reviewable workflow proposal."""

    assessment: WorkflowAssessment
    plan: WorkflowPlan
    recommendations: tuple[ProposalRecommendation, ...] = ()

    def __post_init__(self) -> None:
        assessed_ids = set(self.assessment.assessed_stage_ids)
        planned_ids = {item.stage.stage_id for item in self.plan.stages}

        if assessed_ids != planned_ids:
            raise ValueError("Workflow proposal plan must contain exactly the assessed stages")

        if self.plan.approved:
            raise ValueError("A newly generated workflow proposal must be unapproved")

        for recommendation in self.recommendations:
            if recommendation.stage_id not in assessed_ids:
                raise ValueError("Recommendation stage ID must reference an assessed stage")
