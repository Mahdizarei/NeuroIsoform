"""Catalog of workflow stages and their implementation status."""

from dataclasses import dataclass

from neuroisoform.workflow.dependencies import (
    DependencyGroup,
    DependencyMode,
    StageDependencies,
)
from neuroisoform.workflow.graph_validation import validate_dependency_graph
from neuroisoform.workflow.models import (
    Capability,
    ImplementationStatus,
    WorkflowStage,
)
from neuroisoform.workflow.requirements import (
    RequirementGroup,
    RequirementMode,
    StageRequirements,
)


@dataclass(frozen=True, slots=True)
class StageDefinition:
    """Registry metadata for a workflow stage."""

    stage: WorkflowStage
    implementation_status: ImplementationStatus
    supported_inputs: tuple[str, ...] = ()
    planned_inputs: tuple[str, ...] = ()
    implementation_limitations: tuple[str, ...] = ()
    executor_key: str | None = None
    dependencies: StageDependencies = StageDependencies(())
    requirements: StageRequirements = StageRequirements(())

    def __post_init__(self) -> None:
        if len(set(self.supported_inputs)) != len(self.supported_inputs):
            raise ValueError("Supported input formats must be unique")
        if any(not item.strip() for item in self.supported_inputs):
            raise ValueError("Supported input formats must not be empty")
        if len(set(self.planned_inputs)) != len(self.planned_inputs):
            raise ValueError("Planned input formats must be unique")
        if any(not item.strip() for item in self.planned_inputs):
            raise ValueError("Planned input formats must not be empty")
        if set(self.supported_inputs) & set(self.planned_inputs):
            raise ValueError("Input formats cannot be both supported and planned")
        if len(set(self.implementation_limitations)) != len(self.implementation_limitations):
            raise ValueError("Implementation limitations must be unique")
        if any(not item.strip() for item in self.implementation_limitations):
            raise ValueError("Implementation limitations must not be empty")
        if self.implementation_status is ImplementationStatus.PARTIAL:
            if not self.implementation_limitations:
                raise ValueError("Partial implementations must document their limitations")
        elif self.implementation_limitations:
            raise ValueError("Only partial implementations may declare implementation limitations")


