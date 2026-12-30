# NeuroIsoform Architecture Specification (NAS)
## Version 4.2 — Reconstructed Consolidated Baseline

**Document status:** Governing architecture baseline accepted in project discussion; reconstructed consolidation  
**Version:** 4.2  
**Date:** 2026-12-22  
**Project:** NeuroIsoform  
**Repository target:** `docs/architecture/NEUROISOFORM_ARCHITECTURE_SPECIFICATION.md`

> **Document provenance.** This document is a reconstructed consolidation of the architecture decisions, approved contracts, and source-code audit findings retained from the NeuroIsoform design process. It is not represented as a verbatim recovery of an earlier conversational draft. Where detailed technical contracts remain open, this specification records the governing principles and identifies the work required to complete them.

---

## 1. Purpose, authority, and governance

### 1.1 Purpose

NeuroIsoform is a scientific bioinformatics toolbox for investigating transcript structures, isoform diversity, and alternative splicing across organisms. This specification defines the software architecture that supports the project aims while preserving scientific transparency, reproducibility, modularity, and researcher control.

The architecture must support both independent analytical capabilities and composed workflows. Workflow orchestration is an enabling facility, not the product's sole purpose. Researchers must be able to select and run supported analytical capabilities independently when the required evidence, computational resources, and authorization are available.

### 1.2 Governing project aims

The approved project aims are:

> Develop a ready-to-use, organism-independent bioinformatics toolbox that enables researchers to investigate transcript structures, isoform diversity, and alternative splicing across different species.
>
> NeuroIsoform will support both raw sequencing data (FASTQ) and precomputed evidence (BAM/CRAM, STAR junction files, transcript quantification, and GTF/GFF3) integrating appropriate bioinformatics tools through modular and extensible adapters.
>
> The toolbox will assess available data and computational capabilities, evaluate prerequisites for selected analyses, propose transparent and flexible workflows, identify missing requirements and potential limitations, and require explicit researcher approval before executing analyses. Researchers will be able to select individual analytical capabilities or combine them according to their research questions and available evidence.
>
> NeuroIsoform will emphasize reproducibility, provenance, evidence-aware interpretation, extensibility, and clear scientific reporting. It will distinguish observed evidence and established findings from computationally inferred results, predictions, and biological hypotheses, while communicating analytical limitations transparently.

No architectural decision or implementation phase may redefine, unnecessarily restrict, or displace these aims. Architectural components exist to support the scientific and functional objectives of NeuroIsoform.

### 1.3 Separation of governing documents

The project uses three distinct levels of documentation:

1. **Project Aims** define what NeuroIsoform should accomplish and why.
2. **Architecture Specification** defines the principal software structures, boundaries, contracts, and governance rules.
3. **Implementation roadmap and technical specifications** define implementation sequence, detailed schemas, algorithms, tests, and acceptance criteria.

A roadmap or implementation limitation must not silently narrow the project aims. A component's current absence or partial implementation does not change the target architecture.

### 1.4 Architectural principles

- Scientific analytical capabilities are central and independently selectable.
- Evidence, analytical feasibility, authorization, execution, and scientific interpretation are distinct concepts.
- Original inputs are immutable; derived outputs are separate.
- Unknown metadata remains unknown and is never silently inferred to satisfy a requirement.
- All material decisions and derived outputs must retain provenance.
- No destructive overwrite or automatic rerun is permitted.
- Planning and assessment are non-executing.
- Execution requires explicit, scope-bound researcher authorization.
- Registries, adapters, methods, and tools are modular and independently extensible.
- Implementation status, workflow integration, technical test status, and scientific validation status are independent dimensions.
- Scientific claims must be no stronger than the evidence supporting them.

---

## 2. Scope and high-level architecture

### 2.1 Supported input landscape

NeuroIsoform is intended to support:

- Raw sequencing reads, including FASTQ.
- Alignments, including BAM and CRAM.
- Splice-junction evidence, including STAR junction output.
- Transcript and gene quantification.
- Transcript annotations and structures in GTF/GFF3 and related formats.
- Reference genome and annotation resources.
- Derived evidence and results produced by NeuroIsoform or compatible external tools.

Support is introduced through explicit input adapters and capability-specific contracts. A file extension alone does not establish that an input is valid, sufficient, compatible, or scientifically appropriate.

### 2.2 Logical architecture layers

The architecture is organized around the following logical responsibilities:

1. **Domain models:** immutable, validated representations of artifacts, evidence, requirements, capabilities, execution, results, and validation.
2. **Input and artifact services:** source inspection, import, format-specific parsing, artifact registration, integrity checks, and provenance.
3. **Evidence services:** evidence description, requirement evaluation, compatibility assessment, and evidence aggregation.
4. **Analytical capability layer:** scientific objectives, methods, tools, capability assessment, and independent analytical execution.
5. **Workflow layer:** optional composition of capabilities into plans, approval, dependency management, stage execution, and recovery.
6. **Scientific result and reporting layer:** structured findings, epistemic qualification, reporting, and export.
7. **Validation and quality layer:** software, analytical, scientific, reproducibility, performance, and scope validation.
8. **Persistence layer:** logical repositories for versioned definitions, evidence, artifacts, provenance, execution, workflows, results, and validation.

