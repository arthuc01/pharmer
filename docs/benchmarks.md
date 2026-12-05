# Benchmarks

The checked-in feature panel has seven generated molecules and is for
correctness smoke tests only. It must not be used to claim screening
throughput. `scripts/prepare_chembl_benchmark.py` prepares a reproducible,
diverse ChEMBL 37 sample for real-chemistry measurements. An initial
99-molecule sample has been benchmarked on the local Windows build and pinned
Linux reference. This small run validates the benchmark path; it does not
establish large-library performance or the 250,000-compound target.

## Harness

`scripts/benchmark.py` accepts a multi-record 3D SDF and one or more Pharmer
JSON queries. It creates a separate database for each requested thread count
and writes `benchmark.json` into a new output directory. It atomically saves
an initial `running` report, then updates it after each database build and
search. A completed run is marked `complete`; if the process is interrupted,
the last saved report remains available with its progress fields. The report
includes the following fields. For an existing database, pass
`--existing-database`, `--existing-molecules`, and
`--existing-conformations`; multiple thread counts can reuse the same index.
Such a report marks the database as reused and leaves build timing fields empty
rather than implying that a build was measured.

- Dataset source/version, licence and input hash; OS, architecture, processor,
  logical CPU count, installed memory, Python, benchmark source revision,
  executable path and executable SHA-256.
- Molecule and conformation counts reported by Pharmer.
- Database build wall time, index creation time, peak working set and size.
- Search wall and CLI time, native stage timings for database loading, query
  initialization, search execution and result export, query point count/hash,
  hit identities, hit count, unique matched molecule/conformer counts, molecule
  selectivity, peak working set, repeated runs and ranked-hit/RMSD consistency
  across thread counts.
- Optional SDF export wall time, estimated export overhead and file size.

`scripts/compare_benchmark_reports.py` compares reports only when they use the
same input SDF hash and query hashes. It checks hit molecule IDs, the number of
conformer hits per molecule, and RMSDs within a configurable tolerance
(default `1e-5`). It also reports whether ranked molecule order agrees; order
differences do not fail the cross-platform comparison because equivalent hits
can tie. The comparison requires each platform's repeated and multithreaded
consistency checks to pass. It selects the first repeat at the requested thread
count (one by default); use `--threads 8` when comparing reports that contain
only eight-thread runs.

The harness sets `PHARMER_TIMING=1` for its child processes. Pharmer writes
stage timings to stderr without changing result rows: `database_load_seconds`
covers `loadDatabases()`, `query_initialization_seconds` covers query parsing
and construction, `search_execution_seconds` covers `query.execute()`, and
`result_export_seconds` covers text/SDF output. Wall time still measures the
whole subprocess; the legacy CLI `Time:` value starts after database loading.
The export stage is zero when output is not requested. For a separate export
comparison, use the raw wall times together with the measured result export
stage.

Example (PowerShell):

```powershell
$env:PHARMER_EXECUTABLE = 'C:\PharmerPortable\bin\pharmer.exe'
$env:PYTHONPATH = 'C:\PharmerPortable\python'
python scripts/benchmark.py `
  --input data\chembl-3d-250k.sdf `
  --query queries\selective.json `
  --query queries\broad.json `
  --output results\chembl-250k-run1 `
  --dataset-source 'ChEMBL <pinned release>, prepared 3D SDF; source URL' `
  --dataset-license 'CC BY-SA 3.0 Unported' `
  --threads 1 2 4 8 --repeats 3 --export-results
```

The output directory must not exist. Keep dataset version, preparation command,
conformer generation method and query files with the resulting report. Run
separate input sets near 1k, 10k, 50k, 250k and 1m unique molecules where
possible. Report unique molecules and conformers separately. A
single-conformer-per-molecule input does not measure the cost or benefits of
conformer expansion.

## ChEMBL 37 sample preparation

`scripts/prepare_chembl_benchmark.py` requests the official ChEMBL web services
and fails if the API reports a release other than the pinned `ChEMBL_37`. If
the status endpoint is unavailable during a resume, it may use existing cache
metadata only when that metadata is already pinned to the requested release;
the manifest records that the live status check was unavailable. It never uses
the fallback to create an unpinned cache. Missing API pages are retried four
times, fetched with four bounded workers, and persisted as failure markers so
the exact available-page sample can be resumed and reproduced. A small
sample was prepared successfully after earlier intermittent API errors. The
helper samples pages across the molecule catalog with a deterministic query,
filters for structures with canonical SMILES, molecular weight 150 to 700 Da,
and at least eight heavy atoms. It generates 3D conformers using RDKit ETKDGv3
and MMFF optimization where parameters are available. One conformer per
molecule is the default; `--conformers-per-molecule N` requests multiple
conformers. `--threads N` parallelizes independently seeded molecule jobs while
preserving selected order. The manifest records requested and actual conformer
counts, embedding failures, and per-molecule shortfalls; molecule-level
embedding or serialization failures are recorded in the manifest and do not
abort the whole sample. API page requests use retries and an extended timeout;
pages still unavailable after retries are marked in the cache and skipped. The
manifest reports requested and available offsets, while the helper checks that
enough filtered candidates remain for the requested selection. Selection
defaults to the Morgan fingerprint MaxMin picker. For very large benchmark
samples, `--selection-strategy catalog-random` uses a fixed Python random seed
to sample from structures gathered across evenly spaced catalog pages; this
avoids the long single-threaded MaxMin selection at high sample counts. Remove
a `page_<offset>.failed.json` marker to retry that page. The selected ChEMBL ID
order is cached with the API pages. To retry after an interrupted or undersized
candidate sweep, increase `--candidate-pages`; a larger grid
reuses cached successful pages and fetches the additional offsets. To retry
after an interrupted conformer run, move its incomplete output directory aside;
the next run reuses the cached selection. When some structures fail, the SDF
filename reflects the number actually generated. The script writes the exact
selected ChEMBL IDs,
sampling offsets, RDKit version, license, preparation settings and SDF SHA-256
to an adjacent `manifest.json`.

Example (development machine with RDKit already installed):

```powershell
python scripts/prepare_chembl_benchmark.py `
  --output build\chembl37-diverse-1000 `
  --count 1000 --candidate-pages 30 --page-size 100 --threads 8
