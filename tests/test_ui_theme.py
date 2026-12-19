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
        self.assertEqual(set(ui_theme.THEME_NAMES), {"blue", "carbon", "system", "light", "dark", "midnight", "graphite", "ocean", "forest",
                                                     "violet", "rose", "sunset", "nord", "contrast", "sky", "mint", "sand"})
        self.assertEqual(set(ui_theme.THEME_NAMES) - {"system"}, set(ui_theme.PALETTES))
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


class EsysThemeTests(unittest.TestCase):
    def test_esys_theme_values_match_theme_js(self):
        import re
        from pathlib import Path
        root = Path(__file__).resolve().parents[1]
        sys.path.insert(0, str(root / "ocm"))
        import esys
        js = (root / "esys" / "theme.js").read_text(encoding="utf-8")
        in_js = set(re.findall(r'^    "(\w+)": \[', js, re.M))
        self.assertEqual({v for v, _ in esys.ESYS_THEMES if v}, in_js)
        self.assertEqual(esys.esys_theme_value("Dark, blue accent"), "dark_blue")
        self.assertEqual(esys.esys_theme_value("nonsense"), "")
        tools = (root / "esys" / "tools.js").read_text(encoding="utf-8")
        self.assertIn('"theme.js"', tools)
        self.assertIn("if (theme) { try { theme.tick(); } catch (eTt) {} }", tools)


class SeriesLabelTests(unittest.TestCase):
    def test_main_series_shows_vehicle_series_like_open_connection(self):
        from pathlib import Path
        root = Path(__file__).resolve().parents[1]
        sys.path.insert(0, str(root))
        import openlauncher
        self.assertEqual(openlauncher.series_label("F001"), "F001 // F01, F02, F03, F04, F07, RR4, RR5, RR6")
        self.assertEqual(openlauncher.series_label("f001"), "F001 // F01, F02, F03, F04, F07, RR4, RR5, RR6")
        self.assertEqual(openlauncher.series_code(openlauncher.series_label("G020")), "G020")
        self.assertEqual(openlauncher.series_code("F030   F30 F31"), "F030")      # older label in a config
        self.assertIn("F001", openlauncher.series_choices())

