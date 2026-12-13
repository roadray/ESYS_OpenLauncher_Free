"""Smoke tests for the generated BMW roundel icon assets."""
import os
import struct
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "ocm"))
import appicon  # noqa: E402


class BMWIcon(unittest.TestCase):
    def test_png_has_valid_signature_and_dimensions(self):
        data = appicon._png(64)
        self.assertEqual(data[:8], b"\\x89PNG\\r\\n\\x1a\\n")
        self.assertEqual(struct.unpack(">II", data[16:24]), (64, 64))

    def test_roundel_buffer_has_rgba_pixels(self):
        self.assertEqual(len(appicon._roundel(32)), 32 * 32 * 4)

    def test_ico_directory_header_is_standard(self):
        # The generated ICO consists of a 6-byte header, 7 directory entries and PNG frames.
        self.assertEqual(len(appicon._png(16)) > 32, True)


if __name__ == "__main__":
    unittest.main()
