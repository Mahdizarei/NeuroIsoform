import gzip
import hashlib

import pytest

from neuroisoform.io import StarSJImport, load_star_sj

VALID_ROW = "chr7\t50539915\t50540028\t1\t1\t1\t38\t2\t75\n"


def test_loads_plain_star_file_and_builds_observations(tmp_path):
    path = tmp_path / "sample.SJ.out.tab"
    path.write_text(VALID_ROW, encoding="utf-8")

    result = load_star_sj(
        path,
        sample_id="sample_01",
        genome_assembly="GRCh38",
        tool_version="2.7.11b",
    )

    assert isinstance(result, StarSJImport)
    assert len(result.records) == 1
    assert len(result.observations) == 1
    assert result.observations[0].sample_id == "sample_01"
    assert result.observations[0].unique_read_count == 38


def test_loads_gzip_file_automatically(tmp_path):
    path = tmp_path / "sample.SJ.out.tab.gz"

    with gzip.open(path, "wt", encoding="utf-8") as handle:
        handle.write(VALID_ROW)

    result = load_star_sj(
        path,
        sample_id="sample_01",
        genome_assembly="GRCh38",
    )

    assert len(result.records) == 1
    assert len(result.observations) == 1


def test_detects_gzip_by_content_not_extension(tmp_path):
    path = tmp_path / "sample.data"

    with gzip.open(path, "wt", encoding="utf-8") as handle:
        handle.write(VALID_ROW)

    result = load_star_sj(
        path,
        sample_id="sample_01",
        genome_assembly="GRCh38",
    )

    assert len(result.records) == 1


def test_checksum_matches_original_file_bytes(tmp_path):
    path = tmp_path / "sample.SJ.out.tab"
    original_bytes = VALID_ROW.encode("utf-8")
    path.write_bytes(original_bytes)

    result = load_star_sj(
        path,
        sample_id="sample_01",
        genome_assembly="GRCh38",
    )

    expected = hashlib.sha256(original_bytes).hexdigest()
    assert result.provenance.source_sha256 == expected


def test_gzip_checksum_is_for_compressed_source_bytes(tmp_path):
    path = tmp_path / "sample.SJ.out.tab.gz"

    with gzip.open(path, "wt", encoding="utf-8") as handle:
        handle.write(VALID_ROW)

    original_bytes = path.read_bytes()

    result = load_star_sj(
        path,
        sample_id="sample_01",
        genome_assembly="GRCh38",
    )

    assert result.provenance.source_sha256 == hashlib.sha256(original_bytes).hexdigest()


def test_provenance_preserves_metadata(tmp_path):
    path = tmp_path / "sample.SJ.out.tab"
    path.write_text(VALID_ROW, encoding="utf-8")

    result = load_star_sj(
        path,
        sample_id="sample_01",
        genome_assembly="GRCh38",
        tool_version="2.7.11b",
        annotation_release="Ensembl_99",
    )

    assert result.provenance.tool_name == "STAR"
    assert result.provenance.tool_version == "2.7.11b"
    assert result.provenance.genome_assembly == "GRCh38"
    assert result.provenance.annotation_release == "Ensembl_99"
    assert result.provenance.source_file == path.name


def test_missing_tool_version_is_explicitly_recorded(tmp_path):
    path = tmp_path / "sample.SJ.out.tab"
    path.write_text(VALID_ROW, encoding="utf-8")

    result = load_star_sj(
        path,
        sample_id="sample_01",
        genome_assembly="GRCh38",
    )

    assert result.provenance.tool_version == "not_recorded"


def test_observations_share_import_provenance(tmp_path):
    path = tmp_path / "sample.SJ.out.tab"
    path.write_text(VALID_ROW, encoding="utf-8")

    result = load_star_sj(
        path,
        sample_id="sample_01",
        genome_assembly="GRCh38",
    )

    assert result.observations[0].provenance == result.provenance


def test_missing_file_is_rejected(tmp_path):
    with pytest.raises(FileNotFoundError):
        load_star_sj(
            tmp_path / "missing.SJ.out.tab",
            sample_id="sample_01",
            genome_assembly="GRCh38",
        )


def test_directory_is_rejected(tmp_path):
    with pytest.raises(IsADirectoryError):
        load_star_sj(
            tmp_path,
            sample_id="sample_01",
            genome_assembly="GRCh38",
        )


def test_invalid_sample_id_is_rejected(tmp_path):
    path = tmp_path / "sample.SJ.out.tab"
    path.write_text(VALID_ROW, encoding="utf-8")

    with pytest.raises(ValueError, match="sample_id"):
        load_star_sj(path, sample_id=" ", genome_assembly="GRCh38")


def test_invalid_genome_assembly_is_rejected(tmp_path):
    path = tmp_path / "sample.SJ.out.tab"
    path.write_text(VALID_ROW, encoding="utf-8")

    with pytest.raises(ValueError, match="genome_assembly"):
        load_star_sj(path, sample_id="sample_01", genome_assembly=" ")


def test_malformed_row_is_not_silently_skipped(tmp_path):
    path = tmp_path / "sample.SJ.out.tab"
    path.write_text(VALID_ROW + "malformed\n", encoding="utf-8")

    with pytest.raises(ValueError, match="Line 2"):
        load_star_sj(
            path,
            sample_id="sample_01",
            genome_assembly="GRCh38",
        )


def test_empty_file_returns_empty_import(tmp_path):
    path = tmp_path / "empty.SJ.out.tab"
    path.write_bytes(b"")

    result = load_star_sj(
        path,
        sample_id="sample_01",
        genome_assembly="GRCh38",
    )

    assert result.records == ()
    assert result.observations == ()
    assert len(result.provenance.source_sha256) == 64
