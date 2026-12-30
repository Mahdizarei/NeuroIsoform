# STAR Splice-Junction Import

## Overview

NeuroIsoform imports STAR SJ.out.tab files and preserves junction-level
read evidence and source provenance.

Supported features:
- Plain-text and gzip-compressed input.
- Validation of nine-column STAR records.
- Conversion to 0-based, half-open coordinates.
- Unique and multi-mapping read counts.
- SHA-256 source checksums.
- JSON provenance output.
- Protection against overwriting existing output files.

This importer does not calculate PSI, quantify complete transcript
isoforms, or establish biological function.

## Installation

Use Python 3.12 or newer.

Install from the repository root:

    python -m pip install -e .

For development:

    python -m pip install -e ".[dev]"


## Command-line usage

Basic import:

    neuroisoform import-star-sj sample.SJ.out.tab \
        --sample-id SAMPLE_01 \
        --genome-assembly GRCh38 \
        --output results/sample_junctions.tsv

For a compressed file, use its `.gz` path. Compression is detected
from the file contents.

Optional arguments:

- `--star-version`: STAR version; defaults to `not_recorded`.
- `--annotation-release`: optional annotation release.

The importer writes two files:

1. The requested junction TSV.
2. A companion JSON file named
   `sample_junctions.provenance.json`.

## Output columns

The junction TSV contains:

- `junction_id`
- `sample_id`
- `seqid`
- `start0`
- `end0`
- `strand`
- `unique_read_count`
- `multi_mapping_read_count`
- `source_record_id`

## Coordinate convention

STAR reports intron coordinates as 1-based inclusive intervals.
NeuroIsoform converts them to 0-based, half-open intervals.

For example, STAR coordinates 101–200 become `[100, 200)`.
The interval length remains 100 bases.

## Provenance

The JSON record includes the sample identifier, record counts,
source filename, source SHA-256 checksum, STAR version,
genome assembly, and optional annotation release.

The checksum represents the original input bytes. For gzip input,
it therefore represents the compressed file.

If the STAR version is not supplied, it is recorded as
`not_recorded`.


## Scientific interpretation and limitations

A STAR junction record provides read support for a splice junction
under the alignment and filtering settings used to generate the file.

It does not, by itself, establish:

- Relative exon or transcript usage (PSI).
- Complete transcript structure or exon connectivity.
- Complete transcript abundance.
- Direct regulation by a particular RNA-binding protein.
- Changes in protein abundance or function.
- Experimental validation of a biological mechanism.

Read counts must be interpreted in the context of sequencing depth,
library preparation, alignment settings, sample quality, and study
design.

Technical replicates, biological replicates, clones, and independent
donors must not be treated as equivalent.

Additional evidence and downstream analyses are required before
making stronger transcript-level or functional claims.

## Output safety

The CLI uses exclusive file creation. Existing TSV or provenance
files are not overwritten. Choose a new output filename or archive
existing results before rerunning an import.

## Example data

The files in `examples/data/` are synthetic test fixtures, not
biological observations. They are intended for software testing
and command-line demonstrations only.
