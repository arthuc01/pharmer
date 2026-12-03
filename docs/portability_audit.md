# Pharmer portability audit

## Scope and provenance

This audit covers the complete tracked source tree at upstream commit `2190ad7189d8a80abd26b3b89e2f436be559441e`, authored on 2015-02-19. The local `dev/windows-port` branch points to the same commit as `origin/master`. The checkout contains the C++ implementation, a bundled command-line parser, and bundled TinyXML sources. It contains no tests, molecular fixtures, package manifests, CMake project, or CI workflow.

The original commit is preserved by the local tag `upstream-original-2015-02-19`.

The first executable Linux reference build is now defined by
`docker/linux-reference.Dockerfile` and `CMakeLists.txt`; its toolchain and
observed fixture behavior are recorded in `docs/building.md` and
`tests/reference/phenol_baseline.txt`.

The Linux runtime experiment exposed a JsonCpp linkage constraint: the
upstream-era C++98 client crashes during static shutdown when linked to the
JsonCpp 1.7.4 shared library. The same fixture passes with the pinned static
archive. The CMake build therefore requires a static JsonCpp library unless
an explicit library path is supplied.

## Build system and dependency inventory

The only checked-in build configuration is Eclipse CDT metadata in `.project`, `.cproject`, and `CommandLine2/.cproject`. It generates GNU Make projects for Linux GCC. There is no hand-maintained Makefile or standard configure/build script. The project metadata points to a separate `smina` source/library path and links the following libraries:

| Dependency | Use observed in source/build metadata | Porting importance |
|---|---|---|
| Open Babel 2.x | Molecule I/O, chemical perception, conformers, molecular properties; headers use the Open Babel 2 API | Core, version and feature-perception compatibility must be pinned and tested |
| Boost | Filesystem, threads, shared pointers, containers, tuples, arrays, pools, parsing helpers, gzip streams and date/time | Core; several components can be replaced or narrowed after baseline builds |
| JsonCpp | Pharmacophore query/session JSON | Core |
| Eigen 3 | RMSD and geometric calculations | Core |
| BitMagic (`bm/bm.h`) | A legacy fingerprint helper includes BitMagic only inside a disabled `#if 0` block in `SimpleFingers.h`; no active translation unit currently uses it | Not an active dependency for the checked-in build |
| `smina` | Optional docking/minimization and smina-formatted database fields; build metadata expects an external checkout | Optional for standalone pharmacophore screening, but compile-time coupling must be mapped |
| FastCGI (`fcgi`, `fcgi++`) | HTTP/FastCGI server | Server-only candidate for an optional build target |
| cgicc | FastCGI request parsing | Server-only candidate for an optional build target |
| libcurl | Server-side remote registration/request behavior | Server-only candidate for an optional build target |
| gperftools/tcmalloc | Allocator linkage and memory reporting in query/server status paths | Non-scientific telemetry candidate for replacement or optional compilation |
| zlib | Boost iostream gzip result output | Needed if gzip export remains enabled |
| POSIX threads | Listed in release linker configuration; Boost thread is also used | Platform implementation detail |

The README describes Boost 1.45, but does not pin versions for Open Babel, JsonCpp, Eigen, BitMagic, smina, or the server libraries. The Eclipse configuration defines `OUTPUTSMINA` and `EIGEN_DISABLE_STACK_SIZE_ASSERT`. These are configuration facts, not a reproducible dependency lock. The separate smina source tree is not present in this checkout.

## Scientific functionality versus infrastructure

The core scientific path is implemented in `pharmarec.*`, `PMol.*`, `ThreePointData.*`, `Triplet*`, `QueryTripletFingerprint.*`, `PharmerQuery.*`, `Corresponder.*`, `RMSD.*`, and `pharmerdb.*`. Open Babel perceives molecular features and reads molecular formats; Pharmer builds feature triplets and spatial indexes, then performs indexed exact pharmacophore matching and RMSD evaluation.

`main.cpp` exposes `pharma`, `showpharma`, `dbcreate`, and `dbsearch` as standalone commands. `server`, `PharmerServer.*`, `PharmerServerCommands.h`, and `cgi.*` implement a FastCGI web service and are infrastructure rather than requirements for standalone screening. The `smina` integration is optional to ordinary pharmacophore search but is currently coupled into compilation and database fields through `OUTPUTSMINA` and server commands.

## Platform-specific and compiler-specific code

