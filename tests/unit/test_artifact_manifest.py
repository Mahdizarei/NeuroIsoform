"""Tests for immutable artifact manifest snapshots."""

from dataclasses import FrozenInstanceError
from datetime import UTC, datetime

import pytest

from neuroisoform.artifacts.integrity import (
    IntegrityVerificationRecord,
    IntegrityVerificationStatus,
)
from neuroisoform.artifacts.manifest import ArtifactManifest
from neuroisoform.artifacts.models import (
    ArtifactOrigin,
    ArtifactReference,
    ChecksumStatus,
)

CREATED_AT = datetime(2026, 12, 21, 12, 0, tzinfo=UTC)
CHECKSUM = "a" * 64
OTHER_CHECKSUM = "b" * 64


def make_artifact(**overrides):
    values = {
        "artifact_id": "artifact-001",
        "location": "/data/sample.bam",
        "format": "BAM",
        "origin": ArtifactOrigin.ORIGINAL_INPUT,
    }
    values.update(overrides)
    return ArtifactReference(**values)


def make_verification(**overrides):
    values = {
        "verification_id": "verification-001",
        "artifact_id": "artifact-001",
        "algorithm": "SHA256",
        "expected_checksum": CHECKSUM,
        "observed_checksum": CHECKSUM,
        "status": IntegrityVerificationStatus.MATCH,
        "verified_at": CREATED_AT,
    }
    values.update(overrides)
    return IntegrityVerificationRecord(**values)


def make_manifest(**overrides):
    values = {
        "manifest_id": "manifest-001",
        "schema_version": "1.0",
        "created_at": CREATED_AT,
        "artifacts": (make_artifact(),),
        "verification_records": (),
        "metadata": {"project": "NeuroIsoform"},
    }
    values.update(overrides)
    return ArtifactManifest(**values)


def test_empty_manifest_is_valid():
    manifest = make_manifest(
        artifacts=(),
        verification_records=(),
    )

    assert manifest.artifacts == ()
    assert manifest.verification_records == ()


def test_manifest_preserves_artifact_and_verification_records():
    artifact = make_artifact(
        sha256=CHECKSUM,
        checksum_status=ChecksumStatus.RECORDED,
    )
    verification = make_verification()

    manifest = make_manifest(
        artifacts=(artifact,),
        verification_records=(verification,),
    )

    assert manifest.artifacts == (artifact,)
    assert manifest.verification_records == (verification,)


def test_manifest_accepts_verified_artifact_with_matching_record():
    artifact = make_artifact(
        sha256=CHECKSUM,
        checksum_status=ChecksumStatus.VERIFIED,
    )

    manifest = make_manifest(
        artifacts=(artifact,),
        verification_records=(make_verification(),),
    )

    assert manifest.artifacts[0].checksum_status is ChecksumStatus.VERIFIED


def test_verified_artifact_requires_matching_verification_record():
    artifact = make_artifact(
        sha256=CHECKSUM,
        checksum_status=ChecksumStatus.VERIFIED,
    )

    with pytest.raises(ValueError, match="matching MATCH"):
        make_manifest(artifacts=(artifact,))


def test_calculated_record_does_not_verify_artifact():
    artifact = make_artifact(
        sha256=CHECKSUM,
        checksum_status=ChecksumStatus.VERIFIED,
    )
    calculated = make_verification(
        expected_checksum=None,
        observed_checksum=CHECKSUM,
        status=IntegrityVerificationStatus.CALCULATED,
    )

    with pytest.raises(ValueError, match="matching MATCH"):
        make_manifest(
            artifacts=(artifact,),
            verification_records=(calculated,),
        )


def test_mismatch_record_does_not_verify_artifact():
    artifact = make_artifact(
        sha256=CHECKSUM,
        checksum_status=ChecksumStatus.VERIFIED,
    )
    mismatch = make_verification(
        observed_checksum=OTHER_CHECKSUM,
        status=IntegrityVerificationStatus.MISMATCH,
    )

    with pytest.raises(ValueError, match="matching MATCH"):
        make_manifest(
            artifacts=(artifact,),
            verification_records=(mismatch,),
        )


def test_match_record_must_match_artifact_checksum():
    artifact = make_artifact(
        sha256=OTHER_CHECKSUM,
        checksum_status=ChecksumStatus.VERIFIED,
    )

    with pytest.raises(ValueError, match="matching MATCH"):
        make_manifest(
            artifacts=(artifact,),
            verification_records=(make_verification(),),
        )


def test_duplicate_artifact_ids_are_rejected():
    first = make_artifact()
    second = make_artifact(location="/data/another.bam")

    with pytest.raises(ValueError, match="Duplicate artifact_id"):
        make_manifest(artifacts=(first, second))


