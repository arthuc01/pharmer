"""Validate that the portable Windows bundle has its required notices."""

from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from package_windows import (REQUIRED_LICENSE_FILES, REQUIRED_PACKAGE_DOCUMENTS,
                             missing_license_files, missing_package_documents)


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


if __name__ == "__main__":
    unittest.main()
