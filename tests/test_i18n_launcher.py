"""Launcher window texts translate in every UI language (ocm/i18n_launcher.py)."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "ocm"))
import esys  # noqa: E402
import i18n  # noqa: E402
import i18n_launcher as L  # noqa: E402


class LauncherTexts(unittest.TestCase):
    def tearDown(self):
        i18n.set_language("ko")

    def test_every_row_has_every_language(self):
        for table in (L.TABLE,):
            for row in table:
                self.assertEqual(len(row), 1 + len(L.LANGS), row[0])
                self.assertTrue(all(isinstance(x, str) and x.strip() for x in row), row[0])
        for rx, texts in L.PATTERNS + L.FRAGMENTS:
            self.assertEqual(len(texts), len(L.LANGS), rx)

    def test_settings_help_capitalised_on_screen(self):
        # Settings shows "Shortens ..." for the key "shortens ..." (issue: it stayed English)
        for lang in L.LANGS:
            i18n.set_language(lang)
            shown = i18n.tr("Shortens value labels to what matters for this vehicle class")
            self.assertNotIn("Shortens value labels", shown, lang)

    def test_symbol_prefix_multiline_and_numbers(self):
        i18n.set_language("ko")
        self.assertEqual(i18n.tr("\u2302   Home"), "\u2302   홈")
        self.assertEqual(i18n.tr("\u25be  Launch options"), "\u25be  실행 옵션")
        self.assertEqual(i18n.tr("Installed\nLast installed/updated: Not recorded"),
                         "설치됨\n마지막 설치/업데이트: 기록 없음")
        self.assertEqual(i18n.tr("1,234 CAFDs"), "CAFD 1,234개")
        self.assertEqual(i18n.tr("Off: Name Injection, Clean boot"), "꺼짐: 이름 주입, 클린 실행")
        i18n.set_language("de")
        self.assertEqual(i18n.tr("Start E-Sys.bat as-is, without launcher features"),
                         "Startet E-Sys.bat unverändert, ohne Launcher-Funktionen")

    def test_english_unchanged(self):
        i18n.set_language("en")
        self.assertEqual(i18n.tr("\u2302   Home"), "\u2302   Home")

    def test_translated_dropdown_labels_save_the_right_value(self):
        for lang in L.LANGS:
            i18n.set_language(lang)
            self.assertEqual(esys.esys_language_value(i18n.tr("German (Deutsch)")), "de", lang)
            self.assertEqual(esys.esys_language_value(i18n.tr("English")), "en", lang)
            self.assertEqual(esys.ui_scale_value(i18n.tr("Auto (Windows display)")), "", lang)
            self.assertEqual(esys.ui_scale_value(i18n.tr("1 - no scaling")), "1", lang)


if __name__ == "__main__":
    unittest.main()
