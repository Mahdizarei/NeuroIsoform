# Workflow Proposal Guide

## Overview

NeuroIsoform provides a command-line interface for assessing selected
workflow stages and generating a researcher-facing workflow proposal.

The `workflow-propose` command evaluates declared capabilities, requested
input formats, implementation status, and stage dependencies. It reports
readiness, limitations, blockers, and recommendations.

This command is a planning operation only. It does not execute analyses,
approve workflows, inspect biological input files, or download resources.

## Configuration

The command accepts a JSON configuration file with schema version `1.0`.

Example:

    {
      "schema_version": "1.0",
      "selected_stages": [
        "star_junction_import"
      ],
      "available_capabilities": [
        "star_sj_file",
        "sample_metadata",
        "genome_assembly"
      ],
      "input_formats": [
        "STAR_SJ_OUT_TAB"
      ]
    }

### Configuration fields

| Field | Type | Required | Description |
|---|---|---|---|
| `schema_version` | String | Yes | Must be `"1.0"`. |
| `selected_stages` | Array of strings | Yes | One or more registered workflow stage IDs. |
| `available_capabilities` | Array of strings | Yes | Capabilities declared by the researcher to be available. |
| `input_formats` | Array of strings | Yes | Evidence formats requested for the selected workflow. |

The arrays must contain unique, non-empty strings without leading or
trailing whitespace.

`selected_stages` must contain at least one stage ID. The other two
arrays may be empty.

All four configuration keys are required. Additional keys are rejected
by schema version `1.0`.

Stage IDs must match entries in the workflow registry. Input format
identifiers are evaluated against the selected stages' supported and
planned input declarations.

### Python API

The configuration model and loader are available through the public `neuroisoform.workflow` package:

```python
from pathlib import Path
from neuroisoform.workflow import WorkflowProposalConfig, load_workflow_config

config = load_workflow_config(Path("workflow.json"))
```

`load_workflow_config()` returns an immutable `WorkflowProposalConfig` instance. Its fields are available as attributes: `schema_version`, `selected_stages`, `available_capabilities`, and `input_formats`.

A decoded mapping can also be validated with `WorkflowProposalConfig.from_mapping(mapping)`. Loading a configuration does not assess readiness, inspect biological inputs, approve a proposal, or execute analysis stages.

## Important interpretation of declared capabilities

The values in `available_capabilities` are researcher declarations.
NeuroIsoform does not independently verify that a file, executable,
reference resource, or other capability actually exists.

Readiness therefore describes compatibility with the information
provided to the planner. It is not a validation result for biological
inputs or the local computing environment.

## Command-line usage

From the repository root:

    python -m neuroisoform workflow-propose --config workflow.json

Alternatively, after installing NeuroIsoform:

    neuroisoform workflow-propose --config workflow.json

The path supplied to `--config` identifies the JSON configuration file.
Relative paths are interpreted from the current working directory.

The command prints a text report to standard output. It does not create
analysis outputs or modify the configuration file.

## Understanding the proposal

The report includes:

- **Overall readiness:** Aggregate readiness of the selected workflow.
- **Approval status:** Whether the proposal has been approved.
- **Execution status:** Whether workflow stages have started.
- **Stages:** Individual stage readiness and implementation status.
- **Workflow summary:** Required blockers, optional blockers, and stages
  ready with limitations.
- **Recommendations:** Suggested actions for unresolved requirements,
  missing prerequisites, or implementation gaps.

### Readiness states

| State | Meaning |
|---|---|
| `ready` | Declared planning requirements are satisfied. |
| `ready_with_limitations` | The stage can be proposed, but documented implementation limitations remain. |
| `blocked` | One or more requirements or prerequisites prevent the stage from being considered ready. |
| `not_applicable` | No required selected stages contribute to overall readiness. |

A ready proposal does not mean that the underlying biological data have
been validated or that an analysis can successfully execute.

Optional blocked stages are reported separately from required blocked
stages. A blocked optional stage does not, by itself, make the overall
workflow blocked.

## Exit codes

| Exit code | Meaning |
|---|---|
| `0` | The proposal was generated successfully, including when readiness is blocked. |
| `2` | Invalid command-line arguments, configuration, or a handled configuration or operational error. |

A blocked proposal is a valid assessment result, not a command failure.

## Planning, approval, and execution boundaries

The current command performs these operations:

1. Reads and validates the workflow configuration.
2. Resolves selected stage IDs against the workflow registry.
3. Assesses stage capabilities, input compatibility, and dependencies.
4. Builds a workflow proposal.
5. Generates and prints a researcher-facing explanation.

It does not:

- inspect biological input files or validate their contents;
- download reference data or install external tools;
- launch analysis programs;
- approve a proposal on the researcher's behalf;
- execute workflow stages;
- create analysis outputs.

The proposal remains unapproved and all stages remain not started.
A readiness assessment must never be interpreted as researcher approval.

Execution and approval functionality are separate concerns and are not
provided by this command.

## Troubleshooting

### Configuration file not found

Check that the file exists and that the path is correct relative to
the current working directory.

For example:

    python -m neuroisoform workflow-propose --config workflow.json

### Unknown workflow stage ID

Use a stage ID registered by the installed NeuroIsoform version.
Display names are not necessarily stage IDs.

### Invalid configuration

Check that:
- the file contains valid JSON;
- all four required keys are present;
- no unexpected keys are included;
- `schema_version` is `"1.0"`;
- arrays contain unique, non-empty strings;
- at least one stage is selected.

### Blocked readiness

Read the stage-level blockers and recommendations. A blocked proposal
can still be generated successfully. Review missing capabilities,
input compatibility, prerequisites, and implementation status before
deciding how to proceed.

## Scope and implementation status

This guide documents the currently implemented planning command.
The broader workflow specification describes architectural objectives
that may not yet be implemented.

See the
[workflow specification](../developer_guide/workflow_specification_v1.0.md)
for the broader design and intended workflow architecture.

## Current registered stage identifiers

Use exact stage IDs from the installed workflow registry. The current
registry includes `transcript_quantification_import`; a display name
such as `transcript_quantification` is not necessarily a valid ID.

The registry includes planned and partial stages. Their registration
does not establish that an input adapter, analysis implementation, or
executor is available. In particular, the current proposal command is
a planning operation and does not execute registered stages.

For the current stage list and implementation distinctions, see
[Capabilities and stage IDs](capabilities_and_stage_ids.md).
