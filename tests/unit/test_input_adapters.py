from dataclasses import FrozenInstanceError

import pytest

from neuroisoform.artifacts.models import (
    ArtifactOrigin,
    ArtifactReference,
    ChecksumStatus,
)
from neuroisoform.io import (
    AdapterResult,
    InputAdapter,
    InputAdapterRegistry,
    InputSource,
)


class ExampleAdapter:
    adapter_key = "example"
    supported_formats = frozenset({"EXAMPLE", "SHARED"})

    def import_input(self, source, *, parameters):
        artifact = ArtifactReference(
            artifact_id="artifact_001",
            location=source.location,
            format=source.format,
            origin=ArtifactOrigin.ORIGINAL_INPUT,
            sample_id=source.sample_id,
        )
        return AdapterResult(
            artifact=artifact,
            parsed_data={"records": 3},
            warnings=("Example warning.",),
            metadata={"tool": "example"},
        )


class SecondExampleAdapter:
    adapter_key = "second_example"
    supported_formats = frozenset({"SHARED"})

    def import_input(self, source, *, parameters):
        artifact = ArtifactReference(
            artifact_id="artifact_002",
            location=source.location,
            format=source.format,
            origin=ArtifactOrigin.ORIGINAL_INPUT,
        )
        return AdapterResult(artifact=artifact, parsed_data=("parsed",))


def test_input_source_preserves_caller_supplied_information():
    source = InputSource(
        location="sample.SJ.out.tab",
        format="STAR_SJ_OUT_TAB",
        sample_id="sample_01",
        expected_sha256="A" * 64,
        declared_size_bytes=123,
        metadata={"source": "caller", "tags": ["one", "two"]},
    )

    assert source.location == "sample.SJ.out.tab"
    assert source.format == "STAR_SJ_OUT_TAB"
    assert source.sample_id == "sample_01"
    assert source.expected_sha256 == "a" * 64
    assert source.declared_size_bytes == 123
    assert source.metadata["source"] == "caller"
    assert source.metadata["tags"] == ("one", "two")


def test_input_source_is_immutable():
    source = InputSource(location="input.dat", format="EXAMPLE")

    with pytest.raises(FrozenInstanceError):
        source.location = "other.dat"


def test_input_source_metadata_is_deeply_immutable():
    original = {"nested": {"items": ["a", "b"]}}
    source = InputSource(location="input.dat", format="EXAMPLE", metadata=original)

    original["nested"]["items"].append("c")

    assert source.metadata["nested"]["items"] == ("a", "b")
    with pytest.raises(TypeError):
        source.metadata["new"] = "value"
    with pytest.raises(TypeError):
        source.metadata["nested"]["new"] = "value"


@pytest.mark.parametrize(
    ("kwargs", "error", "message"),
    [
        ({"location": "", "format": "EXAMPLE"}, ValueError, "location"),
        ({"location": "input.dat", "format": ""}, ValueError, "format"),
        (
            {"location": "input.dat", "format": "EXAMPLE", "sample_id": ""},
            ValueError,
            "sample_id",
        ),
        (
            {"location": "input.dat", "format": "EXAMPLE", "expected_sha256": "bad"},
            ValueError,
            "expected_sha256",
        ),
        (
            {"location": "input.dat", "format": "EXAMPLE", "declared_size_bytes": -1},
            ValueError,
            "negative",
        ),
    ],
)
def test_input_source_rejects_invalid_fields(kwargs, error, message):
    with pytest.raises(error, match=message):
        InputSource(**kwargs)


def test_input_source_rejects_boolean_size():
    with pytest.raises(TypeError, match="integer"):
        InputSource(location="input.dat", format="EXAMPLE", declared_size_bytes=True)


def test_input_source_rejects_non_json_metadata():
    with pytest.raises(TypeError, match="JSON-compatible"):
        InputSource(location="input.dat", format="EXAMPLE", metadata={"bad": object()})


def test_adapter_result_keeps_format_specific_parsed_data():
    artifact = ArtifactReference(
        artifact_id="artifact_001",
        location="input.dat",
        format="EXAMPLE",
        origin=ArtifactOrigin.ORIGINAL_INPUT,
    )
    parsed_data = {"format_specific": [1, 2, 3]}

    result = AdapterResult(
        artifact=artifact,
        parsed_data=parsed_data,
        warnings=["A warning."],
        metadata={"tool": "example"},
    )

    assert result.artifact is artifact
    assert result.parsed_data is parsed_data
    assert result.warnings == ("A warning.",)
    assert result.metadata["tool"] == "example"


def test_adapter_result_freezes_metadata_and_normalizes_warnings():
    metadata = {"nested": {"values": [1, 2]}}
    artifact = ArtifactReference(
        artifact_id="artifact_001",
        location="input.dat",
        format="EXAMPLE",
        origin=ArtifactOrigin.ORIGINAL_INPUT,
    )

    result = AdapterResult(
        artifact=artifact,
        parsed_data=None,
        warnings=["warning"],
        metadata=metadata,
    )
    metadata["nested"]["values"].append(3)

    assert result.metadata["nested"]["values"] == (1, 2)
    assert result.warnings == ("warning",)


