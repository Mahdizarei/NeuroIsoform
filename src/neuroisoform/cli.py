"""Command-line interface for NeuroIsoform."""

from __future__ import annotations

import argparse
import csv
import json
import sys
from collections.abc import Sequence
from dataclasses import asdict
from pathlib import Path

from neuroisoform.io import load_star_sj
from neuroisoform.workflow.configuration import load_workflow_config
from neuroisoform.workflow.explanation import explain_workflow_proposal
from neuroisoform.workflow.presentation import render_workflow_explanation
from neuroisoform.workflow.proposal_builder import build_workflow_proposal
from neuroisoform.workflow.registry import STAGE_DEFINITIONS
from neuroisoform.workflow.workflow_assessment import assess_workflow


def _write_outputs(result, output_path: Path) -> tuple[Path, Path]:
    """Write junction TSV and provenance JSON without overwriting files."""
    output_path = output_path.expanduser()
    provenance_path = output_path.with_name(f"{output_path.stem}.provenance.json")

    if output_path.resolve() == provenance_path.resolve():
        raise ValueError("TSV and provenance output paths must be different")

    output_path.parent.mkdir(parents=True, exist_ok=True)
    provenance_path.parent.mkdir(parents=True, exist_ok=True)

    created: list[Path] = []

    try:
        with output_path.open("x", encoding="utf-8", newline="") as handle:
            created.append(output_path)
            writer = csv.writer(handle, delimiter="\t", lineterminator="\n")
            writer.writerow(
                [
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
            )

            for observation in result.observations:
                interval = observation.intron_interval
                writer.writerow(
                    [
                        observation.junction_id,
                        observation.sample_id,
                        interval.seqid,
                        interval.start0,
                        interval.end0,
                        interval.strand.value,
                        observation.unique_read_count,
                        observation.multi_mapping_read_count,
                        observation.source_record_id or "",
                    ]
                )

        metadata = {
            "format": "neuroisoform-star-junction-import",
            "format_version": "1.0",
            "sample_id": result.sample_id,
            "record_count": len(result.records),
            "observation_count": len(result.observations),
            "output_file": output_path.name,
            "provenance": asdict(result.provenance),
        }

        with provenance_path.open("x", encoding="utf-8", newline="") as handle:
            created.append(provenance_path)
            json.dump(metadata, handle, indent=2, sort_keys=True)
            handle.write("\n")

    except BaseException:
        for path in reversed(created):
            try:
                path.unlink()
            except OSError:
                pass
        raise

    return output_path, provenance_path


def build_parser() -> argparse.ArgumentParser:
    """Build the top-level command-line argument parser."""
    parser = argparse.ArgumentParser(
        prog="neuroisoform",
        description="Evidence-integrated transcript isoform analysis.",
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    star_parser = subparsers.add_parser(
        "import-star-sj",
        help="Import a STAR SJ.out.tab junction file.",
        description=(
            "Import STAR splice-junction evidence and export normalized "
            "observations with source provenance."
        ),
    )
    star_parser.add_argument("input", type=Path, help="Input STAR SJ.out.tab file")
    star_parser.add_argument(
        "--sample-id",
        required=True,
        help="Sample identifier associated with this file.",
    )
    star_parser.add_argument(
        "--genome-assembly",
        required=True,
        help="Reference genome assembly, for example GRCh38.",
    )
    star_parser.add_argument(
        "--star-version",
        default="not_recorded",
        help="STAR version used to generate the file (default: not_recorded).",
    )
    star_parser.add_argument(
        "--annotation-release",
        default=None,
        help="Optional annotation release used for alignment.",
    )
    star_parser.add_argument(
        "--output",
        required=True,
        type=Path,
        help="Output TSV path. A provenance JSON is written beside it.",
    )

    workflow_parser = subparsers.add_parser(
        "workflow-propose",
        help="Generate a non-executing workflow proposal from JSON configuration.",
        description=(
            "Assess selected workflow stages and print a researcher-facing proposal. "
            "This command does not inspect biological inputs or execute analyses."
        ),
    )
    workflow_parser.add_argument(
        "--config",
        required=True,
        type=Path,
        help="JSON workflow configuration file.",
    )

    return parser


def main(argv: Sequence[str] | None = None) -> int:
    """Run the NeuroIsoform command-line interface."""
    parser = build_parser()
    args = parser.parse_args(argv)

    if args.command == "workflow-propose":
        try:
            config = load_workflow_config(args.config)
            definitions_by_id = {item.stage.stage_id: item for item in STAGE_DEFINITIONS}
            selected_stages = tuple(
                definitions_by_id[stage_id] for stage_id in config.selected_stages
            )
            assessment = assess_workflow(
                selected_stages=selected_stages,
                available_capabilities=config.available_capabilities,
                requested_input_formats=config.input_formats,
            )
            proposal = build_workflow_proposal(selected_stages, assessment)
            explanation = explain_workflow_proposal(proposal)
            print(render_workflow_explanation(explanation))
        except (OSError, ValueError, KeyError) as exc:
            print(f"error: {exc}", file=sys.stderr)
            return 2

        return 0

    if args.command == "import-star-sj":
        try:
            result = load_star_sj(
                args.input,
                sample_id=args.sample_id,
                genome_assembly=args.genome_assembly,
                tool_version=args.star_version,
                annotation_release=args.annotation_release,
            )
            output_path, provenance_path = _write_outputs(
                result,
                args.output,
            )
        except (OSError, ValueError) as exc:
            print(f"error: {exc}", file=sys.stderr)
            return 2

        print(f"Imported {len(result.records)} STAR junction records.")
        print(f"Sample: {result.sample_id}")
        print(f"TSV: {output_path}")
        print(f"Provenance: {provenance_path}")
        return 0

    parser.error("Unknown command")
    return 2
