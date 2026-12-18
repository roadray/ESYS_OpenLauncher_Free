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


class LauncherStartScreens(unittest.TestCase):
    def read(self, *parts):
        with open(os.path.join(ROOT, *parts), encoding="utf-8") as f:
            return f.read()

    def test_esys_start_screen_is_loaded_before_anything_else(self):
        boot = self.read("esys", "bootstrap.js")
        self.assertLess(boot.index('"splash.js"'), boot.index('load(String(System.getProperty("ocm.agent")))'))
        self.assertIn('closeSplash("E-Sys failed")', boot)

    def test_esys_start_screen_takes_java_splash_away_from_e_sys(self):
        js = self.read("esys", "splash.js")
        # Framework.main skips its own drawing when there's no splash screen
        self.assertIn("var js = Awt.SplashScreen.getSplashScreen(); if (js) js.close();", js)
        self.assertIn('/^(ESYS_OpenLauncher_Free )?E-Sys \\d/.test(', js)
        self.assertIn('g["drawString(java.lang.String,float,float)"](s, x, y);', js)

    def test_still_picture_name_matches_between_launcher_and_e_sys(self):
        import esys
        js = self.read("esys", "splash.js")
        self.assertIn('var DESIGN = "%s";' % esys.SPLASH_DESIGN, js)
        self.assertIn('"branding\\\\esys_splash_" + DESIGN + "_"', js)
        import tempfile
        shipped = os.path.join(ROOT, "assets", "esys_splash_%s.png" % esys.SPLASH_DESIGN)
        self.assertTrue(os.path.isfile(shipped), "the launcher ships a start picture for a first start")
        with tempfile.TemporaryDirectory() as ws:
            # first start (nothing saved yet): the shipped picture, never E-Sys's own
            self.assertEqual(esys.launcher_splash(ws, "26.10.01"), shipped)
            os.makedirs(os.path.join(ws, "branding"))
            path = os.path.join(ws, "branding", "esys_splash_%s_26.10.01.png" % esys.SPLASH_DESIGN)
            open(path, "wb").close()
            self.assertEqual(esys.launcher_splash(ws, "26.10.01"), path)
        self.assertIn("splash = launcher_splash(p.workspace, esys_version(d)) or splash_image(spec, d)",
                      self.read("ocm", "esys.py"))

    def test_launcher_start_screen_builds_and_closes(self):
        import appicon
        for lang in ("ko", "en", "de"):
            self.assertEqual(len(appicon.SPLASH_TEXTS[lang][1]), 3)
        try:
            import tkinter as tk
            root = tk.Tk()
        except Exception as e:  # noqa: BLE001 - no display
            self.skipTest(str(e))
        try:
            root.withdraw()
            sp = appicon.show_splash(root, duration=50)
            root.after(600, root.quit)
            root.mainloop()
            self.assertFalse(sp.winfo_exists())
        finally:
            root.destroy()

    def test_buttons_are_rounded_images_that_survive_a_theme_reapply(self):
        import ui_theme
        png = ui_theme._rounded_png(20, 6, "#112233", "#445566")
        self.assertEqual(png[:8], b"\x89PNG\r\n\x1a\n")
        try:
            import tkinter as tk
            from tkinter import ttk
            root = tk.Tk()
        except Exception as e:  # noqa: BLE001 - no display
            self.skipTest(str(e))
        try:
            root.withdraw()
            ui_theme.apply(root, "ocean")
            first = dict(root._esys_button_imgs)
            ui_theme.apply(root, "ocean")      # settings saved: same theme again, same images kept
            self.assertEqual(first, root._esys_button_imgs)
            st = ttk.Style(root)
            for style, _, _ in ui_theme.BUTTON_LOOKS:
                self.assertIn("round.ocean", str(st.layout(style)))
                self.assertEqual(st.lookup(style, "background"), ui_theme.C["card"])
            ui_theme.apply(root, "carbon")     # theme change: its own images
            self.assertIn(("carbon", "Hero.TButton"), root._esys_button_imgs)
        finally:
            root.destroy()

    def test_old_starting_window_is_gone(self):
        self.assertNotIn("_show_esys_starting", self.read("openlauncher.py"))


if __name__ == "__main__":
    unittest.main()
