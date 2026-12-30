import gzip
import hashlib

import pytest

from neuroisoform.artifacts.integrity import IntegrityVerificationStatus
from neuroisoform.artifacts.models import ArtifactOrigin, ChecksumStatus
from neuroisoform.io import (
    AdapterResult,
    ChecksumMismatchError,
    InputAdapterRegistry,
    InputSource,
    StarSJInputAdapter,
    load_star_sj,
)

VALID_ROW = "chr7\t50539915\t50540100\t1\t1\t1\t38\t2\t75\n"
FORMAT = "star_sj_out_tab"


def _parameters(**overrides):
    result = {
        "artifact_id": "star_artifact_001",
        "genome_assembly": "GRCh38",
    }
    result.update(overrides)
    return result


def _source(path, *, expected_sha256=None):
    return InputSource(
        location=str(path),
        format=FORMAT,
        sample_id="sample_01",
        expected_sha256=expected_sha256,
    )


def test_star_input_adapter_imports_plain_file(tmp_path):
    path = tmp_path / "sample.SJ.out.tab"
    path.write_text(VALID_ROW, encoding="utf-8")

    result = StarSJInputAdapter().import_input(
        _source(path),
        parameters=_parameters(),
    )

    assert isinstance(result, AdapterResult)
    assert result.artifact.location == str(path)
    assert result.artifact.origin is ArtifactOrigin.ORIGINAL_INPUT
    assert result.artifact.sample_id == "sample_01"
    assert result.artifact.format == FORMAT
    assert result.artifact.checksum_status is ChecksumStatus.RECORDED
    assert result.parsed_data.sample_id == "sample_01"
    assert len(result.parsed_data.records) == 1
    assert result.provenance is None
    assert len(result.verification_records) == 1
    assert result.verification_records[0].status is IntegrityVerificationStatus.CALCULATED


def test_star_input_adapter_imports_gzip_file_and_hashes_original_bytes(tmp_path):
    path = tmp_path / "sample.SJ.out.tab.gz"
    with gzip.open(path, "wt", encoding="utf-8") as handle:
        handle.write(VALID_ROW)

    original_bytes = path.read_bytes()

    result = StarSJInputAdapter().import_input(
        _source(path),
        parameters=_parameters(),
    )

    assert result.artifact.sha256 == hashlib.sha256(original_bytes).hexdigest()
    assert result.parsed_data.sample_id == "sample_01"
    assert (
        result.verification_records[0].observed_checksum
        == hashlib.sha256(original_bytes).hexdigest()
    )


def test_star_input_adapter_records_expected_checksum_match(tmp_path):
    path = tmp_path / "sample.SJ.out.tab"
    original_bytes = VALID_ROW.encode("utf-8")
    path.write_bytes(original_bytes)
    expected = hashlib.sha256(original_bytes).hexdigest()

    result = StarSJInputAdapter().import_input(
        _source(path, expected_sha256=expected),
        parameters=_parameters(),
    )

    record = result.verification_records[0]
    assert result.artifact.checksum_status is ChecksumStatus.VERIFIED
    assert record.status is IntegrityVerificationStatus.MATCH
    assert record.expected_checksum == expected
    assert record.observed_checksum == expected
    assert record.artifact_id == result.artifact.artifact_id


def test_star_input_adapter_raises_with_mismatch_record(tmp_path):
    path = tmp_path / "sample.SJ.out.tab"
    path.write_text(VALID_ROW, encoding="utf-8")

    with pytest.raises(ChecksumMismatchError) as captured:
        StarSJInputAdapter().import_input(
            _source(path, expected_sha256="0" * 64),
            parameters=_parameters(),
        )

    record = captured.value.verification_record
    assert record.status is IntegrityVerificationStatus.MISMATCH
    assert record.expected_checksum == "0" * 64
    assert record.observed_checksum == hashlib.sha256(VALID_ROW.encode("utf-8")).hexdigest()


