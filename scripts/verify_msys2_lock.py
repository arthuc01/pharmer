"""Fail when the installed MSYS2 UCRT64 package set differs from its lock."""

import argparse
from pathlib import Path
import shutil
import subprocess
import sys


PACKAGE_PREFIX = "mingw-w64-ucrt-x86_64-"
DEFAULT_LOCK = Path(__file__).resolve().parents[1] / "ci" / "msys2-ucrt64.lock"


def parse_packages(lines: list[str]) -> dict[str, str]:
    packages: dict[str, str] = {}
    for line in lines:
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        parts = line.rsplit(None, 1)
        if len(parts) != 2 or not parts[0].startswith(PACKAGE_PREFIX):
            raise ValueError(f"Invalid UCRT64 package lock entry: {line}")
        name, version = parts
        if name in packages:
            raise ValueError(f"Duplicate UCRT64 package lock entry: {name}")
        packages[name] = version
    return packages


def differences(expected: dict[str, str], actual: dict[str, str]) -> list[str]:
    report = []
    for name in sorted(expected.keys() - actual.keys()):
        report.append(f"missing {name} {expected[name]}")
    for name in sorted(actual.keys() - expected.keys()):
        report.append(f"unexpected {name} {actual[name]}")
    for name in sorted(expected.keys() & actual.keys()):
        if expected[name] != actual[name]:
            report.append(f"version mismatch {name}: expected {expected[name]}, got {actual[name]}")
    return report


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--lock", type=Path, default=DEFAULT_LOCK)
    parser.add_argument("--pacman", default="pacman")
    args = parser.parse_args()

    pacman = shutil.which(args.pacman) or args.pacman
    result = subprocess.run([pacman, "-Q"], check=True, capture_output=True,
                            text=True, encoding="utf-8", errors="replace")
    expected = parse_packages(args.lock.read_text(encoding="utf-8").splitlines())
    actual = parse_packages(
        line for line in result.stdout.splitlines()
        if line.split(maxsplit=1)[0:1] and line.split(maxsplit=1)[0].startswith(PACKAGE_PREFIX))
    if not expected:
        print(f"Package lock is empty: {args.lock}", file=sys.stderr)
        return 2
    report = differences(expected, actual)
    if report:
        print("MSYS2 UCRT64 package set differs from ci/msys2-ucrt64.lock:",
              file=sys.stderr)
        print("\n".join(report), file=sys.stderr)
        return 1
    print(f"Verified {len(expected)} locked MSYS2 UCRT64 package versions.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
