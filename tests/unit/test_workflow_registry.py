from dataclasses import replace

import pytest

from neuroisoform.workflow.dependencies import (
    DependencyMode,
)
from neuroisoform.workflow.models import Capability, ImplementationStatus, WorkflowStage
from neuroisoform.workflow.registry import (
    STAGE_DEFINITIONS,
    StageDefinition,
    get_stage_definition,
    list_stage_definitions,
)
from neuroisoform.workflow.requirements import (
    RequirementGroup,
    RequirementMode,
    StageRequirements,
)


def test_registry_contains_nineteen_stages():
    assert len(list_stage_definitions()) == 19


def test_registry_stage_ids_are_unique():
    stage_ids = [item.stage.stage_id for item in STAGE_DEFINITIONS]
    assert len(stage_ids) == len(set(stage_ids))


def test_all_dependencies_reference_registered_stages():
    stage_ids = {item.stage.stage_id for item in STAGE_DEFINITIONS}
    for definition in STAGE_DEFINITIONS:
        prerequisites = {
            stage_id for group in definition.dependencies.groups for stage_id in group.stage_ids
        }
        assert prerequisites <= stage_ids


def test_registry_lookup_returns_matching_definition():
    definition = get_stage_definition("star_junction_import")
    assert definition.stage.stage_id == "star_junction_import"


def test_registry_lookup_rejects_unknown_stage():
    with pytest.raises(KeyError, match="Unknown workflow stage"):
        get_stage_definition("unknown_stage")


def test_star_import_is_implemented_but_has_no_workflow_executor():
    definition = get_stage_definition("star_junction_import")
    assert definition.implementation_status is ImplementationStatus.IMPLEMENTED
    assert definition.executor_key is None


def test_star_import_has_no_general_input_validation_dependency():
    definition = get_stage_definition("star_junction_import")
    assert definition.dependencies.groups == ()


def test_future_formats_are_not_marked_as_supported():
    for definition in STAGE_DEFINITIONS:
        assert not set(definition.planned_inputs) & set(definition.supported_inputs)


def test_stage_definition_rejects_duplicate_supported_inputs():
    definition = get_stage_definition("star_junction_import")
    with pytest.raises(ValueError, match="unique"):
        StageDefinition(
            stage=definition.stage,
            implementation_status=definition.implementation_status,
            supported_inputs=("STAR_SJ_OUT_TAB", "STAR_SJ_OUT_TAB"),
        )


def test_stage_definition_rejects_empty_supported_input():
    definition = get_stage_definition("star_junction_import")
    with pytest.raises(ValueError, match="must not be empty"):
        StageDefinition(
            stage=definition.stage,
            implementation_status=definition.implementation_status,
            supported_inputs=("",),
        )


def test_stage_definition_defaults_to_empty_dependencies():
    definition = StageDefinition(
        stage=WorkflowStage(stage_id="test_stage", name="Test stage"),
        implementation_status=ImplementationStatus.PLANNED,
    )
    assert definition.dependencies.groups == ()


def test_stage_definition_accepts_explicit_dependencies():
    from neuroisoform.workflow.dependencies import (
        DependencyGroup,
        DependencyMode,
        StageDependencies,
    )

    definition = get_stage_definition("star_junction_import")
    dependencies = StageDependencies(
        (
            DependencyGroup(
                "input_route",
                ("bam_cram_import", "evidence_import"),
                DependencyMode.ANY,
            ),
        )
    )
    updated = StageDefinition(
        stage=definition.stage,
        implementation_status=definition.implementation_status,
        dependencies=dependencies,
    )
    assert updated.dependencies == dependencies


def test_stage_definition_rejects_duplicate_planned_inputs():
    definition = get_stage_definition("star_junction_import")
    with pytest.raises(ValueError, match="Planned input formats must be unique"):
        StageDefinition(
            stage=definition.stage,
            implementation_status=definition.implementation_status,
            planned_inputs=("GTF", "GTF"),
        )


def test_stage_definition_rejects_empty_planned_input():
    definition = get_stage_definition("star_junction_import")
    with pytest.raises(ValueError, match="Planned input formats must not be empty"):
        StageDefinition(
            stage=definition.stage,
            implementation_status=definition.implementation_status,
            planned_inputs=("",),
        )


def test_stage_definition_rejects_overlap_between_input_categories():
    definition = get_stage_definition("star_junction_import")
    with pytest.raises(ValueError, match="both supported and planned"):
        StageDefinition(
            stage=definition.stage,
            implementation_status=definition.implementation_status,
            supported_inputs=("GTF",),
            planned_inputs=("GTF",),
        )


def test_stage_definition_defaults_to_empty_requirements():
    definition = StageDefinition(
        stage=WorkflowStage(stage_id="test_stage", name="Test stage"),
        implementation_status=ImplementationStatus.PLANNED,
    )

    assert definition.requirements == StageRequirements(())


def test_stage_definition_accepts_explicit_requirements():
    requirements = StageRequirements(
        (
            RequirementGroup(
                name="input_evidence",
                capabilities=(Capability("junction_observations"),),
            ),
        )
    )
    definition = StageDefinition(
        stage=WorkflowStage(stage_id="test_stage", name="Test stage"),
        implementation_status=ImplementationStatus.PLANNED,
        requirements=requirements,
    )

    assert definition.requirements == requirements


