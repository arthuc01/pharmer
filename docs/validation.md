# Validation

## Latest validated state (2026-12-05)

GitHub Actions run 108 passed both platform jobs. The pinned Linux reference
tests passed; the Windows build, regression suite, portable ZIP assembly, and
extracted-package test also passed. The Windows portable ZIP is available
from the [v0.1.0-preview.1 development prerelease](https://github.com/arthuc01/pharmer/releases/tag/v0.1.0-preview.1). The 20,470,039-byte asset has SHA-256
`78d0094633336a7282f7d0a28072fbbdc7ee63ceda38b35646522fbaebbfd2cc`.

GitHub Actions run 90 passed both platform jobs with the expanded aromatic
rotation regression. The pinned Linux reference tests passed; the Windows
build, regressions, portable ZIP assembly, and isolated extracted-package test
also passed. The ZIP is 19,952,011 bytes with SHA-256
`f47caebc4599b12331a1e8d89335a396e076d6079ea1b68c009de97ffd5d0635`; see
[run 90](https://github.com/arthuc01/pharmer/actions/runs/47551603488).

GitHub Actions run 87 passed the pinned Linux reference and native Windows
build, regression, portable ZIP, and extracted-package jobs. The Windows ZIP
is 19,950,971 bytes with SHA-256
`6af94ca5fb43a19c2d9a3320424408a2626e6c60710838650c532b54bf45e507`; see
[run 87](https://github.com/arthuc01/pharmer/actions/runs/47550651151).
The local Windows CTest suite now passes 6/6 groups, including the query
preparation tests. The directional CLI regression also checks aromatic normal
rotations at 25 degrees (accepted) and 70 degrees (rejected), in addition to
reversal, orthogonality, and the existing donor and acceptor cases. These are
fixture-specific results; the direction grid does not define a universal
angular cutoff.

Export timings were also measured for the checked-in benchmark queries using
the existing Windows and Ubuntu indexes. The 4,533-hit SDF export ranged from
0.266-0.310 s on immediate warm Windows runs to 12.467 s on the first run. On
native Linux `/tmp`, immediate warm runs took 0.25-0.28 s while cold-like runs
took 86.4-88.5 s. The report comparator found identical hit IDs, counts,
ranking and RMSDs across platforms. Cache state was not explicitly cleared;
see [`benchmarks.md`](benchmarks.md) for the full timings and limitations.

CI run 83 passed on commit `c503baae4327baaedb378be2b1974a580901f3e9` for the
pinned Linux reference build and the native Windows build, regression suite,
portable ZIP, and isolated extracted-package check. It includes the exhaustive
direction-mask unit test in Release mode. The run is linked from
[`development_plan.md`](development_plan.md). The saved benchmark harness was
also checked against a diverse ChEMBL 37 sample of 249,490 molecules and
498,918 conformers. Independently built Windows and Linux indexes returned
identical hit identities, conformer counts, ranking, and RMSDs for three- and
21-point queries; maximum RMSD delta was 0.0 at tolerance `1e-5`. Both one- and
eight-thread reused-index checks were consistent. Warm searches were about
0.10–0.16 seconds, while optional SDF result export showed substantial
cold-cache cost. Detailed provenance and timings are in
[`benchmarks.md`](benchmarks.md).

The direction-mask unit regression now exercises every direction ID from 0
through 32, adjacent absent bits, a composite mask, and out-of-range values.
Explicit test return codes keep these checks active with Release `NDEBUG` flags.
After the expansion, local Windows and Ubuntu 22.04 CTest suites each passed
all five groups, as did hosted run 83.
The broader donor, acceptor, and aromatic vector checks below remain fixture
based; grid orientation means their measured angular edge is not a universal
cutoff.

## Current evidence

Both Windows/UCRT64 and native Ubuntu 22.04 CTest suites pass 6/6 groups.
All 15 reference CLI tests pass on both platforms, with one documented
expected failure for arbitrary same-size coordinate corruption. Tests now
reject missing spatial roots, out-of-range molecule offsets, invalid root
split types and boundaries, invalid external page references, and page-link
cycles. The generated 7,000-record index is infrastructure for exercising
external pages, not a benchmark dataset. A same-size
corrupted `molPos` is now rejected before Pharmer uses it to read a mapped
molecule or accepts its molecule ID. This is a bounds guard, not a checksum:
the existing expected-failure test that changes a same-size coordinate field
still demonstrates that arbitrary point-data corruption may go undetected.

GitHub Actions run 74 passed on commit `f562cec8e640cda765f0c0aadc844409256ff7da`.
The pinned Linux reference build and CTest passed, as did the native Windows
build, CTest, portable ZIP assembly, and isolated extracted-package tests.

GitHub Actions run 77 passed on commit `16578f1861be9517f51171fcf4e43c3ce8171dfc`.
The pinned Linux reference regression and native Windows build, regression,
portable ZIP packaging, and isolated extracted-package checks all passed. The
Windows artifact is available from
[run 77](https://github.com/arthuc01/pharmer/actions/runs/47490830533); its
19,937,526-byte Actions archive has SHA-256
`0e30575aa982c26840a5f9e4b968d3b475e92561c869c9611e9cab93ba6e3c84`.

After the directional regressions were expanded on 2026-12-05, local CTest
passed all five groups on Windows/UCRT64 and the pinned Linux reference build.
The reference CLI suite passed 11 cases on each platform, with the known
same-size database-corruption case still marked as an expected failure.

On 2026-12-05, the benchmark preparer created a CC BY-SA 3.0 ChEMBL 37 set
with 9,974 unique molecules and 19,944 conformers. Windows and Linux built
separate indexes and both reported 9,974 molecules/19,944 conformers. A
16-feature query matched the two conformers of molecule ID 0 at RMSD
`0.00060913194`; three repeated eight-thread searches had identical ranked
hits and exact RMSDs. The cross-platform report comparison passed with maximum
RMSD delta 0.0 at tolerance `1e-5`. Thirteen requested molecules failed
embedding and four generated one rather than two conformers; the preparation
manifest records both. Dataset and report details are in
[`benchmarks.md`](benchmarks.md). This is moderate-scale correctness evidence,
not the thousand- or million-molecule multi-conformer performance measurement.
The separate 249,490-molecule / 498,918-conformer benchmark is now documented
below and in [`benchmarks.md`](benchmarks.md).

GitHub Actions run 70 passed on commit `902ddb67743fbb2778609b6c55f8562cb53d5bd2`:
the pinned Linux reference build and CTest, native Windows build and CTest,
portable ZIP assembly, and extracted-package tests with isolated `PATH` all
passed. The package artifact is available from
[run 70](https://github.com/arthuc01/pharmer/actions/runs/47480061845).
Separately, the native Linux million-molecule comparison and the benchmark
comparator tests passed locally on 2026-12-05; the detailed result is in
[`benchmarks.md`](benchmarks.md).

As of 2026-12-04, Windows Actions runs 56, 57 and 58 passed the native build, regression
tests, portable ZIP assembly, and isolated extracted-package smoke test. The
development ZIP from [run 58](https://github.com/arthuc01/pharmer/actions/runs/47388694876)
has artifact SHA-256 `f8587deeca935f4a6b76f8a1b5061f83ddd9d5bd9db60443ccd5553e110b226a`.
A fresh local Linux build in the pinned reference container passed all four CTest
groups, including the timing-diagnostic test. Hosted Linux runs 55 through 58
failed during apt setup, before compilation, as `snapshot.ubuntu.com` returned
HTTP 500/502/503 errors. These Linux CI failures do not substitute for the
successful local reference test, and they do not validate the hosted Linux job. These Linux CI failures do not substitute for the successful local
reference test, and they do not validate the hosted Linux job.

The pinned Linux reference and a locally built native Windows x86-64 MinGW-w64
executable both passed the `reference_cli` and `python_api` integration tests
on 2026-12-03. GitHub Actions run 48 also passed Linux and Windows builds and
regression tests, Windows ZIP assembly, and the extracted-package smoke test
with `PATH` restricted to the bundle and Windows system directory. The hosted
extracted directory contained spaces and a non-ASCII character; the test ran
from outside it and used an input SDF path with a non-ASCII character. The package
smoke test creates a query from the included phenol SDF, builds a database,
searches it, checks result identity and RMSD, and exports SDF. The Python test
also constructs and reloads a JSON query, inspects CLI help, and verifies that
subprocess timeouts and native failure diagnostics preserve captured output.

GitHub Actions run 51 passed the Windows build, all four CTest cases, portable
ZIP assembly, and the isolated extracted-package smoke test. A fresh Linux
executable build from the current workspace source also passed a direct
duplicate-coordinate CLI check in the cached reference image. That image lacks
Python, so this local build used `BUILD_TESTING=OFF`: `dbcreate` indexed the
phenol fixture as one molecule and one conformation, the valid query returned
molecule ID 0 at RMSD `0.00042719606`, and the query with a duplicate Aromatic
coordinate returned `NumResults: 0`. Run 51's pinned Linux image build
succeeded, and its Linux CTest suite passed 4/4 tests. Both platform jobs in
run 51 passed.

GitHub Actions run 47 built the pinned Linux image but exposed that the image
lacked Python, which CMake requires for interpreter discovery and the test
suite. The reference image now installs Python 3 from the pinned Ubuntu
snapshot. Run 48 passed both Linux build/regression and the Windows package
workflow. The local Linux reference build and CTest also passed 4/4 tests.

On 2026-12-04, the latest local extracted Windows package was checked against
the current `build-win/pharmer.exe` (SHA-256
`5aace6405251424593c245af0bcb9e1947a31e4a9d7313585b2be29a183f61be`). With
the package's bundled DLLs and Open Babel data, `tests/test_portable_package.py`
passed with `PATH` reduced to the bundle and Windows system directory, and all
four `tests/test_python_api.py` tests passed. The package executable also found
the first molecule in a one-record Windows database using its 21-feature
generated query: molecule ID 0 at RMSD `0.0005121404`. The database was created
with the current Windows build from ChEMBL 37 record `CHEMBL588828`; the pinned
Linux reference returned the same ID and RMSD. This validates the package
executable against that query and fixture, not the full 250,000-record library.
The full local Windows CTest suite also passed on this date (4/4 tests), with
the direct CLI tests pointed to the ASCII-path Open Babel runtime tree.
The pinned Linux reference CTest suite passed on the same source commit on
2026-12-04 (4/4 tests); the reference build completed before those tests ran.

Expected observed result for the phenol query:

| Check | Linux reference | Native Windows |
|---|---:|---:|
| Molecules / conformations indexed | 1 / 1 | 1 / 1 |
| Hits | molecule ID 0 | molecule ID 0 |
| RMSD | 0.00042719606 | 0.00042719606 |
| SDF `rmsd` tag | present | present |
| Repeated / 1 and 2 thread search | pass | pass |
| Unicode and space paths | pass | pass |

A query that replaces one required phenol point with `PositiveIon` returns no
hits, as expected for the neutral phenol fixture. A query generated from a
phenol SDF rigidly rotated 90 degrees and translated by `(5, -3, 2)` still
matches the original database molecule ID 0 at RMSD `0.00042719601` on both
platforms.

The larger fixed feature panel also ran on both platforms. It contains phenol,
acetaminophen, adenine, benzoate, guanidinium, imidazole, and p-aminobenzoate.
The database reports seven molecules/conformations on each platform, and the
per-query hit identity sets agree exactly:

| Query | Hit molecule ID and RMSD (Linux and Windows) |
|---|---|
| phenol | 0: `0.00042583054`, 1: `0.0025235347` |
| acetaminophen | 1: `0.00028816977` |
| adenine | none |
| benzoate | 3: `0.00055471977`, 6: `0.0016099244` |
| guanidinium | none |
| imidazole | 5: `0.00041305678`, 2: `0.0049537383` |
| p-aminobenzoate | none |

The three queries with no hits each include points at repeated coordinates
across feature classes. Truncating each to its first three query points
produces a self-hit on both platforms. The cause of the full-query misses has
not been isolated. `Corresponder.h` documents and implements one-to-one point
correspondence; this may explain failures when overlapping feature classes
share target points, but that causal link remains unverified. The misses are
recorded as observed baseline results, not treated as successful positive
matches. Feature perception across the panel is checked against expected
classes; the expected per-query hit identity sets and the three first-point
diagnostic searches are tested on both builds.
Search ranking and RMSDs are also checked against the Linux reference values
with an absolute tolerance of `1e-5`.

A tolerance-neighborhood check uses a three-point acetaminophen query, moves
one point by `0.2` coordinate units, and applies a uniform query radius of
`0.103` or `0.104`. The lower radius returns no hit; the higher radius returns
molecule ID 0 at RMSD `0.079571873`. This narrow bracket agrees on Linux and
Windows and is tested after regenerating the query from the fixed SDF fixture.
The nearest tested floating-point edge is `0.1034412906940029`: the immediately
lower representable radius is rejected, while the edge and the next value above
it are accepted on both builds. This establishes inclusivity for this fixture
and transformation, not for every query geometry.

A separate acetaminophen SDF with two distinct conformers and the same title is
indexed as one molecule and two conformations on both platforms. A query from
the first conformer returns both conformations with distinct internal data
locations and RMSD `0.00046565995` (absolute tolerance `1e-5`). The native CLI
does not expose a stable conformer ordinal in its result row.

The separate biphenyl fixture exercises repeated features of the same types.
Its generated query contains two `Aromatic` and two `Hydrophobic` points. The
full query returns the source molecule on both platforms at RMSD
`0.00037802677` (absolute tolerance `1e-5`).

An acetaminophen query with two separated donor points also checks directional
constraints. Its generated query self-matches; replacing both donor vectors
with an orthogonal direction returns no hits on either platform. Rotating one
donor vector around a perpendicular axis preserves the hit at 50 degrees and
removes it at 55 degrees on both platforms. For the same molecule, a restricted
three-point query accepts the reversed aromatic plane normal and rejects an
orthogonal normal. Orthogonalizing both acceptor vectors in the full query also
removes the hit; changing one acceptor alone does not, because this fixture has
alternate feature correspondences. Source inspection shows vectors are
quantized onto 32 sphere directions and matched using a 60-degree neighborhood
for donor/acceptor vectors and a 45-degree neighborhood for aromatic vectors;
the observed edge depends on grid orientation, so there is no single smooth
global cutoff to claim. These are focused fixture checks, not a broad
directional validation matrix.

A degenerate query that appends an exact duplicate of its Aromatic feature
coordinate to the valid phenol query is rejected as an empty match on both
platforms. The baseline phenol query returns molecule ID 0 on both, while the
duplicate-coordinate query exits successfully and reports zero results. The
regression is included in `tests/test_reference_cli.py`; the Windows CLI suite
passed all 11 tests on 2026-12-05 (one test is an expected failure for known
same-size database corruption).

Malformed JSON and truncated metadata, length-bin, point-data, and spatial
index files are also exercised. The loader now rejects these structural
truncations with an error instead of aborting. New databases include a
`pharmer-abi` sidecar with the project version, platform, architecture,
compiler version, and Open Babel version. A mismatched marker is rejected
before database files are mapped. A test removes the marker and confirms that
legacy databases without it still search successfully.

A same-size point-data corruption was also tested. Flipping one bit at byte
offset 14 in `w0/pointData_10` leaves its length valid; `dbsearch` exits
successfully but changes the phenol hit RMSD from `0.00042719606` to
`0.059482779`. Flipping the next byte removes the hit without an error. The
regression test for rejecting this mutation is marked expected-failure because
the legacy binary data has no checksum. The build marker prevents accidental
cross-build reuse for newly created databases, but it does not detect arbitrary
same-size content corruption or cover every dependency/build option. Databases
should be kept with the exact build that created them.

Cross-platform database reuse was also probed directly. Windows rejects a
Linux-created database because the spatial-index page length does not match
the Windows page layout; Linux rejects a Windows-created database because the
binary length-bin file has the other platform's layout. Both fail during
database loading with an error. Treat each database as specific to its
platform, compiler and dependency build.

These are still small generated cases, not a complete equivalence claim. The
test databases are created and searched within each platform. Binary database
page layouts differ between tested Windows and Linux builds; do not move a
database between platforms or compiler/dependency builds.

The packaged Python wrapper supports package directories with spaces and
non-ASCII characters by creating a temporary ASCII drive alias for Open Babel
runtime data. The native `pharmer.cmd` launcher still requires an ASCII-only
package path. The extracted-package smoke test exercises the Python route and
also uses a non-ASCII input filename.

## Why binary mode matters

The first Windows integration test returned no hits. Investigation showed
that the C runtime had opened raw database/index files in text mode, converting
embedded LF bytes and expanding the 64-byte triplet records. Database `FILE*`
streams are now opened in binary mode. After the fix, point records are 64
bytes on both systems and both searches return the baseline hit. Geo page
records still have different platform layouts and remain incompatible.

## Coverage and remaining checks

The fixed feature panel covers aromatic, donor, acceptor, positive-ion,
negative-ion and hydrophobic feature perception. Additional checks cover a
two-conformer record, rigid rotation/translation, a known negative query,
repeated single/multithreaded searches, RMSD ranking, a narrow tolerance
neighborhood, malformed JSON, structural truncation of database files, and
cross-platform database incompatibility. These results establish agreement
for these fixtures only; they do not prove equivalence across all molecules or
query types.

Additional ChEMBL 37 sets contain 995, 9,987, and 49,914 unique molecules,
each with one conformer per molecule. On the 9,987-molecule set, a three-point
query produced the same 407 ranked hit identities and exact RMSDs on Windows
and Linux, including consistent results with 1 and 2 threads. On the
49,914-molecule set, both platforms indexed all 49,914 generated conformers
and returned the same 877 ranked conformer hits across 788 molecules with
exactly matching RMSDs. Windows repeated results were consistent at 1, 2, 4,
and 8 threads. RDKit's strict sanitizer rejected three SDF records, but
Pharmer's Open Babel path indexed all records on both platforms. The
new report comparator was also run against the saved Windows and Linux
49,914-molecule reports on 2026-12-04. It passed with matching input hashes,
788 hit molecules, matching conformer-hit counts, exact RMSDs (maximum delta
0), and successful thread-consistency checks on both reports. The
995-molecule set's original 17-point self-query missed on both platforms.
Source tracing found a mismatch: database triplets encode the average of a
multi-vector donor/acceptor point (except `Aromatic`, whose opposite vectors
represent an unoriented plane), while query triplets used only the first
vector. `PharmaPoint::matchingVector()` now supplies the same representative
to both paths. This preserves the existing directional search and grid rules
while making query-side encoding match the indexed target encoding.

After the fix, the full queries for adenine, guanidinium and
p-aminobenzoate each return their source molecule in the seven-molecule panel.
Windows and Linux agree on all hit identities and RMSDs within `1e-5`; the
regression test asserts the complete ranked hit rows. The original 17-point
ChEMBL query now returns molecule ID 0 at RMSD `0.00056639564` on both
platforms, identically at one and two threads. The 49,914-molecule set's
14-point self-query for its first compound also returns molecule ID 0 at RMSD
`0.00066871679` on both platforms, identically at 1, 4, and 8 threads. The
shared representative-vector fix resolves the earlier multi-vector self-match
failures. Broader directional geometries, same-size database integrity, and
ranking coverage remain open. A larger single-conformer cross-platform run is
available for 249,466 diverse ChEMBL 37 molecules, as detailed below.

An additional 14-point query for ChEMBL 37 record `CHEMBL1917206` exposed a
direction-mask width bug. `extraFails` tested a 64-bit direction mask with
`1 << extra`, where `1` was 32-bit even though direction IDs range through 32.
The shift at direction 32 was undefined and could reject a valid match when
that feature was an extra constraint. The check now uses a width-safe helper;
`tests/test_direction_mask.cpp` covers direction bit 32 and out-of-range
values. After the fix, the query returns molecule ID 0 at RMSD
`0.00050069334` on both platforms using the 9,987-record databases, identically
with one and two threads. The three feature-panel self-hits and this larger
query now pass. Broader directional geometries, duplicate-coordinate cases,
same-size database integrity, and ranking coverage across additional queries
remain open. Multi-conformer performance is measured through 249,490 diverse
molecules; one-million-molecule multi-conformer performance and cold-start
behavior under controlled cache conditions remain unvalidated.

### 249,466-molecule cross-platform comparison

On 2026-12-04, the Windows build and pinned Linux reference build each indexed
all 249,466 molecules and conformers in the ChEMBL 37 sample. The sample has
one generated conformer per molecule. The saved reports for three- and
21-feature queries were compared by hit identity, conformer-hit count, ranking
and RMSD using tolerance `1e-5`. The comparison passed with no platform-only
hits, matching result order, and maximum RMSD difference of zero for both
queries. The three-feature query returned 4,755 conformer hits across 4,307
molecules; the 21-feature query returned one molecule on each platform.
Single/multithreaded repeated results were consistent in both reports.

Warm subprocess search medians were under one second on Windows and roughly
0.9-1.6 seconds in the Linux Docker/WSL2 reference environment. However, the
first Windows one-thread three-feature invocation took 497.6 seconds wall
time, while Pharmer's internal search timer reported 0.64 seconds. Database
loading occurs before that internal timer. The one-minute target is therefore
met by the measured warm searches, but not by this first end-to-end invocation.
The Linux timings include access to a Windows-mounted workspace and do not
represent native Linux performance. The benchmark details and report hashes
are recorded in [benchmarks](benchmarks.md); large data and reports remain
outside Git.

### 998,071-molecule native Linux comparison

On 2026-12-05, the pinned Linux reference executable built a database from the
same ChEMBL 37 SDF used by the Windows million-molecule run. Both platforms
indexed 998,071 molecules and conformers. Eight-thread searches for the same
three- and 21-feature queries returned identical hit sets, conformer hit
counts, ranked order, and RMSDs; the maximum observed RMSD difference was
zero. Both engines produced repeat-consistent results. The Linux build took
3,988.97 s, produced a 98,748,217,069-byte database, and peaked at
18,797,522,944 bytes working set. Warm searches were well below one second;
the separate 19,984-hit SDF export took 432.41 s and produced 50,371,821
bytes. See [benchmarks](benchmarks.md) for query hashes, per-repeat timings,
cache-state limits, and comparison report locations.

Database access now rejects out-of-range point-data molecule offsets before
reading molecular payloads. Spatial-index traversal also checks for a missing
root page, out-of-range child-page references, recursive page cycles, invalid
split types, and split boundaries outside the active point range. Corruption
regressions cover an out-of-range point offset, a missing spatial root for
nonempty point data, invalid spatial-root split types and boundaries, an
out-of-range child-page reference, and a cyclic page reference. The latter two
use a synthetic index built by repeating seven redistributable molecular
fixtures 1,000 times to create external spatial pages; this is an integrity
stress test, not performance evidence. These tree mutations force traversal
past the normal small-range cutoff. Arbitrary same-size coordinate or
fingerprint changes remain undetected because the legacy files have no content
checksums.

Remaining before a stable release: investigate a practical integrity check for
same-size database corruption; broaden directional-boundary coverage and
ranking/thread-consistency cases; measure multi-conformer screening beyond
249,490 diverse molecules; assess cold-start performance under controlled
cache conditions; and validate each release candidate before publishing. The
249,490-molecule sample's cold/cache outliers remained below one minute, but
cache conditions were not controlled and optional large-result SDF export was
much slower.
No stable release should be made until the remaining validation is resolved or
clearly bounded and documented.
