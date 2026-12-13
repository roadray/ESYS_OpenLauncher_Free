"""Java runtime selection for E-Sys launchers (built-in vs standalone Nashorn)."""
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "ocm"))
import esys  # noqa: E402


class JavaRuntimeSelection(unittest.TestCase):
    def test_java_8_uses_builtin_nashorn(self):
        with patch.object(esys, "java_major", return_value=8):
            self.assertEqual(esys.js_shell("unused"), "jdk.nashorn.tools.Shell")

    def test_java_11_uses_builtin_nashorn(self):
        with patch.object(esys, "java_major", return_value=11):
            self.assertEqual(esys.js_shell("unused"), "jdk.nashorn.tools.Shell")

    def test_java_17_uses_standalone_nashorn(self):
        with patch.object(esys, "java_major", return_value=17):
            self.assertEqual(esys.js_shell("unused"), "org.openjdk.nashorn.tools.Shell")

    def test_legacy_runtime_does_not_add_external_jars(self):
        with patch.object(esys, "java_major", return_value=11):
            self.assertEqual(esys.standalone_nashorn_classpath("unused"), [])

    def test_e_sys_26_10_line_is_enabled_for_tools(self):
        self.assertIn("26.10.", esys.TESTED_ESYS)

    def test_java17_tool_loader_has_startup_retry_and_engine_fallback(self):
        root = Path(__file__).resolve().parents[1]
        tools = (root / "esys" / "tools.js").read_text(encoding="utf-8")
        agent = (root / "esys" / "agent.js").read_text(encoding="utf-8")
        self.assertIn('"25.,26.10."', tools)
        self.assertIn("waiting for E-Sys OutlookBarPanel", tools)
        self.assertIn("NashornScriptEngineFactory", agent)



if __name__ == "__main__":
    unittest.main()
