"""End-to-end tests for the NeuroIsoform CLI."""

import csv
import json
import subprocess
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]


def test_gzip_star_import_through_python_module(tmp_path):
    source = PROJECT_ROOT / "examples/data/synthetic.SJ.out.tab.gz"
    output = tmp_path / "integration_junctions.tsv"

    result = subprocess.run(
        [
            sys.executable,
            "-m",
            "neuroisoform",
            "import-star-sj",
            str(source),
            "--sample-id",
            "INTEGRATION_D21",
            "--genome-assembly",
            "GRCh38",
            "--star-version",
            "2.7.11b",
            "--output",
            str(output),
        ],
        cwd=PROJECT_ROOT,
        capture_output=True,
        text=True,
        check=False,
    )

    assert result.returncode == 0, result.stderr
    assert "Imported 2 STAR junction records." in result.stdout

    provenance_path = tmp_path / "integration_junctions.provenance.json"
    assert output.is_file()
    assert provenance_path.is_file()

    with output.open(encoding="utf-8", newline="") as handle:
        rows = list(csv.DictReader(handle, delimiter="\t"))

    assert len(rows) == 2
    assert rows[0]["sample_id"] == "INTEGRATION_D21"
    assert rows[0]["start0"] == "100"
    assert rows[0]["end0"] == "200"

    metadata = json.loads(provenance_path.read_text(encoding="utf-8"))
    assert metadata["sample_id"] == "INTEGRATION_D21"
    assert metadata["record_count"] == 2
    assert metadata["observation_count"] == 2
    assert metadata["provenance"]["genome_assembly"] == "GRCh38"
    assert metadata["provenance"]["tool_version"] == "2.7.11b"
    assert len(metadata["provenance"]["source_sha256"]) == 64
