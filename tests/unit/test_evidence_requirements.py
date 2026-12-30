from datetime import UTC, datetime

import pytest

from neuroisoform.evidence import (
    AnnotationReleaseConstraint,
    CompletenessConstraint,
    ConstraintMode,
    EvidenceCategory,
    EvidenceCompleteness,
    EvidenceRequirement,
    EvidenceSampleScope,
    GenomeAssemblyConstraint,
    MetadataConstraint,
    OrganismConstraint,
    RequirementRole,
    SampleAssociationConstraint,
)


def make_requirement(**overrides):
    values = {
        "requirement_id": "requirement_001",
        "requirement_version": "1.0.0",
        "schema_version": "1.0.0",
        "created_at": datetime(2026, 12, 22, tzinfo=UTC),
        "evidence_type": "splice_junction_observations",
        "description": "Requires read-supported splice junction evidence.",
    }
    values.update(overrides)
    return EvidenceRequirement(**values)


def test_requirement_defaults_to_mandatory():
    requirement = make_requirement()

    assert requirement.role is RequirementRole.MANDATORY
    assert requirement.alternative_group_id is None


def test_requirement_preserves_identity_and_version():
    requirement = make_requirement(
        requirement_id="junction_support",
        requirement_version="2.1.0",
    )

    assert requirement.requirement_id == "junction_support"
    assert requirement.requirement_version == "2.1.0"


def test_requirement_supports_optional_role():
    requirement = make_requirement(role=RequirementRole.OPTIONAL)

    assert requirement.role is RequirementRole.OPTIONAL


def test_alternative_requirement_requires_group_identity():
    with pytest.raises(ValueError, match="require alternative_group_id"):
        make_requirement(role=RequirementRole.ALTERNATIVE)


def test_alternative_requirement_accepts_group_identity():
    requirement = make_requirement(
        role=RequirementRole.ALTERNATIVE,
        alternative_group_id="junction_evidence_options",
    )

    assert requirement.alternative_group_id == "junction_evidence_options"


def test_non_alternative_requirement_rejects_group_identity():
    with pytest.raises(ValueError, match="only valid for ALTERNATIVE"):
        make_requirement(alternative_group_id="group_1")


@pytest.mark.parametrize(
    "field",
    ["requirement_id", "requirement_version", "schema_version", "evidence_type", "description"],
)
def test_requirement_rejects_empty_required_strings(field):
    with pytest.raises(ValueError):
        make_requirement(**{field: "  "})


def test_requirement_rejects_non_string_identity():
    with pytest.raises(TypeError, match="requirement_id"):
        make_requirement(requirement_id=123)


def test_requirement_requires_timezone_aware_timestamp():
    with pytest.raises(ValueError, match="timezone-aware"):
        make_requirement(created_at=datetime(2026, 12, 22))


def test_requirement_rejects_invalid_role():
    with pytest.raises(TypeError, match="RequirementRole"):
        make_requirement(role="mandatory")


def test_requirement_freezes_evidence_categories():
    categories = [EvidenceCategory.JUNCTION, EvidenceCategory.ALIGNMENT]
    requirement = make_requirement(evidence_categories=categories)
    categories.append(EvidenceCategory.EXPRESSION)

    assert requirement.evidence_categories == (
        EvidenceCategory.JUNCTION,
        EvidenceCategory.ALIGNMENT,
    )


def test_requirement_rejects_duplicate_categories():
    with pytest.raises(ValueError, match="duplicates"):
        make_requirement(evidence_categories=(EvidenceCategory.JUNCTION, EvidenceCategory.JUNCTION))


def test_requirement_rejects_invalid_category_values():
    with pytest.raises(TypeError, match="EvidenceCategory"):
        make_requirement(evidence_categories=("junction",))


