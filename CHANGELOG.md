# Changelog

All notable changes to PharmerPortable will be recorded here. Prereleases are
development downloads; a stable release requires the remaining validation
work recorded in `docs/validation.md`.

## v0.1.0-preview.1 — Development prerelease (2026-12-08)

- Published a portable native Windows x86-64 ZIP with the Pharmer executable,
  runtime DLLs, Open Babel data, licences, examples, Python wrapper and docs.
- The package passed the Linux reference and Windows regression suites,
  packaging and extracted-package test in [Actions run 108](https://github.com/arthuc01/pharmer/actions/runs/48064133991).
- Package SHA-256: `78d0094633336a7282f7d0a28072fbbdc7ee63ceda38b35646522fbaebbfd2cc`.
- This is a development prerelease, not a stable release. Known validation
  gaps include arbitrary same-size database corruption detection and
  one-million-molecule multi-conformer performance.
- Download: [Windows portable ZIP](https://github.com/arthuc01/pharmer/releases/download/v0.1.0-preview.1/pharmerportable-windows-x86_64.zip).

## Unreleased

- Added deterministic multi-conformer preparation to the ChEMBL benchmark
  helper. The generated manifest records requested and actual conformer counts,
  per-molecule shortfalls, and embedding failures. A 9,974-molecule / 19,944-
  conformer cross-platform validation set is documented in `docs/benchmarks.md`.
- New databases include a `pharmer-abi` sidecar recording the Pharmer version,
  platform, architecture, compiler version, and Open Babel version. Search
  rejects databases carrying a different marker while retaining support for
  legacy databases without one.
- The portable Windows packager now fails if required Pharmer, Open Babel,
  Boost, Eigen, JsonCpp, zlib, GCC runtime, or winpthreads licence files are
  missing. It also requires a nonempty MSYS2 UCRT64 package-version manifest.
- Captured the 69-package UCRT64 set from the validated Windows build in
  `ci/msys2-ucrt64.lock`; CI compares the installed package set to this lock
  immediately after environment setup and before compiling Open Babel.
- Made benchmark reports durable during long runs: the harness now atomically
  checkpoints metadata, completed database builds and search results, and marks
  successful runs `complete`. The Windows benchmark harness tests pass with
  the checkpoint replacement case included.
- Added an existing-database benchmark mode so repeated searches can be
  recorded without rebuilding a large Pharmer index. Reports mark reused
  databases and leave build timings unavailable.
- Changed benchmark subprocess output capture to drain stdout and stderr
  concurrently, fixing truncated Windows result rows on broad queries. The
  existing-database mode now supports checking one index at multiple thread
  counts. A 249,490-molecule / 498,918-conformer ChEMBL 37 cross-platform run
  and measured timings are documented in `docs/benchmarks.md`.
- Expanded the direction-mask regression across all 33 valid sphere-grid IDs,
  adjacent absent bits, composite masks, and out-of-range values. The check
  uses explicit failure returns so it remains active in Release builds with
  `NDEBUG`.
- Added selectable thread-count baselines to cross-platform benchmark report
  comparison, allowing checks against search-only reports that contain only
  multithreaded runs.
- Added opt-in `PHARMER_TIMING=1` diagnostics for database load, query
  initialization, search execution, and result export. Timings are written to
  stderr so the CLI result format remains unchanged; the benchmark harness
  records these stages alongside whole-process wall time.
- Fixed multi-vector hydrogen-bond query matching: query triplets now use the
  same averaged representative vector as indexed target triplets. The three
  feature-panel self-queries and the 17-point ChEMBL self-query now match on
  Linux and Windows; hit identity and RMSD agree across platforms and thread
  counts.
- Fixed direction-mask matching at direction ID 32 by shifting a 64-bit bit
  value against the 64-bit mask. The 14-point `CHEMBL1917206` query now returns
  molecule ID 0 from the 9,987-record database on Linux and Windows at 1 and 2
  threads. Added a focused bit-32 unit test.
- Supported Unicode Windows package roots in the Python API with a temporary
  drive alias, normalized raw NT alias targets for MSYS2 paths, and added a
  packaged smoke test at a path containing spaces and a non-ASCII character.
  The extracted ZIP passed that test in hosted Windows Actions run 17.
- Prepared and benchmarked a diverse 49,914-molecule ChEMBL 37 sample. Linux
  and Windows indexed all generated conformers and returned identical ranked
  hits and RMSDs for the tested three-point query. A generated 14-point query
  also returned its source molecule with identical RMSD on both platforms.
  Windows was measured at 1, 2, 4, and 8 threads. Dataset provenance and
  measurements are in `docs/benchmarks.md`.
- Improved ChEMBL benchmark-data preparation by using longer request timeouts,
  recording unavailable pages, and continuing when the remaining diverse
  candidate pool is large enough for the requested sample.

- Preserved upstream commit `2190ad7189d8a80abd26b3b89e2f436be559441e` as
  Git tag `upstream-original-2015-02-19`.
- Added a reproducible Linux reference CMake/Docker build and fixture suite.
- Added native Windows portability layers for mapping, timing, atomics, UTF-8
  paths, and large-file offsets; made server and tcmalloc dependencies optional.
- Fixed Windows database corruption by opening raw database files in binary
  mode. Linux and Windows phenol searches return the same hit and RMSD.
- Added initial standard-library Python API and CLI/Python integration tests.
- Added audit, build, Windows quickstart, Python API, validation, benchmark,
  pharmacophore format, and development plan documentation.
- Added a Windows ZIP packager that bundles non-system DLLs, Open Babel runtime
  data, source trees, and licence texts. The extracted archive passed an
  isolated-PATH smoke test from outside its directory.
- Added a seven-molecule 3D feature-perception panel covering aromatic, donor,
  acceptor, positive-ion, negative-ion, and hydrophobic features. Linux and
  Windows hit identities and RMSD ranking agree on the panel; the three full
  self-queries now hit after the direction-matching fixes above.
- Added a standard-library benchmark harness for caller-supplied licensed 3D
  libraries and multiple search thread counts. Fixed result-pipe deadlocks by
  capturing output in temporary files and added large-output and timeout tests.
  Recorded near-1k and near-10k ChEMBL 37 runs with matching hit identities and
  RMSDs across Windows and Linux, plus a 50k duplicate-structure stress run;
  the ChEMBL runs do not measure the 250,000-compound target.
- Exercised 250k duplicate-structure databases on both platforms, producing
  >16 GB database files and validating large-file offset handling.
- Added a two-conformer same-molecule fixture. Both platforms index it as one
  molecule/two conformations and return both conformations for its query.
- Added a next-representable-float feature-radius boundary check; Windows and
  Linux reject the lower adjacent value and accept the boundary value.
- Added a directional-vector rotation fixture check at 50 and 55 degrees on
  Windows and Linux, documenting the discrete sphere-grid match tolerance.
- Characterized same-size point-data corruption: the legacy database accepts
  mutations that change RMSD or remove a hit; an expected-failure test records
  this limitation.
- Added database metadata and mapped-file length checks so truncated database
  structures fail with an error instead of aborting during metadata loading.
- Added a known negative query and a rotated/translated query regression; both
  preserve hit identities and RMSD on the Linux reference and Windows build.
- Clean GitHub runner validation, the remaining scientific validation matrix,
  and representative performance results remain incomplete.