```

RDKit is only needed for this development dataset-preparation step; it is not a
PharmerPortable runtime dependency. Keep the generated SDF outside Git. Initial
benchmark sets used one conformer per molecule; the multi-conformer run below
records conformer expansion and its shortfalls. ChEMBL is licensed CC BY-SA
3.0; preserve attribution and license terms for any redistribution of the
derived set. The official [ChEMBL data
services documentation](https://chembl.gitbook.io/chembl-interface-documentation/web-services/chembl-data-web-services)
describes the paginated API, and the [ChEMBL site](https://www.ebi.ac.uk/chembl/)
states its current license.

## Diverse multi-conformer validation (2026-12-05)

The preparation helper was extended with `--conformers-per-molecule` and
validated on a catalog-wide ChEMBL 37 sample. Reproduce the selection and
conformer settings with:

```powershell
python scripts/prepare_chembl_benchmark.py `
  --output build\chembl37-multiconformer-10000 `
  --count 9987 --candidate-pages 200 --page-size 100 `
  --selection-strategy catalog-random --seed 1729 --threads 8 `
  --conformers-per-molecule 2
```

The 200 evenly spaced pages yielded 18,937 candidates. Of 9,987 requested
molecules, 13 failed ETKDGv3 embedding; four more generated only one of the two
requested conformers. The resulting set contains 9,974 unique molecules and
19,944 conformers (9,970 molecules with two conformers and four with one).
RDKit 2026.09.2 generated the conformers and applied MMFF optimization when
parameters were available. The CC BY-SA 3.0 SDF is 90,714,806 bytes with
SHA-256
`3ff9d316923a25a5e3e67703a2e52efb25d72ac1e8157c165ab2025ff69ff74e`.
The adjacent manifest records the selected IDs, failures, shortfalls, seed,
release, and preparation parameters.

The same SDF was indexed independently on Windows and Linux. Pharmer reported
9,974 molecules and 19,944 conformations on both. The Windows index is
1,256,353,321 bytes; the Linux index is 1,246,653,991 bytes. A 16-feature
query generated from the first conformer returned both conformers of molecule
ID 0 on both builds, each at RMSD `0.00060913194`. The exact hit set, two-hit
count, rank, and RMSD matched over three repeated eight-thread searches; the
cross-platform report comparison passed with maximum RMSD delta 0.0 at
tolerance `1e-5`. The query SHA-256 is
`39aaff6289c4105ad58e58602253c6f1a3aabb600deabd8406925dcd68f11d42`.

This checks cross-platform behavior with multiple conformers across roughly
10,000 diverse molecules. The databases were read from the Windows-mounted
workspace in WSL, so Linux wall times are not a controlled platform benchmark.
It does not establish multi-conformer throughput at 250,000 or one million
molecules. SDF, indexes, reports, and query remain in ignored `build/`.

The saved comparison can be regenerated with:

```powershell
python scripts/compare_benchmark_reports.py `
  --windows-report build\chembl37-multiconformer-10000-report-win\benchmark.json `
  --linux-report build\chembl37-multiconformer-10000-report-linux\benchmark.json `
  --output build\chembl37-multiconformer-10000-comparison.json `
  --threads 8
```

## Catalog-wide 250k multi-conformer sample (2026-12-05)

The ChEMBL 37 catalog-random preparation used 401 evenly spaced catalog pages,
seed 1729, RDKit 2026.09.2, ETKDGv3 and MMFF optimization when parameters were
available. Of 250,000 selected structures, 510 failed generation or
processing; the resulting CC BY-SA 3.0 dataset contains 249,490 unique
molecules and 498,918 conformers (249,428 molecules have two conformers and
62 have one). The 2,283,901,964-byte SDF has SHA-256
`de9a9bbc1e71bf9ab475663acf593a1d9e9107107fb531c832e02b888d196276`.
The same sample can be regenerated with RDKit 2026.09.2 using:

```powershell
python scripts/prepare_chembl_benchmark.py `
  --output build\chembl37-diverse-250000-multiconformer-repro `
  --count 250000 --candidate-pages 401 --page-size 1000 `
  --selection-strategy catalog-random --seed 1729 --threads 12 `
  --conformers-per-molecule 2
