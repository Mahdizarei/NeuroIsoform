# Contributing to NeuroIsoform

NeuroIsoform is an early-stage research software project.

## Before contributing

- Discuss substantial changes before implementing them.
- Keep scientific claims proportional to the evidence.
- Include tests for new functionality.
- Document input assumptions and output formats.
- Preserve provenance and reproducibility.

## Development setup

The project targets Python 3.12 or later.

Once the initial package files are reviewed, install the development
dependencies using:

```bash
python -m pip install -e ".[dev]"
```

Run tests with:

```bash
pytest
```

Run lint checks with:

```bash
ruff check .
```

## Data and confidentiality

Do not commit private, controlled-access, unpublished, or otherwise
restricted research data. Do not commit credentials, access tokens,
or private keys.

Before contributing external datasets, code, or reference material,
check their licenses and redistribution terms.
