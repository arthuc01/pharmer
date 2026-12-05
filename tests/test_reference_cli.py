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

            timed_environment = os.environ.copy()
            timed_environment["PHARMER_TIMING"] = "1"
            timed_search = subprocess.run(
                [engine, "dbsearch", "-dbdir", str(database), "-in",
                 str(FIXTURES / "phenol_query.json"), "-sort-rmsd"],
                check=True,
                capture_output=True,
                text=True,
                timeout=120,
                env=timed_environment,
            )
            self.assertIn("NumResults: 1", timed_search.stdout)
            self.assertRegex(timed_search.stdout, r"(?m)^0,0\.000427")
            self.assertEqual(
                set(re.findall(r"PHARMER_TIMING ([a-z_]+)=", timed_search.stderr)),
                {"database_load_seconds", "query_initialization_seconds",
                 "search_execution_seconds", "result_export_seconds"},
            )

            negative_query = json.loads(query_path.read_text(encoding="utf-8"))
            negative_query["points"][0]["name"] = "PositiveIon"
            negative_path = temp / "known negative.json"
            negative_path.write_text(json.dumps(negative_query), encoding="utf-8")
            negative = run(engine, "dbsearch", "-dbdir", database,
                           "-in", negative_path, "-sort-rmsd")
            self.assertIn("NumResults: 0", negative.stdout)
            self.assertFalse(any(re.match(r"^\d+,", line)
                                 for line in negative.stdout.splitlines()))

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

    def test_feature_panel_against_reference_hit_sets(self):
        panel = [FIXTURES / "phenol.sdf"] + sorted(
            (FIXTURES / "feature_panel").glob("*.sdf"))
        expected = {
            "phenol": ({"Aromatic", "HydrogenDonor", "HydrogenAcceptor", "Hydrophobic"},
                       [(0, 0.00042583054), (1, 0.0025235347)]),
            "acetaminophen": ({"Aromatic", "HydrogenDonor", "HydrogenAcceptor", "Hydrophobic"},
                              [(1, 0.00028816977)]),
            "adenine": ({"Aromatic", "HydrogenDonor", "HydrogenAcceptor", "PositiveIon", "Hydrophobic"},
                        [(2, 0.00066340959)]),
            "benzoate": ({"Aromatic", "HydrogenAcceptor", "NegativeIon", "Hydrophobic"},
                         [(3, 0.00055471977), (6, 0.0016099244)]),
            "guanidinium": ({"HydrogenDonor", "PositiveIon"},
                            [(4, 0.00021158974), (4, 0.0002411123)]),
            "imidazole": ({"Aromatic", "HydrogenDonor", "HydrogenAcceptor", "PositiveIon", "Hydrophobic"},
                          [(5, 0.00041305678), (2, 0.0049537383)]),
            "p_aminobenzoate": ({"Aromatic", "HydrogenDonor", "HydrogenAcceptor", "NegativeIon", "Hydrophobic"},
                                 [(6, 0.00049544533)]),
        }
        self.assertEqual(len(panel), 7)

        with tempfile.TemporaryDirectory(prefix="pharmer feature panel ") as tmp:
            work = Path(tmp)
            library = work / "feature panel.sdf"
            with library.open("wb") as merged:
                for source in panel:
                    merged.write(source.read_bytes())

            database = work / "feature panel database"
            created = run(executable(), "dbcreate", "-dbdir", database, "-in", library)
            self.assertIn("7\tconformations", created.stdout)
            self.assertIn("7\tmolecules", created.stdout)

            for source in panel:
                name = source.stem
                query_file = work / f"{name}.json"
                run(executable(), "pharma", "-in", source, "-out", query_file)
                query = json.loads(query_file.read_text(encoding="utf-8"))
                feature_names = {point["name"] for point in query["points"]}
                required_features, expected_results = expected[name]
                self.assertTrue(required_features <= feature_names, (name, feature_names))
                if name in {"adenine", "guanidinium", "p_aminobenzoate"}:
                    self.assertTrue(any(
                        point["name"] in {"HydrogenDonor", "HydrogenAcceptor"}
                        and len(point.get("vector", [])) > 1
                        for point in query["points"]), (name, query["points"]))

                searched = run(executable(), "dbsearch", "-dbdir", database,
                               "-in", query_file, "-sort-rmsd")
                rows = [line for line in searched.stdout.splitlines()
                        if re.match(r"^\d+,", line)]
                results = [(int(row.split(",")[5]), float(row.split(",")[1]))
                           for row in rows]
                self.assertEqual([item[0] for item in results],
                                 [item[0] for item in expected_results], (name, rows))
                for observed, reference in zip(results, expected_results):
                    self.assertTrue(math.isclose(observed[1], reference[1],
                                                 rel_tol=0.0, abs_tol=1e-5),
                                    (name, observed, reference))

            # Prefix queries retain the original three-point baseline checks;
            # the full self-queries above now verify averaged multi-vector
            # hydrogen-bond matching.
            for name, molecule_id in (("adenine", 2), ("guanidinium", 4),
                                      ("p_aminobenzoate", 6)):
                query = json.loads((work / f"{name}.json").read_text(encoding="utf-8"))
                query["points"] = query["points"][:3]
                subset = work / f"{name}-first-three.json"
                subset.write_text(json.dumps(query), encoding="utf-8")
                searched = run(executable(), "dbsearch", "-dbdir", database,
                               "-in", subset, "-sort-rmsd")
                rows = [line for line in searched.stdout.splitlines()
                        if re.match(r"^\d+,", line)]
                self.assertIn(molecule_id, {int(row.split(",")[5]) for row in rows})

    def test_multi_conformer_database_search(self):
        source = FIXTURES / "feature_panel" / "acetaminophen.sdf"
        conformers = FIXTURES / "conformers" / "acetaminophen_pair.sdf"
        with tempfile.TemporaryDirectory(prefix="pharmer conformers ") as tmp:
            work = Path(tmp)
            query = work / "acetaminophen.json"
            run(executable(), "pharma", "-in", source, "-out", query)
            database = work / "two conformers"
            created = run(executable(), "dbcreate", "-dbdir", database,
                          "-in", conformers)
            self.assertIn("2\tconformations", created.stdout)
            self.assertIn("1\tmolecules", created.stdout)
            searched = run(executable(), "dbsearch", "-dbdir", database,
                           "-in", query, "-sort-rmsd")
            rows = [line for line in searched.stdout.splitlines()
                    if re.match(r"^\d+,", line)]
            self.assertEqual(len(rows), 2, rows)
            self.assertEqual({int(row.split(",")[5]) for row in rows}, {0})
            self.assertEqual(len({int(row.split(",")[6]) for row in rows}), 2)
            for row in rows:
                self.assertTrue(math.isclose(float(row.split(",")[1]),
                                             0.00046565995, abs_tol=1e-5))

    def test_repeated_same_type_feature_matching(self):
        source = FIXTURES / "repeated_features" / "biphenyl.sdf"
        with tempfile.TemporaryDirectory(prefix="pharmer repeated features ") as tmp:
            work = Path(tmp)
            query = work / "biphenyl.json"
            run(executable(), "pharma", "-in", source, "-out", query)
            points = json.loads(query.read_text(encoding="utf-8"))["points"]
            counts = {name: sum(point["name"] == name for point in points)
                      for name in {point["name"] for point in points}}
            self.assertGreaterEqual(counts.get("Aromatic", 0), 2, counts)
            self.assertGreaterEqual(counts.get("Hydrophobic", 0), 2, counts)

            database = work / "biphenyl database"
            run(executable(), "dbcreate", "-dbdir", database, "-in", source)
            searched = run(executable(), "dbsearch", "-dbdir", database,
                           "-in", query, "-sort-rmsd")
            rows = [line for line in searched.stdout.splitlines()
                    if re.match(r"^\d+,", line)]
            self.assertTrue(rows, searched.stdout)
            self.assertEqual({int(row.split(",")[5]) for row in rows}, {0})
            for row in rows:
                self.assertTrue(math.isclose(float(row.split(",")[1]),
                                             0.00037802677, abs_tol=1e-5), row)

    def test_duplicate_coordinate_features_are_rejected_cleanly(self):
        source = FIXTURES / "phenol.sdf"
        query = FIXTURES / "phenol_query.json"
        with tempfile.TemporaryDirectory(prefix="pharmer duplicate coordinates ") as tmp:
            work = Path(tmp)
            database = work / "phenol database"
            run(executable(), "dbcreate", "-dbdir", database, "-in", source)

            baseline = run(executable(), "dbsearch", "-dbdir", database,
                           "-in", query, "-sort-rmsd")
            baseline_rows = [line for line in baseline.stdout.splitlines()
                             if re.match(r"^\d+,", line)]
            self.assertEqual(len(baseline_rows), 1, baseline.stdout)
            self.assertEqual(int(baseline_rows[0].split(",")[5]), 0)

            degenerate = json.loads(query.read_text(encoding="utf-8"))
            degenerate["points"].append(json.loads(json.dumps(degenerate["points"][0])))
            degenerate_query = work / "duplicate aromatic coordinate.json"
            degenerate_query.write_text(json.dumps(degenerate), encoding="utf-8")
            result = run(executable(), "dbsearch", "-dbdir", database,
                         "-in", degenerate_query, "-sort-rmsd")
            rows = [line for line in result.stdout.splitlines()
                    if re.match(r"^\d+,", line)]
            self.assertIn("NumResults: 0", result.stdout)
            self.assertEqual(rows, [])

    def test_directional_vector_constraint(self):
        source = FIXTURES / "feature_panel" / "acetaminophen.sdf"
        with tempfile.TemporaryDirectory(prefix="pharmer direction ") as tmp:
            work = Path(tmp)
            query = work / "acetaminophen.json"
            run(executable(), "pharma", "-in", source, "-out", query)
            data = json.loads(query.read_text(encoding="utf-8"))
            donor_points = [point for point in data["points"]
                            if point["name"] == "HydrogenDonor"]
            self.assertGreaterEqual(len(donor_points), 2)
            database = work / "acetaminophen database"
            run(executable(), "dbcreate", "-dbdir", database, "-in", source)

            valid = run(executable(), "dbsearch", "-dbdir", database,
                        "-in", query, "-sort-rmsd")
            valid_rows = [line for line in valid.stdout.splitlines()
                          if re.match(r"^\d+,", line)]
            self.assertTrue(valid_rows, valid.stdout)
            self.assertIn(0, {int(row.split(",")[5]) for row in valid_rows})

            # Aromatic directions describe a plane normal, so reversing the
            # pair must preserve the hit. Turning that normal into an
            # orthogonal direction must reject the otherwise identical query.
            aromatic_data = {"points": [data["points"][index]
                                         for index in (0, 1, 3)]}
            aromatic_index = next(
                index for index, point in enumerate(aromatic_data["points"])
                if point["name"] == "Aromatic")
            aromatic_vectors = aromatic_data["points"][aromatic_index]["vector"]
            self.assertEqual(len(aromatic_vectors), 2)
            aromatic = aromatic_vectors[0]
            reversed_data = json.loads(json.dumps(aromatic_data))
            reversed_data["points"][aromatic_index]["vector"] = [
                dict(aromatic_vectors[1]), dict(aromatic_vectors[0])]

            vector_length = math.sqrt(sum(aromatic[axis] ** 2 for axis in "xyz"))
            unit = {axis: aromatic[axis] / vector_length for axis in "xyz"}
            orthogonal = (-unit["y"], unit["x"], 0.0)
            orthogonal_length = math.sqrt(sum(value * value for value in orthogonal))
            if orthogonal_length < 1e-8:
                orthogonal = (0.0, -unit["z"], unit["y"])
                orthogonal_length = math.sqrt(
                    sum(value * value for value in orthogonal))
            orthogonal = tuple(value / orthogonal_length for value in orthogonal)
            orthogonal_data = json.loads(json.dumps(aromatic_data))
            orthogonal_data["points"][aromatic_index]["vector"] = [
                dict(zip("xyz", orthogonal)),
                dict(zip("xyz", (-value for value in orthogonal))),
            ]
            for label, query_data, expected_hit in (
                    ("reversed", reversed_data, True),
                    ("orthogonal", orthogonal_data, False)):
                directional_query = work / f"aromatic-{label}.json"
                directional_query.write_text(
                    json.dumps(query_data), encoding="utf-8")
                directional_result = run(
                    executable(), "dbsearch", "-dbdir", database,
                    "-in", directional_query, "-sort-rmsd")
                directional_rows = [
                    line for line in directional_result.stdout.splitlines()
                    if re.match(r"^\d+,", line)]
                self.assertEqual(bool(directional_rows), expected_hit,
                                 (label, directional_rows))

            # The native aromatic neighborhood is narrower than the donor
            # neighborhood. Check a clear in-range rotation and a clear
            # out-of-range rotation around the same plane-normal axis.
            normal = {axis: aromatic[axis] / vector_length for axis in "xyz"}
            axis = orthogonal
            for degrees, expected_hit in ((25, True), (70, False)):
                angle = math.radians(degrees)
                cosine, sine = math.cos(angle), math.sin(angle)
                x, y, z = (normal[key] for key in "xyz")
                ux, uy, uz = axis
                dot = ux*x + uy*y + uz*z
                rotated = (
                    x*cosine + (uy*z-uz*y)*sine + ux*dot*(1-cosine),
                    y*cosine + (uz*x-ux*z)*sine + uy*dot*(1-cosine),
                    z*cosine + (ux*y-uy*x)*sine + uz*dot*(1-cosine),
                )
                rotated_data = json.loads(json.dumps(aromatic_data))
                rotated_data["points"][aromatic_index]["vector"] = [
                    dict(zip("xyz", rotated)),
                    dict(zip("xyz", (-value for value in rotated))),
                ]
                rotated_query = work / f"aromatic-rotation-{degrees}.json"
                rotated_query.write_text(json.dumps(rotated_data),
                                         encoding="utf-8")
                rotated_result = run(
                    executable(), "dbsearch", "-dbdir", database,
                    "-in", rotated_query, "-sort-rmsd")
                rotated_rows = [
                    line for line in rotated_result.stdout.splitlines()
                    if re.match(r"^\d+,", line)]
                self.assertEqual(bool(rotated_rows), expected_hit,
                                 (f"aromatic-{degrees}", rotated_rows))

            # Rotating every acceptor vector removes the hit. Mutating them
            # together avoids allowing another acceptor point to satisfy the
            # same query in this multi-feature fixture.
            acceptor_data = json.loads(json.dumps(data))
            for point in acceptor_data["points"]:
                if point["name"] != "HydrogenAcceptor":
                    continue
                vector = point["vector"][0]
                length = math.sqrt(sum(vector[axis] ** 2 for axis in "xyz"))
                unit = {axis: vector[axis] / length for axis in "xyz"}
                orthogonal = (-unit["y"], unit["x"], 0.0)
                orthogonal_length = math.sqrt(
                    sum(value * value for value in orthogonal))
                if orthogonal_length < 1e-8:
                    orthogonal = (0.0, -unit["z"], unit["y"])
                    orthogonal_length = math.sqrt(
                        sum(value * value for value in orthogonal))
                orthogonal = tuple(
                    value / orthogonal_length for value in orthogonal)
                point["vector"] = [dict(zip("xyz", orthogonal))]
                point["vector_on"] = True
            orthogonal_acceptors = work / "orthogonal acceptor vectors.json"
            orthogonal_acceptors.write_text(
                json.dumps(acceptor_data), encoding="utf-8")
            changed_result = run(
                executable(), "dbsearch", "-dbdir", database,
                "-in", orthogonal_acceptors, "-sort-rmsd")
            changed_rows = [
                line for line in changed_result.stdout.splitlines()
                if re.match(r"^\d+,", line)]
            self.assertEqual(changed_rows, [], changed_result.stdout)

            # On this fixture the 32-direction grid accepts this rotated donor
            # at 50 degrees and rejects it at 55 degrees.
            vector = donor_points[0]["vector"][0]
            length = math.sqrt(sum(vector[axis] ** 2 for axis in "xyz"))
            unit = {axis: vector[axis] / length for axis in "xyz"}
            axis = (-unit["y"], unit["x"], 0.0)
            axis_length = math.sqrt(sum(value * value for value in axis))
            if axis_length < 1e-8:
                axis = (0.0, -unit["z"], unit["y"])
                axis_length = math.sqrt(sum(value * value for value in axis))
            axis = tuple(value / axis_length for value in axis)
            for degrees, expected_hit in ((50, True), (55, False)):
                angle = math.radians(degrees)
                cosine, sine = math.cos(angle), math.sin(angle)
                x, y, z = (unit[key] for key in "xyz")
                ux, uy, uz = axis
                dot = ux*x + uy*y + uz*z
                rotated = (
                    x*cosine + (uy*z-uz*y)*sine + ux*dot*(1-cosine),
                    y*cosine + (uz*x-ux*z)*sine + uy*dot*(1-cosine),
                    z*cosine + (ux*y-uy*x)*sine + uz*dot*(1-cosine),
                )
                rotated_data = json.loads(json.dumps(data))
                donor_index = data["points"].index(donor_points[0])
                rotated_data["points"][donor_index]["vector"] = [
                    dict(zip("xyz", rotated))]
                rotated_query = work / f"donor-rotation-{degrees}.json"
                rotated_query.write_text(json.dumps(rotated_data), encoding="utf-8")
                rotated_result = run(executable(), "dbsearch", "-dbdir", database,
                                     "-in", rotated_query, "-sort-rmsd")
                rotated_rows = [line for line in rotated_result.stdout.splitlines()
                                if re.match(r"^\d+,", line)]
                self.assertEqual(bool(rotated_rows), expected_hit,
                                 (degrees, rotated_rows))

            for point in donor_points:
                point["vector"] = [{"x": 0.0, "y": 0.0, "z": 1.0}]
                point["vector_on"] = True
            wrong_direction = work / "orthogonal donor vectors.json"
            wrong_direction.write_text(json.dumps(data), encoding="utf-8")
            rejected = run(executable(), "dbsearch", "-dbdir", database,
                           "-in", wrong_direction, "-sort-rmsd")
            rejected_rows = [line for line in rejected.stdout.splitlines()
                             if re.match(r"^\d+,", line)]
            self.assertEqual(rejected_rows, [], rejected.stdout)

    def test_feature_tolerance_boundary_bracket(self):
        source = FIXTURES / "feature_panel" / "acetaminophen.sdf"
        with tempfile.TemporaryDirectory(prefix="pharmer tolerance ") as tmp:
            work = Path(tmp)
            generated = work / "generated.json"
            run(executable(), "pharma", "-in", source, "-out", generated)
            native_query = json.loads(generated.read_text(encoding="utf-8"))
            query = {"points": [native_query["points"][i] for i in (0, 1, 3)]}
            database = work / "acetaminophen database"
            run(executable(), "dbcreate", "-dbdir", database, "-in", source)

            for radius, expected_hit in ((0.103, False), (0.104, True)):
                bracket = json.loads(json.dumps(query))
                for point in bracket["points"]:
                    point["radius"] = radius
                bracket["points"][2]["x"] += 0.2
                query_path = work / f"tolerance-{radius}.json"
                query_path.write_text(json.dumps(bracket), encoding="utf-8")
                result = run(executable(), "dbsearch", "-dbdir", database,
                             "-in", query_path, "-sort-rmsd")
                rows = [line for line in result.stdout.splitlines()
                        if re.match(r"^\d+,", line)]
                self.assertEqual(bool(rows), expected_hit, (radius, rows))
                if expected_hit:
                    self.assertEqual(int(rows[0].split(",")[5]), 0)
                    self.assertTrue(math.isclose(float(rows[0].split(",")[1]),
                                                 0.079571873, abs_tol=1e-5))

            # The next representable radius below the observed edge is rejected;
            # the edge and next value above it are accepted on both platforms.
            edge = 0.1034412906940029
            for radius, expected_hit in (
                    (math.nextafter(edge, -math.inf), False),
                    (edge, True),
                    (math.nextafter(edge, math.inf), True)):
                boundary = json.loads(json.dumps(query))
                for point in boundary["points"]:
                    point["radius"] = radius
                boundary["points"][2]["x"] += 0.2
                query_path = work / f"inclusive-edge-{radius!r}.json"
                query_path.write_text(json.dumps(boundary), encoding="utf-8")
                result = run(executable(), "dbsearch", "-dbdir", database,
                             "-in", query_path, "-sort-rmsd")
                rows = [line for line in result.stdout.splitlines()
                        if re.match(r"^\d+,", line)]
                self.assertEqual(bool(rows), expected_hit, (radius, rows))

    def test_translated_rotated_structure_matches(self):
        source = FIXTURES / "phenol.sdf"
        with tempfile.TemporaryDirectory(prefix="pharmer rigid transform ") as tmp:
            work = Path(tmp)
            transformed = work / "phenol transformed.sdf"
            lines = source.read_text(encoding="utf-8").splitlines()
            atom_count = int(lines[3][:3])
            for index in range(4, 4 + atom_count):
                x = float(lines[index][0:10])
                y = float(lines[index][10:20])
                z = float(lines[index][20:30])
                # Rigid 90-degree Z rotation followed by translation.
                lines[index] = f"{-y + 5:10.4f}{x - 3:10.4f}{z + 2:10.4f}" + lines[index][30:]
            transformed.write_text("\n".join(lines) + "\n", encoding="utf-8")

            database = work / "phenol database"
            run(executable(), "dbcreate", "-dbdir", database, "-in", source)
            query = work / "transformed query.json"
            run(executable(), "pharma", "-in", transformed, "-out", query)
            searched = run(executable(), "dbsearch", "-dbdir", database,
                           "-in", query, "-sort-rmsd")
            rows = [line for line in searched.stdout.splitlines()
                    if re.match(r"^\d+,", line)]
            self.assertEqual(len(rows), 1, rows)
            self.assertEqual(int(rows[0].split(",")[5]), 0)
            self.assertTrue(math.isclose(float(rows[0].split(",")[1]),
                                         0.00042719601, abs_tol=1e-8))

    def test_malformed_query_and_corrupted_database_errors(self):
        source = FIXTURES / "phenol.sdf"
        with tempfile.TemporaryDirectory(prefix="pharmer damaged data ") as tmp:
            work = Path(tmp)
            database = work / "valid database"
            run(executable(), "dbcreate", "-dbdir", database, "-in", source)

            malformed = work / "malformed.json"
            malformed.write_text('{"points": [', encoding="utf-8")
            invalid_query = subprocess.run(
                [executable(), "dbsearch", "-dbdir", str(database), "-in", str(malformed)],
                capture_output=True, text=True, timeout=120)
            self.assertNotEqual(invalid_query.returncode, 0)

            corruptions = (
                ("metadata", Path("w0") / "info", "Invalid or truncated database metadata"),
                ("bin counts", Path("w0") / "binCnts", "Missing or invalid binned counts"),
                ("point data", Path("w0") / next(database.glob("w0/pointData_*")).name,
                 "Invalid point data file"),
                ("spatial", Path("w0") / next(database.glob("w0/geoData_*")).name,
                 "Invalid spatial index file"),
            )
            for name, relative_file, message in corruptions:
                damaged = work / f"damaged {name} database"
                shutil.copytree(database, damaged)
                target = damaged / relative_file
                target.write_bytes(target.read_bytes()[:-1])
                result = subprocess.run(
                    [executable(), "dbsearch", "-dbdir", str(damaged),
                     "-in", str(FIXTURES / "phenol_query.json")],
                    capture_output=True, text=True, timeout=120)
                self.assertNotEqual(result.returncode, 0)
                self.assertIn(message, result.stderr)

    def test_database_build_marker_and_legacy_database_compatibility(self):
        source = FIXTURES / "phenol.sdf"
        query = FIXTURES / "phenol_query.json"
        with tempfile.TemporaryDirectory(prefix="pharmer build marker ") as tmp:
            work = Path(tmp)
            database = work / "current database"
            run(executable(), "dbcreate", "-dbdir", database, "-in", source)
            marker = database / "w0" / "pharmer-abi"
            self.assertTrue(marker.is_file())

            legacy = work / "legacy database"
            shutil.copytree(database, legacy)
            (legacy / "w0" / "pharmer-abi").unlink()
            legacy_result = run(executable(), "dbsearch", "-dbdir", legacy,
                                "-in", query)
            self.assertIn("0,", legacy_result.stdout)

            incompatible = work / "incompatible database"
            shutil.copytree(database, incompatible)
            (incompatible / "w0" / "pharmer-abi").write_text(
                "pharmer-other-build", encoding="ascii")
            result = subprocess.run(
                [executable(), "dbsearch", "-dbdir", str(incompatible),
                 "-in", str(query)], capture_output=True, text=True, timeout=120)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("Incompatible Pharmer database build marker",
                          result.stderr)

    @unittest.expectedFailure
    def test_same_size_point_coordinate_corruption_is_rejected(self):
        """Known limitation: the legacy format has no point-data checksum."""
        source = FIXTURES / "phenol.sdf"
        with tempfile.TemporaryDirectory(prefix="pharmer content corruption ") as tmp:
            database = Path(tmp) / "phenol database"
            run(executable(), "dbcreate", "-dbdir", database, "-in", source)
            target = database / "w0" / "pointData_10"
            original_size = target.stat().st_size
            with target.open("r+b") as stream:
                stream.seek(14)
                original = stream.read(1)
                stream.seek(14)
                stream.write(bytes([original[0] ^ 0x80]))
            self.assertEqual(target.stat().st_size, original_size)

            result = subprocess.run(
                [executable(), "dbsearch", "-dbdir", str(database), "-in",
                 str(FIXTURES / "phenol_query.json")],
                capture_output=True, text=True, timeout=120)
            self.assertNotEqual(
                result.returncode, 0,
                "same-size point-data corruption was accepted by dbsearch")

    def test_out_of_range_point_data_molecule_offset_is_rejected(self):
        source = FIXTURES / "phenol.sdf"
        with tempfile.TemporaryDirectory(prefix="pharmer offset corruption ") as tmp:
            work = Path(tmp)
            database = work / "phenol database"
            run(executable(), "dbcreate", "-dbdir", database, "-in", source)
            target = database / "w0" / "pointData_10"
            original_size = target.stat().st_size
            with target.open("r+b") as stream:
                stream.seek(4)
                original = stream.read(1)
                stream.seek(4)
                stream.write(bytes([original[0] | 0x80]))
            self.assertEqual(target.stat().st_size, original_size)

            result = subprocess.run(
                [executable(), "dbsearch", "-dbdir", str(database), "-in",
                 str(FIXTURES / "phenol_query.json")],
                capture_output=True, text=True, timeout=120)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("Invalid molecule offset in point data", result.stderr)

    def test_out_of_range_spatial_index_split_is_rejected(self):
        source = FIXTURES / "phenol.sdf"
        corruptor = os.environ.get("PHARMER_SPATIAL_CORRUPTOR")
        self.assertTrue(corruptor, "CMake must provide the spatial corruption helper")
        with tempfile.TemporaryDirectory(prefix="pharmer split corruption ") as tmp:
            for corruption, message in (
                    ("split-type", "Invalid split type in spatial index"),
                    ("split-boundary", "Invalid split boundary in spatial index")):
                database = Path(tmp) / f"phenol {corruption} database"
                run(executable(), "dbcreate", "-dbdir", database, "-in", source)

                spatial_files = list((database / "w0").glob("geoData_*"))
                self.assertTrue(spatial_files)
                for spatial_file in spatial_files:
                    subprocess.run([corruptor, str(spatial_file), corruption],
                                   check=True, capture_output=True, text=True,
                                   timeout=30)

                result = subprocess.run(
                    [executable(), "dbsearch", "-dbdir", str(database), "-in",
                     str(FIXTURES / "phenol_query.json"), "-search-cutoff", "0"],
                    capture_output=True, text=True, timeout=120)
                self.assertNotEqual(result.returncode, 0)
                self.assertIn(message, result.stderr)

    def test_missing_spatial_root_for_nonempty_point_data_is_rejected(self):
        source = FIXTURES / "phenol.sdf"
        with tempfile.TemporaryDirectory(prefix="pharmer missing spatial root ") as tmp:
            database = Path(tmp) / "phenol database"
            run(executable(), "dbcreate", "-dbdir", database, "-in", source)

            spatial_files = list((database / "w0").glob("geoData_*"))
            self.assertTrue(spatial_files)
            for spatial_file in spatial_files:
                spatial_file.unlink()

            result = subprocess.run(
                [executable(), "dbsearch", "-dbdir", str(database), "-in",
                 str(FIXTURES / "phenol_query.json")],
                capture_output=True, text=True, timeout=120)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("Spatial index is missing its root page", result.stderr)

    def test_spatial_child_references_and_cycles_are_rejected(self):
        corruptor = os.environ.get("PHARMER_SPATIAL_CORRUPTOR")
        self.assertTrue(corruptor, "CMake must provide the spatial corruption helper")
        source_panel = [FIXTURES / "phenol.sdf"] + sorted(
            (FIXTURES / "feature_panel").glob("*.sdf"))
        with tempfile.TemporaryDirectory(prefix="pharmer child pages ") as tmp:
            work = Path(tmp)
            library = work / "repeated feature panel.sdf"
            records = [source.read_text(encoding="utf-8").splitlines(keepends=True)
                       for source in source_panel]
            with library.open("w", encoding="utf-8", newline="") as output:
                for repetition in range(1000):
                    for source, lines in zip(source_panel, records):
                        output.write(f"{source.stem}-{repetition}\n")
                        output.writelines(lines[1:])

            database = work / "spatial page database"
            created = run(executable(), "dbcreate", "-dbdir", database,
                          "-in", library)
            self.assertIn("7000\tmolecules", created.stdout)
            spatial_files = list((database / "w0").glob("geoData_*"))
            self.assertTrue(spatial_files)

            for corruption, message in (
                    ("page-reference", "Invalid spatial index page reference"),
                    ("page-cycle", "Cycle detected in spatial index page references")):
                damaged = work / f"damaged {corruption} database"
                shutil.copytree(database, damaged)
                for spatial_file in (damaged / "w0").glob("geoData_*"):
                    subprocess.run([corruptor, str(spatial_file), corruption],
                                   check=True, capture_output=True, text=True,
                                   timeout=30)

                result = subprocess.run(
                    [executable(), "dbsearch", "-dbdir", str(damaged), "-in",
                     str(FIXTURES / "phenol_query.json"), "-search-cutoff", "0"],
                    capture_output=True, text=True, timeout=120)
                self.assertNotEqual(result.returncode, 0)
                self.assertIn(message, result.stderr)


if __name__ == "__main__":
    unittest.main()
