# Toy Data Walkthrough

## Purpose and limitations

The files in `examples/data/` are small synthetic fixtures intended to
demonstrate input parsing, coordinate conversion, compression handling,
and provenance recording.

They are manually constructed examples. They are not real sequencing
data, biological samples, or experimental observations. They must not
be used to support biological conclusions or benchmark scientific
performance.

## Input

The synthetic file contains two STAR junction records:

```text
chr1    101    200    1    1    1    25    0    50
chr1    301    400    1    0    0    12    2    35
```

The repository also provides a gzip-compressed version.

## Import the plain-text file

From the repository root:

```bash
mkdir -p results

neuroisoform import-star-sj \
    examples/data/synthetic.SJ.out.tab \
    --sample-id TOY_SAMPLE \
    --genome-assembly TOY_ASSEMBLY \
    --star-version 2.7.11b \
    --output results/toy_junctions.tsv
```

The expected summary is:

```text
Imported 2 STAR junction records.
```

The command creates:

- `results/toy_junctions.tsv`
- `results/toy_junctions.provenance.json`

The exact output path for the companion provenance file is derived
from the selected output path.

## Coordinate conversion

The normalized TSV uses 0-based, half-open coordinates.

For the first record, the STAR interval from 101 through 200 is
represented as:

```text
start0 = 100
end0   = 200
```

The interval is therefore `[100, 200)`. This coordinate conversion
does not change the underlying biological observation.

## Inspect the output

```bash
cat results/toy_junctions.tsv
cat results/toy_junctions.provenance.json
```

The normalized output includes a junction identifier, sample ID,
sequence identifier, start and end coordinates, strand, unique and
multimapping read counts, and source record identifier.

The provenance JSON records information including the source filename,
source SHA256 checksum, sample ID, supplied assembly label, tool
version, and record counts.

The placeholder assembly `TOY_ASSEMBLY` is not a real reference
assembly declaration.

## Import the compressed fixture

```bash
neuroisoform import-star-sj \
    examples/data/synthetic.SJ.out.tab.gz \
    --sample-id TOY_SAMPLE \
    --genome-assembly TOY_ASSEMBLY \
    --star-version 2.7.11b \
    --output results/toy_junctions_gzip.tsv
```

The importer detects gzip input and normalizes it using the same
record interpretation.

You can compare the normalized TSV files:

```bash
diff -u \
    results/toy_junctions.tsv \
    results/toy_junctions_gzip.tsv
```

No output from `diff` means the files are identical.

## Output protection

The importer refuses to overwrite existing output files. Choose a new
output path for each run. If either the TSV path or companion
provenance path already exists, the import should fail rather than
replace that file.

## Scientific interpretation

These fixtures demonstrate file handling only.

- Read support is not PSI.
- Junction observations do not establish complete transcript isoforms.
- The synthetic records are not biological evidence.
- No differential-splicing or functional conclusion can be drawn from
  this example.
