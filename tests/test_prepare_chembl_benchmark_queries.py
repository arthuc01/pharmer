"""Tests for deterministic first-record ChEMBL benchmark query preparation."""

from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from pharmer import Pharmacophore
from scripts.prepare_chembl_benchmark_queries import (
    canonicalize_numeric_coordinates,
    extract_first_sdf_record,
    first_three_aromatic_features,
)


class PrepareChemblBenchmarkQueriesTests(unittest.TestCase):
    def test_extracts_only_first_complete_sdf_record(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            source = root / "two molecules.sdf"
            destination = root / "first.sdf"
            first = b"CHEMBL588828\nmetadata\n\nrecord-one\n$$$$\n"
            source.write_bytes(first + b"CHEMBL000002\nmetadata\n\nrecord-two\n$$$$\n")

            title = extract_first_sdf_record(source, destination)

            self.assertEqual(title, "CHEMBL588828")
            self.assertEqual(destination.read_bytes(), first)

    def test_rejects_unterminated_sdf_record(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            source = root / "truncated.sdf"
            destination = root / "first.sdf"
            source.write_bytes(b"CHEMBL588828\npartial")

            with self.assertRaisesRegex(ValueError, "complete first SDF record"):
                extract_first_sdf_record(source, destination)
            self.assertFalse(destination.exists())

    def test_selects_first_three_aromatic_features_in_order(self):
        points = [
            {"name": "HydrogenDonor", "x": 0, "y": 0, "z": 0},
            {"name": "Aromatic", "x": 1, "y": 0, "z": 0},
            {"name": "Aromatic", "x": 2, "y": 0, "z": 0},
            {"name": "Hydrophobic", "x": 3, "y": 0, "z": 0},
            {"name": "Aromatic", "x": 4, "y": 0, "z": 0},
            {"name": "Aromatic", "x": 5, "y": 0, "z": 0},
        ]

        selected = first_three_aromatic_features(Pharmacophore(points))

        self.assertEqual(selected.points, [points[1], points[2], points[4]])
        self.assertEqual(len(selected.points), 3)

    def test_requires_three_aromatic_features(self):
        query = Pharmacophore([
            {"name": "Aromatic", "x": 1, "y": 0, "z": 0},
            {"name": "Hydrophobic", "x": 2, "y": 0, "z": 0},
        ])
        with self.assertRaisesRegex(ValueError, "only 1 Aromatic features"):
            first_three_aromatic_features(query)

    def test_canonicalizes_numeric_coordinates_but_keeps_integer_sizes(self):
        query = Pharmacophore([
            {"name": "Aromatic", "x": 1, "y": 2, "z": 3, "radius": 1,
             "size": 6, "vector": [{"x": 0, "y": 1, "z": 0}]},
            {"name": "Aromatic", "x": 2, "y": 3, "z": 4, "radius": 1,
             "size": 6},
            {"name": "Aromatic", "x": 3, "y": 4, "z": 5, "radius": 1,
             "size": 6},
        ])

        canonical = canonicalize_numeric_coordinates(query)

        self.assertIs(type(canonical.points[0]["x"]), float)
        self.assertIs(type(canonical.points[0]["radius"]), float)
        self.assertIs(type(canonical.points[0]["vector"][0]["y"]), float)
        self.assertIs(type(canonical.points[0]["size"]), int)


if __name__ == "__main__":
    unittest.main()
