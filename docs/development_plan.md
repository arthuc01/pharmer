# PharmerPortable development plan

## Objective

Port original Pharmer to native Windows while retaining Linux support, scientific algorithms, licensing and attribution. Establish the reference behavior first, then finish portability, package, Python API, validation, and benchmarks.

## Progress record

| Phase | State | Evidence / remaining work |
|---|---|---|
| Repository audit | Complete | Original upstream commit `2190ad7189d8a80abd26b3b89e2f436be559441e` preserved by tag `upstream-original-2015-02-19`; findings in `portability_audit.md`. |
| Linux reference build | Passing initial fixture | Docker toolchain pins Ubuntu image digest and apt snapshot, Open Babel 2.4.1 and JsonCpp 1.7.4 commits, plus Python 3 for CMake and integration tests. The pinned image built and passed GitHub Actions runs 48, 59, 61, 63, 64, and 65. A fresh local pinned-container build with `BUILD_TESTING=ON` passed CTest 4/4 on 2026-12-04. A native Ubuntu 22.04 WSL build using the pinned Open Babel and JsonCpp source commits passed CTest 5/5 on 2026-12-05. |
| Native Windows port | Passing initial fixture | MinGW-w64/UCRT64 build against Open Babel 2.4.1 built and ran locally. The local Windows CTest suite passed 5/5 groups on 2026-12-05, including CLI, Python API, benchmark, direction-mask, and required-package-license checks. Python API supports a path with spaces/non-ASCII characters. |
| Database behavior | Small cross-platform panel | Seven-molecule hit identity sets and RMSD ranking agree on Linux and Windows. Binary database writes now use binary file modes. New databases carry a `pharmer-abi` sidecar; Windows rejects a mismatched marker and still accepts a legacy database with no marker. Raw database page layouts differ; cross-platform database reuse is unsupported. |
| Python API | Initial implementation | `pharmer/__init__.py` uses only Python standard library; generation, database creation, query construction/loading, search parsing, errors, timeouts, CSV export, and SDF export are covered by integration tests. |
| CI / portable package | Windows CI runs 56-79 passed; hosted Linux reference runs 59-79 passed; current local Linux/Windows suites passed | Runs 48 and 51 passed the pinned Linux image build and reference regressions, plus native Windows build, CTest, ZIP assembly, and extracted-package test with isolated `PATH`. Runs 55-58 passed the Windows build, regressions, ZIP assembly, and extracted-package test; their Linux jobs failed in the Docker apt step with HTTP 500/502/503 responses from `snapshot.ubuntu.com`, before CMake or CTest. Runs 59-79 passed both jobs: the pinned Linux reference build/regressions and native Windows build, regressions, ZIP assembly, and extracted-package test with isolated `PATH`. Run 63's Windows artifact SHA-256 is `0ef13b45429ca2ec177858a7d1129c1e11bd560a932b5e132a0d42e9e5c9e350` (19,926,128 bytes). Run 68's ZIP SHA-256 is `70f223a9152938db9fd0344f6d0d92baa39d32b87c741c96a06f5f947b76ece7`. Run 70 passed on commit `902ddb67743fbb2778609b6c55f8562cb53d5bd2`; its downloadable Windows package artifact is 19,931,095 bytes (GitHub Actions artifact archive digest `5e2112f98bb4d0fb47ad96597e71151609e63b56bcefadf500db30204719f393`). Run 74's Windows artifact is 19,935,612 bytes with Actions artifact archive digest `fb886dfe934c8c25042c4956a83ac495a13a022603b7205fae74e008c7e404dc`. Run 77 passed with the expanded donor, acceptor, and aromatic direction regressions; its Windows artifact archive is 19,937,526 bytes with digest `0e30575aa982c26840a5f9e4b968d3b475e92561c869c9611e9cab93ba6e3c84`. The ZIP was extracted under a path containing spaces and a non-ASCII character. The packager now fails if required third-party license files or the MSYS2 package-version manifest are missing. The earlier run 40 package also passed the isolated package smoke test, all four Python API tests, and a ChEMBL one-record self-query. The package is a development artifact; no stable release. |
| Scientific validation | Feature panel plus 9,987-record self-query | Seven fixed molecules exercise aromatic, donor, acceptor, positive-ion, negative-ion, and hydrophobic perception. A biphenyl fixture verifies repeated aromatic and hydrophobic points; acetaminophen queries reject orthogonal donor vectors, show a 50-degree accepted / 55-degree rejected donor rotation, accept reversed aromatic plane normals, reject orthogonal aromatic normals, and reject simultaneous orthogonalization of all acceptor vectors on both platforms. Linux and Windows hit identities and RMSDs agree; known negative and rigid-transform queries behave consistently. Three previously missing full self-queries now hit after query and target paths were made to share multi-vector H-bond averaging. The 14-point `CHEMBL1917206` query now hits on both platforms after fixing a 32-bit shift against the 64-bit direction mask; its result is identical at 1 and 2 threads, and CTest covers bit 32 directly. A two-conformer record is indexed and searched on both. The nearest representable point-radius edge is tested across both builds; structural truncation errors are covered. New database build markers reject a mismatched platform/compiler/Open Babel identity while marker-free legacy databases remain searchable. The 15-test Windows and Linux reference CLI suites pass with one expected failure for undetected arbitrary same-size coordinate corruption; local CTest passes 6/6 groups. Spatial-index missing roots, invalid splits, out-of-range references, and page cycles are rejected. Remaining evidence gaps are checksum-level detection of arbitrary same-size corruption, broader directional geometries beyond the current fixtures, and one-million-molecule multi-conformer performance. |
| Benchmarks | Diverse ChEMBL 37 through 998,071 molecules measured cross-platform; a 9,974-molecule multi-conformer sample also passed cross-platform comparison; warm one-minute search target met; cold-load and high-volume export costs documented | `scripts/benchmark.py` records per-thread build/search timings, counts, database size, peak working set, repeated-query hits, optional exports, hardware, source revision and executable hash. `scripts/compare_benchmark_reports.py` checks large-run hit identities, conformer hit counts and RMSDs across platforms and selects the baseline thread count with `--threads`. The harness avoids blocking on large result output; its twelve tests cover output capture, timeout, environment metadata, deterministic sampling, cache recovery, comparison behavior, checkpoint writing, stage timing, and reuse of existing indexes. Synthetic stress runs through 250,000 records created >16 GB databases on both platforms, exercising large-file offsets; they use one repeated phenol structure and are not performance evidence for diverse chemistry. The 995-, 9,987-, and 49,914-molecule ChEMBL 37 sets are recorded. On the near-10k set, Linux and Windows returned the same 407 ranked hit identities and exact RMSDs for the three-point query at 1 and 2 threads. The full 17-point query now returns molecule ID 0 at RMSD 0.00056639564 on both platforms, at one and two threads; source tracing identified and fixed the query-side first-vector versus target-side average-vector mismatch. A second three-point query on 9,987 molecules returned 176 hits / 156 molecules (1.56%) with identical results at 1, 2, 4, and 8 threads. On the real 49,914-molecule ChEMBL sample, both platforms indexed every generated conformer and returned identical 877 ranked hits / 788 molecules and RMSDs for the selective three-point query; Windows results also matched at 1, 2, 4, and 8 threads. The new cross-platform report comparator passed on the saved 49,914-molecule reports with matching hit identities and RMSDs. A generated 14-point self-query also returned its source compound with identical RMSD at 1, 4, and 8 threads on both systems. Windows median search wall times were 0.072 s for the three-point query and 0.064-0.067 s for the 14-point query. The Linux wall time includes Windows-mounted Docker I/O; its native CLI time was 0.020 s on the three-point query. ChEMBL 37 page sampling uses 401 evenly spaced catalog offsets. The 249,466-molecule ETKDGv3 sample has one conformer per molecule. Windows and pinned Linux indexes contain all records. The strict two-query comparator passed with identical hit IDs, rank, conformer hit counts and exact RMSDs at tolerance 1e-5; the three-point query returned 4,307 molecules and the 21-point query returned one. Warm search medians were 0.12-0.13 s on Windows and 0.9-1.6 s in the Docker/WSL2 Linux reference environment. The first Windows one-thread three-point invocation took 497.6 s wall time due to cold database-load overhead before Pharmer's internal 0.64 s timer. The full first invocation therefore missed the one-minute target. Database builds took 1,888-5,661 s and produced 23.4 GB indexes. On the 998,071-molecule sample, the Windows index is 93.22 GiB and its first direct three-point search took 91.94 s while paging in the index; later warm searches met the one-minute target. The native Linux reference indexed the same 998,071 molecules in 3,988.97 s into a 91.97 GiB database. Eight-thread hit sets, rankings, conformer counts, and RMSDs matched exactly across platforms for both queries. The Linux 19,984-hit SDF export took 432.41 s. A 9,974-molecule / 19,944-conformer set passed a three-repeat cross-platform query comparison with exact hit identities and RMSDs; cold-start behavior and larger multi-conformer performance remain open. Dataset and result details are in docs/benchmarks.md; reports and datasets remain ignored build artifacts. |
| Documentation | Draft complete; validation synchronized | README, audit, build, Windows quickstart, Python API, pharmacophore format, validation, benchmarks, changelog, citation metadata, and third-party notices are present. |

