"""Convenient file-level ingestion for STAR SJ.out.tab files."""

from __future__ import annotations

import gzip
import hashlib
from dataclasses import dataclass
from pathlib import Path

from neuroisoform.evidence.models import JunctionObservation, Provenance
from neuroisoform.io.star_sj import StarSJRecord, parse_star_sj


@dataclass(frozen=True, slots=True)
class StarSJImport:
    """Parsed STAR records, normalized observations, and source provenance."""

    sample_id: str
    records: tuple[StarSJRecord, ...]
    observations: tuple[JunctionObservation, ...]
    provenance: Provenance


def _sha256_file(path: Path) -> str:
    """Calculate SHA-256 from the original file bytes."""
    digest = hashlib.sha256()

    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)

    return digest.hexdigest()


def load_star_sj(
    path: str | Path,
    *,
    sample_id: str,
    genome_assembly: str,
    tool_version: str = "not_recorded",
    annotation_release: str | None = None,
) -> StarSJImport:
    """Load an uncompressed or gzip-compressed STAR SJ.out.tab file.

    Compression is detected from the file contents, not its filename.

    The SHA-256 checksum is calculated over the original file bytes.
    STAR version defaults to "not_recorded" because it cannot be
    reliably recovered from an SJ.out.tab file.
    """
    source_path = Path(path).expanduser()

    if not source_path.exists():
        raise FileNotFoundError(source_path)

    if not source_path.is_file():
        raise IsADirectoryError(source_path)

    if not sample_id.strip():
        raise ValueError("sample_id must not be empty")

    if not genome_assembly.strip():
        raise ValueError("genome_assembly must not be empty")

    checksum = _sha256_file(source_path)

    with source_path.open("rb") as handle:
        is_gzip = handle.read(2) == b"\x1f\x8b"

    opener = gzip.open if is_gzip else open

    try:
        with opener(
            source_path,
            "rt",
            encoding="utf-8",
            newline="",
        ) as handle:
            records = parse_star_sj(handle)
    except UnicodeDecodeError as exc:
        raise ValueError(f"STAR junction file is not valid UTF-8: {source_path.name}") from exc

    provenance = Provenance(
        source_file=source_path.name,
        tool_name="STAR",
        tool_version=tool_version,
        genome_assembly=genome_assembly,
        source_sha256=checksum,
        annotation_release=annotation_release,
    )

    observations = tuple(record.to_observation(sample_id, provenance) for record in records)

    return StarSJImport(
        sample_id=sample_id,
        records=records,
        observations=observations,
        provenance=provenance,
    )