```

The manifest records the selected IDs, failed page offsets, structure
processing failures and per-molecule conformer shortfalls. API availability
can change over time; an exact SDF hash is only expected when the same ChEMBL
release data and cached page responses are used. The generated dataset, query
files, indexes and full reports remain outside Git in ignored `build/`
artifacts.

| Platform | Build wall time | Index creation | Index size | Peak working set |
|---|---:|---:|---:|---:|
| Windows x86-64, 8 threads | 5,520.10 s | 1,158.04 s | 33,500,915,867 B | 13,887,127,552 B |
| Ubuntu 22.04 Linux reference, 8 threads | 3,475.37 s | 1,855.33 s | 32,844,744,811 B | 13,484,818,432 B |

The two independently built indexes contained all 249,490 molecules and
498,918 conformers. The first comparison used locally generated queries that
were not retained, so they could not be reconstructed from the report alone.
The reproducible query set now uses the first SDF record, `CHEMBL588828`, and
is checked in under `tests/fixtures/chembl37_benchmark_queries/`. Regenerate
both query files with the Pharmer executable built on the platform being
tested:

```powershell
python scripts/prepare_chembl_benchmark_queries.py `
  --input build\chembl37-diverse-250000-multiconformer\chembl_37_diverse_249490_2confs.sdf `
  --output-dir build\chembl37-diverse-250000-multiconformer\queries
```

The helper runs native pharmacophore generation on the complete first SDF
record, normalizes numeric JSON spellings, and selects the first three
`Aromatic` features in native feature order for the smaller query. The full
query has 21 features. Their canonical LF JSON SHA-256 values are
`775af23d2d13e50fc80e18b5f27f8ebe1e005cdb19163618de7fe2d395ec2616` (full)
and `e15dbb5d1f6e7fd1a30497488641b77e3a858b06c2233cb4e24632de7aff2f0e`
(three Aromatic features).

For these checked-in queries, the three-feature search returned 4,533 hits
covering 1,856 molecules and 3,710 conformers; the full query returned two
hits covering one molecule and two conformers. Windows and Linux hit
identities, conformer counts, ranking and RMSDs matched exactly at both one
and eight threads; maximum RMSD delta was 0. The table gives the median of
three search wall-time measurements. The first Linux single-thread measurement
was a cold/cache outlier (0.616 s for the three-feature query and 3.834 s for
the full query); later repeats were at or below 0.111 s.

| Query | Windows 1 thread | Windows 8 threads | Linux 1 thread | Linux 8 threads |
|---|---:|---:|---:|---:|
| 3 Aromatic features | 0.109 s | 0.109 s | 0.111 s | 0.158 s |
| 21 features | 0.142 s | 0.109 s | 0.111 s | 0.108 s |

These search timings exclude database construction and result export. SDF
export was measured separately at eight threads against the same platform's
existing index with `scripts/benchmark.py --export-results`. The three-feature
query wrote 4,533 conformer hits (1,856 molecules; 3,710 conformers). Windows
wrote 12,401,549 bytes; Linux wrote 12,011,261 bytes. The full query wrote two
hits in files of 5,462 bytes on Windows and 5,292 bytes on Linux. The differing
file sizes were observed, but byte-for-byte SDF content was not compared.

| Platform / cache observation | Three-feature export wall time | Native export stage | Full-query export wall time |
|---|---:|---:|---:|
| Windows first run | 12.467 s | 12.35 s | 0.111 s |
| Windows immediate warm repeats | 0.266-0.310 s | 0.15-0.19 s | 0.109-0.112 s |
| Ubuntu Linux cold run, output on native `/tmp` | 86.412-88.53 s | 86.36-87.75 s | 0.108-0.114 s |
| Ubuntu Linux immediate warm repeats, output on native `/tmp` | 0.204-0.28 s | 0.13-0.22 s | 0.108-0.114 s |

The Linux native-filesystem timings come from the saved benchmark report and
three direct CLI runs; a separate run writing the same SDF to the Windows
mounted workspace also took 88.265 s. This suggests cold molecular-data page
reads dominate the slow cases, while the mounted output location is not their
only cause. Cache state was observed rather than explicitly cleared, so these
are measured cold-like and immediate warm cases, not a controlled cache
experiment. The export runs used the same query hashes and datasets; the report
comparator confirmed matching hit identities, counts, ranking and RMSDs with
maximum delta 0. The reports and exported SDFs remain in ignored `build/` or
native WSL `/tmp` output directories.

To repeat this measurement, run the harness on each platform with a fresh
output directory. It builds an eight-thread database, runs the searches three
times, and performs the additional SDF export after the final repeat. Keep the
output directory on a local filesystem for timing comparisons; the harness
also reads and hashes the source SDF and query files before searching. To omit
the one-time index build, pass `--existing-database` and its molecule and
conformation counts.

```powershell
python scripts/benchmark.py `
  --input build\chembl37-diverse-250000-multiconformer\chembl_37_diverse_249490_2confs.sdf `
  --query tests\fixtures\chembl37_benchmark_queries\chembl37_588828_three_aromatic.json `
  --query tests\fixtures\chembl37_benchmark_queries\chembl37_588828_full.json `
  --output build\export-run `
  --dataset-source ChEMBL37-catalog-random-249490-two-conformer `
  --dataset-license CC-BY-SA-3.0 `
  --threads 8 --repeats 3 --export-results
```

The Windows benchmark's original file-backed output capture truncated stdout
on a broad query, causing the report to show zero rows even though exported
SDF contained 9,510 hits. The harness now drains stdout and stderr concurrently
through pipes, and tests both streams with output larger than typical pipe
buffers. The corrected reports and report-to-report comparison are saved under
`build/chembl37-diverse-250000-multiconformer/`.

## Catalog-wide 998k sample (2026-12-04)

