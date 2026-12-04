"""Check subprocess output handling in the benchmark harness."""

import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from scripts.benchmark import environment_info, run_measured
from scripts import prepare_chembl_benchmark


class FakeEngine:
    executable = sys.executable
    _bundle_root = None

    @staticmethod
    def _environment():
        return os.environ.copy()


class BenchmarkHarnessTests(unittest.TestCase):
    def test_environment_report_captures_reproduction_details(self):
        info = environment_info(FakeEngine())
        self.assertTrue(info["os"])
        self.assertTrue(info["architecture"])
        self.assertGreater(info["logical_cpus"], 0)
        self.assertIn("total_memory_bytes", info)
        self.assertEqual(len(info["executable_sha256"]), 64)
        self.assertIn("benchmark_source_revision", info)

    def test_catalog_random_selection_is_seeded(self):
        records = [(f"CHEMBL{index}", str(index), None) for index in range(100)]
        first = prepare_chembl_benchmark.select_catalog_random(records, 25, 1729)
        second = prepare_chembl_benchmark.select_catalog_random(records, 25, 1729)
        other_seed = prepare_chembl_benchmark.select_catalog_random(records, 25, 1730)
        self.assertEqual(first, second)
        self.assertNotEqual(first, other_seed)
        self.assertEqual(len(first), 25)
        self.assertEqual(len({record[0] for record in first}), 25)

    def test_chembl_page_cache_records_and_reuses_failures(self):
        def fake_get_json(url):
            if "offset=2" in url:
                raise RuntimeError("mock outage")
            return {"url": url}

        with tempfile.TemporaryDirectory() as temporary:
            cache = Path(temporary)
            with patch.object(prepare_chembl_benchmark, "get_json", fake_get_json):
                pages, failures = prepare_chembl_benchmark.load_pages(
                    cache, [1, 2, 3], {"limit": 1})
            self.assertEqual(sorted(pages), [1, 3])
            self.assertEqual([failure["offset"] for failure in failures], [2])
            self.assertTrue((cache / "page_2.failed.json").is_file())

            def unexpected_request(_url):
                self.fail("cached page or failure marker triggered a new request")

            with patch.object(prepare_chembl_benchmark, "get_json", unexpected_request):
                pages_again, failures_again = prepare_chembl_benchmark.load_pages(
                    cache, [1, 2, 3], {"limit": 1})
            self.assertEqual(sorted(pages_again), [1, 3])
            self.assertEqual(failures_again, failures)

    def test_large_subprocess_output_does_not_block(self):
        result = run_measured(
            FakeEngine(),
            ["-c", "import sys; sys.stdout.write('x' * 2000000)"],
            timeout=10,
        )
        self.assertEqual(len(result["stdout"]), 2_000_000)
        self.assertEqual(result["stderr"], "")

    def test_timeout_kills_subprocess(self):
        with self.assertRaisesRegex(TimeoutError, "benchmark timeout"):
            run_measured(
                FakeEngine(), ["-c", "import time; time.sleep(5)"], timeout=0.1)


if __name__ == "__main__":
    unittest.main()
