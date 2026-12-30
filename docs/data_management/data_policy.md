# Data Management Policy

## Purpose

NeuroIsoform is a general-purpose transcript isoform analysis
toolbox. Research datasets are kept separate from the software
source repository.

## Storage separation

- `NeuroIsoform/`: source code, tests, documentation, and small
  synthetic fixtures.
- `NeuroIsoform_Data/raw/`: original input datasets, preserved
  without modification.
- `NeuroIsoform_Data/processed/`: derived and normalized data.
- `NeuroIsoform_Data/metadata/`: sample metadata and annotations.
- `NeuroIsoform_Data/manifests/`: dataset inventories, checksums,
  provenance, and processing records.

## Dataset handling

1. Never modify original source data in place.
2. Record dataset identifiers and source information.
3. Calculate SHA-256 checksums for imported files.
4. Record reference genome and annotation versions when applicable.
5. Keep sample metadata separate from analysis code.
6. Do not embed dataset-specific assumptions in general-purpose
   software modules.
7. Do not distribute confidential or restricted data.
8. Preserve reproducibility by recording software versions and
   processing parameters.

## Testing and benchmarking

Synthetic fixtures are used for automated tests.
Development datasets are used to exercise real-world workflows.
Independent benchmark datasets are used to assess generalizability.

A development dataset is not, by itself, independent validation.

## Scope

No dataset is automatically authorized for public redistribution.
Data licensing, access conditions, and publication permissions
must be reviewed separately.