- `MMappedRegion.h` directly uses `open`, `mmap`, `munmap`, `msync`, `unistd.h`, `sys/mman.h`, POSIX flags, and `posix_fadvise`. It does not close the file descriptor after mapping, and checks `mmap` failure using a cast of the pointer to `long`, which is not portable to Windows LLP64.
- `Timer.h` depends on `times`, `gettimeofday`, `sysconf`, `struct tms`, and `struct timeval`.
- `main.cpp` uses `fork`, `waitpid` headers, `open`, `close`, `/dev/null`, and Unix file-descriptor behavior. Database creation forks once per database directory because the comments say Open Babel input is not safe for concurrent reads.
- `BumpAllocator.h`, `SpinLock.h`, `SPSCQueue.h`, `ThreadCounter.h`, and `MTQueue.h` use GCC `__sync_*` atomics or memory barriers. Boost threads provide additional thread APIs. These operations need a standard atomic/synchronization layer with verified memory ordering.
- GNU variable-length arrays occur in database index construction (`counts[right-left+1]` in `pharmerdb.cpp`); they are not standard C++ and MSVC does not support them.
- `pharmerdb.h` uses `__attribute__((__packed__))` for `MolDataHeader`; this is a GCC extension. An explicit serialized layout or compiler-portable packing is required.
- `random()` is used in the spatial partitioner. Its behavior and declarations vary by platform.
- Many path operations convert Boost filesystem paths to narrow `std::string` and call narrow C file APIs. Windows Unicode paths and paths containing spaces need explicit coverage.
- `fseek`/`ftell` and `unsigned long` are used for offsets. Large-file behavior and Windows 32-bit `long` need review, even on x86-64.
- The current formats appear to serialize host-native integers/floats and whole C++ structs to files. Endianness, packing, padding, integer width and compiler ABI are therefore compatibility constraints.

## Memory mapping and binary database format

`MMappedRegion<T>` presents a file as a mapped array of `T`; database point arrays use this abstraction. The database is a directory tree, with metadata/statistics (`info`, pharmacophore specification and lookup data), molecular/conformer payloads, point data by triplet class, spatial files named `geoData_<index>`, binned counts, and optional smina payloads. Exact file names and fields should be confirmed against a generated baseline database.

Known binary assumptions include:

- `MolDataHeader` contains `unsigned molID`, `float molWeight`, and `unsigned short confidx`, then is packed. On common 32-bit-`unsigned` ABIs this record is 10 bytes.
- `GeoKDPage` serializes arrays of `GeoKDPageNode` and `unsigned long nextPages[]` directly. `unsigned long` is 64-bit on LP64 Linux and 32-bit on Windows LLP64, so the page layout is not cross-platform stable.
- Other index offsets and statistics use `unsigned long`, `long`, `unsigned`, `short`, and raw `sizeof(struct)` writes. Struct padding/alignment can vary.
- `ThreePointData` and PMol payloads have compact custom representations, but the full encoding and validation behavior have not yet been exercised experimentally.
- The metadata has no evident magic value or schema/version handshake in the portions inspected. Searchers read raw statistics and assume files are valid; compatibility checks and corruption handling are inadequate for portable distribution.

Until byte-level checks and cross-platform fixtures prove otherwise, database directories must be treated as compiler/platform/version-specific. A portable format migration must preserve the original search index and scientific algorithm; it must not silently reinterpret old data.

## Binary model and alignment risks

The reference Linux build uses LP64, where `long` and pointers are 64 bits. Windows x86-64 uses LLP64, where `long` is 32 bits and pointers are 64 bits. `unsigned`/`unsigned int` are generally 32 bits, `short` 16 bits, `float` 32 bits, and `double` 64 bits on both, but relying on implementation defaults is still unsafe for persisted data. Explicit-width integer types, fixed field serialization, documented endianness, and compile-time layout assertions are likely needed for new portable databases. Existing database compatibility must be measured and documented rather than assumed.

## Threading and multiprocessing

The engine supports `-nthreads`; Boost thread, shared mutexes and queues are used during database indexing and searching. Custom atomic counters, spin locks, and single-producer/single-consumer queues use GCC builtins. Database input partitioning across multiple `-dbdir` values relies on `fork()` and stride/offset selection; the server also reserves file descriptors from `/dev/null` to work around FastCGI `select()` limits. The fork-based database sharding is the principal multiprocessing incompatibility on Windows. Open Babel's global/plugin state and thread-safety must be tested independently from the Pharmer worker threads.