The preparation helper sampled the pinned ChEMBL 37 release (release date
2026-05-01) across its molecule catalog. Of 2,000 requested evenly spaced API
pages, 1,801 were available; 199 failed after retries with server errors and
are recorded in the cache and manifest. The available pages yielded 1,703,703
candidate structures after the documented filters. Fixed-seed catalog-random
selection and ETKDGv3 produced 998,071 unique molecules with one conformer each;
1,929 selected structures failed embedding. RDKit 2026.09.2 and MMFF optimization
where parameters were available were used. The SDF is 4,541,012,010 bytes with
SHA-256 `32ee9651da2d419aea2f31749881655906116069f76e35d88f151dd78d82054b`.
The manifest records the source release, filters, page offsets, unavailable
pages, failures, seed, settings, and license. This generated dataset remains
outside Git.

On Windows x86-64 with eight threads, Pharmer indexed all 998,071 molecules
and conformers. The completed database occupies 100,110,145,263 bytes
(93.22 GiB). Database creation took approximately 2 h 45 min, measured from
the native process start and the final index-file write; the benchmark driver
stalled while reading its captured output after database creation, so an
exact harness build time, index-only time, and peak-memory report were not
saved. The largest observed native working set during finalization was about
27.6 GB; this is a sampled observation, not a verified peak.

The completed Windows search report is
`build/chembl37-998k-search-report-win-8t/benchmark.json` (ignored by Git). It
reused the existing database, so it records search measurements and the
database size but leaves build time and peak build memory unavailable. In
three eight-thread repeats, the three-point query returned 19,984 conformer
hits from 17,990 molecules each time. The two warm repeats took 0.166 and
0.171 s wall time; the native search stage was 0.06 s. The query SHA-256 is
`d9440a9cdb81d92a273d5144fc489c6ab81e6cead37bb458b082058945b55a49`.
The 21-point query had zero hits in all three repeats; two warm runs took
0.115 and 0.119 s wall time (native search stage 0.01-0.02 s). Its SHA-256 is
`daa0e9bbfbd38580c4391f7142f945a99fb2a81e71ecb8e6da9063d73ac73217`. The
warm searches meet the one-minute target at roughly one million molecules.
The first direct three-point invocation immediately after database creation
took 91.94 s wall time while Windows paged in the freshly written 93 GiB
index; Pharmer timed database loading at 9.6 s and search execution at 0.07 s.
That cold-load case exceeded the target. Later measurements used a warm OS
cache.

### Native Linux million-molecule comparison (2026-12-05)

The pinned Linux reference build indexed the same ChEMBL 37 SDF natively in
Ubuntu 22.04 under WSL2. The 4.54 GB SDF was staged on the Linux filesystem to
avoid Docker Desktop's 9p bind-mount path. Pharmer indexed all 998,071 unique
molecules and conformers in 3,988.97 s wall time (66.5 min); the native index
stage reported 1,605.46 s. The database is 98,748,217,069 bytes (91.97 GiB),
and the benchmark process peak working set was 18,797,522,944 bytes (17.51
GiB). The build used eight threads as recorded by the CLI; the full build is
CPU and filesystem intensive on this development machine.

With eight search threads, the three-point query returned 19,984 conformer
hits from 17,990 molecules in all three repeats. Wall times were 0.507 s on
the first measured run and 0.102 s on each repeat. The 21-point query returned
zero hits in all three repeats, in 0.503, 0.051 and 0.051 s. Both queries had
identical ranked hit identities and RMSDs across repeats. Windows and Linux
reports used identical input and query hashes. The comparison passed for
both queries: exact molecule and conformer hit counts, exact ranked order, and
maximum RMSD difference 0.0 (tolerance `1e-5`). The Linux and Windows indexes
were built independently because the platform-specific database marker rejects
cross-platform reuse.

The Windows and Linux searches both meet the one-minute warm-search target on
this library. The warm Linux runs were faster in this measurement, but the
first-run cache states differed: the Linux index had just been constructed in
the same environment, whereas the first Windows direct search paged in its
index from disk. Treat the wall-time comparison as an observed run, not a
controlled cold-versus-cold platform benchmark.

The three-point SDF export contained 19,984 hits, occupied 50,371,821 bytes
(48.0 MiB), and took 432.41 s wall time. This separate export run includes
reading the indexed conformers and writing SDF; indexed screening timings do
not include that cost. A 21-point export with no hits produced an empty file.
Search result export is therefore a distinct performance cost and should be
measured for the expected hit volume.

The raw Linux report is `build/chembl37-998k-benchmark-linux-8t.json` and the
cross-platform comparison is
`build/chembl37-998k-cross-platform-comparison-8t.json` (both ignored by Git).
The comparison command now accepts `--threads 8` for reports that contain
only a multithreaded baseline. Earlier Docker attempts failed at the 9p mount
or container storage layer; the local-filesystem WSL run completed and
supersedes those attempts.

Recreate the saved comparison with:

```powershell
python scripts/compare_benchmark_reports.py `
  --windows-report build/chembl37-998k-search-report-win-8t/benchmark.json `
  --linux-report build/chembl37-998k-benchmark-linux-8t.json `
  --output build/chembl37-998k-cross-platform-comparison-8t.json `
  --threads 8
```

## Dataset and interpretation

### Initial real-chemistry run (2026-12-03)

