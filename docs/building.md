# Building PharmerPortable

## Linux reference build

The reference image is a development and validation tool. End users of the
planned Windows ZIP will not need Docker, a compiler, or Python packages.

The image pins Ubuntu 22.04 by digest, Ubuntu apt contents to the
`20261202T000000Z` snapshot, and Open Babel 2.4.1 / JsonCpp 1.7.4 to immutable
upstream commits. JsonCpp is linked statically: this C++98 client crashes at
shutdown when linked to the JsonCpp 1.7.4 shared library because its legacy
`Json::Value::null` data reference is handled incorrectly across that shared
library boundary.

From the repository root on a machine with Docker:

```sh
docker build -f docker/linux-reference.Dockerfile -t pharmer-reference:0.1.0 .
docker run --rm -v "$PWD:/src:ro" pharmer-reference:0.1.0 bash -lc \
  'cmake -S /src -B /tmp/pharmer-build -DCMAKE_BUILD_TYPE=Release && \
   cmake --build /tmp/pharmer-build --parallel 2 && \
   ctest --test-dir /tmp/pharmer-build --output-on-failure'
```

The build produces `/tmp/pharmer-build/pharmer` inside the container. CTest
runs the regression, which creates a query, indexes the phenol fixture, runs
repeated searches with one and two threads, and checks the hit ID, RMSD, and
SDF export. The test uses only the Python standard library.

## Toolchain observed in the reference image

| Component | Version |
|---|---|
| Base | Ubuntu 22.04, image digest `sha256:b000e69a50ff940390233025e7a337fb8469b509e2334fa4d018ac30f3e18cdb` |
| Ubuntu packages | Snapshot `20261202T000000Z` |
| GCC / G++ | 11.4.0, GNU C++98 mode |
| CMake | 3.22.1 |
| Boost | 1.74.0 |
| Eigen | 3.4.0 |
| Open Babel | 2.4.1, commit `701f6049c483b1349118c2ff736a7f609a84dedd` |
| JsonCpp | 1.7.4, commit `48d2a69d47bbf92337a09fc1672e1bad39fdde86`, static link |

Other development libraries are installed from the same Ubuntu snapshot;
their resolved package versions are therefore reproducible with the image
recipe. The reference executable still includes FastCGI/server sources and
the current CMake target still requires the original server-related build
dependencies. Making these optional is part of the standalone portability
work.

## Native builds

Native Windows and general Linux build instructions will be added after the
platform abstraction work. The current CMake target is a validated Linux
reference build, not yet a supported Windows build or a portable package.
