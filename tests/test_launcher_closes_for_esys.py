"""Start E-Sys: the launcher hides at once and closes when E-Sys's process is started; back only if it couldn't start."""
import os
import sys
import unittest
from unittest.mock import patch

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "ocm"))
import openlauncher  # noqa: E402


class FakeLauncher:
    """Stands in for the launcher window: records what start_esys does, runs queued UI calls at once."""
    def __init__(self):
        self.cfg = {"esys_dir": "x"}
        self.calls = []
        self.q = self

    def put(self, item):
        if callable(item):
            item()

    def save(self, quiet=False):
        pass

    def withdraw(self):
        self.calls.append("withdraw")

    def deiconify(self):
        self.calls.append("deiconify")

    def lift(self):
        pass

    def destroy(self):
        self.calls.append("destroy")

    def write(self, text):
        self.calls.append(text)

    class _Btn:
        def state(self, s):
            pass
    btn_esys = _Btn()

    _close_for_esys = openlauncher.OpenLauncher._close_for_esys
    _esys_not_started = openlauncher.OpenLauncher._esys_not_started


class SyncThread:
    def __init__(self, target, daemon=None):
        self.target = target

    def start(self):
        self.target()


def start(fake, launch, clean=False):
    with patch.object(openlauncher, "esys_running", lambda: False), \
            patch.object(openlauncher.esys, "check_esys", lambda cfg: None), \
            patch.object(openlauncher.esys, "option", lambda cfg, k: clean if k == "launch_clean" else False), \
            patch.object(openlauncher.esys, "launch", launch), \
            patch.object(openlauncher.esys, "launch_clean", launch), \
            patch.object(openlauncher.threading, "Thread", SyncThread), \
            patch.object(openlauncher.messagebox, "showerror", lambda *a: fake.calls.append("error")):
        openlauncher.OpenLauncher.start_esys(fake)


class LauncherClosesForESys(unittest.TestCase):
    def test_hides_at_once_and_closes_when_e_sys_is_started(self):
        fake = FakeLauncher()
        start(fake, lambda cfg: object())
        self.assertEqual(fake.calls, ["withdraw", "destroy"])

    def test_clean_boot_closes_too(self):
        fake = FakeLauncher()
        start(fake, lambda cfg: object(), clean=True)
        self.assertEqual(fake.calls, ["withdraw", "destroy"])

    def test_comes_back_when_e_sys_could_not_start(self):
        def fail(cfg):
            raise SystemExit("E-Sys.bat not found")
        fake = FakeLauncher()
        start(fake, fail)
        self.assertNotIn("destroy", fake.calls)
        self.assertIn("deiconify", fake.calls)
        self.assertIn("FAILED: E-Sys.bat not found", fake.calls)


class ESysWindowIcon(unittest.TestCase):
    def test_agent_gives_launcher_started_e_sys_the_launcher_icon(self):
        with open(os.path.join(ROOT, "esys", "agent.js"), encoding="utf-8") as f:
            js = f.read()
        self.assertIn('new File(root, "assets\\\\openlauncher.png")', js)
        # only the E-Sys this launcher started (its title carries the prefix); put back if E-Sys sets its own
        self.assertIn('indexOf(TITLE_PREFIX + "E-Sys") !== 0) continue;', js)
        self.assertIn("if (f.getIconImages().equals(icons)) continue;", js)
        self.assertIn("try { markIcon(); }", js)


if __name__ == "__main__":
    unittest.main()
