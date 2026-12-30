"""Immutable, format-independent summaries of scientific evidence."""

from __future__ import annotations

import math
from collections.abc import Mapping
from dataclasses import dataclass, field
from datetime import datetime
from enum import StrEnum
from types import MappingProxyType


class EvidenceCategory(StrEnum):
    """Broad classification of the scientific evidence represented."""

    SEQUENCE = "sequence"
    ALIGNMENT = "alignment"
    JUNCTION = "junction"
    TRANSCRIPT_STRUCTURE = "transcript_structure"
    TRANSCRIPT_QUANTIFICATION = "transcript_quantification"
    EXPRESSION = "expression"
    DIFFERENTIAL_SPLICING = "differential_splicing"
    ANNOTATION = "annotation"
    COMPARATIVE = "comparative"
    PREDICTION = "prediction"
    EXPERIMENTAL_VALIDATION = "experimental_validation"


class EvidenceCompleteness(StrEnum):
    """Declared completeness of the represented evidence."""

    COMPLETE = "complete"
    PARTIAL = "partial"
    UNKNOWN = "unknown"


class EvidenceSampleScope(StrEnum):
    """Whether evidence is associated with samples."""

    SAMPLE_ASSOCIATED = "sample_associated"
    SAMPLE_INDEPENDENT = "sample_independent"


def _validate_nonempty_string(value: object, field_name: str) -> str:
    """Require a nonempty string without changing its declared value."""

    if not isinstance(value, str):
        raise TypeError(f"{field_name} must be a string")
    if not value.strip():
        raise ValueError(f"{field_name} must not be empty")
    return value


def _freeze_string_tuple(value: object, field_name: str) -> tuple[str, ...]:
    """Validate and defensively copy a sequence of unique nonempty strings."""

    if not isinstance(value, (tuple, list)):
        raise TypeError(f"{field_name} must be a tuple or list of strings")

    result = tuple(
        _validate_nonempty_string(item, f"{field_name}[{index}]")
        for index, item in enumerate(value)
    )

    if len(result) != len(set(result)):
        raise ValueError(f"{field_name} must not contain duplicate values")

    return result


def _freeze_json_value(value: object, path: str) -> object:
    """Validate and recursively freeze a JSON-compatible value."""

    if value is None or isinstance(value, (str, bool, int)):
        return value

    if isinstance(value, float):
        if not math.isfinite(value):
            raise ValueError(f"{path} contains a non-finite number")
        return value

    if isinstance(value, Mapping):
        frozen: dict[str, object] = {}
        for key, item in value.items():
            if not isinstance(key, str):
                raise TypeError(f"{path} contains a non-string mapping key")
            frozen[key] = _freeze_json_value(item, f"{path}.{key}")
        return MappingProxyType(frozen)

    if isinstance(value, (list, tuple)):
        return tuple(
            _freeze_json_value(item, f"{path}[{index}]") for index, item in enumerate(value)
        )

    raise TypeError(f"{path} contains a non-JSON-compatible value")


def _freeze_mapping(value: object, field_name: str) -> Mapping[str, object]:
    """Validate and freeze a mapping of JSON-compatible values."""

    if not isinstance(value, Mapping):
        raise TypeError(f"{field_name} must be a mapping")

    frozen = _freeze_json_value(value, field_name)
    assert isinstance(frozen, Mapping)
    return frozen


def _validate_timestamp(value: object, field_name: str) -> datetime:
    """Require a timezone-aware datetime."""

    if not isinstance(value, datetime):
        raise TypeError(f"{field_name} must be a datetime")

    if value.tzinfo is None or value.utcoffset() is None:
        raise ValueError(f"{field_name} must be timezone-aware")

    return value


@dataclass(frozen=True, slots=True)
class EvidenceSummary:
    """Immutable description of scientific evidence linked to source artifacts.

    This model records declared evidence and context. It does not inspect
    artifacts, infer missing metadata, or establish biological validity.
    Cross-model references are validated by services or repositories.
    """

    summary_id: str
    summary_version: str
    schema_version: str
    created_at: datetime
    evidence_type: str
    evidence_category: EvidenceCategory
    description: str
    sample_scope: EvidenceSampleScope
    artifact_ids: tuple[str, ...]
    organism_id: str | None = None
    genome_assembly: str | None = None
    annotation_release: str | None = None
    reference_artifact_ids: tuple[str, ...] = ()
    sample_ids: tuple[str, ...] = ()
    method_id: str | None = None
    method_version: str | None = None
    software_name: str | None = None
    software_version: str | None = None
    parameters: Mapping[str, object] = field(default_factory=dict)
    reference_metadata: Mapping[str, object] = field(default_factory=dict)
    provenance_ids: tuple[str, ...] = ()
    completeness: EvidenceCompleteness = EvidenceCompleteness.UNKNOWN
    limitations: tuple[str, ...] = ()
    warnings: tuple[str, ...] = ()
    metadata: Mapping[str, object] = field(default_factory=dict)

    def __post_init__(self) -> None:
        for field_name in (
            "summary_id",
            "summary_version",
            "schema_version",
            "evidence_type",
            "description",
        ):
            _validate_nonempty_string(getattr(self, field_name), field_name)

        _validate_timestamp(self.created_at, "created_at")

        if not isinstance(self.evidence_category, EvidenceCategory):
            raise TypeError("evidence_category must be an EvidenceCategory value")

        if not isinstance(self.completeness, EvidenceCompleteness):
            raise TypeError("completeness must be an EvidenceCompleteness value")

        if not isinstance(self.sample_scope, EvidenceSampleScope):
            raise TypeError("sample_scope must be an EvidenceSampleScope value")

        for field_name in (
            "organism_id",
            "genome_assembly",
            "annotation_release",
            "method_id",
            "method_version",
            "software_name",
            "software_version",
        ):
            value = getattr(self, field_name)
            if value is not None:
                _validate_nonempty_string(value, field_name)

        for field_name in (
            "artifact_ids",
            "reference_artifact_ids",
            "sample_ids",
            "provenance_ids",
            "limitations",
            "warnings",
        ):
            object.__setattr__(
                self,
                field_name,
                _freeze_string_tuple(getattr(self, field_name), field_name),
            )

        if not self.artifact_ids:
            raise ValueError("artifact_ids must contain at least one artifact ID")

        if self.sample_scope is EvidenceSampleScope.SAMPLE_ASSOCIATED:
            if not self.sample_ids:
                raise ValueError("SAMPLE_ASSOCIATED evidence requires at least one sample ID")
        elif self.sample_ids:
            raise ValueError("SAMPLE_INDEPENDENT evidence must not contain sample IDs")

        for field_name in ("parameters", "reference_metadata", "metadata"):
            object.__setattr__(
                self,
                field_name,
                _freeze_mapping(getattr(self, field_name), field_name),
            )