Dependencies should flow through explicit interfaces. Domain models should not perform filesystem operations, invoke external tools, or persist themselves.

### 2.3 Independent use and workflow composition

An analytical capability may be invoked independently without constructing a `WorkflowPlan`. It must still satisfy its evidence, computational, method, authorization, integrity, and provenance contracts.

A workflow may compose multiple capabilities and operations. The workflow engine owns dependency order and stage lifecycle, while the analytical execution service remains responsible for the scientific operation itself.

The workflow system must not become a mandatory wrapper around every analytical function.

---

## 3. Core domain boundaries

The following concepts are deliberately distinct:

| Concept | Responsibility |
|---|---|
| `ArtifactReference` | Identifies a file or other registered artifact and records its metadata and integrity state. |
| `ArtifactManifest` | Immutable snapshot of artifact references and associated verification records. |
| `ProvenanceRecord` | Records how outputs were derived from inputs, software, parameters, and execution context. |
| `EvidenceSummary` | Describes what evidence is available, its scope, metadata, completeness, and limitations. |
| `EvidenceRequirement` | Defines an evidence obligation and its typed constraints. |
| `EvidenceAssessment` | Evaluates whether supplied evidence satisfies a set of evidence obligations. |
| `AnalyticalCapability` | Defines a scientific objective or analytical operation. |
| `AnalyticalMethod` | Defines an approach for carrying out a capability. |
| `ToolDefinition` | Describes a software tool and its supported implementation details. |
| `CapabilityAssessment` | Evaluates whether a capability and selected method are feasible with the available evidence and environment. |
| `AnalyticalExecutionRequest` | Describes a requested independent analytical operation. |
| `WorkflowPlan` | Describes a proposed composition and order of operations. |
| `ScientificResult` | Represents a structured scientific finding with epistemic status and limitations. |
| `ValidationRecord` | Records technical or scientific validation against a defined target and protocol. |

These models must not be collapsed merely because they share identifiers or metadata. Each has a separate scientific or software responsibility.

---

## 4. Input, artifact, integrity, and provenance architecture

### 4.1 Input adapter contract

Input adapters use a protocol-based interface rather than a large inheritance hierarchy. An adapter:

- Accepts a supported source and explicit import parameters.
- Validates source format and required metadata.
- Preserves source identity and provenance.
- Does not modify the original input.
- Produces a standardized `ArtifactReference`.
- Produces format-specific parsed evidence or data.
- Returns warnings, limitations, metadata, and applicable verification records.
- Reports failures explicitly rather than silently degrading or fabricating metadata.

Parsed evidence remains format-specific and distinct from artifact metadata. A standardized artifact reference does not imply that all parsed formats should be forced into one generic data structure.

Multiple adapters may support the same format. Adapter selection must be explicit and deterministic when more than one adapter is available.

### 4.2 Adapter registries and verification attempts

`InputAdapterRegistry` is separate from the workflow execution-handler registry and from analytical tool registries.

A `SourceVerificationAttempt` records source verification attempts that occur before artifact registration, including failures for which no registered artifact exists. An `IntegrityVerificationRecord` records integrity verification associated with a registered artifact.

A failed import or verification attempt must remain diagnosable without requiring creation of a misleading valid artifact reference.

### 4.3 ArtifactReference

`ArtifactReference` is an immutable metadata snapshot. Its core fields include:

- `artifact_id`
- `location`
- `format`
- `size_bytes`
- `sha256`
- `sample_id`
- `origin`

The artifact model also distinguishes independent dimensions:

- **Completion:** `COMPLETE`, `PARTIAL`, `UNKNOWN`.
- **Validation:** `UNVALIDATED`, `VALID`, `INVALID`.
- **Checksum state:** `UNAVAILABLE`, `RECORDED`, `VERIFIED`.

A supplied checksum is not the same as a verified checksum. Calculating a checksum without an expected value does not establish that the artifact matches an independently supplied expected checksum.

Domain models do not perform filesystem access. A change in integrity or validation state must be represented by a new immutable reference or an associated verification record, rather than silently mutating a historical snapshot.

Original inputs are read-only. Derived outputs are stored separately. Existing outputs must never be overwritten.

### 4.4 IntegrityVerificationRecord

The initial integrity algorithm is SHA-256. A verification record includes:

- `verification_id`
- `artifact_id`
- `algorithm`
- optional `expected_checksum`
- `observed_checksum`
- `status`
- timezone-aware `verified_at`
- optional diagnostic `message`

Initial outcomes:

- `MATCH`: expected and observed checksums are present and equal.
- `MISMATCH`: expected and observed checksums are present and differ.
- `CALCULATED`: observed checksum is present and no expected checksum was supplied.
- `FAILED`: verification could not be completed and a diagnostic is required.

SHA-256 values are validated and normalized to lowercase. A mismatch cannot establish verified integrity. A calculated checksum must not be represented as a successful comparison.

### 4.5 ArtifactManifest

`ArtifactManifest` is an immutable snapshot containing:

- `manifest_id`
- `schema_version`
- `created_at`
- artifact references
- integrity verification records
- metadata

It validates unique artifact IDs and verification IDs, and that every verification record references an artifact in the manifest. An artifact marked `VERIFIED` must have a matching `MATCH` record for its recorded SHA-256 value. A `MISMATCH` record cannot support a verified state.

Manifest updates create a new manifest identity/version. Prior snapshots remain available. JSON is the initial interchange representation, but the domain model must remain independent of JSON and SQLite.

Provenance records are not initially embedded inside the manifest; they are separately addressable and linked by identifiers.

### 4.6 ProvenanceRecord

A provenance record captures the derivation relationship between inputs and outputs. It includes, at minimum:

- `provenance_id`
- optional `execution_id`
- stage or operation identity
- input artifact IDs
- output artifact IDs
- software names and versions
- exact parameters
- reference metadata
- start and completion timestamps
- status
- warnings and limitations

Standalone analytical operations may omit `execution_id`. A single artifact may be referenced by multiple provenance records. Parameter values must be preserved as execution-time snapshots.

The existing implementation's provenance model does not yet define every status-specific invariant or all desired schema/version fields. Those details require a dedicated technical specification and controlled implementation change; they must not be assumed to exist.

---

## 5. Evidence domain and assessment

### 5.1 EvidenceSummary

`EvidenceSummary` is an immutable, versioned, format-independent description of available evidence. It includes:

- `summary_id`, version, schema version, and creation time
- evidence type and category
- description
- sample scope
- artifact IDs
- organism identifier
- genome assembly
- annotation release
- reference artifact IDs
- sample IDs
- method identifier and version
- software name and version
- parameters and reference metadata
- provenance IDs
- completeness, limitations, warnings, and metadata

Evidence categories include:

- `SEQUENCE`
- `ALIGNMENT`
- `JUNCTION`
- `TRANSCRIPT_STRUCTURE`
- `TRANSCRIPT_QUANTIFICATION`
- `EXPRESSION`
- `DIFFERENTIAL_SPLICING`
- `ANNOTATION`
- `COMPARATIVE`
- `PREDICTION`
- `EXPERIMENTAL_VALIDATION`

`EvidenceCompleteness` uses `COMPLETE`, `PARTIAL`, and `UNKNOWN`. `EvidenceSampleScope` distinguishes `SAMPLE_ASSOCIATED` from `SAMPLE_INDEPENDENT`.

The model performs local validation only. It does not inspect files, infer missing metadata, perform cross-model compatibility checks, serialize itself, persist itself, or perform assessment.

### 5.2 EvidenceRequirement

`EvidenceRequirement` is an immutable, versioned description of an evidence obligation. It includes identity/version/schema metadata, creation time, evidence type and/or categories, description, role, typed constraints, and metadata.

Requirement roles:

- `MANDATORY`
- `OPTIONAL`
- `ALTERNATIVE`

An `ALTERNATIVE` requirement must identify an `alternative_group_id`. Other roles must not carry one.

Constraint types:

- `OrganismConstraint`
- `GenomeAssemblyConstraint`
- `AnnotationReleaseConstraint`
- `SampleAssociationConstraint`
- `CompletenessConstraint`
- `MetadataConstraint`

`ConstraintMode` is `REQUIRED` or `OPTIONAL`. Constraint mode is independent of requirement role. The requirement model reuses the shared `EvidenceCompleteness`, `EvidenceSampleScope`, and `EvidenceCategory` types.

The model performs local validation only. Compatibility with evidence summaries belongs to the assessment service, not the immutable requirement model.

### 5.3 EvidenceRequirementGroup

Alternative obligations are represented by a separate immutable, versioned `EvidenceRequirementGroup`, rather than inferred from loosely related requirements.

A group includes:

- group identity, version, schema version, and creation time
- description
- exact member requirement references
- group obligation role
- satisfaction policy
- metadata

A group contains at least two distinct exact requirement-version references. Each member must have role `ALTERNATIVE` and a matching `alternative_group_id`. Duplicate membership and membership in multiple conflicting groups are rejected.

The group's obligation role is `MANDATORY` or `OPTIONAL`; it is distinct from the `ALTERNATIVE` role of its member requirements. The initial satisfaction policy is `ANY_MEMBER_SATISFIED`.

### 5.4 EvidenceAssessmentPolicy

An immutable, versioned policy defines how evidence obligations are evaluated and aggregated. It covers:

- alternative-group satisfaction
- mandatory requirement aggregation
- optional requirement handling
- unknown metadata behavior
- evidence combination rules
- behavior when there are no mandatory obligations

A policy may clarify evaluation behavior but cannot weaken or bypass a `REQUIRED` constraint.

### 5.5 RequirementAssessmentResult

A `RequirementAssessmentResult` evaluates one exact `EvidenceRequirement` version against supplied exact `EvidenceSummary` versions.

Requirement outcomes:

- `SATISFIED`
- `PARTIALLY_SATISFIED`
- `UNSATISFIED`
- `INDETERMINATE`

Evidence availability is separate:

- `NONE`
- `AVAILABLE`

Candidate disposition is separate:

- `ACCEPTED`
- `REJECTED`
- `INDETERMINATE`

Constraint outcomes:

- `SATISFIED`
- `NOT_SATISFIED`
- `UNKNOWN`
- `NOT_APPLICABLE`

Missing metadata normally produces `UNKNOWN`; `NOT_APPLICABLE` must not be used as a substitute for missing information.

Results preserve exact requirement and evidence references, constraint-level findings, candidate decisions, explanations, warnings, limitations, and assessment method/version. An accepted candidate cannot fail a mandatory constraint. A rejected candidate requires a reason. An indeterminate candidate requires an explanation of unresolved information.

### 5.6 EvidenceAssessment

`EvidenceAssessment` is an immutable, versioned overall assessment across requirements. It preserves exact requirement and evidence references or canonical snapshots, individual requirement results, alternative-group results, overall outcomes, mandatory sufficiency, policy and method versions, warnings, limitations, explanation, and fingerprint.

It does not approve a workflow or authorize execution.

### 5.7 Aggregation rules

The initial aggregation rules are:

- No candidate evidence: `UNSATISFIED`, availability `NONE`.
- Compatible candidate satisfying all mandatory constraints: `SATISFIED`.
- Relevant but incomplete evidence: `PARTIALLY_SATISFIED`.
- Demonstrably incompatible evidence with no acceptable combination: `UNSATISFIED`.
- Essential unknown compatibility: `INDETERMINATE`, unless a conclusive failure already establishes `UNSATISFIED`.
- Optional failures create warnings or limitations and do not automatically fail mandatory sufficiency.

Alternative group aggregation:

1. `SATISFIED` if any member is satisfied.
2. Otherwise `INDETERMINATE` if any member is indeterminate.
3. Otherwise `PARTIALLY_SATISFIED` if any member is partial.
4. Otherwise `UNSATISFIED`.

Mandatory aggregation:

1. Any `UNSATISFIED` mandatory obligation makes the aggregate `UNSATISFIED`.
2. Otherwise any `INDETERMINATE` makes it `INDETERMINATE`.
3. Otherwise any partial obligation makes it `PARTIALLY_SATISFIED`.
4. Otherwise it is `SATISFIED`.

An assessment containing only optional obligations must not become vacuously `SATISFIED`. It uses an explicit `NOT_ASSESSABLE` or `NOT_APPLICABLE` policy outcome. Optional findings remain visible separately from mandatory sufficiency.

### 5.8 Evidence combination and compatibility

Only compatible evidence may be combined. Assessment considers:

- organism
- genome assembly
- annotation release
- sample IDs and sample scope
- evidence type and category
- method and software provenance
- completeness
- reference metadata

Unknown values remain unknown. Different annotation releases require explicit reconciliation. Sample-independent evidence cannot substitute for sample-associated evidence when sample identity is mandatory. Conflicts must be preserved; the system must not silently average, discard, or select favorable evidence.

Complementary evidence types may support different aspects of an analysis. For example, expression evidence and junction evidence can be complementary, but expression alone does not establish the existence of a particular splice junction.

### 5.9 Assessment fingerprint

A fingerprint supports reproducibility and change detection; it does not establish scientific correctness.

The fingerprint uses a versioned canonical serialization and SHA-256 over the exact evidence and requirement references or snapshots, policy and method versions, reference metadata, and parameters. Canonicalization must define stable ordering, numeric representation, timestamp normalization, timezone handling, enum representation, schema version, and canonicalization version. Test vectors are required before the fingerprint contract is considered complete.

---

## 6. Analytical capability architecture

### 6.1 Core concepts

The analytical architecture separates:

- `AnalyticalCapability`: scientific objective or operation.
- `AnalyticalMethod`: analytical approach.
- `ToolDefinition`: software implementation description.
- `ToolAdapter`: controlled integration with a software tool.
- `AnalyticalFunction`: reusable computational operation.
- `AnalyticalExecutionService`: coordinator for independent analytical execution.

One capability may have multiple methods. One method may support multiple capabilities. A method may have multiple tool implementations. A capability is not defined by a particular tool or workflow stage.

Definitions are versioned and referenced exactly. Catalogs and registries have separate responsibilities.

