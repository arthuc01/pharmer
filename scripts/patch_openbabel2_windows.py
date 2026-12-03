"""Apply the documented compatibility edits to pinned Open Babel 2.4.1 source."""

from pathlib import Path
import re
import sys


source = Path(sys.argv[1])
cmake_path = source / "CMakeLists.txt"
cmake = cmake_path.read_text(encoding="utf-8")
replacements = (
    ("cmake_policy(SET CMP0005 OLD)", "cmake_policy(SET CMP0005 NEW)"),
    ("cmake_policy(SET CMP0042 OLD)", "cmake_policy(SET CMP0042 NEW)"),
    ('"[345]\\\\.[0-9]\\\\.[0-9]"', '"[0-9]+\\\\.[0-9]+\\\\.[0-9]+"'),
)
for old, new in replacements:
    if old not in cmake:
        raise SystemExit(f"Expected Open Babel 2.4.1 CMake text not found: {old}")
    cmake = cmake.replace(old, new, 1)
regex_check = "check_include_file(regex.h      HAVE_REGEX_H)"
if cmake.count(regex_check) != 1:
    raise SystemExit("Expected Open Babel regex.h feature check exactly once")
cmake = cmake.replace(regex_check, regex_check + "\nset(HAVE_REGEX_H FALSE)", 1)
cmake_path.write_text(cmake, encoding="utf-8", newline="\n")

tree_path = source / "include" / "openbabel" / "tree" / "tree.hh"
tree = tree_path.read_text(encoding="utf-8")
tree, count = re.subn(r"alloc_\.allocate\(1,\s*0\)", "alloc_.allocate(1)", tree)
if count != 10:
    raise SystemExit(f"Expected 10 legacy allocator calls, updated {count}")
tree_path.write_text(tree, encoding="utf-8", newline="\n")
