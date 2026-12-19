"""Regression tests for E-Sys 26.x / Java 17 compatibility."""
import sys
import tempfile
import os
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "ocm"))
import esys  # noqa: E402


class Java17Gate(unittest.TestCase):
    def test_java_11_does_not_need_experimental_switch(self):
        with patch.object(esys, "java_major", return_value=11):
            self.assertEqual(esys.check_java("unused", {"experimental_java17": False}), 11)

    def test_java_17_auto_enables_for_existing_config(self):
        cfg = {"experimental_java17": False}
        with patch.object(esys, "java_major", return_value=17), \
             patch.object(esys, "esys_version", return_value="26.10.01"), \
             patch.object(esys, "ensure_nashorn") as ensure, \
             patch.object(esys.config, "save") as save:
            self.assertEqual(esys.check_java("unused", cfg, out=lambda _m: None), 17)
        self.assertTrue(cfg["experimental_java17"])
        save.assert_called_once_with(cfg)
        ensure.assert_called_once()

    def test_java_17_uses_standalone_nashorn_when_enabled(self):
        with patch.object(esys, "java_major", return_value=17), \
             patch.object(esys, "ensure_nashorn") as ensure:
            self.assertEqual(esys.check_java("unused", {"experimental_java17": True}), 17)
        ensure.assert_called_once()

    def test_script_runner_uses_standalone_nashorn_for_java17(self):
        jars = [r"C:\\runtime\\nashorn-core-15.7.jar"]
        with patch.object(esys, "java_major", return_value=17), \
             patch.object(esys, "nashorn_jars", return_value=jars):
            shell, cp = esys.script_runner("unused")
        self.assertEqual(shell, esys.STANDALONE_SHELL)
        self.assertEqual(cp, jars)


class ESysDisplayScaling(unittest.TestCase):
    def test_default_uses_windows_swt_hidpi_and_tracks_monitor_changes(self):
        opts = esys.vm_options({"esys_ui_scale": ""}, {"vm_options": ["-Xmx4g", "-Dswt.autoScale=false"]})
        self.assertIn("-Dswt.autoScale=quarter", opts)
        self.assertIn("-Dswt.autoScale.updateOnRuntime=true", opts)
        self.assertNotIn("-Dswt.autoScale=false", opts)

    def test_fixed_scale_overrides_swt_and_java2d(self):
        opts = esys.vm_options(
            {"esys_ui_scale": "1.5"},
            {"vm_options": ["-Xmx4g", "-Dswt.autoScale=integer", "-Dsun.java2d.uiScale=1"]},
        )
        self.assertIn("-Dswt.autoScale=150", opts)
        self.assertIn("-Dsun.java2d.uiScale=1.5", opts)
        self.assertIn("-Dsun.java2d.uiScale.enabled=true", opts)
        self.assertNotIn("-Dswt.autoScale=integer", opts)
        self.assertNotIn("-Dswt.autoScale.updateOnRuntime=true", opts)

    def test_empty_scale_label_is_automatic(self):
        self.assertEqual(esys.ui_scale_label(""), "Auto (Windows display)")


