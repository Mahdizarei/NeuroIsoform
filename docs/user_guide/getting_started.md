# Getting Started

## What NeuroIsoform currently does

NeuroIsoform is an organism-independent research software project under
development. Its current usable data-import capability is the import of
STAR splice-junction tables. A separate command assesses declared workflow
requirements and produces a non-executing proposal.

The broader transcript, isoform, regulatory, and functional-analysis
capabilities are development objectives. They should not be mistaken for
implemented functionality.

## Requirements and installation

Use Python 3.12 or newer.

From the repository root:

```bash
python -m pip install -e .
```

For development and testing:

```bash
python -m pip install -e ".[dev]"
```

Check the available commands:

```bash
neuroisoform --help
```

The current command-line interface includes:

- `import-star-sj`
- `workflow-propose`

## Try the synthetic example

The repository includes a small synthetic STAR junction file:

```text
examples/data/synthetic.SJ.out.tab
```

It is an illustrative fixture, not real sequencing data or biological
evidence. To import it:

```bash
mkdir -p results

neuroisoform import-star-sj \
    examples/data/synthetic.SJ.out.tab \
    --sample-id TOY_SAMPLE \
    --genome-assembly TOY_ASSEMBLY \
    --output results/toy_junctions.tsv
```

The importer creates a normalized TSV and a companion provenance JSON
file. Existing output files are not overwritten.

`TOY_ASSEMBLY` is a placeholder in this example. Replace it with the
correct assembly label when importing real data.

See [Toy data walkthrough](toy_data_walkthrough.md) for expected output
and coordinate interpretation.

## Using your own research data

You do not have to use the synthetic example. The implemented STAR
junction importer accepts your own STAR `SJ.out.tab` files in plain-text
or gzip-compressed form.

For example:

```bash
neuroisoform import-star-sj \
    /path/to/sample.SJ.out.tab \
    --sample-id SAMPLE_01 \
    --genome-assembly GRCh38 \
    --star-version 2.7.11b \
    --output results/sample_01_junctions.tsv
```

Use the actual sample identifier, genome assembly, and STAR version
for your experiment. Do not copy the example metadata unless it is
correct for your data.

The importer records the source-file checksum and supplied provenance
metadata. It normalizes junction coordinates and read-support fields.
It does not modify the original input file.

Multiple STAR junction files can be imported independently, using
distinct sample identifiers and output paths.

**Current limitation:** importing junction tables is not the same as
quantifying transcript isoforms. The importer does not calculate PSI,
perform differential-splicing analysis, establish complete transcript
structures, or experimentally validate candidate events.

FASTQ, BAM/CRAM, GTF/GFF3, and transcript-quantification inputs are not
currently available through implemented import adapters. Their presence
in the broader architecture or workflow registry does not mean they
can already be processed.

See [STAR junction import](star_junction_import.md) for format,
metadata, output, and scientific details.

## Generate a workflow proposal

The planner assesses declared capabilities and input formats. It does
not inspect your biological files or execute analysis stages.

Create a JSON configuration such as:

```json
{
  "schema_version": "1.0",
  "selected_stages": ["star_junction_import"],
  "available_capabilities": [
    "star_sj_file",
    "sample_metadata",
    "genome_assembly"
  ],
  "input_formats": ["STAR_SJ_OUT_TAB"]
}
```

Then run:

```bash
neuroisoform workflow-propose --config workflow.json
```

A `ready` result means that the declared planning requirements are
satisfied. It does not validate the actual input files or authorize
execution.

See [Workflow proposal guide](workflow_proposal.md).

## Where to go next

- [Capabilities and stage IDs](capabilities_and_stage_ids.md)
- [Toy data walkthrough](toy_data_walkthrough.md)
- [STAR junction import guide](star_junction_import.md)
- [Workflow proposal guide](workflow_proposal.md)
- [Troubleshooting](troubleshooting.md)
