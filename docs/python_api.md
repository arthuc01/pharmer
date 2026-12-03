# Python API

The `pharmer` package is a thin wrapper around the original native CLI and
uses only Python's standard library. No compiled Python extension is used.
The package files can be imported from the repository or installed from a
future portable distribution; Python packaging metadata is still pending.

## Executable lookup and errors

`Pharmer(executable=None, timeout=None)` searches, in order, an explicit path,
`PHARMER_EXECUTABLE`, a sibling `bin/pharmer[.exe]` directory, and `PATH`.
The timeout is in seconds and applies to each command. A per-call timeout can
override it. `PharmerError` includes captured `stdout` and `stderr`; a timeout
raises `PharmerTimeoutError`.

`capabilities()` reads the executable's observed `--help` output and returns
its command and option names, the Python wrapper version, and
`native_version=None`. The original CLI has no native version command, so the
wrapper reports that absence instead of guessing the executable version.

## Query construction

`Pharmacophore.add_feature(name, x, y, z, radius=0.1, size=1, vector=None)`
adds one point. At least three points are required. Coordinates and vectors
are numeric values and are passed through without unit conversion. Use the
same units as the molecule coordinates used to create the database; SDF
coordinates in the validated fixture are Angstroms. Radius must be finite and
positive. An optional vector may be one `{x, y, z}` object or a list of them.
The wrapper writes native-supported JSON fields only.

The known built-in names are `Aromatic`, `HydrogenDonor`,
`HydrogenAcceptor`, `PositiveIon`, `NegativeIon`, and `Hydrophobic`. Custom
names require matching definitions in the Pharmer database's pharmacophore
specification. The native JSON parser skips names it does not recognize.

`Pharmacophore.load(path)` and `.save(path)` read and write a top-level
`{"points": [...]}` JSON object. Feature `name`, `x`, `y`, and `z` are
required by this wrapper; native defaults are radius `0.1` and size `1`.
Default perceived radii are 1.1 for Aromatic, 0.5 for HydrogenDonor and
HydrogenAcceptor, 0.75 for PositiveIon and NegativeIon, and 1.0 for
Hydrophobic. These are perception defaults, not mandatory query radii. The
wrapper validates finite vector components, size bounds, enabled feature
count, and positive radii before saving or searching.

Directional vectors are supplied by generated features or by the caller.
`vector_on: false` disables vectors in native JSON. Pharmer's JSON
`requirement` reader has a source-level key inconsistency; the Python API does
not claim support for optional/not-present feature semantics and rejects those
requirements instead of passing them through. Generated queries should be
preserved if they contain directional information.

## Methods

- `generate_pharmacophore(input_file, output)` invokes `pharma` and returns
  the validated JSON query.
- `create_database(input_file, database, threads=1)` invokes `dbcreate`; the
  output directory must not already exist.
- `search(database, query, threads=1, max_rmsd=None, sort_by_rmsd=True,
  export=None)` invokes `dbsearch` and returns `SearchHit` values. `query` may
  be a `Pharmacophore` object or a supported query file. `export` may be an
  `.sdf`, `.txt`, or `.gz` output path supported by the native CLI. `.csv`
  writes a header and structured result columns with Python's CSV writer.

Molecule inputs to `generate_pharmacophore` and `create_database` use the
bundled Open Babel 2.4.1 format plugins. SDF is covered by the regression
fixtures; other formats depend on the corresponding plugin being present and
have not been exhaustively validated. Native query input formats are listed
in [pharmacophore_format.md](pharmacophore_format.md); SDF is not a search
query format.

`SearchHit` has `rank`, `rmsd`, `molecular_weight`, `rotatable_bonds`,
`molecule_name`, `molecule_id`, and `conformer_location`. `molecule_id` is
Pharmer's database molecule ID; it is not guaranteed to be a source-file row
number if the database was built from multiple files or filtered molecules.
`conformer_location` is the native result row's internal molecular-data
location, not a stable conformer ordinal. The original CLI does not emit its
stored conformer index as a result field. Treat the location as opaque and
meaningful only with the database build that produced it.

The native default weighted alignment uses point weights `1/radius²`, checks
each point displacement against its radius, and reports the unweighted RMSD
of the selected alignment. `-max-rmsd` filters by that reported value.
`-unweighted-rmsd` exists in the CLI but is not yet exposed by this wrapper.

## External pharmacophore example

Convert feature coordinates from an external model, ensuring its coordinate
unit and reference frame match the library conformers. Supply at least three
recognized features:

```python
from pharmer import Pharmacophore

query = Pharmacophore()
for feature in external_features:
    query.add_feature(
        feature.name,
        x=feature.x_angstrom,
        y=feature.y_angstrom,
        z=feature.z_angstrom,
        radius=feature.tolerance_angstrom,
        vector=feature.direction_vector,  # omit when feature has no direction
    )
query.save("external_query.json")
```

Validate custom names against the database pharmacophore specification. The
native CLI is authoritative for accepted query semantics.
