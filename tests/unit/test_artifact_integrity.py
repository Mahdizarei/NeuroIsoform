"""Tests for artifact integrity verification records."""

from dataclasses import FrozenInstanceError
from datetime import UTC, datetime

import pytest

from neuroisoform.artifacts.integrity import (
    IntegrityVerificationRecord,
    IntegrityVerificationStatus,
)

EXPECTED = "a" * 64
OBSERVED = "b" * 64
VERIFIED_AT = datetime(2026, 12, 21, 12, 0, tzinfo=UTC)


def make_record(**overrides):
    values = {
        "verification_id": "verification-001",
        "artifact_id": "artifact-001",
        "algorithm": "SHA256",
        "expected_checksum": EXPECTED,
        "observed_checksum": EXPECTED,
        "status": IntegrityVerificationStatus.MATCH,
        "verified_at": VERIFIED_AT,
    }
    values.update(overrides)
    return IntegrityVerificationRecord(**values)


def test_match_record_is_valid():
    record = make_record()

    assert record.status is IntegrityVerificationStatus.MATCH
    assert record.expected_checksum == EXPECTED
    assert record.observed_checksum == EXPECTED


def test_mismatch_record_is_valid():
    record = make_record(
        observed_checksum=OBSERVED,
        status=IntegrityVerificationStatus.MISMATCH,
    )

    assert record.status is IntegrityVerificationStatus.MISMATCH
    assert record.expected_checksum != record.observed_checksum


def test_calculated_record_does_not_claim_verification():
    record = make_record(
        expected_checksum=None,
        observed_checksum=OBSERVED,
        status=IntegrityVerificationStatus.CALCULATED,
    )

    assert record.status is IntegrityVerificationStatus.CALCULATED
    assert record.expected_checksum is None
    assert record.observed_checksum == OBSERVED


def test_failed_record_requires_diagnostic():
    record = make_record(
        expected_checksum=None,
        observed_checksum=None,
        status=IntegrityVerificationStatus.FAILED,
        message="Unable to read artifact.",
    )

    assert record.status is IntegrityVerificationStatus.FAILED
    assert record.message == "Unable to read artifact."


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("verification_id", ""),
        ("verification_id", " "),
        ("artifact_id", ""),
        ("artifact_id", " "),
        ("algorithm", ""),
        ("algorithm", " "),
    ],
)
def test_required_strings_reject_empty_values(field, value):
    with pytest.raises(ValueError, match=field):
        make_record(**{field: value})


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("verification_id", 123),
        ("artifact_id", 123),
        ("algorithm", 123),
    ],
)
def test_required_strings_reject_non_string_values(field, value):
    with pytest.raises(TypeError, match=field):
        make_record(**{field: value})


def test_algorithm_is_normalized():
    record = make_record(algorithm="sha256")

    assert record.algorithm == "SHA256"


def test_unsupported_algorithm_is_rejected():
    with pytest.raises(ValueError, match="algorithm"):
        make_record(algorithm="MD5")


@pytest.mark.parametrize(
    "field",
    ["expected_checksum", "observed_checksum"],
)
@pytest.mark.parametrize("value", ["invalid", "a" * 63, "g" * 64])
def test_invalid_checksums_are_rejected(field, value):
    with pytest.raises(ValueError, match=field):
        make_record(**{field: value})


@pytest.mark.parametrize(
    "field",
    ["expected_checksum", "observed_checksum"],
)
def test_non_string_checksums_are_rejected(field):
    with pytest.raises(TypeError, match=field):
        make_record(**{field: 123})


def test_checksums_are_normalized_to_lowercase():
    record = make_record(
        expected_checksum="A" * 64,
        observed_checksum="A" * 64,
    )

    assert record.expected_checksum == "a" * 64
    assert record.observed_checksum == "a" * 64


def test_match_rejects_different_checksums():
    with pytest.raises(ValueError, match="identical"):
        make_record(observed_checksum=OBSERVED)


def test_mismatch_rejects_identical_checksums():
    with pytest.raises(ValueError, match="different"):
        make_record(status=IntegrityVerificationStatus.MISMATCH)


def test_match_requires_expected_checksum():
    with pytest.raises(ValueError, match="expected_checksum"):
        make_record(expected_checksum=None)


def test_match_requires_observed_checksum():
    with pytest.raises(ValueError, match="observed_checksum"):
        make_record(observed_checksum=None)


def test_calculated_rejects_expected_checksum():
    with pytest.raises(ValueError, match="expected_checksum=None"):
        make_record(status=IntegrityVerificationStatus.CALCULATED)


def test_calculated_requires_observed_checksum():
    with pytest.raises(ValueError, match="observed_checksum"):
        make_record(
            expected_checksum=None,
            observed_checksum=None,
            status=IntegrityVerificationStatus.CALCULATED,
        )


def test_failed_requires_message():
    with pytest.raises(ValueError, match="diagnostic"):
        make_record(
            expected_checksum=None,
            observed_checksum=None,
            status=IntegrityVerificationStatus.FAILED,
        )


def test_message_must_not_be_empty():
    with pytest.raises(ValueError, match="message"):
        make_record(message=" ")


def test_message_must_be_a_string():
    with pytest.raises(TypeError, match="message"):
        make_record(message=123)


def test_timestamp_must_be_timezone_aware():
    with pytest.raises(ValueError, match="timezone-aware"):
        make_record(verified_at=datetime(2026, 12, 21, 12, 0))


def test_timestamp_must_be_a_datetime():
    with pytest.raises(TypeError, match="datetime"):
        make_record(verified_at="2026-12-21T12:00:00Z")


def test_status_must_be_an_enum_value():
    with pytest.raises(TypeError, match="IntegrityVerificationStatus"):
        make_record(status="match")


def test_record_is_immutable():
    record = make_record()

    with pytest.raises(FrozenInstanceError):
        record.message = "Changed"


def test_failed_record_can_retain_available_checksum_evidence():
    record = make_record(
        status=IntegrityVerificationStatus.FAILED,
        message="Verification interrupted.",
    )

    assert record.expected_checksum == EXPECTED
    assert record.observed_checksum == EXPECTED
    assert record.status is IntegrityVerificationStatus.FAILED
