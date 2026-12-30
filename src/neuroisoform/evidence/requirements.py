"""Immutable evidence requirements and typed context constraints."""

from __future__ import annotations

import math
from collections.abc import Mapping
from dataclasses import dataclass, field
from datetime import datetime
from enum import StrEnum
from types import MappingProxyType

from neuroisoform.evidence.summary import (
    EvidenceCategory,
    EvidenceCompleteness,
    EvidenceSampleScope,
)


class RequirementRole(StrEnum):
    """Role of an evidence obligation in a future requirement group."""

    MANDATORY = "mandatory"
    OPTIONAL = "optional"
    ALTERNATIVE = "alternative"


class ConstraintMode(StrEnum):
    """Strictness of an individual evidence constraint."""

    REQUIRED = "required"
    OPTIONAL = "optional"


def _nonempty_string(value: object, name: str) -> str:
    if not isinstance(value, str):
        raise TypeError(f"{name} must be a string")
    if not value.strip():
        raise ValueError(f"{name} must not be empty")
    return value


def _freeze_strings(value: object, name: str) -> tuple[str, ...]:
    if not isinstance(value, (tuple, list)):
        raise TypeError(f"{name} must be a tuple or list")

    result = tuple(_nonempty_string(item, f"{name}[{index}]") for index, item in enumerate(value))
    if len(result) != len(set(result)):
        raise ValueError(f"{name} must not contain duplicates")
    return result


def _freeze_json(value: object, path: str) -> object:
    if value is None or isinstance(value, (str, bool, int)):
        return value
    if isinstance(value, float):
        if not math.isfinite(value):
            raise ValueError(f"{path} contains a non-finite number")
        return value
    if isinstance(value, Mapping):
        result: dict[str, object] = {}
        for key, item in value.items():
            if not isinstance(key, str):
                raise TypeError(f"{path} contains a non-string mapping key")
            result[key] = _freeze_json(item, f"{path}.{key}")
        return MappingProxyType(result)
    if isinstance(value, (tuple, list)):
        return tuple(_freeze_json(item, f"{path}[{index}]") for index, item in enumerate(value))
    raise TypeError(f"{path} contains a non-JSON-compatible value")


def _validate_mode(mode: object) -> None:
    if not isinstance(mode, ConstraintMode):
        raise TypeError("mode must be a ConstraintMode value")


def _validate_optional_string(value: object, name: str) -> None:
    if value is not None:
        _nonempty_string(value, name)


def _validate_timestamp(value: object) -> None:
    if not isinstance(value, datetime):
        raise TypeError("created_at must be a datetime")
    if value.tzinfo is None or value.utcoffset() is None:
        raise ValueError("created_at must be timezone-aware")


@dataclass(frozen=True, slots=True)
class OrganismConstraint:
    """Constraint on the declared organism identity."""

    organism_id: str
    mode: ConstraintMode = ConstraintMode.REQUIRED

    def __post_init__(self) -> None:
        _nonempty_string(self.organism_id, "organism_id")
        _validate_mode(self.mode)


@dataclass(frozen=True, slots=True)
class GenomeAssemblyConstraint:
    """Constraint on the declared genome assembly."""

    genome_assembly: str
    mode: ConstraintMode = ConstraintMode.REQUIRED

    def __post_init__(self) -> None:
        _nonempty_string(self.genome_assembly, "genome_assembly")
        _validate_mode(self.mode)


@dataclass(frozen=True, slots=True)
class AnnotationReleaseConstraint:
    """Constraint on the declared annotation release."""

    annotation_release: str
    mode: ConstraintMode = ConstraintMode.REQUIRED

    def __post_init__(self) -> None:
        _nonempty_string(self.annotation_release, "annotation_release")
        _validate_mode(self.mode)


@dataclass(frozen=True, slots=True)
class SampleAssociationConstraint:
    """Constraint on sample association and, optionally, sample identities."""

    sample_scope: EvidenceSampleScope
    required_sample_ids: tuple[str, ...] = ()
    mode: ConstraintMode = ConstraintMode.REQUIRED

    def __post_init__(self) -> None:
        if not isinstance(self.sample_scope, EvidenceSampleScope):
            raise TypeError("sample_scope must be an EvidenceSampleScope value")
        _validate_mode(self.mode)
        object.__setattr__(
            self,
            "required_sample_ids",
            _freeze_strings(self.required_sample_ids, "required_sample_ids"),
        )
        if self.sample_scope is EvidenceSampleScope.SAMPLE_INDEPENDENT and self.required_sample_ids:
            raise ValueError("SAMPLE_INDEPENDENT constraints must not specify sample IDs")


