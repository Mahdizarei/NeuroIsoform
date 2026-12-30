from dataclasses import FrozenInstanceError
from pathlib import Path

import pytest

from neuroisoform.workflow.inputs import (
    InputFile,
    InputFormat,
    InputInventory,
    InputValidationStatus,
)


def test_input_file_defaults_to_unassessed():
    item = InputFile(Path("sample.fastq"), InputFormat.FASTQ)
    assert item.validation_status is InputValidationStatus.UNASSESSED


def test_input_file_preserves_sample_id():
    item = InputFile(Path("sample.fastq"), InputFormat.FASTQ, "sample_01")
    assert item.sample_id == "sample_01"


def test_input_file_supports_compressed_fastq():
    item = InputFile(Path("sample.fastq.gz"), InputFormat.FASTQ_GZ)
    assert item.format is InputFormat.FASTQ_GZ


def test_inventory_accepts_multiple_input_formats():
    files = (
        InputFile(Path("sample.bam"), InputFormat.BAM),
        InputFile(Path("sample.gtf"), InputFormat.GTF),
        InputFile(Path("sample.SJ.out.tab"), InputFormat.STAR_SJ_OUT_TAB),
    )
    inventory = InputInventory(files=files)
    assert len(inventory.files) == 3


def test_inventory_preserves_reference_metadata():
    inventory = InputInventory(
        files=(),
        organism="Homo sapiens",
        genome_assembly="GRCh38",
        annotation_release="Ensembl 99",
    )
    assert inventory.organism == "Homo sapiens"
    assert inventory.genome_assembly == "GRCh38"
    assert inventory.annotation_release == "Ensembl 99"


def test_input_file_rejects_whitespace_path():
    with pytest.raises(ValueError, match="path"):
        InputFile(Path(" "), InputFormat.FASTQ)


def test_input_file_rejects_empty_sample_id():
    with pytest.raises(ValueError, match="Sample ID"):
        InputFile(Path("sample.fastq"), InputFormat.FASTQ, " ")


def test_inventory_rejects_empty_organism():
    with pytest.raises(ValueError, match="organism"):
        InputInventory(files=(), organism=" ")


def test_input_file_is_immutable():
    item = InputFile(Path("sample.fastq"), InputFormat.FASTQ)
    with pytest.raises(FrozenInstanceError):
        item.sample_id = "changed"


def test_inventory_is_immutable():
    inventory = InputInventory(files=())
    with pytest.raises(FrozenInstanceError):
        inventory.organism = "Homo sapiens"