class CheatSheetLocalization(unittest.TestCase):
    def test_launcher_language_is_passed_to_e_sys(self):
        root = Path(__file__).resolve().parents[1]
        launch = (root / "ocm" / "esys.py").read_text(encoding="utf-8")
        tools = (root / "esys" / "tools.js").read_text(encoding="utf-8")
        cheat = (root / "esys" / "cheatsheet.js").read_text(encoding="utf-8")
        self.assertIn('-Docm.uiLanguage={cfg.get(\'ui_language\', \'ko\')}', launch)
        self.assertIn('uiLanguage: String(System.getProperty("ocm.uiLanguage") || "ko")', tools)
        self.assertIn('var LANG = String(h.uiLanguage || "ko").toLowerCase()', cheat)
        # Translation packs are initialized before tr()/KEYS; they must not call tr() during construction.
        self.assertNotIn('tr("Save and code in E-Sys as usual.")', cheat)

    def test_cheat_sheet_supports_multi_entry_selection_and_apply(self):
        root = Path(__file__).resolve().parents[1]
        cheat = (root / "esys" / "cheatsheet.js").read_text(encoding="utf-8")
        self.assertIn("Sw.ListSelectionModel.MULTIPLE_INTERVAL_SELECTION", cheat)
        self.assertIn("codeTable.getSelectedRows()", cheat)
        self.assertIn("state.selected = selected", cheat)
        self.assertIn("entries.forEach(function (entry)", cheat)
        self.assertIn("entry.results.forEach(function (r)", cheat)

    def test_storage_info_branch_leaves_every_child_list_when_hidden(self):
        root = Path(__file__).resolve().parents[1]
        agent = (root / "esys" / "agent.js").read_text(encoding="utf-8")
        self.assertIn("function detachEverywhere(parent, child)", agent)
        self.assertIn("detachEverywhere(n, have);", agent)
        self.assertIn("if (show && have && n.getIndex(have) < 0)", agent)
        # a failure falls back for that CAFD only; the tags follow the check box and sit on the function's row only
        self.assertIn('tree.putClientProperty("ocm.siFailedRoot", root);', agent)
        self.assertNotIn("SI_NODES = false;", agent)
        self.assertIn('var tag = siShown() && !nodesInUse ? storageInfoTag(value) : null', agent)
        self.assertIn('tree.getClientProperty("ocm.siTagState") !== tagState', agent)

    def test_storage_info_box_in_every_e_sys_filter_panel(self):
        # E-Sys 26.x: CafViewerOperationPanel; E-Sys 3.x and 22.x to 25.x: CafFileNamePanel (other getter name)
        agent = (Path(__file__).resolve().parents[1] / "esys" / "agent.js").read_text(encoding="utf-8")
        self.assertIn('"com.bmw.esys.gui.caf.view.CafViewerOperationPanel": "getCheckBoxDeliveryValue"', agent)
        self.assertIn('"com.bmw.esys.gui.caf.CafFileNamePanel": "getJCheckBoxAnlieferungswert"', agent)
        self.assertIn("SI_FILTER_PANELS.hasOwnProperty(String(comp.getClass().getName()))", agent)
        self.assertIn("try { dv = panel[getter](); }", agent)

    def test_cheat_sheet_docks_next_to_e_sys_fdl_editor(self):
        root = Path(__file__).resolve().parents[1]
        cheat = (root / "esys" / "cheatsheet.js").read_text(encoding="utf-8")
        self.assertIn("function autoDock()", cheat)
        self.assertIn('var filter = hasSiFilter(shown, 0);', cheat)
        # not up yet (E-Sys's window comes a few seconds after the agent): skipped, not a failure (v0.7.0 gave up here)
        self.assertIn('try { st = fdlState(); } catch (eS) { return; }', cheat)
        self.assertIn('if (!st || !st.inst || !st.frame) return;', cheat)
        self.assertIn('if (dockErrors >= 3) dockFailed = true;', cheat)
        self.assertIn('getClientProperty("ocm.siFilter")', cheat)
        self.assertIn('panel.putClientProperty("ocm.siFilter", cb);', (root / "esys" / "agent.js").read_text(encoding="utf-8"))
        self.assertIn("    try { autoDock(); } catch (eD) {}", cheat)

    def test_cheat_sheet_folder_is_read_again_without_restarting_e_sys(self):
        root = Path(__file__).resolve().parents[1]
        cheat = (root / "esys" / "cheatsheet.js").read_text(encoding="utf-8")
        self.assertIn('"-Docm.config={config.CONFIG_FILE}"', (root / "ocm" / "esys.py").read_text(encoding="utf-8"))
        self.assertIn('configFile: System.getProperty("ocm.config")', (root / "esys" / "tools.js").read_text(encoding="utf-8"))
        self.assertIn('if (cfg && cfg.hasOwnProperty("cheat_sheets_dir"))', cheat)
        self.assertIn("refresh.addActionListener(function () { loadSheets(); ui.reload(true); });", cheat)
        self.assertIn("if (sheetsSignature(cheatDir()) !== loadedSig) {", cheat)

    def test_language_switch_needs_no_restart(self):
        root = Path(__file__).resolve().parents[1]
        cheat = (root / "esys" / "cheatsheet.js").read_text(encoding="utf-8")
        main = (root / "openlauncher.py").read_text(encoding="utf-8")
        self.assertIn("function followLanguage()", cheat)
        self.assertIn("if (ticks % 5 === 0) { try { followLanguage(); }", cheat)
        self.assertIn("def apply_language(self, lang):", main)
        self.assertIn("self.after(10, lambda: self._switch_language(selected_ui_language, quiet))", main)
        self.assertNotIn("The launcher will restart now to apply the selected language", main)

    def test_cheat_sheet_uses_no_shorthand_it_does_not_declare(self):
        # cheatsheet.js is load()ed into its own scope: Java shorthands declared in tools.js / agent.js (var System =
        # java.lang.System, ...) don't exist there. Using one makes the file fail to load, and then the Cheat Sheet button
        # and window are both missing (v0.6.5).
        import re
        root = Path(__file__).resolve().parents[1]
        cheat = (root / "esys" / "cheatsheet.js").read_text(encoding="utf-8")
        code = re.sub(r"//[^\n]*", "", cheat)
        code = re.sub(r'"(?:[^"\\\n]|\\.)*"', '""', code)
        code = re.sub(r"'(?:[^'\\\n]|\\.)*'", "''", code)
        names = set()
        for f in ("tools.js", "agent.js"):
            src = (root / "esys" / f).read_text(encoding="utf-8")
            names |= set(re.findall(r"\bvar\s+([A-Za-z_$][\w$]*)\s*=\s*(?:java|javax|Java\.type)\b", src))
        declared = set(re.findall(r"\b(?:var|function)\s+([A-Za-z_$][\w$]*)", code))
        declared |= set(re.findall(r"function\s*[\w$]*\s*\(([^)]*)\)", code) and
                        [p.strip() for ps in re.findall(r"function\s*[\w$]*\s*\(([^)]*)\)", code)
                         for p in ps.split(",") if p.strip()])
        undeclared = sorted(n for n in names - declared if re.search(r"(?<![\w$.])" + re.escape(n) + r"\s*\.", code))
        self.assertEqual(undeclared, [], "cheatsheet.js uses Java shorthands it doesn't declare")

    def test_cheat_sheet_layout_matches_available_cheat_codes_panel(self):
        root = Path(__file__).resolve().parents[1]
        cheat = (root / "esys" / "cheatsheet.js").read_text(encoding="utf-8")
        for key in ('tr("Available Cheat Codes")', 'tr("Select")', 'tr("Filter:")', 'tr("By Series:")', 'tr("By Author:")',
                    'tr("Review")', 'tr("Auto Fetch Codes")', 'tr("Select codes and press Apply or Review button...")'):
            self.assertIn(key, cheat)
        self.assertIn('series: String(ce.getAttribute("series") || "")', cheat)
        self.assertIn("if (h.autoFetch === false && !forceLoad) {", cheat)
        # unticking Auto Fetch Codes empties the list and reads nothing
        self.assertIn('else clearCodes(tr("Auto Fetch Codes is off: no codes are read. Tick it (or press Refresh) to read them."));', cheat)

    def test_cheat_sheet_has_translation_pack_for_every_launcher_language(self):
        root = Path(__file__).resolve().parents[1]
        i18n = (root / "ocm" / "i18n.py").read_text(encoding="utf-8")
        cheat = (root / "esys" / "cheatsheet.js").read_text(encoding="utf-8")
        for code in ("ko", "en", "ja", "zh", "es", "fr", "ru", "de"):
            self.assertIn(code + ": [", cheat)
        for key in ('"Apply"', '"Go to"', '"Refresh"', '"Status"'):
            self.assertIn(key, cheat)
        self.assertIn('"de": "Deutsch"', i18n)


