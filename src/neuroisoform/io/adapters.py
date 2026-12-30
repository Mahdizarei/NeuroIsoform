"""Common contracts and registration for input-format adapters."""

from __future__ import annotations

import re
from collections.abc import Mapping
from dataclasses import dataclass
from types import MappingProxyType
from typing import Protocol, TypeVar, runtime_checkable

from neuroisoform.artifacts.integrity import IntegrityVerificationRecord
from neuroisoform.artifacts.models import ArtifactOrigin, ArtifactReference
from neuroisoform.artifacts.provenance import ProvenanceRecord

_SHA256_PATTERN = re.compile(r"[0-9a-fA-F]{64}\Z")

ParsedT = TypeVar("ParsedT")


def _freeze_json_value(value: object, *, field_name: str) -> object:
    """Validate and recursively freeze a JSON-compatible metadata value."""
    if value is None or isinstance(value, (str, bool, int)):
        return value

    if isinstance(value, float):
        if not __import__("math").isfinite(value):
            raise ValueError(f"{field_name} must not contain non-finite numbers")
        return value

    if isinstance(value, Mapping):
        frozen: dict[str, object] = {}
        for key, item in value.items():
            if not isinstance(key, str):
                raise TypeError(f"{field_name} keys must be strings")
            frozen[key] = _freeze_json_value(item, field_name=field_name)
        return MappingProxyType(frozen)

    if isinstance(value, (list, tuple)):
        return tuple(_freeze_json_value(item, field_name=field_name) for item in value)

    raise TypeError(f"{field_name} must contain only JSON-compatible values")


def _freeze_metadata(metadata: Mapping[str, object], *, field_name: str) -> Mapping[str, object]:
    """Validate and freeze a metadata mapping."""
    if not isinstance(metadata, Mapping):
        raise TypeError(f"{field_name} must be a mapping")

    frozen = _freeze_json_value(metadata, field_name=field_name)
    return frozen


@dataclass(frozen=True, slots=True)
class InputSource:
    """Immutable description of an input supplied by the caller.

    This model records declared information only. It does not inspect the
    filesystem, infer a format, calculate checksums, or modify the source.
    """

    location: str
    format: str
    sample_id: str | None = None
    expected_sha256: str | None = None
    declared_size_bytes: int | None = None
    metadata: Mapping[str, object] | None = None

    def __post_init__(self) -> None:
        for field_name in ("location", "format"):
            value = getattr(self, field_name)
            if not isinstance(value, str):
                raise TypeError(f"{field_name} must be a string")
            if not value.strip():
                raise ValueError(f"{field_name} must not be empty")

        if self.sample_id is not None:
            if not isinstance(self.sample_id, str):
                raise TypeError("sample_id must be a string or None")
            if not self.sample_id.strip():
                raise ValueError("sample_id must not be empty")

        if self.expected_sha256 is not None:
            if not isinstance(self.expected_sha256, str):
                raise TypeError("expected_sha256 must be a string or None")
            if _SHA256_PATTERN.fullmatch(self.expected_sha256) is None:
                raise ValueError("expected_sha256 must be a 64-character SHA-256")
            object.__setattr__(self, "expected_sha256", self.expected_sha256.lower())

        if self.declared_size_bytes is not None:
            if isinstance(self.declared_size_bytes, bool) or not isinstance(
                self.declared_size_bytes, int
            ):
                raise TypeError("declared_size_bytes must be an integer or None")
            if self.declared_size_bytes < 0:
                raise ValueError("declared_size_bytes must not be negative")

        metadata = {} if self.metadata is None else self.metadata
        object.__setattr__(
            self,
            "metadata",
            _freeze_metadata(metadata, field_name="metadata"),
        )


@dataclass(frozen=True, slots=True)
class AdapterResult[ParsedT]:
    """Common import result with a format-specific parsed-data type.

    ``parsed_data`` is deliberately generic: STAR, alignment, annotation,
    and quantification adapters can retain their own typed result models.
    """

    artifact: ArtifactReference
    parsed_data: ParsedT
    provenance: ProvenanceRecord | None = None
    warnings: tuple[str, ...] = ()
    metadata: Mapping[str, object] | None = None
    verification_records: tuple[IntegrityVerificationRecord, ...] = ()

    def __post_init__(self) -> None:
        if not isinstance(self.artifact, ArtifactReference):
            raise TypeError("artifact must be an ArtifactReference")

        if self.provenance is not None and not isinstance(self.provenance, ProvenanceRecord):
            raise TypeError("provenance must be a ProvenanceRecord or None")

        if not isinstance(self.warnings, (tuple, list)):
            raise TypeError("warnings must be a tuple or list of strings")

        warnings = tuple(self.warnings)
        if any(not isinstance(item, str) for item in warnings):
            raise TypeError("warnings must contain only strings")
        if any(not item.strip() for item in warnings):
            raise ValueError("warnings must not contain empty strings")
        object.__setattr__(self, "warnings", warnings)

        metadata = {} if self.metadata is None else self.metadata
        object.__setattr__(
            self,
            "metadata",
            _freeze_metadata(metadata, field_name="metadata"),
        )

        if not isinstance(self.verification_records, (tuple, list)):
            raise TypeError("verification_records must be a tuple or list")

        verification_records = tuple(self.verification_records)
        if any(
            not isinstance(record, IntegrityVerificationRecord) for record in verification_records
        ):
            raise TypeError("verification_records must contain IntegrityVerificationRecord objects")
        if any(record.artifact_id != self.artifact.artifact_id for record in verification_records):
            raise ValueError("All verification records must refer to the result artifact")
        object.__setattr__(self, "verification_records", verification_records)


