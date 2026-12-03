"""Small end-to-end regression against the original Pharmer CLI."""

import json
import math
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]
FIXTURES = ROOT / "tests" / "fixtures"
EXPECTED_RMSD = 0.00042719606


def executable():
    configured = os.environ.get("PHARMER_EXECUTABLE")
    if configured:
        return configured
    return str(ROOT / "build" / ("pharmer.exe" if os.name == "nt" else "pharmer"))


def run(engine, *args):
    return subprocess.run(
        [engine, *map(str, args)],
        check=True,
        capture_output=True,
        text=True,
        timeout=120,
    )


class ReferenceCliTests(unittest.TestCase):
    def test_perception_database_search_and_sdf_export(self):
        engine = executable()
        with tempfile.TemporaryDirectory(prefix="pharmer Δ reference ") as tmp:
            temp = Path(tmp)
            query_path = temp / "phenol query.json"
            database = temp / "phenol database"
            output = temp / "phenol hits.sdf"
            input_file = temp / "phenol Δ input.sdf"
            shutil.copyfile(FIXTURES / "phenol.sdf", input_file)

            run(engine, "pharma", "-in", input_file, "-out", query_path)
            query = json.loads(query_path.read_text(encoding="utf-8"))
            names = {point["name"] for point in query["points"]}
            self.assertGreaterEqual(len(query["points"]), 3)
            self.assertTrue({"Aromatic", "HydrogenDonor", "HydrogenAcceptor", "Hydrophobic"} <= names)

            create = run(engine, "dbcreate", "-dbdir", database, "-in", input_file)
            self.assertIn("1\tconformations", create.stdout)
            self.assertIn("1\tmolecules", create.stdout)

            sdf_query = temp / "query.sdf"
            shutil.copyfile(query_path, sdf_query)
            unsupported = subprocess.run(
                [engine, "dbsearch", "-dbdir", str(database), "-in", str(sdf_query)],
                capture_output=True,
                text=True,
                timeout=120,
            )
            self.assertNotEqual(unsupported.returncode, 0)
            self.assertIn("Invalid extension for query file", unsupported.stderr)

            for thread_count in (1, 2, 1):
                search = run(
                    engine,
                    "dbsearch",
                    "-dbdir",
                    database,
                    "-in",
                    query_path,
                    "-sort-rmsd",
                    "-nthreads",
                    str(thread_count),
                    "-out",
                    output,
                )
                rows = [line for line in search.stdout.splitlines() if re.match(r"^\d+,", line)]
                self.assertEqual(len(rows), 1, search.stdout)
                fields = rows[0].split(",")
                self.assertEqual(fields[0], "0")
                self.assertTrue(math.isclose(float(fields[1]), EXPECTED_RMSD, rel_tol=0.0, abs_tol=1e-8))
                self.assertIn("NumResults: 1", search.stdout)

                sdf = output.read_text(encoding="utf-8")
                self.assertIn("> <rmsd>", sdf)
                self.assertTrue(math.isclose(float(re.search(r"> <rmsd>\s+([0-9.eE+-]+)", sdf).group(1)),
                                             EXPECTED_RMSD, rel_tol=0.0, abs_tol=1e-8))


if __name__ == "__main__":
    unittest.main()