The live ChEMBL 37 API reported status `UP`. The preparation helper sampled
eight catalog pages of 100 records, selected 100 structures by Morgan
fingerprint MaxMin picking, and produced 99 ETKDGv3 conformers; embedding
failed for `CHEMBL4636661`. The SDF contains 99 unique molecules and 99
conformers, is 474,485 bytes, and has SHA-256
`c98df0fba9f170c04bbbbab59fc33a00f46dfb8e3df600020c1adeca716c8fe2`.
Its generated 17-feature self-query returned zero hits on both systems with
the pre-fix query-vector behavior. The multi-vector averaging mismatch was
fixed and later checked on the 995-molecule ChEMBL set; this historical 99-
molecule run was not rerun and is not counted as a positive scientific check.

For a screening-path smoke benchmark, a second query retained the first three
points from the same native-generated query (query SHA-256
`d9440a9cdb81d92a273d5144fc489c6ab81e6cead37bb458b082058945b55a49`). It
returned three ranked hits on both platforms. Hit identities and RMSDs matched
exactly across platforms and remained identical for 1 and 2 threads over
three runs. The query matches 3 of 99 molecules (3.03%).

| Platform | Threads | Build wall time | Database size | Peak build working set | Median search wall time |
|---|---:|---:|---:|---:|---:|
| Windows x86-64 | 1 | 0.870 s | 18,285,411 B | 28,237,824 B | 0.062 s |
| Windows x86-64 | 2 | 0.821 s | 18,285,411 B | 28,241,920 B | 0.062 s |
| Linux reference container | 1 | 3.978 s | 18,060,084 B | 30,666,752 B | 1.327 s |
| Linux reference container | 2 | 4.846 s | 18,060,084 B | 30,539,776 B | 0.708 s |

The Linux database was built and searched inside Docker with the SDF mounted
from the Windows workspace, so these timings include cross-filesystem I/O and
are not a fair platform speed comparison. Linux and Windows used the same SDF
and query hashes. Result export produced 7,480 bytes on Windows and 7,244
bytes on Linux; output metadata may differ between platform builds. The full
JSON reports and generated dataset remain in ignored `build/` artifacts and
are not committed. This 99-molecule measurement is a smoke test, not a 1k
library benchmark.

### ChEMBL 37 near-1k cross-platform run

The helper was run with `--count 1000 --candidate-pages 8 --page-size 1000`.
It selected 7,305 usable candidates; five selected structures failed
embedding, leaving 995 unique molecules and 995 conformers. RDKit was
2026.09.2. The SDF is 4,619,594 bytes with SHA-256
`6f06d3cfb3dde7314086450fb12327124e841040f9e18b69bb444b35944c13f0`.
The query retained the first three points from a 17-point Pharmer-generated
query for the first SDF record; its SHA-256 is
`eb183bdbe1c41dc00294aed4f8d4de4e0d6e9c27c3d96390a52be0f29f342d7b`.
It returned 43 hits (4.32% molecule selectivity). Linux and Windows produced
the same ranked hit identities and exactly equal RMSDs. Within each platform,
hit ordering and RMSDs were identical for 1 and 2 threads over three repeats.

| Platform | Threads | Build wall time | Database size | Peak build working set | Median search wall time |
|---|---:|---:|---:|---:|---:|
| Windows x86-64 | 1 | 3.535 s | 104,076,906 B | 55,365,632 B | 0.061 s |
| Windows x86-64 | 2 | 3.537 s | 104,076,906 B | 55,623,680 B | 0.062 s |
| Linux reference container | 1 | 13.330 s | 103,790,139 B | 57,434,112 B | 1.469 s |
| Linux reference container | 2 | 11.640 s | 103,773,755 B | 57,425,920 B | 0.915 s |

The Linux measurements include Docker access to the SDF mounted from the
Windows workspace and are not a fair platform speed comparison. Native
database sizes differ, including a small Linux thread-count variation. SDF
export produced 104,772 bytes on Windows and 101,439 bytes on Linux. These
figures are initial cross-platform performance observations, not a benchmark
of the 250,000-compound target. Full reports, dataset manifest and data remain
in ignored `build/` artifacts.

### ChEMBL 37 near-10k cross-platform run

The helper was run with `--count 10000 --candidate-pages 30 --page-size 1000`.
It selected 28,533 usable candidates and generated 9,987 unique molecules with
9,987 conformers; 13 structures failed embedding. The SDF is 44,917,903 bytes
with SHA-256
`dad18a22ca1285b1005c9ba9ca927a72c74a363a853bea9d206619142e3557cd`.
This run used the same three-point query and query hash as the near-1k run. It
returned 407 hits (4.07% molecule selectivity). The ranked hit identities and
RMSDs matched exactly between Windows and Linux, and stayed identical at 1 and
2 threads for three repeats on each platform.

| Platform | Threads | Build wall time | Database size | Peak build working set | Median search wall time |
|---|---:|---:|---:|---:|---:|
| Windows x86-64 | 1 | 55.773 s | 952,969,371 B | 279,011,328 B | 0.074 s |
| Windows x86-64 | 2 | 53.184 s | 952,969,371 B | 278,814,720 B | 0.085 s |
| Linux reference container | 1 | 146.522 s | 945,371,244 B | 280,883,200 B | 1.060 s |
| Linux reference container | 2 | 122.684 s | 945,371,244 B | 281,427,968 B | 1.110 s |

The Linux build and searches include Docker access to files mounted from the
Windows workspace, so the wall times are not a platform speed comparison.
Result export produced 979,308 bytes on Windows and 948,161 bytes on Linux.
This is one real-library scale point with one conformer per molecule and one
three-point query. It does not establish performance for larger queries,
multiple conformers, or the 250,000-compound target. Full reports, dataset
manifest and data remain in ignored `build/` artifacts.

