import pytest

from neuroisoform.workflow.models import (
    PlannedStage,
    ReadinessStatus,
    WorkflowPlan,
    WorkflowStage,
)
from neuroisoform.workflow.proposal import (
    ProposalRecommendation,
    RecommendationCategory,
    WorkflowProposal,
)
from neuroisoform.workflow.workflow_assessment import WorkflowAssessment


def make_assessment(stage_ids=("import",)):
    return WorkflowAssessment(
        stage_assessments=(),
        readiness=ReadinessStatus.READY,
        assessed_stage_ids=stage_ids,
        blocking_stage_ids=(),
        optional_blocked_stage_ids=(),
        missing_prerequisites=(),
        limited_stage_ids=(),
        blocking_reasons=(),
    )


def make_plan(stage_ids=("import",), approved=False):
    return WorkflowPlan(
        stages=tuple(
            PlannedStage(
                stage=WorkflowStage(stage_id=stage_id, name=stage_id.title()),
                readiness=ReadinessStatus.READY,
            )
            for stage_id in stage_ids
        ),
        approved=approved,
    )


def make_recommendation(**overrides):
    values = {
        "category": RecommendationCategory.RESEARCHER_INPUT,
        "stage_id": "import",
        "explanation": "The required input data has not been supplied.",
        "suggested_action": "Provide the required input data.",
        "capability_name": "star_sj_file",
    }
    values.update(overrides)
    return ProposalRecommendation(**values)


def test_recommendation_accepts_valid_fields():
    recommendation = make_recommendation()

    assert recommendation.category is RecommendationCategory.RESEARCHER_INPUT
    assert recommendation.stage_id == "import"
    assert recommendation.capability_name == "star_sj_file"
    assert recommendation.prerequisite_stage_id is None


@pytest.mark.parametrize(
    ("field", "value", "message"),
    [
        ("stage_id", " ", "stage ID"),
        ("explanation", " ", "explanation"),
        ("suggested_action", " ", "suggested action"),
        ("capability_name", " ", "capability name"),
        ("prerequisite_stage_id", " ", "prerequisite stage ID"),
    ],
)
def test_recommendation_rejects_empty_text(field, value, message):
    with pytest.raises(ValueError, match=message):
        make_recommendation(**{field: value})


@pytest.mark.parametrize(
    "category",
    [
        RecommendationCategory.RESEARCHER_INPUT,
        RecommendationCategory.EXTERNAL_RESOURCE,
        RecommendationCategory.UPSTREAM_STAGE,
        RecommendationCategory.IMPLEMENTATION_GAP,
        RecommendationCategory.UNRESOLVED,
    ],
)
def test_recommendation_categories(category):
    recommendation = make_recommendation(category=category)
    assert recommendation.category is category


def test_proposal_accepts_matching_assessment_and_unapproved_plan():
    assessment = make_assessment()
    plan = make_plan()
    recommendation = make_recommendation()

    proposal = WorkflowProposal(
        assessment=assessment,
        plan=plan,
        recommendations=(recommendation,),
    )

    assert proposal.assessment is assessment
    assert proposal.plan is plan
    assert proposal.recommendations == (recommendation,)
    assert proposal.plan.approved is False


def test_proposal_accepts_unselected_prerequisite_reference():
    recommendation = make_recommendation(
        category=RecommendationCategory.UPSTREAM_STAGE,
        prerequisite_stage_id="input_validation",
    )

    proposal = WorkflowProposal(
        assessment=make_assessment(),
        plan=make_plan(),
        recommendations=(recommendation,),
    )

    assert proposal.recommendations[0].prerequisite_stage_id == "input_validation"


def test_proposal_rejects_plan_with_different_stage_ids():
    with pytest.raises(ValueError, match="exactly the assessed stages"):
        WorkflowProposal(
            assessment=make_assessment(("import",)),
            plan=make_plan(("import", "analysis")),
        )


def test_proposal_rejects_approved_plan():
    with pytest.raises(ValueError, match="must be unapproved"):
        WorkflowProposal(
            assessment=make_assessment(),
            plan=make_plan(approved=True),
        )


def test_proposal_rejects_recommendation_for_unassessed_stage():
    with pytest.raises(ValueError, match="must reference an assessed stage"):
        WorkflowProposal(
            assessment=make_assessment(("import",)),
            plan=make_plan(("import",)),
            recommendations=(make_recommendation(stage_id="analysis"),),
        )


def test_proposal_accepts_empty_recommendations():
    proposal = WorkflowProposal(
        assessment=make_assessment(),
        plan=make_plan(),
    )

    assert proposal.recommendations == ()
