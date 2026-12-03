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
| CI / portable package | Actions run 7 Linux and Windows jobs passed; Unicode-root check pending | Added pinned Open Babel 2.4.1 Windows dependency build, DLL closure packager, and extracted-ZIP test. Run 7 passed both Linux reference build/tests and Windows build, CTest, ZIP assembly, and extracted-package test with isolated PATH; artifact SHA-256 is `8f62df97cc4cdb64e9f87839dbd63d79615f2b11f27534da7c45790820735ff4`. The Python API smoke test also passed locally from a package folder containing spaces and a non-ASCII character. The workflow now exercises that path. No stable release. |
| Scientific validation | Small panel plus unresolved 9,987-record miss | Seven fixed molecules exercise aromatic, donor, acceptor, positive-ion, negative-ion, and hydrophobic perception. A biphenyl fixture verifies repeated aromatic and hydrophobic points; acetaminophen queries reject orthogonal donor vectors and show a 50-degree accepted / 55-degree rejected rotation on both builds. Linux and Windows hit identities and RMSDs agree; known negative and rigid-transform queries behave consistently. Three previously missing full self-queries now hit after query and target paths were made to share multi-vector H-bond averaging. A separate 14-point self-query for `CHEMBL1917206` misses in the existing 9,987-record databases on both platforms, though it hits in smaller sets; point 9's acceptor direction is implicated, but the cause remains unknown. A two-conformer record is indexed and searched on both. The nearest representable point-radius edge is tested across both builds; structural truncation errors are covered. A same-size point-data bit flip is not detected and has an expected-failure test. Broader directional geometries, duplicate-coordinate cases, database integrity/versioning, and ranking coverage remain. |
| Benchmarks | Synthetic 250k and near-10k real-chemistry runs complete; real-data scaling pending | `scripts/benchmark.py` records per-thread build/search timings, counts, database size, peak working set, repeated-query hits, and optional exports. Its subprocess capture now avoids blocking on large result output and has large-output/timeout regression tests. Synthetic stress runs through 250,000 records created >16 GB databases on both platforms, exercising large-file offsets; they use one repeated phenol structure and are not performance evidence for diverse chemistry. The 995- and 9,987-molecule ChEMBL 37 runs are also recorded. On the near-10k set, Linux and Windows returned the same 407 ranked hit identities and exact RMSDs for the three-point query at 1 and 2 threads. The full 17-point query now returns molecule ID 0 at RMSD 0.00056639564 on both platforms, at one and two threads; source tracing identified and fixed the query-side first-vector versus target-side average-vector mismatch. The real-data runs do not establish the 250,000-compound target. |
| Documentation | Draft complete; validation synchronized | README, audit, build, Windows quickstart, Python API, pharmacophore format, validation, benchmarks, changelog, citation metadata, and third-party notices are present. |

## Development rules

- Preserve the original tagged source and attribution.
- Prefer small platform layers; do not replace Pharmer search algorithms.
- Record only builds, tests, and measurements that ran successfully.
- Keep benchmark datasets outside Git and record source and licence.
- Do not publish a stable release before package and scientific validation pass.

## Current limitations

- Scientific evidence covers a seven-molecule generated panel, a repeated-feature case and a two-conformer fixture, not a broad public library.
- The self-contained Windows ZIP passed hosted extracted-package tests with PATH restricted to the bundle plus the system directory. Actions run 7 passed both platforms; a new workflow run is needed for the Unicode package-root wrapper change. The `CHEMBL1917206` directional self-match miss at 9,987 records remains unresolved.
- Windows Actions builds pinned Open Babel 2.4.1 with compatibility patches. Its MSYS2 toolchain packages currently come from the runner's live package repository, so those package versions are not yet locked.
- Database page formats vary between tested Linux and Windows builds. Generate and search a database on the same platform and software build.
- Larger-library performance is not established; current real-data runs stop near 10k molecules and use a three-point query with one conformer per molecule.
