"""Immutable artifact manifest snapshots."""

import math
from collections.abc import Mapping
from dataclasses import dataclass
from datetime import datetime
from types import MappingProxyType

from neuroisoform.artifacts.integrity import (
    IntegrityVerificationRecord,
    IntegrityVerificationStatus,
)
from neuroisoform.artifacts.models import ArtifactReference, ChecksumStatus


def _freeze_json_value(value: object, path: str = "metadata") -> object:
    """Validate and recursively freeze a JSON-compatible value."""

    if value is None or isinstance(value, (str, bool, int)):
        return value

    if isinstance(value, float):
        if not math.isfinite(value):
            raise ValueError(f"{path} contains a non-finite number")
        return value

    if isinstance(value, Mapping):
        frozen = {}
        for key, item in value.items():
            if not isinstance(key, str):
                raise TypeError(f"{path} contains a non-string mapping key")
            frozen[key] = _freeze_json_value(item, f"{path}.{key}")
        return MappingProxyType(frozen)

    if isinstance(value, (list, tuple)):
        return tuple(
            _freeze_json_value(item, f"{path}[{index}]") for index, item in enumerate(value)
        )

    raise TypeError(f"{path} contains a non-JSON-compatible value")


def _freeze_records(
    value: object,
    field_name: str,
    expected_type: type,
) -> tuple:
    """Validate and defensively copy a sequence of model records."""

    if not isinstance(value, (tuple, list)):
        raise TypeError(f"{field_name} must be a tuple or list")

    records = tuple(value)

    for index, record in enumerate(records):
        if not isinstance(record, expected_type):
            raise TypeError(f"{field_name}[{index}] must be a {expected_type.__name__}")

    return records


@dataclass(frozen=True, slots=True)
class ArtifactManifest:
    """Immutable snapshot of artifact references and integrity history."""

    manifest_id: str
    schema_version: str
    created_at: datetime
    artifacts: tuple[ArtifactReference, ...]
    verification_records: tuple[IntegrityVerificationRecord, ...]
    metadata: Mapping[str, object]

    def __post_init__(self) -> None:
        for field_name in ("manifest_id", "schema_version"):
            value = getattr(self, field_name)
            if not isinstance(value, str):
                raise TypeError(f"{field_name} must be a string")
            if not value.strip():
                raise ValueError(f"{field_name} must not be empty")

        if not isinstance(self.created_at, datetime):
            raise TypeError("created_at must be a datetime")

        if self.created_at.tzinfo is None or self.created_at.utcoffset() is None:
            raise ValueError("created_at must be timezone-aware")

        artifacts = _freeze_records(
            self.artifacts,
            "artifacts",
            ArtifactReference,
        )
        verification_records = _freeze_records(
            self.verification_records,
            "verification_records",
            IntegrityVerificationRecord,
        )

        object.__setattr__(self, "artifacts", artifacts)
        object.__setattr__(
            self,
            "verification_records",
            verification_records,
        )

        artifact_by_id = {}
        for artifact in artifacts:
            if artifact.artifact_id in artifact_by_id:
                raise ValueError(f"Duplicate artifact_id: {artifact.artifact_id}")
            artifact_by_id[artifact.artifact_id] = artifact

        verification_ids = set()
        for record in verification_records:
            if record.verification_id in verification_ids:
                raise ValueError(f"Duplicate verification_id: {record.verification_id}")
            verification_ids.add(record.verification_id)

            if record.artifact_id not in artifact_by_id:
                raise ValueError(
                    "Verification record references an artifact "
                    f"not present in this manifest: {record.artifact_id}"
                )

        matching_records_by_artifact = {}
        for record in verification_records:
            if record.status is IntegrityVerificationStatus.MATCH:
                matching_records_by_artifact.setdefault(record.artifact_id, []).append(record)

        for artifact in artifacts:
            if artifact.checksum_status is ChecksumStatus.VERIFIED:
                matching_records = matching_records_by_artifact.get(artifact.artifact_id, [])

                if artifact.sha256 is None:
                    raise ValueError(
                        f"Verified artifact {artifact.artifact_id} must have a SHA-256 checksum"
                    )

                if not any(
                    record.observed_checksum == artifact.sha256 for record in matching_records
                ):
                    raise ValueError(
                        f"Verified artifact {artifact.artifact_id} "
                        "requires a matching MATCH verification record"
                    )

        if not isinstance(self.metadata, Mapping):
            raise TypeError("metadata must be a mapping")

        frozen_metadata = _freeze_json_value(self.metadata, "metadata")
        object.__setattr__(self, "metadata", frozen_metadata)
