"""Tests for the NeuroIsoform command-line interface."""

import csv
import json

from neuroisoform.cli import main


def make_star_file(path):
    path.write_text(
        "chr1\t101\t200\t1\t1\t1\t25\t0\t50\n",
        encoding="utf-8",
    )
    return path


def test_cli_exports_tsv_and_provenance(tmp_path, capsys):
    source = make_star_file(tmp_path / "input.SJ.out.tab")
    output = tmp_path / "result.tsv"

    exit_code = main(
        [
            "import-star-sj",
            str(source),
            "--sample-id",
            "SAMPLE_01",
            "--genome-assembly",
            "GRCh38",
            "--star-version",
            "2.7.11b",
            "--output",
            str(output),
        ]
    )

    assert exit_code == 0

    provenance_path = tmp_path / "result.provenance.json"
    assert output.is_file()
    assert provenance_path.is_file()

    with output.open(encoding="utf-8", newline="") as handle:
        rows = list(csv.reader(handle, delimiter="\t"))

    assert rows[0] == [
        "junction_id",
        "sample_id",
        "seqid",
        "start0",
        "end0",
        "strand",
        "unique_read_count",
        "multi_mapping_read_count",
        "source_record_id",
    ]
    assert rows[1][1:8] == [
        "SAMPLE_01",
        "chr1",
        "100",
        "200",
        "+",
        "25",
        "0",
    ]

    metadata = json.loads(provenance_path.read_text(encoding="utf-8"))
    assert metadata["sample_id"] == "SAMPLE_01"
    assert metadata["record_count"] == 1
    assert metadata["observation_count"] == 1
    assert metadata["provenance"]["genome_assembly"] == "GRCh38"
    assert metadata["provenance"]["tool_version"] == "2.7.11b"
    assert len(metadata["provenance"]["source_sha256"]) == 64

    assert "Imported 1 STAR junction records." in capsys.readouterr().out


def test_cli_refuses_to_overwrite_tsv(tmp_path):
    source = make_star_file(tmp_path / "input.SJ.out.tab")
    output = tmp_path / "result.tsv"
    output.write_text("existing content\\n", encoding="utf-8")

    exit_code = main(
        [
            "import-star-sj",
            str(source),
            "--sample-id",
            "SAMPLE_01",
            "--genome-assembly",
            "GRCh38",
            "--output",
            str(output),
        ]
    )

    assert exit_code == 2
    assert output.read_text(encoding="utf-8") == "existing content\\n"
    assert not (tmp_path / "result.provenance.json").exists()


def test_cli_cleans_up_tsv_if_provenance_already_exists(tmp_path):
    source = make_star_file(tmp_path / "input.SJ.out.tab")
    output = tmp_path / "result.tsv"
    provenance = tmp_path / "result.provenance.json"
    provenance.write_text("preserve this file\\n", encoding="utf-8")

    exit_code = main(
        [
            "import-star-sj",
            str(source),
            "--sample-id",
            "SAMPLE_01",
            "--genome-assembly",
            "GRCh38",
            "--output",
            str(output),
        ]
    )

    assert exit_code == 2
    assert not output.exists()
    assert provenance.read_text(encoding="utf-8") == "preserve this file\\n"


def test_cli_reports_missing_input(tmp_path):
    exit_code = main(
        [
            "import-star-sj",
            str(tmp_path / "missing.SJ.out.tab"),
            "--sample-id",
            "SAMPLE_01",
            "--genome-assembly",
            "GRCh38",
            "--output",
            str(tmp_path / "result.tsv"),
        ]
    )

    assert exit_code == 2
    assert not (tmp_path / "result.tsv").exists()


def test_cli_rejects_malformed_star_input(tmp_path):
    source = tmp_path / "malformed.SJ.out.tab"
    source.write_text("this is not a STAR junction row\\n", encoding="utf-8")

    exit_code = main(
        [
            "import-star-sj",
            str(source),
            "--sample-id",
            "SAMPLE_01",
            "--genome-assembly",
            "GRCh38",
            "--output",
            str(tmp_path / "result.tsv"),
        ]
    )

    assert exit_code == 2
    assert not (tmp_path / "result.tsv").exists()


def write_workflow_config(path, **overrides):
    config = {
        "schema_version": "1.0",
        "selected_stages": ["star_junction_import"],
        "available_capabilities": [
            "star_sj_file",
            "sample_metadata",
            "genome_assembly",
        ],
        "input_formats": ["STAR_SJ_OUT_TAB"],
    }
    config.update(overrides)
    path.write_text(json.dumps(config), encoding="utf-8")
    return path


def test_workflow_propose_generates_non_executing_proposal(tmp_path, capsys):
    config = write_workflow_config(tmp_path / "workflow.json")

    exit_code = main(["workflow-propose", "--config", str(config)])

    output = capsys.readouterr().out
    assert exit_code == 0
    assert "star_junction_import" in output
    assert "NOT APPROVED" in output
    assert "NOT STARTED" in output


def test_workflow_propose_returns_zero_for_blocked_proposal(tmp_path, capsys):
    config = write_workflow_config(
        tmp_path / "workflow.json",
        selected_stages=["quality_control"],
        available_capabilities=["imported_evidence"],
        input_formats=[],
    )

    exit_code = main(["workflow-propose", "--config", str(config)])

    output = capsys.readouterr().out
    assert exit_code == 0
    assert "Overall readiness: blocked" in output
    assert "quality_control" in output


def test_workflow_propose_rejects_invalid_json(tmp_path, capsys):
    config = tmp_path / "workflow.json"
    config.write_text("{invalid", encoding="utf-8")

    exit_code = main(["workflow-propose", "--config", str(config)])

    assert exit_code == 2
    assert "Invalid JSON configuration" in capsys.readouterr().err


def test_workflow_propose_rejects_unknown_stage(tmp_path, capsys):
    config = write_workflow_config(
        tmp_path / "workflow.json",
        selected_stages=["unknown_stage"],
    )

    exit_code = main(["workflow-propose", "--config", str(config)])

    assert exit_code == 2
    assert "Unknown workflow stage IDs" in capsys.readouterr().err


def test_workflow_propose_rejects_duplicate_stage_ids(tmp_path, capsys):
    config = write_workflow_config(
        tmp_path / "workflow.json",
        selected_stages=["star_junction_import", "star_junction_import"],
    )

    exit_code = main(["workflow-propose", "--config", str(config)])

    assert exit_code == 2
    assert "Duplicate entries" in capsys.readouterr().err


def test_workflow_propose_rejects_unexpected_configuration_keys(tmp_path, capsys):
    config = write_workflow_config(
        tmp_path / "workflow.json",
        unexpected_option=True,
    )

    exit_code = main(["workflow-propose", "--config", str(config)])

    assert exit_code == 2
    assert "Unexpected configuration keys" in capsys.readouterr().err


def test_workflow_propose_rejects_empty_stage_selection(tmp_path, capsys):
    config = write_workflow_config(
        tmp_path / "workflow.json",
        selected_stages=[],
    )

    exit_code = main(["workflow-propose", "--config", str(config)])

    assert exit_code == 2
    assert "at least one item" in capsys.readouterr().err
