// E-Sys color theme, chosen in ESYS_OpenLauncher_Free > Settings > E-Sys color theme (config.json "esys_theme").
//
// E-Sys 25.x and 26.x draw their Swing window with FlatLaf (lib\3rd-party\flatlaf-*.jar; older E-Sys get the
// launcher's own lib\flatlaf) and pick Light or Dark once while it
// starts. FlatLaf can switch its look while the program runs, so the theme is applied to the open E-Sys window and
// changed again whenever it is changed in the launcher: no restart. "" (E-Sys default) leaves E-Sys's own look alone;
// choosing it after another theme puts E-Sys's own look back. Only the colors change, never E-Sys's data.
//
// Loaded by esys/tools.js: load(path)(h) with h = { log, cls, esysFrame, configFile }. Returns { tick, test }.
(function (h) {
  var File = java.io.File;
  var LIGHT = "com.formdev.flatlaf.FlatLightLaf", DARK = "com.formdev.flatlaf.FlatDarkLaf";
  // value -> [look-and-feel class, accent color or null]; values and labels must match ESYS_THEMES in ocm/esys.py
  var THEMES = {
    "light": [LIGHT, null],
    "dark": [DARK, null],
    "intellij": ["com.formdev.flatlaf.FlatIntelliJLaf", null],
    "darcula": ["com.formdev.flatlaf.FlatDarculaLaf", null],
    "maclight": ["com.formdev.flatlaf.themes.FlatMacLightLaf", null],
    "macdark": ["com.formdev.flatlaf.themes.FlatMacDarkLaf", null],
    "dark_red": [DARK, "#e63946"],
    "dark_blue": [DARK, "#4d8dff"],
    "dark_green": [DARK, "#2fb37a"],
    "dark_orange": [DARK, "#f08c2e"],
    "dark_purple": [DARK, "#9b6bff"],
    "light_red": [LIGHT, "#d92f43"],
    "light_blue": [LIGHT, "#2f6fdb"],
    "light_green": [LIGHT, "#16865a"]
  };

  var original = null;     // E-Sys's own look, kept to put it back
  var current = "";        // the theme applied now ("" = E-Sys's own)
  var ticks = 0, errors = 0;

  function log(s) { try { h.log(s); } catch (e) {} }

  function wanted() {
    if (!h.configFile) return "";
    try {
      var f = new File(h.configFile);
      if (!f.isFile()) return current;
      var cfg = JSON.parse(String(new java.lang.String(java.nio.file.Files.readAllBytes(f.toPath()), "UTF-8")));
      var v = cfg && cfg.esys_theme ? String(cfg.esys_theme) : "";
      return THEMES[v] ? v : "";
    } catch (e) {
      return current;      // half-written file: try again next time
    }
  }

  function apply(name) {
    var UIManager = javax.swing.UIManager;
    var flat = h.cls("com.formdev.flatlaf.FlatLaf");
    // E-Sys 3.x, 22.x and 24.x have no FlatLaf: the launcher adds its own (lib\flatlaf) when it starts E-Sys
    if (!flat) throw "FlatLaf is not on E-Sys's classpath (start E-Sys from the launcher again)";
    if (original === null) {
      var laf = UIManager.getLookAndFeel();
      original = laf ? String(laf.getClass().getName()) : LIGHT;
    }
    var spec = THEMES[name] || [original, null];
    var extra = null;
    if (spec[1]) {
      extra = new java.util.HashMap();
      extra.put("@accentColor", spec[1]);
    }
    flat.getMethod("setGlobalExtraDefaults", java.util.Map.class).invoke(null, extra);
    var laf2 = h.cls(spec[0]).getDeclaredConstructor().newInstance();
    UIManager.setLookAndFeel(laf2);
    flat.getMethod("updateUI").invoke(null);    // every open E-Sys window, dialog and our own panels
  }

  function tick() {
    ticks++;
    if (errors >= 3 || ticks % 5 !== 1) return;          // about every 5 s
    try { if (!h.esysFrame()) return; } catch (eF) { return; }   // after E-Sys has set its own look
    var want = wanted();
    if (want === current) return;
    try {
      apply(want);
      current = want;
      log("E-Sys color theme: " + (want || "E-Sys default") + " applied");
    } catch (e) {
      errors++;
      log("E-Sys color theme " + want + " could not be applied (" + errors + "/3): " + e);
    }
  }

  return { tick: tick, test: { apply: apply, wanted: wanted, themes: THEMES } };
})
