"""Tests for the public workflow package API."""

from neuroisoform.workflow import (
    StageExplanation,
    WorkflowExplanation,
    WorkflowProposalConfig,
    explain_workflow_proposal,
    load_workflow_config,
    render_workflow_explanation,
)
from neuroisoform.workflow.configuration import (
    WorkflowProposalConfig as ConfigurationModel,
)
from neuroisoform.workflow.configuration import (
    load_workflow_config as configuration_loader,
)


def test_configuration_types_are_exported_from_public_api():
    assert WorkflowProposalConfig is ConfigurationModel
    assert load_workflow_config is configuration_loader


def test_existing_workflow_api_remains_exported():
    assert StageExplanation.__name__ == "StageExplanation"
    assert WorkflowExplanation.__name__ == "WorkflowExplanation"
    assert callable(explain_workflow_proposal)
    assert callable(render_workflow_explanation)