def test_star_input_adapter_requires_sample_id_before_file_access(tmp_path):
    source = InputSource(
        location=str(tmp_path / "does_not_exist"),
        format=FORMAT,
    )

    with pytest.raises(ValueError, match="sample_id"):
        StarSJInputAdapter().import_input(
            source,
            parameters=_parameters(),
        )


@pytest.mark.parametrize(
    ("parameters", "error", "message"),
    [
        ({"genome_assembly": "GRCh38"}, ValueError, "artifact_id"),
        ({"artifact_id": "a"}, ValueError, "genome_assembly"),
        (
            {"artifact_id": "", "genome_assembly": "GRCh38"},
            ValueError,
            "artifact_id",
        ),
        (
            {"artifact_id": "a", "genome_assembly": ""},
            ValueError,
            "genome_assembly",
        ),
        (
            {
                "artifact_id": "a",
                "genome_assembly": "GRCh38",
                "unexpected": "value",
            },
            ValueError,
            "Unknown STAR import parameters",
        ),
    ],
)
def test_star_input_adapter_validates_parameters_before_file_access(
    tmp_path, parameters, error, message
):
    source = _source(tmp_path / "does_not_exist")

    with pytest.raises(error, match=message):
        StarSJInputAdapter().import_input(source, parameters=parameters)


def test_star_input_adapter_rejects_unsupported_format(tmp_path):
    source = InputSource(
        location=str(tmp_path / "sample.dat"),
        format="OTHER",
        sample_id="sample_01",
    )

    with pytest.raises(ValueError, match="Unsupported STAR input format"):
        StarSJInputAdapter().import_input(
            source,
            parameters=_parameters(),
        )


def test_star_input_adapter_works_through_registry(tmp_path):
    path = tmp_path / "sample.SJ.out.tab"
    path.write_text(VALID_ROW, encoding="utf-8")

    registry = InputAdapterRegistry()
    registry.register(StarSJInputAdapter())

    result = registry.import_source(
        "star_sj",
        _source(path),
        parameters=_parameters(),
    )

    assert result.artifact.location == str(path)
    assert result.parsed_data.sample_id == "sample_01"


def test_star_input_adapter_preserves_legacy_loader_behavior(tmp_path):
    path = tmp_path / "sample.SJ.out.tab"
    path.write_text(VALID_ROW, encoding="utf-8")

    legacy_result = load_star_sj(
        path,
        sample_id="sample_01",
        genome_assembly="GRCh38",
    )
    adapter_result = StarSJInputAdapter().import_input(
        _source(path),
        parameters=_parameters(),
    )

    assert adapter_result.parsed_data == legacy_result
    assert adapter_result.parsed_data.provenance == legacy_result.provenance
    assert adapter_result.parsed_data.observations == legacy_result.observations


def test_adapter_result_validates_verification_records():
    from neuroisoform.artifacts.integrity import (
        IntegrityVerificationRecord,
    )
    from neuroisoform.artifacts.models import ArtifactReference

    artifact = ArtifactReference(
        artifact_id="artifact_001",
        location="sample.dat",
        format="example",
        origin=ArtifactOrigin.ORIGINAL_INPUT,
    )
    record = IntegrityVerificationRecord(
        verification_id="verification_001",
        artifact_id="artifact_001",
        algorithm="SHA256",
        expected_checksum=None,
        observed_checksum="a" * 64,
        status=IntegrityVerificationStatus.CALCULATED,
        verified_at=__import__("datetime").datetime.now(__import__("datetime").UTC),
    )

    result = AdapterResult(
        artifact=artifact,
        parsed_data=None,
        verification_records=[record],
    )

    assert result.verification_records == (record,)

    with pytest.raises(ValueError, match="refer to the result artifact"):
        AdapterResult(
            artifact=artifact,
            parsed_data=None,
            verification_records=[
                IntegrityVerificationRecord(
                    verification_id="verification_002",
                    artifact_id="different_artifact",
                    algorithm="SHA256",
                    expected_checksum=None,
                    observed_checksum="b" * 64,
                    status=IntegrityVerificationStatus.CALCULATED,
                    verified_at=record.verified_at,
                )
            ],
        )