def test_adapter_result_requires_artifact_reference():
    with pytest.raises(TypeError, match="ArtifactReference"):
        AdapterResult(artifact=object(), parsed_data=None)


def test_adapter_result_rejects_empty_warning():
    artifact = ArtifactReference(
        artifact_id="artifact_001",
        location="input.dat",
        format="EXAMPLE",
        origin=ArtifactOrigin.ORIGINAL_INPUT,
    )

    with pytest.raises(ValueError, match="empty"):
        AdapterResult(artifact=artifact, parsed_data=None, warnings=("",))


def test_adapter_protocol_is_structural():
    assert isinstance(ExampleAdapter(), InputAdapter)


def test_registry_registers_and_retrieves_adapter():
    registry = InputAdapterRegistry()
    adapter = ExampleAdapter()

    registry.register(adapter)

    assert registry.get("example") is adapter
    assert registry.list_adapters() == (adapter,)
    assert registry.get_for_format("EXAMPLE") == (adapter,)


def test_registry_allows_multiple_adapters_for_same_format():
    registry = InputAdapterRegistry()
    first = ExampleAdapter()
    second = SecondExampleAdapter()

    registry.register(first)
    registry.register(second)

    assert registry.get_for_format("SHARED") == (first, second)


def test_registry_rejects_duplicate_adapter_key():
    registry = InputAdapterRegistry()
    registry.register(ExampleAdapter())

    with pytest.raises(ValueError, match="already registered"):
        registry.register(ExampleAdapter())


def test_registry_rejects_adapter_without_import_method():
    class InvalidAdapter:
        adapter_key = "invalid"
        supported_formats = frozenset({"EXAMPLE"})

    with pytest.raises(TypeError, match="import_input"):
        InputAdapterRegistry().register(InvalidAdapter())


@pytest.mark.parametrize(
    ("adapter_key", "formats", "error", "message"),
    [
        ("", frozenset({"EXAMPLE"}), ValueError, "must not be empty"),
        ("invalid", frozenset(), ValueError, "at least one"),
        ("invalid", frozenset({""}), ValueError, "must not be empty"),
        ("invalid", "EXAMPLE", TypeError, "collection"),
        ("invalid", frozenset({1}), TypeError, "only strings"),
    ],
)
def test_registry_rejects_invalid_adapter_metadata(adapter_key, formats, error, message):
    class InvalidAdapter:
        def import_input(self, source, *, parameters):
            raise NotImplementedError

    adapter = InvalidAdapter()
    adapter.adapter_key = adapter_key
    adapter.supported_formats = formats

    with pytest.raises(error, match=message):
        InputAdapterRegistry().register(adapter)


def test_registry_rejects_unknown_adapter_key():
    with pytest.raises(KeyError, match="Unknown input adapter"):
        InputAdapterRegistry().get("missing")


def test_registry_rejects_unregistered_format():
    with pytest.raises(KeyError, match="No input adapters"):
        InputAdapterRegistry().get_for_format("MISSING")


def test_registry_does_not_change_existing_star_import_api():
    from neuroisoform.io import (
        StarSJImport,
        load_star_sj,
        star_sj_import_to_artifact_reference,
    )

    assert StarSJImport is not None
    assert callable(load_star_sj)
    assert callable(star_sj_import_to_artifact_reference)


def test_input_source_expected_checksum_is_not_a_verified_artifact_checksum():
    source = InputSource(
        location="input.dat",
        format="EXAMPLE",
        expected_sha256="a" * 64,
    )

    artifact = ArtifactReference(
        artifact_id="artifact_001",
        location=source.location,
        format=source.format,
        origin=ArtifactOrigin.ORIGINAL_INPUT,
        checksum_status=ChecksumStatus.UNAVAILABLE,
    )

    assert source.expected_sha256 is not None
    assert artifact.checksum_status is ChecksumStatus.UNAVAILABLE


def test_registry_invokes_selected_adapter():
    registry = InputAdapterRegistry()
    adapter = ExampleAdapter()
    registry.register(adapter)
    source = InputSource(
        location="sample.dat",
        format="EXAMPLE",
        sample_id="sample_01",
    )

    result = registry.import_source(
        "example",
        source,
        parameters={"mode": "strict"},
    )

    assert isinstance(result, AdapterResult)
    assert result.artifact.location == source.location
    assert result.parsed_data == {"records": 3}


def test_registry_passes_immutable_parameter_snapshot():
    class CapturingAdapter(ExampleAdapter):
        def import_input(self, source, *, parameters):
            self.received_parameters = parameters
            return super().import_input(source, parameters=parameters)

    registry = InputAdapterRegistry()
    adapter = CapturingAdapter()
    registry.register(adapter)

    original_parameters = {"nested": {"values": [1, 2]}}
    source = InputSource(location="sample.dat", format="EXAMPLE")

    registry.import_source(
        "example",
        source,
        parameters=original_parameters,
    )

    assert adapter.received_parameters["nested"]["values"] == (1, 2)
    with pytest.raises(TypeError):
        adapter.received_parameters["new"] = "value"
    with pytest.raises(TypeError):
        adapter.received_parameters["nested"]["new"] = "value"