@pytest.mark.parametrize(
    ("constraint", "expected_value"),
    [
        (OrganismConstraint("NCBITaxon:9606"), "NCBITaxon:9606"),
        (GenomeAssemblyConstraint("GRCh38"), "GRCh38"),
        (AnnotationReleaseConstraint("Ensembl_99"), "Ensembl_99"),
    ],
)
def test_string_constraints_preserve_values(constraint, expected_value):
    if isinstance(constraint, OrganismConstraint):
        actual_value = constraint.organism_id
    elif isinstance(constraint, GenomeAssemblyConstraint):
        actual_value = constraint.genome_assembly
    elif isinstance(constraint, AnnotationReleaseConstraint):
        actual_value = constraint.annotation_release
    else:
        pytest.fail(f"Unexpected constraint type: {type(constraint).__name__}")

    assert actual_value == expected_value


@pytest.mark.parametrize(
    "constraint_class",
    [
        OrganismConstraint,
        GenomeAssemblyConstraint,
        AnnotationReleaseConstraint,
    ],
)
def test_string_constraints_reject_empty_values(constraint_class):
    with pytest.raises(ValueError):
        constraint_class(" ")


def test_constraints_default_to_required_mode():
    assert OrganismConstraint("NCBITaxon:9606").mode is ConstraintMode.REQUIRED
    assert GenomeAssemblyConstraint("GRCh38").mode is ConstraintMode.REQUIRED
    assert AnnotationReleaseConstraint("Ensembl_99").mode is ConstraintMode.REQUIRED


def test_optional_constraint_mode_is_independent_of_requirement_role():
    requirement = make_requirement(
        role=RequirementRole.MANDATORY,
        organism_constraint=OrganismConstraint(
            "NCBITaxon:9606",
            mode=ConstraintMode.OPTIONAL,
        ),
    )

    assert requirement.role is RequirementRole.MANDATORY
    assert requirement.organism_constraint.mode is ConstraintMode.OPTIONAL


def test_constraint_rejects_invalid_mode():
    with pytest.raises(TypeError, match="ConstraintMode"):
        OrganismConstraint("NCBITaxon:9606", mode="required")


def test_sample_association_constraint_supports_associated_samples():
    constraint = SampleAssociationConstraint(
        sample_scope=EvidenceSampleScope.SAMPLE_ASSOCIATED,
        required_sample_ids=["sample_1", "sample_2"],
    )

    assert constraint.required_sample_ids == ("sample_1", "sample_2")


def test_sample_association_constraint_supports_any_associated_sample():
    constraint = SampleAssociationConstraint(
        sample_scope=EvidenceSampleScope.SAMPLE_ASSOCIATED,
    )

    assert constraint.required_sample_ids == ()


def test_sample_independent_constraint_has_no_sample_ids():
    constraint = SampleAssociationConstraint(
        sample_scope=EvidenceSampleScope.SAMPLE_INDEPENDENT,
    )

    assert constraint.sample_scope is EvidenceSampleScope.SAMPLE_INDEPENDENT


def test_sample_independent_constraint_rejects_sample_ids():
    with pytest.raises(ValueError, match="must not specify sample IDs"):
        SampleAssociationConstraint(
            sample_scope=EvidenceSampleScope.SAMPLE_INDEPENDENT,
            required_sample_ids=("sample_1",),
        )


def test_sample_constraint_rejects_invalid_scope():
    with pytest.raises(TypeError, match="EvidenceSampleScope"):
        SampleAssociationConstraint(sample_scope="sample_associated")


def test_sample_constraint_rejects_duplicate_ids():
    with pytest.raises(ValueError, match="duplicates"):
        SampleAssociationConstraint(
            sample_scope=EvidenceSampleScope.SAMPLE_ASSOCIATED,
            required_sample_ids=("sample_1", "sample_1"),
        )


def test_completeness_constraint_accepts_complete_or_partial():
    assert CompletenessConstraint(EvidenceCompleteness.COMPLETE)
    assert CompletenessConstraint(EvidenceCompleteness.PARTIAL)


def test_completeness_constraint_rejects_unknown_minimum():
    with pytest.raises(ValueError, match="cannot be UNKNOWN"):
        CompletenessConstraint(EvidenceCompleteness.UNKNOWN)


def test_completeness_constraint_rejects_invalid_type():
    with pytest.raises(TypeError, match="EvidenceCompleteness"):
        CompletenessConstraint("complete")


