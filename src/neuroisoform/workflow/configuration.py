"""Validated configuration for researcher-controlled workflow proposals."""

import json
from dataclasses import dataclass
from pathlib import Path

from neuroisoform.workflow.registry import STAGE_DEFINITIONS

_REQUIRED_KEYS = {
    "schema_version",
    "selected_stages",
    "available_capabilities",
    "input_formats",
}


def _validate_string_tuple(name: str, values: tuple[str, ...], *, allow_empty: bool) -> None:
    if not isinstance(values, tuple):
        raise ValueError(f"'{name}' must be an array of strings")
    if not allow_empty and not values:
        raise ValueError(f"'{name}' must contain at least one item")
    if any(not isinstance(value, str) or not value or value != value.strip() for value in values):
        raise ValueError(f"Every item in '{name}' must be a non-empty trimmed string")
    if len(values) != len(set(values)):
        raise ValueError(f"Duplicate entries are not allowed in '{name}'")


@dataclass(frozen=True, slots=True)
class WorkflowProposalConfig:
    """Immutable, validated input for a workflow proposal."""

    schema_version: str
    selected_stages: tuple[str, ...]
    available_capabilities: tuple[str, ...]
    input_formats: tuple[str, ...]

    def __post_init__(self) -> None:
        if self.schema_version != "1.0":
            raise ValueError("Unsupported workflow configuration schema_version; expected '1.0'")

        _validate_string_tuple("selected_stages", self.selected_stages, allow_empty=False)
        _validate_string_tuple(
            "available_capabilities", self.available_capabilities, allow_empty=True
        )
        _validate_string_tuple("input_formats", self.input_formats, allow_empty=True)

        known_stage_ids = {item.stage.stage_id for item in STAGE_DEFINITIONS}
        unknown_stage_ids = set(self.selected_stages) - known_stage_ids
        if unknown_stage_ids:
            raise ValueError(f"Unknown workflow stage IDs: {sorted(unknown_stage_ids)}")

    @classmethod
    def from_mapping(cls, config: object) -> "WorkflowProposalConfig":
        """Validate a decoded JSON object and create an immutable configuration."""
        if not isinstance(config, dict):
            raise ValueError("Workflow configuration must be a JSON object")

        missing = _REQUIRED_KEYS - config.keys()
        unexpected = config.keys() - _REQUIRED_KEYS

        if missing:
            raise ValueError(f"Missing configuration keys: {sorted(missing)}")
        if unexpected:
            raise ValueError(f"Unexpected configuration keys: {sorted(unexpected)}")

        values = {}
        for name in ("selected_stages", "available_capabilities", "input_formats"):
            items = config[name]
            if not isinstance(items, list):
                raise ValueError(f"'{name}' must be an array of strings")
            values[name] = tuple(items)

        return cls(
            schema_version=config["schema_version"],
            selected_stages=values["selected_stages"],
            available_capabilities=values["available_capabilities"],
            input_formats=values["input_formats"],
        )


def load_workflow_config(config_path: Path) -> WorkflowProposalConfig:
    """Read and validate a versioned workflow proposal JSON file."""
    try:
        config = json.loads(config_path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise ValueError(f"Invalid JSON configuration: {exc}") from exc

    return WorkflowProposalConfig.from_mapping(config)
