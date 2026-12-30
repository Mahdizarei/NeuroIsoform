import pytest

from neuroisoform.evidence import (
    GenomicInterval,
    JunctionObservation,
    Provenance,
    SampleMetadata,
    Strand,
)


def test_interval_uses_half_open_coordinates():
    interval = GenomicInterval("chr1", 99, 200, Strand.PLUS)
    assert interval.length == 101


def test_interval_rejects_invalid_coordinates():
    with pytest.raises(ValueError):
        GenomicInterval("chr1", 200, 200)
    with pytest.raises(ValueError):
        GenomicInterval("chr1", -1, 200)


def test_sample_metadata_preserves_biological_identity():
    sample = SampleMetadata(
        sample_id="sample_01",
        donor_id="donor_01",
        clone_id="clone_A",
        timepoint="D21",
    )
    assert sample.donor_id == "donor_01"
    assert sample.clone_id == "clone_A"


def test_junction_observation_stores_read_counts():
    interval = GenomicInterval("chr7", 50_539_914, 50_540_028, Strand.PLUS)
    junction = JunctionObservation(
        junction_id="junction_001",
        sample_id="sample_01",
        intron_interval=interval,
        unique_read_count=38,
        multi_mapping_read_count=2,
    )
    assert junction.unique_read_count == 38
    assert junction.intron_interval.length == 114


def test_junction_observation_rejects_negative_counts():
    with pytest.raises(ValueError):
        JunctionObservation(
            junction_id="junction_001",
            sample_id="sample_01",
            intron_interval=GenomicInterval("chr1", 100, 200),
            unique_read_count=-1,
        )


def test_provenance_validates_sha256():
    record = Provenance(
        source_file="sample.SJ.out.tab",
        tool_name="STAR",
        tool_version="2.7.11b",
        genome_assembly="GRCh38",
        source_sha256="a" * 64,
    )
    assert record.genome_assembly == "GRCh38"

    with pytest.raises(ValueError):
        Provenance(
            source_file="sample.SJ.out.tab",
            tool_name="STAR",
            tool_version="2.7.11b",
            genome_assembly="GRCh38",
            source_sha256="not-a-checksum",
        )
