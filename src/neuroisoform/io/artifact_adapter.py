"""Adapters connecting STAR ingestion results to artifact models."""

from __future__ import annotations

from neuroisoform.artifacts.models import (
    ArtifactOrigin,
    ArtifactReference,
    ChecksumStatus,
)
from neuroisoform.io.star_loader import StarSJImport


def star_sj_import_to_artifact_reference(
    result: StarSJImport,
    *,
    artifact_id: str,
    location: str,
) -> ArtifactReference:
    """Create an artifact reference for the original STAR junction input.

    This adapter uses only metadata already present in the import result.
    It does not inspect the source file or independently verify its checksum.

    The caller supplies the artifact identity and location because the
    STAR import result retains only the source filename in its provenance.
    """
    if not isinstance(result, StarSJImport):
        raise TypeError("result must be a StarSJImport")

    checksum = result.provenance.source_sha256
    checksum_status = (
        ChecksumStatus.RECORDED if checksum is not None else ChecksumStatus.UNAVAILABLE
    )

    return ArtifactReference(
        artifact_id=artifact_id,
        location=location,
        format="star_sj_out_tab",
        origin=ArtifactOrigin.ORIGINAL_INPUT,
        sha256=checksum,
        checksum_status=checksum_status,
        sample_id=result.sample_id,
    )
