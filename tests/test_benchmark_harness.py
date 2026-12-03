"""Check subprocess output handling in the benchmark harness."""

import os
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from scripts.benchmark import run_measured


class FakeEngine:
    executable = sys.executable
    _bundle_root = None

    @staticmethod
    def _environment():
        return os.environ.copy()


class BenchmarkHarnessTests(unittest.TestCase):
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
