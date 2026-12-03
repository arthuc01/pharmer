# Validation

## Current evidence

The pinned Linux reference and a locally built native Windows x86-64 MinGW-w64
executable both passed the `reference_cli` and `python_api` integration tests
on 2026-12-03. Each test creates a query from the included phenol SDF, builds a
database, searches it, checks result identity and RMSD, and exports SDF. The
Python test also constructs and reloads a JSON query and inspects CLI help.

Expected observed result for the phenol query:

| Check | Linux reference | Native Windows |
|---|---:|---:|
| Molecules / conformations indexed | 1 / 1 | 1 / 1 |
| Hits | molecule ID 0 | molecule ID 0 |
| RMSD | 0.00042719606 | 0.00042719606 |
| SDF `rmsd` tag | present | present |
| Repeated / 1 and 2 thread search | pass | pass |
| Unicode and space paths | pass | pass |

This is a single positive case, not a complete equivalence claim. The test
database is created and searched within the same platform. Binary database
page layouts differ between tested Windows and Linux builds; do not move a
database between platforms or compiler/dependency builds.

## Why binary mode matters

The first Windows integration test returned no hits. Investigation showed
that the C runtime had opened raw database/index files in text mode, converting
embedded LF bytes and expanding the 64-byte triplet records. Database `FILE*`
streams are now opened in binary mode. After the fix, point records are 64
bytes on both systems and both searches return the baseline hit. Geo page
records still have different platform layouts and remain incompatible.

## Outstanding scientific matrix

Still required before a stable release:

- Feature perception for aromatic, donor, acceptor, positive/negative ion,
  hydrophobic, and directional points across a chemically diverse fixture set.
- Multiple conformers, repeated same-type points, and transformed structures.
- Positive and negative queries, tolerance boundaries, and RMSD ranking.
- Database completeness, malformed and corrupted databases, and version checks.
- Single/multithreaded consistency across repeated runs and larger fixtures.
- Clean Windows ZIP extraction and execution independent of developer paths.

No discrepancy in the remaining matrix has been tested or resolved yet.
