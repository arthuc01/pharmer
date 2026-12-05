"""Prepare a reproducible, diverse ChEMBL 37 3D benchmark SDF.

This is a development helper. It requires RDKit, but RDKit is not a Pharmer
runtime or package dependency. The downloaded and generated data belong outside
Git; the adjacent manifest records the exact subset and preparation settings.
"""

import argparse
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor, as_completed
from datetime import datetime, timezone
import hashlib
from io import StringIO
import json
from pathlib import Path
import random
import time
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen


API = "https://www.ebi.ac.uk/chembl/api/data"
LICENSE = "CC BY-SA 3.0"
API_REQUEST_TIMEOUT = 90
API_DOWNLOAD_WORKERS = 4


def _embed_record(
    task: tuple[int, str, str, str, int, int],
) -> tuple[int, str, str, int, str]:
    """Embed one ligand and return its SDF records and conformer count."""
    index, chembl_id, smiles, release, seed, conformers_per_molecule = task
    try:
        from rdkit import Chem
        from rdkit.Chem import AllChem

        molecule = Chem.MolFromSmiles(smiles)
        if molecule is None:
            return index, chembl_id, "", "SMILES parsing failed"
        molecule = Chem.AddHs(molecule)
        params = AllChem.ETKDGv3()
        params.randomSeed = seed + index
        params.numThreads = 1
        if conformers_per_molecule == 1:
            if AllChem.EmbedMolecule(molecule, params) != 0:
                return index, chembl_id, "", 0, "ETKDGv3 embedding failed"
            conformer_ids = [0]
        else:
            conformer_ids = list(AllChem.EmbedMultipleConfs(
                molecule, numConfs=conformers_per_molecule, params=params))
            if not conformer_ids:
                return index, chembl_id, "", 0, "ETKDGv3 embedding failed"

        has_mmff = AllChem.MMFFHasAllMoleculeParams(molecule)
        molecule.SetProp("_Name", chembl_id)
        molecule.SetProp("CHEMBL_ID", chembl_id)
        molecule.SetProp("CANONICAL_SMILES", smiles)
        molecule.SetProp("SOURCE_RELEASE", release)

        buffer = StringIO()
        writer = Chem.SDWriter(buffer)
        writer.SetKekulize(False)
        for conformer_index, conformer_id in enumerate(conformer_ids):
            if has_mmff:
                AllChem.MMFFOptimizeMolecule(
                    molecule, maxIters=200, confId=conformer_id)
            if conformers_per_molecule > 1:
                molecule.SetProp("PHARMER_CONFORMER_INDEX", str(conformer_index))
            writer.write(molecule, confId=conformer_id)
        writer.flush()
        writer.close()
        return index, chembl_id, buffer.getvalue(), len(conformer_ids), ""
    except Exception as error:
        return index, chembl_id, "", 0, f"{type(error).__name__}: {error}"


def get_json(url: str) -> dict:
    last_error = None
    for attempt in range(4):
        try:
            request = Request(url, headers={"Accept": "application/json"})
            with urlopen(request, timeout=API_REQUEST_TIMEOUT) as response:
                return json.load(response)
        except (HTTPError, URLError, TimeoutError) as error:
            last_error = error
            if attempt < 3:
                time.sleep(2 ** attempt)
    raise RuntimeError(f"ChEMBL API request failed after retries: {url}: {last_error}")


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def select_catalog_random(records: list, count: int, seed: int) -> list:
    """Select a reproducible subset from the catalog-wide candidate pool."""
    return random.Random(seed).sample(records, count)