def test_registry_rejects_unsupported_source_format_before_invocation():
    class TrackingAdapter(ExampleAdapter):
        called = False

        def import_input(self, source, *, parameters):
            self.called = True
            return super().import_input(source, parameters=parameters)

    registry = InputAdapterRegistry()
    adapter = TrackingAdapter()
    registry.register(adapter)

    source = InputSource(location="sample.dat", format="UNSUPPORTED")

    with pytest.raises(ValueError, match="does not support"):
        registry.import_source("example", source, parameters={})

    assert adapter.called is False


def test_registry_rejects_non_input_source():
    registry = InputAdapterRegistry()
    registry.register(ExampleAdapter())

    with pytest.raises(TypeError, match="InputSource"):
        registry.import_source("example", object(), parameters={})


def test_registry_rejects_non_mapping_parameters():
    registry = InputAdapterRegistry()
    registry.register(ExampleAdapter())
    source = InputSource(location="sample.dat", format="EXAMPLE")

    with pytest.raises(TypeError, match="mapping"):
        registry.import_source("example", source, parameters=None)


def test_registry_rejects_non_adapter_result():
    class InvalidResultAdapter:
        adapter_key = "invalid_result"
        supported_formats = frozenset({"EXAMPLE"})

        def import_input(self, source, *, parameters):
            return object()

    registry = InputAdapterRegistry()
    registry.register(InvalidResultAdapter())
    source = InputSource(location="sample.dat", format="EXAMPLE")

    with pytest.raises(TypeError, match="AdapterResult"):
        registry.import_source("invalid_result", source, parameters={})


def test_registry_rejects_result_with_different_source_location():
    class WrongLocationAdapter(ExampleAdapter):
        def import_input(self, source, *, parameters):
            artifact = ArtifactReference(
                artifact_id="wrong_location",
                location="different.dat",
                format=source.format,
                origin=ArtifactOrigin.ORIGINAL_INPUT,
            )
            return AdapterResult(artifact=artifact, parsed_data=None)

    registry = InputAdapterRegistry()
    registry.register(WrongLocationAdapter())
    source = InputSource(location="sample.dat", format="EXAMPLE")

    with pytest.raises(ValueError, match="location"):
        registry.import_source("example", source, parameters={})


def test_registry_rejects_derived_artifact_as_original_input():
    class DerivedArtifactAdapter(ExampleAdapter):
        def import_input(self, source, *, parameters):
            artifact = ArtifactReference(
                artifact_id="derived",
                location=source.location,
                format=source.format,
                origin=ArtifactOrigin.DERIVED_OUTPUT,
            )
            return AdapterResult(artifact=artifact, parsed_data=None)

    registry = InputAdapterRegistry()
    registry.register(DerivedArtifactAdapter())
    source = InputSource(location="sample.dat", format="EXAMPLE")

    with pytest.raises(ValueError, match="original input"):
        registry.import_source("example", source, parameters={})


def test_registry_rejects_mismatched_sample_identity():
    class WrongSampleAdapter(ExampleAdapter):
        def import_input(self, source, *, parameters):
            artifact = ArtifactReference(
                artifact_id="wrong_sample",
                location=source.location,
                format=source.format,
                origin=ArtifactOrigin.ORIGINAL_INPUT,
                sample_id="different_sample",
            )
            return AdapterResult(artifact=artifact, parsed_data=None)

    registry = InputAdapterRegistry()
    registry.register(WrongSampleAdapter())
    source = InputSource(
        location="sample.dat",
        format="EXAMPLE",
        sample_id="sample_01",
    )

    with pytest.raises(ValueError, match="sample_id"):
        registry.import_source("example", source, parameters={})


def test_registry_does_not_suppress_adapter_exceptions():
    class FailingAdapter(ExampleAdapter):
        def import_input(self, source, *, parameters):
            raise RuntimeError("intentional adapter failure")

    registry = InputAdapterRegistry()
    registry.register(FailingAdapter())
    source = InputSource(location="sample.dat", format="EXAMPLE")

    with pytest.raises(RuntimeError, match="intentional adapter failure"):
        registry.import_source("example", source, parameters={})


def test_registry_does_not_modify_input_source_or_parameters():
    registry = InputAdapterRegistry()
    registry.register(ExampleAdapter())

    source = InputSource(
        location="sample.dat",
        format="EXAMPLE",
        sample_id="sample_01",
    )
    parameters = {"mode": "strict"}

    registry.import_source("example", source, parameters=parameters)

    assert source.location == "sample.dat"
    assert source.sample_id == "sample_01"
    assert parameters == {"mode": "strict"}
