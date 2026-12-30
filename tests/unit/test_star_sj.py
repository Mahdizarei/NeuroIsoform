import pytest

from neuroisoform.evidence import Provenance, Strand
from neuroisoform.io import StarSJRecord, parse_star_sj

VALID_ROW = "chr7\t50539915\t50540028\t1\t1\t1\t38\t2\t75"


def test_parse_preserves_all_nine_source_fields():
    record = parse_star_sj([VALID_ROW])[0]
    assert isinstance(record, StarSJRecord)
    assert record.raw_fields == tuple(VALID_ROW.split("\t"))
    assert record.motif == "GT/AG"
    assert record.annotated is True
    assert record.max_spliced_alignment_overhang == 75


def test_coordinates_convert_to_zero_based_half_open():
    interval = parse_star_sj([VALID_ROW])[0].intron_interval
    assert interval.start0 == 50_539_914
    assert interval.end0 == 50_540_028
    assert interval.length == 114
    assert interval.strand is Strand.PLUS


@pytest.mark.parametrize(
    ("code", "expected"),
    [(0, Strand.UNSTRANDED), (1, Strand.PLUS), (2, Strand.MINUS)],
)
def test_strand_codes(code, expected):
    fields = VALID_ROW.split("\t")
    fields[3] = str(code)
    record = parse_star_sj(["\t".join(fields)])[0]
    assert record.strand is expected


@pytest.mark.parametrize(
    ("code", "expected"),
    [
        (0, "non-canonical"),
        (1, "GT/AG"),
        (2, "CT/AC"),
        (3, "GC/AG"),
        (4, "CT/GC"),
        (5, "AT/AC"),
        (6, "GT/AT"),
    ],
)
def test_motif_codes(code, expected):
    fields = VALID_ROW.split("\t")
    fields[4] = str(code)
    record = parse_star_sj(["\t".join(fields)])[0]
    assert record.motif == expected


def test_conversion_attaches_sample_and_provenance():
    record = parse_star_sj([VALID_ROW])[0]
    provenance = Provenance(
        source_file="sample.SJ.out.tab",
        tool_name="STAR",
        tool_version="2.7.11b",
        genome_assembly="GRCh38",
        source_sha256="a" * 64,
    )
    observation = record.to_observation("sample_01", provenance)

    assert observation.sample_id == "sample_01"
    assert observation.unique_read_count == 38
    assert observation.multi_mapping_read_count == 2
    assert observation.source_record_id == "line:1"
    assert observation.provenance == provenance


def test_blank_lines_are_ignored_and_source_line_numbers_preserved():
    records = parse_star_sj(["", VALID_ROW, "\n"])
    assert len(records) == 1
    assert records[0].line_number == 2


@pytest.mark.parametrize(
    "row",
    [
        "chr1\t1\t2",
        "chr1\t1\t2\t0\t0\t0\t1\t0",
        "chr1\t0\t2\t0\t0\t0\t1\t0\t10",
        "chr1\t3\t2\t0\t0\t0\t1\t0\t10",
        "chr1\t1\t2\t3\t0\t0\t1\t0\t10",
        "chr1\t1\t2\t0\t7\t0\t1\t0\t10",
        "chr1\t1\t2\t0\t0\t2\t1\t0\t10",
        "chr1\t1\t2\t0\t0\t0\t-1\t0\t10",
        "chr1\t1\t2\t0\t0\t0\t1\t0\t-10",
    ],
)
def test_invalid_rows_are_rejected(row):
    with pytest.raises(ValueError):
        parse_star_sj([row])


def test_non_integer_field_is_rejected():
    row = "chr1\tstart\t2\t0\t0\t0\t1\t0\t10"
    with pytest.raises(ValueError, match="intron_start"):
        parse_star_sj([row])