def load_pages(cache_dir: Path, offsets: list[int], query: dict) -> tuple[list[int], list[dict]]:
    """Fetch sampled API pages and return cached offsets, not parsed page data."""
    available_offsets = set()
    unavailable = []
    pending = []
    for offset in offsets:
        page_path = cache_dir / f"page_{offset}.json"
        failure_path = cache_dir / f"page_{offset}.failed.json"
        if page_path.is_file():
            available_offsets.add(offset)
            continue
        if failure_path.is_file():
            failure = json.loads(failure_path.read_text(encoding="utf-8"))
            unavailable.append(failure)
            continue
        pending.append(offset)

    def fetch(offset: int) -> tuple[int, dict | None, str | None]:
        page_query = dict(query, offset=offset)
        try:
            return offset, get_json(f"{API}/molecule.json?{urlencode(page_query)}"), None
        except RuntimeError as error:
            return offset, None, str(error)

    completed = len(available_offsets) + len(unavailable)
    with ThreadPoolExecutor(max_workers=API_DOWNLOAD_WORKERS) as executor:
        futures = [executor.submit(fetch, offset) for offset in pending]
        for future in as_completed(futures):
            offset, page, error = future.result()
            completed += 1
            if error is not None:
                failure = {"offset": offset, "error": error}
                failure_path = cache_dir / f"page_{offset}.failed.json"
                failure_path.write_text(
                    json.dumps(failure, indent=2) + "\n", encoding="utf-8")
                unavailable.append(failure)
                print(f"Skipping unavailable ChEMBL page at offset {offset}; "
                      f"failure saved to {failure_path}", flush=True)
                continue
            page_path = cache_dir / f"page_{offset}.json"
            page_path.write_text(json.dumps(page), encoding="utf-8")
            available_offsets.add(offset)
            print(f"Fetched {completed}/{len(offsets)} ChEMBL pages (offset {offset})",
                  flush=True)
    return sorted(available_offsets), unavailable


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True,
                        help="New directory for SDF and manifest; existing paths are refused")
    parser.add_argument("--count", type=int, default=1000,
                        help="Number of unique molecules to prepare (default: 1000)")
    parser.add_argument("--candidate-pages", type=int, default=30,
                        help="Number of evenly spaced API pages sampled (default: 30)")
    parser.add_argument("--page-size", type=int, default=100,
                        help="API page size, at most 1000 (default: 100)")
    parser.add_argument("--seed", type=int, default=1729,
                        help="Selection and ETKDG seed (default: 1729)")
    parser.add_argument("--selection-strategy", choices=("maxmin", "catalog-random"),
                        default="maxmin",
                        help="Molecule selection method (default: maxmin)")
    parser.add_argument("--threads", type=int, default=1,
                        help="Parallel conformer workers (default: 1)")
    parser.add_argument("--conformers-per-molecule", type=int, default=1,
                        help="ETKDGv3 conformers per selected molecule (default: 1)")
    parser.add_argument("--expected-release", default="ChEMBL_37",
                        help="Fail if the live API release differs (default: ChEMBL_37)")
    args = parser.parse_args()
    output = args.output.resolve()
    if output.exists():
        raise SystemExit(f"Refusing to overwrite existing output directory: {output}")
    if (args.count < 1 or args.candidate_pages < 1 or args.threads < 1
            or args.conformers_per_molecule < 1
            or not 1 <= args.page_size <= 1000):
        raise SystemExit(
            "count, candidate-pages, threads, and conformers-per-molecule must be positive; "
            "page-size must be 1..1000")

    try:
        from rdkit import Chem, rdBase
        from rdkit.Chem import AllChem, Descriptors, rdFingerprintGenerator
        from rdkit.SimDivFilters.rdSimDivPickers import MaxMinPicker
    except ImportError as error:
        raise SystemExit("This development helper requires an existing RDKit installation") from error

    cache_dir = output.with_name(output.name + ".cache")
    cache_meta_path = cache_dir / "metadata.json"
    cached_metadata = None
    if cache_meta_path.is_file():
        cached_metadata = json.loads(cache_meta_path.read_text(encoding="utf-8"))

    status_error = None
    try:
        status = get_json(f"{API}/status.json")
    except RuntimeError as error:
        # A prior successful run pins the cache to a release and query. Permit
        # resuming those cached pages during a status-only outage, but record it.
        if (cached_metadata is None
                or cached_metadata.get("release") != args.expected_release):
            raise
        status_error = str(error)
        status = {"chembl_db_version": cached_metadata["release"],
                  "chembl_release_date": None}
    release = status.get("chembl_db_version")
    if release != args.expected_release:
        raise SystemExit(
            f"Expected {args.expected_release}, but the live ChEMBL API reports {release!r}; "
            "choose a version-specific ChEMBL 37 source before changing the pin")

    query = {
        "format": "json",
        "limit": args.page_size,
        "molecule_structures__canonical_smiles__isnull": "false",
    }
    cache_dir.mkdir(parents=True, exist_ok=True)
    query_hash = hashlib.sha256(
        json.dumps({"release": release, "query": query}, sort_keys=True).encode("utf-8")
    ).hexdigest()
    if cached_metadata and cached_metadata.get("query_sha256") != query_hash:
        raise SystemExit(f"Refusing to reuse ChEMBL page cache for a different query: {cache_dir}")
    first_page_path = cache_dir / "page_0.json"
    if first_page_path.is_file():
        first_page = json.loads(first_page_path.read_text(encoding="utf-8"))
    else:
        first_url = f"{API}/molecule.json?{urlencode(query)}"
        first_page = get_json(first_url)
        first_page_path.write_text(json.dumps(first_page), encoding="utf-8")
    total_count = int(first_page["page_meta"]["total_count"])
    max_offset = max(0, total_count - args.page_size)
    offsets = sorted({
        round(i * max_offset / max(1, args.candidate_pages - 1))
        for i in range(args.candidate_pages)
    })
    expected_metadata = {
        "query_sha256": query_hash,
        "release": release,
        "total_count": total_count,
        "offsets": offsets,
        "candidate_pages": args.candidate_pages,
        "page_size": args.page_size,
    }
    if cached_metadata and cached_metadata != expected_metadata:
        cache_identity = ("query_sha256", "release", "total_count", "page_size")
        is_expansion = (
            all(cached_metadata.get(key) == expected_metadata.get(key)
                for key in cache_identity)
            and args.candidate_pages > cached_metadata.get("candidate_pages", 0)
        )
        if not is_expansion:
            raise SystemExit(f"ChEMBL page cache metadata do not match this run: {cache_dir}")
        print(f"Expanding cached page grid from {cached_metadata['candidate_pages']} "
              f"to {args.candidate_pages} pages", flush=True)
        cache_meta_path.write_text(json.dumps(expected_metadata, indent=2), encoding="utf-8")
    elif not cached_metadata:
        cache_meta_path.write_text(json.dumps(expected_metadata, indent=2), encoding="utf-8")
    available_offsets, unavailable_pages = load_pages(cache_dir, offsets, query)

    molecules_by_id = {}
    for offset in available_offsets:
        page_path = cache_dir / f"page_{offset}.json"
        page = json.loads(page_path.read_text(encoding="utf-8"))
        for record in page.get("molecules", []):
            structure = record.get("molecule_structures") or {}
            chembl_id = record.get("molecule_chembl_id")
            smiles = structure.get("canonical_smiles")
            if chembl_id and smiles:
                molecules_by_id[chembl_id] = smiles

    records = []
    for chembl_id, smiles in sorted(molecules_by_id.items()):
        mol = Chem.MolFromSmiles(smiles)
        if (mol is not None and mol.GetNumHeavyAtoms() >= 8
                and 150 <= Descriptors.MolWt(mol) <= 700):
            records.append((chembl_id, smiles))
    if len(records) < args.count:
        raise SystemExit(
            f"Only {len(records)} usable candidate structures; need {args.count}. "
            "Increase --candidate-pages and rerun to a new output directory.")

    selection_path = cache_dir / "selected_molecules.json"
    selection_parameters = {
        "release": release,
        "query_sha256": query_hash,
        "candidate_pages": args.candidate_pages,
        "available_offsets": available_offsets,
        "page_size": args.page_size,
        "count": args.count,
        "seed": args.seed,
        "selection_strategy": args.selection_strategy,
        "fingerprint": ({"type": "Morgan", "radius": 2, "bits": 2048}
                        if args.selection_strategy == "maxmin" else None),
    }
    record_by_id = {record[0]: record for record in records}
    if selection_path.is_file():
        selection = json.loads(selection_path.read_text(encoding="utf-8"))
        cached_parameters = selection.get("parameters")
        legacy_parameters = {key: value for key, value in selection_parameters.items()
                             if key not in ("available_offsets", "selection_strategy")}
        if cached_parameters != selection_parameters:
            if cached_parameters == legacy_parameters and available_offsets == offsets:
                selection["parameters"] = selection_parameters
                selection_path.write_text(
                    json.dumps(selection, indent=2) + "\n", encoding="utf-8")
            else:
                raise SystemExit(f"Cached selection parameters do not match: {selection_path}")
        selected_ids = selection.get("selected_molecule_ids")
        if (not isinstance(selected_ids, list) or len(selected_ids) != args.count
                or any(chembl_id not in record_by_id for chembl_id in selected_ids)):
            raise SystemExit(f"Cached selection is incomplete or inconsistent: {selection_path}")
        selected = [record_by_id[chembl_id] for chembl_id in selected_ids]
        print(f"Reused cached {args.selection_strategy} selection of {len(selected)} molecules",
              flush=True)
    else:
        if args.selection_strategy == "maxmin":
            generator = rdFingerprintGenerator.GetMorganGenerator(radius=2, fpSize=2048)
            fingerprints = [
                generator.GetFingerprint(Chem.MolFromSmiles(record[1]))
                for record in records
            ]
            picks = MaxMinPicker().LazyBitVectorPick(
                fingerprints, len(fingerprints), args.count, seed=args.seed)
            selected = [records[int(index)] for index in picks]
        else:
            selected = select_catalog_random(records, args.count, args.seed)
        selection = {
            "parameters": selection_parameters,
            "selected_molecule_ids": [record[0] for record in selected],
        }
        selection_path.write_text(json.dumps(selection, indent=2) + "\n", encoding="utf-8")
        print(f"Cached {args.selection_strategy} selection of {len(selected)} molecules",
              flush=True)

    output.mkdir(parents=True)
    staging_sdf_path = output / ".selected_molecules.sdf"
    embedding_failures = []
    processing_failures = []
    conformer_shortfalls = []
    generated_conformer_count = 0
    selected_ids = []
    tasks = ((index, chembl_id, smiles, release, args.seed,
              args.conformers_per_molecule)
             for index, (chembl_id, smiles) in enumerate(selected))
    with staging_sdf_path.open("w", encoding="utf-8", newline="") as sdf_stream:
        if args.threads == 1:
            results = map(_embed_record, tasks)
            for completed, result in enumerate(results, 1):
                index, chembl_id, sdf_record, conformer_count, error = result
                if error:
                    if error == "ETKDGv3 embedding failed":
                        embedding_failures.append(chembl_id)
                    processing_failures.append({"molecule_id": chembl_id, "error": error})
                else:
                    sdf_stream.write(sdf_record)
                    selected_ids.append(chembl_id)
                    generated_conformer_count += conformer_count
                    if conformer_count != args.conformers_per_molecule:
                        conformer_shortfalls.append({
                            "molecule_id": chembl_id,
                            "requested": args.conformers_per_molecule,
                            "generated": conformer_count,
                        })
                if completed % 1000 == 0:
                    print(f"Prepared {completed}/{args.count} molecules", flush=True)
        else:
            with ProcessPoolExecutor(max_workers=args.threads) as executor:
                results = executor.map(_embed_record, tasks, chunksize=10)
                for completed, result in enumerate(results, 1):
                    index, chembl_id, sdf_record, conformer_count, error = result
                    if error:
                        if error == "ETKDGv3 embedding failed":
                            embedding_failures.append(chembl_id)
                        processing_failures.append({"molecule_id": chembl_id, "error": error})
                    else:
                        sdf_stream.write(sdf_record)
                        selected_ids.append(chembl_id)
                        generated_conformer_count += conformer_count
                        if conformer_count != args.conformers_per_molecule:
                            conformer_shortfalls.append({
                                "molecule_id": chembl_id,
                                "requested": args.conformers_per_molecule,
                                "generated": conformer_count,
                            })
                    if completed % 1000 == 0:
                        print(f"Prepared {completed}/{args.count} molecules", flush=True)
    if not selected_ids:
        staging_sdf_path.unlink(missing_ok=True)
        output.rmdir()
        raise SystemExit("No selected molecules could be embedded")

    conformer_suffix = (f"_{args.conformers_per_molecule}confs"
                        if args.conformers_per_molecule > 1 else "")
    sdf_path = output / (
        f"{release.lower()}_diverse_{len(selected_ids)}{conformer_suffix}.sdf")
    staging_sdf_path.replace(sdf_path)

    manifest = {
        "source": "ChEMBL web services molecule endpoint",
        "source_url": f"{API}/molecule.json",
        "status_url": f"{API}/status.json",
        "release": release,
        "release_date": status.get("chembl_release_date"),
        "live_release_check": {
            "verified": status_error is None,
            "error": status_error,
        },
        "license": LICENSE,
        "license_url": "https://creativecommons.org/licenses/by-sa/3.0/",
        "retrieved_utc": datetime.now(timezone.utc).isoformat(),
        "catalog_count_matching_api_filter": total_count,
        "sampling": {
            "candidate_pages": len(available_offsets),
            "requested_candidate_pages": len(offsets), "page_size": args.page_size,
            "offsets": available_offsets, "unavailable_pages": unavailable_pages,
            "order_by": "API default order for pinned release",
            "api_filters": {
                "canonical_smiles_isnull": False,
                "RDKit_molecular_weight_range": [150, 700],
                "minimum_heavy_atoms": 8,
            },
            "selection": (
                "RDKit MaxMinPicker LazyBitVectorPick with Morgan radius 2, 2048 bits"
                if args.selection_strategy == "maxmin"
                else "Python random.Random.sample over structures from evenly spaced ChEMBL pages"
            ),
            "selection_seed": args.seed,
        },
        "3d_preparation": {
            "rdkit_version": rdBase.rdkitVersion,
            "method": (
                "ETKDGv3, followed by MMFF optimization of each generated conformer "
                "when parameters are available"),
            "requested_conformers_per_molecule": args.conformers_per_molecule,
            "seed_rule": "base seed plus zero-based selected molecule index",
            "worker_count": args.threads,
            "embedding_failures": embedding_failures,
            "processing_failures": processing_failures,
            "generated_molecule_count": len(selected_ids),
            "generated_conformer_count": generated_conformer_count,
            "conformer_shortfalls": conformer_shortfalls,
        },
        "selected_molecule_ids": selected_ids,
        "sdf": {"filename": sdf_path.name, "sha256": sha256(sdf_path),
                "size_bytes": sdf_path.stat().st_size},
        "notice": "ChEMBL attribution and CC BY-SA 3.0 terms apply to this derived structure set.",
    }
    (output / "manifest.json").write_text(
        json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({
        "release": release,
        "candidates": len(records),
        "generated": len(selected_ids),
        "generated_conformers": generated_conformer_count,
        "embedding_failures": embedding_failures,
        "processing_failures": processing_failures,
        "sdf": str(sdf_path),
        "sha256": manifest["sdf"]["sha256"],
        "cache": str(cache_dir),
        "unavailable_pages": unavailable_pages,
    }, indent=2))


if __name__ == "__main__":
    main()
