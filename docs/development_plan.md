# PharmerPortable development plan

## Objective

Port original Pharmer to native Windows while retaining Linux support, scientific algorithms, licensing and attribution. Establish the reference behavior first, then finish portability, package, Python API, validation, and benchmarks.

## Progress record

| Phase | State | Evidence / remaining work |
|---|---|---|
| Repository audit | Complete | Original upstream commit `2190ad7189d8a80abd26b3b89e2f436be559441e` preserved by tag `upstream-original-2015-02-19`; findings in `portability_audit.md`. |
| Linux reference build | Passing initial fixture | Docker toolchain pins Ubuntu image digest and apt snapshot, Open Babel 2.4.1 and JsonCpp 1.7.4 commits. Linux CLI and Python API tests pass. |
| Native Windows port | Passing initial fixture | MinGW-w64/UCRT64 build against Open Babel 2.4.1 built and ran locally. Windows CLI and Python API tests pass, including a path with spaces/non-ASCII characters. |
| Database behavior | Initial cross-platform check | Linux and Windows each return phenol molecule ID 0 and RMSD `0.00042719606`. Binary database writes now use binary file modes. Raw database page layouts differ; cross-platform database reuse is unsupported. |
| Python API | Initial implementation | `pharmer/__init__.py` uses only Python standard library; generation, database creation, query construction/loading, search parsing, errors, timeouts, and SDF export are covered by integration tests. Add packaging/install workflow and complete API guide. |
| CI / portable package | Incomplete | Linux Actions job uses pinned reference image. Windows Actions still needs a pinned Open Babel 2 build and dependency-closed ZIP test. Do not distribute a release yet. |
| Scientific validation | Initial fixture only | Broader feature perception, conformers, boundary cases, query negatives, corruption, and threading consistency matrix remains. |
| Benchmarks | Not started | Establish reproducible benchmark datasets and measurements only after broader correctness coverage. |
| Documentation | In progress | Audit, build, format, validation, plan, README and API/quickstart drafts are being maintained; benchmark report and final licensing notices still need validation. |

## Development rules

- Preserve the original tagged source and attribution.
- Prefer small platform layers; do not replace Pharmer search algorithms.
- Record only builds, tests, and measurements that ran successfully.
- Keep benchmark datasets outside Git and record source and licence.
- Do not publish a stable release before package and scientific validation pass.

## Current limitations

- Only a one-molecule phenol positive fixture has cross-platform scientific evidence.
- Windows has only been tested on the development machine with Open Babel runtime files available; a self-contained extracted ZIP has not been tested.
- Windows Actions now builds the pinned Open Babel 2.4.1 source with explicit compatibility patches; the workflow has not yet run on GitHub Actions.
- Database page formats vary between tested Linux and Windows builds. Generate and search a database on the same platform and software build.
- No representative-library performance measurements exist yet.
