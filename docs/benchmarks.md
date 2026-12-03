# Benchmarks

The checked-in feature panel has seven generated molecules and is for
correctness smoke tests only. It must not be used to claim screening
throughput. `scripts/prepare_chembl_benchmark.py` is a development helper for a
ChEMBL 37 dataset. The ChEMBL API has returned intermittent server errors
during this preparation attempt, so no benchmark dataset or performance
measurements have been produced yet.

## Harness

`scripts/benchmark.py` accepts a multi-record 3D SDF and one or more Pharmer
JSON queries. It creates a separate database for each requested thread count
and writes `benchmark.json` into a new output directory. The report records:

- Dataset source/version, licence, input hash, OS, Python and executable path.
- Molecule and conformation counts reported by Pharmer.
- Database build wall time, index creation time, peak working set and size.
- Search wall and CLI time, query point count/hash, hit identities, hit count,
  unique matched molecule/conformer counts, molecule selectivity, peak working
  set, repeated runs and ranked-hit/RMSD consistency across thread counts.
- Optional SDF export wall time, estimated export overhead and file size.

The native CLI reports combined query initialization and search time, so the
harness cannot separate those stages. Export overhead is estimated by
subtracting a no-export search from a separate export search and should be
interpreted alongside the raw wall times.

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

## ChEMBL 37 1,000-molecule preparation

`scripts/prepare_chembl_benchmark.py` requests the official ChEMBL web services
and fails if the API no longer reports the pinned `ChEMBL_37` release. Its
live molecule-page retrieval has not completed successfully yet. It samples
pages across the molecule catalog with a deterministic query, filters for
structures with canonical SMILES and molecular weight 150–700 Da, selects a
Morgan-fingerprint-diverse subset with a fixed seed, and generates one 3D
conformer per molecule using RDKit ETKDGv3 and MMFF optimization where
parameters are available. The script writes the exact selected ChEMBL IDs,
sampling offsets, RDKit version, license, preparation settings and SDF SHA-256
to an adjacent `manifest.json`.

Example (development machine with RDKit already installed):

```powershell
python scripts/prepare_chembl_benchmark.py `
  --output build\chembl37-diverse-1000 `
  --count 1000 --candidate-pages 30 --page-size 100
```

RDKit is only needed for this development dataset-preparation step; it is not a
PharmerPortable runtime dependency. Keep the generated SDF outside Git. The
initial set contains one generated conformer per molecule, so it measures
single-conformer screening and must not be presented as a multi-conformer
benchmark. ChEMBL is licensed CC BY-SA 3.0; preserve attribution and license
terms for any redistribution of the derived set. The official [ChEMBL data
services documentation](https://chembl.gitbook.io/chembl-interface-documentation/web-services/chembl-data-web-services)
describes the paginated API, and the [ChEMBL site](https://www.ebi.ac.uk/chembl/)
states its current license.

## Dataset and interpretation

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

The 250,000-compound-under-one-minute goal is a target, not a result. Compare
hit identities and RMSD ranking across thread counts; hit count alone is not
enough to establish equivalent behavior.