CI run 61 passed on commit `06662a3c72f1ca864520838b8184978024118601` after adding required package-document, licence-file, and MSYS2 package-manifest checks. The generated Windows ZIP is 19,923,246 bytes with SHA-256 `6e7d10df671f05ebafcbebb4f39e31ea76e4d8e2ea67f315834e155de871a5f4`. Both the pinned Linux reference job and the Windows extracted-package job passed.

CI run 63 passed on commit `9c8eed92225c821d06964402e3243491969eefd5`. The Windows job verified all 69 package versions in `ci/msys2-ucrt64.lock` before compiling, then passed regression and extracted-package checks. The ZIP is 19,926,128 bytes with SHA-256 `0ef13b45429ca2ec177858a7d1129c1e11bd560a932b5e132a0d42e9e5c9e350`. The pinned Linux reference job also passed.

CI run 64 passed on commit `5b3152a78d4e259fb4555b1b6a586861ab217fce`; both Linux and Windows jobs passed. Run 65 passed on commit `7da9a152ea0221b8cc5e12f51633953ff7aebcc3`, including the Windows isolated-package test and Linux reference regressions. A native WSL reference build also passed all five local Linux CTest groups on 2026-12-05, using Open Babel 2.4.1 commit `701f6049c483b1349118c2ff736a7f609a84dedd` and JsonCpp 1.7.4 commit `48d2a69d47bbf92337a09fc1672e1bad39fdde86`.

