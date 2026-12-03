# Third-party notices

## Pharmer

Pharmer source copyright (C) 2011 David Ryan Koes and the University of
Pittsburgh. It is distributed under GNU GPL version 2 or (at your option) any
later version. Preserve the individual source-file notices and the repository
`LICENSE` file. The associated publication is Koes and Camacho (2011), DOI
10.1021/ci200097m.

## Libraries used by the Windows package

The Windows ZIP includes license texts in its `licenses` directory. The build
records the MSYS2 UCRT64 package versions in `BUILD_DEPENDENCIES.txt` and
bundles the non-system DLL imports found by inspecting the executable and
Open Babel runtime library.

- **Open Babel 2.4.1** — GPL-2.0; the package includes its source
  `COPYING` notice, corresponding source tree, and required runtime data. The
  Windows build applies compatibility edits documented in
  `sources/pharmerportable/scripts/patch_openbabel2_windows.py`. Open Babel's
  distribution guidance says modified binary distributions must provide the
  changed source ([licensing FAQ](https://openbabel.org/docs/Introduction/faq.html)).
- **Boost** — Boost Software License 1.0; used for C++ libraries and headers.
  [License](https://www.boost.org/users/license.html)
- **Eigen** — Mozilla Public License 2.0, with upstream notices for selected
  files included in `licenses/Eigen` and `licenses/Eigen-MSYS2`.
  [License and project source](https://libeigen.gitlab.io/)
- **JsonCpp** — MIT License. [Source and licence](https://github.com/open-source-parsers/jsoncpp)
- **zlib** — zlib License. [License](https://zlib.net/zlib_license.html)
- **GCC runtime libraries** — GNU GPL version 3 with the GCC Runtime Library
  Exception where applicable. [GCC runtime licence](https://gcc.gnu.org/onlinedocs/libstdc++/manual/license.html)
- **MinGW winpthreads runtime** — upstream winpthreads licence notice is
  included in `licenses/libwinpthread` and `licenses/winpthreads`.
  [Upstream source](https://github.com/msys2-contrib/mingw-w64)

The ZIP contains Pharmer and Open Babel corresponding sources in `sources/`,
plus the applicable upstream licence texts. Other unmodified dependency
sources are available from the projects linked above and their exact package
versions are listed in `BUILD_DEPENDENCIES.txt`.

The Windows system UCRT and operating-system DLLs are not copied into the ZIP;
the package targets supported Windows x86-64 systems that provide those
system components. The package build excludes Windows system DLLs from the
dependency closure.

Linux builds link against the pinned Open Babel and JsonCpp sources and use
distribution Boost, Eigen, and zlib packages. Their upstream notices remain
available from the corresponding source projects and operating-system
packages. See `docs/building.md` for source versions used by the Linux
reference build.
