"""Installation date display tests."""
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from openlauncher import installed_date  # noqa: E402


class InstallationDateTests(unittest.TestCase):
    def test_missing_stamp_is_reported(self):
        with tempfile.TemporaryDirectory() as root:
            self.assertEqual(installed_date(root), "Not recorded")

    def test_stamp_is_read_and_formatted(self):
        with tempfile.TemporaryDirectory() as root:
            Path(root, ".installed_at").write_text("2026-12-13T08:30:00+00:00", encoding="ascii")
            result = installed_date(root)
            self.assertRegex(result, r"^\\d{4}-\\d{2}-\\d{2}$")


if __name__ == "__main__":
    unittest.main()
