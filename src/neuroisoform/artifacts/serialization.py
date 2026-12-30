"""Strict, versioned JSON serialization for artifact models.

This module performs in-memory conversion only. It does not read or write files.
"""

import json
from collections.abc import Mapping
from datetime import datetime
from typing import Any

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

SERIALIZATION_SCHEMA_VERSION = "1.0"


def _require_object(value: object, name: str) -> dict[str, Any]:
    if not isinstance(value, dict):
        raise TypeError(f"{name} must be a JSON object")
    if any(not isinstance(key, str) for key in value):
        raise TypeError(f"{name} keys must be strings")
    return value


def _require_exact_keys(
    value: dict[str, Any],
    required: set[str],
    name: str,
) -> None:
    actual = set(value)
    missing = required - actual
    unknown = actual - required
    if missing:
        raise ValueError(f"{name} is missing fields: {sorted(missing)}")
    if unknown:
        raise ValueError(f"{name} contains unknown fields: {sorted(unknown)}")


def _datetime_to_string(value: datetime) -> str:
    if not isinstance(value, datetime):
        raise TypeError("Timestamp value must be a datetime")
    if value.tzinfo is None or value.utcoffset() is None:
        raise ValueError("Timestamp must be timezone-aware")
    return value.isoformat()


def _datetime_from_string(value: object, field_name: str) -> datetime:
    if not isinstance(value, str):
        raise TypeError(f"{field_name} must be an ISO 8601 string")
    try:
        parsed = datetime.fromisoformat(value)
    except ValueError as exc:
        raise ValueError(f"{field_name} is not a valid ISO 8601 timestamp") from exc
    if parsed.tzinfo is None or parsed.utcoffset() is None:
        raise ValueError(f"{field_name} must include a timezone")
    return parsed


def _json_value(value: object) -> object:
    """Convert frozen model metadata into ordinary JSON-compatible containers."""
    if isinstance(value, Mapping):
        return {key: _json_value(item) for key, item in value.items()}
    if isinstance(value, (tuple, list)):
        return [_json_value(item) for item in value]
    if value is None or isinstance(value, (str, bool, int, float)):
        return value
    raise TypeError(f"Unsupported JSON metadata value: {type(value).__name__}")


def _require_string(value: object, field_name: str) -> str:
    if not isinstance(value, str):
        raise TypeError(f"{field_name} must be a string")
    return value


def _require_optional_string(value: object, field_name: str) -> str | None:
    if value is None:
        return None
    return _require_string(value, field_name)


def _require_string_list(value: object, field_name: str) -> tuple[str, ...]:
    if not isinstance(value, list):
        raise TypeError(f"{field_name} must be a JSON array")
    if any(not isinstance(item, str) for item in value):
        raise TypeError(f"{field_name} must contain only strings")
    return tuple(value)


def _require_mapping(value: object, field_name: str) -> dict[str, Any]:
    return _require_object(value, field_name)


def artifact_reference_to_dict(artifact: ArtifactReference) -> dict[str, Any]:
    if not isinstance(artifact, ArtifactReference):
        raise TypeError("artifact must be an ArtifactReference")
    return {
        "artifact_id": artifact.artifact_id,
        "location": artifact.location,
        "format": artifact.format,
        "origin": artifact.origin.value,
        "size_bytes": artifact.size_bytes,
        "sha256": artifact.sha256,
        "checksum_status": artifact.checksum_status.value,
        "sample_id": artifact.sample_id,
        "completion_status": artifact.completion_status.value,
        "validation_status": artifact.validation_status.value,
    }