### 6.2 Capability input and output contracts

Capability input specifications describe the scientific information needed, not merely file extensions.

Input roles:

- `PRIMARY`
- `SUPPORTING`
- `REFERENCE`
- `CONTROL`

Output roles:

- `PRIMARY_RESULT`
- `SUPPORTING_RESULT`
- `DERIVED_EVIDENCE`
- `QUALITY_CONTROL`
- `REPORT`

A `CapabilityRequirementSet` associates a capability with evidence requirements and groups, computational requirements, and method requirements.

### 6.3 ComputationalRequirement

Computational requirements are separate from evidence requirements. They may describe:

- CPU
- memory
- storage
- GPU
- operating system
- runtime dependencies
- network access
- reference resources
- required software

Evidence sufficiency and computational feasibility must not be conflated.

### 6.4 Scientific domains

The initial scientific capability catalog should cover eight broad domains:

1. Transcript structure and annotation.
2. Isoform quantification and diversity.
3. Alternative splicing characterization.
4. Differential splicing and transcript regulation.
5. Comparative transcriptomics.
6. Integrated molecular and functional analysis.
7. Predictive and advanced analysis.
8. Quality control and analytical characterization.

These domains are organizational groupings, not a mandatory pipeline. Capabilities remain independently selectable. Organism scope is explicit, and organism independence must be validated rather than assumed.

### 6.5 Method and capability constraints

Methods may add method-specific requirements but cannot weaken mandatory capability-wide requirements. Method selection remains researcher-controlled when multiple methods are available. Tool availability does not itself establish scientific validity or analytical readiness.

---

## 7. Capability assessment

`EvidenceAssessment` evaluates evidence obligations. `CapabilityAssessment` evaluates analytical feasibility. They are separate.

The scientific `CapabilityAssessment` is immutable and versioned. It references exact capability, method, requirement-set, and `EvidenceAssessment` versions, plus an environment snapshot, method and computational requirement results, outcome, warnings, limitations, explanation, assessment method, and fingerprint.

Outcomes:

- `SUPPORTED`
- `PARTIALLY_SUPPORTED`
- `UNSUPPORTED`
- `INDETERMINATE`
- `NOT_ASSESSABLE`

A recommended-resource shortfall may produce a warning or limitation. Failure of a mandatory computational requirement may block the selected method.

Multiple methods are assessed separately. The researcher controls method selection.

The existing `workflow.assessment.CapabilityAssessment` is a legacy workflow-stage capability check with existing ANY/ALL semantics. It must be preserved and must not be silently replaced or reinterpreted as the future scientific capability assessment.

---

## 8. Independent analytical execution and authorization

### 8.1 Independence from workflow plans

Independent analytical execution must not require a `WorkflowPlan`. It does require explicit analytical authorization bound to the exact operation scope.

### 8.2 AnalyticalExecutionAuthorization

Authorization is immutable and records the exact approved scope, including:

- capability and method versions
- input artifact references
- relevant evidence and capability assessments
- parameters
- destination
- other material execution settings

Material changes invalidate authorization. Authorization is not inferred from readiness, a prior assessment, or a workflow approval for a different scope.

### 8.3 AnalyticalExecutionRequest

The request identifies the exact capability and method, input references, assessments, parameters, destination, and reference metadata. It is a structured request, not an unrestricted command string.

### 8.4 AnalyticalExecutionContext

The context is immutable for an operation. It does not expose mutable global configuration, an unrestricted filesystem, or authority to alter unrelated execution state. Only explicitly granted resources and operations are available.

### 8.5 AnalyticalExecutionResult

The result records:

- lifecycle status
- output artifact references
- provenance
- warnings and limitations
- errors
- timestamps

Initial statuses:

- `NOT_STARTED`
- `RUNNING`
- `COMPLETED`
- `PARTIAL`
- `FAILED`
- `CANCELLED`

Output validity is independent of execution status. Valid partial outputs may be registered with explicit limitations. Invalid outputs must not be marked valid or completed.

### 8.6 AnalyticalExecutionService

The service validates input references, authorization, assessments, parameters, destinations, tool and environment requirements; invokes the analytical function; and validates outputs, integrity, and provenance.

It must enforce no-overwrite behavior. It must not automatically rerun an interrupted or failed operation.

---

## 9. Workflow architecture

### 9.1 Planning is non-executing

Planning may inspect declared input metadata and available capability definitions to assess prerequisites and propose a workflow. Planning must not:

- inspect biological file contents
- download data
- launch expensive analyses
- mutate registries
- approve a plan
- execute a stage

The proposal communicates missing requirements, limitations, dependencies, and assumptions. It remains unapproved until the researcher explicitly approves it.

### 9.2 Approval and plan identity

Approval is bound to an exact plan version or canonical plan snapshot. Material changes to scope, parameters, inputs, dependencies, methods, or destinations invalidate approval.

