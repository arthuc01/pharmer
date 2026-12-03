# PharmerPortable development plan

## Objective

Port the original Pharmer engine to native Windows while retaining Linux support, its scientific algorithms, its licensing and attribution, and the original command-line behavior. First establish a repeatable reference build and regression fixtures; then address platform compatibility; then package the executable and add the standard-library Python wrapper.

## Progress

| Phase | State | Record |
|---|---|---|
| Repository audit | Complete | Original checkout is commit `2190ad7189d8a80abd26b3b89e2f436be559441e` (2015-02-19), matching `origin/master`; preserved as tag `upstream-original-2015-02-19`. Findings are in `docs/portability_audit.md`. |
| Reference build | Initial baseline established | Added a CMake GNU C++98 build and a Docker toolchain pinned to Ubuntu image digest, apt snapshot, Open Babel 2.4.1 commit, and JsonCpp 1.7.4 commit. A fresh image build, clean compile, and one-molecule CLI regression passed. Static JsonCpp linkage is required to avoid a confirmed shared-library shutdown crash. The apt snapshot pins development package resolution; the reference setup is not yet the final portable distribution build. |
| Windows port | Not started | Prioritize memory mapping, POSIX process creation, timing, atomics, `unsigned long` file fields, and filesystem encoding. |
| CI and portable package | Not started | Build and test on clean Linux and Windows runners before claiming package portability. |
| Python API | Not started | Derive all arguments and query fields from the existing implementation and verify with executable experiments. |
| Scientific validation | Not started | Capture Linux reference hit sets and RMSD values before portability changes. |
| Benchmarks | Not started | Benchmark only after correctness fixtures and a functioning cross-platform build. |
| Documentation | In progress | Added the portability audit, progress record, build instructions, fixture provenance, and source-derived pharmacophore-format draft. Query-generation and basic search behavior are now experimentally confirmed; remaining format and requirement details still need tests. |

## Development rules

- Keep the upstream source commit identifiable and unmodified as tag `upstream-original-2015-02-19`.
- Make small changes that preserve algorithms and query semantics.
- Record build commands, exact dependency versions, observed results, and known gaps.
- Do not claim a build, test, scientific comparison, or benchmark succeeded until it has run.
- Keep benchmark datasets outside Git history and record their source and licence.
- Do not publish a stable release until the portable package and scientific validation criteria are met.

## Current blockers

- No Windows compiler build or native Windows runtime has been demonstrated yet.
- The Linux baseline currently validates one generated positive fixture only; the broader scientific regression matrix remains to be built.
- Package and CI workflows, the Python API, and benchmark suite remain unimplemented.
- The available `graphify` code indexer failed during AST extraction with Windows `Access is denied`; source inspection continues directly.
