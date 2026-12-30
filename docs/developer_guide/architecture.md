# Developer Architecture

## Design principles

NeuroIsoform will use a modular Python package with explicit boundaries
between data ingestion, analysis, interpretation, and reporting.

The initial implementation will favor small, testable components over
a large monolithic workflow.

## Planned module responsibilities

| Module | Responsibility |
|---|---|
| `io` | Input parsing and format validation |
| `qc` | Input and sample quality assessment |
| `splice` | Splice-junction and event analysis |
| `isoform` | Transcript structure and isoform analysis |
| `regulatory` | Regulatory evidence and association analysis |
| `protein` | Sequence and protein-level interpretation |
| `ml` | Machine-learning utilities |
| `evidence` | Evidence provenance and integration |
| `reporting` | Reproducible summaries and reports |
| `cli` | Command-line interface |

These are planned responsibilities, not implemented interfaces.

## Evidence and provenance

Analysis outputs should retain, where applicable:

- input identifiers and checksums;
- sample and replicate metadata;
- genome assembly and annotation release;
- software and dependency versions;
- command parameters and configuration;
- evidence category and uncertainty;
- source references and processing history.

## Development policy

New modules should be introduced when a defined use case, data model,
and test strategy exist. Avoid creating empty placeholder modules solely
to fill the planned architecture.

## Analysis workflow and organism compatibility

NeuroIsoform is designed for transcript isoform analysis across organisms. It must not assume a particular species, genome assembly, chromosome naming convention, or annotation provider. Researchers provide compatible sequencing evidence and reference annotations. Organism, genome assembly, annotation source, and release are recorded as metadata.

### General analysis workflow







This diagram describes the intended architecture, not a claim that every component is implemented.

### Cross-organism compatibility principles

- Preserve source chromosome and sequence identifiers.
- Record organism, genome assembly, annotation provider, and release.
- Convert coordinates to the internal 0-based, half-open convention at import boundaries.
- Preserve source gene, transcript, and exon identifiers.
- Validate gene, transcript, and exon relationships.
- Do not assume annotation conventions are identical across organisms.
- Separate organism-specific biological interpretation from organism-independent data ingestion and evidence models.

A junction observation compatible with a reference annotation does not, by itself, establish a complete expressed transcript isoform.