def artifact_reference_from_dict(value: object) -> ArtifactReference:
    data = _require_object(value, "artifact")
    _require_exact_keys(
        data,
        {
            "artifact_id",
            "location",
            "format",
            "origin",
            "size_bytes",
            "sha256",
            "checksum_status",
            "sample_id",
            "completion_status",
            "validation_status",
        },
        "artifact",
    )
    size_bytes = data["size_bytes"]
    if size_bytes is not None and (isinstance(size_bytes, bool) or not isinstance(size_bytes, int)):
        raise TypeError("size_bytes must be an integer or None")

    try:
        return ArtifactReference(
            artifact_id=_require_string(data["artifact_id"], "artifact_id"),
            location=_require_string(data["location"], "location"),
            format=_require_string(data["format"], "format"),
            origin=ArtifactOrigin(_require_string(data["origin"], "origin")),
            size_bytes=size_bytes,
            sha256=_require_optional_string(data["sha256"], "sha256"),
            checksum_status=ChecksumStatus(
                _require_string(data["checksum_status"], "checksum_status")
            ),
            sample_id=_require_optional_string(data["sample_id"], "sample_id"),
            completion_status=ArtifactCompletionStatus(
                _require_string(data["completion_status"], "completion_status")
            ),
            validation_status=ArtifactValidationStatus(
                _require_string(data["validation_status"], "validation_status")
            ),
        )
    except ValueError as exc:
        raise ValueError(f"Invalid artifact reference: {exc}") from exc


def integrity_verification_record_to_dict(
    record: IntegrityVerificationRecord,
) -> dict[str, Any]:
    if not isinstance(record, IntegrityVerificationRecord):
        raise TypeError("record must be an IntegrityVerificationRecord")
    return {
        "verification_id": record.verification_id,
        "artifact_id": record.artifact_id,
        "algorithm": record.algorithm,
        "expected_checksum": record.expected_checksum,
        "observed_checksum": record.observed_checksum,
        "status": record.status.value,
        "verified_at": _datetime_to_string(record.verified_at),
        "message": record.message,
    }


def integrity_verification_record_from_dict(
    value: object,
) -> IntegrityVerificationRecord:
    data = _require_object(value, "integrity verification record")
    _require_exact_keys(
        data,
        {
            "verification_id",
            "artifact_id",
            "algorithm",
            "expected_checksum",
            "observed_checksum",
            "status",
            "verified_at",
            "message",
        },
        "integrity verification record",
    )
    try:
        return IntegrityVerificationRecord(
            verification_id=_require_string(data["verification_id"], "verification_id"),
            artifact_id=_require_string(data["artifact_id"], "artifact_id"),
            algorithm=_require_string(data["algorithm"], "algorithm"),
            expected_checksum=_require_optional_string(
                data["expected_checksum"], "expected_checksum"
            ),
            observed_checksum=_require_optional_string(
                data["observed_checksum"], "observed_checksum"
            ),
            status=IntegrityVerificationStatus(_require_string(data["status"], "status")),
            verified_at=_datetime_from_string(data["verified_at"], "verified_at"),
            message=_require_optional_string(data["message"], "message"),
        )
    except ValueError as exc:
        raise ValueError(f"Invalid integrity verification record: {exc}") from exc


def provenance_record_to_dict(record: ProvenanceRecord) -> dict[str, Any]:
    if not isinstance(record, ProvenanceRecord):
        raise TypeError("record must be a ProvenanceRecord")
    return {
        "provenance_id": record.provenance_id,
        "execution_id": record.execution_id,
        "stage_id": record.stage_id,
        "input_artifact_ids": list(record.input_artifact_ids),
        "output_artifact_ids": list(record.output_artifact_ids),
        "software_versions": _json_value(record.software_versions),
        "parameters": _json_value(record.parameters),
        "reference_metadata": _json_value(record.reference_metadata),
        "started_at": _datetime_to_string(record.started_at),
        "completed_at": _datetime_to_string(record.completed_at),
        "status": record.status.value,
        "warnings": list(record.warnings),
    }


def provenance_record_from_dict(value: object) -> ProvenanceRecord:
    data = _require_object(value, "provenance record")
    _require_exact_keys(
        data,
        {
            "provenance_id",
            "execution_id",
            "stage_id",
            "input_artifact_ids",
            "output_artifact_ids",
            "software_versions",
            "parameters",
            "reference_metadata",
            "started_at",
            "completed_at",
            "status",
            "warnings",
        },
        "provenance record",
    )
    try:
        return ProvenanceRecord(
            provenance_id=_require_string(data["provenance_id"], "provenance_id"),
            execution_id=_require_optional_string(data["execution_id"], "execution_id"),
            stage_id=_require_string(data["stage_id"], "stage_id"),
            input_artifact_ids=_require_string_list(
                data["input_artifact_ids"], "input_artifact_ids"
            ),
            output_artifact_ids=_require_string_list(
                data["output_artifact_ids"], "output_artifact_ids"
            ),
            software_versions=_require_mapping(data["software_versions"], "software_versions"),
            parameters=_require_mapping(data["parameters"], "parameters"),
            reference_metadata=_require_mapping(data["reference_metadata"], "reference_metadata"),
            started_at=_datetime_from_string(data["started_at"], "started_at"),
            completed_at=_datetime_from_string(data["completed_at"], "completed_at"),
            status=ProvenanceStatus(_require_string(data["status"], "status")),
            warnings=_require_string_list(data["warnings"], "warnings"),
        )
    except ValueError as exc:
        raise ValueError(f"Invalid provenance record: {exc}") from exc