class ESys2610Compatibility(unittest.TestCase):
    def test_gui_class_lookup_uses_context_loader_and_nashorn_type_resolver(self):
        root = Path(__file__).resolve().parents[1]
        tools = (root / "esys" / "tools.js").read_text(encoding="utf-8")
        self.assertIn("getContextClassLoader()", tools)
        self.assertIn("Class.forName(name, true, loaders[i])", tools)
        self.assertIn("Java.type(name).class", tools)
        self.assertIn("MOVED[name] ? loadClass(MOVED[name])", tools)

    def test_gui_controller_and_fdl_controller_moved_classes_are_supported(self):
        root = Path(__file__).resolve().parents[1]
        tools = (root / "esys" / "tools.js").read_text(encoding="utf-8")
        cheat = (root / "esys" / "cheatsheet.js").read_text(encoding="utf-8")
        agent = (root / "esys" / "agent.js").read_text(encoding="utf-8")
        self.assertIn("com.bmw.esys.gui.control.guicontroller.EsysGUIController", tools)
        self.assertIn("fdlTreeController", cheat)
        self.assertIn("com.bmw.esys.gui.fdl.model.Fdl1TreeNode", agent)

    def test_java17_option_is_saved_in_launcher_settings(self):
        root = Path(__file__).resolve().parents[1]
        ui = (root / "openlauncher.py").read_text(encoding="utf-8")
        cfg = (root / "ocm" / "config.py").read_text(encoding="utf-8")
        self.assertIn('self.cfg["experimental_java17"] = self.experimental17.get()', ui)
        self.assertIn('"experimental_java17": True', cfg)

    def test_java_module_options_are_preserved_as_complete_arguments(self):
        with tempfile.TemporaryDirectory() as folder:
            os.makedirs(os.path.join(folder, "lib", "environment"))
            bat = os.path.join(folder, "E-Sys.bat")
            with open(bat, "w", encoding="latin-1") as f:
                f.write(
                    'javaw.exe --add-opens java.base/java.lang=ALL-UNNAMED '
                    '--add-exports=java.base/sun.nio.ch=ALL-UNNAMED '
                    '-Xmx4g -cp "lib/*" com.bmw.esys.gui.control.Framework\n'
                )
            spec = esys.parse_bat(folder)
            self.assertEqual(spec["main"], "com.bmw.esys.gui.control.Framework")
            self.assertEqual(esys.module_options(spec),
                             ["--add-opens", "java.base/java.lang=ALL-UNNAMED",
                              "--add-exports=java.base/sun.nio.ch=ALL-UNNAMED"])

    def test_cheat_sheet_details_aggregate_all_multi_selected_entries(self):
        root = Path(__file__).resolve().parents[1]
        cheat = (root / "esys" / "cheatsheet.js").read_text(encoding="utf-8")
        # Review lists every function of every selected entry in a "Cheat Sheet Review" window
        self.assertIn("state.selected.forEach(function (x) {", cheat)
        self.assertIn("reviewRows.push([fdlGroup(r) + \" -> \" + fdlName(r),", cheat)
        self.assertIn('new Sw.JDialog(owner, "Cheat Sheet Review", false)', cheat)
        self.assertIn('var reviewCols = ["FDL", "Current Value", "New Value", "Comment"];', cheat)

    def test_cheat_sheet_apply_lists_each_function_then_done(self):
        root = Path(__file__).resolve().parents[1]
        cheat = (root / "esys" / "cheatsheet.js").read_text(encoding="utf-8")
        self.assertIn('var line = fdlGroup(r) + " > " + fdlName(r) + " |> " + r.step.value;', cheat)
        self.assertIn('shown.push({ text: "Done.", bold: true });', cheat)