Readiness, approval, and execution are independent. A ready plan is not automatically approved. Approval does not mean execution has started.

### 9.3 Three independent status dimensions

The architecture maintains three separate dimensions:

**Analytical implementation**
- `IMPLEMENTED`
- `PARTIAL`
- `PLANNED`

**Workflow integration**
- `NOT_INTEGRATED`
- `INTEGRATED`

**Execution lifecycle**
- `NOT_STARTED`
- `RUNNING`
- `COMPLETED`
- `SKIPPED`
- `FAILED`

Existing `ReadinessStatus` remains a measure of analytical or prerequisite readiness, not executability.

A `PLANNED` implementation cannot be integrated. A `PARTIAL` implementation may be integrated only when its handler explicitly supports and preserves its limitations. An `executor_key` identifies a registered execution handler; it is not permission to invoke an arbitrary callable.

Approval is independent of these dimensions.

### 9.4 Execution engine and handlers

The execution engine alone controls workflow lifecycle. It validates the complete plan before invoking the first handler.

The handler registry is separate from `StageDefinition`. Initially, one handler is associated with each stage. A handler performs one defined operation and returns a structured result. It must not:

- approve or modify the plan
- execute unrelated stages
- change approved parameters
- mutate original inputs
- manage workflow lifecycle state

The engine validates handler results before marking a stage completed.

### 9.5 Dependencies and failures

A required stage failure blocks dependent execution. Optional-stage failure follows an explicit dependency-aware policy and must be reported. Skipping a stage must be represented explicitly and must not be confused with success.

### 9.6 Recovery and retries

Recovery and retries require explicit authorization and integrity verification. Interrupted or failed stages are never automatically rerun. Before reusing an output, the system verifies its integrity and provenance against the execution record. A retry creates a new execution identity and preserves the previous attempt.

The workflow handler invokes the same `AnalyticalExecutionService` used for independent operations. The workflow engine owns dependencies, plan approval, stage lifecycle, and workflow recovery; the analytical service owns the scientific operation.

---

## 10. Scientific results and reporting

### 10.1 Result boundaries

`ArtifactReference` identifies a file. `EvidenceSummary` describes available evidence. `ScientificResult` represents a finding. `ProvenanceRecord` records derivation. `EvidenceAssessment` evaluates evidence obligations.

A `ScientificResult` becomes an `EvidenceSummary` only through explicit registration. The two models are not interchangeable.

### 10.2 ScientificResult contract

The common `ScientificResult` contract is immutable and versioned. It references artifacts, evidence, and provenance; records scientific status and confidence where appropriate; and preserves limitations and warnings.

Epistemic status is distinct from technical validity and execution status. Initial epistemic categories:

- `OBSERVED`
- `COMPUTATIONALLY_DERIVED`
- `STATISTICALLY_INFERRED`
- `PREDICTED`
- `HYPOTHETICAL`
- `EXPERIMENTALLY_VALIDATED`

Domain-specific result models include:

- `TranscriptStructureResult`
- `IsoformResult`
- `SpliceJunctionResult`
- `AlternativeSplicingEventResult`
- `QuantitativeResult`
- `DifferentialAnalysisResult`
- `ComparativeResult`
- `PredictionResult`

### 10.3 Scientific interpretation safeguards

The system and its reports must preserve distinctions such as:

- Junction read support is not proof of a complete transcript identity.
- Event characterization is not evidence of differential significance.
- Transcript abundance is not the same as isoform usage.
- Gene expression is not exon inclusion.
- A prediction score is not automatically a probability.
- Computational inference is not experimental validation.
- Cross-species similarity is not biological conservation unless relevant reference, annotation, and methodological differences are addressed.

These distinctions must be reflected in result schemas, method documentation, report language, and tests.

### 10.4 Reporting

Reports should include:

- research objective
- capability and method versions
- inputs and reference resources
- evidence and capability assessments
- parameters
- structured results
- statistical results or prediction scores where relevant
- quality-control findings
- limitations and uncertainty
- provenance
- qualified interpretations and hypotheses

Internal result models remain format-independent. Export formats may include JSON, TSV/CSV, GTF/GFF3, BED, HTML, and PDF where appropriate.

---

## 11. Scientific validation and quality assurance

### 11.1 Validation dimensions

Validation addresses six distinct dimensions:

1. Software correctness.
2. Analytical correctness.
3. Scientific validity.
4. Reproducibility.
5. Performance.
6. Scope validity, including organism and data-type applicability.

### 11.2 Validation levels

Validation may occur at:

- unit level
- component level
- method level
- capability level
- integration level
- release level

Passing a lower level does not automatically establish higher-level scientific validity.

### 11.3 ValidationRecord

`ValidationRecord` is immutable and versioned. It references the exact target version and scope, protocol, benchmark datasets, test and performance results, limitations, and review information.

### 11.4 BenchmarkDataset

