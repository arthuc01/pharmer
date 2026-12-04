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
snapshot. CMake defaults to standalone mode; FastCGI server and tcmalloc
support are optional and disabled by default.

## Native Windows development build

A native Windows x86-64 MinGW-w64/UCRT build against Open Babel 2.4.1 has been
demonstrated locally and on a clean GitHub Windows runner. Open Babel 3 is
incompatible with Pharmer's original API and must not be used. The Windows
workflow builds Open Babel from the pinned source commit, packages the runtime
DLLs and data, and tests the extracted ZIP from an unrelated working directory
with a restricted `PATH`. The Windows build, tests, packaging and isolated-path smoke test passed in
[Actions run 58](https://github.com/arthuc01/pharmer/actions/runs/47388694876).
The ZIP was extracted and tested from a path containing spaces and a non-ASCII
character, with `PATH` restricted to the package and Windows system directory.
Windows runs 56, 57 and 58 all passed these checks. The current Linux reference
build and all four CTest groups passed locally in the pinned Docker environment
on 2026-12-04. Hosted Linux runs 55 through 58 failed before compilation because
`snapshot.ubuntu.com` returned HTTP 500/502/503 while apt fetched the pinned
snapshot. The ZIP is a development artifact, not a stable release.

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

The Windows Actions runner still installs live MSYS2 package versions, so its
compiler and system dependency packages are not fully locked. See
`docs/development_plan.md` for remaining work.
