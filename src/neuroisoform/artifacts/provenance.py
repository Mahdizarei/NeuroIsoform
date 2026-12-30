"""Immutable operation-level artifact provenance records."""

import math
from collections.abc import Mapping
from dataclasses import dataclass
from datetime import datetime
from enum import StrEnum
from types import MappingProxyType


class ProvenanceStatus(StrEnum):
    """Terminal outcome of a provenance-recorded operation."""

    COMPLETED = "completed"
    PARTIAL = "partial"
    FAILED = "failed"


def _freeze_json_value(value: object, path: str = "metadata") -> object:
    """Validate and recursively freeze a JSON-compatible value."""

    if value is None or isinstance(value, (str, bool, int)):
        return value

    if isinstance(value, float):
        if not math.isfinite(value):
            raise ValueError(f"{path} contains a non-finite number")
        return value

    if isinstance(value, Mapping):
        frozen = {}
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


def _freeze_string_tuple(value: object, field_name: str) -> tuple[str, ...]:
    """Validate and defensively copy a sequence of nonempty strings."""

    if not isinstance(value, (tuple, list)):
        raise TypeError(f"{field_name} must be a tuple or list of strings")

    result = tuple(value)

    for index, item in enumerate(result):
        if not isinstance(item, str):
            raise TypeError(f"{field_name}[{index}] must be a string")
        if not item.strip():
            raise ValueError(f"{field_name}[{index}] must not be empty")

    return result


def _validate_timestamp(value: object, field_name: str) -> datetime:
    """Require a timezone-aware datetime."""

    if not isinstance(value, datetime):
        raise TypeError(f"{field_name} must be a datetime")

    if value.tzinfo is None or value.utcoffset() is None:
        raise ValueError(f"{field_name} must be timezone-aware")

    return value


@dataclass(frozen=True, slots=True)
class ProvenanceRecord:
    """Immutable record describing how output artifacts were produced."""

    provenance_id: str
    execution_id: str | None
    stage_id: str
    input_artifact_ids: tuple[str, ...]
    output_artifact_ids: tuple[str, ...]
    software_versions: Mapping[str, object]
    parameters: Mapping[str, object]
    reference_metadata: Mapping[str, object]
    started_at: datetime
    completed_at: datetime
    status: ProvenanceStatus
    warnings: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        for field_name in ("provenance_id", "stage_id"):
            value = getattr(self, field_name)
            if not isinstance(value, str):
                raise TypeError(f"{field_name} must be a string")
            if not value.strip():
                raise ValueError(f"{field_name} must not be empty")

        if self.execution_id is not None:
            if not isinstance(self.execution_id, str):
                raise TypeError("execution_id must be a string or None")
            if not self.execution_id.strip():
                raise ValueError("execution_id must not be empty")

        object.__setattr__(
            self,
            "input_artifact_ids",
            _freeze_string_tuple(self.input_artifact_ids, "input_artifact_ids"),
        )
        object.__setattr__(
            self,
            "output_artifact_ids",
            _freeze_string_tuple(self.output_artifact_ids, "output_artifact_ids"),
        )
        object.__setattr__(
            self,
            "warnings",
            _freeze_string_tuple(self.warnings, "warnings"),
        )

        if not isinstance(self.status, ProvenanceStatus):
            raise TypeError("status must be a ProvenanceStatus value")

        for field_name in (
            "software_versions",
            "parameters",
            "reference_metadata",
        ):
            value = getattr(self, field_name)
            if not isinstance(value, Mapping):
                raise TypeError(f"{field_name} must be a mapping")

            frozen = _freeze_json_value(value, field_name)
            object.__setattr__(self, field_name, frozen)

        started_at = _validate_timestamp(self.started_at, "started_at")
        completed_at = _validate_timestamp(self.completed_at, "completed_at")

        if completed_at < started_at:
            raise ValueError("completed_at must not be earlier than started_at")