def manifest_to_dict(manifest: ArtifactManifest) -> dict[str, Any]:
    """Return the versioned JSON-compatible envelope for a manifest."""
    if not isinstance(manifest, ArtifactManifest):
        raise TypeError("manifest must be an ArtifactManifest")
    if manifest.schema_version != SERIALIZATION_SCHEMA_VERSION:
        raise ValueError(
            f"Unsupported manifest schema version for serialization: {manifest.schema_version}"
        )
    return {
        "schema_version": SERIALIZATION_SCHEMA_VERSION,
        "manifest": {
            "manifest_id": manifest.manifest_id,
            "created_at": _datetime_to_string(manifest.created_at),
            "artifacts": [artifact_reference_to_dict(item) for item in manifest.artifacts],
            "verification_records": [
                integrity_verification_record_to_dict(item)
                for item in manifest.verification_records
            ],
            "metadata": _json_value(manifest.metadata),
        },
    }


def manifest_from_dict(value: object) -> ArtifactManifest:
    """Reconstruct a validated manifest from a versioned JSON-compatible envelope."""
    envelope = _require_object(value, "manifest envelope")
    _require_exact_keys(envelope, {"schema_version", "manifest"}, "manifest envelope")
    version = _require_string(envelope["schema_version"], "schema_version")
    if version != SERIALIZATION_SCHEMA_VERSION:
        raise ValueError(f"Unsupported serialization schema version: {version}")

    data = _require_object(envelope["manifest"], "manifest")
    _require_exact_keys(
        data,
        {
            "manifest_id",
            "created_at",
            "artifacts",
            "verification_records",
            "metadata",
        },
        "manifest",
    )
    if not isinstance(data["artifacts"], list):
        raise TypeError("artifacts must be a JSON array")
    if not isinstance(data["verification_records"], list):
        raise TypeError("verification_records must be a JSON array")

    metadata = _require_mapping(data["metadata"], "metadata")
    return ArtifactManifest(
        manifest_id=_require_string(data["manifest_id"], "manifest_id"),
        schema_version=version,
        created_at=_datetime_from_string(data["created_at"], "created_at"),
        artifacts=tuple(artifact_reference_from_dict(item) for item in data["artifacts"]),
        verification_records=tuple(
            integrity_verification_record_from_dict(item) for item in data["verification_records"]
        ),
        metadata=metadata,
    )


def _reject_duplicate_keys(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"Duplicate JSON object key: {key}")
        result[key] = value
    return result


def _reject_nonstandard_constant(value: str) -> None:
    raise ValueError(f"Invalid non-standard JSON numeric constant: {value}")


def manifest_to_json(manifest: ArtifactManifest, *, indent: int | None = 2) -> str:
    """Serialize a manifest to JSON text without performing file I/O."""
    return json.dumps(
        manifest_to_dict(manifest),
        ensure_ascii=False,
        allow_nan=False,
        indent=indent,
    )


def manifest_from_json(value: str) -> ArtifactManifest:
    """Parse JSON text and reconstruct a validated artifact manifest."""
    if not isinstance(value, str):
        raise TypeError("JSON input must be a string")
    try:
        parsed = json.loads(
            value,
            object_pairs_hook=_reject_duplicate_keys,
            parse_constant=_reject_nonstandard_constant,
        )
    except (json.JSONDecodeError, ValueError) as exc:
        raise ValueError(f"Invalid manifest JSON: {exc}") from exc
    return manifest_from_dict(parsed)
