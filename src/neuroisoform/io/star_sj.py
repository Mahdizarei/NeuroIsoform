"""Parser for STAR SJ.out.tab splice-junction files."""

from collections.abc import Iterable
from dataclasses import dataclass

from neuroisoform.evidence.models import (
    GenomicInterval,
    JunctionObservation,
    Provenance,
    Strand,
)

_STRAND_CODES = {
    0: Strand.UNSTRANDED,
    1: Strand.PLUS,
    2: Strand.MINUS,
}

_MOTIF_CODES = {
    0: "non-canonical",
    1: "GT/AG",
    2: "CT/AC",
    3: "GC/AG",
    4: "CT/GC",
    5: "AT/AC",
    6: "GT/AT",
}


@dataclass(frozen=True, slots=True)
class StarSJRecord:
    """One validated STAR junction record, preserving all nine source fields."""

    seqid: str
    intron_start_1based: int
    intron_end_1based: int
    strand_code: int
    motif_code: int
    annotated: bool
    unique_read_count: int
    multi_mapping_read_count: int
    max_spliced_alignment_overhang: int
    line_number: int
    raw_fields: tuple[str, ...]

    @property
    def strand(self) -> Strand:
        return _STRAND_CODES[self.strand_code]

    @property
    def motif(self) -> str:
        return _MOTIF_CODES[self.motif_code]

    @property
    def intron_interval(self) -> GenomicInterval:
        """Convert STAR 1-based inclusive coordinates to 0-based half-open."""
        return GenomicInterval(
            seqid=self.seqid,
            start0=self.intron_start_1based - 1,
            end0=self.intron_end_1based,
            strand=self.strand,
        )

    @property
    def junction_id(self) -> str:
        interval = self.intron_interval
        return f"{interval.seqid}:{interval.start0}-{interval.end0}:{interval.strand.value}"

    @property
    def source_record_id(self) -> str:
        return f"line:{self.line_number}"

    def to_observation(
        self,
        sample_id: str,
        provenance: Provenance | None = None,
    ) -> JunctionObservation:
        """Convert the STAR record to normalized junction evidence."""
        return JunctionObservation(
            junction_id=self.junction_id,
            sample_id=sample_id,
            intron_interval=self.intron_interval,
            unique_read_count=self.unique_read_count,
            multi_mapping_read_count=self.multi_mapping_read_count,
            source_record_id=self.source_record_id,
            provenance=provenance,
        )


def _parse_integer(value: str, field_name: str, line_number: int) -> int:
    if not value or not value.isascii() or not value.isdigit():
        raise ValueError(f"Line {line_number}: {field_name} must be a non-negative integer")
    return int(value)


def parse_star_sj(lines: Iterable[str]) -> tuple[StarSJRecord, ...]:
    """Parse STAR SJ.out.tab rows into immutable, validated records.

    Blank lines are ignored. Each nonblank line must contain exactly nine
    tab-separated fields. STAR SJ.out.tab has no header row.
    """
    records = []

    for line_number, raw_line in enumerate(lines, start=1):
        line = raw_line.rstrip("\r\n")
        if not line:
            continue

        fields = tuple(line.split("\t"))
        if len(fields) != 9:
            raise ValueError(
                f"Line {line_number}: expected 9 tab-separated fields; found {len(fields)}"
            )

        if not fields[0].strip():
            raise ValueError(f"Line {line_number}: chromosome must not be empty")

        names = (
            "intron_start",
            "intron_end",
            "strand",
            "motif",
            "annotated",
            "unique_read_count",
            "multi_mapping_read_count",
            "max_spliced_alignment_overhang",
        )
        values = {
            name: _parse_integer(value, name, line_number)
            for name, value in zip(names, fields[1:], strict=True)
        }

        start = values["intron_start"]
        end = values["intron_end"]
        strand_code = values["strand"]
        motif_code = values["motif"]
        annotated_code = values["annotated"]

        if start < 1 or end < start:
            raise ValueError(f"Line {line_number}: invalid 1-based inclusive intron coordinates")
        if strand_code not in _STRAND_CODES:
            raise ValueError(f"Line {line_number}: invalid STAR strand code")
        if motif_code not in _MOTIF_CODES:
            raise ValueError(f"Line {line_number}: invalid STAR motif code")
        if annotated_code not in (0, 1):
            raise ValueError(f"Line {line_number}: annotated must be 0 or 1")

        records.append(
            StarSJRecord(
                seqid=fields[0],
                intron_start_1based=start,
                intron_end_1based=end,
                strand_code=strand_code,
                motif_code=motif_code,
                annotated=bool(annotated_code),
                unique_read_count=values["unique_read_count"],
                multi_mapping_read_count=values["multi_mapping_read_count"],
                max_spliced_alignment_overhang=values["max_spliced_alignment_overhang"],
                line_number=line_number,
                raw_fields=fields,
            )
        )

    return tuple(records)
