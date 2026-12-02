# PharmerPortable development plan

## Objective

Port the original Pharmer engine to native Windows while retaining Linux support, its scientific algorithms, its licensing and attribution, and the original command-line behavior. First establish a repeatable reference build and regression fixtures; then address platform compatibility; then package the executable and add the standard-library Python wrapper.

## Progress

| Phase | State | Record |
|---|---|---|
| Repository audit | Complete | Original checkout is commit `2190ad7189d8a80abd26b3b89e2f436be559441e` (2015-02-19), matching `origin/master`; preserved as tag `upstream-original-2015-02-19`. Findings are in `docs/portability_audit.md`. |
| Reference build | Blocked on toolchain | No C++ compiler, CMake, Open Babel, or project test fixtures are available on PATH. Docker Desktop's Linux engine and WSL distro access are denied in this session. Establish a reproducible build environment before changing scientific code. |
| Windows port | Not started | Prioritize memory mapping, POSIX process creation, timing, atomics, `unsigned long` file fields, and filesystem encoding. |
| CI and portable package | Not started | Build and test on clean Linux and Windows runners before claiming package portability. |
| Python API | Not started | Derive all arguments and query fields from the existing implementation and verify with executable experiments. |
| Scientific validation | Not started | Capture Linux reference hit sets and RMSD values before portability changes. |
| Benchmarks | Not started | Benchmark only after correctness fixtures and a functioning cross-platform build. |
| Documentation | In progress | Added the portability audit, progress record, and a source-derived pharmacophore-format draft. The format and requirements notes still need executable confirmation. |

## Development rules

- Keep the upstream source commit identifiable and unmodified as tag `upstream-original-2015-02-19`.
- Make small changes that preserve algorithms and query semantics.
- Record build commands, exact dependency versions, observed results, and known gaps.
- Do not claim a build, test, scientific comparison, or benchmark succeeded until it has run.
- Keep benchmark datasets outside Git history and record their source and licence.
- Do not publish a stable release until the portable package and scientific validation criteria are met.

## Current blockers

- This environment does not expose a C++ compiler, CMake, or Open Babel on PATH.
- Docker Desktop's service could not be opened from this session, and its engine pipe remained unavailable after starting the desktop application. No compiler or scientific dependencies are currently available for a local reference build.
- WSL returned `E_ACCESSDENIED` while enumerating distributions, so a WSL reference build is not currently available either.
- The available `graphify` code indexer failed during AST extraction with Windows `Access is denied`; source inspection continues directly.