def test_metadata_constraint_freezes_nested_expected_value():
    expected = {"pipeline": {"tools": ["STAR", "samtools"]}}
    constraint = MetadataConstraint("analysis.pipeline", expected)

    expected["pipeline"]["tools"].append("other")

    assert constraint.expected_value["pipeline"]["tools"] == ("STAR", "samtools")


def test_metadata_constraint_rejects_empty_key():
    with pytest.raises(ValueError, match="metadata_key"):
        MetadataConstraint("", "value")


def test_metadata_constraint_rejects_non_json_expected_value():
    with pytest.raises(TypeError, match="non-JSON-compatible"):
        MetadataConstraint("key", object())


def test_metadata_constraint_rejects_non_finite_number():
    with pytest.raises(ValueError, match="non-finite"):
        MetadataConstraint("score", float("inf"))


def test_requirement_accepts_all_typed_constraints():
    requirement = make_requirement(
        evidence_categories=(EvidenceCategory.JUNCTION,),
        organism_constraint=OrganismConstraint("NCBITaxon:9606"),
        genome_assembly_constraint=GenomeAssemblyConstraint("GRCh38"),
        annotation_release_constraint=AnnotationReleaseConstraint("Ensembl_99"),
        sample_association_constraint=SampleAssociationConstraint(
            EvidenceSampleScope.SAMPLE_ASSOCIATED,
            ("sample_1",),
        ),
        completeness_constraint=CompletenessConstraint(EvidenceCompleteness.COMPLETE),
        metadata_constraints=(MetadataConstraint("assay", "RNA-seq"),),
        required_provenance_fields=("tool_name", "tool_version"),
    )

    assert requirement.organism_constraint.organism_id == "NCBITaxon:9606"
    assert requirement.genome_assembly_constraint.genome_assembly == "GRCh38"
    assert requirement.annotation_release_constraint.annotation_release == "Ensembl_99"
    assert requirement.sample_association_constraint.required_sample_ids == ("sample_1",)
    assert requirement.completeness_constraint.minimum_completeness is EvidenceCompleteness.COMPLETE
    assert requirement.metadata_constraints[0].expected_value == "RNA-seq"


def test_requirement_rejects_wrong_constraint_type():
    with pytest.raises(TypeError, match="organism_constraint"):
        make_requirement(organism_constraint="NCBITaxon:9606")


def test_requirement_rejects_duplicate_metadata_constraint_keys():
    with pytest.raises(ValueError, match="unique metadata keys"):
        make_requirement(
            metadata_constraints=(
                MetadataConstraint("assay", "RNA-seq"),
                MetadataConstraint("assay", "long-read"),
            )
        )


def test_requirement_freezes_provenance_fields_and_limitations():
    provenance = ["tool_name", "tool_version"]
    limitations = ["No donor-level replication."]
    requirement = make_requirement(
        required_provenance_fields=provenance,
        limitations=limitations,
    )

    provenance.append("source_file")
    limitations.append("Changed")

    assert requirement.required_provenance_fields == ("tool_name", "tool_version")
    assert requirement.limitations == ("No donor-level replication.",)


def test_requirement_rejects_duplicate_provenance_fields():
    with pytest.raises(ValueError, match="duplicates"):
        make_requirement(required_provenance_fields=("tool_version", "tool_version"))


def test_requirement_metadata_is_recursively_immutable():
    original = {"configuration": {"tools": ["STAR"], "threads": 4}}
    requirement = make_requirement(metadata=original)

    original["configuration"]["threads"] = 12
    original["configuration"]["tools"].append("other")

    assert requirement.metadata["configuration"]["threads"] == 4
    assert requirement.metadata["configuration"]["tools"] == ("STAR",)


def test_requirement_metadata_mapping_is_immutable():
    requirement = make_requirement(metadata={"source": "declared"})

    with pytest.raises(TypeError):
        requirement.metadata["source"] = "changed"


def test_requirement_rejects_non_mapping_metadata():
    with pytest.raises(TypeError, match="metadata must be a mapping"):
        make_requirement(metadata=["not", "a", "mapping"])


def test_requirement_is_immutable():
    requirement = make_requirement()

    with pytest.raises(AttributeError):
        requirement.requirement_id = "changed"
