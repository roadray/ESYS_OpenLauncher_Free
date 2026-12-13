"""Smoke tests for the generated ESYS launcher icon icon assets."""
import os
import struct
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "ocm"))
import appicon  # noqa: E402


class BMWIcon(unittest.TestCase):
    def test_png_has_valid_signature_and_dimensions(self):
        data = appicon._png(64)
        self.assertEqual(data[:8], b"\x89PNG\r\n\x1a\n")
        self.assertEqual(struct.unpack(">II", data[16:24]), (64, 64))

    def test_roundel_buffer_has_rgba_pixels(self):
        self.assertEqual(len(appicon._roundel(32)), 32 * 32 * 4)

    def test_ico_directory_header_is_standard(self):
        data = appicon._ico()
        reserved, image_type, count = struct.unpack("<HHH", data[:6])
        self.assertEqual((reserved, image_type, count), (0, 1, 7))
        first_width, first_height = struct.unpack("<BB", data[6:8])
        self.assertEqual((first_width, first_height), (16, 16))
        image_offset = struct.unpack("<I", data[18:22])[0]
        self.assertEqual(data[image_offset:image_offset + 8], b"\x89PNG\r\n\x1a\n")


if __name__ == "__main__":
    unittest.main()
