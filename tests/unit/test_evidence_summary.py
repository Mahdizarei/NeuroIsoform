from datetime import UTC, datetime

import pytest

from neuroisoform.evidence import (
    EvidenceCategory,
    EvidenceCompleteness,
    EvidenceSampleScope,
    EvidenceSummary,
)


def make_summary(**overrides):
    values = {
        "summary_id": "summary_001",
        "summary_version": "1.0.0",
        "schema_version": "1.0.0",
        "created_at": datetime(2026, 12, 22, tzinfo=UTC),
        "evidence_type": "star_splice_junction_observations",
        "evidence_category": EvidenceCategory.JUNCTION,
        "description": "Read-supported splice junction observations.",
        "sample_scope": EvidenceSampleScope.SAMPLE_ASSOCIATED,
        "artifact_ids": ("artifact_001",),
        "sample_ids": ("sample_001",),
    }
    values.update(overrides)
    return EvidenceSummary(**values)


def test_summary_preserves_declared_identity_and_context():
    summary = make_summary(
        organism_id="NCBITaxon:9606",
        genome_assembly="GRCh38",
        annotation_release="Ensembl_99",
        provenance_ids=("provenance_001",),
    )

    assert summary.summary_id == "summary_001"
    assert summary.summary_version == "1.0.0"
    assert summary.evidence_type == "star_splice_junction_observations"
    assert summary.organism_id == "NCBITaxon:9606"
    assert summary.genome_assembly == "GRCh38"
    assert summary.sample_ids == ("sample_001",)


def test_summary_supports_explicit_sample_independent_evidence():
    summary = make_summary(
        sample_scope=EvidenceSampleScope.SAMPLE_INDEPENDENT,
        sample_ids=(),
    )

    assert summary.sample_scope is EvidenceSampleScope.SAMPLE_INDEPENDENT
    assert summary.sample_ids == ()


def test_sample_associated_summary_requires_sample_ids():
    with pytest.raises(ValueError, match="requires at least one sample ID"):
        make_summary(sample_ids=())


def test_sample_independent_summary_rejects_sample_ids():
    with pytest.raises(ValueError, match="must not contain sample IDs"):
        make_summary(sample_scope=EvidenceSampleScope.SAMPLE_INDEPENDENT)


def test_summary_requires_at_least_one_artifact():
    with pytest.raises(ValueError, match="at least one artifact ID"):
        make_summary(artifact_ids=())


def test_summary_rejects_duplicate_artifact_ids():
    with pytest.raises(ValueError, match="duplicate"):
        make_summary(artifact_ids=("artifact_001", "artifact_001"))


def test_summary_rejects_duplicate_sample_ids():
    with pytest.raises(ValueError, match="duplicate"):
        make_summary(sample_ids=("sample_001", "sample_001"))


def test_summary_rejects_empty_required_strings():
    with pytest.raises(ValueError, match="summary_id must not be empty"):
        make_summary(summary_id="   ")

    with pytest.raises(ValueError, match="evidence_type must not be empty"):
        make_summary(evidence_type="")


def test_summary_rejects_non_string_identifiers():
    with pytest.raises(TypeError, match="artifact_ids"):
        make_summary(artifact_ids=(123,))


def test_summary_rejects_invalid_category_and_completeness():
    with pytest.raises(TypeError, match="evidence_category"):
        make_summary(evidence_category="junction")

    with pytest.raises(TypeError, match="completeness"):
        make_summary(completeness="complete")


def test_summary_rejects_invalid_sample_scope():
    with pytest.raises(TypeError, match="sample_scope"):
        make_summary(sample_scope="sample_associated")


def test_summary_requires_timezone_aware_creation_time():
    with pytest.raises(ValueError, match="timezone-aware"):
        make_summary(created_at=datetime(2026, 12, 22))


def test_summary_rejects_non_datetime_creation_time():
    with pytest.raises(TypeError, match="created_at"):
        make_summary(created_at="2026-12-22T00:00:00Z")


def test_summary_freezes_nested_metadata():
    original = {
        "pipeline": {
            "tools": ["STAR", "samtools"],
            "settings": {"threads": 4},
        }
    }
    summary = make_summary(metadata=original)

    original["pipeline"]["settings"]["threads"] = 99
    original["pipeline"]["tools"].append("other")

    assert summary.metadata["pipeline"]["settings"]["threads"] == 4
    assert summary.metadata["pipeline"]["tools"] == ("STAR", "samtools")


def test_summary_metadata_is_immutable():
    summary = make_summary(metadata={"source": "declared"})

    with pytest.raises(TypeError):
        summary.metadata["source"] = "changed"

    with pytest.raises(TypeError):
        summary.metadata["new"] = "value"


def test_summary_rejects_non_json_metadata():
    with pytest.raises(TypeError, match="non-JSON-compatible"):
        make_summary(metadata={"unsupported": object()})


def test_summary_rejects_non_string_metadata_keys():
    with pytest.raises(TypeError, match="non-string mapping key"):
        make_summary(metadata={1: "invalid"})


def test_summary_rejects_non_finite_metadata_numbers():
    with pytest.raises(ValueError, match="non-finite"):
        make_summary(metadata={"score": float("nan")})


def test_summary_freezes_parameters_and_reference_metadata():
    summary = make_summary(
        parameters={"thresholds": [1, 2, 3]},
        reference_metadata={"assembly": "GRCh38"},
    )

    assert summary.parameters["thresholds"] == (1, 2, 3)
    assert summary.reference_metadata["assembly"] == "GRCh38"


def test_summary_validates_optional_context_strings():
    with pytest.raises(ValueError, match="genome_assembly must not be empty"):
        make_summary(genome_assembly=" ")

    with pytest.raises(TypeError, match="organism_id"):
        make_summary(organism_id=9606)


def test_summary_validates_reference_and_provenance_ids():
    summary = make_summary(
        reference_artifact_ids=("reference_001",),
        provenance_ids=("provenance_001",),
    )

    assert summary.reference_artifact_ids == ("reference_001",)
    assert summary.provenance_ids == ("provenance_001",)

    with pytest.raises(ValueError, match="duplicate"):
        make_summary(provenance_ids=("p1", "p1"))


def test_summary_freezes_limitations_and_warnings():
    summary = make_summary(
        limitations=["No donor-level replication."],
        warnings=["Annotation release was caller-declared."],
    )

    assert summary.limitations == ("No donor-level replication.",)
    assert summary.warnings == ("Annotation release was caller-declared.",)


def test_summary_completeness_is_independent_of_artifact_integrity():
    summary = make_summary(completeness=EvidenceCompleteness.PARTIAL)

    assert summary.completeness is EvidenceCompleteness.PARTIAL
    # Artifact integrity is not represented or inferred by this model.


def test_summary_is_immutable():
    summary = make_summary()

    with pytest.raises(AttributeError):
        summary.summary_id = "changed"