### Additional 9,987-molecule query and thread sweep (2026-12-03)

A second three-point query (`build/chembl37-query-3pt.json`, SHA-256
`d9440a9cdb81d92a273d5144fc489c6ab81e6cead37bb458b082058945b55a49`) was
screened against the same ChEMBL SDF (SHA-256
`dad18a22ca1285b1005c9ba9ca927a72c74a363a853bea9d206619142e3557cd`). It
returned 176 conformer hits across 156 unique molecules, or 1.56% molecule
selectivity. Windows and Linux produced identical ranked hit identities and
RMSDs at 1, 2, 4, and 8 threads; repeated runs and thread counts were
consistent. This adds a lower-selectivity point to the 407-hit query above.

| Platform | Threads | Build wall time | Database size | Peak build working set | Median search wall time | One export run |
|---|---:|---:|---:|---:|---:|---:|
| Windows x86-64 | 1 | 45.128 s | 952,969,371 B | 279,670,784 B | 0.060 s | 0.061 s |
| Windows x86-64 | 2 | 58.289 s | 952,969,371 B | 279,597,056 B | 0.060 s | 0.061 s |
| Windows x86-64 | 4 | 47.292 s | 952,969,371 B | 279,977,984 B | 0.061 s | 0.063 s |
| Windows x86-64 | 8 | 68.284 s | 952,969,371 B | 280,395,776 B | 0.062 s | 0.061 s |
| Linux reference container | 1 | 108.720 s | 945,371,244 B | 281,165,824 B | 1.167 s | 1.612 s |
| Linux reference container | 2 | 138.008 s | 945,371,244 B | 281,190,400 B | 1.058 s | 1.208 s |
| Linux reference container | 4 | 127.132 s | 945,371,244 B | 281,649,152 B | 1.222 s | 1.411 s |
| Linux reference container | 8 | 115.267 s | 945,371,244 B | 281,333,760 B | 1.261 s | 1.165 s |

The search columns are medians of three no-export runs. The export column is a
single additional run, not a median. Linux reads and writes through Docker's
mount of the Windows workspace, so its timings include cross-filesystem I/O and
are not a fair platform comparison. The 8-thread build was not faster than the
1-thread build on either environment. These data cover 9,987 molecules and one
query; they do not establish 250,000-compound throughput. Full reports and
indexes remain in ignored `build/` and `build-win/` directories.

### ChEMBL 37 near-50k cross-platform run (2026-12-04)

The diverse sample helper selected 50,000 ChEMBL IDs from 120 catalog pages
(page size 1,000; seed 1729) and produced 49,914 ETKDGv3 conformers after
MMFF optimization where parameters were available. Embedding failed for 86
structures; the manifest records those IDs. RDKit 2026.09.2 parsed 49,911
records with its strict sanitizer, while Pharmer successfully indexed all
49,914 records on both platforms. The SDF is 216,822,805 bytes with SHA-256
`f3d50838a3868d0223484892026e8a07d914d9382d6ee2b4ef78889e587dec4d`.

The three-point query (`chembl37-query-3pt.json`, SHA-256
`d9440a9cdb81d92a273d5144fc489c6ab81e6cead37bb458b082058945b55a49`)
returned 877 conformer hits across 788 molecules (1.5787% molecule
selectivity). The ranked hit identities and RMSDs matched exactly between
Windows and Linux. On Windows, all hit identities and RMSDs were consistent
across 1, 2, 4, and 8 threads and three repeats per setting. Linux completed
three repeats at one thread with the same results.

| Platform | Threads | Build wall time | Database size | Peak build working set | Median search wall time | Median CLI time | Export wall time |
|---|---:|---:|---:|---:|---:|---:|---:|
| Windows x86-64 | 1 | 277.166 s | 4,597,392,210 B | 1,267,716,096 B | 0.072 s | 0.010 s | 1.191 s* |
| Windows x86-64 | 2 | 381.046 s | 4,597,371,730 B | 1,268,568,064 B | 0.074 s | 0.010 s | 0.139 s |
| Windows x86-64 | 4 | 397.424 s | 4,597,371,730 B | 1,268,551,680 B | 0.073 s | 0.010 s | 0.135 s |
| Windows x86-64 | 8 | 405.469 s | 4,597,371,730 B | 1,268,973,568 B | 0.074 s | 0.010 s | 0.135 s |
| Linux reference container | 1 | 674.050 s | 4,581,966,627 B | 1,269,784,576 B | 12.242 s | 0.020 s | 3.923 s |

Search wall times are medians of three no-export subprocess runs. The CLI time
includes query initialization and search; the larger Linux wall time includes
Docker Desktop access to the Windows-mounted database and is not comparable to
native Windows wall time. Linux export also writes through that mount. The
single Windows export for one thread was a cold outlier (`1.191 s`); its other
thread-count exports were approximately `0.14 s`. Export sizes were 2,272,519
bytes on Windows and 2,200,688 bytes on Linux. Database page layouts and sizes
differ by platform, so build and search each database on the same platform.

The Windows search wall time for this selective 50k query was under 0.1 s,
which is encouraging for the initial screening use case. This single query,
one-conformer-per-molecule dataset does not validate 250k screening time,
larger pharmacophores, or multi-conformer behavior. Full JSON reports, the
ChEMBL manifest, SDF, and indexes remain in ignored `build/` artifacts; the
large molecular data is not committed.

