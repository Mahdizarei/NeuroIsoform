"""Immutable artifact identity and technical metadata models."""

import re
from dataclasses import dataclass
from enum import StrEnum

_SHA256_PATTERN = re.compile(r"[0-9a-fA-F]{64}\Z")


class ArtifactOrigin(StrEnum):
    """Origin category for an artifact."""

    ORIGINAL_INPUT = "original_input"
    DERIVED_OUTPUT = "derived_output"


class ArtifactCompletionStatus(StrEnum):
    """Whether an artifact is known to be complete."""

    COMPLETE = "complete"
    PARTIAL = "partial"
    UNKNOWN = "unknown"


class ArtifactValidationStatus(StrEnum):
    """Validation state of an artifact."""

    UNVALIDATED = "unvalidated"
    VALID = "valid"
    INVALID = "invalid"


class ChecksumStatus(StrEnum):
    """Evidence available for an artifact checksum."""

    UNAVAILABLE = "unavailable"
    RECORDED = "recorded"
    VERIFIED = "verified"


@dataclass(frozen=True, slots=True)
class ArtifactReference:
    """Immutable reference to an artifact without filesystem operations."""

    artifact_id: str
    location: str
    format: str
    origin: ArtifactOrigin
    size_bytes: int | None = None
    sha256: str | None = None
    checksum_status: ChecksumStatus = ChecksumStatus.UNAVAILABLE
    sample_id: str | None = None
    completion_status: ArtifactCompletionStatus = ArtifactCompletionStatus.UNKNOWN
    validation_status: ArtifactValidationStatus = ArtifactValidationStatus.UNVALIDATED

    def __post_init__(self) -> None:
        for field_name in ("artifact_id", "location", "format"):
            value = getattr(self, field_name)
            if not isinstance(value, str):
                raise TypeError(f"{field_name} must be a string")
            if not value.strip():
                raise ValueError(f"{field_name} must not be empty")

        if self.sample_id is not None:
            if not isinstance(self.sample_id, str):
                raise TypeError("sample_id must be a string or None")
            if not self.sample_id.strip():
                raise ValueError("sample_id must not be empty")

        if self.size_bytes is not None:
            if isinstance(self.size_bytes, bool) or not isinstance(self.size_bytes, int):
                raise TypeError("size_bytes must be an integer or None")
            if self.size_bytes < 0:
                raise ValueError("size_bytes must not be negative")

        if self.sha256 is not None:
            if not isinstance(self.sha256, str):
                raise TypeError("sha256 must be a string or None")
            if _SHA256_PATTERN.fullmatch(self.sha256) is None:
                raise ValueError("sha256 must be a 64-character hexadecimal SHA-256")
            object.__setattr__(self, "sha256", self.sha256.lower())

        enum_fields = (
            ("origin", ArtifactOrigin),
            ("checksum_status", ChecksumStatus),
            ("completion_status", ArtifactCompletionStatus),
            ("validation_status", ArtifactValidationStatus),
        )
        for field_name, expected_type in enum_fields:
            if not isinstance(getattr(self, field_name), expected_type):
                raise TypeError(f"{field_name} must be an {expected_type.__name__} value")

        if self.checksum_status is ChecksumStatus.UNAVAILABLE and self.sha256 is not None:
            raise ValueError("UNAVAILABLE checksum status requires sha256=None")

        if self.checksum_status in (ChecksumStatus.RECORDED, ChecksumStatus.VERIFIED):
            if self.sha256 is None:
                raise ValueError(
                    f"{self.checksum_status.value} checksum status requires a SHA-256 value"
                )