On 2026-12-05, the Windows CTest suite passed 5/5 groups after adding database build markers. The reference CLI suite passed 11 tests, including rejection of an incompatible marker and successful search after removing the marker from a copied legacy database; one existing same-size corruption case remains an expected failure.

CI run 68 passed on commit `ed83639dc6672f9acb40624d4d822783e10dbdcb`. It compiled the database marker on Linux and Windows and passed both regression/package jobs. The portable artifact is available from [run 68](https://github.com/arthuc01/pharmer/actions/runs/47459386464).

CI run 73 passed on commit `ff025a71`; both the pinned Linux reference and
Windows package jobs passed. The Windows artifact is available from
[run 73](https://github.com/arthuc01/pharmer/actions/runs/47482527065).

CI run 74 passed on commit `f562cec8e640cda765f0c0aadc844409256ff7da`.
The Linux reference tests and native Windows regression, packaging, and
isolated-package checks passed. Its Windows artifact is available from
[run 74](https://github.com/arthuc01/pharmer/actions/runs/47487597911).

CI run 75 passed on commit `04380aea0265407b9a7baf9b6ef3fdc88d0d0b4a`.
Both platform jobs passed. Its Windows artifact archive is 19,936,005 bytes
with digest `72455211c36c6b1b456a1368d0f101ffb9d8e2872650ac5e83e0a849f36262d5`;
see [run 75](https://github.com/arthuc01/pharmer/actions/runs/47488520575).

CI run 77 passed on commit `16578f1861be9517f51171fcf4e43c3ce8171dfc`,
including the expanded donor, acceptor and aromatic direction tests. Its
Windows package artifact is available from
[run 77](https://github.com/arthuc01/pharmer/actions/runs/47490830533).

CI run 79 passed on commit `7617ea6896a99da7e1236ddfe3f8cb21259b22e5`.
The pinned Linux reference job and Windows build, regression, portable ZIP,
and isolated extracted-package checks all passed.

CI run 81 passed on commit `affe714f46bba14fcf4ffefc0fbd5a4c418c73a9`.
The pinned Linux reference job and native Windows build, regression, portable
ZIP, and isolated extracted-package checks passed. Its ZIP artifact is linked
from [run 81](https://github.com/arthuc01/pharmer/actions/runs/47543990791).

CI run 83 passed on commit `c503baae4327baaedb378be2b1974a580901f3e9`,
including the expanded direction-mask test in Release mode. The Linux
reference and Windows build, regression, portable ZIP, and isolated
extracted-package checks passed. The ZIP is 19,942,537 bytes with SHA-256
`34872cc54ed6a66b402d41f0a1e5af5f76e15aa4ae0d3aac44f6060ae4edd6de`; it is
available from [run 83](https://github.com/arthuc01/pharmer/actions/runs/47545646995).

CI run 70 passed on commit `902ddb67743fbb2778609b6c55f8562cb53d5bd2`.
Both the pinned Linux reference regression and the native Windows build,
regression suite, portable ZIP assembly, and isolated extracted-package tests
passed. The Windows artifact is available from
[run 70](https://github.com/arthuc01/pharmer/actions/runs/47480061845).

On 2026-12-05, the pinned native Linux reference build passed all five CTest
groups using GCC 11.4.0, CMake 3.22.1, Open Babel 2.4.1, and JsonCpp 1.7.4.
The million-molecule ChEMBL 37 benchmark completed with 998,071 molecules and
conformers. The eight-thread Windows/Linux comparison passed for both query
hashes with exact hit sets, ranked order, conformer counts, and RMSDs.
`tests/test_benchmark_harness.py` passed 11 tests after the comparator gained
selectable thread-count baselines.

Also on 2026-12-05, a diverse 249,490-molecule / 498,918-conformer ChEMBL 37
sample completed on Windows and native Ubuntu 22.04 Linux. Independently built
indexes contained every input molecule and conformer. The three- and 21-point
queries produced identical hit identities, conformer counts, rank order, and
RMSDs across platforms at eight threads; one- and eight-thread reused-index
checks were consistent as well. Warm searches took about 0.10–0.16 seconds.
Initial cold/cache runs were slower but remained below one minute; optional
large-result SDF export took up to 261 seconds on a cold run. Benchmark output
capture was changed to concurrently drain subprocess pipes after a Windows
file-backed capture truncated result rows. The harness tests now exercise
large simultaneous stdout/stderr and multiple thread counts against one
existing index. Search results and timings are recorded in
`docs/benchmarks.md`; database files are not treated as cross-platform
interchangeable.

The direction-mask unit test was expanded to cover all 33 valid sphere-grid
IDs (0–32), neighboring unset bits, combined masks, and out-of-range values.
Its checks now use explicit failure returns, so Release builds with `NDEBUG`
execute the assertions instead of compiling them away. The updated test
passed as part of both local Linux and native Windows CTest runs (5/5 each);
hosted CI run 83 passed the same source commit on both platforms.

## Development rules

- Preserve the original tagged source and attribution.
- Prefer small platform layers; do not replace Pharmer search algorithms.
- Record only builds, tests, and measurements that ran successfully.
- Keep benchmark datasets outside Git and record source and licence.
- Do not publish a stable release before package and scientific validation pass.

## Current limitations

- The 998,071-molecule ChEMBL 37 benchmark has Windows and native Linux eight-thread builds and search reports. Hit sets, conformer counts, ranking, and RMSDs match exactly for both query sizes. Warm searches met the one-minute target; cold Windows paging took 91.94 s and the Linux 19,984-hit SDF export took 432.41 s. A separate 9,974-molecule / 19,944-conformer ChEMBL panel passed exact cross-platform hit and RMSD comparison. Reports and databases remain in ignored `build` artifacts.
- Scientific evidence covers the fixed feature panel, repeated features, rigid transforms, direction constraints, tolerance boundaries, and diverse ChEMBL multi-conformer sets through 249,490 molecules / 498,918 conformers. Single-conformer ChEMBL sets extend through 998,071 molecules. Broader directional geometries, data-corruption detection, and multi-conformer performance at one million molecules remain open.
- The self-contained Windows ZIP passed hosted extracted-package tests with PATH restricted to the bundle plus the system directory. Actions run 48 passed both platform jobs, the Unicode package-root wrapper check, and the direction-mask regression.
- Windows Actions builds pinned Open Babel 2.4.1 with compatibility patches. `ci/msys2-ucrt64.lock` records the 69-package UCRT64 set from the validated build, and CI rejects package-version drift immediately after setup. Package archives still come from the live MSYS2 repository; the lock detects changes but does not mirror the archived package binaries.
- Database page formats vary between tested Linux and Windows builds. Generate and search a database on the same platform and software build.
- The 249,466-molecule ChEMBL 37 run measured one- and eight-thread database builds and three- and 21-point searches on both platforms. Warm searches were under one minute and the strict hit/RMSD comparator passed. The first Windows one-thread three-point invocation took 497.6 s wall time, so the end-to-end one-minute target is not met for that cold-load case. The 998,071-molecule Windows run met the warm-search target but its first cold three-point invocation took 91.94 s; its large database build took about 2 h 45 min and produced a 93.22 GiB index. The native Linux million-scale build took 3,988.97 s and produced a 91.97 GiB database. The cross-platform comparator passed for both queries; cold-start behavior remains unmeasured under controlled cache conditions. The 9,974-molecule multi-conformer comparison is correctness evidence; performance at 250,000 or one million multi-conformer molecules remains unmeasured.


## Follow-up progress (2026-12-05)

Added `scripts/prepare_chembl_benchmark_queries.py` and checked in canonical
query fixtures derived from ChEMBL 37 CHEMBL588828. Windows regenerated both
fixtures with matching hashes; Windows and Linux searches against the
249,490-molecule / 498,918-conformer indexes matched hit identities, counts,
ranking and RMSDs for one and eight threads. The benchmark documentation now
records the sample preparation command, query hashes and timings, and labels
the older unretained-query export timing as non-reproducible. The expanded
Windows CTest suite passed 6/6 groups after setting temporary storage to E:
(the system C: drive is full). CI run 87 passed both pinned Linux reference regressions and the Windows
build, regression, ZIP assembly and isolated extracted-package checks on this
commit. Run 87 produced a 19,950,971-byte Windows ZIP with SHA-256
`6af94ca5fb43a19c2d9a3320424408a2626e6c60710838650c532b54bf45e507`; see
[run 87](https://github.com/arthuc01/pharmer/actions/runs/47550651151).
The directional CLI regression now brackets aromatic vector behavior with
25-degree accepted and 70-degree rejected rotations, while retaining reversal,
orthogonality, and donor/acceptor cases; its full Windows CTest run passed 6/6.
CI run 90 passed the Linux and Windows jobs with these directional boundary
cases; its Windows ZIP SHA-256 is
`f47caebc4599b12331a1e8d89335a396e076d6079ea1b68c009de97ffd5d0635` (see
[run 90](https://github.com/arthuc01/pharmer/actions/runs/47551603488)).
Measured SDF export for the checked-in queries on both platforms. For the
4,533-hit query, immediate warm export took 0.266-0.310 s on Windows and
0.25-0.28 s on native Linux; cold-like runs took 12.467 s and 86.4-88.5 s,
respectively. The report comparator confirmed identical hits and RMSDs. The
large cold-to-warm spread shows cache behavior remains unvalidated under
controlled conditions. A same-size out-of-range `molPos` corruption is now
rejected before the molecule mmap is accessed; Windows and Ubuntu CTest each
pass 6/6 groups with
the regression. Arbitrary same-size coordinate/fingerprint corruption still
lacks checksum detection and remains an expected-failure test. Remaining
evidence gaps include that general integrity check, broader directional
geometries, and one-million-molecule multi-conformer performance. CI run 93
passed both pinned Linux and Windows packaging/regression jobs; its Windows
ZIP SHA-256 is `30a3a84196848a784efb0bf9e8bbf6ed1da8318c1063e34a66aa86fd8c6bb4ef`
([run 93](https://github.com/arthuc01/pharmer/actions/runs/47556183359)).
CI run 94 passed the documentation follow-up on both platforms. Spatial-index
traversal now checks root-page presence, child page bounds, recursive page
cycles, split types, and split boundaries before following mapped index data.
The updated Windows and Ubuntu CTest suites each passed 6/6 groups locally;
valid reference searches retained the existing hit identities and RMSDs.
CI run 95 passed both hosted jobs on this code: pinned Linux reference
regression and native Windows regression/package/extracted-ZIP validation.
Its 19,956,696-byte Windows artifact has SHA-256
`6a417e2737e1e0d5699d7f692713d15d460bb34cf5ad23686a0881072b85d76b`
([run 95](https://github.com/arthuc01/pharmer/actions/runs/47558517128)).
A compiler-layout-aware corruption fixture changes each root page to an
invalid split type or out-of-range split boundary and runs the existing search
with `-search-cutoff 0` to ensure each malformed node reaches its validation
branch. Both regressions passed in the local Windows and Ubuntu reference
suites; both full CTest runs passed 6/6 groups.
The reference CLI tests also now confirm that deleting all spatial-index files
from a database with point data fails cleanly when search requires the missing
root. A generated 7,000-record index from seven repeated fixture structures
exercises external page links; searches reject out-of-range links and cycles.
These repeated structures are test infrastructure only, not performance
evidence. All 15 reference CLI tests pass on each platform, with one documented
expected failure for undetected arbitrary same-size coordinate corruption.
CI run 96 passed the validation-documentation update on both hosted jobs; its
19,956,945-byte package digest is
`175ec4ece086cefcbab02920d26ed62df81acf0d6a2a355e1b7a580cabd7e378`
([run 96](https://github.com/arthuc01/pharmer/actions/runs/47559553533)).
CI run 97 then passed with the new corruption regression included in the
Linux and Windows test jobs, packaging, and extracted-ZIP checks. Its
19,958,222-byte Windows package has SHA-256
`e2a3316e5561446c727669598863a734ca718dc0892dd78d8ada8b43c53b1347`
([run 97](https://github.com/arthuc01/pharmer/actions/runs/47559888613)).
CI run 98 passed the validation documentation update on both platforms; its
19,958,190-byte package SHA-256 is
`3173355c93a83e37a0178929b232246bbaf2cf89de7d2c9b2ed5df0e5ad93f0c`
([run 98](https://github.com/arthuc01/pharmer/actions/runs/47560740026)).
CI run 99 passed after adding the missing-spatial-root regression. The pinned
Linux reference suite and Windows regression, package, and isolated extracted
ZIP checks all passed. The 19,958,519-byte Windows artifact SHA-256 is
`a0ec2951d2590d65d2c1fa75dcc156cca4f0588df5a7016fc55eb2c239ac0a12`
([run 99](https://github.com/arthuc01/pharmer/actions/runs/47561154414)).
The generated 7,000-record index test now also corrupts external child links
to check both an out-of-range page number and a recursive cycle. The helper
uses the compiler's native `GeoKDPage` layout, and the test runs searches with
`-search-cutoff 0` so malformed pages are traversed. All 15 reference CLI
tests pass on Windows and Linux, with one documented expected failure for
arbitrary same-size coordinate corruption; both local full CTest runs pass
6/6 groups. CI run 103 passed the pinned Linux reference job and the native
Windows regression, portable ZIP, and isolated extracted-package test. Its
19,959,803-byte Windows artifact has SHA-256
`3427323c02160277c937c5a74e9b229ca2cce01ecb88c1dfb04f1d87768e6000`
([run 103](https://github.com/arthuc01/pharmer/actions/runs/47562803113)).
CI run 108 passed the pinned Linux reference build and the native Windows
build, regression suite, portable ZIP and isolated extracted-package test
after refreshing six MSYS2 UCRT64 package versions observed on the Windows
runner. The resulting 20,470,039-byte ZIP is published as a development
prerelease with SHA-256
`78d0094633336a7282f7d0a28072fbbdc7ee63ceda38b35646522fbaebbfd2cc`:
[v0.1.0-preview.1](https://github.com/arthuc01/pharmer/releases/tag/v0.1.0-preview.1).
