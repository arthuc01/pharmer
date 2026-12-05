# Pharmer pharmacophore format

This describes behavior found in upstream commit
`2190ad7189d8a80abd26b3b89e2f436be559441e`. Common fields and search behavior
have been exercised against the pinned Linux reference and native Windows
builds. Donor, acceptor and aromatic direction behavior has focused executable
checks; optional feature edge cases remain source-audited only. Those details
are not a complete executable compatibility guarantee.

## Supported query inputs

`dbsearch` selects a parser from the file extension:

| Extension | Parser |
|---|---|
| `.json`, `.query` | Pharmer JSON session format |
| `.ph4` | MOE PH4 (the source notes that this parser is only lightly checked against an official description) |
| `.pml` | PML |
| `.txt` or no extension | Pharmer text format |
| `.sdf` | Not accepted by `dbsearch`; the native extension allow-list omits it. SDF is supported for molecule input/output and query generation instead. |

The JSON parser reads a top-level `points` array. The query is rejected unless at least three points survive parsing. Pharmer builds its query from point triplets, so a query with fewer than three usable features cannot search.

## Default feature names

The default molecule feature definitions in `pharmarec.cpp` are:

- `Aromatic`
- `HydrogenDonor`
- `HydrogenAcceptor`
- `PositiveIon`
- `NegativeIon`
- `Hydrophobic`

These exact names are used in JSON. They map to Open Babel SMARTS-based feature perception. A feature name that does not resolve to a configured pharmacophore class is skipped by the JSON reader. Custom feature definitions can be loaded with `-pharmaspec`; their names then depend on that file.

Default radii used when Pharmer constructs perceived points from molecules are:

| Feature | Perceived-point default radius |
|---|---:|
| `Aromatic` | 1.1 |
| `HydrogenDonor` | 0.5 |
| `HydrogenAcceptor` | 0.5 |
| `PositiveIon` | 0.75 |
| `NegativeIon` | 0.75 |
| `Hydrophobic` | 1.0 |

These are defaults for points constructed from the built-in feature definitions. The JSON reader separately defaults an omitted query-point `radius` to `0.1`, so generated session JSON should be retained rather than dropping radius fields.

## JSON point fields observed in source

```json
{
  "points": [
    {
      "name": "HydrogenAcceptor",
      "x": 12.3,
      "y": 4.5,
      "z": 8.1,
      "radius": 0.5,
      "size": 1,
      "enabled": true,
      "vector": [
        { "x": 1.0, "y": 0.0, "z": 0.0 }
      ],
      "vector_on": true
    }
  ]
}
```

Source-observed fields and behavior:

| Field | Behavior in JSON reader |
|---|---|
| `name` | Feature-class name. Unknown classes are skipped. |
| `x`, `y`, `z` | Coordinates converted to doubles. Pharmer does not convert coordinate units. |
| `radius` | Point matching radius; defaults to `0.1` when omitted in JSON. |
| `size` | Defaults to `1`. |
| `enabled` | If present and false, the point is skipped. |
| `minsize`, `maxsize` | Optional; defaults are `0` and `UINT_MAX`. |
| `requirement` | Writer emits `required`, `optional`, or `notpresent`. Reader source has a field-check inconsistency: it tests `required` but reads `requirement`. As a result, the emitted non-required values may not be restored. Verify before relying on optional or negative points. |
| `vector` | Array of objects with numeric `x`, `y`, `z`; the reader stores these as directional vectors. |
| `svector` | Alternative single vector object with numeric `x`, `y`, `z`. |
| `vector_on` | When false, supplied `vector`/`svector` data is ignored. |

The parser also accepts points named `ExclusionSphere` with `x`, `y`, `z`, and a positive `radius`. The exclusion test is inclusive: a point on the sphere boundary is considered excluded.

## Coordinates, radii, matching, and RMSD

Pharmer reads coordinates directly as doubles and does not perform a unit conversion. Molecule coordinates come from Open Babel and query coordinates come from the query parser. For SDF/MOL files, coordinates are in Angstroms; use Angstroms for externally supplied JSON query coordinates and keep both in the same reference frame. The phenol and acetaminophen fixtures were experimentally checked against the pinned Open Babel builds.

Source-level matching facts:

- The correspondence search enforces a one-to-one mapping between query points
  and indexed target points. Do not assume one target point can satisfy two
  query points, including overlapping feature classes.
- Each point receives weight `1 / radius²` for the default weighted alignment.
- The weighted fit must have weighted RMSD no greater than `1.0`, and each matched feature displacement must be no greater than its point radius.
- The result value used by `-max-rmsd` and the default RMSD sort is the unweighted RMSD of the selected weighted alignment.
- `-unweighted-rmsd` computes an unweighted alignment instead.
- At least three points are required; all possible point triplets are initialized from the parsed query.

The core one-to-one matching, weighted fit and reported RMSD behavior are
consistent with tested fixture searches. Direction vectors are quantized to
one of 32 sphere directions; the native search uses a 60-degree neighborhood
for donor/acceptor vectors and a 45-degree neighborhood for aromatic vectors.
When a point contains multiple vectors, Pharmer uses their arithmetic mean
for donor/acceptor direction matching; `Aromatic` uses its first vector and
accepts either normal direction. Query-triplet and indexed-target encoding
now use the same representative vector. A mismatch in the original port, in
which query triplets used only the first donor/acceptor vector while indexed
targets used the mean, caused three full-feature self-queries to miss; the
regression is covered by the adenine, guanidinium and p-aminobenzoate fixtures.
This makes observed acceptance depend on the vector's position relative to
the sphere grid rather than one smooth global cutoff. On the acetaminophen
fixture, one donor vector rotated around a perpendicular axis remains accepted
at 50 degrees and is rejected at 55 degrees on both builds. Orthogonal donor
vectors also remove the self-hit. Reversing an aromatic plane normal preserves
a restricted three-point hit, while an orthogonal normal rejects it.
Orthogonalizing all acceptor vectors in the full acetaminophen query removes
the hit; a single changed acceptor can still match through alternate feature
correspondences. Duplicate-coordinate feature behavior and optional/not-present
feature behavior remain unvalidated. The tested
inclusive point-radius edge is documented in `validation.md`.

## Query-generation note

The reliable route is to run `pharmer pharma -in ligand.sdf -out query.json`, inspect the resulting JSON, and preserve the feature coordinates and vectors it emits. The `pharma` command can also convert existing JSON/query, PH4, PML, and text inputs into Pharmer output formats. Externally generated pharmacophores should be converted to the same coordinate units and written with at least three supported points. SDF is not a supported `dbsearch` query format in the original CLI; use a generated JSON query instead.
