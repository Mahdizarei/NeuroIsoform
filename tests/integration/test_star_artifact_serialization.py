import hashlib
from datetime import UTC, datetime

from neuroisoform.artifacts import (
    ArtifactManifest,
    ChecksumStatus,
    manifest_from_json,
    manifest_to_json,
)
from neuroisoform.io import load_star_sj, star_sj_import_to_artifact_reference

VALID_ROW = "chr7\t50539915\t50540100\t1\t1\t1\t38\t2\t75\n"


def test_star_artifact_reference_survives_manifest_json_round_trip(tmp_path):
    source = tmp_path / "sample.SJ.out.tab"
    original_bytes = VALID_ROW.encode("utf-8")
    source.write_bytes(original_bytes)

    imported = load_star_sj(
        source,
        sample_id="sample_01",
        genome_assembly="GRCh38",
        tool_version="2.7.11b",
    )

    artifact = star_sj_import_to_artifact_reference(
        imported,
        artifact_id="star_input_001",
        location=str(source),
    )

    manifest = ArtifactManifest(
        manifest_id="manifest_star_001",
        schema_version="1.0",
        created_at=datetime.now(UTC),
        artifacts=(artifact,),
        verification_records=(),
        metadata={"source_tool": "STAR"},
    )

    serialized = manifest_to_json(manifest)
    restored = manifest_from_json(serialized)

    restored_artifact = restored.artifacts[0]

    assert restored.manifest_id == manifest.manifest_id
    assert restored_artifact == artifact
    assert restored_artifact.sha256 == hashlib.sha256(original_bytes).hexdigest()
    assert restored_artifact.checksum_status is ChecksumStatus.RECORDED
    assert restored.metadata["source_tool"] == "STAR"
