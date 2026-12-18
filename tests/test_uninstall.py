"""Help > Uninstall: what may be deleted, and the helper that deletes it after the launcher exits."""
import os
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "ocm"))
import uninstall  # noqa: E402


def fake_install(folder):
    os.makedirs(os.path.join(folder, "ocm"))
    for m in uninstall.MARKERS:
        open(os.path.join(folder, m), "w").close()
    os.makedirs(os.path.join(folder, "workspace", "logs"))
    open(os.path.join(folder, "workspace", "logs", "agent.log"), "w").close()
    open(os.path.join(folder, "config.json"), "w").close()


def fake_lnk(folder, target_dir):
    lnk = os.path.join(folder, uninstall.SHORTCUT)
    with open(lnk, "wb") as f:   # a .lnk keeps its paths as UTF-16; enough for shortcuts() to recognise it
        f.write(b"L\0\0\0" + (target_dir + "\\launcher_start.py").encode("utf-16-le"))
    return lnk


class Check(unittest.TestCase):
    def test_install_ok(self):
        with tempfile.TemporaryDirectory() as d:
            root = os.path.join(d, "ESYS_OpenLauncher_Free")
            fake_install(root)
            self.assertIsNone(uninstall.check(root))

    def test_git_clone_refused(self):
        with tempfile.TemporaryDirectory() as d:
            fake_install(d)
            os.makedirs(os.path.join(d, ".git"))
            self.assertEqual(uninstall.check(d), "git")

    def test_other_folder_refused(self):
        with tempfile.TemporaryDirectory() as d:
            open(os.path.join(d, "openlauncher.py"), "w").close()
            self.assertEqual(uninstall.check(d), "notinstall")
        self.assertEqual(uninstall.check(os.path.expanduser("~")), "notinstall")

    def test_inside(self):
        self.assertTrue(uninstall.inside(r"C:\A\B\workspace", r"C:\A\B"))
        self.assertFalse(uninstall.inside(r"C:\A\Bc\workspace", r"C:\A\B"))

    def test_only_this_installs_shortcuts(self):
        with tempfile.TemporaryDirectory() as d:
            mine, other = os.path.join(d, "desk"), os.path.join(d, "start")
            os.makedirs(mine), os.makedirs(other)
            lnk = fake_lnk(mine, r"C:\Users\me\AppData\Local\ESYS_OpenLauncher_Free")
            fake_lnk(other, r"D:\Other\ESYS_OpenLauncher_Free")
            self.assertEqual(uninstall.shortcuts(r"C:\Users\me\AppData\Local\ESYS_OpenLauncher_Free", [mine, other]),
                             [lnk])


@unittest.skipUnless(os.name == "nt", "Windows PowerShell helper")
class EndToEnd(unittest.TestCase):
    def test_deletes_folder_and_shortcut_after_process_exits(self):
        with tempfile.TemporaryDirectory() as d:
            root = os.path.join(d, "Ins tall 설치")          # spaces and non-ASCII in the path
            fake_install(root)
            desk = os.path.join(d, "Desktop")
            os.makedirs(desk)
            lnk = fake_lnk(desk, root)
            keep = os.path.join(d, "keep.txt")
            open(keep, "w").close()
            waiter = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(2)"])
            helper = uninstall.start(root, [lnk], waiter.pid, "t", "done", "fail", quiet=True)
            time.sleep(1)
            self.assertTrue(os.path.isdir(root), "deleted before the launcher process exited")
            waiter.wait()
            helper.wait(timeout=60)
            self.assertFalse(os.path.exists(root))
            self.assertFalse(os.path.exists(lnk))
            self.assertTrue(os.path.exists(keep))


if __name__ == "__main__":
    unittest.main()
