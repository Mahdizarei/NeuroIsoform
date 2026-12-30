"""Tests for strict artifact JSON serialization."""

import json
from datetime import UTC, datetime

import pytest

from neuroisoform.artifacts.integrity import (
    IntegrityVerificationRecord,
    IntegrityVerificationStatus,
)
from neuroisoform.artifacts.manifest import ArtifactManifest
from neuroisoform.artifacts.models import (
    ArtifactCompletionStatus,
    ArtifactOrigin,
    ArtifactReference,
    ArtifactValidationStatus,
    ChecksumStatus,
)
from neuroisoform.artifacts.provenance import ProvenanceRecord, ProvenanceStatus
from neuroisoform.artifacts.serialization import (
    SERIALIZATION_SCHEMA_VERSION,
    artifact_reference_from_dict,
    artifact_reference_to_dict,
    integrity_verification_record_from_dict,
    integrity_verification_record_to_dict,
    manifest_from_dict,
    manifest_from_json,
    manifest_to_dict,
    manifest_to_json,
    provenance_record_from_dict,
    provenance_record_to_dict,
)

NOW = datetime(2026, 12, 21, 18, 0, tzinfo=UTC)
SHA = "a" * 64
OTHER_SHA = "b" * 64


def make_artifact() -> ArtifactReference:
    return ArtifactReference(
        artifact_id="artifact-001",
        location="results/sample.bam",
        format="BAM",
        origin=ArtifactOrigin.DERIVED_OUTPUT,
        size_bytes=1024,
        sha256=SHA,
        checksum_status=ChecksumStatus.VERIFIED,
        sample_id="sample-01",
        completion_status=ArtifactCompletionStatus.COMPLETE,
        validation_status=ArtifactValidationStatus.VALID,
    )


def make_verification() -> IntegrityVerificationRecord:
    return IntegrityVerificationRecord(
        verification_id="verification-001",
        artifact_id="artifact-001",
        algorithm="SHA256",
        expected_checksum=SHA,
        observed_checksum=SHA,
        status=IntegrityVerificationStatus.MATCH,
        verified_at=NOW,
    )


def make_provenance() -> ProvenanceRecord:
    return ProvenanceRecord(
        provenance_id="provenance-001",
        execution_id=None,
        stage_id="standalone_analysis",
        input_artifact_ids=("input-001",),
        output_artifact_ids=("artifact-001",),
        software_versions={"tool": "1.2.3", "dependencies": {"numpy": "2.0"}},
        parameters={"threads": 4, "filters": ["A", "B"]},
        reference_metadata={"assembly": "GRCh38"},
        started_at=NOW,
        completed_at=NOW,
        status=ProvenanceStatus.COMPLETED,
        warnings=("Example warning",),
    )


def make_manifest() -> ArtifactManifest:
    return ArtifactManifest(
        manifest_id="manifest-001",
        schema_version=SERIALIZATION_SCHEMA_VERSION,
        created_at=NOW,
        artifacts=(make_artifact(),),
        verification_records=(make_verification(),),
        metadata={"project": "test", "nested": {"labels": ["one", "two"]}},
    )


def test_artifact_reference_round_trip():
    artifact = make_artifact()
    restored = artifact_reference_from_dict(artifact_reference_to_dict(artifact))
    assert restored == artifact


def test_integrity_record_round_trip():
    record = make_verification()
    restored = integrity_verification_record_from_dict(
        integrity_verification_record_to_dict(record)
    )
    assert restored == record


def test_provenance_record_round_trip():
    record = make_provenance()
    restored = provenance_record_from_dict(provenance_record_to_dict(record))
    assert restored == record
    assert restored.parameters["filters"] == ("A", "B")


def test_manifest_dict_round_trip():
    manifest = make_manifest()
    restored = manifest_from_dict(manifest_to_dict(manifest))
    assert restored == manifest
    assert restored.metadata["nested"]["labels"] == ("one", "two")


def test_manifest_json_round_trip():
    manifest = make_manifest()
    serialized = manifest_to_json(manifest)
    restored = manifest_from_json(serialized)
    assert restored == manifest
    assert json.loads(serialized)["schema_version"] == "1.0"


