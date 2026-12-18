"""The installer shows a window (WinForms) instead of a console, but stays a console installer in CI."""
import os
import re
import shutil
import subprocess
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PS1 = os.path.join(ROOT, "installer", "ESYS_OpenLauncher_Free-Setup.ps1")
BAT = os.path.join(ROOT, "installer", "ESYS_OpenLauncher_Free-Setup.bat")
ROOT_BAT = os.path.join(ROOT, "ESYS_OpenLauncher_Free-Setup.bat")


def read(path):
    with open(path, "rb") as f:
        return f.read()


class SetupWindow(unittest.TestCase):
    def test_ps1_keeps_utf8_bom(self):            # Windows PowerShell 5.1 needs it for the Korean texts
        self.assertTrue(read(PS1).startswith(b"\xef\xbb\xbf"))

    def test_ps1_has_window_and_console_fallback(self):
        text = read(PS1).decode("utf-8-sig")
        self.assertIn("System.Windows.Forms", text)
        for guard in ("OCM_SETUP_NOGUI", "GITHUB_ACTIONS", "UserInteractive"):
            self.assertIn(guard, text)
        self.assertNotIn("GetNewClosure", text)  # closures lose the script's functions and $script: state

    def test_every_text_has_all_languages(self):
        """Each window/log text has a column per launcher language, and every text the script uses exists."""
        text = read(PS1).decode("utf-8-sig").replace("\r\n", "\n")
        langs = re.search(r"\$Langs = @\(([^)]*)\)", text).group(1)
        self.assertEqual(re.findall(r"'(\w+)'", langs), ["en", "ko", "ja", "zh", "es", "fr", "ru", "de"])
        rows = dict(re.findall(r"(?m)^    (\w+) = @\((.*)\)$", text))
        self.assertGreater(len(rows), 60)
        for key, cols in rows.items():
            n = len(re.findall(r"'(?:[^']|'')*'|\"[^\"]*\"", cols))
            self.assertEqual(n, 1 if key == "PyFound" else 8, key)
        used = {k for k in re.findall(r"\bL '(\w+)'", text)}
        self.assertEqual(used - set(rows), set())
        self.assertIn("GetUserDefaultUILanguage", text)       # the Windows display language, also after chcp 65001
        self.assertIn("Hide-ConsoleWindow", text)
        self.assertIn("$SetupVersion = 'v", text)              # the window shows the setup version

    def test_bat_hides_its_console_except_ci_and_updates(self):
        text = read(BAT).decode("utf-8")
        self.assertNotIn("/min", text)
        relaunch = text.index("ShowWindow([OcmSetup.Con]::GetConsoleWindow(), 0)")
        for guard in ("OCM_SETUP_NOGUI", "GITHUB_ACTIONS", "%CI%", "OCM_SETUP_MIN"):
            self.assertLess(text.index(guard), relaunch)
        self.assertEqual(len(re.findall(r"(?m)^:CONSOLE_READY\s*$", text)), 1)
        self.assertEqual(len(re.findall(r"(?m)^:FAILED_CONSOLE\s*$", text)), 1)

    def test_both_setup_bats_are_the_same(self):
        self.assertEqual(read(BAT), read(ROOT_BAT))

    @unittest.skipUnless(os.name == "nt" and shutil.which("powershell"), "Windows PowerShell only")
    def test_ps1_parses(self):
        ps = ("$t=$null;$e=$null;[void][System.Management.Automation.Language.Parser]::ParseFile($env:OCM_T_PS1,"
              "[ref]$t,[ref]$e);if($e.Count){$e|%{$_.ToString()};exit 1}")
        r = subprocess.run(["powershell", "-NoProfile", "-NonInteractive", "-Command", ps], capture_output=True,
                           text=True, env=dict(os.environ, OCM_T_PS1=PS1), timeout=120)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)


if __name__ == "__main__":
    unittest.main()
