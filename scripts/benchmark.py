"""Measure database build and search behavior on a supplied licensed SDF set."""

import argparse
import csv
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import platform
import re
import subprocess
import sys
import threading
import time
from typing import Optional


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from pharmer import Pharmer  # noqa: E402


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def peak_working_set(pid: int) -> Optional[int]:
    """Read a process peak working set from Windows or Linux OS facilities."""
    if os.name == "nt":
        import ctypes
        from ctypes import wintypes

        class ProcessMemoryCounters(ctypes.Structure):
            _fields_ = [("cb", wintypes.DWORD), ("PageFaultCount", wintypes.DWORD)] + [
                (name, ctypes.c_size_t) for name in (
                    "PeakWorkingSetSize", "WorkingSetSize", "QuotaPeakPagedPoolUsage",
                    "QuotaPagedPoolUsage", "QuotaPeakNonPagedPoolUsage",
                    "QuotaNonPagedPoolUsage", "PagefileUsage", "PeakPagefileUsage",
                    "PrivateUsage")]

        kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
        psapi = ctypes.WinDLL("psapi", use_last_error=True)
        kernel32.OpenProcess.restype = wintypes.HANDLE
        kernel32.OpenProcess.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
        psapi.GetProcessMemoryInfo.argtypes = [
            wintypes.HANDLE, ctypes.POINTER(ProcessMemoryCounters), wintypes.DWORD]
        handle = kernel32.OpenProcess(0x410, False, pid)  # QUERY_INFORMATION | VM_READ
        if not handle:
            return None
        try:
            counters = ProcessMemoryCounters()
            counters.cb = ctypes.sizeof(counters)
            if psapi.GetProcessMemoryInfo(handle, ctypes.byref(counters), counters.cb):
                return int(counters.PeakWorkingSetSize)
            return None
        finally:
            kernel32.CloseHandle(handle)

    status = Path(f"/proc/{pid}/status")
    try:
        for line in status.read_text(encoding="ascii").splitlines():
            if line.startswith("VmHWM:"):
                return int(line.split()[1]) * 1024
    except (OSError, ValueError, IndexError):
        pass
    return None


def total_memory_bytes() -> Optional[int]:
    """Return installed physical memory without adding a Python dependency."""
    if os.name == "nt":
        import ctypes

        class MemoryStatus(ctypes.Structure):
            _fields_ = [("dwLength", ctypes.c_ulong), ("dwMemoryLoad", ctypes.c_ulong),
                        ("ullTotalPhys", ctypes.c_ulonglong),
                        ("ullAvailPhys", ctypes.c_ulonglong),
                        ("ullTotalPageFile", ctypes.c_ulonglong),
                        ("ullAvailPageFile", ctypes.c_ulonglong),
                        ("ullTotalVirtual", ctypes.c_ulonglong),
                        ("ullAvailVirtual", ctypes.c_ulonglong),
                        ("ullAvailExtendedVirtual", ctypes.c_ulonglong)]

        status = MemoryStatus()
        status.dwLength = ctypes.sizeof(status)
        if ctypes.WinDLL("kernel32", use_last_error=True).GlobalMemoryStatusEx(
                ctypes.byref(status)):
            return int(status.ullTotalPhys)
        return None

    try:
        return int(os.sysconf("SC_PAGE_SIZE") * os.sysconf("SC_PHYS_PAGES"))
    except (OSError, ValueError, AttributeError):
        return None


def source_revision() -> Optional[str]:
    """Return the checked-out Git revision when Git metadata is available."""
    try:
        result = subprocess.run(
            ["git", "-C", str(ROOT), "rev-parse", "HEAD"], check=True,
            capture_output=True, text=True, encoding="utf-8", timeout=2)
    except (OSError, subprocess.SubprocessError):
        return None
    return result.stdout.strip() or None


def environment_info(engine: Pharmer) -> dict:
    executable = Path(engine.executable).resolve()
    return {
        "os": platform.platform(),
        "architecture": platform.machine(),
        "processor": platform.processor() or None,
        "logical_cpus": os.cpu_count(),
        "total_memory_bytes": total_memory_bytes(),
        "python": platform.python_version(),
        "benchmark_source_revision": source_revision(),
        "executable": str(executable),
        "executable_sha256": sha256(executable),
        "wrapper_version": "0.1.0-dev",
    }


