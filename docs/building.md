# Building PharmerPortable

## Linux reference

The Docker image pins Ubuntu 22.04 by digest, Ubuntu packages to snapshot
`20261202T000000Z`, Open Babel 2.4.1 to commit
`701f6049c483b1349118c2ff736a7f609a84dedd`, and JsonCpp 1.7.4 to commit
`48d2a69d47bbf92337a09fc1672e1bad39fdde86`. JsonCpp is linked statically
because the original C++98 client crashed at shutdown with the shared library.

```sh
docker build -f docker/linux-reference.Dockerfile -t pharmer-reference .
docker run --rm -v "$PWD:/work" -w /work pharmer-reference bash -lc \
  'cmake -S . -B build -DCMAKE_BUILD_TYPE=Release && \
   cmake --build build --parallel 2 && \
   ctest --test-dir build --output-on-failure'
```

The pinned reference environment currently uses GCC 11.4, CMake 3.22, Boost
1.74 and Eigen 3.4. Build metadata records package versions from its apt
snapshot. In addition to the Docker reference image, the same pinned
Open Babel and JsonCpp source revisions were built natively in Ubuntu 22.04
under WSL on 2026-12-05; the Linux CTest suite passed 5/5 groups. CMake
defaults to standalone mode; FastCGI server and tcmalloc support are optional
and disabled by default.

## Native Windows development build

A native Windows x86-64 MinGW-w64/UCRT build against Open Babel 2.4.1 has been
demonstrated locally and on a clean GitHub Windows runner. Open Babel 3 is
incompatible with Pharmer's original API and must not be used. The Windows
workflow builds Open Babel from the pinned source commit, packages the runtime
DLLs and data, and tests the extracted ZIP from an unrelated working directory
with a restricted `PATH`. The Windows build, tests, packaging and isolated-path
smoke test passed in [Actions run 65](https://github.com/arthuc01/pharmer/actions/runs/47455614226).
The ZIP was extracted and tested from a path containing spaces and a non-ASCII
character, with `PATH` restricted to the package and Windows system directory.
Actions runs 61 through 68 passed on both platforms. The local pinned Docker
reference build passed its four CTest groups on 2026-12-04, and the native
Ubuntu 22.04 WSL build passed five groups on 2026-12-05. Runs 55 through 58
failed in the hosted Linux apt step because `snapshot.ubuntu.com` returned
HTTP 500/502/503. The current Windows development prerelease is available from
the [v0.1.0-preview.1 GitHub release](https://github.com/arthuc01/pharmer/releases/tag/v0.1.0-preview.1).
It is not a stable release; see [`validation.md`](validation.md) for the open
validation work.

Relevant CMake settings for that build were:

```sh
cmake -S . -B build-win -G Ninja -DCMAKE_BUILD_TYPE=Release \
  -DPHARMER_OPENBABEL_PKG_CONFIG_MODULE=openbabel-2.0 \
  -DPHARMER_OPENBABEL_INCLUDE_DIR=/path/to/openbabel-2.4.1/include/openbabel-2.0
cmake --build build-win --parallel 2
ctest --test-dir build-win --output-on-failure
```

## Toolchain observations

| Component | Linux reference | Local Windows development |
|---|---|---|
| Compiler | GCC 11.4 | MSYS2 UCRT64 MinGW-w64 GCC 16.2 |
| CMake | 3.22.1 | 4.5.1 |
| Boost | 1.74 | 1.92 |
| Eigen | 3.4.0 | 5.0 for Pharmer; Open Babel 2.4.1 built with Eigen 3.4 |
| Open Babel | 2.4.1 pinned source | 2.4.1 same source commit, locally patched for modern toolchain |
| JsonCpp | 1.7.4 pinned source, static | MSYS2 package, static link |

The Windows Actions runner installs MSYS2 UCRT64 packages and checks all 69
installed package versions against `ci/msys2-ucrt64.lock` before building.
MSYS2 package binaries are fetched from its live package repository rather
than a project mirror. See `docs/development_plan.md` for remaining work.
