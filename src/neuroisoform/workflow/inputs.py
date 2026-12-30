"""Models describing researcher-supplied workflow inputs."""

from dataclasses import dataclass
from enum import StrEnum
from pathlib import Path


class InputFormat(StrEnum):
    FASTQ = "FASTQ"
    FASTQ_GZ = "FASTQ_GZ"
    BAM = "BAM"
    CRAM = "CRAM"
    STAR_SJ_OUT_TAB = "STAR_SJ_OUT_TAB"
    STAR_SJ_OUT_TAB_GZ = "STAR_SJ_OUT_TAB_GZ"
    GTF = "GTF"
    GFF3 = "GFF3"
    FASTA = "FASTA"
    SALMON_QUANT = "SALMON_QUANT"
    KALLISTO_QUANT = "KALLISTO_QUANT"


class InputValidationStatus(StrEnum):
    UNASSESSED = "unassessed"
    VALID = "valid"
    INVALID = "invalid"


@dataclass(frozen=True, slots=True)
class InputFile:
    """A researcher-supplied file and its declared properties."""

    path: Path
    format: InputFormat
    sample_id: str | None = None
    validation_status: InputValidationStatus = InputValidationStatus.UNASSESSED

    def __post_init__(self) -> None:
        if not str(self.path).strip():
            raise ValueError("Input path must not be empty")
        if self.sample_id is not None and not self.sample_id.strip():
            raise ValueError("Sample ID must not be empty")


@dataclass(frozen=True, slots=True)
class InputInventory:
    """Researcher-supplied files and shared reference metadata."""

    files: tuple[InputFile, ...]
    organism: str | None = None
    genome_assembly: str | None = None
    annotation_release: str | None = None

    def __post_init__(self) -> None:
        for name in ("organism", "genome_assembly", "annotation_release"):
            value = getattr(self, name)
            if value is not None and not value.strip():
                raise ValueError(f"{name} must not be empty")
