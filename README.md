# PharmerPortable

Pharmer is an exact, indexed 3D pharmacophore search engine. This repository
preserves the original C++ search implementation and adds a native Windows
port, a Linux reference build, and a small Python subprocess API.

**Status:** development port; not a stable release. Linux and native Windows
pass the seven-molecule feature panel with matching hit identities and RMSD
ranking. Multi-vector hydrogen-bond query points now use the same average
vector as indexed target points, restoring the three previously missing full
self-hits. The 17-point ChEMBL self-query also matches on both platforms with
one and two search threads. A separate 14-point ChEMBL query now also returns
its source molecule from the 9,987-record database on both platforms after a
64-bit direction-mask fix. Windows Actions runs 56, 57 and 58 passed the native
x86-64 build, regression suites, ZIP packaging, and isolated extracted-package
test. A fresh pinned Linux reference build and CTest suite passed locally;
hosted Linux runs 55 through 58 could not fetch the pinned Ubuntu snapshot and
stopped before compilation. A 249,466-molecule ChEMBL 37 benchmark returned
identical hit identities, ranking, conformer-hit counts and RMSDs for three-
and 21-point queries on Windows and Linux. A 998,071-molecule ChEMBL sample
was also measured on Windows. In the completed search report, warm three-point
searches took 0.166–0.171 s and the 21-point query took 0.115–0.119 s with
eight threads; the three-point query returned 19,984 hits from 17,990
molecules. Its 93.22 GiB index took about 2 h 45 min to build, and a cold
post-build three-point invocation took 91.94 s. The million-scale Linux
benchmark could not complete because Docker Desktop's file bridge and
container storage failed. Diverse multi-conformer and cross-platform
million-molecule validation remain incomplete; see
[benchmarks](docs/benchmarks.md) and [validation](docs/validation.md).

Original work: David Ryan Koes and Carlos J. Camacho, *Pharmer: Efficient and
Exact Pharmacophore Search*, *Journal of Chemical Information and Modeling*
(2011), DOI [10.1021/ci200097m](https://doi.org/10.1021/ci200097m). Original
code is GPL-2.0-or-later; see `LICENSE` and `THIRD_PARTY_NOTICES.md`.

## What it does

- `pharma`: perceive molecular pharmacophore features or convert query formats.
- `dbcreate`: build a spatially indexed database from Open Babel-supported
  molecular files.
- `dbsearch`: screen Pharmer pharmacophore queries and return matching
  molecules with RMSD and identifiers.
- `pharmer`: Python standard-library interface to those native commands.

The default feature names are `Aromatic`, `HydrogenDonor`,
`HydrogenAcceptor`, `PositiveIon`, `NegativeIon`, and `Hydrophobic`. Search
requires at least three recognized points. Full JSON fields and matching
semantics are in [docs/pharmacophore_format.md](docs/pharmacophore_format.md).

## Python example

```python
from pharmer import Pharmer, Pharmacophore

engine = Pharmer()  # or Pharmer(executable=r"C:\\path\\to\\pharmer.exe")
engine.create_database("library.sdf", "library_db", threads=4)

query = Pharmacophore()
query.add_feature("HydrogenAcceptor", x=12.3, y=4.5, z=8.1, radius=0.8)
query.add_feature("HydrogenDonor", x=10.0, y=4.0, z=8.0, radius=0.8)
query.add_feature("Aromatic", x=11.0, y=6.0, z=8.5, radius=1.1)
hits = engine.search("library_db", query, threads=4, export="hits.sdf")
for hit in hits:
    print(hit.molecule_id, hit.rmsd)
```

The query coordinates must use the same coordinate frame and units as the
molecules in the database. For externally derived pharmacophores, see the
[Python API guide](docs/python_api.md).

## Build and run

- [Native Windows quickstart](docs/windows_quickstart.md) (a portable package
  artifact is available from the successful [GitHub Actions run](https://github.com/arthuc01/pharmer/actions/runs/47388694876)).
- [Build instructions](docs/building.md) for the reproducible Linux reference.
- [Validation status](docs/validation.md).
- [Benchmark harness and dataset guidance](docs/benchmarks.md).
- [Development plan](docs/development_plan.md).

Builds and tests use development dependencies. End users of the Windows ZIP
will not need Docker, WSL, Conda, a compiler, or administrator privileges.