@dataclass(frozen=True, slots=True)
class CompletenessConstraint:
    """Minimum declared evidence completeness."""

    minimum_completeness: EvidenceCompleteness
    mode: ConstraintMode = ConstraintMode.REQUIRED

    def __post_init__(self) -> None:
        if not isinstance(self.minimum_completeness, EvidenceCompleteness):
            raise TypeError("minimum_completeness must be an EvidenceCompleteness value")
        if self.minimum_completeness is EvidenceCompleteness.UNKNOWN:
            raise ValueError("minimum_completeness cannot be UNKNOWN")
        _validate_mode(self.mode)


@dataclass(frozen=True, slots=True)
class MetadataConstraint:
    """Constraint on an explicitly named metadata value."""

    metadata_key: str
    expected_value: object
    mode: ConstraintMode = ConstraintMode.REQUIRED

    def __post_init__(self) -> None:
        _nonempty_string(self.metadata_key, "metadata_key")
        _validate_mode(self.mode)
        object.__setattr__(
            self,
            "expected_value",
            _freeze_json(self.expected_value, "expected_value"),
        )


@dataclass(frozen=True, slots=True)
class EvidenceRequirement:
    """Immutable, versioned declaration of one evidence obligation.

    This model declares what evidence is needed. It does not discover,
    inspect, compare, assess, or aggregate evidence.
    """

    requirement_id: str
    requirement_version: str
    schema_version: str
    created_at: datetime
    evidence_type: str
    description: str
    role: RequirementRole = RequirementRole.MANDATORY
    evidence_categories: tuple[EvidenceCategory, ...] = ()
    organism_constraint: OrganismConstraint | None = None
    genome_assembly_constraint: GenomeAssemblyConstraint | None = None
    annotation_release_constraint: AnnotationReleaseConstraint | None = None
    sample_association_constraint: SampleAssociationConstraint | None = None
    completeness_constraint: CompletenessConstraint | None = None
    metadata_constraints: tuple[MetadataConstraint, ...] = ()
    required_provenance_fields: tuple[str, ...] = ()
    alternative_group_id: str | None = None
    limitations: tuple[str, ...] = ()
    metadata: Mapping[str, object] = field(default_factory=dict)

    def __post_init__(self) -> None:
        for name in (
            "requirement_id",
            "requirement_version",
            "schema_version",
            "evidence_type",
            "description",
        ):
            _nonempty_string(getattr(self, name), name)

        _validate_timestamp(self.created_at)

        if not isinstance(self.role, RequirementRole):
            raise TypeError("role must be a RequirementRole value")

        _validate_optional_string(self.alternative_group_id, "alternative_group_id")

        if self.role is RequirementRole.ALTERNATIVE:
            if self.alternative_group_id is None:
                raise ValueError("ALTERNATIVE requirements require alternative_group_id")
        elif self.alternative_group_id is not None:
            raise ValueError("alternative_group_id is only valid for ALTERNATIVE requirements")

        categories = self.evidence_categories
        if not isinstance(categories, (tuple, list)):
            raise TypeError("evidence_categories must be a tuple or list")
        categories = tuple(categories)
        if any(not isinstance(item, EvidenceCategory) for item in categories):
            raise TypeError("evidence_categories must contain EvidenceCategory values")
        if len(categories) != len(set(categories)):
            raise ValueError("evidence_categories must not contain duplicates")
        object.__setattr__(self, "evidence_categories", categories)

        constraint_fields = (
            ("organism_constraint", OrganismConstraint),
            ("genome_assembly_constraint", GenomeAssemblyConstraint),
            ("annotation_release_constraint", AnnotationReleaseConstraint),
            ("sample_association_constraint", SampleAssociationConstraint),
            ("completeness_constraint", CompletenessConstraint),
        )
        for name, expected_type in constraint_fields:
            value = getattr(self, name)
            if value is not None and not isinstance(value, expected_type):
                raise TypeError(f"{name} must be a {expected_type.__name__} or None")

        if not isinstance(self.metadata_constraints, (tuple, list)):
            raise TypeError("metadata_constraints must be a tuple or list")
        metadata_constraints = tuple(self.metadata_constraints)
        if any(not isinstance(item, MetadataConstraint) for item in metadata_constraints):
            raise TypeError("metadata_constraints must contain MetadataConstraint values")
        keys = [item.metadata_key for item in metadata_constraints]
        if len(keys) != len(set(keys)):
            raise ValueError("metadata_constraints must have unique metadata keys")
        object.__setattr__(self, "metadata_constraints", metadata_constraints)

        object.__setattr__(
            self,
            "required_provenance_fields",
            _freeze_strings(
                self.required_provenance_fields,
                "required_provenance_fields",
            ),
        )
        object.__setattr__(
            self,
            "limitations",
            _freeze_strings(self.limitations, "limitations"),
        )

        if not isinstance(self.metadata, Mapping):
            raise TypeError("metadata must be a mapping")
        frozen_metadata = _freeze_json(self.metadata, "metadata")
        assert isinstance(frozen_metadata, Mapping)
        object.__setattr__(self, "metadata", frozen_metadata)
