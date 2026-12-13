"""Regression tests for the ESYS_OpenLauncher_Free appearance themes."""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(__file__)), "ocm"))
import ui_theme


class ThemeTests(unittest.TestCase):
    def test_all_themes_have_complete_palette(self):
        required = {"bg", "side", "card", "card2", "border", "text", "muted", "faint",
                    "accent", "accent_hi", "accent_lo", "ok", "warn", "bad", "log"}
        self.assertEqual(set(ui_theme.THEME_NAMES), {"system", "light", "dark", "midnight", "graphite", "ocean"})
        for name in ("light", "dark", "midnight", "graphite", "ocean"):
            with self.subTest(theme=name):
                self.assertEqual(set(ui_theme.PALETTES[name]), required)
                self.assertTrue(all(value.startswith("#") for value in ui_theme.PALETTES[name].values()))

    def test_theme_resolution(self):
        self.assertEqual(ui_theme.resolve_theme("dark"), "dark")
        self.assertEqual(ui_theme.resolve_theme("light"), "light")
        self.assertEqual(ui_theme.resolve_theme("midnight"), "midnight")
        self.assertEqual(ui_theme.resolve_theme("graphite"), "graphite")
        self.assertEqual(ui_theme.resolve_theme("ocean"), "ocean")
        self.assertIn(ui_theme.resolve_theme("system"), ("light", "dark"))
        self.assertEqual(ui_theme.resolve_theme("unknown-theme"), "dark")


if __name__ == "__main__":
    unittest.main()
