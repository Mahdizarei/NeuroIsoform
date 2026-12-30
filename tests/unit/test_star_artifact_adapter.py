import gzip
import hashlib

import pytest

from neuroisoform.artifacts.models import (
    ArtifactCompletionStatus,
    ArtifactOrigin,
    ArtifactReference,
    ArtifactValidationStatus,
    ChecksumStatus,
)
from neuroisoform.io import load_star_sj, star_sj_import_to_artifact_reference

VALID_ROW = "chr7\t50539915\t50540100\t1\t1\t1\t38\t2\t75\n"


def test_adapts_star_import_to_original_artifact_reference(tmp_path):
    path = tmp_path / "sample.SJ.out.tab"
    original_bytes = VALID_ROW.encode("utf-8")
    path.write_bytes(original_bytes)

    result = load_star_sj(
        path,
        sample_id="sample_01",
        genome_assembly="GRCh38",
        tool_version="2.7.11b",
    )

    artifact = star_sj_import_to_artifact_reference(
        result,
        artifact_id="artifact_001",
        location=str(path),
    )

    assert isinstance(artifact, ArtifactReference)
    assert artifact.artifact_id == "artifact_001"
    assert artifact.location == str(path)
    assert artifact.format == "star_sj_out_tab"
    assert artifact.origin is ArtifactOrigin.ORIGINAL_INPUT
    assert artifact.sample_id == "sample_01"
    assert artifact.sha256 == hashlib.sha256(original_bytes).hexdigest()
    assert artifact.checksum_status is ChecksumStatus.RECORDED
    assert artifact.completion_status is ArtifactCompletionStatus.UNKNOWN
    assert artifact.validation_status is ArtifactValidationStatus.UNVALIDATED
    assert artifact.size_bytes is None


def test_gzip_source_checksum_remains_recorded_over_original_bytes(tmp_path):
    path = tmp_path / "sample.SJ.out.tab.gz"

    with gzip.open(path, "wt", encoding="utf-8") as handle:
        handle.write(VALID_ROW)

    original_bytes = path.read_bytes()
    result = load_star_sj(
        path,
        sample_id="sample_01",
        genome_assembly="GRCh38",
    )

    artifact = star_sj_import_to_artifact_reference(
        result,
        artifact_id="artifact_gzip",
        location=str(path),
    )

    assert artifact.sha256 == hashlib.sha256(original_bytes).hexdigest()
    assert artifact.checksum_status is ChecksumStatus.RECORDED


def test_adapter_rejects_non_star_import_result():
    with pytest.raises(TypeError, match="StarSJImport"):
        star_sj_import_to_artifact_reference(
            object(),
            artifact_id="artifact_001",
            location="sample.SJ.out.tab",
        )


def test_adapter_does_not_change_import_result_or_provenance(tmp_path):
    path = tmp_path / "sample.SJ.out.tab"
    path.write_text(VALID_ROW, encoding="utf-8")

    result = load_star_sj(
        path,
        sample_id="sample_01",
        genome_assembly="GRCh38",
    )
    original_provenance = result.provenance
    original_observations = result.observations

    star_sj_import_to_artifact_reference(
        result,
        artifact_id="artifact_001",
        location=str(path),
    )

    assert result.provenance is original_provenance
    assert result.observations is original_observations
