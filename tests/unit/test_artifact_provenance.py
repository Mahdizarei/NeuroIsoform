"""Tests for immutable operation-level provenance records."""

from dataclasses import FrozenInstanceError
from datetime import UTC, datetime

import pytest

from neuroisoform.artifacts.provenance import (
    ProvenanceRecord,
    ProvenanceStatus,
)

STARTED = datetime(2026, 12, 21, 10, 0, tzinfo=UTC)
COMPLETED = datetime(2026, 12, 21, 10, 30, tzinfo=UTC)


def make_record(**overrides):
    values = {
        "provenance_id": "provenance-001",
        "execution_id": "execution-001",
        "stage_id": "star_junction_import",
        "input_artifact_ids": ("input-001",),
        "output_artifact_ids": ("output-001",),
        "software_versions": {"STAR": "2.7.11b"},
        "parameters": {"threads": 4, "overhang": 75},
        "reference_metadata": {"genome": "GRCh38"},
        "started_at": STARTED,
        "completed_at": COMPLETED,
        "status": ProvenanceStatus.COMPLETED,
    }
    values.update(overrides)
    return ProvenanceRecord(**values)


def test_completed_record_is_valid():
    record = make_record()

    assert record.status is ProvenanceStatus.COMPLETED
    assert record.execution_id == "execution-001"
    assert record.input_artifact_ids == ("input-001",)
    assert record.output_artifact_ids == ("output-001",)


@pytest.mark.parametrize("status", list(ProvenanceStatus))
def test_all_terminal_statuses_are_supported(status):
    record = make_record(status=status)

    assert record.status is status
    assert record.completed_at == COMPLETED


def test_execution_id_can_be_omitted_for_standalone_operation():
    record = make_record(execution_id=None)

    assert record.execution_id is None


def test_partial_record_preserves_warnings():
    record = make_record(
        status=ProvenanceStatus.PARTIAL,
        warnings=("Some records were excluded.",),
    )

    assert record.warnings == ("Some records were excluded.",)


def test_failed_record_can_preserve_diagnostic_warning():
    record = make_record(
        status=ProvenanceStatus.FAILED,
        warnings=("Input validation failed.",),
    )

    assert record.status is ProvenanceStatus.FAILED
    assert record.warnings == ("Input validation failed.",)


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("provenance_id", ""),
        ("provenance_id", " "),
        ("stage_id", ""),
        ("stage_id", " "),
    ],
)
def test_required_identifiers_reject_empty_values(field, value):
    with pytest.raises(ValueError, match=field):
        make_record(**{field: value})


@pytest.mark.parametrize("field", ["provenance_id", "stage_id"])
def test_required_identifiers_reject_non_string_values(field):
    with pytest.raises(TypeError, match=field):
        make_record(**{field: 123})


def test_execution_id_rejects_empty_string():
    with pytest.raises(ValueError, match="execution_id"):
        make_record(execution_id=" ")


def test_execution_id_rejects_non_string_values():
    with pytest.raises(TypeError, match="execution_id"):
        make_record(execution_id=123)


@pytest.mark.parametrize(
    "field",
    ["input_artifact_ids", "output_artifact_ids", "warnings"],
)
def test_string_sequences_are_immutable_tuples(field):
    record = make_record(**{field: ["item-001", "item-002"]})

    assert getattr(record, field) == ("item-001", "item-002")


@pytest.mark.parametrize(
    "field",
    ["input_artifact_ids", "output_artifact_ids", "warnings"],
)
def test_string_sequences_reject_non_string_items(field):
    with pytest.raises(TypeError, match=field):
        make_record(**{field: ["valid", 123]})


@pytest.mark.parametrize(
    "field",
    ["input_artifact_ids", "output_artifact_ids", "warnings"],
)
def test_string_sequences_reject_empty_items(field):
    with pytest.raises(ValueError, match=field):
        make_record(**{field: ["valid", " "]})


@pytest.mark.parametrize(
    "field",
    ["input_artifact_ids", "output_artifact_ids", "warnings"],
)
def test_string_sequences_reject_non_sequence_values(field):
    with pytest.raises(TypeError, match=field):
        make_record(**{field: "not-a-sequence"})


def test_status_must_be_enum_value():
    with pytest.raises(TypeError, match="ProvenanceStatus"):
        make_record(status="completed")


@pytest.mark.parametrize(
    "field",
    ["software_versions", "parameters", "reference_metadata"],
)
def test_metadata_fields_must_be_mappings(field):
    with pytest.raises(TypeError, match=field):
        make_record(**{field: ["not", "a", "mapping"]})


def test_metadata_is_immutable():
    record = make_record()

    with pytest.raises(TypeError):
        record.parameters["threads"] = 8


def test_nested_metadata_is_immutable():
    record = make_record(parameters={"options": {"threads": 4}, "labels": ["a", "b"]})

    with pytest.raises(TypeError):
        record.parameters["options"]["threads"] = 8

    assert record.parameters["labels"] == ("a", "b")


def test_metadata_is_defensively_copied():
    parameters = {"options": {"threads": 4}}

    record = make_record(parameters=parameters)
    parameters["options"]["threads"] = 99

    assert record.parameters["options"]["threads"] == 4


def test_non_string_metadata_keys_are_rejected():
    with pytest.raises(TypeError, match="non-string mapping key"):
        make_record(parameters={1: "invalid"})


@pytest.mark.parametrize("value", [float("nan"), float("inf"), float("-inf")])
def test_non_finite_metadata_numbers_are_rejected(value):
    with pytest.raises(ValueError, match="non-finite"):
        make_record(parameters={"threshold": value})


@pytest.mark.parametrize(
    "value",
    [
        object(),
        {1, 2},
        b"bytes",
    ],
)
def test_non_json_compatible_metadata_values_are_rejected(value):
    with pytest.raises(TypeError, match="non-JSON-compatible"):
        make_record(parameters={"value": value})


@pytest.mark.parametrize("field", ["started_at", "completed_at"])
def test_timestamps_must_be_timezone_aware(field):
    with pytest.raises(ValueError, match="timezone-aware"):
        make_record(**{field: datetime(2026, 12, 21, 10, 0)})


@pytest.mark.parametrize("field", ["started_at", "completed_at"])
def test_timestamps_must_be_datetime_values(field):
    with pytest.raises(TypeError, match="datetime"):
        make_record(**{field: "2026-12-21T10:00:00Z"})


def test_completion_cannot_precede_start():
    with pytest.raises(ValueError, match="earlier than started_at"):
        make_record(
            started_at=COMPLETED,
            completed_at=STARTED,
        )


def test_equal_start_and_completion_times_are_valid():
    record = make_record(
        started_at=STARTED,
        completed_at=STARTED,
    )

    assert record.started_at == record.completed_at


def test_record_is_immutable():
    record = make_record()

    with pytest.raises(FrozenInstanceError):
        record.stage_id = "different-stage"