`BenchmarkDataset` is versioned and records organism, assembly, annotation, technology, sample scope, truth source, artifacts, provenance, and limitations.

Different benchmark evidence has different strength. Synthetic truth, curated annotation, experimental evidence, orthogonal support, and published computational results must not be treated as interchangeable.

Organism-specific validation does not automatically transfer to another organism.

### 11.5 Independent status dimensions

Maintain separate statuses for:

**Implementation**
- `PLANNED`
- `PARTIAL`
- `IMPLEMENTED`

**Scientific validation**
- `NOT_VALIDATED`
- `IN_VALIDATION`
- `VALIDATED`
- `LIMITED`

**Technical testing**
- `NOT_TESTED`
- `PASSED`
- `FAILED`
- `PARTIAL`

**Workflow integration**
- `NOT_INTEGRATED`
- `INTEGRATED`

No one status substitutes for another.

---

## 12. Persistence, transactions, and recovery

### 12.1 Logical repository boundaries

The architecture defines eight logical repository responsibilities:

1. **DefinitionRepository:** evidence requirements, requirement groups, policies, and relevant versioned definitions.
2. **EvidenceRepository:** evidence summaries and assessment records.
3. **ArtifactRepository:** artifact references, manifests, and integrity records.
4. **ProvenanceRepository:** provenance records and derivation relationships.
5. **AnalyticalExecutionRepository:** analytical requests, authorizations, and execution records.
6. **WorkflowRepository:** workflow plans, approvals, workflow execution records, and recovery checkpoints.
7. **ResultRepository:** scientific results and result-to-evidence relationships.
8. **ValidationRepository:** validation records and benchmark references.

These are logical ownership and interface boundaries. They may initially share one SQLite database, but shared physical storage does not merge their responsibilities.

### 12.2 Persistence principles

- SQLite initially stores local metadata, not biological data files.
- State transitions are versioned and persisted atomically within the relevant repository boundary.
- Recovery checkpoints are durable.
- Completed outputs are verified before reuse.
- Historical versions and execution attempts are retained.
- Persistence interfaces remain separate from domain models.

### 12.3 Filesystem/database consistency

Filesystem operations and database transactions do not form one atomic transaction. A recoverable protocol is required for output creation, integrity verification, artifact registration, provenance persistence, and execution-state transition.

If a process crashes between handler completion and persistence of the result, the system must inspect the persisted state, output integrity, and provenance. It must not assume success or failure solely from the missing final state record.

The detailed transaction and reconciliation protocol remains a future technical specification.

---

## 13. Registries, extension contracts, and open-core boundary

### 13.1 Separate registries

Maintain distinct registries for:

- input adapters
- analytical capabilities
- analytical methods
- tools
- tool adapters
- workflow execution handlers

Registration means that a definition or implementation is discoverable. It does not establish scientific validation, readiness, authorization, or execution.

### 13.2 Extension principles

Extensions use stable, explicit contracts and versioned definitions. Private or third-party extensions must preserve evidence, provenance, authorization, integrity, and validation safeguards. An extension must not bypass the common execution and reporting controls.

### 13.3 Open-core direction

The public NeuroIsoform layer provides the general toolbox and stable interfaces. NeuroIsoform Advanced may contain proprietary algorithms, specialized methods, or restricted workflows.

The private extension boundary must not weaken the scientific or safety contracts of the public architecture. This specification does not itself create a license, repository, publication, or distribution commitment.

---

## 14. API, serialization, and compatibility

### 14.1 Domain/API separation

Domain models define validated scientific concepts. Services implement assessment and execution behavior. Repositories implement persistence. Adapters integrate external formats and tools. These responsibilities must not be combined in domain model constructors.

### 14.2 Versioning

Persisted and exchanged definitions and records carry explicit schema or model versions where required. Exact references identify the version used by an assessment, authorization, execution, result, or validation record.

A change to a versioned definition creates a new version rather than silently changing the meaning of historical records.

### 14.3 Serialization

Serialization must be explicit, deterministic where fingerprints require it, and independent of persistence implementation. Canonical serialization rules and test vectors are required for fingerprints and reproducibility-critical comparisons.

### 14.4 Compatibility

Public interfaces must define compatibility expectations. Unknown fields and future versions must be handled deliberately; they must not be silently interpreted as known values. Migration behavior must preserve provenance and historical meaning.

---

## 15. Implementation baseline and current source-code audit

This section records the implementation state observed during the read-only source audit. It is a snapshot, not a redefinition of the target architecture.

### 15.1 Existing foundations

The source tree contains artifact, evidence, input-adapter, STAR parsing, and workflow modules. The current implementation includes:

- artifact references, integrity handling, manifests, serialization, and provenance
- evidence summary and evidence requirement models
- input adapter contracts and registry
- STAR input adapter and junction parsing/loader components
- workflow definitions, requirements, readiness/assessment, proposal, dependency, and presentation components
- CLI support for STAR import and workflow proposal

