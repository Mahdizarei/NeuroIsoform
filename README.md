# NeuroIsoform

**An evidence-integrated computational framework for transcript isoform
discovery, regulatory analysis, and functional consequence prioritization.**

NeuroIsoform is an open-source research software project under development.
Its long-term objective is to connect transcript-level variation with
regulatory evidence and potential molecular and protein-level consequences.

## Scientific motivation

Gene-level expression measurements do not fully describe the molecular
outputs of a cell. Alternative splicing and other RNA-processing events
can generate transcript isoforms with different sequences, structures,
and potential functions.

However, evidence for an isoform's existence, its relative abundance,
its regulatory mechanism, and its functional consequences are distinct.
They should not be treated as interchangeable.

NeuroIsoform aims to make these distinctions explicit and reproducible.

## Planned capabilities

The project is being developed in stages:

1. **Input and quality control** — inspect sequencing inputs, annotations,
   and sample metadata.
2. **Splicing analysis** — characterize splice junctions and alternative
   splicing events.
3. **Transcript and isoform analysis** — quantify and compare transcript
   structures and isoform usage where the data support it.
4. **Regulatory analysis** — investigate associations with RNA-binding
   proteins and regulatory programs.
5. **Functional interpretation** — evaluate sequence and protein-domain
   consequences of transcript changes.
6. **Evidence integration** — combine observations and predictions while
   retaining provenance, uncertainty, and evidence type.
7. **Reporting and benchmarking** — generate reproducible outputs and
   assess methods against appropriate datasets.

These are development objectives, not claims that all capabilities
are already implemented.

## Initial biological application

Human induced pluripotent stem cell-derived midbrain dopaminergic neuron
differentiation will serve as an initial application.

The framework is intended to support broader use across biological
systems. Results from an initial application will not, by themselves,
establish generalizability.

## Scientific principles

- Distinguish observed evidence from computational predictions.
- Do not equate splice-junction support with transcript abundance or PSI.
- Do not treat candidate events as experimentally validated findings.
- Preserve sample, replicate, clone, and donor information.
- Record reference genome and transcript annotation versions.
- Track software versions, parameters, and input provenance.
- Report limitations and uncertainty alongside results.

## Installation

Use Python 3.12 or newer. From the repository root, install NeuroIsoform:

    python -m pip install -e .

For development and testing:

    python -m pip install -e ".[dev]"

## Quick start: STAR junction import

    neuroisoform import-star-sj sample.SJ.out.tab \
        --sample-id SAMPLE_01 \
        --genome-assembly GRCh38 \
        --star-version 2.7.11b \
        --output results/sample_junctions.tsv

The importer accepts plain-text and gzip-compressed STAR junction files.
It creates a normalized junction TSV and a companion provenance JSON
file. Existing output files are never overwritten.

This initial importer records junction-level read evidence. It does
not calculate PSI or establish complete transcript isoforms.

See the
[STAR junction import guide](docs/user_guide/star_junction_import.md)
for input requirements, output definitions, and scientific limitations.

For researcher-controlled workflow assessment and proposal generation, see the
[workflow proposal guide](docs/user_guide/workflow_proposal.md).

For software architecture and development conventions, see the
[developer guide](docs/developer_guide/architecture.md).

## Current implementation status

The currently usable command-line capabilities are STAR junction-table
import and non-executing workflow proposal generation. The workflow
registry also describes partial and planned stages; registration does
not mean that a capability is implemented or executable.

Researchers can import their own plain-text or gzip-compressed STAR
`SJ.out.tab` files. Synthetic examples are optional and are provided
only for demonstration and testing. The importer records junction-level
evidence; it does not calculate PSI or establish complete transcript
isoforms.

Start with the [getting started guide](docs/user_guide/getting_started.md).
Additional guides:

- [Capabilities and stage IDs](docs/user_guide/capabilities_and_stage_ids.md)
- [Toy data walkthrough](docs/user_guide/toy_data_walkthrough.md)
- [Troubleshooting](docs/user_guide/troubleshooting.md)

## Repository organization

- `src/neuroisoform/` — Python package source.
- `tests/` — automated tests.
- `docs/` — scientific and technical documentation.
- `workflows/` — reproducible workflow definitions.
- `benchmarks/` — benchmark specifications and reports.
- `tutorials/` — educational examples.
- `examples/` — small illustrative inputs and outputs.

Large sequencing datasets, reference genomes, model weights, and
generated intermediate files are intentionally kept outside this
repository.

## Project status

Early development. Interfaces, methods, and scientific scope may change.

## License

NeuroIsoform is licensed under the Apache License, Version 2.0.
You may obtain a copy of the license in the [LICENSE](LICENSE) file
or at https://www.apache.org/licenses/LICENSE-2.0.

Copyright 2026 Mahdi Zarei.
