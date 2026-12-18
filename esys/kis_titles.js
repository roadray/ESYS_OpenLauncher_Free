// What each part of an ECU's SVK is ("BTLD_00001FFD_007_039_008 > Bootloader NBTEVO (scharfsign.)"): the description
// KIS keeps for every SGBM id and version (TECHNISCHEEINHEIT.BESCHREIBUNG), read from PSdZ data's kiswb databases.
// Read only: each database is opened with readonly + files_readonly, nothing is written into psdzdata. The first run
// reads all series in the background (E-Sys keeps working) and keeps the result in the workspace
// (kis_titles.tsv.gz); it is read again only when the psdzdata's KIS changes.
(function (ctx) {
  var File = java.io.File, log = ctx.log;
  var byVersion = null, byId = null, listeners = [];

  function psdzdataDir() {
    try {
      var f = new File(String(java.lang.System.getProperty("ocm.config") || ""));
      if (!f.isFile()) return null;
      var cfg = JSON.parse(String(new java.lang.String(java.nio.file.Files.readAllBytes(f.toPath()), "UTF-8")));
      var d = cfg && cfg.psdzdata_dir ? new File(String(cfg.psdzdata_dir)) : null;
      return d && d.isDirectory() ? d : null;
    } catch (e) { return null; }
  }
  function cacheFile() {
    var lg = java.lang.System.getProperty("ocm.log");      // ...\workspace\logs\agent.log
    var ws = lg ? new File(String(lg)).getParentFile().getParentFile() : null;
    return ws ? new File(ws, "kis_titles.tsv.gz") : null;
  }
  function databases(psdz) {
    var out = [], dirs = new File(psdz, "kiswb").listFiles();
    if (!dirs) return out;
    for (var i = 0; i < dirs.length; i++) {
      var data = new File(dirs[i], "KIS.data"), script = new File(dirs[i], "KIS.script");
      if (data.isFile() && script.isFile()) out.push(dirs[i]);
    }
    out.sort(function (a, b) { return String(a.getName()) < String(b.getName()) ? -1 : 1; });
    return out;
  }
  function signature(dbs) {
    return dbs.map(function (d) {
      var data = new File(d, "KIS.data");
      return d.getName() + ":" + data.length() + ":" + data.lastModified();
    }).join(",");
  }
  function key(id, major, minor, patch) {
    function v(n) { n = String(n); while (n.length < 3) n = "0" + n; return n; }
    return String(id).toUpperCase() + "_" + v(major) + "_" + v(minor) + "_" + v(patch);
  }

  function readCache(file, sig) {
    if (!file || !file.isFile()) return false;
    var r = null;
    try {
      r = new java.io.BufferedReader(new java.io.InputStreamReader(
        new java.util.zip.GZIPInputStream(new java.io.FileInputStream(file)), "UTF-8"));
      if (String(r.readLine()) !== "# " + sig) return false;
      var v = new java.util.HashMap(), id = new java.util.HashMap(), line;
      while ((line = r.readLine()) !== null) {
        var t = line.indexOf("\t");
        if (t <= 8) continue;
        var k = line.substring(0, t), d = line.substring(t + 1);
        v.put(k, d); id.put(k.substring(0, 8), d);
      }
      byVersion = v; byId = id;
      log("Part titles from KIS: " + v.size() + " SGBM versions (cached)");
      return true;
    } catch (e) { return false; }
    finally { try { if (r) r.close(); } catch (eC) {} }
  }

  function build(psdz, dbs, sig, file) {
    var jar = new File(new File(psdz, "extLibs"), "kis.jar");
    if (!jar.isFile()) { log("Part titles: no kis.jar in " + psdz); return; }
    // KIS's own HSQLDB driver, kept apart from E-Sys's classes
    var loader = new java.net.URLClassLoader(Java.to([jar.toURI().toURL()], "java.net.URL[]"),
                                             java.lang.ClassLoader.getPlatformClassLoader());
    var driver = java.lang.Class.forName("org.hsqldb.jdbc.JDBCDriver", true, loader).getDeclaredConstructor().newInstance();
    log("Part titles: reading KIS of " + dbs.length + " series...");
    var v = new java.util.HashMap(), id = new java.util.HashMap(), t0 = java.lang.System.currentTimeMillis();
    for (var i = 0; i < dbs.length; i++) {
      var p = new java.util.Properties(); p.put("user", "SA"); p.put("password", "");
      var url = "jdbc:hsqldb:file:" + new File(dbs[i], "KIS").getPath().replace(/\\/g, "/")
              + ";readonly=true;files_readonly=true;ifexists=true;shutdown=true";
      var c = null;
      try {
        c = driver.connect(url, p);
        var rs = c.createStatement().executeQuery(
          "SELECT SGBM_NR, MAJOR, MINOR, PATCH, BESCHREIBUNG FROM KIS.TECHNISCHEEINHEIT WHERE BESCHREIBUNG IS NOT NULL");
        while (rs.next()) {
          var d = String(rs.getString(5)).replace(/[\t\r\n]+/g, " ").trim();
          if (!d) continue;
          var k = key(String(rs.getString(1)).trim(), rs.getInt(2), rs.getInt(3), rs.getInt(4));
          v.put(k, d); id.put(k.substring(0, 8), d);
        }
      } catch (eDb) { log("Part titles: " + dbs[i].getName() + ": " + eDb); }
      finally { try { if (c) c.close(); } catch (eC) {} }
    }
    byVersion = v; byId = id;
    log("Part titles from KIS: " + v.size() + " SGBM versions from " + dbs.length + " series in "
        + Math.round((java.lang.System.currentTimeMillis() - t0) / 1000) + " s");
    if (!file) return;
    var w = null;
    try {
      w = new java.io.BufferedWriter(new java.io.OutputStreamWriter(
        new java.util.zip.GZIPOutputStream(new java.io.FileOutputStream(file)), "UTF-8"));
      w.write("# " + sig + "\n");
      var it = v.entrySet().iterator();
      while (it.hasNext()) { var e = it.next(); w.write(e.getKey() + "\t" + e.getValue() + "\n"); }
    } catch (eW) { log("Part titles: cache not written: " + eW); }
    finally { try { if (w) w.close(); } catch (eC2) {} }
  }

  function start() {
    var psdz = psdzdataDir();
    if (!psdz) { log("Part titles: no psdzdata folder set in the launcher"); return; }
    var dbs = databases(psdz);
    if (!dbs.length) { log("Part titles: no KIS in " + psdz); return; }
    var sig = signature(dbs), file = cacheFile();
    var th = new java.lang.Thread(function () {     // also the cache: E-Sys's window never waits for it
      try { if (!readCache(file, sig)) build(psdz, dbs, sig, file); } catch (e) { log("Part titles: " + e); }
      for (var i = 0; i < listeners.length; i++) {
        var fn = listeners[i];
        javax.swing.SwingUtilities.invokeLater(function () { try { fn(); } catch (eL) {} });
      }
    }, "ocm-kis-titles");
    th.setDaemon(true);
    th.setPriority(java.lang.Thread.MIN_PRIORITY);
    th.start();
  }

  start();
  return {
    // "CAFD_00001B29_006_006_065" -> KIS description of that version, else of the id, else null
    title: function (sgbm) {
      if (!byVersion) return null;
      var m = /^[A-Za-z]{4}_([0-9A-Fa-f]{8}_\d{3}_\d{3}_\d{3})$/.exec(sgbm);
      if (!m) return null;
      var k = m[1].toUpperCase();
      return byVersion.get(k) || byId.get(k.substring(0, 8)) || null;
    },
    onReady: function (fn) { listeners.push(fn); }
  };
})