class FaOptionTitles(unittest.TestCase):
    def test_long_option_titles_are_measured_and_shown_whole_on_hover(self):
        root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        with open(os.path.join(root, "esys", "agent.js"), encoding="utf-8") as f:
            agent = f.read()
        body = agent[agent.index("function installFaTitleRenderer"):agent.index("// Titles in E-Sys's SVT trees")]
        self.assertIn("if (lbl && tip) { lbl.setToolTipText(tip); ourTip = tip; }", body)
        # the shared renderer label: our tooltip never stays on other rows
        self.assertIn("String(lbl.getToolTipText()) === ourTip) lbl.setToolTipText(null);", body)
        self.assertIn("javax.swing.ToolTipManager.sharedInstance().registerComponent(tree);", body)
        self.assertIn("mdl.nodeChanged(tree.getPathForRow(r).getLastPathComponent());", body)


class FaOptionsMenu(unittest.TestCase):
    def read(self, name):
        with open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "esys", name),
                  encoding="utf-8") as f:
            return f.read()

    def test_right_click_menu_opens_the_option_list(self):
        agent = self.read("agent.js")
        # E-Sys's own FA tree menu, once per view, through what fahelper.js registers
        self.assertIn('/\\.FalView$/.test(String(v.getClass().getName()))', agent)
        self.assertIn('if (v.getClientProperty("ocm.faOptionsVersion") === FA_MENU_VERSION) return;', agent)
        # E-Sys 3.x's FA tree takes only an Action in its right-click menu (no addContextMenu(JMenuItem))
        self.assertIn('v.getClass().getMethod("addContextMenu", javax.swing.JMenuItem.class); takesItem = true;', agent)
        self.assertIn("if (act) view.addContextMenu(act); else view.addContextMenu(item);", agent)
        # the item fits the right-clicked list (SALAPA / HO-Wort / E-Wort) and is greyed out anywhere else
        self.assertIn('if (/\\$SaCodes$/.test(cn) || /^SALAPA/i.test(s)) return "sa";', agent)
        self.assertIn('if (/\\$HoCodes$/.test(cn) || /^HO-?Wort/i.test(s)) return "ho";', agent)
        self.assertIn('if (/\\$ECodes$/.test(cn) || /^E-?Wort/i.test(s)) return "e";', agent)
        self.assertIn("item.setEnabled(!!kind);", agent)
        self.assertIn("if (fn) fn(view, tree, kind);", agent)
        self.assertIn("view.addContextMenu(item);", agent)
        self.assertIn('var fn = System.getProperties().get("ocm.faOptions");', agent)
        self.assertNotIn("TEMP probe", agent)

    def test_options_apply_like_the_fa_helper(self):
        js = self.read("fahelper.js")
        self.assertIn('System.getProperties().put("ocm.faOptions", function (view, owner, key) {', js)
        # every code of the clicked list, the FA's own ticked; only that list changes
        self.assertIn('sa: { name: "Options (SALAPA)", kinds: ["SA", ""]', js)
        self.assertIn('ho: { name: "HO-Wort", kinds: ["HO"]', js)
        self.assertIn('e:  { name: "E-Wort", kinds: ["E"]', js)
        self.assertIn("return K.kinds.indexOf(d.codes[c].kind) >= 0;", js)
        self.assertIn("st[key] = codes;\n    applyState(target, st);", js)
        # E-Sys's FA gets a copy (marked changed), never written to the car here; the version gate still applies
        self.assertIn("var list = copyList(model)", js)
        self.assertIn("if (fh) fh.openUpdated();", js)
        self.assertIn("if (h.applyEnabled === false) {", js[js.index("function optionPicker"):])
        # checked against the tables and confirmed before it's applied
        self.assertIn("var res = check(st2)", js)
        # E-Sys's frame is both Frame and Window: the JDialog constructor must be named outright
        self.assertIn('new JD["(java.awt.Window,java.lang.String,java.awt.Dialog.ModalityType)"](win,', js)
        self.assertNotIn("new Sw.JDialog(win", js)
        self.assertIn("Sw.JOptionPane.showConfirmDialog(dlg, msg, tr(\"Apply options\")", js)