## Open Babel and feature perception

`pharmarec.cpp` defines the default feature SMARTS and derives aromatic, hydrogen-bond donor/acceptor, positive ion, negative ion, and hydrophobic points from Open Babel. The source also defines protein-specific feature definitions and interaction filtering. Open Babel is used for input/output format plugins and conformer handling through `ReadMCMol.h`; molecule weight and other properties are used in filtering. The exact upstream Open Babel version is not declared, so perception equivalence across versions is unknown and must be measured against a pinned Linux reference.

## Queries, commands, and formats

The README documents commands `pharma`, `dbcreate`, and `dbsearch`, and also mentions `server`. Source adds `showpharma`. Public options include `-in`, `-out`, repeated `-dbdir`, `-pharmaspec`, `-nthreads`, `-max-rmsd`, `-max-hits`, `-max-orient`, `-reduceconfs`, molecular-weight and rotatable-bond filters, `-sort-rmsd`, `-unweighted-rmsd`, `-extra-info`, `-file-partition`, and bloom sizing. Exact option behavior should be taken from source and `--help`, not inferred from README alone.

Pharmacophore recognition writes text, JSON, or SDF depending on output extension. Query parsing supports JSON/query, PH4, PML, and text parser paths; database search accepts query input extensions recognized by `PharmerQuery::validFormat`. SDF is also used as a query format. The JSON session format stores a `points` array; point fields and defaults are defined in `readPharmaPointsJSON` and `convertPharmaJson`. Supported feature names in the default definitions are `Aromatic`, `HydrogenDonor`, `HydrogenAcceptor`, `PositiveIon`, `NegativeIon`, and `Hydrophobic`. A query requires at least three parsed feature points. Source inspection shows `radius` defaults to 0.1 when reading JSON, `size` to 1, and `minsize`/`maxsize` to 0/`UINT_MAX`; disabled points are skipped and unknown feature names are ignored. JSON can provide `vector` arrays or an `svector` object, unless `vector_on` is false. Exclusion spheres are represented as points named `ExclusionSphere`. There is a source-level inconsistency in the requirement parser: it tests whether `required` is a string but reads `requirement`; verify and decide how to preserve or correct this behavior against the original executable. Coordinates are read directly as doubles without a unit conversion in Pharmer. The expected coordinate convention, vector acceptance, and tolerance semantics still require experimental confirmation.

The source computes point weights as `1/radius^2`; default weighted RMSD is constrained to at most 1.0 and each fitted feature displacement must be within its radius. The result's reported `val` is unweighted RMSD for the selected weighted alignment, and `-max-rmsd` applies to that value. `-unweighted-rmsd` selects an unweighted alignment. These source facts must still be checked against a baseline executable.

## Existing tests and examples

There are no tracked tests, test runner, molecular fixtures, query fixtures, example datasets, or recorded expected search results. The README contains command examples and the default SMARTS definitions, but not a regression workflow. Small redistributable molecules and known-match query pairs must be added before portability edits alter behavior.

## Initial build and validation status

No C++ compiler, CMake executable, or Open Babel installation was found on PATH in the development environment. Docker Desktop is installed, but its Linux engine could not be reached in this session; WSL also returned `E_ACCESSDENIED` while enumerating distributions. The repository has not yet been built. An attempt to generate a code graph using the available `graphify` tool failed with Windows `Access is denied` during AST extraction; direct source inspection was used instead. No scientific result or performance measurement has been produced.

## Recommended porting order

1. Establish a pinned Linux toolchain/dependency recipe and capture CLI help plus `pharma`, `dbcreate`, `dbsearch`, and export outputs from small fixtures.
2. Introduce CMake targets that separate the standalone scientific core from the FastCGI server and optional smina functions.
3. Replace platform dependencies with narrow abstractions: mapped files, monotonic timing, atomics, large-file offsets, paths, and database worker orchestration.
4. Define and validate a portable database serialization while preserving the original indexing/search algorithms; explicitly detect incompatible legacy databases.
5. Build native Windows x86-64 and Linux in CI, compare hit identities/RMSD against the reference, and exercise an extracted ZIP from a clean Windows runner.
6. Add the Python standard-library subprocess wrapper, documentation, and benchmark suite after command behavior is experimentally established.
