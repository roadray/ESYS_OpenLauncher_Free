"""Smoke tests for the generated ESYS launcher icon assets."""
import os
import struct
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "ocm"))
import appicon  # noqa: E402


class ESYSIcon(unittest.TestCase):
    def test_png_has_valid_signature_and_dimensions(self):
        data = appicon._png(64)
        self.assertEqual(data[:8], b"\x89PNG\r\n\x1a\n")
        self.assertEqual(struct.unpack(">II", data[16:24]), (64, 64))

    def test_monogram_buffer_has_rgba_pixels(self):
        self.assertEqual(len(appicon._monogram(32)), 32 * 32 * 4)

    def test_ico_directory_header_is_standard(self):
        data = appicon._ico()
        reserved, image_type, count = struct.unpack("<HHH", data[:6])
        self.assertEqual((reserved, image_type, count), (0, 1, 7))
        first_width, first_height = struct.unpack("<BB", data[6:8])
        self.assertEqual((first_width, first_height), (16, 16))
        image_offset = struct.unpack("<I", data[18:22])[0]
        self.assertEqual(data[image_offset:image_offset + 8], b"\x89PNG\r\n\x1a\n")

    @unittest.skipUnless(sys.platform == "win32", "Windows taskbar icon")
    def test_window_gets_its_own_icon_for_the_taskbar(self):
        # Tk alone leaves WM_GETICON empty, and the taskbar then shows pythonw.exe's Python icon
        try:
            import ctypes
            import tkinter as tk
            root = tk.Tk()
        except Exception as e:  # noqa: BLE001 - no display
            self.skipTest(str(e))
        try:
            root.withdraw()
            appicon.ensure_esys_assets()
            root.update_idletasks()
            self.assertTrue(appicon.set_window_icon(root))
            u = ctypes.windll.user32
            u.SendMessageW.restype = ctypes.c_ssize_t
            u.SendMessageW.argtypes = [ctypes.c_void_p, ctypes.c_uint, ctypes.c_size_t, ctypes.c_void_p]
            hwnd = int(root.wm_frame(), 16)
            self.assertTrue(u.SendMessageW(hwnd, 0x7F, 1, None))   # WM_GETICON ICON_BIG
            self.assertTrue(u.SendMessageW(hwnd, 0x7F, 0, None))   # ICON_SMALL
        finally:
            root.destroy()


if __name__ == "__main__":
    unittest.main()
