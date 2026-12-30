"""Immutable records of artifact integrity verification attempts."""

import re
from dataclasses import dataclass
from datetime import datetime
from enum import StrEnum

_SHA256_PATTERN = re.compile(r"[0-9a-fA-F]{64}\Z")


class IntegrityVerificationStatus(StrEnum):
    """Outcome of an artifact integrity verification attempt."""

    MATCH = "match"
    MISMATCH = "mismatch"
    CALCULATED = "calculated"
    FAILED = "failed"


@dataclass(frozen=True, slots=True)
class IntegrityVerificationRecord:
    """Immutable record of a checksum verification attempt.

    This model records verification results but performs no filesystem
    operations and does not calculate checksums.
    """

    verification_id: str
    artifact_id: str
    algorithm: str
    expected_checksum: str | None
    observed_checksum: str | None
    status: IntegrityVerificationStatus
    verified_at: datetime
    message: str | None = None

    def __post_init__(self) -> None:
        for field_name in ("verification_id", "artifact_id", "algorithm"):
            value = getattr(self, field_name)
            if not isinstance(value, str):
                raise TypeError(f"{field_name} must be a string")
            if not value.strip():
                raise ValueError(f"{field_name} must not be empty")

        if self.algorithm.upper() != "SHA256":
            raise ValueError("algorithm must be SHA256")
        object.__setattr__(self, "algorithm", "SHA256")

        if not isinstance(self.status, IntegrityVerificationStatus):
            raise TypeError("status must be an IntegrityVerificationStatus value")

        if not isinstance(self.verified_at, datetime):
            raise TypeError("verified_at must be a datetime")

        if self.verified_at.tzinfo is None or self.verified_at.utcoffset() is None:
            raise ValueError("verified_at must be timezone-aware")

        for field_name in ("expected_checksum", "observed_checksum"):
            value = getattr(self, field_name)
            if value is not None:
                if not isinstance(value, str):
                    raise TypeError(f"{field_name} must be a string or None")
                if _SHA256_PATTERN.fullmatch(value) is None:
                    raise ValueError(
                        f"{field_name} must be a 64-character hexadecimal SHA-256 checksum"
                    )
                object.__setattr__(self, field_name, value.lower())

        if self.message is not None:
            if not isinstance(self.message, str):
                raise TypeError("message must be a string or None")
            if not self.message.strip():
                raise ValueError("message must not be empty when supplied")

        if self.status in (
            IntegrityVerificationStatus.MATCH,
            IntegrityVerificationStatus.MISMATCH,
        ):
            if self.expected_checksum is None:
                raise ValueError(f"{self.status.value} requires expected_checksum")
            if self.observed_checksum is None:
                raise ValueError(f"{self.status.value} requires observed_checksum")

            checksums_match = self.expected_checksum == self.observed_checksum

            if self.status is IntegrityVerificationStatus.MATCH and not checksums_match:
                raise ValueError("MATCH requires identical checksums")

            if self.status is IntegrityVerificationStatus.MISMATCH and checksums_match:
                raise ValueError("MISMATCH requires different checksums")

        elif self.status is IntegrityVerificationStatus.CALCULATED:
            if self.expected_checksum is not None:
                raise ValueError("CALCULATED requires expected_checksum=None")
            if self.observed_checksum is None:
                raise ValueError("CALCULATED requires observed_checksum")

        elif self.status is IntegrityVerificationStatus.FAILED:
            if self.message is None:
                raise ValueError("FAILED requires a diagnostic message")
