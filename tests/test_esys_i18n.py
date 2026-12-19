"""The ESYS_OpenLauncher_Free tools inside E-Sys (Compare NCD, FA Helper, DTC, tool names, FA tree right-click item)
follow the launcher's UI language (esys/i18n.js)."""
import glob
import os
import subprocess
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def _java_and_nashorn():
    java = None
    for pattern in (r"C:\EC-Apps\E-Sys*\jre\bin\java.exe",):
        found = sorted(glob.glob(pattern))
        if found:
            java = found[-1]
    lib = Path(os.environ.get("LOCALAPPDATA", "")) / "ESYS_OpenLauncher_Free" / "workspace" / "lib" / "nashorn"
    jars = sorted(str(p) for p in lib.glob("*.jar")) if lib.is_dir() else []
    return java, jars


class ToolsFollowLauncherLanguage(unittest.TestCase):
    def test_every_tool_uses_the_translator(self):
        tools = (ROOT / "esys" / "tools.js").read_text(encoding="utf-8")
        dtc = (ROOT / "esys" / "dtc.js").read_text(encoding="utf-8")
        fa = (ROOT / "esys" / "fahelper.js").read_text(encoding="utf-8")
        agent = (ROOT / "esys" / "agent.js").read_text(encoding="utf-8")
        self.assertIn('"i18n.js"', tools)
        self.assertIn("try { I.tick(); } catch (eI) {}", tools)            # follows a change in the launcher
        self.assertIn("i18n: I, esysVersion: ESYS_VER", tools)
        self.assertIn("dataDir: dtcData, i18n: I", tools)
        self.assertIn('I.title(top, "Compare Net Coding Data (ESYS_OpenLauncher_Free)");', tools)
        self.assertIn("var I = h.i18n || null;", dtc)
        self.assertIn("var I = h.i18n || null;", fa)
        self.assertIn('System.getProperties().get("ocm.i18n")', agent)
        self.assertIn('var FA_MENU_VERSION = "4";', agent)
        # nothing left that puts up fixed English on these screens
        for js in (dtc, fa):
            self.assertNotIn("status.setText(\"", js)

    def test_screens_change_language_in_e_sys_java(self):
        java, jars = _java_and_nashorn()
        if not java or not jars:
            self.skipTest("E-Sys's Java or the launcher's Nashorn isn't on this PC")
        out = subprocess.run([java, "-Djava.awt.headless=true", "-Dfile.encoding=UTF-8", "-cp", os.pathsep.join(jars),
                              "org.openjdk.nashorn.tools.Shell", str(ROOT / "tests" / "esys_i18n_check.js"), "--", str(ROOT)],
                             capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=240)
        self.assertEqual(out.stdout.strip().splitlines()[-1:] or [""], ["OK"], out.stdout + out.stderr)


if __name__ == "__main__":
    unittest.main()
