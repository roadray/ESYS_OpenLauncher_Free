"""Regression tests for parsing modern E-Sys Java launch options."""
import os
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "ocm"))
import esys  # noqa: E402


class ParseModernJavaOptions(unittest.TestCase):
    def test_legacy_java_exe_command_is_parsed(self):
        with tempfile.TemporaryDirectory() as folder:
            os.makedirs(os.path.join(folder, "lib", "environment"))
            bat = os.path.join(folder, "E-Sys.bat")
            with open(bat, "w", encoding="latin-1") as f:
                f.write(
                    'set "CLASSPATH=lib\\*;lib\\3rd-party\\*"\n'
                    'cd /d "%~dp0lib\\environment"\n'
                    'java.exe -Xmx2048m -Djava.endorsed.dirs=lib\\endorsed '
                    '-cp "%CLASSPATH%" com.bmw.esys.gui.control.Framework\n'
                )
            spec = esys.parse_bat(folder)
            self.assertIsNotNone(spec)
            self.assertEqual(spec["source"], "E-Sys.bat")
            self.assertEqual(spec["main"], "com.bmw.esys.gui.control.Framework")
            self.assertIn("-Xmx2048m", spec["vm_options"])
            self.assertIn("-Djava.endorsed.dirs=lib\\endorsed", spec["vm_options"])
            self.assertEqual(len(spec["classpath"]), 2)
            self.assertTrue(spec["cwd"].endswith(os.path.join("lib", "environment")))

    def test_keeps_java_module_options_from_esys_bat(self):
        with tempfile.TemporaryDirectory() as folder:
            os.makedirs(os.path.join(folder, "lib", "environment"))
            bat = os.path.join(folder, "E-Sys.bat")
            with open(bat, "w", encoding="latin-1") as f:
                f.write(
                    'javaw.exe --add-opens java.base/java.lang=ALL-UNNAMED '
                    '--add-exports=java.base/sun.nio.ch=ALL-UNNAMED '
                    '--add-opens=java.base/java.util=ALL-UNNAMED '
                    '-Xmx4g -Dexample.flag=true -cp "lib/*" '
                    'com.bmw.esys.gui.control.Framework\n'
                )
            spec = esys.parse_bat(folder)
            self.assertIsNotNone(spec)
            self.assertIn("--add-opens", spec["vm_options"])
            self.assertIn("java.base/java.lang=ALL-UNNAMED", spec["vm_options"])
            self.assertIn("--add-exports=java.base/sun.nio.ch=ALL-UNNAMED", spec["vm_options"])
            self.assertIn("--add-opens=java.base/java.util=ALL-UNNAMED", spec["vm_options"])
            self.assertIn("-Xmx4g", spec["vm_options"])
            self.assertIn("-Dexample.flag=true", spec["vm_options"])
            self.assertEqual(spec["main"], "com.bmw.esys.gui.control.Framework")


if __name__ == "__main__":
    unittest.main()