def test_manifest_json_is_valid_standard_json():
    serialized = manifest_to_json(make_manifest())
    assert json.loads(serialized)["manifest"]["manifest_id"] == "manifest-001"


def test_unsupported_schema_version_is_rejected():
    data = manifest_to_dict(make_manifest())
    data["schema_version"] = "2.0"
    with pytest.raises(ValueError, match="Unsupported serialization schema version"):
        manifest_from_dict(data)


def test_manifest_with_unsupported_model_schema_cannot_be_serialized():
    manifest = ArtifactManifest(
        manifest_id="manifest-002",
        schema_version="2.0",
        created_at=NOW,
        artifacts=(),
        verification_records=(),
        metadata={},
    )
    with pytest.raises(ValueError, match="Unsupported manifest schema version"):
        manifest_to_dict(manifest)


def test_unknown_envelope_field_is_rejected():
    data = manifest_to_dict(make_manifest())
    data["unexpected"] = True
    with pytest.raises(ValueError, match="unknown fields"):
        manifest_from_dict(data)


def test_unknown_artifact_field_is_rejected():
    data = artifact_reference_to_dict(make_artifact())
    data["unexpected"] = True
    with pytest.raises(ValueError, match="unknown fields"):
        artifact_reference_from_dict(data)


def test_missing_artifact_field_is_rejected():
    data = artifact_reference_to_dict(make_artifact())
    del data["format"]
    with pytest.raises(ValueError, match="missing fields"):
        artifact_reference_from_dict(data)


def test_naive_timestamp_is_rejected():
    data = manifest_to_dict(make_manifest())
    data["manifest"]["created_at"] = "2026-12-21T18:00:00"
    with pytest.raises(ValueError, match="must include a timezone"):
        manifest_from_dict(data)


def test_invalid_timestamp_is_rejected():
    data = manifest_to_dict(make_manifest())
    data["manifest"]["created_at"] = "not-a-timestamp"
    with pytest.raises(ValueError, match="valid ISO 8601"):
        manifest_from_dict(data)


def test_invalid_artifact_enum_is_rejected():
    data = artifact_reference_to_dict(make_artifact())
    data["origin"] = "unknown_origin"
    with pytest.raises(ValueError, match="Invalid artifact reference"):
        artifact_reference_from_dict(data)


def test_verified_artifact_requires_matching_verification():
    data = manifest_to_dict(make_manifest())
    data["manifest"]["verification_records"][0]["observed_checksum"] = OTHER_SHA
    data["manifest"]["verification_records"][0]["expected_checksum"] = OTHER_SHA
    with pytest.raises(ValueError, match="requires a matching MATCH"):
        manifest_from_dict(data)


def test_duplicate_json_keys_are_rejected():
    serialized = manifest_to_json(make_manifest())
    duplicate = serialized.replace(
        '"schema_version": "1.0",',
        '"schema_version": "1.0", "schema_version": "1.0",',
        1,
    )
    with pytest.raises(ValueError, match="Duplicate JSON object key"):
        manifest_from_json(duplicate)


def test_nonstandard_json_nan_is_rejected():
    serialized = manifest_to_json(make_manifest())
    malformed = serialized.replace('"project": "test"', '"project": NaN')
    with pytest.raises(ValueError, match="non-standard JSON numeric constant"):
        manifest_from_json(malformed)


def test_invalid_json_is_rejected():
    with pytest.raises(ValueError, match="Invalid manifest JSON"):
        manifest_from_json('{"schema_version":')


def test_manifest_json_requires_string_input():
    with pytest.raises(TypeError, match="JSON input must be a string"):
        manifest_from_json(None)


def test_manifest_metadata_is_reconstructed_as_immutable():
    restored = manifest_from_json(manifest_to_json(make_manifest()))
    with pytest.raises(TypeError):
        restored.metadata["new"] = "value"


def test_provenance_unknown_field_is_rejected():
    data = provenance_record_to_dict(make_provenance())
    data["unexpected"] = True
    with pytest.raises(ValueError, match="unknown fields"):
        provenance_record_from_dict(data)


def test_integrity_unknown_field_is_rejected():
    data = integrity_verification_record_to_dict(make_verification())
    data["unexpected"] = True
    with pytest.raises(ValueError, match="unknown fields"):
        integrity_verification_record_from_dict(data)