@runtime_checkable
class InputAdapter(Protocol[ParsedT]):
    """Structural interface implemented by input-format adapters."""

    @property
    def adapter_key(self) -> str:
        """Return the stable, unique adapter identifier."""
        ...

    @property
    def supported_formats(self) -> frozenset[str]:
        """Return the canonical input formats accepted by this adapter."""
        ...

    def import_input(
        self,
        source: InputSource,
        *,
        parameters: Mapping[str, object],
    ) -> AdapterResult[ParsedT]:
        """Import a source using explicit caller-supplied parameters."""
        ...


class InputAdapterRegistry:
    """Registry of input adapters, independent of workflow-stage execution."""

    def __init__(self) -> None:
        self._adapters: dict[str, InputAdapter[object]] = {}
        self._formats: dict[str, list[str]] = {}

    def register(self, adapter: InputAdapter[object]) -> None:
        """Register an adapter after validating its identity and formats."""
        if not callable(getattr(adapter, "import_input", None)):
            raise TypeError("adapter must provide a callable import_input method")

        adapter_key = getattr(adapter, "adapter_key", None)
        if not isinstance(adapter_key, str):
            raise TypeError("adapter_key must be a string")
        if not adapter_key.strip():
            raise ValueError("adapter_key must not be empty")
        if adapter_key in self._adapters:
            raise ValueError(f"Adapter key is already registered: {adapter_key}")

        formats = getattr(adapter, "supported_formats", None)
        if isinstance(formats, str) or not isinstance(formats, (set, frozenset, tuple, list)):
            raise TypeError("supported_formats must be a collection of format strings")
        if not formats:
            raise ValueError("An adapter must support at least one input format")

        normalized_formats: set[str] = set()
        for input_format in formats:
            if not isinstance(input_format, str):
                raise TypeError("supported_formats must contain only strings")
            if not input_format.strip():
                raise ValueError("Supported input formats must not be empty")
            normalized_formats.add(input_format)

        if len(normalized_formats) != len(formats):
            raise ValueError("Supported input formats must be unique")

        self._adapters[adapter_key] = adapter
        for input_format in sorted(normalized_formats):
            self._formats.setdefault(input_format, []).append(adapter_key)

    def get(self, adapter_key: str) -> InputAdapter[object]:
        """Return an adapter by its unique key."""
        try:
            return self._adapters[adapter_key]
        except KeyError:
            raise KeyError(f"Unknown input adapter: {adapter_key}") from None

    def get_for_format(self, input_format: str) -> tuple[InputAdapter[object], ...]:
        """Return all registered adapters that support a format."""
        adapter_keys = self._formats.get(input_format)
        if adapter_keys is None:
            raise KeyError(f"No input adapters registered for format: {input_format}")
        return tuple(self._adapters[key] for key in adapter_keys)

    def import_source(
        self,
        adapter_key: str,
        source: InputSource,
        *,
        parameters: Mapping[str, object],
    ) -> AdapterResult[object]:
        """Invoke a selected adapter after validating its source and parameters.

        The registry validates the adapter selection and common result
        contract. Format-specific parsing and evidence interpretation remain
        the responsibility of the selected adapter.
        """
        if not isinstance(source, InputSource):
            raise TypeError("source must be an InputSource")

        adapter = self.get(adapter_key)

        if source.format not in adapter.supported_formats:
            raise ValueError(
                f"Adapter {adapter_key!r} does not support input format {source.format!r}"
            )

        frozen_parameters = _freeze_metadata(
            parameters,
            field_name="parameters",
        )
        result = adapter.import_input(source, parameters=frozen_parameters)

        if not isinstance(result, AdapterResult):
            raise TypeError("Input adapter must return an AdapterResult")

        artifact = result.artifact
        if artifact.location != source.location:
            raise ValueError(
                "Adapter result artifact location must match the input source location"
            )
        if artifact.origin is not ArtifactOrigin.ORIGINAL_INPUT:
            raise ValueError("Adapter result artifact must identify the original input")
        if source.sample_id is not None and artifact.sample_id != source.sample_id:
            raise ValueError(
                "Adapter result artifact sample_id must match the input source sample_id"
            )

        return result

    def list_adapters(self) -> tuple[InputAdapter[object], ...]:
        """Return registered adapters in registration order."""
        return tuple(self._adapters.values())
