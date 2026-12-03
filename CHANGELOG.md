# Changelog

All notable changes to PharmerPortable will be recorded here. Until a ported
build has passed scientific and package validation, entries describe
development work and do not imply a usable release.

## Unreleased

- Fixed multi-vector hydrogen-bond query matching: query triplets now use the
  same averaged representative vector as indexed target triplets. The three
  feature-panel self-queries and the 17-point ChEMBL self-query now match on
  Linux and Windows; hit identity and RMSD agree across platforms and thread
  counts.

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
- Added a six-molecule 3D feature-perception panel covering aromatic, donor,
  acceptor, positive-ion, negative-ion, and hydrophobic features. Linux and
  Windows hit identities and RMSD ranking agree on the panel. Three full
  self-queries miss on both systems and remain under investigation.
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
