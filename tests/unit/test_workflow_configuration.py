"""Tests for workflow proposal configuration parsing and validation."""

from dataclasses import FrozenInstanceError

import pytest

from neuroisoform.workflow.configuration import (
    WorkflowProposalConfig,
    load_workflow_config,
)


def valid_config(**overrides):
    config = {
        "schema_version": "1.0",
        "selected_stages": ["star_junction_import"],
        "available_capabilities": ["star_sj_file", "sample_metadata"],
        "input_formats": ["STAR_SJ_OUT_TAB"],
    }
    config.update(overrides)
    return config


def test_configuration_from_mapping_returns_immutable_tuples():
    config = WorkflowProposalConfig.from_mapping(valid_config())

    assert config.selected_stages == ("star_junction_import",)
    assert config.available_capabilities == ("star_sj_file", "sample_metadata")
    assert config.input_formats == ("STAR_SJ_OUT_TAB",)

    with pytest.raises(FrozenInstanceError):
        config.schema_version = "2.0"


def test_configuration_allows_empty_capabilities_and_input_formats():
    config = WorkflowProposalConfig.from_mapping(
        valid_config(available_capabilities=[], input_formats=[])
    )

    assert config.available_capabilities == ()
    assert config.input_formats == ()


@pytest.mark.parametrize("value", [None, [], "not an object"])
def test_configuration_rejects_non_object_root(value):
    with pytest.raises(ValueError, match="JSON object"):
        WorkflowProposalConfig.from_mapping(value)


def test_configuration_rejects_missing_keys():
    config = valid_config()
    del config["input_formats"]

    with pytest.raises(ValueError, match="Missing configuration keys"):
        WorkflowProposalConfig.from_mapping(config)


def test_configuration_rejects_unexpected_keys():
    with pytest.raises(ValueError, match="Unexpected configuration keys"):
        WorkflowProposalConfig.from_mapping(valid_config(extra_option=True))


def test_configuration_rejects_unsupported_schema_version():
    with pytest.raises(ValueError, match="schema_version"):
        WorkflowProposalConfig.from_mapping(valid_config(schema_version="2.0"))


@pytest.mark.parametrize(
    "values",
    [
        "STAR_SJ_OUT_TAB",
        [""],
        [" STAR_SJ_OUT_TAB"],
        ["STAR_SJ_OUT_TAB "],
        ["STAR_SJ_OUT_TAB", "STAR_SJ_OUT_TAB"],
        [None],
        [1],
    ],
)
def test_configuration_rejects_invalid_input_format_arrays(values):
    with pytest.raises(ValueError):
        WorkflowProposalConfig.from_mapping(valid_config(input_formats=values))


def test_configuration_rejects_empty_stage_selection():
    with pytest.raises(ValueError, match="at least one item"):
        WorkflowProposalConfig.from_mapping(valid_config(selected_stages=[]))


def test_configuration_rejects_unknown_stage_ids():
    with pytest.raises(ValueError, match="Unknown workflow stage IDs"):
        WorkflowProposalConfig.from_mapping(valid_config(selected_stages=["unknown_stage"]))


def test_configuration_loader_reads_json_file(tmp_path):
    path = tmp_path / "workflow.json"
    import json

    path.write_text(json.dumps(valid_config()), encoding="utf-8")

    config = load_workflow_config(path)

    assert config.selected_stages == ("star_junction_import",)


def test_configuration_loader_reports_invalid_json(tmp_path):
    path = tmp_path / "workflow.json"
    path.write_text("{invalid", encoding="utf-8")

    with pytest.raises(ValueError, match="Invalid JSON configuration"):
        load_workflow_config(path)