#### Additional 14-point self-query

Pharmer generated a 14-point query from the first SDF record,
`CHEMBL1884817` (query SHA-256
`45436ed5d078b3d3a2b2595b0d70f04dc2345cade5e1c4b7afa424214e4cd2fb`). It
returned the source compound as the sole hit (molecule ID 0, conformer 0) at
RMSD `0.00066871679` on both platforms. All three repeats at 1, 4, and 8
threads returned the same hit and RMSD.

| Platform | Threads | Median search wall time |
|---|---:|---:|
| Windows x86-64 | 1 | 0.067 s |
| Windows x86-64 | 4 | 0.069 s |
| Windows x86-64 | 8 | 0.066 s |
| Linux reference container | 1 | 0.888 s |
| Linux reference container | 4 | 0.957 s |
| Linux reference container | 8 | 1.330 s |

Linux wall times include Docker Desktop access to the Windows-mounted database.
The hit check expands the 50k evidence to a less selective self-match with a
14-point query; it does not replace the broader directional and multi-conformer
validation still pending.

ChEMBL is one suitable source for openly licensed molecular structures. It is
distributed under CC BY-SA 3.0; cite the exact release and ChEMBL publication,
retain attribution, and check the licence of any separately derived data.
ChEMBL notes that some calculated properties come from commercial software;
this benchmark should use structures and avoid extracting those properties.
See the [ChEMBL licensing FAQ](https://chembl.gitbook.io/chembl-interface-documentation/frequently-asked-questions/general-questions).

Use a reproducible diversity selection rather than the first N records in a
database dump. Record the structure standardization, salt handling, duplicate
policy, coordinate generation, conformer count, and any filters. Keep the
large source data outside Git and do not redistribute it unless its licence
permits that distribution.

### ChEMBL 37 249,466-molecule cross-platform run (2026-12-04)

The seeded catalog-random sample requested 250,000 ChEMBL IDs from 401 evenly
spaced catalog pages (page size 1,000). The selected structures all produced
ETKDGv3 conformers; the final SDF contains 249,466 unique molecules and one
conformer per molecule. It is 1,132,530,737 bytes with SHA-256
`d356455c39534ea70ab826c1a7ee638d9748a45fdb14a5c8d5c4199f5833489d`.
ChEMBL 37 is licensed CC BY-SA 3.0. The exact release, preparation and
sampling procedures are described above; source data and reports stay outside
Git in ignored `build/` directories.

Both platforms indexed all 249,466 records. The databases were built with one
and eight threads. The table gives end-to-end database creation wall time,
database size and peak working set. Windows and Linux native database files
are platform-specific and should be built on the platform where they are used.

| Platform | Threads | Build wall time | Index creation time | Database size | Peak working set |
|---|---:|---:|---:|---:|---:|
| Windows x86-64 | 1 | 1,887.558 s | 117.34 s | 23,470,484,939 B | 6,959,325,184 B |
| Windows x86-64 | 8 | 2,280.593 s | 147.93 s | 23,470,157,259 B | 6,960,476,160 B |
| Linux reference container | 1 | 4,122.451 s | 874.55 s | 23,433,993,628 B | 6,960,226,304 B |
| Linux reference container | 8 | 5,661.026 s | 2,203.26 s | 23,434,157,468 B | 6,960,947,200 B |

The Linux run used the pinned reference image under Docker Desktop on WSL2,
with the Windows workspace mounted into the container. Its timings therefore
include Windows-mounted filesystem I/O and do not represent native Linux
hardware performance.

Two query shapes were screened: the three-point query used above (SHA-256
`d9440a9cdb81d92a273d5144fc489c6ab81e6cead37bb458b082058945b55a49`) and a
21-point query (SHA-256
`daa0e9bbfbd38580c4391f7142f945a99fb2a81e71ecb8e6da9063d73ac73217`). Search
wall times below are medians of the two warm subprocess runs; the first
invocation is listed separately because its database-load cost was much
larger. CLI time is Pharmer's internal query/search timer and excludes
`loadDatabases()`.

| Query | Platform | Threads | First subprocess wall | Warm median wall | Warm CLI median | Results |
|---|---|---:|---:|---:|---:|---|
| 3 points | Windows | 1 | 497.566 s | 0.127 s | 0.02 s | 4,755 conformer hits / 4,307 molecules |
| 3 points | Windows | 8 | 0.638 s | 0.125 s | 0.02 s | 4,755 conformer hits / 4,307 molecules |
| 3 points | Linux reference | 1 | 12.621 s | 0.908 s | 0.19 s | 4,755 conformer hits / 4,307 molecules |
| 3 points | Linux reference | 8 | 2.470 s | 0.958 s | 0.07 s | 4,755 conformer hits / 4,307 molecules |
| 21 points | Windows | 1 | 5.268 s | 0.123 s | 0.03 s | 1 molecule |
| 21 points | Windows | 8 | 0.138 s | 0.124 s | 0.03 s | 1 molecule |
| 21 points | Linux reference | 1 | 9.393 s | 1.323 s | 0.47 s | 1 molecule |
| 21 points | Linux reference | 8 | 13.744 s | 1.637 s | 0.69 s | 1 molecule |

The first Windows one-thread 3-point invocation took 497.6 seconds wall-clock,
although Pharmer's internal search timer recorded 0.64 seconds. This is the
first search process after constructing the large mapped database and exposes
a substantial cold database-load cost. Thus warm searches for these queries
were well under one minute, while the full first invocation did not meet the
one-minute target. The benchmark records wall time as well as the CLI timer so
these costs remain visible.

The saved Windows and Linux reports were compared with
`scripts/compare_benchmark_reports.py` at RMSD tolerance `1e-5`. The comparison
passed: both queries had identical hit identities, conformer-hit counts and
ranking; maximum RMSD difference was 0; and each platform's repeated and
thread-count results were consistent. The three-point query matched 4,307
molecules on both platforms. These measurements cover one conformer per
molecule and two query shapes; they do not cover a million-molecule library,
diverse multi-conformer screening, or all directional feature cases. Full
reports and the cross-platform comparison remain in ignored `build/` artifacts.

## Synthetic infrastructure stress tests

`scripts/generate_stress_sdf.py` can create repeatable 1k/10k/50k records from
one fixture molecule, assigning each record a unique title. Use this only to
check file handling, index construction, thread consistency and harness
operation. The structures are duplicates and the resulting timings are not
evidence of real-library screening performance.

```powershell
python scripts/generate_stress_sdf.py `
  --input tests\fixtures\phenol.sdf `
  --output build\stress\phenol-10000.sdf `
  --count 10000 --title-prefix phenol-stress
```

### Local synthetic run (2026-12-03)

The generator and benchmark harness were exercised on Windows and the pinned
Linux reference container using one phenol structure repeated under unique
titles and a guanidinium negative query. The 10k SDF SHA-256 was
`b18b10eee046236cfcda735129da3d949d2a1437fa750946224678646146e586` on both
platforms. Pharmer reported the requested number of database molecules and
conformations, but the input contains only **one unique chemical structure**.
All searches returned zero hits; cross-thread identity consistency therefore
only confirms repeatable empty results.

| Platform / records | Threads | Build wall time | Database size | Peak working set | Median search wall time |
|---|---:|---:|---:|---:|---:|
| Windows / 1k | 1 | 0.569 s | 73,155,225 B | 23,830,528 B | 0.062 s |
| Windows / 1k | 2 | 0.626 s | 73,155,225 B | 23,834,624 B | 0.061 s |
| Windows / 10k | 1 | 14.003 s | 665,319,225 B | 26,324,992 B | 0.075 s |
| Windows / 10k | 2 | 6.269 s | 665,319,225 B | 26,320,896 B | 0.324 s |
| Linux / 10k | 1 | 20.379 s | 665,302,794 B | 28,893,184 B | 0.620 s |
| Linux / 10k | 2 | 22.251 s | 665,302,794 B | 28,889,088 B | 0.465 s |
| Windows / 50k | 1 | 60.581 s | 3,297,159,225 B | 36,671,488 B | 0.075 s |
| Windows / 50k | 2 | 50.348 s | 3,297,159,225 B | 36,945,920 B | 0.123 s |
| Linux / 50k | 1 | 120.072 s | 3,297,142,794 B | 39,149,568 B | 0.154 s |
| Linux / 50k | 2 | 99.640 s | 3,297,142,794 B | 39,366,656 B | 0.203 s |
| Windows / 250k | 1 | 275.803 s | 16,456,359,225 B | 88,657,920 B | 0.348 s |
| Linux / 250k | 1 | 646.449 s | 16,456,342,794 B | 91,303,936 B | 0.204 s |

Search medians are from three subprocess runs; the CLI's own timer rounded these
short searches to `0.00 s`. Cold-start/cache variation is visible in the
individual wall times, so the medians are infrastructure measurements only.
The binaries used Open Babel 2.4.1; Windows used UCRT64 GCC 16.2.0 and Boost
1.92.0, while the pinned Linux reference uses GCC 11.4.0 and Boost 1.74.0.
Database sizes differ slightly because the native binary layouts differ.
These results validate file and indexing paths through 250k records; they are not
representative screening-performance evidence and say nothing about the
250,000-compound target.

The 50k synthetic run used 50,000 title-unique phenol records (one unique
chemical structure, one conformer per record; 64,750,000 input bytes) and a
five-point guanidinium negative query. The SDF SHA-256 was
`b4ab67bea4eb08ee8d7c99825a73b8181d14b0128750ecc9052e72448134f3c0`; the
query SHA-256 was
`685380a11887b90331b0d5730bf316c8a5a40c59cd442de4de83bdd1e07b8d5e`.
All runs returned zero hits, so their result consistency is trivial. This
large-file/index stress case is not diverse chemistry and is excluded from the
real-library results above. Linux timings include the Windows-hosted Docker
mount and should not be compared directly with native Windows timings.

The 250k synthetic stress run also used 250,000 title-unique phenol records
(one unique structure and one conformer per record; 323,750,000 input bytes)
with the same five-point negative query. The SDF SHA-256 was
`a2c870250f11924e72db6b04fa10a139870dcf7095dda60ddcefc0da0bbc6489` and the
query SHA-256 was
`685380a11887b90331b0d5730bf316c8a5a40c59cd442de4de83bdd1e07b8d5e`.
Both platforms created databases larger than 16 GB and completed three
zero-hit searches. This exercises large-file offsets above 4 GB but does not
measure diverse 250k-compound screening. The three search wall times varied
substantially (Windows: 0.060, 0.348, 0.626 s; Linux: 0.156, 0.204, 0.304 s),
so the medians in the table are infrastructure observations only.
