"""Create a synthetic repeated-structure SDF for infrastructure stress tests.

This is not a chemically diverse benchmark and must not support screening
throughput claims. Each record has the same structure and a distinct title so
Pharmer indexes each record as a separate molecule.
"""

import argparse
from pathlib import Path


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, required=True,
                        help="Single-record source SDF, such as tests/fixtures/phenol.sdf")
    parser.add_argument("--output", type=Path, required=True,
                        help="New output SDF path")
    parser.add_argument("--count", type=int, required=True,
                        help="Number of records to write")
    parser.add_argument("--title-prefix", default="pharmer-stress")
    args = parser.parse_args()

    source = args.input.resolve()
    output = args.output.resolve()
    if not source.is_file():
        raise SystemExit(f"Input SDF does not exist: {source}")
    if output.exists():
        raise SystemExit(f"Refusing to overwrite: {output}")
    if args.count < 1 or not args.title_prefix.strip():
        raise SystemExit("count and title-prefix must be non-empty and positive")

    text = source.read_text(encoding="utf-8")
    records = [record for record in text.split("$$$$") if record.strip()]
    if len(records) != 1:
        raise SystemExit(f"Expected exactly one source record; found {len(records)}")
    lines = records[0].rstrip("\r\n").splitlines()
    if len(lines) < 4 or "V2000" not in lines[3] and "V3000" not in lines[3]:
        raise SystemExit("Source does not look like a valid molfile record")

    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open("w", encoding="utf-8", newline="\n") as stream:
        for index in range(args.count):
            lines[0] = f"{args.title_prefix}-{index:08d}"
            stream.write("\n".join(lines))
            stream.write("\n$$$$\n")
    print(f"Wrote {args.count} repeated-structure records to {output}")
    print("Synthetic infrastructure test only; this is not a diverse chemistry benchmark.")


if __name__ == "__main__":
    main()
