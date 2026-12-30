"""Validated models for RNA-processing evidence."""

from __future__ import annotations

import re
from dataclasses import dataclass
from enum import StrEnum


class Strand(StrEnum):
    PLUS = "+"
    MINUS = "-"
    UNSTRANDED = "."


@dataclass(frozen=True, slots=True)
class SampleMetadata:
    """Identity and experimental context for one sample."""

    sample_id: str
    biological_replicate_id: str | None = None
    donor_id: str | None = None
    clone_id: str | None = None
    condition: str | None = None
    timepoint: str | None = None

    def __post_init__(self):
        if not self.sample_id.strip():
            raise ValueError("sample_id must not be empty")
        for value in (
            self.biological_replicate_id,
            self.donor_id,
            self.clone_id,
            self.condition,
            self.timepoint,
        ):
            if value is not None and not value.strip():
                raise ValueError("Optional metadata must be None or non-empty")


@dataclass(frozen=True, slots=True)
class GenomicInterval:
    """0-based, half-open genomic interval [start0, end0)."""

    seqid: str
    start0: int
    end0: int
    strand: Strand = Strand.UNSTRANDED

    def __post_init__(self):
        if not self.seqid.strip():
            raise ValueError("seqid must not be empty")
        if type(self.start0) is not int or type(self.end0) is not int:
            raise TypeError("Coordinates must be integers")
        if self.start0 < 0:
            raise ValueError("start0 must be non-negative")
        if self.end0 <= self.start0:
            raise ValueError("end0 must be greater than start0")
        if not isinstance(self.strand, Strand):
            raise TypeError("strand must be a Strand value")

    @property
    def length(self) -> int:
        return self.end0 - self.start0


@dataclass(frozen=True, slots=True)
class JunctionObservation:
    """Read-supported intron observation, not a PSI estimate."""

    junction_id: str
    sample_id: str
    intron_interval: GenomicInterval
    unique_read_count: int
    multi_mapping_read_count: int = 0
    source_record_id: str | None = None
    provenance: Provenance | None = None

    def __post_init__(self):
        if not self.junction_id.strip() or not self.sample_id.strip():
            raise ValueError("Junction and sample IDs must not be empty")
        if not isinstance(self.intron_interval, GenomicInterval):
            raise TypeError("intron_interval must be a GenomicInterval")
        for name, value in (
            ("unique_read_count", self.unique_read_count),
            ("multi_mapping_read_count", self.multi_mapping_read_count),
        ):
            if type(value) is not int:
                raise TypeError(f"{name} must be an integer")
            if value < 0:
                raise ValueError(f"{name} must be non-negative")
        if self.source_record_id is not None and not self.source_record_id.strip():
            raise ValueError("source_record_id must be None or non-empty")
        if self.provenance is not None and not isinstance(self.provenance, Provenance):
            raise TypeError("provenance must be a Provenance value or None")


@dataclass(frozen=True, slots=True)
class Provenance:
    """Minimal provenance for an imported or derived evidence record."""

    source_file: str
    tool_name: str
    tool_version: str
    genome_assembly: str
    source_sha256: str | None = None
    annotation_release: str | None = None

    def __post_init__(self):
        required = (
            self.source_file,
            self.tool_name,
            self.tool_version,
            self.genome_assembly,
        )
        if any(not value.strip() for value in required):
            raise ValueError("Required provenance fields cannot be empty")
        if self.source_sha256 is not None:
            if re.fullmatch(r"[0-9a-fA-F]{64}", self.source_sha256) is None:
                raise ValueError("source_sha256 must be a 64-character hexadecimal SHA-256")
