"""Validate that the portable Windows bundle has its required notices."""

from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from package_windows import (REQUIRED_LICENSE_FILES, REQUIRED_PACKAGE_DOCUMENTS,
                             missing_license_files, missing_package_documents)
from verify_msys2_lock import differences, parse_packages


class PackageLicenseTests(unittest.TestCase):
    def test_complete_license_tree_has_no_missing_notices(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            for relative in REQUIRED_LICENSE_FILES:
                license_file = root / relative
                license_file.parent.mkdir(parents=True, exist_ok=True)
                license_file.write_text("license notice\n", encoding="utf-8")

            self.assertEqual(missing_license_files(root), [])

    def test_missing_dependency_notice_is_reported(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            for relative in REQUIRED_LICENSE_FILES:
                if relative == "jsoncpp/LICENSE":
                    continue
                license_file = root / relative
                license_file.parent.mkdir(parents=True, exist_ok=True)
                license_file.write_text("license notice\n", encoding="utf-8")

            self.assertEqual(missing_license_files(root), ["jsoncpp/LICENSE"])

    def test_required_package_documents_are_reported(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            for relative in REQUIRED_PACKAGE_DOCUMENTS:
                (root / relative).write_text("required document\n", encoding="utf-8")
            self.assertEqual(missing_package_documents(root), [])

            (root / "LICENSE").unlink()
            self.assertEqual(missing_package_documents(root), ["LICENSE"])

    def test_package_lock_detects_missing_unexpected_and_changed_versions(self):
        expected = parse_packages([
            "mingw-w64-ucrt-x86_64-boost 1.92.0-4",
            "mingw-w64-ucrt-x86_64-zlib 1.4-2",
        ])
        actual = parse_packages([
            "mingw-w64-ucrt-x86_64-boost 1.91.0-1",
            "mingw-w64-ucrt-x86_64-jsoncpp 1.9.8-1",
        ])

        self.assertEqual(differences(expected, actual), [
            "missing mingw-w64-ucrt-x86_64-zlib 1.4-2",
            "unexpected mingw-w64-ucrt-x86_64-jsoncpp 1.9.8-1",
            "version mismatch mingw-w64-ucrt-x86_64-boost: expected 1.92.0-4, got 1.91.0-1",
        ])


if __name__ == "__main__":
    unittest.main()