The workflow planner is a useful foundation, but it does not yet provide the complete approval and execution lifecycle specified here.

### 15.2 Audited gaps

The audit did not find implemented components for:

- `EvidenceAssessment`
- `EvidenceRequirementGroup`
- scientific capability catalog and complete method catalog
- independent analytical execution and authorization
- `ScientificResult` domain models
- `ValidationRecord` and benchmark dataset management
- the eight logical repositories
- SQLite persistence
- durable execution recovery and checkpoint orchestration

The existing workflow code includes implementation/readiness/execution concepts and proposal generation, but no complete approval service/model, plan fingerprint and invalidation mechanism, execution engine, workflow handler registry, durable checkpoint/recovery system, or repository persistence.

`StageDefinition.executor_key` is a placeholder; it is not a functioning handler registry.

### 15.3 Existing behavior that must be preserved

The legacy `workflow.assessment.CapabilityAssessment` represents workflow-stage ANY/ALL requirement checks. It must retain its current semantics while the future scientific capability-assessment domain is introduced separately.

The STAR adapter reads the original input and does not modify it. It calculates checksums and records mismatch information. The audit identified a provenance gap: the adapter result's provenance field is empty while legacy provenance may exist in parsed data. This should be addressed through a deliberate adapter/provenance change, not by silently changing model meaning.

### 15.4 Implementation discipline

The source audit was read-only. It did not authorize implementation of every architecture component. Implementation must follow separately authorized phases, with tests and acceptance evidence for each phase. No Phase 3 evidence-assessment implementation is authorized by this document alone.

---

## 16. Open technical specifications

The following areas require detailed technical contracts before their implementation is considered complete:

1. Exact execution lifecycle transitions, cancellation semantics, retry identity, and recovery rules.
2. Complete serialization schemas, canonicalization rules, and fingerprint test vectors.
3. Filesystem/database transaction reconciliation and crash-recovery protocol.
4. Full provenance schema, including status-specific invariants, warnings, limitations, and failure details.
5. Complete service and repository interfaces, including concurrency and version-conflict behavior.
6. Capability/method/tool definition schemas and compatibility policy.
7. Detailed scientific result schemas and domain-specific interpretation constraints.
8. Validation protocols and benchmark acceptance criteria.

These open items do not invalidate the governing architecture. They identify work needed to make the contracts precise enough for reliable implementation.

---

## 17. Change control and acceptance

### 17.1 Change control

A proposed architecture change must identify:

- the affected project aim or architectural contract
- the reason for change
- affected domain models, services, repositories, adapters, and public interfaces
- compatibility and migration implications
- scientific consequences
- tests and validation needed
- whether the change affects existing data or historical records

A local implementation convenience is not sufficient justification for weakening a governing contract.

### 17.2 Implementation acceptance

An implementation phase is accepted only when its stated scope is complete and its acceptance evidence is available. Acceptance should include relevant unit and integration tests, static analysis, formatting, compilation or import checks, API checks, and scientific validation appropriate to the scope.

A passing software test suite does not by itself establish scientific validity.

### 17.3 Authorization boundary

Architecture approval does not automatically authorize implementation. Each implementation phase requires explicit authorization. A design agreement, roadmap discussion, or general statement to proceed with architecture review is not authorization to modify source code.

### 17.4 Baseline status

NAS v4.2 is the governing reconstructed architecture baseline accepted in project discussion. This document records the baseline and its provenance. Future changes must follow the change-control process above.

---

## Appendix A. Critical scientific and architectural distinctions

- Evidence availability is not evidence compatibility.
- Evidence compatibility is not analytical feasibility.
- Analytical feasibility is not researcher authorization.
- Authorization is not execution.
- Workflow integration is not implementation completeness.
- Technical test success is not scientific validation.
- A completed process is not proof that its outputs are scientifically valid.
- Artifact identity is not evidence interpretation.
- Evidence description is not a scientific result.
- A scientific result is not automatically registered evidence.
- Provenance is not a substitute for validation.
- Unknown metadata is not a match.
- A checksum calculation is not an expected-checksum verification.
- An alternative requirement is not an optional requirement.
- Optional evidence failure does not automatically invalidate mandatory sufficiency.
- A workflow stage is not the same thing as an analytical capability.
- A software tool is not the same thing as a scientific method.
- A prediction is not an observation or experimental validation.

## Appendix B. Governance statement

NeuroIsoform must remain an organism-independent, modular scientific toolbox for transcript structure, isoform diversity, and alternative splicing research. Its architecture must preserve independent analytical use, flexible workflow composition, transparent evidence assessment, explicit researcher authorization, immutable source data, provenance, reproducibility, scientific qualification, and extensibility.

No implementation shortcut, current source limitation, or workflow convenience may displace these governing aims without an explicit, documented architecture change.

---

**End of reconstructed NAS v4.2 specification.**
