"""Protocol-based input adapter for STAR SJ.out.tab files."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import replace
from datetime import UTC, datetime
from uuid import uuid4

from neuroisoform.artifacts.integrity import (
    IntegrityVerificationRecord,
    IntegrityVerificationStatus,
)
from neuroisoform.artifacts.models import ChecksumStatus
from neuroisoform.io.adapters import AdapterResult, InputSource
from neuroisoform.io.artifact_adapter import star_sj_import_to_artifact_reference
from neuroisoform.io.star_loader import StarSJImport, load_star_sj


class ChecksumMismatchError(ValueError):
    """Raised when an imported source does not match its expected checksum.

    The failed comparison is retained in ``verification_record`` so callers
    can preserve the integrity evidence even though import did not succeed.
    """

    def __init__(self, verification_record: IntegrityVerificationRecord) -> None:
        if verification_record.status is not IntegrityVerificationStatus.MISMATCH:
            raise ValueError("ChecksumMismatchError requires a MISMATCH record")

        self.verification_record = verification_record
        super().__init__(
            "STAR input SHA-256 does not match the expected checksum "
            f"for artifact {verification_record.artifact_id!r}"
        )


class StarSJInputAdapter:
    """Import STAR junction files through the common input-adapter protocol."""

    adapter_key = "star_sj"
    supported_formats = frozenset({"star_sj_out_tab"})

    def import_input(
        self,
        source: InputSource,
        *,
        parameters: Mapping[str, object],
    ) -> AdapterResult[StarSJImport]:
        """Load STAR junction evidence and preserve source integrity metadata."""
        if not isinstance(source, InputSource):
            raise TypeError("source must be an InputSource")

        if source.format not in self.supported_formats:
            raise ValueError(f"Unsupported STAR input format: {source.format!r}")

        if source.sample_id is None:
            raise ValueError("STAR input requires InputSource.sample_id")

        if not isinstance(parameters, Mapping):
            raise TypeError("parameters must be a mapping")

        allowed_parameters = {
            "artifact_id",
            "genome_assembly",
            "tool_version",
            "annotation_release",
        }
        unknown_parameters = set(parameters) - allowed_parameters
        if unknown_parameters:
            names = ", ".join(sorted(str(item) for item in unknown_parameters))
            raise ValueError(f"Unknown STAR import parameters: {names}")

        artifact_id = self._required_string(parameters, "artifact_id")
        genome_assembly = self._required_string(parameters, "genome_assembly")
        tool_version = self._optional_string(
            parameters,
            "tool_version",
            default="not_recorded",
        )
        annotation_release = self._optional_string(
            parameters,
            "annotation_release",
            default=None,
        )

        imported = load_star_sj(
            source.location,
            sample_id=source.sample_id,
            genome_assembly=genome_assembly,
            tool_version=tool_version,
            annotation_release=annotation_release,
        )

        artifact = star_sj_import_to_artifact_reference(
            imported,
            artifact_id=artifact_id,
            location=source.location,
        )

        observed_checksum = imported.provenance.source_sha256
        verification_record = None

        if source.expected_sha256 is None:
            if observed_checksum is not None:
                verification_record = IntegrityVerificationRecord(
                    verification_id=f"verification_{uuid4().hex}",
                    artifact_id=artifact_id,
                    algorithm="SHA256",
                    expected_checksum=None,
                    observed_checksum=observed_checksum,
                    status=IntegrityVerificationStatus.CALCULATED,
                    verified_at=datetime.now(UTC),
                )
        else:
            if observed_checksum is None:
                raise ValueError("STAR loader did not provide a checksum for the imported source")

            matches = observed_checksum == source.expected_sha256
            verification_record = IntegrityVerificationRecord(
                verification_id=f"verification_{uuid4().hex}",
                artifact_id=artifact_id,
                algorithm="SHA256",
                expected_checksum=source.expected_sha256,
                observed_checksum=observed_checksum,
                status=(
                    IntegrityVerificationStatus.MATCH
                    if matches
                    else IntegrityVerificationStatus.MISMATCH
                ),
                verified_at=datetime.now(UTC),
            )

            if not matches:
                raise ChecksumMismatchError(verification_record)

            artifact = replace(
                artifact,
                checksum_status=ChecksumStatus.VERIFIED,
            )

        verification_records = (verification_record,) if verification_record is not None else ()

        return AdapterResult(
            artifact=artifact,
            parsed_data=imported,
            verification_records=verification_records,
            metadata={
                "input_format": source.format,
                "genome_assembly": genome_assembly,
                "tool_version": tool_version,
                "annotation_release": annotation_release,
            },
        )

    @staticmethod
    def _required_string(parameters: Mapping[str, object], name: str) -> str:
        if name not in parameters:
            raise ValueError(f"{name} is required")

        value = parameters[name]
        if not isinstance(value, str):
            raise TypeError(f"{name} must be a string")
        if not value.strip():
            raise ValueError(f"{name} must not be empty")
        return value

    @staticmethod
    def _optional_string(
        parameters: Mapping[str, object],
        name: str,
        *,
        default: str | None,
    ) -> str | None:
        value = parameters.get(name, default)
        if value is None:
            return None
        if not isinstance(value, str):
            raise TypeError(f"{name} must be a string or None")
        if not value.strip():
            raise ValueError(f"{name} must not be empty when supplied")
        return value