class WindowTitle(unittest.TestCase):
    def test_e_sys_title_starts_with_the_launcher_name(self):
        root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        with open(os.path.join(root, "esys", "agent.js"), encoding="utf-8") as f:
            agent = f.read()
        with open(os.path.join(root, "esys", "bootstrap.js"), encoding="utf-8") as f:
            boot = f.read()
        self.assertIn('var TITLE_PREFIX = "ESYS_OpenLauncher_Free ";', agent)
        # only E-Sys's own title, so the name is never added twice
        self.assertIn('if (frames[i].isShowing() && t.indexOf("E-Sys") === 0) frames[i].setTitle(TITLE_PREFIX + t);', agent)
        self.assertIn("try { markTitle(); } catch (eTitle) {}", agent)
        # bootstrap still finds E-Sys's window with the new title (E-Sys language restore)
        self.assertIn('/^(ESYS_OpenLauncher_Free )?E-Sys/.test(String(f.getTitle() || ""))', boot)


class SvtModuleTitles(unittest.TestCase):
    def test_svt_tree_ecus_get_the_module_title_of_their_address(self):
        root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        with open(os.path.join(root, "esys", "agent.js"), encoding="utf-8") as f:
            agent = f.read()
        self.assertIn('if (rnd && /^com\\.bmw\\.esys\\.gui\\.svt\\./.test(String(rnd.getClass().getName()))) installSvtTitleRenderer(comp);', agent)
        # only E-Sys's ECU label "AAG [0x71]" of an ECU node (compare tree or SVT editor), never twice
        self.assertIn('var m = /^(\\S+) \\[0x([0-9a-fA-F]{1,2})\\]/.exec(text);', agent)
        self.assertIn("svt\\.cmp\\.EcuIdentifierCompare|jaxb\\.svt\\.TStandardSVT\\$Ecu", agent)
        self.assertIn('if (/ - | > /.test(text)) return null;', agent)
        # parts of an ECU ("CAFD_00001B29_006_006_065 > ..."): KIS's description, else what their process class is,
        # in the launcher's language
        self.assertIn('var p = /^([A-Z]{4})_[0-9A-Fa-f]{8}_\\d{3}_\\d{3}_\\d{3}/.exec(text);', agent)
        self.assertIn('var kis = kisTitles(), d = kis ? kis.title(p[0]) : null;', agent)
        self.assertIn('var UI_LANG = String(System.getProperty("ocm.uiLanguage") || "ko").toLowerCase();', agent)
        self.assertIn('CAFD: { en: "Coding data", de: "Codierdaten", ko: "코딩 데이터" }', agent)

    def test_kis_is_only_read(self):
        root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        with open(os.path.join(root, "esys", "kis_titles.js"), encoding="utf-8") as f:
            js = f.read()
        self.assertIn(";readonly=true;files_readonly=true;ifexists=true;shutdown=true", js)
        self.assertIn("SELECT SGBM_NR, MAJOR, MINOR, PATCH, BESCHREIBUNG FROM KIS.TECHNISCHEEINHEIT", js)
        self.assertNotRegex(js, r"(?i)\b(INSERT|UPDATE|DELETE|CREATE|DROP)\s")
        # E-Sys never waits: cache and KIS are read on a background thread
        self.assertIn('try { if (!readCache(file, sig)) build(psdz, dbs, sig, file); }', js)
        self.assertIn("th.setDaemon(true);", js)
        # the titles ship with the launcher: address (hex) -> "English|German"
        import gzip
        with gzip.open(os.path.join(root, "data", "dtc", "modules.tsv.gz"), "rt", encoding="utf-8") as f:
            rows = dict(line.rstrip("\n").split("\t", 1) for line in f if not line.startswith("addr"))
        self.assertIn("71", rows)
        self.assertIn("|", rows["71"])


