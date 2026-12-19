"""One launcher at a time (ocm/single_instance.py)."""
import os
import subprocess
import sys
import time
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "ocm"))
import single_instance  # noqa: E402

HOLD = ("import sys, time; sys.path.insert(0, sys.argv[1]); import single_instance as s; "
        "print('held' if s.acquire(wait=0) else 'busy', flush=True); time.sleep(float(sys.argv[2]))")


@unittest.skipUnless(sys.platform == "win32", "Windows named mutex")
class SingleInstance(unittest.TestCase):
    def setUp(self):
        single_instance.MUTEX_NAME = "Local\\ESYS_OpenLauncher_Free.Test.%d" % os.getpid()
        self.env = dict(os.environ)

    def _holder(self, seconds):
        code = HOLD.replace("import single_instance as s; ",
                            "import single_instance as s; s.MUTEX_NAME = %r; " % single_instance.MUTEX_NAME)
        p = subprocess.Popen([sys.executable, "-c", code, str(ROOT / "ocm"), str(seconds)],
                             stdout=subprocess.PIPE, text=True)
        self.assertEqual(p.stdout.readline().strip(), "held")
        return p

    def test_second_start_is_refused_while_the_first_runs(self):
        p = self._holder(30)
        try:
            self.assertFalse(single_instance.acquire(wait=0))
        finally:
            p.kill()
            p.wait()

    def test_start_is_allowed_once_the_first_has_closed(self):
        p = self._holder(1)
        t = time.monotonic()
        self.assertTrue(single_instance.acquire(wait=10))   # a restart waits for the old window to close
        self.assertLess(time.monotonic() - t, 10)
        p.wait()

    def test_every_entry_point_goes_through_the_check(self):
        start = (ROOT / "launcher_start.py").read_text(encoding="utf-8")
        main = (ROOT / "openlauncher.py").read_text(encoding="utf-8")
        self.assertIn("return load_launcher().run()", start)
        self.assertIn("if not single_instance.acquire():", main)
        self.assertIn("single_instance.RESTART_ENV", main)


if __name__ == "__main__":
    unittest.main()
