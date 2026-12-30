# Capabilities and Workflow Stage IDs

## Current command-line capabilities

The installed command-line interface currently provides:

| Command | Status | Purpose |
|---|---|---|
| `import-star-sj` | Implemented | Import STAR splice-junction tables |
| `workflow-propose` | Implemented | Assess declared workflow requirements and print a proposal |

The STAR importer accepts `STAR_SJ_OUT_TAB` and
`STAR_SJ_OUT_TAB_GZ` inputs. It produces normalized junction records
and provenance metadata.

The workflow planner is non-executing. A stage appearing in a proposal
or registry does not mean its analysis implementation is available.

## Registered workflow stages

Use exact registered stage IDs, not display names.

| Stage ID | Registry status |
|---|---|
| `fastq_quality_control` | PLANNED |
| `external_alignment` | PLANNED |
| `bam_cram_import` | PLANNED |
| `annotation_import` | PLANNED |
| `transcript_quantification_import` | PLANNED |
| `star_junction_import` | IMPLEMENTED |
| `evidence_import` | PARTIAL |
| `input_validation` | PLANNED |
| `reference_validation` | PLANNED |
| `quality_control` | PLANNED |
| `bam_junction_extraction` | PLANNED |
| `junction_analysis` | PLANNED |
| `transcript_structure_analysis` | PLANNED |
| `transcript_abundance_analysis` | PLANNED |
| `alternative_splicing` | PLANNED |
| `isoform_characterization` | PLANNED |
| `regulatory_analysis` | PLANNED |
| `protein_consequence` | PLANNED |
| `reporting` | PLANNED |

`evidence_import` is partial: its currently supported input formats are
limited to STAR junction-table formats. Other evidence formats are
not implemented.

## Registered formats versus implemented adapters

The registry describes current and intended workflow inputs. It may
include formats such as FASTQ, BAM, CRAM, GTF, GFF3, Salmon, or Kallisto
even when the corresponding import or analysis capability is planned
rather than implemented.

Do not interpret a registered or planned format as proof that the
installed software can process it.

## Implementation, planning, and execution are distinct

These terms describe different things:

- **Registered:** a stage or format is represented in the workflow registry.
- **Implemented:** corresponding software functionality is available.
- **Partial:** only a documented subset of the intended functionality
  is implemented.
- **Planned:** the capability is an architectural or development objective.
- **Proposed:** the planner has assessed a requested stage.
- **Executed:** an analysis has actually run.

The current workflow proposal command does not execute stages. The
dedicated STAR import command is independently usable; this does not
mean that the workflow planner executes the STAR stage.

## Inspecting the installed registry

The public Python API provides `list_stage_definitions()` and
`get_stage_definition(stage_id)` through the workflow package.

Registry contents can change between software versions. When in doubt,
inspect the installed version rather than relying on a stage list from
older documentation.
