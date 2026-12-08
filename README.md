# PharmerPortable

Pharmer is an exact, indexed 3D pharmacophore search engine. This repository
preserves the original C++ search implementation and adds a native Windows
port, a Linux reference build, and a small Python subprocess API.

**Status:** development prerelease, not a stable release. The original C++
search implementation is retained. Download the [Windows x86-64 portable
ZIP](https://github.com/arthuc01/pharmer/releases/download/v0.1.0-preview.1/pharmerportable-windows-x86_64.zip).
The pinned Linux reference build and native Windows x86-64 build pass their
regression suites; [Actions run 108](https://github.com/arthuc01/pharmer/actions/runs/48064133991)
passed Linux and Windows CI, including portable ZIP packaging and an isolated
extracted-package test. The package also passed with paths containing spaces
and non-ASCII characters. A seven-molecule feature panel, repeated-feature
case, two-conformer fixture, rigid transforms, directional constraints, and
large-library comparisons show matching Linux/Windows hit identities and
RMSDs. The 249,466-molecule ChEMBL 37 benchmark produced identical results for
three- and 21-point queries. On Windows, warm searches against a 998,071-
molecule ChEMBL sample took 0.166–0.171 s and 0.115–0.119 s respectively;
the cold three-point invocation took 91.94 s and its index was 93.22 GiB. A
cross-platform million-molecule comparison passed with exact hit identities
and RMSDs. A 249,490-molecule, 498,918-conformer ChEMBL sample also matched
across platforms; warm searches took 0.10-0.16 s for the tested queries. The
9,974-molecule, 19,944-conformer validation also passed. One-million-molecule
multi-conformer performance remains unmeasured. See [benchmarks](docs/benchmarks.md)
and [validation](docs/validation.md).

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

- [Native Windows quickstart](docs/windows_quickstart.md) (download the
  [Windows prerelease ZIP](https://github.com/arthuc01/pharmer/releases/download/v0.1.0-preview.1/pharmerportable-windows-x86_64.zip)).
- [Build instructions](docs/building.md) for the reproducible Linux reference.
- [Validation status](docs/validation.md).
- [Benchmark harness and dataset guidance](docs/benchmarks.md).
- [Development plan](docs/development_plan.md).

Builds and tests use development dependencies. End users of the Windows ZIP
will not need Docker, WSL, Conda, a compiler, or administrator privileges.
