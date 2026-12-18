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
        for lang in ("ko", "en"):
            self.assertRegex(text, r"\n    %s = @\{" % lang)

    def test_bat_relaunches_minimized_except_ci_and_updates(self):
        text = read(BAT).decode("utf-8")
        relaunch = text.index('start "ESYS Open Launcher Setup" /min')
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
