"""Exercise the public, standard-library-only Python API against a tiny fixture."""

import math
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from pharmer import (Pharmer, Pharmacophore, PharmerError,
                     PharmerTimeoutError)


ROOT = Path(__file__).resolve().parents[1]
FIXTURES = ROOT / "tests" / "fixtures"


class PythonApiTests(unittest.TestCase):
    def test_generation_database_and_structured_search(self):
        engine = Pharmer()
        with tempfile.TemporaryDirectory(prefix="pharmer python ") as tmp:
            work = Path(tmp)
            source = work / "phenol source.sdf"
            source.write_bytes((FIXTURES / "phenol.sdf").read_bytes())
            query_file = work / "query.json"
            query = engine.generate_pharmacophore(source, query_file)
            self.assertGreaterEqual(len(query.points), 3)
            self.assertTrue({p["name"] for p in query.points}.issuperset(
                {"Aromatic", "HydrogenDonor", "HydrogenAcceptor", "Hydrophobic"}))

            database = work / "phenol database"
            engine.create_database(source, database, threads=1)
            exported = work / "hits.sdf"
            hits = engine.search(database, query, threads=2, export=exported)
            self.assertEqual(len(hits), 1)
            self.assertEqual(hits[0].molecule_id, 0)
            self.assertTrue(math.isclose(hits[0].rmsd, 0.00042719606, abs_tol=1e-8))
            self.assertIn("> <rmsd>", exported.read_text(encoding="utf-8"))
            csv_path = work / "hits.csv"
            self.assertEqual(len(engine.search(database, query, export=csv_path)), 1)
            self.assertIn("molecule_id", csv_path.read_text(encoding="utf-8"))

    def test_query_construction_and_validation(self):
        query = Pharmacophore()
        query.add_feature("HydrogenAcceptor", x=0, y=0, z=0, radius=0.8,
                          vector={"x": 1, "y": 0, "z": 0})
        query.add_feature("HydrogenDonor", x=1, y=0, z=0)
        query.add_feature("Aromatic", x=0, y=1, z=0)
        with tempfile.TemporaryDirectory() as tmp:
            path = query.save(Path(tmp) / "query.json")
            loaded = Pharmacophore.load(path)
            self.assertEqual(len(loaded.points), 3)
            self.assertEqual(loaded.points[0]["vector"][0]["x"], 1)
        with self.assertRaises(ValueError):
            Pharmacophore().validate()
        invalid_vector = Pharmacophore([
            {"name": "Aromatic", "x": 0, "y": 0, "z": 0, "vector": [{"x": 1}]},
            {"name": "Aromatic", "x": 1, "y": 0, "z": 0},
            {"name": "Aromatic", "x": 0, "y": 1, "z": 0},
        ])
        with self.assertRaisesRegex(ValueError, "finite numeric y"):
            invalid_vector.validate()
        unsupported_requirement = Pharmacophore([
            {"name": "Aromatic", "x": 0, "y": 0, "z": 0, "requirement": "optional"},
            {"name": "Aromatic", "x": 1, "y": 0, "z": 0},
            {"name": "Aromatic", "x": 0, "y": 1, "z": 0},
        ])
        with self.assertRaisesRegex(ValueError, "required points only"):
            unsupported_requirement.validate()
        too_few_enabled = Pharmacophore([
            {"name": "Aromatic", "x": 0, "y": 0, "z": 0},
            {"name": "Aromatic", "x": 1, "y": 0, "z": 0, "enabled": False},
            {"name": "ExclusionSphere", "x": 0, "y": 1, "z": 0, "radius": 1.0},
        ])
        with self.assertRaisesRegex(ValueError, "three enabled feature points"):
            too_few_enabled.validate()

    def test_capability_detection(self):
        capabilities = Pharmer().capabilities()
        self.assertIn("dbcreate", capabilities["commands"])
        self.assertIn("dbsearch", capabilities["commands"])
        self.assertEqual(capabilities["wrapper_version"], "0.1.0-dev")
        self.assertIsNone(capabilities["native_version"])

    @patch("pharmer.subprocess.run")
    def test_timeout_and_native_failure_diagnostics(self, run):
        engine = Pharmer(executable="pharmer", timeout=0.01)
        run.side_effect = subprocess.TimeoutExpired(
            ["pharmer", "dbsearch"], 0.01,
            output=b"partial stdout", stderr=b"partial stderr")
        with self.assertRaises(PharmerTimeoutError) as caught:
            engine._run(["dbsearch"])
        self.assertEqual(caught.exception.stdout, "partial stdout")
        self.assertEqual(caught.exception.stderr, "partial stderr")

        run.side_effect = None
        run.return_value = subprocess.CompletedProcess(
            ["pharmer", "dbsearch"], 2, "native stdout", "native stderr")
        with self.assertRaises(PharmerError) as caught:
            engine._run(["dbsearch"])
        self.assertEqual(caught.exception.stdout, "native stdout")
        self.assertEqual(caught.exception.stderr, "native stderr")
        self.assertIn("native stderr", str(caught.exception))


if __name__ == "__main__":
    unittest.main()
