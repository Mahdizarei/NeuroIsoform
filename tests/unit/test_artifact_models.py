"""Tests for immutable artifact metadata models."""

from dataclasses import FrozenInstanceError

import pytest

from neuroisoform.artifacts import (
    ArtifactCompletionStatus,
    ArtifactOrigin,
    ArtifactReference,
    ArtifactValidationStatus,
    ChecksumStatus,
)


def make_artifact(**overrides):
    values = {
        "artifact_id": "artifact-001",
        "location": "/data/sample.SJ.out.tab",
        "format": "STAR_SJ_OUT_TAB",
        "origin": ArtifactOrigin.ORIGINAL_INPUT,
    }
    values.update(overrides)
    return ArtifactReference(**values)


def test_artifact_reference_uses_safe_defaults():
    artifact = make_artifact()

    assert artifact.checksum_status is ChecksumStatus.UNAVAILABLE
    assert artifact.sha256 is None
    assert artifact.completion_status is ArtifactCompletionStatus.UNKNOWN
    assert artifact.validation_status is ArtifactValidationStatus.UNVALIDATED
    assert artifact.sample_id is None
    assert artifact.size_bytes is None


def test_artifact_reference_preserves_metadata():
    artifact = make_artifact(
        sample_id="sample-01",
        size_bytes=128,
        sha256="A" * 64,
        checksum_status=ChecksumStatus.RECORDED,
        completion_status=ArtifactCompletionStatus.COMPLETE,
        validation_status=ArtifactValidationStatus.VALID,
    )

    assert artifact.sample_id == "sample-01"
    assert artifact.size_bytes == 128
    assert artifact.sha256 == "a" * 64
    assert artifact.checksum_status is ChecksumStatus.RECORDED


@pytest.mark.parametrize("field", ["artifact_id", "location", "format"])
@pytest.mark.parametrize("value", ["", " ", "\t"])
def test_required_strings_reject_empty_values(field, value):
    with pytest.raises(ValueError, match=field):
        make_artifact(**{field: value})


@pytest.mark.parametrize("field", ["artifact_id", "location", "format"])
def test_required_strings_reject_non_string_values(field):
    with pytest.raises(TypeError, match=field):
        make_artifact(**{field: 123})


def test_sample_id_must_be_nonempty_when_supplied():
    with pytest.raises(ValueError, match="sample_id"):
        make_artifact(sample_id=" ")


def test_size_bytes_rejects_negative_values():
    with pytest.raises(ValueError, match="negative"):
        make_artifact(size_bytes=-1)


@pytest.mark.parametrize("value", [True, False, 1.5, "100"])
def test_size_bytes_rejects_non_integer_values(value):
    with pytest.raises(TypeError, match="size_bytes"):
        make_artifact(size_bytes=value)


@pytest.mark.parametrize("value", ["invalid", "a" * 63, "g" * 64])
def test_sha256_rejects_invalid_checksums(value):
    with pytest.raises(ValueError, match="sha256"):
        make_artifact(sha256=value, checksum_status=ChecksumStatus.RECORDED)


def test_sha256_rejects_non_string_values():
    with pytest.raises(TypeError, match="sha256"):
        make_artifact(sha256=123, checksum_status=ChecksumStatus.RECORDED)


def test_checksum_unavailable_requires_missing_checksum():
    with pytest.raises(ValueError, match="UNAVAILABLE"):
        make_artifact(sha256="a" * 64)


@pytest.mark.parametrize("status", [ChecksumStatus.RECORDED, ChecksumStatus.VERIFIED])
def test_recorded_and_verified_checksums_require_sha256(status):
    with pytest.raises(ValueError, match="requires a SHA-256"):
        make_artifact(checksum_status=status)


def test_artifact_reference_rejects_invalid_enum_values():
    with pytest.raises(TypeError, match="origin"):
        make_artifact(origin="original_input")


def test_artifact_reference_is_immutable():
    artifact = make_artifact()

    with pytest.raises(FrozenInstanceError):
        artifact.location = "/other/location"


def test_derived_output_origin_is_supported():
    artifact = make_artifact(origin=ArtifactOrigin.DERIVED_OUTPUT)

    assert artifact.origin is ArtifactOrigin.DERIVED_OUTPUT


def test_artifact_location_is_not_inspected():
    artifact = make_artifact(location="/path/that/does/not/exist")

    assert artifact.location == "/path/that/does/not/exist"
