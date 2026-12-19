"""The Windows EXE stands in for python.exe (launcher_start.py) and works offline (installer/exe_prepare.py)."""
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "ocm"))
import launcher_start  # noqa: E402
import updater  # noqa: E402


class SplitArgs(unittest.TestCase):
    def test_python_flags_before_the_script_are_dropped(self):
        self.assertEqual(launcher_start.split_args(["-u", "C:\\x\\ocm\\runtime_defs.py", "--prepare"]),
                         ("C:\\x\\ocm\\runtime_defs.py", ["--prepare"]))
        self.assertEqual(launcher_start.split_args(["-X", "utf8", "-u", "tool.py"]), ("tool.py", []))
        self.assertEqual(launcher_start.split_args(["-Wignore", "a.pyw", "1"]), ("a.pyw", ["1"]))

    def test_no_script_means_the_launcher_window(self):
        self.assertEqual(launcher_start.split_args([]), (None, []))
        self.assertEqual(launcher_start.split_args(["--self-test"]), (None, ["--self-test"]))


class RunScript(unittest.TestCase):
    def test_runs_a_tool_like_python_with_its_arguments_and_exit_code(self):
        with tempfile.TemporaryDirectory() as d:
            tool = os.path.join(d, "tool.py")
            Path(tool).write_text("import sys\nprint('args', sys.argv[1:])\nsys.exit(3)\n", encoding="utf-8")
            code = ("import sys; sys.path.insert(0, sys.argv[1]); sys.argv = ['exe'] + sys.argv[2:]; import launcher_start as L; "
                    "raise SystemExit(L.main())")
            r = subprocess.run([sys.executable, "-c", code, str(ROOT), "-u", tool, "a", "b"],
                               capture_output=True, text=True, timeout=60)
            self.assertEqual(r.returncode, 3, r.stderr)
            self.assertIn("args ['a', 'b']", r.stdout)


class ExeUpdates(unittest.TestCase):
    def test_the_exe_does_not_update_itself(self):
        with mock.patch.object(sys, "frozen", True, create=True):
            self.assertIn("EXE", updater.launcher_blocker({}))


class Builder(unittest.TestCase):
    def test_builder_bundles_nashorn_and_the_module_list(self):
        ps = (ROOT / "installer" / "Build-EXE.ps1").read_text(encoding="utf-8")
        self.assertIn("exe_prepare.py", ps)
        self.assertIn("lib\\nashorn", ps)
        self.assertIn("--hidden-import', $module", ps)
        self.assertIn("openlauncher.py", ps)
        self.assertNotIn("--collect-submodules', 'ocm'", ps)   # ocm loads from plain files, like a source install
        self.assertIn("def load_launcher", (ROOT / "launcher_start.py").read_text(encoding="utf-8"))


class SetupProgram(unittest.TestCase):
    """installer/setup_gui.py: reinstalling replaces the program files and keeps settings, names and workspace."""

    def test_reinstall_keeps_settings_and_workspace(self):
        import zipfile
        sys.path.insert(0, str(ROOT / "installer"))
        import setup_gui as S
        with tempfile.TemporaryDirectory() as d:
            payload = os.path.join(d, "payload.zip")
            with zipfile.ZipFile(payload, "w") as z:      # backslashes, as Windows PowerShell 5 writes them
                z.writestr("ESYS_OpenLauncher_Free\\ESYS_OpenLauncher_Free.exe", b"exe")
                z.writestr("ESYS_OpenLauncher_Free\\_internal\\ocm\\config.py", b"new")
                z.writestr("ESYS_OpenLauncher_Free\\_internal\\config.json", b"{}")
            target = os.path.join(d, "app")
            with mock.patch.object(S, "HERE", d):
                S.extract(target, lambda f: None)
                self.assertTrue(S.is_install(target))
                open(os.path.join(target, "_internal", "config.json"), "w").write('{"mine": 1}')
                os.makedirs(os.path.join(target, "_internal", "workspace"))
                open(os.path.join(target, "_internal", "workspace", "a.txt"), "w").write("x")
                open(os.path.join(target, "_internal", "old.py"), "w").write("old")
                S.clear_old(target)
                S.extract(target, lambda f: None)
            self.assertEqual(open(os.path.join(target, "_internal", "config.json")).read(), '{"mine": 1}')
            self.assertTrue(os.path.isfile(os.path.join(target, "_internal", "workspace", "a.txt")))
            self.assertFalse(os.path.exists(os.path.join(target, "_internal", "old.py")))
            self.assertTrue(os.path.isfile(os.path.join(target, "_internal", "ocm", "config.py")))
            self.assertIsNone(S.folder_problem(target))
            self.assertIsNone(S.folder_problem(os.path.join(d, "new")))
            self.assertEqual(S.folder_problem(d), "not_empty")   # someone else's folder: never cleared

    def test_setup_compares_versions_for_update(self):
        sys.path.insert(0, str(ROOT / "installer"))
        import setup_gui as S
        self.assertGreater(S.version_key("v0.9.10"), S.version_key("0.9.9"))
        self.assertEqual(S.version_key("v0.9.5"), S.version_key("0.9.5"))
        self.assertLess(S.version_key(""), S.version_key("0.0.1"))
        src = (ROOT / "installer" / "setup_gui.py").read_text(encoding="utf-8")
        for value in ("InstallDate", "EstimatedSize", "Publisher", "DisplayIcon", "--uninstall"):
            self.assertIn(value, src)          # what Programs and Features shows, and its Uninstall

    def test_every_setup_text_has_eight_languages(self):
        sys.path.insert(0, str(ROOT / "installer"))
        import setup_gui as S
        for key, row in S.T.items():
            self.assertEqual(len(row), 8, key)


if __name__ == "__main__":
    unittest.main()