def run_measured(engine: Pharmer, args: list[str], timeout: float | None) -> dict:
    command = [engine.executable, *args]
    started = time.perf_counter()
    child_environment = engine._environment()
    child_environment["PHARMER_TIMING"] = "1"
    process = subprocess.Popen(
        command, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
        env=child_environment, cwd=engine._bundle_root)
    captured = {}

    def collect_output() -> None:
        try:
            # communicate() drains both streams while the process runs. A
            # reader thread is needed because Windows selectors cannot watch
            # anonymous pipes; waiting first can deadlock on large result sets.
            captured["streams"] = process.communicate()
        except BaseException as error:
            captured["error"] = error

    reader = threading.Thread(target=collect_output, daemon=True)
    reader.start()
    peak = None
    try:
        while process.poll() is None:
            value = peak_working_set(process.pid)
            if value is not None:
                peak = max(peak or 0, value)
            if timeout is not None and time.perf_counter() - started > timeout:
                raise TimeoutError(
                    f"Pharmer exceeded benchmark timeout of {timeout}s")
            time.sleep(0.05)
        reader.join()
    except BaseException:
        if process.poll() is None:
            process.kill()
        process.wait()
        reader.join()
        raise
    if "error" in captured:
        raise captured["error"]
    stdout_bytes, stderr_bytes = captured["streams"]
    stdout = stdout_bytes.decode("utf-8", errors="replace")
    stderr = stderr_bytes.decode("utf-8", errors="replace")
    wall = time.perf_counter() - started
    if process.returncode:
        raise RuntimeError(
            f"Pharmer exited {process.returncode}: {stderr.strip() or stdout.strip()}")
    value = peak_working_set(process.pid)
    if value is not None:
        peak = max(peak or 0, value)
    match = re.search(r"^Time:\s*([0-9.]+)", stdout, re.MULTILINE)
    stage_timings = {}
    for line in stderr.splitlines():
        timing = re.fullmatch(r"PHARMER_TIMING ([a-z_]+)=([0-9]+(?:\.[0-9]+)?)", line)
        if timing:
            stage_timings[timing.group(1)] = float(timing.group(2))
    return {"wall_seconds": wall,
            "cli_seconds": float(match.group(1)) if match else None,
            "stage_timings": stage_timings,
            "peak_working_set_bytes": peak,
            "stdout": stdout,
            "stderr": stderr}


def result_rows(output: str) -> list[dict]:
    hits = []
    for row in csv.reader(output.splitlines()):
        if len(row) < 7:
            continue
        try:
            hits.append({"rank": int(row[0]), "rmsd": float(row[1]),
                         "molecule_id": int(row[5]), "conformer_location": int(row[6])})
        except ValueError:
            continue
    return hits


def database_size(path: Path) -> int:
    return sum(item.stat().st_size for item in path.rglob("*") if item.is_file())