class SvtOfflineLoad(unittest.TestCase):
    def read(self, name):
        with open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "esys", name),
                  encoding="utf-8") as f:
            return f.read()

    def test_agent_loads_it_as_an_optional_feature(self):
        agent = self.read("agent.js")
        self.assertIn('new File(SCRIPT_FILE.getParentFile(), "svt_offline.js")', agent)
        self.assertIn('feature("svtoffline")', agent)
        self.assertIn("if (svtOffline) svtOffline.tick();", agent)

    def test_only_the_vehicle_update_is_skipped_and_only_without_a_vehicle(self):
        js = self.read("svt_offline.js")
        # E-Sys's own Load whenever a vehicle is connected or the controller isn't an SVT compare controller
        self.assertIn("if (!ctl || !C.svtFh.isInstance(ctl) || online) { action.actionPerformed(ev); return; }", js)
        # a file with complete ECU information goes through E-Sys's own open
        self.assertIn("if (!call(M.infoMissing, logic)) { ctl.open(file); return; }", js)
        # E-Sys's other checks stay: bit5/bit6 entries and smart actuators
        for step in ("call(M.bit5, null, [file, frame]);", "call(M.bit6, null, [file, frame]);",
                     "if (OPT.smac && !call(OPT.smac, null, [logic, frame])) return;"):
            self.assertIn(step, js)
        # E-Sys's controller is put back after the Load action, whatever happens
        self.assertIn("finally { F.controller.set(support, ctl); }", js)
        self.assertNotIn("M.fill", js)          # never calls E-Sys's vehicle update itself

    def test_button_keeps_e_sys_action_text_and_state(self):
        js = self.read("svt_offline.js")
        # removeActionListener(action) would do setAction(null): the Load button lost its text and E-Sys's
        # action logging failed (Runtime-Error C027)
        self.assertNotIn("b.removeActionListener(", js)
        self.assertIn("b.setAction(mirror(action));", js)
        for delegated in ("getValue: function (k) { return action.getValue(k); }",
                          "isEnabled: function () { return action.isEnabled(); }",
                          "addPropertyChangeListener: function (l) { action.addPropertyChangeListener(l); }"):
            self.assertIn(delegated, js)

    def test_button_keeps_its_own_text_and_icon(self):
        # setAction would show the action's own "Open..." with a folder icon instead of E-Sys's "Load"
        js = self.read("svt_offline.js")
        self.assertIn("var look = { text: b.getText(), icon: b.getIcon()", js)
        self.assertIn("b.setText(look.text); b.setIcon(look.icon);", js)

    def test_e_sys_classes_are_not_initialised_early(self):
        # Class.forName(name) initialised E-Sys's Messages before E-Sys set its language: German texts all session
        js = self.read("svt_offline.js")
        self.assertIn("java.lang.Class.forName(name, false, LOADER)", js)
        self.assertNotIn("Class.forName(name); }", js)

    def test_stand_in_passes_methods_without_arguments(self):
        # Method.invoke(obj, null) from Nashorn passes [null]: "wrong number of arguments" (Runtime-Error C027)
        self.assertIn('m.invoke(ctl, args || Java.to([], "java.lang.Object[]"))', self.read("svt_offline.js"))

    def test_missing_e_sys_internals_leave_e_sys_alone(self):
        js = self.read("svt_offline.js")
        self.assertIn('log("SVT offline load off: this E-Sys "', js)
        self.assertIn("return { tick: function () { try { relaxSvtSchema(); } catch (eRx) {} } };", js)

    def test_older_e_sys_open_svt_files_of_newer_versions(self):
        # E-Sys 3.40 refused an SVT with pdxInfos programmingProtectionLevel ([C087]): its SVT reader's schema is taken off
        js = self.read("svt_offline.js")
        self.assertIn('var md = method(c, "getMarshallData").invoke(logic);', js)
        self.assertIn("u.setSchema(null);", js)
        # SvtTargetInMemory and the smart-actuator / HW-ID helpers are optional (E-Sys 3.x lacks them)
        self.assertIn("if (!actual && inMemorySet) call(inMemorySet, null, [file]);", js)
        self.assertNotIn('inMemory: cls("com.bmw.esys.gui.SvtTargetInMemory")', js)


