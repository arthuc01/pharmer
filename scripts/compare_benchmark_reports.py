"""Compare benchmark hit identities and RMSDs across platform reports."""

import argparse
import json
from pathlib import Path


def _baseline_by_query(report: dict, threads: int) -> dict[str, dict]:
    baselines = {}
    for run in report.get("searches", []):
        if run.get("threads") == threads and run.get("repeat") == 1:
            query_hash = run.get("query_sha256")
            if not query_hash or query_hash in baselines:
                raise ValueError(
                    f"Report must contain one unique {threads}-thread baseline per query")
            baselines[query_hash] = run
    if not baselines:
        raise ValueError(f"Report contains no {threads}-thread baseline searches")
    return baselines


def _hits_by_molecule(run: dict) -> dict[int, list[float]]:
    hits = {}
    for hit in run.get("hits", []):
        molecule_id = int(hit["molecule_id"])
        hits.setdefault(molecule_id, []).append(float(hit["rmsd"]))
    for values in hits.values():
        values.sort()
    return hits


def _thread_checks_by_query(report: dict) -> dict[str, dict]:
    path_to_hash = {
        run.get("query"): run.get("query_sha256")
        for run in report.get("searches", []) if run.get("query")
    }
    checks = {}
    for query_path, result in report.get("thread_consistency", {}).items():
        query_hash = path_to_hash.get(query_path)
        if query_hash:
            checks[query_hash] = result
    return checks


def compare_reports(windows: dict, linux: dict, tolerance: float = 1e-5,
                    threads: int = 1) -> dict:
    """Compare molecular hit sets and per-molecule conformer RMSDs."""
    if threads < 1:
        raise ValueError("Thread count must be positive")
    windows_runs = _baseline_by_query(windows, threads)
    linux_runs = _baseline_by_query(linux, threads)
    windows_thread_checks = _thread_checks_by_query(windows)
    linux_thread_checks = _thread_checks_by_query(linux)
    windows_queries, linux_queries = set(windows_runs), set(linux_runs)
    query_results = {}
    for query_hash in sorted(windows_queries | linux_queries):
        if query_hash not in windows_runs or query_hash not in linux_runs:
            query_results[query_hash] = {"query_present_on_both": False}
            continue
        win_run, lin_run = windows_runs[query_hash], linux_runs[query_hash]
        win_hits, lin_hits = _hits_by_molecule(win_run), _hits_by_molecule(lin_run)
        win_ids, lin_ids = set(win_hits), set(lin_hits)
        shared_ids = win_ids & lin_ids
        same_conformer_counts = all(
            len(win_hits[molecule_id]) == len(lin_hits[molecule_id])
            for molecule_id in shared_ids)
        deltas = [
            abs(win_rmsd - lin_rmsd)
            for molecule_id in shared_ids
            if len(win_hits[molecule_id]) == len(lin_hits[molecule_id])
            for win_rmsd, lin_rmsd in zip(win_hits[molecule_id], lin_hits[molecule_id])
        ]
        order_windows = [int(hit["molecule_id"]) for hit in win_run.get("hits", [])]
        order_linux = [int(hit["molecule_id"]) for hit in lin_run.get("hits", [])]
        thread_consistency = {}
        for platform, checks in (("windows", windows_thread_checks),
                                 ("linux", linux_thread_checks)):
            check = checks.get(query_hash)
            thread_consistency[platform] = bool(
                check
                and check.get("same_ranked_hit_identities_across_repeats_and_threads")
                and check.get("rmsds_within_1e-5_across_repeats_and_threads"))
        query_results[query_hash] = {
            "query_present_on_both": True,
            "feature_count": win_run.get("feature_count"),
            "windows_hit_molecules": len(win_ids),
            "linux_hit_molecules": len(lin_ids),
            "same_hit_molecules": win_ids == lin_ids,
            "same_conformer_hit_counts": same_conformer_counts and win_ids == lin_ids,
            "rmsds_within_tolerance": (
                same_conformer_counts and win_ids == lin_ids
                and len(deltas) == sum(map(len, win_hits.values()))
                and all(delta <= tolerance for delta in deltas)),
            "maximum_rmsd_delta": max(deltas, default=0.0),
            "same_rank_order": order_windows == order_linux,
            "windows_thread_consistency": thread_consistency["windows"],
            "linux_thread_consistency": thread_consistency["linux"],
            "windows_only_molecule_ids": sorted(win_ids - lin_ids)[:50],
            "linux_only_molecule_ids": sorted(lin_ids - win_ids)[:50],
        }

    same_input = (windows.get("dataset", {}).get("input_sha256")
                  == linux.get("dataset", {}).get("input_sha256")
                  and windows.get("dataset", {}).get("input_sha256") is not None)
    passed = (
        same_input and windows_queries == linux_queries and bool(query_results)
        and all(result.get("query_present_on_both")
                and result.get("same_hit_molecules")
                and result.get("same_conformer_hit_counts")
                and result.get("rmsds_within_tolerance")
                and result.get("windows_thread_consistency")
                and result.get("linux_thread_consistency")
                for result in query_results.values()))
    return {
        "passed": passed,
        "threads": threads,
        "input_sha256_matches": same_input,
        "rmsd_tolerance": tolerance,
        "windows_executable_sha256": windows.get("environment", {}).get("executable_sha256"),
        "linux_executable_sha256": linux.get("environment", {}).get("executable_sha256"),
        "queries": query_results,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--windows-report", type=Path, required=True)
    parser.add_argument("--linux-report", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--rmsd-tolerance", type=float, default=1e-5)
    parser.add_argument("--threads", type=int, default=1,
                        help="Thread count whose first repeat is compared (default: 1)")
    args = parser.parse_args()
    if args.rmsd_tolerance < 0 or args.threads < 1:
        raise SystemExit("RMSD tolerance must not be negative and threads must be positive")
    windows = json.loads(args.windows_report.read_text(encoding="utf-8"))
    linux = json.loads(args.linux_report.read_text(encoding="utf-8"))
    result = compare_reports(windows, linux, args.rmsd_tolerance, args.threads)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(result, indent=2))
    if not result["passed"]:
        raise SystemExit("Cross-platform hit identities or RMSDs differ; investigate the report")


if __name__ == "__main__":
    main()
