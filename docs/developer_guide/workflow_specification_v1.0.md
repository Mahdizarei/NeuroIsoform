# NeuroIsoform Workflow Specification

**Version:** 1.0.0  
**Status:** Initial design specification  
**Scope:** Organism-independent transcript and isoform analysis

## 1. Purpose

NeuroIsoform is a reusable research toolbox for analyzing transcript structures, alternative splicing, and isoform-associated evidence across organisms and experimental systems.

This document defines the intended analysis workflow and requirements that guide implementation. It is the central design reference for workflow development. Described capabilities are not necessarily implemented.

## 2. Design principles

1. Support different organisms without species-specific assumptions in core data models.
2. Accept raw sequencing data and precomputed evidence.
3. Integrate external bioinformatics tools through modular adapters.
4. Preserve original inputs and never modify source data in place.
5. Record provenance, software versions, reference information, parameters, and checksums.
6. Make analysis prerequisites and unavailable analyses explicit.
7. Distinguish observations, computational predictions, hypotheses, and experimentally validated findings.
8. Provide usable defaults while allowing researchers to control workflow stages and parameters.
9. Produce reproducible intermediate results and reports.
10. Do not treat evidence from one dataset as independent validation.

## 3. Supported input pathways

### 3.1 Raw sequencing pathway

The intended raw-data pathway begins with sequencing reads.

Potential inputs include:

- FASTQ and compressed FASTQ files;
- single-end and paired-end reads;
- sample and experimental metadata;
- reference genome sequences;
- genome annotations.

Alignment will be performed through configurable external-tool adapters. The toolbox should guide users through dependencies, reference preparation, configuration, and resource requirements.

Raw-read processing remains optional. Users should not need to rerun alignment when compatible evidence already exists.

### 3.2 Precomputed evidence pathway

The toolbox should support importing compatible existing results, including:

- BAM and CRAM alignment files;
- STAR junction output;
- transcript abundance estimates;
- transcript-level quantification;
- GTF and GFF3 annotations;
- reference genome files and associated metadata.

Each importer must validate its input format and document which downstream analyses the imported evidence can support.

### 3.3 Input compatibility

Not every input supports every analysis.

- Junction counts alone do not establish PSI.
- Junction observations alone do not establish complete transcripts.
- Transcript quantification requires suitable transcript definitions and a compatible method.
- Protein consequence analysis requires sufficiently resolved transcript structures and sequence information.

The workflow must report missing prerequisites rather than silently producing unsupported results.

## 4. Organism and reference management

The toolbox must not hardcode an organism, genome assembly, chromosome naming convention, or annotation provider.

Reference metadata should include, where available:

- organism and taxonomic identifier;
- genome assembly and accession;
- reference sequence source;
- annotation provider and release;
- sequence identifier conventions;
- reference and annotation checksums.

The software must preserve source sequence identifiers and gene, transcript, and exon identifiers.

Coordinates must be normalized at import boundaries to the internal 0-based, half-open interval convention. GTF and GFF3 coordinates, for example, are 1-based and inclusive.

Annotation relationships must be validated without assuming that identifier conventions are identical across organisms.


## 5. Intended analysis workflow

The following diagram describes the planned architecture, not a claim that every stage is implemented.

```mermaid
flowchart TD
    A[Study and sample metadata] --> B[Input selection]
    B --> C{Input pathway}
    C --> D[Raw FASTQ reads]
    C --> E[Precomputed evidence]
    D --> F[Reference genome and annotation]
    D --> G[Input validation and QC]
    F --> H[Optional alignment adapters]
    G --> H
    E --> I[Evidence import and normalization]
    H --> I
    I --> J[Splice junction evidence]
    I --> K[Transcript structure and quantification]
    J --> L[Alternative splicing analysis]
    K --> L
    L --> M[Isoform characterization]
    M --> N[Regulatory evidence integration]
    M --> O[Protein consequence analysis]
    J --> P[Evidence integration and uncertainty]
    K --> P
    L --> P
    N --> P
    O --> P
    P --> Q[Reports and reproducibility records]
```

## 6. Capability classification

Capabilities are classified into three categories:

- **Required:** Core functionality necessary for a dependable general-purpose toolbox.
- **Optional:** Supported functionality requiring additional software, data, or configuration.
- **Future:** Planned functionality that has not yet been implemented or validated.

The current implementation includes evidence models, STAR junction import, provenance recording, and a command-line import workflow. Broader analysis stages remain design targets until implemented and tested.

## 7. Software architecture

| Component | Responsibility |
|---|---|
| io | Input parsing and format validation |
| reference | Reference and annotation management |
| metadata | Study and sample metadata |
| qc | Input and sample quality assessment |
| alignment | Optional external alignment adapters |
| evidence | Evidence models, provenance, and integration |
| splice | Junction and alternative splicing analysis |
| isoform | Transcript structure and isoform analysis |
| regulatory | Regulatory evidence and association analysis |
| protein | Sequence and protein-level interpretation |
| reporting | Reproducible summaries and reports |
| workflow | Stage orchestration and dependency management |
| cli | Command-line interface |

Modules should be introduced when their interfaces, data models, and test strategies are defined. Empty placeholder modules should not be created solely to fill the architecture.

## 8. Workflow control and execution

Researchers should be able to inspect and control workflow stages.

The workflow engine should:
- validate prerequisites before execution;
- expose configurable parameters;
- support execution of compatible individual stages;
- record completed, skipped, and failed stages;
- avoid unnecessarily repeating valid completed work;
- preserve intermediate outputs;
- provide clear error messages and recovery guidance.

A stage must not run when its required evidence is unavailable or incompatible.

## 9. Data integrity and provenance

Original inputs must remain unchanged.

Derived outputs should be stored separately from raw inputs. File manifests should record paths, sizes, and SHA-256 checksums.

Processing records should include, where applicable:
- input and output identifiers;
- software and dependency versions;
- reference assembly and annotation release;
- command parameters and configuration;
- timestamps;
- warnings and processing status.

Output creation should avoid accidental overwriting.

## 10. Validation and testing requirements

Each implemented component must have tests appropriate to its responsibility.

Testing should include:
- unit tests for data models and parsers;
- integration tests for complete supported workflows;
- malformed and incomplete input cases;
- coordinate conversion and boundary cases;
- compressed and uncompressed inputs;
- provenance and checksum verification;
- tests using synthetic fixtures;
- compatibility tests across supported input formats.

Real-data compatibility demonstrates that a workflow can process that dataset. It does not independently establish biological validity or generalizability.

## 11. Documentation and scientific manuscript

The software documentation will describe installation, input requirements, supported workflows, configuration, outputs, limitations, and troubleshooting.

Mermaid diagrams will document workflow stages, data flow, and evidence dependencies.

A separate scientific manuscript will be maintained in LaTeX. It will describe implemented methods and demonstrated capabilities, not planned features as though they were already available.

## 12. Change management

This specification is version 1.0.0.

Changes to workflow stages, input contracts, evidence models, or interpretation rules should be documented and reviewed before implementation.

The specification and implementation must remain consistent. Any divergence must be documented explicitly.
