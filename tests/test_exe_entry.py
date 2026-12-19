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


if __name__ == "__main__":
    unittest.main()
