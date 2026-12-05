# Pharmer portability audit

## Scope and provenance

This audit covers the complete tracked source tree at upstream commit `2190ad7189d8a80abd26b3b89e2f436be559441e`, authored on 2015-02-19. The local `dev/windows-port` branch points to the same commit as `origin/master`. The checkout contains the C++ implementation, a bundled command-line parser, and bundled TinyXML sources. It contains no tests, molecular fixtures, package manifests, CMake project, or CI workflow.

The original commit is preserved by the tag `upstream-original-2015-02-19`.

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
- `fseek`/`ftell` and `unsigned long` were used for offsets. The port uses 64-bit seek helpers for large files and has converted database offsets to explicit 64-bit values where needed.
- The current formats appear to serialize host-native integers/floats and whole C++ structs to files. Endianness, packing, padding, integer width and compiler ABI are therefore compatibility constraints.

## Memory mapping and binary database format

`MMappedRegion<T>` presents a file as a mapped array of `T`; database point arrays use this abstraction. The database is a directory tree, with metadata/statistics (`info`, pharmacophore specification and lookup data), molecular/conformer payloads, point data by triplet class, spatial files named `geoData_<index>`, binned counts, and optional smina payloads. Exact file names and fields should be confirmed against a generated baseline database.

Known binary assumptions include:

- `MolDataHeader` contains `unsigned molID`, `float molWeight`, and `unsigned short confidx`, then is packed. On common 32-bit-`unsigned` ABIs this record is 10 bytes.
- `GeoKDPage` serializes arrays of `GeoKDPageNode` and page offsets directly. Raw structures and bit-fields still have compiler-dependent alignment; measured Linux and Windows page sizes differ.
- Raw structures and statistics are still written directly; struct padding/alignment and bit-field ordering can vary between compilers.
- `ThreePointData` and PMol payloads have compact custom representations. A compile-time size check preserves the 64-byte triplet record on the tested compilers; field ordering and the rest of the database encoding are not yet standardized.
- The legacy `info` metadata has no magic value or schema/version field. New databases add a `pharmer-abi` sidecar containing the project version, platform, architecture, compiler version, and Open Babel version; the loader rejects a mismatched marker. Databases without the sidecar remain readable after the existing structural checks for backward compatibility. This marker does not detect arbitrary same-size content corruption or identify every dependency/build option. The Windows port initially wrote raw files in text mode, which expanded embedded LF bytes; database/index streams now open in binary mode. Linux and Windows fixture hit sets agree, but their raw databases are not cross-platform compatible.

The tested database page files have different sizes between Linux and Windows even though the phenol hit set and RMSD agree. Treat database directories as compiler/platform/version-specific. A portable format migration must preserve the original search index and scientific algorithm; it must not silently reinterpret old data.

## Binary model and alignment risks

The reference Linux build uses LP64, where `long` and pointers are 64 bits. Windows x86-64 uses LLP64, where `long` is 32 bits and pointers are 64 bits. `unsigned`/`unsigned int` are generally 32 bits, `short` 16 bits, `float` 32 bits, and `double` 64 bits on both, but relying on implementation defaults is still unsafe for persisted data. Explicit-width integer types, fixed field serialization, documented endianness, and compile-time layout assertions are likely needed for new portable databases. Existing database compatibility must be measured and documented rather than assumed.

## Threading and multiprocessing

The engine supports `-nthreads`; Boost thread, shared mutexes and queues are used during database indexing and searching. Custom atomic counters, spin locks, and single-producer/single-consumer queues use GCC builtins. Database input partitioning across multiple `-dbdir` values relies on `fork()` and stride/offset selection; the server also reserves file descriptors from `/dev/null` to work around FastCGI `select()` limits. The fork-based database sharding is the principal multiprocessing incompatibility on Windows. Open Babel's global/plugin state and thread-safety must be tested independently from the Pharmer worker threads.

## Open Babel and feature perception

`pharmarec.cpp` defines the default feature SMARTS and derives aromatic, hydrogen-bond donor/acceptor, positive ion, negative ion, and hydrophobic points from Open Babel. The source also defines protein-specific feature definitions and interaction filtering. Open Babel is used for input/output format plugins and conformer handling through `ReadMCMol.h`; molecule weight and other properties are used in filtering. The exact upstream Open Babel version is not declared, so perception equivalence across versions is unknown and must be measured against a pinned Linux reference.

## Queries, commands, and formats

The README documents commands `pharma`, `dbcreate`, and `dbsearch`, and also mentions `server`. Source adds `showpharma`. Public options include `-in`, `-out`, repeated `-dbdir`, `-pharmaspec`, `-nthreads`, `-max-rmsd`, `-max-hits`, `-max-orient`, `-reduceconfs`, molecular-weight and rotatable-bond filters, `-sort-rmsd`, `-unweighted-rmsd`, `-extra-info`, `-file-partition`, and bloom sizing. Exact option behavior should be taken from source and `--help`, not inferred from README alone.