def save_report(path: Path, report: dict) -> None:
    """Atomically persist the latest benchmark progress and measurements."""
    temporary = path.with_suffix(path.suffix + ".tmp")
    temporary.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    temporary.replace(path)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, required=True, help="Licensed multi-record SDF")
    parser.add_argument("--query", type=Path, action="append", required=True,
                        help="Generated Pharmer JSON query; repeat for selectivity/feature count")
    parser.add_argument("--output", type=Path, required=True,
                        help="New output directory; existing directories are refused")
    parser.add_argument("--dataset-source", required=True,
                        help="Dataset name, release/version, and source URL")
    parser.add_argument("--dataset-license", required=True,
                        help="Dataset licence identifier or URL")
    parser.add_argument("--threads", type=int, nargs="+", default=[1],
                        help="Thread counts to benchmark")
    parser.add_argument("--repeats", type=int, default=3)
    parser.add_argument("--timeout", type=float, default=None,
                        help="Per-command timeout in seconds")
    parser.add_argument("--existing-database", type=Path,
                        help="Reuse an existing Pharmer database instead of creating one")
    parser.add_argument("--existing-molecules", type=int,
                        help="Molecule count for --existing-database")
    parser.add_argument("--existing-conformations", type=int,
                        help="Conformation count for --existing-database")
    parser.add_argument("--export-results", action="store_true",
                        help="Measure an additional native SDF result-export search")
    args = parser.parse_args()

    source = args.input.resolve()
    queries = [query.resolve() for query in args.query]
    output = args.output.resolve()
    if not source.is_file() or any(not query.is_file() for query in queries):
        raise SystemExit("Input SDF and all query files must exist")
    if output.exists():
        raise SystemExit(f"Refusing to overwrite existing output directory: {output}")
    if (args.repeats < 1 or any(thread < 1 for thread in args.threads)
            or (args.timeout is not None and args.timeout <= 0)):
        raise SystemExit("repeats, thread counts and any timeout must be positive")
    if args.existing_database is not None:
        if args.existing_molecules is None or args.existing_conformations is None:
            raise SystemExit("--existing-database requires molecule and conformation counts")
        if args.existing_molecules < 1 or args.existing_conformations < 1:
            raise SystemExit("existing molecule and conformation counts must be positive")
        if not args.existing_database.is_dir():
            raise SystemExit(f"Existing database directory does not exist: {args.existing_database}")
    elif args.existing_molecules is not None or args.existing_conformations is not None:
        raise SystemExit("existing molecule and conformation counts require --existing-database")
    output.mkdir(parents=True)

    engine = Pharmer()
    databases = {}
    builds = []
    searches = []
    report_path = output / "benchmark.json"
    report = {
        "timestamp_utc": datetime.now(timezone.utc).isoformat(),
        "dataset": {"source": args.dataset_source, "license": args.dataset_license,
                    "input_file": str(source), "input_sha256": sha256(source)},
        "environment": environment_info(engine),
        "settings": {"threads": args.threads, "repeats": args.repeats},
        "status": "running",
        "progress": {"phase": "database_reuse" if args.existing_database else "database_build",
                     "completed_databases": 0,
                     "completed_searches": 0},
        "databases": builds,
        "searches": searches,
        "thread_consistency": {},
        "notes": ["CLI-reported search time includes query initialization; the original CLI does not expose them separately.",
                  "Use real diverse, licensed SDF datasets for performance claims; generated fixture panels are smoke tests only."],
    }
    if args.existing_database is not None:
        report["notes"].append(
            "The existing database was reused; build timings are unavailable and counts were supplied on the command line.")
    save_report(report_path, report)
    for threads in sorted(set(args.threads)):
        if args.existing_database is not None:
            database = args.existing_database.resolve()
            databases[threads] = database
            builds.append({"threads": threads, "database_reused": True,
                           "build_wall_seconds": None,
                           "index_creation_seconds": None,
                           "peak_working_set_bytes": None,
                           "molecules": args.existing_molecules,
                           "conformations": args.existing_conformations,
                           "size_bytes": database_size(database),
                           "counts_source": "command_line"})
        else:
            database = output / f"database_threads_{threads}"
            build = run_measured(
                engine, ["dbcreate", "-dbdir", str(database), "-in", str(source),
                         "-nthreads", str(threads)], args.timeout)
            counts = re.search(r"(\d+)\s+conformations.*?(\d+)\s+molecules",
                               build["stdout"], re.DOTALL)
            if not counts:
                raise RuntimeError("Could not parse molecule and conformation counts from dbcreate output")
            build["threads"] = threads
            build["conformations"] = int(counts.group(1))
            build["molecules"] = int(counts.group(2))
            build["size_bytes"] = database_size(database)
            index_time = re.search(r"Index creation time:\s*([0-9.]+)s", build["stdout"])
            build["index_creation_seconds"] = float(index_time.group(1)) if index_time else None
            databases[threads] = database
            builds.append({"threads": threads, "database_reused": False,
                           "build_wall_seconds": build["wall_seconds"],
                           "index_creation_seconds": build["index_creation_seconds"],
                           "peak_working_set_bytes": build["peak_working_set_bytes"],
                           "molecules": build["molecules"],
                           "conformations": build["conformations"],
                           "size_bytes": build["size_bytes"]})
        report["progress"] = {"phase": "database_reuse" if args.existing_database else "database_build",
                              "completed_databases": len(builds),
                              "completed_searches": len(searches)}
        save_report(report_path, report)

    for query_path in queries:
        query_data = json.loads(query_path.read_text(encoding="utf-8"))
        feature_count = len(query_data.get("points", []))
        for threads in args.threads:
            for repeat in range(args.repeats):
                search = run_measured(
                    engine, ["dbsearch", "-dbdir", str(databases[threads]), "-in", str(query_path),
                             "-sort-rmsd", "-nthreads", str(threads)], args.timeout)
                hits = result_rows(search["stdout"])
                molecules = next(item["molecules"] for item in builds
                                 if item["threads"] == threads)
                matched_molecules = {hit["molecule_id"] for hit in hits}
                matched_conformers = {(hit["molecule_id"], hit["conformer_location"])
                                      for hit in hits}
                searches.append({"query": str(query_path), "feature_count": feature_count,
                                 "query_sha256": sha256(query_path),
                                 "threads": threads, "repeat": repeat + 1,
                                 "hit_count": len(hits),
                                 "matched_molecule_count": len(matched_molecules),
                                 "matched_conformer_count": len(matched_conformers),
                                 "selectivity_molecule_fraction":
                                     len(matched_molecules) / molecules if molecules else None,
                                 "hits": hits,
                                 "wall_seconds": search["wall_seconds"],
                                 "cli_seconds": search["cli_seconds"],
                                 "stage_timings": search["stage_timings"],
                                 "peak_working_set_bytes": search["peak_working_set_bytes"]})
                report["progress"] = {"phase": "search",
                                      "completed_databases": len(builds),
                                      "completed_searches": len(searches),
                                      "current_query": str(query_path),
                                      "current_threads": threads,
                                      "current_repeat": repeat + 1}
                save_report(report_path, report)
            if args.export_results:
                export_path = output / f"{query_path.stem}_threads_{threads}.sdf"
                exported = run_measured(
                    engine, ["dbsearch", "-dbdir", str(databases[threads]),
                             "-in", str(query_path), "-sort-rmsd", "-nthreads",
                             str(threads), "-out", str(export_path)], args.timeout)
                baseline = searches[-1]["wall_seconds"]
                searches[-1]["result_export"] = {
                    "wall_seconds": exported["wall_seconds"],
                    "stage_timings": exported["stage_timings"],
                    "estimated_export_overhead_seconds":
                        max(0.0, exported["wall_seconds"] - baseline),
                    "peak_working_set_bytes": exported["peak_working_set_bytes"],
                    "file_size_bytes": export_path.stat().st_size if export_path.exists() else 0,
                }
                save_report(report_path, report)

    thread_consistency = {}
    for query_path in queries:
        query_runs = [item for item in searches if item["query"] == str(query_path)]
        baseline_hits = query_runs[0]["hits"]
        baseline_identities = [(hit["molecule_id"], hit["conformer_location"])
                               for hit in baseline_hits]
        same_identities = all(
            [(hit["molecule_id"], hit["conformer_location"]) for hit in item["hits"]]
            == baseline_identities for item in query_runs)
        same_rmsd = all(
            len(item["hits"]) == len(baseline_hits) and all(
                abs(hit["rmsd"] - reference["rmsd"]) <= 1e-5
                for hit, reference in zip(item["hits"], baseline_hits))
            for item in query_runs)
        thread_consistency[str(query_path)] = {
            "same_ranked_hit_identities_across_repeats_and_threads": same_identities,
            "rmsds_within_1e-5_across_repeats_and_threads": same_rmsd}

    report["thread_consistency"] = thread_consistency
    report["status"] = "complete"
    report["progress"] = {"phase": "complete", "completed_databases": len(builds),
                          "completed_searches": len(searches)}
    save_report(report_path, report)
    print(json.dumps({"report": str(report_path),
                      "databases": report["databases"],
                      "searches": len(searches)}, indent=2))


if __name__ == "__main__":
    main()
