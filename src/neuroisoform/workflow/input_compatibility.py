"""Assess requested input formats against a stage's declared support."""

from collections.abc import Iterable
from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class InputCompatibilityAssessment:
    """Compatibility result for the input formats requested by a stage."""

    assessed: bool
    satisfied: bool
    requested_formats: tuple[str, ...]
    supported_formats: tuple[str, ...]
    planned_formats: tuple[str, ...]
    unsupported_formats: tuple[str, ...]


def _validate_formats(
    formats: Iterable[str],
    label: str,
) -> tuple[str, ...]:
    """Validate format names and preserve their original order."""
    values = tuple(formats)

    if any(not isinstance(item, str) for item in values):
        raise TypeError(f"{label} must contain only strings")

    if any(not item.strip() for item in values):
        raise ValueError(f"{label} must not contain empty format names")

    if len(set(values)) != len(values):
        raise ValueError(f"{label} must not contain duplicate formats")

    return values


def assess_input_compatibility(
    supported_inputs: Iterable[str],
    planned_inputs: Iterable[str],
    requested_input_formats: Iterable[str] = (),
) -> InputCompatibilityAssessment:
    """Assess requested formats without inspecting files or executing stages."""
    supported = _validate_formats(supported_inputs, "Supported inputs")
    planned = _validate_formats(planned_inputs, "Planned inputs")
    requested = _validate_formats(
        requested_input_formats,
        "Requested input formats",
    )

    if set(supported) & set(planned):
        raise ValueError("Input formats cannot be both supported and planned")

    supported_set = set(supported)
    planned_set = set(planned)

    supported_requested = tuple(item for item in requested if item in supported_set)
    planned_requested = tuple(item for item in requested if item in planned_set)
    unsupported_requested = tuple(
        item for item in requested if item not in supported_set and item not in planned_set
    )

    return InputCompatibilityAssessment(
        assessed=bool(requested),
        satisfied=not planned_requested and not unsupported_requested,
        requested_formats=requested,
        supported_formats=supported_requested,
        planned_formats=planned_requested,
        unsupported_formats=unsupported_requested,
    )
