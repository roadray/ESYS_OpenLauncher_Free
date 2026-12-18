"""psdz-wizard.jar (E-Sys's own SpeicherInfo / storage info) is put back on E-Sys's classpath when E-Sys.bat lacks it."""
import os
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "ocm"))
import esys  # noqa: E402


def make_esys(folder, bat_classpath, with_jar=True):
    env = os.path.join(folder, "lib", "environment")
    os.makedirs(env)
    if with_jar:
        open(os.path.join(env, "psdz-wizard.jar"), "wb").close()
    with open(os.path.join(folder, "E-Sys.bat"), "w", encoding="latin-1") as f:
        f.write('set SP=%~dp0lib\n'
                f'set CLASSPATH={bat_classpath}\n'
                'cd /d "%~dp0lib\\environment"\n'
                'javaw.exe -Xmx2048m -cp "%CLASSPATH%" com.bmw.esys.gui.control.Framework\n')
    return os.path.join(env, "psdz-wizard.jar")


class WizardClasspath(unittest.TestCase):
    def test_added_when_bat_lacks_it(self):         # E-Sys 3.34 / 3.36
        with tempfile.TemporaryDirectory() as d:
            jar = make_esys(d, "%SP%\\esysGui.jar;%SP%\\3rd-party\\*")
            spec = esys.parse_bat(d)
            self.assertEqual(os.path.normcase(spec["sp"]), os.path.normcase(os.path.join(d, "lib")))
            add, found = esys.wizard_classpath(d, spec)
            self.assertTrue(found)
            self.assertEqual([os.path.normcase(p) for p in add], [os.path.normcase(jar)])

    def test_not_added_twice(self):                 # E-Sys 3.31: already in E-Sys.bat
        with tempfile.TemporaryDirectory() as d:
            make_esys(d, "%SP%\\esysGui.jar;%SP%\\environment\\psdz-wizard.jar")
            self.assertEqual(esys.wizard_classpath(d, esys.parse_bat(d)), ([], True))

    def test_folder_wildcard_counts(self):          # lib\environment\* already loads it
        with tempfile.TemporaryDirectory() as d:
            make_esys(d, "%SP%\\environment\\*")
            self.assertEqual(esys.wizard_classpath(d, esys.parse_bat(d)), ([], True))

    def test_no_jar(self):
        with tempfile.TemporaryDirectory() as d:
            make_esys(d, "%SP%\\esysGui.jar", with_jar=False)
            self.assertEqual(esys.wizard_classpath(d, esys.parse_bat(d)), ([], False))

    def test_builtin_recipe(self):
        with tempfile.TemporaryDirectory() as d:
            make_esys(d, "x")
            self.assertEqual(esys.wizard_classpath(d, esys.builtin_spec(d)), ([], True))


if __name__ == "__main__":
    unittest.main()