Pharmacophore recognition writes text, JSON, or SDF depending on output extension. Query parsing supports JSON/query, PH4, PML, and text parser paths; database search accepts only the extensions registered by `PharmerQuery::validFormat`. `.sdf` is not accepted as a `dbsearch` query extension, despite SDF being supported for molecule input/output and query generation. The JSON session format stores a `points` array; point fields and defaults are defined in `readPharmaPointsJSON` and `convertPharmaJson`. Supported feature names in the default definitions are `Aromatic`, `HydrogenDonor`, `HydrogenAcceptor`, `PositiveIon`, `NegativeIon`, and `Hydrophobic`. A query requires at least three parsed feature points. Source inspection shows `radius` defaults to 0.1 when reading JSON, `size` to 1, and `minsize`/`maxsize` to 0/`UINT_MAX`; disabled points are skipped and unknown feature names are ignored. JSON can provide `vector` arrays or an `svector` object, unless `vector_on` is false. Exclusion spheres are represented as points named `ExclusionSphere`. There is a source-level inconsistency in the requirement parser: it tests whether `required` is a string but reads `requirement`; verify and decide how to preserve or correct this behavior against the original executable. Coordinates are read directly as doubles without a unit conversion in Pharmer. The expected coordinate convention, vector acceptance, and tolerance semantics still require experimental confirmation.

The source computes point weights as `1/radius^2`; default weighted RMSD is constrained to at most 1.0 and each fitted feature displacement must be within its radius. The result's reported `val` is unweighted RMSD for the selected weighted alignment, and `-max-rmsd` applies to that value. `-unweighted-rmsd` selects an unweighted alignment. These source facts must still be checked against a baseline executable.

## Existing tests and examples

The repository now contains a redistributable phenol fixture, a seven-molecule
feature panel, a two-conformer SDF, generated query baselines, and CLI/Python
integration tests. Cross-platform searches cover positive and negative cases,
rigid transforms, tolerance neighborhoods, RMSD ranking and thread consistency.
Three full-feature self-query misses found during the initial port were traced
to query-side use of only the first H-bond vector while database triplets used
the mean of multiple vectors. Query and target encoding now share
`PharmaPoint::matchingVector()`; fixture and ChEMBL searches confirm the
self-hits on Linux and Windows. The small fixtures are not a complete
validation matrix for a stable release.

## Initial build and validation status

The pinned Linux reference build and native Windows x86-64 MinGW-w64 build pass
the current CLI and Python integration cases. A local Windows ZIP with DLL
closure and runtime data passed a smoke test from an extracted directory with
restricted `PATH` on the current hosted Windows build. Both jobs in Actions
run 40 passed. The extracted package also passed the isolated-path smoke test
from a folder with spaces and a non-ASCII character, using a temporary drive
alias. Diverse single-conformer performance has been measured through 998,071
molecules, and a 9,974-molecule multi-conformer set now has matching Windows
and Linux hit identities and RMSDs. Large multi-conformer performance and the
remaining scientific cases are summarized in `validation.md`.

## Status update (2026-12-05)

The original source findings above remain the audit baseline. Since that
baseline, the repository has a CMake build and pinned Linux reference
environment, native Windows x86-64 build, dependency-closed ZIP, standard
library Python wrapper, regression fixtures, and Linux/Windows CI. Current
hosted run 85 passed both platform jobs, including the Windows isolated ZIP
test. Scientific and packaging evidence is summarized in `validation.md` and
`benchmarks.md`.

Database build markers now reject a mismatched platform/compiler/Open Babel
identity, while marker-free legacy databases remain supported. Structural
truncation and malformed-query tests reject the tested cases. Same-size
point-data corruption is still undetected because the legacy database stores
no integrity data; the regression is recorded as an expected failure. A full
database hash check on every search would require rereading the large mapped
files, so a practical integrity design remains open. Windows and Linux
databases have different binary layouts and are not interchangeable.

The real diverse ChEMBL 37 benchmark now includes 249,490 molecules and
498,918 conformers, with matching hit identities, ranking, and RMSDs for two
queries across independent Windows and Linux indexes. Warm search timings are
below one second; one-million-molecule multi-conformer performance and
controlled cold-cache timing remain unmeasured. This is validation evidence,
not a claim that every feature geometry or input format is equivalent.

## Recommended porting order

1. Extend directional-boundary and ranking validation with additional diverse query geometries.
2. Investigate a practical integrity mechanism for same-size database corruption without forcing a full index scan before every search.
3. Measure multi-conformer performance at larger scale where available memory and build time permit, and measure cold-start behavior under controlled cache conditions.
4. Retain platform-specific database generation requirements and keep the Windows package on the hosted isolated-path regression gate before any stable release.