class ESysStartupSplash(unittest.TestCase):
    def test_parse_bat_preserves_e_sys_native_splash_argument(self):
        with tempfile.TemporaryDirectory() as folder:
            os.makedirs(os.path.join(folder, "lib", "environment"))
            splash = os.path.join(folder, "resources", "splash.gif")
            os.makedirs(os.path.dirname(splash))
            Path(splash).write_bytes(b"GIF89a")
            bat = os.path.join(folder, "E-Sys.bat")
            with open(bat, "w", encoding="latin-1") as f:
                f.write('javaw.exe -splash:"%~dp0resources\\splash.gif" -Xmx4g -cp "lib/*" com.bmw.esys.gui.control.Framework\\n')
            spec = esys.parse_bat(folder)
            self.assertEqual(spec["splash"], os.path.normpath(splash))
            self.assertEqual(esys.splash_image(spec, folder), os.path.normpath(splash))

    def test_launcher_animation_is_not_used_as_e_sys_splash(self):
        with tempfile.TemporaryDirectory() as folder:
            Path(folder, "splash.gif").write_bytes(b"GIF89a")
            self.assertEqual(esys.splash_image({"splash": None}, folder), os.path.join(folder, "splash.gif"))

    def test_missing_e_sys_splash_returns_none(self):
        with tempfile.TemporaryDirectory() as folder:
            self.assertIsNone(esys.splash_image({"splash": None}, folder))



class ESysSwtRuntime(unittest.TestCase):
    def test_discovers_swt_jars_under_eclipse_plugin_and_lib_folders(self):
        with tempfile.TemporaryDirectory() as root:
            plugin = Path(root) / "plugins" / "org.eclipse.swt.win32.win32.x86_64"
            lib = Path(root) / "lib"
            plugin.mkdir(parents=True)
            lib.mkdir()
            expected_plugin = plugin / "org.eclipse.swt.win32.win32.x86_64_3.1.jar"
            expected_lib = lib / "swt.jar"
            expected_plugin.write_bytes(b"jar")
            expected_lib.write_bytes(b"jar")
            (plugin / "unrelated.jar").write_bytes(b"jar")
            found = esys.swt_classpath(root)
            self.assertEqual(set(found), {str(expected_plugin), str(expected_lib)})

    def test_missing_swt_runtime_returns_empty_list(self):
        with tempfile.TemporaryDirectory() as root:
            self.assertEqual(esys.swt_classpath(root), [])


if __name__ == "__main__":
    unittest.main()