STAGE_DEFINITIONS: tuple[StageDefinition, ...] = (
    StageDefinition(
        stage=WorkflowStage(
            stage_id="fastq_quality_control",
            name="FASTQ quality assessment",
            description="Assess raw sequencing read quality before downstream processing.",
            requires=(Capability("fastq_files"),),
        ),
        dependencies=StageDependencies(
            (
                DependencyGroup(
                    name="prerequisites",
                    stage_ids=("input_validation",),
                    mode=DependencyMode.ALL,
                ),
            )
        ),
        requirements=StageRequirements(
            (
                RequirementGroup(
                    name="required_evidence",
                    capabilities=(Capability("fastq_files"),),
                    mode=RequirementMode.ALL,
                ),
            )
        ),
        implementation_status=ImplementationStatus.PLANNED,
        planned_inputs=("FASTQ", "FASTQ_GZ"),
    ),
    StageDefinition(
        stage=WorkflowStage(
            stage_id="external_alignment",
            name="External read alignment",
            description="Align raw reads using configurable external aligner adapters.",
            requires=(
                Capability("fastq_files"),
                Capability("genome_reference"),
                Capability("aligner"),
            ),
            optional=True,
        ),
        dependencies=StageDependencies(
            (
                DependencyGroup(
                    name="prerequisites",
                    stage_ids=("fastq_quality_control", "reference_validation"),
                    mode=DependencyMode.ALL,
                ),
            )
        ),
        requirements=StageRequirements(
            (
                RequirementGroup(
                    name="required_evidence",
                    capabilities=(
                        Capability("fastq_files"),
                        Capability("genome_reference"),
                        Capability("aligner"),
                    ),
                    mode=RequirementMode.ALL,
                ),
            )
        ),
        implementation_status=ImplementationStatus.PLANNED,
        planned_inputs=("FASTQ", "FASTQ_GZ", "FASTA"),
    ),
    StageDefinition(
        stage=WorkflowStage(
            stage_id="bam_cram_import",
            name="BAM/CRAM evidence import",
            description="Import precomputed read alignments.",
            requires=(
                Capability("alignment_file"),
                Capability("genome_reference"),
            ),
        ),
        dependencies=StageDependencies(
            (
                DependencyGroup(
                    name="prerequisites",
                    stage_ids=("input_validation", "reference_validation"),
                    mode=DependencyMode.ALL,
                ),
            )
        ),
        requirements=StageRequirements(
            (
                RequirementGroup(
                    name="required_evidence",
                    capabilities=(
                        Capability("alignment_file"),
                        Capability("genome_reference"),
                    ),
                    mode=RequirementMode.ALL,
                ),
            )
        ),
        implementation_status=ImplementationStatus.PLANNED,
        planned_inputs=("BAM", "CRAM"),
    ),
    StageDefinition(
        stage=WorkflowStage(
            stage_id="annotation_import",
            name="Annotation import",
            description="Import gene and transcript annotations.",
            requires=(Capability("annotation_file"),),
        ),
        dependencies=StageDependencies(
            (
                DependencyGroup(
                    name="prerequisites",
                    stage_ids=("input_validation",),
                    mode=DependencyMode.ALL,
                ),
            )
        ),
        requirements=StageRequirements(
            (
                RequirementGroup(
                    name="required_evidence",
                    capabilities=(Capability("annotation_file"),),
                    mode=RequirementMode.ALL,
                ),
            )
        ),
        implementation_status=ImplementationStatus.PLANNED,
        planned_inputs=("GTF", "GFF3"),
    ),
    StageDefinition(
        stage=WorkflowStage(
            stage_id="transcript_quantification_import",
            name="Transcript quantification import",
            description="Import precomputed transcript abundance estimates.",
            requires=(Capability("quantification_file"),),
        ),
        dependencies=StageDependencies(
            (
                DependencyGroup(
                    name="prerequisites",
                    stage_ids=("input_validation",),
                    mode=DependencyMode.ALL,
                ),
            )
        ),
        requirements=StageRequirements(
            (
                RequirementGroup(
                    name="required_evidence",
                    capabilities=(Capability("quantification_file"),),
                    mode=RequirementMode.ALL,
                ),
            )
        ),
        implementation_status=ImplementationStatus.PLANNED,
        planned_inputs=("SALMON_QUANT", "KALLISTO_QUANT"),
    ),
    StageDefinition(
        stage=WorkflowStage(
            stage_id="star_junction_import",
            name="STAR junction import",
            description="Import and normalize STAR splice-junction records.",
            requires=(
                Capability("star_sj_file"),
                Capability("sample_metadata"),
                Capability("genome_assembly"),
            ),
        ),
        dependencies=StageDependencies(()),
        requirements=StageRequirements(
            (
                RequirementGroup(
                    name="required_evidence",
                    capabilities=(
                        Capability("star_sj_file"),
                        Capability("sample_metadata"),
                        Capability("genome_assembly"),
                    ),
                    mode=RequirementMode.ALL,
                ),
            )
        ),
        implementation_status=ImplementationStatus.IMPLEMENTED,
        supported_inputs=("STAR_SJ_OUT_TAB", "STAR_SJ_OUT_TAB_GZ"),
    ),
    StageDefinition(
        stage=WorkflowStage(
            stage_id="evidence_import",
            name="General evidence import",
            description="Import supported evidence formats through input adapters.",
            requires=(Capability("evidence_file"),),
        ),
        dependencies=StageDependencies(
            (
                DependencyGroup(
                    name="prerequisites",
                    stage_ids=("input_validation",),
                    mode=DependencyMode.ALL,
                ),
            )
        ),
        requirements=StageRequirements(
            (
                RequirementGroup(
                    name="required_evidence",
                    capabilities=(Capability("evidence_file"),),
                    mode=RequirementMode.ALL,
                ),
            )
        ),
        implementation_status=ImplementationStatus.PARTIAL,
        supported_inputs=("STAR_SJ_OUT_TAB", "STAR_SJ_OUT_TAB_GZ"),
        implementation_limitations=(
            "Only STAR junction-table formats are currently supported.",
            "Other evidence formats are not yet implemented.",
        ),
    ),
    StageDefinition(
        stage=WorkflowStage(
            stage_id="input_validation",
            name="Input validation",
            description="Inspect input files and required sample metadata.",
            requires=(Capability("input_files"),),
        ),
        dependencies=StageDependencies(()),
        requirements=StageRequirements(
            (
                RequirementGroup(
                    name="required_evidence",
                    capabilities=(Capability("input_files"),),
                    mode=RequirementMode.ALL,
                ),
            )
        ),
        implementation_status=ImplementationStatus.PLANNED,
    ),
    StageDefinition(
        stage=WorkflowStage(
            stage_id="reference_validation",
            name="Reference validation",
            description="Check genome assembly and annotation compatibility.",
            requires=(
                Capability("genome_reference"),
                Capability("gene_annotation"),
            ),
        ),
        dependencies=StageDependencies(
            (
                DependencyGroup(
                    name="prerequisites",
                    stage_ids=("input_validation",),
                    mode=DependencyMode.ALL,
                ),
            )
        ),
        requirements=StageRequirements(
            (
                RequirementGroup(
                    name="required_evidence",
                    capabilities=(
                        Capability("genome_reference"),
                        Capability("gene_annotation"),
                    ),
                    mode=RequirementMode.ANY,
                ),
            )
        ),
        implementation_status=ImplementationStatus.PLANNED,
        planned_inputs=("FASTA", "GTF", "GFF3"),
    ),
    StageDefinition(
        stage=WorkflowStage(
            stage_id="quality_control",
            name="Quality control",
            description="Assess input and evidence quality.",
            requires=(Capability("imported_evidence"),),
        ),
        dependencies=StageDependencies(
            (
                DependencyGroup(
                    name="prerequisites",
                    stage_ids=(
                        "bam_cram_import",
                        "annotation_import",
                        "transcript_quantification_import",
                        "star_junction_import",
                        "evidence_import",
                    ),
                    mode=DependencyMode.ANY,
                ),
            )
        ),
        requirements=StageRequirements(
            (
                RequirementGroup(
                    name="required_evidence",
                    capabilities=(Capability("imported_evidence"),),
                    mode=RequirementMode.ALL,
                ),
            )
        ),
        implementation_status=ImplementationStatus.PLANNED,
    ),
    StageDefinition(
        stage=WorkflowStage(
            stage_id="bam_junction_extraction",
            name="BAM/CRAM junction extraction",
            description="Extract splice-junction evidence from aligned reads.",
            requires=(Capability("alignment_file"),),
        ),
        dependencies=StageDependencies(
            (
                DependencyGroup(
                    name="prerequisites",
                    stage_ids=("bam_cram_import", "external_alignment"),
                    mode=DependencyMode.ANY,
                ),
            )
        ),
        requirements=StageRequirements(
            (
                RequirementGroup(
                    name="required_evidence",
                    capabilities=(Capability("alignment_file"),),
                    mode=RequirementMode.ALL,
                ),
            )
        ),
        implementation_status=ImplementationStatus.PLANNED,
    ),
    StageDefinition(
        stage=WorkflowStage(
            stage_id="junction_analysis",
            name="Junction analysis",
            description="Analyze read-supported splice-junction patterns.",
            requires=(Capability("junction_observations"),),
        ),
        dependencies=StageDependencies(
            (
                DependencyGroup(
                    name="prerequisites",
                    stage_ids=("star_junction_import", "bam_junction_extraction"),
                    mode=DependencyMode.ANY,
                ),
            )
        ),
        requirements=StageRequirements(
            (
                RequirementGroup(
                    name="required_evidence",
                    capabilities=(Capability("junction_observations"),),
                    mode=RequirementMode.ALL,
                ),
            )
        ),
        implementation_status=ImplementationStatus.PLANNED,
    ),
    StageDefinition(
        stage=WorkflowStage(
            stage_id="transcript_structure_analysis",
            name="Transcript structure analysis",
            description=(
                "Analyze annotated transcript structures independently of abundance estimates."
            ),
            requires=(Capability("transcript_annotation"),),
        ),
        dependencies=StageDependencies(
            (
                DependencyGroup(
                    name="prerequisites",
                    stage_ids=("reference_validation", "annotation_import"),
                    mode=DependencyMode.ALL,
                ),
            )
        ),
        requirements=StageRequirements(
            (
                RequirementGroup(
                    name="required_evidence",
                    capabilities=(Capability("transcript_annotation"),),
                    mode=RequirementMode.ALL,
                ),
            )
        ),
        implementation_status=ImplementationStatus.PLANNED,
        planned_inputs=("GTF", "GFF3"),
    ),
    StageDefinition(
        stage=WorkflowStage(
            stage_id="transcript_abundance_analysis",
            name="Transcript abundance analysis",
            description="Analyze precomputed or generated transcript abundance estimates.",
            requires=(Capability("transcript_quantification"),),
        ),
        dependencies=StageDependencies(
            (
                DependencyGroup(
                    name="prerequisites",
                    stage_ids=("reference_validation", "transcript_quantification_import"),
                    mode=DependencyMode.ALL,
                ),
            )
        ),
        requirements=StageRequirements(
            (
                RequirementGroup(
                    name="required_evidence",
                    capabilities=(Capability("transcript_quantification"),),
                    mode=RequirementMode.ALL,
                ),
            )
        ),
        implementation_status=ImplementationStatus.PLANNED,
        planned_inputs=("SALMON_QUANT", "KALLISTO_QUANT"),
    ),
    StageDefinition(
        stage=WorkflowStage(
            stage_id="alternative_splicing",
            name="Alternative splicing",
            description="Identify and characterize alternative splicing events.",
            requires=(Capability("junction_observations"),),
        ),
        dependencies=StageDependencies(
            (
                DependencyGroup(
                    name="prerequisites",
                    stage_ids=("junction_analysis", "transcript_structure_analysis"),
                    mode=DependencyMode.ANY,
                ),
            )
        ),
        requirements=StageRequirements(
            (
                RequirementGroup(
                    name="required_evidence",
                    capabilities=(
                        Capability("junction_observations"),
                        Capability("transcript_structures"),
                    ),
                    mode=RequirementMode.ANY,
                ),
            )
        ),
        implementation_status=ImplementationStatus.PLANNED,
    ),
    StageDefinition(
        stage=WorkflowStage(
            stage_id="isoform_characterization",
            name="Isoform characterization",
            description="Characterize transcript isoforms and supporting evidence.",
            requires=(Capability("transcript_structures"),),
        ),
        dependencies=StageDependencies(
            (
                DependencyGroup(
                    name="prerequisites",
                    stage_ids=("transcript_structure_analysis", "alternative_splicing"),
                    mode=DependencyMode.ALL,
                ),
            )
        ),
        requirements=StageRequirements(
            (
                RequirementGroup(
                    name="required_evidence",
                    capabilities=(Capability("transcript_structures"),),
                    mode=RequirementMode.ALL,
                ),
            )
        ),
        implementation_status=ImplementationStatus.PLANNED,
    ),
    StageDefinition(
        stage=WorkflowStage(
            stage_id="regulatory_analysis",
            name="Regulatory analysis",
            description="Investigate candidate regulatory associations.",
            requires=(Capability("expression_data"),),
            optional=True,
        ),
        dependencies=StageDependencies(
            (
                DependencyGroup(
                    name="prerequisites",
                    stage_ids=("transcript_abundance_analysis",),
                    mode=DependencyMode.ALL,
                ),
            )
        ),
        requirements=StageRequirements(
            (
                RequirementGroup(
                    name="required_evidence",
                    capabilities=(Capability("expression_data"),),
                    mode=RequirementMode.ALL,
                ),
            )
        ),
        implementation_status=ImplementationStatus.PLANNED,
    ),
    StageDefinition(
        stage=WorkflowStage(
            stage_id="protein_consequence",
            name="Protein consequence",
            description="Predict potential protein consequences of isoform changes.",
            requires=(
                Capability("coding_transcript_annotation"),
                Capability("protein_reference"),
            ),
            optional=True,
        ),
        dependencies=StageDependencies(
            (
                DependencyGroup(
                    name="prerequisites",
                    stage_ids=("isoform_characterization",),
                    mode=DependencyMode.ALL,
                ),
            )
        ),
        requirements=StageRequirements(
            (
                RequirementGroup(
                    name="required_evidence",
                    capabilities=(Capability("coding_transcript_annotation"),),
                    mode=RequirementMode.ALL,
                ),
            )
        ),
        implementation_status=ImplementationStatus.PLANNED,
    ),
    StageDefinition(
        stage=WorkflowStage(
            stage_id="reporting",
            name="Reporting",
            description="Prepare reproducible summaries and analysis reports.",
            requires=(Capability("analysis_results"),),
        ),
        dependencies=StageDependencies(()),
        requirements=StageRequirements(
            (
                RequirementGroup(
                    name="required_evidence",
                    capabilities=(Capability("analysis_results"),),
                    mode=RequirementMode.ALL,
                ),
            )
        ),
        implementation_status=ImplementationStatus.PLANNED,
    ),
)

validate_dependency_graph(
    {definition.stage.stage_id: definition.dependencies for definition in STAGE_DEFINITIONS}
)


def list_stage_definitions() -> tuple[StageDefinition, ...]:
    """Return all registered stage definitions in registry order."""
    return STAGE_DEFINITIONS


def get_stage_definition(stage_id: str) -> StageDefinition:
    """Return a stage definition by ID."""
    for definition in STAGE_DEFINITIONS:
        if definition.stage.stage_id == stage_id:
            return definition
    raise KeyError(f"Unknown workflow stage: {stage_id}")