def test_transcript_structure_and_abundance_analysis_are_separate():
    structure = get_stage_definition("transcript_structure_analysis")
    abundance = get_stage_definition("transcript_abundance_analysis")

    assert {item.name for item in structure.stage.requires} == {"transcript_annotation"}
    assert {item.name for item in abundance.stage.requires} == {"transcript_quantification"}
    assert set(structure.planned_inputs) == {"GTF", "GFF3"}
    assert set(abundance.planned_inputs) == {"SALMON_QUANT", "KALLISTO_QUANT"}


def test_alternative_splicing_does_not_require_quantification():
    definition = get_stage_definition("alternative_splicing")

    assert {item.name for item in definition.stage.requires} == {"junction_observations"}
    prerequisites = {
        stage_id for group in definition.dependencies.groups for stage_id in group.stage_ids
    }
    assert "transcript_abundance_analysis" not in prerequisites


def test_downstream_stages_reference_split_transcript_stages():
    isoform = get_stage_definition("isoform_characterization")
    regulatory = get_stage_definition("regulatory_analysis")

    isoform_prerequisites = {
        stage_id for group in isoform.dependencies.groups for stage_id in group.stage_ids
    }
    regulatory_prerequisites = {
        stage_id for group in regulatory.dependencies.groups for stage_id in group.stage_ids
    }

    assert "transcript_structure_analysis" in isoform_prerequisites
    assert "alternative_splicing" in isoform_prerequisites
    assert regulatory_prerequisites == {"transcript_abundance_analysis"}


def test_quality_control_accepts_any_registered_evidence_import_route():
    definition = get_stage_definition("quality_control")
    assert len(definition.dependencies.groups) == 1

    group = definition.dependencies.groups[0]
    assert group.mode is DependencyMode.ANY
    assert set(group.stage_ids) == {
        "bam_cram_import",
        "annotation_import",
        "transcript_quantification_import",
        "star_junction_import",
        "evidence_import",
    }


def test_bam_junction_extraction_accepts_imported_or_generated_alignments():
    definition = get_stage_definition("bam_junction_extraction")
    assert len(definition.dependencies.groups) == 1

    group = definition.dependencies.groups[0]
    assert group.mode is DependencyMode.ANY
    assert set(group.stage_ids) == {"bam_cram_import", "external_alignment"}


def test_junction_analysis_accepts_star_or_bam_extracted_junctions():
    definition = get_stage_definition("junction_analysis")
    group = definition.dependencies.groups[0]

    assert group.mode is DependencyMode.ANY
    assert set(group.stage_ids) == {
        "star_junction_import",
        "bam_junction_extraction",
    }


def test_every_registered_stage_has_explicit_capability_requirements():
    for definition in STAGE_DEFINITIONS:
        assert definition.requirements.groups, definition.stage.stage_id


def test_reference_validation_accepts_either_reference_input():
    definition = get_stage_definition("reference_validation")
    group = definition.requirements.groups[0]

    assert group.mode is RequirementMode.ANY
    assert {item.name for item in group.capabilities} == {
        "genome_reference",
        "gene_annotation",
    }


def test_alternative_splicing_accepts_either_evidence_route():
    definition = get_stage_definition("alternative_splicing")
    group = definition.requirements.groups[0]

    assert group.mode is RequirementMode.ANY
    assert {item.name for item in group.capabilities} == {
        "junction_observations",
        "transcript_structures",
    }


def test_protein_reference_is_not_mandatory_for_basic_consequences():
    definition = get_stage_definition("protein_consequence")
    required = {
        item.name for group in definition.requirements.groups for item in group.capabilities
    }

    assert "coding_transcript_annotation" in required
    assert "protein_reference" not in required


def test_partial_stage_must_document_implementation_limitations():
    definition = get_stage_definition("evidence_import")

    with pytest.raises(ValueError, match="must document their limitations"):
        replace(definition, implementation_limitations=())


def test_implementation_limitations_must_not_be_empty():
    definition = get_stage_definition("evidence_import")

    with pytest.raises(ValueError, match="must not be empty"):
        replace(definition, implementation_limitations=("",))


def test_implementation_limitations_must_be_unique():
    definition = get_stage_definition("evidence_import")

    with pytest.raises(ValueError, match="must be unique"):
        replace(
            definition,
            implementation_limitations=(
                "Only STAR junction-table formats are currently supported.",
                "Only STAR junction-table formats are currently supported.",
            ),
        )


def test_non_partial_stage_cannot_declare_implementation_limitations():
    definition = get_stage_definition("star_junction_import")

    with pytest.raises(ValueError, match="Only partial implementations"):
        replace(
            definition,
            implementation_limitations=("A limitation.",),
        )


def test_registry_documents_partial_evidence_import_scope():
    definition = get_stage_definition("evidence_import")

    assert definition.implementation_status is ImplementationStatus.PARTIAL
    assert set(definition.supported_inputs) == {
        "STAR_SJ_OUT_TAB",
        "STAR_SJ_OUT_TAB_GZ",
    }
    assert len(definition.implementation_limitations) == 2


def test_input_validation_is_registered_as_planned():
    definition = get_stage_definition("input_validation")

    assert definition.implementation_status is ImplementationStatus.PLANNED
    assert definition.implementation_limitations == ()