def test_duplicate_verification_ids_are_rejected():
    first = make_verification()
    second = make_verification(artifact_id="artifact-002")

    with pytest.raises(ValueError, match="Duplicate verification_id"):
        make_manifest(
            artifacts=(
                make_artifact(),
                make_artifact(
                    artifact_id="artifact-002",
                    location="/data/another.bam",
                ),
            ),
            verification_records=(first, second),
        )


def test_verification_record_must_reference_manifest_artifact():
    verification = make_verification(artifact_id="missing-artifact")

    with pytest.raises(ValueError, match="not present"):
        make_manifest(verification_records=(verification,))


def test_manifest_accepts_multiple_verification_records_for_one_artifact():
    first = make_verification()
    second = make_verification(
        verification_id="verification-002",
        status=IntegrityVerificationStatus.CALCULATED,
        expected_checksum=None,
    )

    manifest = make_manifest(
        verification_records=(first, second),
    )

    assert len(manifest.verification_records) == 2


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("manifest_id", ""),
        ("manifest_id", " "),
        ("schema_version", ""),
        ("schema_version", " "),
    ],
)
def test_required_strings_reject_empty_values(field, value):
    with pytest.raises(ValueError, match=field):
        make_manifest(**{field: value})


@pytest.mark.parametrize("field", ["manifest_id", "schema_version"])
def test_required_strings_reject_non_string_values(field):
    with pytest.raises(TypeError, match=field):
        make_manifest(**{field: 123})


def test_created_at_must_be_timezone_aware():
    with pytest.raises(ValueError, match="timezone-aware"):
        make_manifest(created_at=datetime(2026, 12, 21, 12, 0))


def test_created_at_must_be_datetime():
    with pytest.raises(TypeError, match="datetime"):
        make_manifest(created_at="2026-12-21T12:00:00Z")


def test_artifacts_must_be_a_sequence():
    with pytest.raises(TypeError, match="artifacts"):
        make_manifest(artifacts="not-a-sequence")


def test_artifact_entries_must_be_artifact_references():
    with pytest.raises(TypeError, match="ArtifactReference"):
        make_manifest(artifacts=("not-an-artifact",))


def test_verification_records_must_be_a_sequence():
    with pytest.raises(TypeError, match="verification_records"):
        make_manifest(verification_records="not-a-sequence")


def test_verification_entries_must_be_verification_records():
    with pytest.raises(TypeError, match="IntegrityVerificationRecord"):
        make_manifest(verification_records=("not-a-record",))


def test_manifest_converts_lists_to_tuples():
    artifact = make_artifact()

    manifest = make_manifest(artifacts=[artifact])

    assert manifest.artifacts == (artifact,)
    assert isinstance(manifest.artifacts, tuple)


def test_metadata_must_be_a_mapping():
    with pytest.raises(TypeError, match="metadata"):
        make_manifest(metadata=["not-a-mapping"])


def test_metadata_is_immutable():
    manifest = make_manifest()

    with pytest.raises(TypeError):
        manifest.metadata["project"] = "changed"


def test_nested_metadata_is_immutable():
    manifest = make_manifest(metadata={"settings": {"threads": 4}, "labels": ["a", "b"]})

    with pytest.raises(TypeError):
        manifest.metadata["settings"]["threads"] = 8

    assert manifest.metadata["labels"] == ("a", "b")


def test_metadata_is_defensively_copied():
    metadata = {"settings": {"threads": 4}}

    manifest = make_manifest(metadata=metadata)
    metadata["settings"]["threads"] = 99

    assert manifest.metadata["settings"]["threads"] == 4


def test_metadata_rejects_non_string_keys():
    with pytest.raises(TypeError, match="non-string mapping key"):
        make_manifest(metadata={1: "invalid"})


def test_metadata_rejects_non_finite_numbers():
    with pytest.raises(ValueError, match="non-finite"):
        make_manifest(metadata={"threshold": float("nan")})


def test_metadata_rejects_non_json_values():
    with pytest.raises(TypeError, match="non-JSON-compatible"):
        make_manifest(metadata={"value": object()})


def test_manifest_is_immutable():
    manifest = make_manifest()

    with pytest.raises(FrozenInstanceError):
        manifest.manifest_id = "changed"


def test_manifest_snapshots_are_independent():
    original = make_manifest()
    updated = make_manifest(
        manifest_id="manifest-002",
        metadata={"project": "NeuroIsoform", "revision": 2},
    )

    assert original.manifest_id == "manifest-001"
    assert updated.manifest_id == "manifest-002"
    assert "revision" not in original.metadata
    assert updated.metadata["revision"] == 2
