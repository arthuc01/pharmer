# PharmerPortable development plan

## Objective

Port original Pharmer to native Windows while retaining Linux support, scientific algorithms, licensing and attribution. Establish the reference behavior first, then finish portability, package, Python API, validation, and benchmarks.

## Progress record

| Phase | State | Evidence / remaining work |
|---|---|---|
| Repository audit | Complete | Original upstream commit `2190ad7189d8a80abd26b3b89e2f436be559441e` preserved by tag `upstream-original-2015-02-19`; findings in `portability_audit.md`. |
| Linux reference build | Passing initial fixture | Docker toolchain pins Ubuntu image digest and apt snapshot, Open Babel 2.4.1 and JsonCpp 1.7.4 commits. Linux CLI and Python API tests pass. |
| Native Windows port | Passing initial fixture | MinGW-w64/UCRT64 build against Open Babel 2.4.1 built and ran locally. Windows CLI and Python API tests pass, including a path with spaces/non-ASCII characters. |
| Database behavior | Small cross-platform panel | Seven-molecule hit identity sets and RMSD ranking agree on Linux and Windows. Binary database writes now use binary file modes. Raw database page layouts differ; cross-platform database reuse is unsupported. |
| Python API | Initial implementation | `pharmer/__init__.py` uses only Python standard library; generation, database creation, query construction/loading, search parsing, errors, timeouts, CSV export, and SDF export are covered by integration tests. |
| CI / portable package | Actions run 17 Linux and Windows jobs passed | Run 17 passed both the pinned Linux reference build and tests and the native Windows build, CTest, ZIP assembly, and extracted-package test with isolated `PATH`. The ZIP was extracted under a path containing spaces and a non-ASCII character. Run 17 artifact SHA-256: `8685bfce31fe6d3eeb35ba87e031884d190727958679e6537a5482573cf482b0`. The package is a development artifact; no stable release. |
| Scientific validation | Feature panel plus 9,987-record self-query | Seven fixed molecules exercise aromatic, donor, acceptor, positive-ion, negative-ion, and hydrophobic perception. A biphenyl fixture verifies repeated aromatic and hydrophobic points; acetaminophen queries reject orthogonal donor vectors and show a 50-degree accepted / 55-degree rejected rotation on both builds. Linux and Windows hit identities and RMSDs agree; known negative and rigid-transform queries behave consistently. Three previously missing full self-queries now hit after query and target paths were made to share multi-vector H-bond averaging. The 14-point `CHEMBL1917206` query now hits on both platforms after fixing a 32-bit shift against the 64-bit direction mask; its result is identical at 1 and 2 threads, and CTest covers bit 32 directly. A two-conformer record is indexed and searched on both. The nearest representable point-radius edge is tested across both builds; structural truncation errors are covered. A same-size point-data bit flip is not detected and has an expected-failure test. Broader directional geometries, duplicate-coordinate cases, database integrity/versioning, and ranking coverage remain. |
| Benchmarks | Diverse ChEMBL 37 through 49,914 molecules; 250k preparation in progress | `scripts/benchmark.py` records per-thread build/search timings, counts, database size, peak working set, repeated-query hits, and optional exports. Its subprocess capture now avoids blocking on large result output and has large-output/timeout regression tests. Synthetic stress runs through 250,000 records created >16 GB databases on both platforms, exercising large-file offsets; they use one repeated phenol structure and are not performance evidence for diverse chemistry. The 995-, 9,987-, and 49,914-molecule ChEMBL 37 sets are recorded. On the near-10k set, Linux and Windows returned the same 407 ranked hit identities and exact RMSDs for the three-point query at 1 and 2 threads. The full 17-point query now returns molecule ID 0 at RMSD 0.00056639564 on both platforms, at one and two threads; source tracing identified and fixed the query-side first-vector versus target-side average-vector mismatch. A second three-point query on 9,987 molecules returned 176 hits / 156 molecules (1.56%) with identical results at 1, 2, 4, and 8 threads. On the real 49,914-molecule ChEMBL sample, both platforms indexed every generated conformer and returned identical 877 ranked hits / 788 molecules and RMSDs for the selective three-point query; Windows results also matched at 1, 2, 4, and 8 threads. A generated 14-point self-query also returned its source compound with identical RMSD at 1, 4, and 8 threads on both systems. Windows median search wall times were 0.072 s for the three-point query and 0.064–0.067 s for the 14-point query. The Linux wall time includes Windows-mounted Docker I/O; its native CLI time was 0.020 s on the three-point query. ChEMBL 37 page sampling is expanded to 401 evenly spaced catalog offsets; the seeded catalog-random selection of 250,000 IDs is cached, and ETKDGv3/MMFF preparation is running locally. No 250k diverse database search measurement exists yet. |
| Documentation | Draft complete; validation synchronized | README, audit, build, Windows quickstart, Python API, pharmacophore format, validation, benchmarks, changelog, citation metadata, and third-party notices are present. |

## Development rules

- Preserve the original tagged source and attribution.
- Prefer small platform layers; do not replace Pharmer search algorithms.
- Record only builds, tests, and measurements that ran successfully.
- Keep benchmark datasets outside Git and record source and licence.
- Do not publish a stable release before package and scientific validation pass.

## Current limitations

- Scientific evidence covers a seven-molecule generated panel, a repeated-feature case, a two-conformer fixture, and one 49,914-molecule ChEMBL 37 sample with one generated conformer per molecule and three- and 14-point queries. Broader directional cases and multiple conformers over a diverse large library remain to validate.
- The self-contained Windows ZIP passed hosted extracted-package tests with PATH restricted to the bundle plus the system directory. Actions run 17 passed both platforms, the Unicode package-root wrapper check, and the direction-mask regression.
- Windows Actions builds pinned Open Babel 2.4.1 with compatibility patches. Its MSYS2 toolchain packages currently come from the runner's live package repository, so those package versions are not yet locked.
- Database page formats vary between tested Linux and Windows builds. Generate and search a database on the same platform and software build.
- Diverse 250k and 1m real-chemistry performance is not measured. The 49,914-molecule sample uses one conformer per molecule and one three-point query; the under-one-minute 250k goal remains unverified. The 250k ChEMBL 37 SDF preparation and subsequent database builds/searches are in progress.
