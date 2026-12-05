"""Check subprocess output handling in the benchmark harness."""

import json
import os
from pathlib import Path
import sys
import tempfile
from types import ModuleType
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from scripts import benchmark
from scripts.benchmark import environment_info, run_measured, save_report
from scripts.compare_benchmark_reports import compare_reports
from scripts import prepare_chembl_benchmark


class FakeEngine:
    executable = sys.executable
    _bundle_root = None

    @staticmethod
    def _environment():
        return os.environ.copy()


class BenchmarkHarnessTests(unittest.TestCase):
    @staticmethod
    def report(hits, input_hash="input", query_hash="query"):
        return {
            "dataset": {"input_sha256": input_hash},
            "environment": {"executable_sha256": "binary"},
            "searches": [{"query": "query", "query_sha256": query_hash, "threads": 1,
                           "repeat": 1, "feature_count": 3, "hits": hits}],
            "thread_consistency": {"query": {
                "same_ranked_hit_identities_across_repeats_and_threads": True,
                "rmsds_within_1e-5_across_repeats_and_threads": True,
            }},
        }

    def test_environment_report_captures_reproduction_details(self):
        info = environment_info(FakeEngine())
        self.assertTrue(info["os"])
        self.assertTrue(info["architecture"])
        self.assertGreater(info["logical_cpus"], 0)
        self.assertIn("total_memory_bytes", info)
        self.assertEqual(len(info["executable_sha256"]), 64)
        self.assertIn("benchmark_source_revision", info)

    def test_report_checkpoint_is_valid_json_and_replaces_atomically(self):
        with tempfile.TemporaryDirectory() as temporary:
            path = Path(temporary) / "benchmark.json"
            save_report(path, {"status": "running", "searches": []})
            first = path.read_text(encoding="utf-8")
            save_report(path, {"status": "complete", "searches": [1]})
            second = path.read_text(encoding="utf-8")

            self.assertEqual(json.loads(first)["status"], "running")
            self.assertEqual(json.loads(second), {
                "status": "complete", "searches": [1]})
            self.assertFalse(path.with_suffix(".json.tmp").exists())

    def test_existing_database_mode_records_searches_without_rebuilding(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            input_file = root / "library.sdf"
            query_file = root / "query.json"
            database = root / "database_threads_8"
            database.mkdir()
            (database / "lookup").write_text("database", encoding="utf-8")
            input_file.write_text("fixture", encoding="utf-8")
            query_file.write_text(json.dumps({"points": [{}, {}, {}]}),
                                  encoding="utf-8")
            output = root / "report"
            search_result = {
                "stdout": "Query query.json\n0,0.1,0,3,,42,7\nNumResults: 1\nTime: 0.1\n",
                "stderr": "", "wall_seconds": 0.2, "cli_seconds": 0.1,
                "stage_timings": {"search_execution_seconds": 0.01},
                "peak_working_set_bytes": 1234,
            }
            argv = ["benchmark.py", "--input", str(input_file),
                    "--query", str(query_file), "--output", str(output),
                    "--dataset-source", "test dataset", "--dataset-license", "test",
                    "--threads", "1", "8", "--repeats", "2",
                    "--existing-database", str(database),
                    "--existing-molecules", "10", "--existing-conformations", "10"]

            with patch.object(benchmark, "Pharmer", return_value=FakeEngine()), \
                    patch.object(benchmark, "run_measured", return_value=search_result) as run, \
                    patch.object(sys, "argv", argv):
                benchmark.main()

            report = json.loads((output / "benchmark.json").read_text(encoding="utf-8"))
            self.assertEqual(report["status"], "complete")
            self.assertTrue(report["databases"][0]["database_reused"])
            self.assertIsNone(report["databases"][0]["build_wall_seconds"])
            self.assertEqual(len(report["databases"]), 2)
            self.assertTrue(all(item["database_reused"] for item in report["databases"]))
            self.assertEqual([item["threads"] for item in report["databases"]], [1, 8])
            self.assertTrue(all(item["size_bytes"] == 8 for item in report["databases"]))
            self.assertEqual(len(report["searches"]), 4)
            self.assertTrue(report["thread_consistency"][str(query_file.resolve())][
                "same_ranked_hit_identities_across_repeats_and_threads"])
            self.assertEqual(run.call_count, 4)

    def test_cross_platform_comparison_matches_hit_sets_and_rmsds(self):
        windows = self.report([
            {"molecule_id": 0, "rmsd": 0.1},
            {"molecule_id": 0, "rmsd": 0.3},
            {"molecule_id": 4, "rmsd": 0.5},
        ])
        linux = self.report([
            {"molecule_id": 4, "rmsd": 0.500001},
            {"molecule_id": 0, "rmsd": 0.300001},
            {"molecule_id": 0, "rmsd": 0.100001},
        ])
        comparison = compare_reports(windows, linux)
        self.assertTrue(comparison["passed"], comparison)
        query = comparison["queries"]["query"]
        self.assertTrue(query["same_hit_molecules"])
        self.assertTrue(query["same_conformer_hit_counts"])
        self.assertTrue(query["rmsds_within_tolerance"])
        self.assertFalse(query["same_rank_order"])

    def test_cross_platform_comparison_can_select_multithreaded_runs(self):
        windows = self.report([{"molecule_id": 0, "rmsd": 0.1}])
        linux = self.report([{"molecule_id": 0, "rmsd": 0.100001}])
        windows["searches"][0]["threads"] = 8
        linux["searches"][0]["threads"] = 8
        comparison = compare_reports(windows, linux, threads=8)
        self.assertTrue(comparison["passed"], comparison)
        self.assertEqual(comparison["threads"], 8)

    def test_cross_platform_comparison_rejects_hit_or_rmsd_differences(self):
        windows = self.report([{"molecule_id": 0, "rmsd": 0.1}])
        missing_hit = self.report([{"molecule_id": 1, "rmsd": 0.1}])
        outside_tolerance = self.report([{"molecule_id": 0, "rmsd": 0.2}])
        inconsistent_threads = self.report([{"molecule_id": 0, "rmsd": 0.1}])
        inconsistent_threads["thread_consistency"]["query"][
            "same_ranked_hit_identities_across_repeats_and_threads"] = False
        self.assertFalse(compare_reports(windows, missing_hit)["passed"])
        self.assertFalse(compare_reports(windows, outside_tolerance)["passed"])
        self.assertFalse(compare_reports(windows, inconsistent_threads)["passed"])

    def test_catalog_random_selection_is_seeded(self):
        records = [(f"CHEMBL{index}", str(index), None) for index in range(100)]
        first = prepare_chembl_benchmark.select_catalog_random(records, 25, 1729)
        second = prepare_chembl_benchmark.select_catalog_random(records, 25, 1729)
        other_seed = prepare_chembl_benchmark.select_catalog_random(records, 25, 1730)
        self.assertEqual(first, second)
        self.assertNotEqual(first, other_seed)
        self.assertEqual(len(first), 25)
        self.assertEqual(len({record[0] for record in first}), 25)

    def test_chembl_preparer_emits_requested_conformers(self):
        class FakeMolecule:
            def __init__(self):
                self.properties = {}

            def SetProp(self, name, value):
                self.properties[name] = value

        class FakeWriter:
            def __init__(self, stream):
                self.stream = stream

            def SetKekulize(self, _value):
                pass

            def write(self, molecule, confId):
                conformer_index = molecule.properties.get(
                    "PHARMER_CONFORMER_INDEX", "single")
                self.stream.write(f"{conformer_index}:{confId}\n")

            def flush(self):
                pass

            def close(self):
                pass

        chem = ModuleType("rdkit.Chem")
        chem.MolFromSmiles = lambda _smiles: FakeMolecule()
        chem.AddHs = lambda value: value
        chem.SDWriter = FakeWriter

        all_chem = ModuleType("rdkit.Chem.AllChem")
        all_chem.ETKDGv3 = lambda: type("Params", (), {})()
        all_chem.EmbedMolecule = lambda _mol, params: 0
        all_chem.EmbedMultipleConfs = lambda _mol, numConfs, params: [10, 20][:numConfs]
        all_chem.MMFFHasAllMoleculeParams = lambda _mol: True
        optimized = []
        all_chem.MMFFOptimizeMolecule = lambda _mol, maxIters, confId: optimized.append(confId)

        rdkit = ModuleType("rdkit")
        rdkit.Chem = chem
        chem.AllChem = all_chem
        with patch.dict(sys.modules, {
                "rdkit": rdkit,
                "rdkit.Chem": chem,
                "rdkit.Chem.AllChem": all_chem,
        }):
            result = prepare_chembl_benchmark._embed_record(
                (0, "CHEMBL1", "CC", "ChEMBL_37", 1729, 2))
            self.assertEqual(optimized, [10, 20])
            optimized.clear()
            single_result = prepare_chembl_benchmark._embed_record(
                (1, "CHEMBL2", "CC", "ChEMBL_37", 1729, 1))

        self.assertEqual(result[:2], (0, "CHEMBL1"))
        self.assertEqual(result[3:], (2, ""))
        self.assertEqual(result[2], "0:10\n1:20\n")
        self.assertEqual(single_result[:2], (1, "CHEMBL2"))
        self.assertEqual(single_result[3:], (1, ""))
        self.assertEqual(single_result[2], "single:0\n")
        self.assertEqual(optimized, [0])

    def test_chembl_page_cache_records_and_reuses_failures(self):
        def fake_get_json(url):
            if "offset=2" in url:
                raise RuntimeError("mock outage")
            return {"url": url}

        with tempfile.TemporaryDirectory() as temporary:
            cache = Path(temporary)
            with patch.object(prepare_chembl_benchmark, "get_json", fake_get_json):
                available_offsets, failures = prepare_chembl_benchmark.load_pages(
                    cache, [1, 2, 3], {"limit": 1})
            self.assertEqual(available_offsets, [1, 3])
            self.assertTrue((cache / "page_1.json").is_file())
            self.assertTrue((cache / "page_3.json").is_file())
            self.assertEqual([failure["offset"] for failure in failures], [2])
            self.assertTrue((cache / "page_2.failed.json").is_file())

            def unexpected_request(_url):
                self.fail("cached page or failure marker triggered a new request")

            with patch.object(prepare_chembl_benchmark, "get_json", unexpected_request):
                offsets_again, failures_again = prepare_chembl_benchmark.load_pages(
                    cache, [1, 2, 3], {"limit": 1})
            self.assertEqual(offsets_again, [1, 3])
            self.assertEqual(failures_again, failures)

    def test_large_subprocess_output_does_not_block(self):
        result = run_measured(
            FakeEngine(),
            ["-c", "import sys; sys.stdout.write('x' * 2000000); "
             "sys.stderr.write('y' * 2000000)"],
            timeout=10,
        )
        self.assertEqual(len(result["stdout"]), 2_000_000)
        self.assertEqual(len(result["stderr"]), 2_000_000)
        self.assertEqual(result["stage_timings"], {})

    def test_stage_timing_diagnostics_are_captured(self):
        result = run_measured(
            FakeEngine(),
            ["-c", "import os,sys; "
             "print('PHARMER_TIMING database_load_seconds=1.25', file=sys.stderr); "
             "print('PHARMER_TIMING search_execution_seconds=0.5', file=sys.stderr); "
             "print(os.environ['PHARMER_TIMING'])"],
            timeout=10,
        )
        self.assertEqual(result["stdout"].strip(), "1")
        self.assertEqual(result["stage_timings"], {
            "database_load_seconds": 1.25,
            "search_execution_seconds": 0.5,
        })

    def test_timeout_kills_subprocess(self):
        with self.assertRaisesRegex(TimeoutError, "benchmark timeout"):
            run_measured(
                FakeEngine(), ["-c", "import time; time.sleep(5)"], timeout=0.1)


if __name__ == "__main__":
    unittest.main()
