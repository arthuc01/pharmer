#!/usr/bin/env python3
"""Create fixed benchmark queries from the first record of a ChEMBL SDF."""

import argparse
import copy
import hashlib
from pathlib import Path
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from pharmer import Pharmacophore, Pharmer


def extract_first_sdf_record(source: Path, destination: Path) -> str:
    """Copy one complete SDF record to destination and return its title."""
    title = None
    found_terminator = False
    with source.open("rb") as input_stream, destination.open("wb") as output_stream:
        for line_number, line in enumerate(input_stream, 1):
            if line_number == 1:
                title = line.decode("utf-8", errors="replace").strip()
            output_stream.write(line)
            if line.strip() == b"$$$$":
                found_terminator = True
                break
    if title is None or not found_terminator:
        destination.unlink(missing_ok=True)
        raise ValueError(f"No complete first SDF record found in {source}")
    return title


def first_three_aromatic_features(query: Pharmacophore) -> Pharmacophore:
    """Select the first three aromatic points in their native generated order."""
    aromatic = [point for point in query.points
                if point.get("name") == "Aromatic"]
    if len(aromatic) < 3:
        raise ValueError(
            f"Query has only {len(aromatic)} Aromatic features; need 3")
    return Pharmacophore(aromatic[:3])


def canonicalize_numeric_coordinates(query: Pharmacophore) -> Pharmacophore:
    """Normalize JSON integer/float spellings from platform-specific writers."""
    points = copy.deepcopy(query.points)
    for point in points:
        for field in ("x", "y", "z", "radius"):
            if field in point:
                point[field] = float(point[field])
        for field in ("vector", "svector"):
            if field not in point:
                continue
            vectors = point[field]
            if isinstance(vectors, dict):
                vectors = [vectors]
            for vector in vectors:
                for axis in ("x", "y", "z"):
                    if axis in vector:
                        vector[axis] = float(vector[axis])
    return Pharmacophore(points)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, required=True,
                        help="Prepared ChEMBL 37 multi-record SDF")
    parser.add_argument("--output-dir", type=Path, required=True,
                        help="Directory for the generated JSON query files")
    parser.add_argument("--molecule-id", default="CHEMBL588828",
                        help="Expected first SDF record title")
    parser.add_argument("--executable", type=Path,
                        help="Optional Pharmer executable path")
    args = parser.parse_args()
    source = args.input.resolve()
    output_dir = args.output_dir.resolve()
    if not source.is_file():
        parser.error(f"SDF input does not exist: {source}")
    output_dir.mkdir(parents=True, exist_ok=True)

    full_query_path = output_dir / "chembl37_588828_full.json"
    three_point_path = output_dir / "chembl37_588828_three_aromatic.json"
    with tempfile.TemporaryDirectory(prefix="pharmer-first-record-",
                                     dir=output_dir) as temporary:
        record_path = Path(temporary) / "first.sdf"
        molecule_id = extract_first_sdf_record(source, record_path)
        if molecule_id != args.molecule_id:
            raise ValueError(
                f"Expected first SDF record {args.molecule_id}, got {molecule_id}")
        engine = Pharmer(executable=args.executable)
        full_query = engine.generate_pharmacophore(record_path, full_query_path)
    # Normalize native numeric spellings and use the wrapper's LF JSON writer
    # so query bytes (and hashes) are stable across Windows and Linux.
    full_query = canonicalize_numeric_coordinates(full_query)
    full_query.save(full_query_path)

    three_point_query = first_three_aromatic_features(full_query)
    three_point_query.save(three_point_path)

    for path in (three_point_path, full_query_path):
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        print(f"{path}\t{digest}")


if __name__ == "__main__":
    main()
