(function() {
  var File = java.io.File;
  var FileWriter = java.io.FileWriter;
  var BufferedWriter = java.io.BufferedWriter;
  var DocumentBuilderFactory = javax.xml.parsers.DocumentBuilderFactory;
  var Window = java.awt.Window;
  var Container = java.awt.Container;
  var JTree = javax.swing.JTree;
  var SwingUtilities = javax.swing.SwingUtilities;
  var System = java.lang.System;

  // ESYS_OpenLauncher_Free labelling agent. Runs only inside an E-Sys started by ESYS_OpenLauncher_Free
  // (esys/bootstrap.js). It renames E-Sys's in-memory CAFD / FP tree nodes ("." -> BMW / community
  // names and derived value labels) from the definition XMLs. It never changes coding data.
  if (String(System.getProperty("ocm.launcher")) !== "1") return;

  var DEF_DIR = String(System.getProperty("ocm.defs"));
  var LOG_FILE = new File(String(System.getProperty("ocm.log")));
  var SCRIPT_FILE = new File(String(System.getProperty("ocm.agent")));
  var SERIES = String(System.getProperty("ocm.series") || "G020");
  // optional: -Docm.dumps=<folder> writes what was applied per CAFD (for debugging definitions)
  var DUMP_DIR = System.getProperty("ocm.dumps") ? String(System.getProperty("ocm.dumps")) : null;
  if (DUMP_DIR) new File(DUMP_DIR).mkdirs();

  function log(msg) {
    try {
      var ts = new java.text.SimpleDateFormat("yyyy-MM-dd HH:mm:ss.SSS").format(new java.util.Date());
      var bw = new BufferedWriter(new FileWriter(LOG_FILE, true));
      bw.write("[" + ts + "] " + msg + "\r\n");
      bw.close();
    } catch (e) {}
  }

  var processedCafs = new java.util.WeakHashMap();
  var processedFps = new java.util.WeakHashMap();

  function padHex(str, len) {
    var s = String(str || "").toUpperCase();
    while (s.length < len) s = "0" + s;
    return s;
  }

  function bytesToHex(bytes) {
    if (!bytes) return "";
    var sb = new java.lang.StringBuilder(bytes.length * 2);
    for (var i = 0; i < bytes.length; i++) {
      var b = bytes[i] & 0xFF;
      if (b < 16) sb.append("0");
      sb.append(java.lang.Integer.toHexString(b).toUpperCase());
    }
    return sb.toString();
  }

  function extractTValueHex(tval) {
    if (!tval) return "";
    var uvs = tval.getUnitVal();
    if (!uvs || uvs.size() === 0) return "";
    var sb = new java.lang.StringBuilder();
    for (var i = 0; i < uvs.size(); i++) {
      var uv = uvs.get(i);
      if (uv && uv.getValue()) {
        sb.append(bytesToHex(uv.getValue()));
      }
    }
    return sb.toString();
  }

  // Definitions come from ocm/export_defs.py: <defs>/CAFD_<id>_<main>_<sub>_<patch>.xml (built from your
  // psdzdata + all names). Fallback for CAFD versions your psdzdata doesn't have: a contributed
  // definition XML in the repo's definitions/ folder (exact version first, then a versionless CAFD_<id>.xml).
  var CONTRIB_DIR = System.getProperty("ocm.contrib") ? String(System.getProperty("ocm.contrib")) : null;
  var contribIndex = null;
  function indexContrib() {
    contribIndex = {};
    if (!CONTRIB_DIR) return;
    var stack = [new File(CONTRIB_DIR)];
    while (stack.length) {
      var d = stack.pop();
      var kids = d.listFiles();
      if (!kids) continue;
      for (var i = 0; i < kids.length; i++) {
        if (kids[i].isDirectory()) { stack.push(kids[i]); continue; }
        var n = String(kids[i].getName()).toUpperCase();
        if (/^CAFD_[0-9A-F]{8}(_\d{3}_\d{3}_\d{3})?\.XML$/.test(n) && !contribIndex[n]) contribIndex[n] = kids[i];
      }
    }
  }
  function findXmlDefFile(cafId, mainVer, subVer, patchVer) {
    var verName = "CAFD_" + cafId + "_" + mainVer + "_" + subVer + "_" + patchVer + ".xml";
    var f = new File(DEF_DIR, verName);
    if (f.exists()) return f;
    if (contribIndex === null) indexContrib();
    return contribIndex[verName.toUpperCase()] || contribIndex[("CAFD_" + cafId + ".xml").toUpperCase()] || null;
  }

  // Definitions on demand (ocm/runtime_defs.py): a CAFD opened without a definition file is saved as E-Sys loaded
  // it (before any renaming) and labelled in the background by the same code as "Build definitions". When the
  // file appears in DEF_DIR the next tick relabels the tree. Nothing is sent anywhere; files stay in the workspace.
  var RUNTIME_DIR = System.getProperty("ocm.runtime") ? String(System.getProperty("ocm.runtime")) : null;
  var PYTHON = System.getProperty("ocm.python") ? String(System.getProperty("ocm.python")) : null;
  var TOOLS = System.getProperty("ocm.tools") ? String(System.getProperty("ocm.tools")) : null;
  var CAF_NS = "http://bmw.com/2005/psdz.data.caf";
  var runtimeState = System.getProperties().get("ocm.runtimeState");
  if (!runtimeState) { runtimeState = new java.util.concurrent.ConcurrentHashMap(); System.getProperties().put("ocm.runtimeState", runtimeState); }
  // objects already renamed by an earlier agent instance (hot reload) must not be saved: their names aren't BMW's
  var seenCafs = System.getProperties().get("ocm.seenCafs");
  if (!seenCafs) { seenCafs = java.util.Collections.synchronizedMap(new java.util.WeakHashMap()); System.getProperties().put("ocm.seenCafs", seenCafs); }
  var runtimeExec = System.getProperties().get("ocm.runtimeExec");
  if (!runtimeExec && RUNTIME_DIR && PYTHON && TOOLS) {
    runtimeExec = java.util.concurrent.Executors.newSingleThreadExecutor(new java.util.concurrent.ThreadFactory({
      newThread: function (r) { var t = new java.lang.Thread(r, "ESYS_OpenLauncher_Free-Definitions"); t.setDaemon(true); return t; }
    }));
    System.getProperties().put("ocm.runtimeExec", runtimeExec);
  }
  var jaxbCtx = null, legacyCtx = null;

  // E-Sys 3.x (Java 8) keeps an open CAFD as com.bmw.esys.domain.base.caf.TCAF (JAXB1) instead of 25.x's
  // jaxb.caf1.Caf1. Same getters and setters, so applyAndDumpCaf labels both; only finding the CAF in the tree
  // and saving it for on-demand definitions differ. Nothing below changes how 25.x CAFs are handled.
  var LEGACY_CAF = "com.bmw.esys.domain.base.caf.TCAF";
  var legacyCafClass = null;
  var legacyInterpClass = null;
  try {
    legacyCafClass = java.lang.Class.forName(LEGACY_CAF);
    legacyInterpClass = java.lang.Class.forName("com.bmw.esys.domain.base.caf.TInterpretations");
  } catch (eNoLegacy) {}
  function isLegacyCaf(obj) { return legacyCafClass !== null && obj !== null && legacyCafClass.isInstance(obj); }

  // The JAXB API that matches a model class: javax.xml.bind up to E-Sys 25.x, jakarta.xml.bind from E-Sys 26.04 on
  // (its domain classes carry jakarta annotations; the wrong API reads and writes them empty).
  function jaxbFor(cls) {
    var anns = cls.getAnnotations();
    for (var i = 0; i < anns.length; i++) {
      if (String(anns[i].annotationType().getName()).indexOf("jakarta.") === 0) return Packages.jakarta.xml.bind;
    }
    return Packages.javax.xml.bind;
  }

  function saveCafXml(caf, file) {
    file.getParentFile().mkdirs();
    var tmp = new File(file.getPath() + ".tmp");
    var os = new java.util.zip.GZIPOutputStream(new java.io.FileOutputStream(tmp));
    try {
      if (isLegacyCaf(caf)) {
        // JAXB1 objects are their own root element and write the same psdz CAF XML runtime_defs.py reads
        if (!legacyCtx) legacyCtx = javax.xml.bind.JAXBContext.newInstance("com.bmw.esys.domain.base.caf");
        legacyCtx.createMarshaller().marshal(caf, os);
      } else {
        var cls = caf.getClass(), JB = jaxbFor(cls);
        if (!jaxbCtx) jaxbCtx = JB.JAXBContext.newInstance(Java.to([cls], "java.lang.Class[]"));
        jaxbCtx.createMarshaller().marshal(new JB.JAXBElement(new javax.xml.namespace.QName(CAF_NS, "caf"), cls, caf), os);
      }
    } finally { os.close(); }
    if (file.exists()) file["delete"]();
    if (!tmp.renameTo(file)) throw "could not write " + file;
  }

  function requestDefinition(caf, tag, cafFile) {
    if (!runtimeExec || runtimeState.containsKey(tag)) return;
    if (!cafFile.exists()) {
      if (seenCafs.containsKey(caf)) return;
      try { saveCafXml(caf, cafFile); } catch (eSave) { runtimeState.put(tag, "failed"); log("Could not save " + tag + " for labelling: " + eSave); return; }
    }
    runtimeState.put(tag, "pending");
    log("Building the definition for " + tag + " in the background");
    runtimeExec.submit(new java.lang.Runnable({ run: function () {
      var t0 = System.currentTimeMillis();
      try {
        var pb = new java.lang.ProcessBuilder(Java.to([PYTHON, "-u", new File(TOOLS, "runtime_defs.py").getPath(),
                                                       cafFile.getAbsolutePath()], "java.lang.String[]"));
        pb.redirectErrorStream(true);
        pb.redirectOutput(java.lang.ProcessBuilder.Redirect.appendTo(new File(LOG_FILE.getParentFile(), "runtime_defs.log")));
        pb.environment().put("PYTHONIOENCODING", "utf-8");
        var rc = pb.start().waitFor();
        runtimeState.put(tag, rc === 0 ? "done" : "failed");
        log((rc === 0 ? "Built the definition for " : "Building the definition failed for ") + tag + " ("
            + ((System.currentTimeMillis() - t0) / 1000).toFixed(1) + "s" + (rc === 0 ? "" : ", exit " + rc + ", see runtime_defs.log") + ")");
      } catch (eRun) {
        runtimeState.put(tag, "failed");
        log("Building the definition failed for " + tag + ": " + eRun);
      }
    }}));
  }

  // Untrimmed names packed by datagroup layout (ocm/untrimmed.py), applied at runtime to whatever is still a
  // placeholder, so versions that were never exported get names too:
  //   definitions/untrimmed/bmw/<CAFD id>.tsv.gz          BMW's own names (res.groups)
  //   definitions/untrimmed/transferred/<CAFD id>.tsv.gz  names from E-Sys Plus's reference CAFDs, put back on the
  //                                                       layouts they were made for (ocm/untrimmed.py realign),
  //                                                       matched by field (res.tpos, transferMatch); always
  //                                                       marked unverified
  var untrimmedCache = {};
  function readPack(f, groups, fallback) {
    var br = new java.io.BufferedReader(new java.io.InputStreamReader(
      new java.util.zip.GZIPInputStream(new java.io.FileInputStream(f)), "UTF-8"));
    var line;
    while ((line = br.readLine()) !== null) {
      line = String(line);
      if (!line || line.charAt(0) === "#") continue;
      var p = line.split("\t");
      if (p[0] === "G" && p[2] === "*") { if (!fallback.hasOwnProperty(p[1])) fallback[p[1]] = p[7]; continue; }
      var key = p[1] + "|" + p[2];
      var g = groups[key] || (groups[key] = { G: null, F: {}, V: {}, W: {}, X: {} });
      if (p[0] === "G") g.G = p[7];
      else if (p[0] === "F") g.F[p[3] + "|" + p[4] + "|" + p[5]] = p[7];
      else if (p[0] === "V") g.V[p[3] + "|" + p[4] + "|" + p[5] + "|" + p[6]] = p[7];
      else if (p[0] === "W" || p[0] === "X") {     // bmw/: a name for only these CAFD versions (see pickName)
        var wk = p[3] + "|" + p[4] + "|" + p[5] + (p[0] === "X" ? "|" + p[6] : "");
        var wm = g[p[0]][wk] || (g[p[0]][wk] = {});
        wm[p[7]] = String(p[8] || "").split(",");
      }
    }
    br.close();
  }
  function loadUntrimmed(cafId) {
    if (untrimmedCache.hasOwnProperty(cafId)) return untrimmedCache[cafId];
    var res = null;
    try {
      var dir = CONTRIB_DIR ? new File(CONTRIB_DIR, "untrimmed") : null;
      // bmw/: BMW's own names. The top folder holds the pack for v2 / v3.0.0 (with realigned names unmarked): not read.
      var f = dir ? new File(new File(dir, "bmw"), cafId + ".tsv.gz") : null;
      var tf = dir ? new File(new File(dir, "transferred"), cafId + ".tsv.gz") : null;
      if ((f && f.exists()) || (tf && tf.exists())) {
        res = { groups: {}, tgroups: {}, fallback: {}, rejected: {} };
        if (f.exists()) readPack(f, res.groups, res.fallback);
        if (tf.exists()) readPack(tf, res.tgroups, res.fallback);   // BMW's own group names come first
        // E-Sys Plus names vet rejected because BMW's own name for that very field differs (untrimmed.rejected_names):
        // "addr|start|end|mask" -> {BMW's name, upper case: E-Sys Plus's name}, shown in the comment wherever that
        // field carries that BMW name, in any layout (also borrowed by field)
        var rf = new File(new File(new File(dir, "transferred"), "rejected"), cafId + ".tsv.gz");
        if (rf.exists()) {
          var rr = new java.io.BufferedReader(new java.io.InputStreamReader(
            new java.util.zip.GZIPInputStream(new java.io.FileInputStream(rf)), "UTF-8"));
          var rl;
          while ((rl = rr.readLine()) !== null) {
            var rp = String(rl).split("\t");
            if (rp[0] !== "F" || !rp[8] || rp[8].indexOf(REJECTED_DIFFERS) !== 0) continue;
            var rk = rp[1] + "|" + rp[3] + "|" + rp[4] + "|" + normMask(rp[5]);
            var owns = rp[8].substring(REJECTED_DIFFERS.length).split(" / ");
            for (var ro = 0; ro < owns.length; ro++) {
              var ok = owns[ro].trim().toUpperCase();
              var rm = res.rejected[rk] || (res.rejected[rk] = {});
              if (!rm.hasOwnProperty(ok)) rm[ok] = rp[7];
            }
          }
          rr.close();
        }
        // field indexes: "addr|start|end|mask" -> [{n: name, v: {hex: value name}}], one per layout:
        // res.pos (BMW's own names, field fallback below) and res.tpos (realigned transferred names)
        var fieldIndex = function (groups) {
          var idx = {};
          for (var gk in groups) {
            var ug = groups[gk], ga = gk.split("|")[0], byF = {};
            for (var vk in ug.V) {
              var vp = vk.split("|"), fk = vp[0] + "|" + vp[1] + "|" + vp[2];
              (byF[fk] || (byF[fk] = {}))[vp[3].toUpperCase()] = ug.V[vk];
            }
            for (var fk2 in ug.F) {
              var pk = ga + "|" + fk2;
              (idx[pk] || (idx[pk] = [])).push({ n: ug.F[fk2], v: byF[fk2] || {} });
              // named differently by version: every name goes in, so the field never agrees
              for (var wn in (ug.W[fk2] || {})) if (wn !== ug.F[fk2]) idx[pk].push({ n: wn, v: byF[fk2] || {} });
            }
          }
          return idx;
        };
        res.pos = fieldIndex(res.groups);
        res.tpos = fieldIndex(res.tgroups);
      }
    } catch (eU) {
      log("Error reading untrimmed names for CAFD_" + cafId + ": " + eU);
      res = null;
    }
    untrimmedCache[cafId] = res;
    return res;
  }

  // Field fallback (same rule as ocm/untrimmed.py field_match, issue #8) for groups whose layout isn't packaged:
  // the layouts with exactly this address/start/end/mask that name no value code the function lacks must all agree.
  // A guess (BMW reassigns bits between versions), so the name gets POS_MARK. -> {n, v: {hex: value name}} or null
  var POS_MARK = " (?)";   // = untrimmed.UNVERIFIED: every name not proven for this CAFD version ends in it
  var POS_NOTE = "BMW untrimmed name from another version of this CAFD, matched by field position only "
    + "(this group's layout isn't packaged): unverified";
  var TRANSFER_NOTE = "Name from E-Sys Plus's reference CAFD, matched to this version by field, value codes and coding "
    + "rules; not BMW's own name for this version: unverified, check before coding";
  var VALUES_NOTE = "BMW name from a version with the same layout, but this function has value codes that version "
    + "doesn't name (the field may have been reused): unverified";
  // Realigned transferred name for a field (ocm/untrimmed.py transfer_match), or null. Every reference layout
  // naming exactly this field that names all its value codes must agree. On/off flags and reserved bits (no more
  // than FLAG_CODES value codes) also need the same coding-rule print, which only the definition build can compute:
  // here they stay placeholders until the on-demand definition arrives.
  var FLAG_CODES = 2;
  function transferMatch(uPack, addr, uKey, hexes) {
    var cand = (uPack && uPack.tpos) ? uPack.tpos[addr + "|" + uKey] : null;
    var n = 0;
    for (var h0 in hexes) n++;
    if (!cand || n <= FLAG_CODES) return null;
    var name = null, vals = null;
    for (var i = 0; i < cand.length; i++) {
      var ok = true;
      for (var h in hexes) if (!cand[i].v[h]) { ok = false; break; }
      if (!ok) continue;
      if (name !== null && name.toUpperCase() !== cand[i].n.toUpperCase()) return null;
      if (name === null) { name = cand[i].n; vals = cand[i].v; }
    }
    return name === null ? null : { n: name, v: vals };
  }

  // BMW's own name for CAFD version ver of a field that versions with the same layout name differently
  // (bmw/ W / X rows; same rule as ocm/untrimmed.py pick): a packaged version gets its own name, any other the
  // nearest packaged version's (the older one on a tie), unproven. -> {n, proven, near}
  // = untrimmed.DIFFERS / ESYSPLUS_NAME_NOTE
  var REJECTED_DIFFERS = "BMW's own name for this field in this layout is ";
  function esysPlusNameNote(name) { return "E-Sys Plus's reference names this field " + name; }
  // E-Sys Plus's rejected name for this function's field and BMW name (untrimmed.esysplus_name), or null
  function esysPlusName(uPack, addr, uKey, name) {
    var m = (uPack && uPack.rejected) ? uPack.rejected[addr + "|" + uKey] : null;
    var n = String(name || "");
    if (n.slice(-POS_MARK.length) === POS_MARK) n = n.slice(0, -POS_MARK.length);
    return (m && m.hasOwnProperty(n.trim().toUpperCase())) ? m[n.trim().toUpperCase()] : null;
  }
  // = untrimmed.versions_note
  function versionsNote(near) {
    return "BMW names this field differently in other versions with the same layout; this name is from "
      + (near ? near + ", the nearest packaged version" : "another version") + ": unverified";
  }
  function vKey(v) {
    var a = String(v).split("_");
    return parseInt(a[0], 10) * 1000000 + parseInt(a[1], 10) * 1000 + parseInt(a[2], 10);
  }
  function pickName(choices, def, ver) {
    if (!choices) return { n: def, proven: true, near: null };
    var names = [], any = false;
    for (var n0 in choices) names.push(n0);
    names.sort();
    for (var i = 0; i < names.length; i++) {
      var vs = choices[names[i]];
      if (vs.length && vs[0]) any = true;
      if (vs.indexOf(ver) >= 0) return { n: names[i], proven: true, near: null };
    }
    if ((def && !choices.hasOwnProperty(def)) || !any) return { n: def, proven: false, near: null };
    var k = vKey(ver), best = null;
    for (var j = 0; j < names.length; j++) {
      var list = choices[names[j]];
      for (var q = 0; q < list.length; q++) {
        if (!list[q]) continue;
        var c = [Math.abs(vKey(list[q]) - k), vKey(list[q]) > k ? 1 : 0, list[q], names[j]];
        if (!best || c[0] < best[0] || (c[0] === best[0] && (c[1] < best[1] || (c[1] === best[1]
            && (c[2] < best[2] || (c[2] === best[2] && c[3] < best[3])))))) best = c;
      }
    }
    return { n: best[3], proven: false, near: best[2] };
  }

  // Does the packaged group g name a value for every code in hexes ({HEX: true})? Same rules as
  // build_defdb.apply_untrimmed: a transferred name needs them all (strict); BMW's own layout only when it names
  // values for this field at all.
  function namesValues(g, uKey, hexes, strict) {
    if (!strict) {
      var any = false;
      for (var vk in g.V) if (vk.indexOf(uKey + "|") === 0) { any = true; break; }
      if (!any) return true;
    }
    for (var h in hexes) if (!g.V[uKey + "|" + h]) return false;
    return true;
  }
  function fieldMatch(uPack, addr, uKey, hexes) {
    var cand = (uPack && uPack.pos) ? uPack.pos[addr + "|" + uKey] : null;
    if (!cand) return null;
    var name = null, vals = {}, clash = {};
    for (var i = 0; i < cand.length; i++) {
      var ok = true;
      for (var h in cand[i].v) if (!hexes[h]) { ok = false; break; }
      if (!ok) continue;
      if (name !== null && name !== cand[i].n) return null;
      name = cand[i].n;
      for (var h2 in cand[i].v) {
        if (vals.hasOwnProperty(h2) && vals[h2] !== cand[i].v[h2]) clash[h2] = true;
        else vals[h2] = cand[i].v[h2];
      }
    }
    if (name === null) return null;
    for (var h3 in clash) delete vals[h3];
    return { n: name, v: vals };
  }

  // Same as ocm/untrimmed.py layout_hash: md5 of "start:end:mask;..." over the group's functions, 16 hex chars.
  function layoutHash(fns) {
    var parts = [];
    for (var j = 0; j < fns.size(); j++) {
      var si = fns.get(j).getStorageInfo();
      var st = (si && si.getStart()) ? si.getStart().intValue() : 0;
      var en = (si && si.getEnd()) ? si.getEnd().intValue() : st;
      var mk = (si && si.getMask() && si.getMask().getValue()) ? String(si.getMask().getValue()) : "11111111b";
      parts.push(st + ":" + en + ":" + normMask(mk));
    }
    var dig = java.security.MessageDigest.getInstance("MD5").digest(
      new java.lang.String(parts.join(";")).getBytes("US-ASCII"));
    return bytesToHex(dig).toLowerCase().substring(0, 16);
  }

  // Names that only stand in for a missing one: E-Sys's ".", our Group_XXXX / *_Byte_* / <group>_<s>_<e>_<mask>
  // fallbacks, and bare value numbers ("wert_02", "wert_02 [SA5AC]").
  function isPlaceholder(n) {
    n = String(n || "");
    return !n || n === "." || n === "custom_wert" || /^Group_[0-9A-Fa-f]{4}$/.test(n) || n.indexOf("_Byte_") >= 0
      || /^.+_\d+_\d+_\d+$/.test(n) || /^\*?\s*wert_\d+(\s*\[[^\]]*\])?$/.test(n);
  }

  function normMask(m) {
    var s = String(m || "").trim();
    if (/^[01]+b$/i.test(s)) return s.toLowerCase();
    if (/^[0-9a-f]{1,2}$/i.test(s)) {  // legacy "FF" style
      var b = parseInt(s, 16).toString(2);
      while (b.length < 8) b = "0" + b;
      return b + "b";
    }
    return s.toLowerCase();
  }

  function loadXmlDef(f) {
    if (!f || !f.exists()) return null;
    var dbf = DocumentBuilderFactory.newInstance();
    var db = dbf.newDocumentBuilder();
    var doc = db.parse(f);
    var root = doc.getDocumentElement();

    var def = {
      file: f.getAbsolutePath(),
      lastModified: f.lastModified(),
      ecu: String(root.getAttribute("ecu") || "ECU"),
      generated: String(root.getAttribute("schemaVersion")) === "2",
      groups: {}
    };

    var grpNodes = root.getElementsByTagName("Group");
    for (var i = 0; i < grpNodes.getLength(); i++) {
      var gEl = grpNodes.item(i);
      var gId = String(gEl.getAttribute("id")).toUpperCase();
      var gName = String(gEl.getAttribute("name"));
      var gObj = { name: gName, functions: [] };

      var fnNodes = gEl.getElementsByTagName("Function");
      for (var j = 0; j < fnNodes.getLength(); j++) {
        var fEl = fnNodes.item(j);
        var fnObj = {
          name: String(fEl.getAttribute("name")),
          start: parseInt(fEl.getAttribute("start"), 10),
          end: parseInt(fEl.getAttribute("end"), 10),
          mask: normMask(fEl.getAttribute("mask") || "FF"),
          comment: String(fEl.getAttribute("comment") || ""),
          values: {},      // hex code -> label (first wins)
          byIdx: {}        // condParam position -> label (generated files carry idx)
        };
        var valNodes = fEl.getElementsByTagName("Value");
        for (var k = 0; k < valNodes.getLength(); k++) {
          var vEl = valNodes.item(k);
          var code = String(vEl.getAttribute("code") || "").toUpperCase();
          var label = String(vEl.getAttribute("label") || "");
          var idxAttr = vEl.getAttribute("idx");
          if (label && idxAttr !== null && String(idxAttr) !== "") {
            fnObj.byIdx[parseInt(idxAttr, 10)] = { code: code, label: label };
          }
          if (code && label && !fnObj.values[code]) {
            fnObj.values[code] = label;
          }
        }
        gObj.functions.push(fnObj);
      }
      def.groups[gId] = gObj;
    }
    return def;
  }

  function xmlEscape(s) {
    return String(s || "")
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;");
  }

  function applyAndDumpCaf(caf) {
    var hdr = caf.getSweHeader();
    var ident = hdr ? hdr.getCafIdent() : null;
    var cafId = ident ? padHex(ident.getId(), 8) : "00000000";
    var mainVer = ident ? padHex(ident.getMainVersion(), 3) : "000";
    var subVer = ident ? padHex(ident.getSubVersion(), 3) : "000";
    var patchVer = ident ? padHex(ident.getPatchVersion(), 3) : "000";
    var cafVer = mainVer + "_" + subVer + "_" + patchVer;

    var xmlFile = findXmlDefFile(cafId, mainVer, subVer, patchVer);
    var xmlStamp = xmlFile ? xmlFile.lastModified() : -1;
    var stateKey = String(xmlStamp);

    if (processedCafs.containsKey(caf) && String(processedCafs.get(caf)) === stateKey) {
      return false;
    }
    processedCafs.put(caf, stateKey);

    var tag = "CAFD_" + cafId + "_" + mainVer + "_" + subVer + "_" + patchVer;
    if (RUNTIME_DIR && !new File(DEF_DIR, tag + ".xml").exists()) {
      requestDefinition(caf, tag, new File(RUNTIME_DIR, "cafd_" + cafId + "_" + mainVer + "_" + subVer + "_" + patchVer + ".xml.gz"));
    }
    seenCafs.put(caf, true);

    var def = null;
    try {
      def = loadXmlDef(xmlFile);
    } catch (eXml) {
      log("Error loading XML definition for CAFD_" + cafId + ": " + eXml);
    }

    if (hdr) {
      hdr.setEcuName((def && def.ecu) ? def.ecu : ("CAFD_" + cafId));
    }

    var data = caf.getData();
    if (!data) return true;
    var dgs = data.getDatagroup();
    if (!dgs) return true;

    var dumpSb = new java.lang.StringBuilder();
    dumpSb.append('<?xml version="1.0" encoding="utf-8"?>\r\n');
    dumpSb.append('<CafdDefinition schemaVersion="1" ecu="' + xmlEscape(hdr ? hdr.getEcuName() : "ECU") + '" cafdId="' + cafId + '" mainVersion="' + mainVer + '" subVersion="' + subVer + '" patchVersion="' + patchVer + '">\r\n');

    var uPack = loadUntrimmed(cafId);
    var untrimmedHits = 0;
    var posHits = 0;
    var transferHits = 0;
    var fnCounter = 1;
    var grpRenamed = 0;
    var fnRenamed = 0;
    var cpRenamed = 0;
    var interpUpdated = 0;

    for (var i = 0; i < dgs.size(); i++) {
      var dg = dgs.get(i);
      var addr = String(dg.getAddress() || "").toUpperCase();
      var gDef = (def && def.groups[addr]) ? def.groups[addr] : null;

      // PSdZ treats these names as structural metadata, not display labels.
      // Preserve the entire system group, including its original function names.
      var originalGroupName = String(dg.getName() || "");
      var proposedGroupName = (gDef && gDef.name) ? String(gDef.name) : "";
      var reservedGroupName = /^(TL_ID|CAF_ID|SIGNATURE)$/i;
      var systemGroup = false;
      try {
        systemGroup = String(dg.getDatagroupClass()).toUpperCase() === "SYSTEM";
      } catch (eGroupClass) {
        // Older JAXB models may expose the class differently; names are a fallback.
      }
      if (systemGroup || reservedGroupName.test(originalGroupName) ||
          reservedGroupName.test(proposedGroupName)) {
        continue;
      }

      if (gDef && gDef.name) {
        dg.setName(gDef.name);
        grpRenamed++;
      } else if (!dg.getName() || String(dg.getName()) === ".") {
        dg.setName("Group_" + addr);
        grpRenamed++;
      }

      var uG = null, tG = null;     // tG: transferred names realign decided for exactly this layout
      if (uPack) {
        var uFns = dg.getFunction();
        if (uFns && uFns.size() > 0) {
          var uH = addr + "|" + layoutHash(uFns);
          uG = uPack.groups[uH] || null;
          tG = uPack.tgroups[uH] || null;
        }
        if (isPlaceholder(dg.getName())) {
          var uGName = (uG && uG.G) || (tG && tG.G) || uPack.fallback[addr];
          if (uGName && reservedGroupName.test(uGName)) uGName = null;   // a SYSTEM name from another version
          if (uGName) { dg.setName(uGName); untrimmedHits++; }
        }
      }

      var grpNameForDump = String(dg.getName());
      dumpSb.append('  <Group id="' + addr + '" name="' + xmlEscape(grpNameForDump) + '">\r\n');

      var fns = dg.getFunction();
      if (fns) {
        for (var j = 0; j < fns.size(); j++) {
          var fn = fns.get(j);
          var si = fn.getStorageInfo();
          var start = (si && si.getStart()) ? si.getStart().intValue() : 0;
          var end = (si && si.getEnd()) ? si.getEnd().intValue() : start;
          var maskStr = (si && si.getMask() && si.getMask().getValue()) ? String(si.getMask().getValue()) : "11111111b";

          // Several functions share a byte with different masks: identity is (start, end, mask).
          var matchedFnDef = null;
          if (gDef && gDef.functions) {
            var nm = normMask(maskStr);
            var byPos = [];
            for (var m = 0; m < gDef.functions.length; m++) {
              var cand = gDef.functions[m];
              if (cand.start === start && cand.end === end) {
                if (cand.mask === nm) { matchedFnDef = cand; break; }
                byPos.push(cand);
              }
            }
            // legacy hand-made files (no real masks): accept a unique start/end match.
            // Generated files are exact, so never fall back for them.
            if (!matchedFnDef && !def.generated && byPos.length === 1) {
              matchedFnDef = byPos[0];
            }
            if (!matchedFnDef && fns.size() === 1 && gDef.functions.length === 1) {
              matchedFnDef = gDef.functions[0];
            }
          }

          if (matchedFnDef && matchedFnDef.name) {
            fn.setName(matchedFnDef.name);
            if (matchedFnDef.comment) fn.setComment(matchedFnDef.comment);
            fnRenamed++;
          } else if (!fn.getName() || String(fn.getName()) === ".") {
            var autoName = grpNameForDump + "_Byte_" + start + (end > start ? ("_" + end) : "");
            fn.setName(autoName);
            fnRenamed++;
          }
          var uKey = start + "|" + end + "|" + normMask(maskStr);
          var posMatch = null, vG = uG;     // vG: the package group whose value names this function uses
          var fnHexes = {};
          if (uPack) {
            var cpsH = fn.getCondParam();
            if (cpsH) for (var kh = 0; kh < cpsH.size(); kh++) {
              var hh = extractTValueHex(cpsH.get(kh).getValues());
              if (hh) fnHexes[String(hh).toUpperCase()] = true;
            }
          }
          var addNote = function (note) {
            var oc = fn.getComment() ? String(fn.getComment()) : "";
            fn.setComment(oc ? oc + " | " + note : note);
          };
          if (uG && uG.F[uKey] && isPlaceholder(fn.getName())) {
            var vPick = pickName(uG.W[uKey], uG.F[uKey], cafVer);
            var vOk = namesValues(uG, uKey, fnHexes, false);
            if (vOk && vPick.proven) fn.setName(vPick.n);
            else {
              fn.setName(vPick.n + POS_MARK);
              if (!vOk) addNote(VALUES_NOTE);
              if (!vPick.proven) addNote(versionsNote(vPick.near));
            }
            var eRej = esysPlusName(uPack, addr, uKey, vPick.n);
            if (eRej) addNote(esysPlusNameNote(eRej));
            untrimmedHits++;
          } else if (tG && tG.F[uKey] && !(uG && uG.F[uKey]) && isPlaceholder(fn.getName())
                     && namesValues(tG, uKey, fnHexes, true)) {
            // a layout realign decided (ocm/untrimmed.py): its name for this field
            fn.setName(tG.F[uKey] + POS_MARK);
            addNote(TRANSFER_NOTE);
            vG = tG;
            untrimmedHits++;
            transferHits++;
          } else if (!tG && !(uG && uG.F[uKey]) && isPlaceholder(fn.getName())
                     && (posMatch = transferMatch(uPack, addr, uKey, fnHexes))) {
            // E-Sys Plus names by field only for layouts realign didn't decide; where it decided and left this field
            // out, BMW's own name by field below may still apply, as in build_defdb (apply_untrimmed_fields)
            fn.setName(posMatch.n + POS_MARK);   // posMatch.v now holds its value names
            addNote(TRANSFER_NOTE);
            vG = null;
            untrimmedHits++;
            transferHits++;
          } else if (uPack && !(uG && uG.F[uKey])) {
            posMatch = fieldMatch(uPack, addr, uKey, fnHexes);
            if (posMatch && isPlaceholder(fn.getName())) {
              fn.setName(posMatch.n + POS_MARK);
              addNote(POS_NOTE);
              var pRej = esysPlusName(uPack, addr, uKey, posMatch.n);
              if (pRej) addNote(esysPlusNameNote(pRej));
              untrimmedHits++;
              posHits++;
            } else if (posMatch && String(fn.getName()).toLowerCase() !== posMatch.n.toLowerCase()
                       && String(fn.getName()).toLowerCase() !== (posMatch.n + POS_MARK).toLowerCase()) {
              posMatch = null;  // named otherwise (definition, cheat sheet): keep its values as they are
            }
          }

          var defHex = extractTValueHex(fn.getDefVal());
          var fnIdHex = padHex(java.lang.Integer.toHexString(fnCounter++), 16);
          dumpSb.append('    <Function name="' + xmlEscape(fn.getName()) + '" id="' + fnIdHex + '" start="' + start + '" end="' + end + '" mask="' + xmlEscape(maskStr) + '" comment="' + xmlEscape(fn.getComment() || "") + '">\r\n');
          if (defHex) {
            dumpSb.append('      <Default>' + defHex + '</Default>\r\n');
          }

          var cps = fn.getCondParam();
          var hexToLabel = {};
          if (cps) {
            for (var k = 0; k < cps.size(); k++) {
              var cp = cps.get(k);
              var cpHex = extractTValueHex(cp.getValues());
              var wertIdx = k + 1;
              var wertNum = (wertIdx < 10 ? "0" : "") + wertIdx;
              var defaultWertLabel = "wert_" + wertNum;

              // Prefer the label for this exact condParam position (same hex can appear in several werte),
              // provided the hex still agrees; fall back to the hex lookup. (Custom 6DF0 LED labels now
              // live in names_user.tsv and arrive through the generated definitions.)
              var customLabel = null;
              if (matchedFnDef) {
                var bi = matchedFnDef.byIdx[k];
                if (bi && (!bi.code || !cpHex || bi.code === cpHex)) customLabel = bi.label;
                if (!customLabel && cpHex && matchedFnDef.values[cpHex]) customLabel = matchedFnDef.values[cpHex];
              }

              var finalLabel = customLabel ? customLabel : defaultWertLabel;
              var uVal = (vG && cpHex) ? vG.V[uKey + "|" + cpHex] : null;
              if (vG && cpHex && vG.X && vG.X[uKey + "|" + cpHex]) uVal = pickName(vG.X[uKey + "|" + cpHex], uVal, cafVer).n;
              if (!uVal && posMatch && cpHex) uVal = posMatch.v[String(cpHex).toUpperCase()] || null;
              if (uVal && isPlaceholder(finalLabel)) {
                var hintAt = finalLabel.indexOf("[");
                finalLabel = defaultWertLabel + " " + uVal + (hintAt >= 0 ? " " + finalLabel.substring(hintAt) : "");
                untrimmedHits++;
              }
              cp.setParamName(finalLabel);
              cpRenamed++;
              if (cpHex && !hexToLabel[cpHex]) {
                hexToLabel[cpHex] = finalLabel;
              }

              if (cpHex) {
                dumpSb.append('      <Value code="' + cpHex + '" label="' + xmlEscape(finalLabel) + '" />\r\n');
              }
            }
          }

          try {
            var interp = fn.getInterpretation();
            if (interp) {
              var interpHex = extractTValueHex(interp.getValues());
              if (interpHex && hexToLabel[interpHex]) {
                interp.setParamName(hexToLabel[interpHex]);
                interpUpdated++;
              } else if (!interp.getParamName() || String(interp.getParamName()) === ".") {
                interp.setParamName("custom_wert");
                interpUpdated++;
              }
            }
          } catch (eInterp) {}

          dumpSb.append('    </Function>\r\n');
        }
      }
      dumpSb.append('  </Group>\r\n');
    }
    dumpSb.append('</CafdDefinition>\r\n');

    var stats = " (groups=" + grpRenamed + ", fns=" + fnRenamed + ", values=" + cpRenamed + ", read=" + interpUpdated
      + ", untrimmed=" + untrimmedHits + (posHits ? " incl. " + posHits + " by field position" : "")
      + (transferHits ? " incl. " + transferHits + " transferred (unverified)" : "") + ")";
    var pending = runtimeState.get(tag) === "pending" ? "; full labels follow once its definition is built" : "";
    if (!def && untrimmedHits) log("Labelled " + tag + " from untrimmed names only" + stats + pending);
    else if (!def) log("No definition for " + tag + (pending || ": press Build definitions, or see runtime_defs.log"));
    else log("Labelled " + tag + stats);
    if (DUMP_DIR) {
      try {
        var bw = new BufferedWriter(new FileWriter(new File(DUMP_DIR, tag + "_applied.xml")));
        bw.write(dumpSb.toString());
        bw.close();
      } catch (eDump) {
        log("Error writing dump file: " + eDump);
      }
    }

    return true;
  }

  // FP_<main series>.xml: in the configured series' definitions folder, or in that main series' own folder
  // (workspace\definitions\<series>, where an FP of another series is built on demand).
  function fpXmlFile(mainSeries) {
    var f = new File(DEF_DIR, "FP_" + mainSeries + ".xml");
    if (f.exists()) return f;
    var g = new File(new File(new File(DEF_DIR).getParentFile(), mainSeries), "FP_" + mainSeries + ".xml");
    return g.exists() ? g : null;
  }

  // The FP (vehicle profile) of a car whose main series has no FP definition yet: build one in the background with
  // ocm/runtime_defs.py --prepare --series <series> (FA->FP mapping from your psdzdata + criteria labels), using
  // the E-Sys that's running. The next tick relabels the FP view when the file appears.
  function requestFpDefinition(mainSeries) {
    var tag = "FP_" + mainSeries;
    if (!runtimeExec || !PYTHON || !TOOLS || runtimeState.containsKey(tag)) return;
    runtimeState.put(tag, "pending");
    log("Building the vehicle profile labels for main series " + mainSeries + " in the background");
    runtimeExec.submit(new java.lang.Runnable({ run: function () {
      var t0 = System.currentTimeMillis();
      try {
        var esysDir = new File(String(System.getProperty("java.home"))).getParentFile().getPath();   // <E-Sys>\jre -> <E-Sys>
        var pb = new java.lang.ProcessBuilder(Java.to([PYTHON, "-u", new File(TOOLS, "runtime_defs.py").getPath(),
                                                       "--prepare", "--series", mainSeries, "--esys-dir", esysDir],
                                                      "java.lang.String[]"));
        pb.redirectErrorStream(true);
        pb.redirectOutput(java.lang.ProcessBuilder.Redirect.appendTo(new File(LOG_FILE.getParentFile(), "runtime_defs.log")));
        pb.environment().put("PYTHONIOENCODING", "utf-8");
        var rc = pb.start().waitFor();
        runtimeState.put(tag, rc === 0 && fpXmlFile(mainSeries) ? "done" : "failed");
        log((rc === 0 && fpXmlFile(mainSeries) ? "Built the vehicle profile labels for " : "Building the vehicle profile labels failed for ")
            + mainSeries + " (" + ((System.currentTimeMillis() - t0) / 1000).toFixed(1) + "s"
            + (rc === 0 ? "" : ", exit " + rc + ", see runtime_defs.log") + ")");
      } catch (eRun) {
        runtimeState.put(tag, "failed");
        log("Building the vehicle profile labels failed for " + mainSeries + ": " + eRun);
      }
    }}));
  }

  function loadFpXmlDef(mainSeries) {
    var f = fpXmlFile(mainSeries);
    if (!f) return null;

    var dbf = DocumentBuilderFactory.newInstance();
    var db = dbf.newDocumentBuilder();
    var doc = db.parse(f);
    var root = doc.getDocumentElement();

    var def = {
      file: f.getAbsolutePath(),
      lastModified: f.lastModified(),
      categories: {}
    };

    var catNodes = root.getElementsByTagName("Category");
    for (var i = 0; i < catNodes.getLength(); i++) {
      var cEl = catNodes.item(i);
      var cVal = String(cEl.getAttribute("val"));
      var cName = String(cEl.getAttribute("name") || "");
      var cObj = { name: cName, crits: {} };

      var critNodes = cEl.getElementsByTagName("Crit");
      for (var j = 0; j < critNodes.getLength(); j++) {
        var crEl = critNodes.item(j);
        var crVal = String(crEl.getAttribute("val"));
        var crName = String(crEl.getAttribute("name") || "");
        if (crVal && crName) {
          cObj.crits[crVal] = crName;
        }
      }
      def.categories[cVal] = cObj;
    }
    return def;
  }

  function applyAndDumpFp(fp) {
    var hdr = fp.getHeader();
    var mainSeries = (hdr && hdr.getMainSeries()) ? String(hdr.getMainSeries()) : SERIES;
    var fpFile = fpXmlFile(mainSeries);
    // "|en": labels kept in English (an earlier agent.js put them in the launcher's language: label them again)
    var stateKey = (fpFile ? String(fpFile.lastModified()) : "none") + "|en";
    if (!fpFile) requestFpDefinition(mainSeries);

    if (processedFps.containsKey(fp) && String(processedFps.get(fp)) === stateKey) {
      return false;
    }
    processedFps.put(fp, stateKey);

    var sfp = fp.getStandardFP();
    if (!sfp) return false;
    var cats = sfp.getCat();
    if (!cats) return false;

    var fpDef = null;
    try {
      fpDef = loadFpXmlDef(mainSeries);
    } catch (eFpXml) {
      log("Error loading FP XML definition: " + eFpXml);
    }

    var catRenamed = 0;
    var critRenamed = 0;

    var sb = new java.lang.StringBuilder();
    sb.append('<?xml version="1.0" encoding="utf-8"?>\r\n');
    sb.append('<FpDump mainSeries="' + mainSeries + '" series="' + (hdr ? hdr.getSeries() : "") + '" ver="' + (hdr ? (hdr.getMajorVersion() + "_" + hdr.getMinorVersion() + "_" + hdr.getPatchVersion()) : "") + '">\r\n');
    for (var i = 0; i < cats.size(); i++) {
      var cat = cats.get(i);
      var cValStr = String(cat.getVal());
      var cDef = (fpDef && fpDef.categories[cValStr]) ? fpDef.categories[cValStr] : null;
      if (cDef && cDef.name) {
        cat.setName(cDef.name);
        cat.setNameEN(cDef.name);
        catRenamed++;
      }

      sb.append('  <Category val="' + cValStr + '" name="' + xmlEscape(cat.getName()) + '" nameEN="' + xmlEscape(cat.getNameEN()) + '">\r\n');
      var crits = cat.getCrit();
      if (crits) {
        for (var j = 0; j < crits.size(); j++) {
          var crit = crits.get(j);
          var crValStr = String(crit.getVal());
          var crLabel = (cDef && cDef.crits[crValStr]) ? cDef.crits[crValStr] : null;
          if (crLabel) {
            crit.setName(crLabel);
            crit.setNameEN(crLabel);
            critRenamed++;
          }
          sb.append('    <Crit val="' + crValStr + '" value="' + xmlEscape(crit.getValue()) + '" name="' + xmlEscape(crit.getName()) + '" nameEN="' + xmlEscape(crit.getNameEN()) + '" />\r\n');
        }
      }
      sb.append('  </Category>\r\n');
    }
    sb.append('</FpDump>\r\n');

    if (DUMP_DIR) {
      try {
        var bw = new BufferedWriter(new FileWriter(new File(DUMP_DIR, "current_fp.xml")));
        bw.write(sb.toString());
        bw.close();
      } catch (eFpDump) {}
    }
    log("Labelled FP " + mainSeries + " (categories=" + catRenamed + ", criteria=" + critRenamed + ")");
    return true;
  }

  // E-Sys's FDL tree node class: gui.fdl.Fdl1TreeNode up to 25.x, gui.fdl.model.Fdl1TreeNode from 26.04 on
  var FDL1_TREE_NODE = (function () {
    var names = ["com.bmw.esys.gui.fdl.model.Fdl1TreeNode", "com.bmw.esys.gui.fdl.Fdl1TreeNode"];
    for (var i = 0; i < names.length; i++) {
      try { return Java.type(names[i]); } catch (e) {}
    }
    return null;
  })();

  function refreshTreeNodesRecursively(model, node) {
    if (!node) return;
    try {
      var uo = (typeof node.getUserObjectNoWrapper === "function") ? node.getUserObjectNoWrapper() : null;
      if (uo && uo.getClass().getName() === "com.bmw.esys.domain.jaxb.caf1.TInterpretations") {
        if (node.getChildCount() > 0 && FDL1_TREE_NODE) {
          FDL1_TREE_NODE.setInterpretationSelectionList(node.getChildAt(0));
        }
      } else if (uo && legacyInterpClass !== null && legacyInterpClass.isInstance(uo) && node.getChildCount() > 0) {
        // E-Sys 3.x: the "Ausgelesen" (read) value's dropdown still lists the old value names after renaming,
        // and E-Sys then can't draw or expand the node. Rebuild it the same way (3.x's FDLTreeNode).
        com.bmw.esys.gui.coding.FDLTreeNode.setInterpretationSelectionList(node.getChildAt(0));
      }
    } catch (eSetList) {}

    try {
      model.nodeChanged(node);
    } catch (eNC) {}

    try {
      var cnt = node.getChildCount();
      for (var i = 0; i < cnt; i++) {
        refreshTreeNodesRecursively(model, node.getChildAt(i));
      }
    } catch (eChildren) {}
  }

  // E-Sys Open Connection is an SWT dialog. Walk SWT shells on the SWT UI thread
  // and append the chassis belonging to each TargetSelector VehicleInfo.
  // Mapping is supplied by Python from psdzdata's SERIES_CHASSIS table.
  var targetSeries = {};
  var SWTDisplay = null, SWTComposite = null, SWTList = null, SWTTable = null;
  try {
    targetSeries = JSON.parse(String(System.getProperty("ocm.targetSeries") || "{}"));
    SWTDisplay = Java.type("org.eclipse.swt.widgets.Display");
    SWTComposite = Java.type("org.eclipse.swt.widgets.Composite");
    SWTList = Java.type("org.eclipse.swt.widgets.List");
    SWTTable = Java.type("org.eclipse.swt.widgets.Table");
  } catch (eSwtTypes) {
    var swtCount = String(System.getProperty("ocm.swtClasspathCount") || "0");
    log("TargetSelector SWT support unavailable: " + eSwtTypes + " (SWT JARs added to classpath=" + swtCount + ")");
  }
  var swtQueued = false;
  // Target rows read "TargetSelector: Project=F001_26_03_550_V_004_000_000, VehicleInfo=F001"; we add the chassis
  // that connect with that target: "... VehicleInfo=F001 // Series = F01, F02, F03, F04, F07, RR4, RR5, RR6".
  // The VehicleInfo=..._DIRECT rows get nothing.
  var targetChassis = {};
  try { targetChassis = JSON.parse(String(System.getProperty("ocm.targetChassis") || "{}")); } catch (eTc) {}
  var TARGET_MARK = " // Series = ";
  var TARGET_SEEN = " // Series";        // also rows marked by an older agent before a hot reload
  function targetSuffix(text) {
    var m = /(?:^|[, ]+)VehicleInfo=([^, ]+)/.exec(String(text || ""));
    if (!m || /_DIRECT$/i.test(m[1])) return null;     // _DIRECT rows stay as E-Sys shows them
    var list = targetChassis[m[1]];
    return list && list.length ? TARGET_MARK + list.join(", ") : null;
  }
  // E-Sys 26.x: Open Connection is Swing. Its target JList gets a renderer that appends the chassis to each row
  // (display only: the list's TargetSelector objects and what Connect uses stay E-Sys's own).
  function installTargetListRenderer(list) {
    if (list.getClientProperty("ocm.targetRenderer")) return;
    var base = list.getCellRenderer();
    if (!base) return;
    var wrapper = new javax.swing.ListCellRenderer({
      getListCellRendererComponent: function (l, value, index, sel, focus) {
        var c = base.getListCellRendererComponent(l, value, index, sel, focus);
        try {
          var lbl = firstLabel(c);
          if (lbl) {
            var txt = String(lbl.getText() || "");
            if (txt.indexOf(TARGET_SEEN) < 0) {
              var suf = targetSuffix(txt) || targetSuffix(String(value));
              if (suf) lbl.setText(/<\/html>\s*$/i.test(txt) ? txt.replace(/<\/html>\s*$/i, suf + "</html>") : txt + suf);
            }
          }
        } catch (eT) {}
        return c;
      }
    });
    list.putClientProperty("ocm.targetRenderer", wrapper);
    list.setCellRenderer(wrapper);
    log("Open Connection: chassis series shown in the target list (" + Object.keys(targetChassis).length + " targets)");
  }
  function isTargetList(list) {
    var m = list.getModel();
    if (!m || m.getSize() < 1) return false;
    var first = m.getElementAt(0);
    return first !== null && String(first.getClass().getName()) === "com.bmw.psdz.api.data.TargetSelector";
  }
  function seriesForTargetRow(text) {
    var m = /(?:^|[, ]+)VehicleInfo=([^, ]+)/.exec(String(text || ""));
    if (!m) return null;
    var key = m[1].replace(/_DIRECT$/i, "");
    var values = targetSeries[key];
    if (!values || !values.length) {
      log("TargetSelector: no Series mapping for VehicleInfo=" + key);
      return null;
    }
    return values;
  }
  function keyForLog(text) {
    var m = /(?:^|[, ]+)VehicleInfo=([^, ]+)/.exec(String(text || ""));
    return m ? m[1] : "unknown";
  }
  function annotateSwtControl(control) {
    try {
      if (SWTList && control instanceof SWTList) {
        var n = control.getItemCount();
        for (var i = 0; i < n; i++) {
          var oldText = String(control.getItem(i));
          if (oldText.indexOf("TargetSelector:") !== 0 || oldText.indexOf(", Series=") >= 0 || oldText.indexOf(TARGET_SEEN) >= 0) continue;
          var suf = targetSuffix(oldText), values = suf ? null : seriesForTargetRow(oldText);
          if (suf || values) {
            control.setItem(i, oldText + (suf || ", Series=" + values.join(", ")));
            log("TargetSelector Series appended: " + keyForLog(oldText));
          }
        }
      } else if (SWTTable && control instanceof SWTTable) {
        var items = control.getItems();
        for (var j = 0; j < items.length; j++) {
          var itemText = String(items[j].getText(0));
          if (itemText.indexOf("TargetSelector:") !== 0 || itemText.indexOf(", Series=") >= 0 || itemText.indexOf(TARGET_SEEN) >= 0) continue;
          var tSuf = targetSuffix(itemText), tableValues = tSuf ? null : seriesForTargetRow(itemText);
          if (tSuf || tableValues) items[j].setText(0, itemText + (tSuf || ", Series=" + tableValues.join(", ")));
        }
      }
      if (SWTComposite && control instanceof SWTComposite) {
        var kids = control.getChildren();
        for (var k = 0; k < kids.length; k++) annotateSwtControl(kids[k]);
      }
    } catch (eControl) {
      // A control can be disposed while the dialog is closing; retry on the next tick.
    }
  }
  function scanTargetSelector() {
    if (!SWTDisplay || swtQueued) return;
    try {
      var display = SWTDisplay.getDefault();
      if (!display || display.isDisposed()) return;
      swtQueued = true;
      display.asyncExec(new java.lang.Runnable({
        run: function() {
          try {
            if (display.isDisposed()) return;
            var shells = display.getShells();
            for (var i = 0; i < shells.length; i++) {
              if (!shells[i].isDisposed() && shells[i].isVisible()) annotateSwtControl(shells[i]);
            }
          } catch (eScanSwt) {
            log("TargetSelector SWT scan error: " + eScanSwt);
          } finally {
            swtQueued = false;
          }
        }
      }));
    } catch (eDisplay) {
      swtQueued = false;
      log("TargetSelector display lookup failed: " + eDisplay);
    }
  }

  // Storage info in E-Sys's FDL tree: every function row also shows where it is stored, e.g.
  // "R_GANG_AKUSTIK_ENABLE  [B9 M:0F]" (byte 9, mask 00001111b) or "[B12-15 M:FF]" for a multi-byte value.
  // Display only: the tree's renderer is wrapped, names and coding data stay exactly as they are, so name
  // matching (isPlaceholder, cheat sheets) is unaffected. Launch option -Docm.feature.storageinfo=0 turns it off.
  var JLabel = javax.swing.JLabel;
  function maskHex(m) {
    var s = String(m || "").trim();
    if (/^[01]+b$/i.test(s)) {
      var bits = s.substring(0, s.length - 1), hex = "";
      while (bits.length % 4) bits = "0" + bits;
      for (var i = 0; i < bits.length; i += 4) hex += parseInt(bits.substring(i, i + 4), 2).toString(16);
      while (hex.length % 2) hex = "0" + hex;
      return hex.toUpperCase();
    }
    return s.toUpperCase();
  }
  function storageInfoTag(node) {
    var uo = null;
    try { uo = node.getUserObjectNoWrapper(); } catch (e) { try { uo = node.getUserObject(); } catch (e2) {} }
    if (!uo) return null;
    try {   // the rows under a function (Anlieferungswert, wert_01, ...) carry the same object: tag the function only
      var par = node.getParent();
      if (par && (par.getUserObjectNoWrapper ? par.getUserObjectNoWrapper() : par.getUserObject()) === uo) return null;
    } catch (eP) {}
    var si = null;
    try { si = uo.getStorageInfo(); } catch (e3) { return null; }   // not a function node
    if (!si) return null;
    var st = si.getStart() ? si.getStart().intValue() : null;
    if (st === null) return null;
    var en = si.getEnd() ? si.getEnd().intValue() : st;
    var mk = (si.getMask() && si.getMask().getValue()) ? maskHex(si.getMask().getValue()) : "FF";
    return "[B" + st + (en > st ? "-" + en : "") + " M:" + mk + "]";
  }
  function firstLabel(c) {
    if (c instanceof JLabel) return c;
    if (c instanceof Container) {
      var kids = c.getComponents();
      for (var i = 0; i < kids.length; i++) { var l = firstLabel(kids[i]); if (l) return l; }
    }
    return null;
  }
  function installStorageInfoRenderer(tree) {
    if (!STORAGE_INFO) return;
    var base = tree.getCellRenderer();
    var tagState = siShown() ? "1" : "0";
    if (base && base === tree.getClientProperty("ocm.storageInfoRenderer")) {          // already ours
      if (tree.getClientProperty("ocm.siTagState") !== tagState) {                       // Storage Info ticked / unticked
        tree.putClientProperty("ocm.siTagState", tagState);
        tree.treeDidChange(); tree.revalidate(); tree.repaint();
      }
      return;
    }
    tree.putClientProperty("ocm.siTagState", tagState);
    if (!base) return;
    var wrapper = new javax.swing.tree.TreeCellRenderer({
      getTreeCellRendererComponent: function (t, value, sel, exp, leaf, row, focus) {
        var c = base.getTreeCellRendererComponent(t, value, sel, exp, leaf, row, focus);
        try {
          var nodesInUse = t.getClientProperty("ocm.siRoot") === t.getModel().getRoot();   // SpeicherInfo branch shown instead
          var tag = siShown() && !nodesInUse ? storageInfoTag(value) : null, lbl = tag ? firstLabel(c) : null;
          if (lbl) {
            var txt = String(lbl.getText() || "");
            if (/<\/html>\s*$/i.test(txt)) lbl.setText(txt.replace(/<\/html>\s*$/i, "&nbsp;&nbsp;" + tag + "</html>"));
            else if (txt.indexOf(tag) < 0) lbl.setText(txt + "  " + tag);
          }
        } catch (eTag) {}
        return c;
      }
    });
    tree.putClientProperty("ocm.storageInfoRenderer", wrapper);
    tree.setCellRenderer(wrapper);   // also makes the tree re-measure its rows for the longer text
    log("Storage info shown in FDL tree (renderer " + base.getClass().getName() + ")");
  }

  // Option titles in E-Sys's vehicle order (FA) trees: Coding > Vehicle Order and the FA editor show an option of the
  // SALAPA list as "1CB - CO2 content" instead of the bare code. Display only: the FA is not touched. Titles come from
  // data\fa\codes.tsv.gz (ISTA / KIS, the FA Helper's table), else data\sa_titles.tsv.
  var SA_TITLES = null;
  function saTitles() {
    if (SA_TITLES) return SA_TITLES;
    SA_TITLES = {};
    var data = TOOLS ? new File(new File(TOOLS).getParentFile(), "data") : null;
    if (!data) return SA_TITLES;
    function read(file, gz, col) {
      if (!file.isFile()) return 0;
      var n = 0, r = null;
      try {
        var ins = new java.io.FileInputStream(file);
        r = new java.io.BufferedReader(new java.io.InputStreamReader(gz ? new java.util.zip.GZIPInputStream(ins, 65536) : ins, "UTF-8"), 65536);
        var line;
        while ((line = r.readLine()) !== null) {
          var f = String(line).split("\t");
          if (f.length <= col || !f[col] || f[0].charAt(0) === "#" || f[0] === "code" || SA_TITLES[f[0]]) continue;
          SA_TITLES[f[0]] = f[col]; n++;
        }
      } catch (eR) { log("Option titles: " + file.getName() + ": " + eR); }
      finally { try { if (r) r.close(); } catch (eC) {} }
      return n;
    }
    var n = read(new File(new File(data, "fa"), "codes.tsv.gz"), true, 2) + read(new File(data, "sa_titles.tsv"), false, 1);
    log("Option titles for the vehicle order: " + n + " codes");
    return SA_TITLES;
  }
  function isSaCodeNode(node) {
    try {
      var par = node.getParent(), puo = par ? uoOf(par) : null;
      // a code under SALAPA-Element, HO-Wort or E-Wort: all three have titles in the code table
      if (puo) return /\$(Sa|Ho|E)Codes$/.test(String(puo.getClass().getName()));
      return par ? /^(SALAPA|HO-?Wort|E-?Wort)/i.test(String(par)) : false;
    } catch (e) { return false; }
  }
  // "Options..." in the right-click menu of E-Sys's FA tree (its FalView's own addContextMenu): every option code,
  // the FA's own ticked, to add or remove (esys/fahelper.js, which registers ocm.faOptions).
  var FA_MENU_VERSION = "4";   // bump when the menu item changes, so a hot reload swaps the one already in the menu
  function addFaOptionsMenu(tree) {
    var v = tree.getParent(), n = 0;
    while (v && n < 6 && !(typeof v.addContextMenu === "function" && /\.FalView$/.test(String(v.getClass().getName())))) { v = v.getParent(); n++; }
    if (!v || n >= 6) return;
    if (v.getClientProperty("ocm.faOptionsVersion") === FA_MENU_VERSION) return;
    var old = v.getClientProperty("ocm.faOptionsMenu");
    if (old) {   // an item or action from an earlier agent.js (hot reload): take it out of the view's menu lists
      ["contextMenuItems", "contextMenuActions"].forEach(function (name) {
        try {
          var f = Java.type("com.bmw.esys.gui.AbstractTreeView").class.getDeclaredField(name);
          f.setAccessible(true); f.get(v).remove(old);
        } catch (eOld) {}
      });
    }
    // E-Sys 22.x on take a menu item (addContextMenu(JMenuItem)); E-Sys 3.x only an Action, whose menu item E-Sys
    // makes each time the menu opens (its name, tooltip and enabled state are kept in step below)
    var takesItem = false;
    try { v.getClass().getMethod("addContextMenu", javax.swing.JMenuItem.class); takesItem = true; } catch (eSig) {}
    var view = v;
    var item = new javax.swing.JMenuItem("Options... (add / remove)"), kind = null;
    var LABEL = { sa: "Options (SALAPA)", ho: "HO-Wort", e: "E-Wort" };
    // the launcher's language (esys/i18n.js, loaded with the tools); English until it is there
    function tr(k) {
      var I = System.getProperties().get("ocm.i18n");
      if (I) try { return String(I.tr.apply(null, arguments)); } catch (eTr) {}
      var t = String(k);
      for (var a = 1; a < arguments.length; a++) t = t.split("{" + (a - 1) + "}").join(String(arguments[a]));
      return t;
    }
    // which code list the right-clicked node is in (E-Sys selects the node before it builds the menu)
    function kindAt() {
      var p = tree.getSelectionPath();
      if (!p) return null;
      for (var i = p.getPathCount() - 1; i >= 0; i--) {
        var nd = p.getPathComponent(i), uo = null;
        try { uo = uoOf(nd); } catch (eU) {}
        var cn = uo ? String(uo.getClass().getName()) : "", s = String(nd);
        if (/\$SaCodes$/.test(cn) || /^SALAPA/i.test(s)) return "sa";
        if (/\$HoCodes$/.test(cn) || /^HO-?Wort/i.test(s)) return "ho";
        if (/\$ECodes$/.test(cn) || /^E-?Wort/i.test(s)) return "e";
      }
      return null;
    }
    function run() {
      update();
      if (!kind) return;
      var fn = System.getProperties().get("ocm.faOptions");
      if (fn) fn(view, tree, kind);
      else javax.swing.JOptionPane.showMessageDialog(tree, tr("The FA tables aren't loaded (data\\fa): use Check for updates in ESYS_OpenLauncher_Free."));
    }
    var act = takesItem ? null : new (Java.extend(javax.swing.AbstractAction))({ actionPerformed: function () { run(); } });
    function update() {
      kind = kindAt();
      var text = kind ? tr("{0}... add / remove", kind === "sa" ? tr(LABEL[kind]) : LABEL[kind])
                      : tr("Options... (right-click SALAPA-Element, HO-Wort or E-Wort)");
      var tip = tr("ESYS_OpenLauncher_Free: every code of this list, with this FA's ticked; tick to add, untick to remove");
      item.setEnabled(!!kind); item.setText(text); item.setToolTipText(tip);
      if (act) {
        act.putValue(javax.swing.Action.NAME, text);
        act.putValue(javax.swing.Action.SHORT_DESCRIPTION, tip);
        act.setEnabled(!!kind);
      }
    }
    update();
    tree.addTreeSelectionListener(function () { try { update(); } catch (eS) {} });
    item.addActionListener(function () { run(); });
    if (act) view.addContextMenu(act); else view.addContextMenu(item);
    view.putClientProperty("ocm.faOptionsMenu", act || item);
    view.putClientProperty("ocm.faOptionsVersion", FA_MENU_VERSION);
    log("\"Options...\" added to the FA tree's right-click menu");
  }
  var FA_TITLE_VERSION = "4";   // bump when the tree's titles change, so a hot reload puts the new renderer in
  function installFaTitleRenderer(tree) {
    try { addFaOptionsMenu(tree); } catch (eMenu) {   // once per tree, not on every scan
      if (tree.getClientProperty("ocm.faMenuError") !== String(eMenu)) {
        tree.putClientProperty("ocm.faMenuError", String(eMenu));
        log("FA options menu: " + eMenu);
      }
    }
    var base = tree.getCellRenderer();
    if (base && base === tree.getClientProperty("ocm.faTitleRenderer") &&
        String(tree.getClientProperty("ocm.faTitleVersion") || "") !== FA_TITLE_VERSION) {
      // ours, from an earlier agent.js: back to E-Sys's own renderer (an older one that didn't keep it stays
      // underneath: its titles leave "code - title" rows alone)
      base = tree.getClientProperty("ocm.faTitleBase") || base;
      tree.putClientProperty("ocm.faTitleRenderer", null);
    }
    var lang = "";
    try { var I18N = java.lang.System.getProperties().get("ocm.i18n"); lang = I18N && I18N.lang ? String(I18N.lang()) : ""; } catch (eL) {}
    if (base && base === tree.getClientProperty("ocm.faTitleRenderer")) {
      // titles in a new launcher language: rows measured for the old ones are measured again
      if (String(tree.getClientProperty("ocm.faTitleLang") || "") !== lang) {
        tree.putClientProperty("ocm.faTitleLang", lang);
        try {
          var m0 = tree.getModel();
          if (typeof m0.nodeChanged === "function")
            for (var r0 = 0; r0 < tree.getRowCount(); r0++) m0.nodeChanged(tree.getPathForRow(r0).getLastPathComponent());
        } catch (eM0) {}
      }
      return;
    }
    if (!base) return;
    tree.putClientProperty("ocm.faTitleLang", lang);
    var ourTip = null;   // the tooltip we put on the (shared) renderer label, taken off again on other rows
    var wrapper = new javax.swing.tree.TreeCellRenderer({
      getTreeCellRendererComponent: function (t, value, sel, exp, leaf, row, focus) {
        var c = base.getTreeCellRendererComponent(t, value, sel, exp, leaf, row, focus);
        try {
          var lbl = firstLabel(c), tip = null;
          var code = lbl && leaf ? String(lbl.getText() || "").trim() : "";
          if (/^[0-9A-Z]{3,4}$/.test(code) && isSaCodeNode(value)) {
            var title = saTitles()[code];   // English, like the rest of E-Sys's FA tree (not the launcher's language)
            if (title) { lbl.setText(code + " - " + title); tip = code + " - " + title; }
          }
          // a long title runs past a narrow panel: the whole title shows when the mouse is on the row
          if (lbl && tip) { lbl.setToolTipText(tip); ourTip = tip; }
          else if (lbl && ourTip !== null && String(lbl.getToolTipText()) === ourTip) lbl.setToolTipText(null);
        } catch (eT) {}
        return c;
      }
    });
    tree.putClientProperty("ocm.faTitleRenderer", wrapper);
    tree.putClientProperty("ocm.faTitleBase", base);
    tree.putClientProperty("ocm.faTitleVersion", FA_TITLE_VERSION);
    tree.setCellRenderer(wrapper);
    javax.swing.ToolTipManager.sharedInstance().registerComponent(tree);
    try {   // rows already shown keep the width measured for the bare code: measure them again for the title
      var mdl = tree.getModel();
      if (typeof mdl.nodeChanged === "function") {
        for (var r = 0; r < tree.getRowCount(); r++) mdl.nodeChanged(tree.getPathForRow(r).getLastPathComponent());
      }
    } catch (eM) {}
    log("Option titles shown in the vehicle order tree (renderer " + base.getClass().getName() + ")");
  }

  // Titles in E-Sys's SVT trees (Coding / TAL-Calculating SVT, SVT editor). Display only: the SVT is not touched.
  //   ECU:  "HU_NBT2 [0x63] - Headunit High"            title by diagnostic address, data\dtc\modules.tsv.gz
  //   part: "BTLD_00001FFD_007_039_008 > Bootloader NBTEVO (scharfsign.)"   KIS's description of that SGBM
  //         version (kis_titles.js, from the psdzdata's kiswb); without one, what its process class is.
  // Language: the launcher's (ocm.uiLanguage). ECU titles exist in English and German, KIS descriptions only as KIS
  // has them (mostly German); the process-class texts are translated.
  var UI_LANG = String(System.getProperty("ocm.uiLanguage") || "ko").toLowerCase();
  var MODULE_TITLES = null;
  function moduleTitles() {
    if (MODULE_TITLES) return MODULE_TITLES;
    MODULE_TITLES = {};
    var file = TOOLS ? new File(new File(new File(new File(TOOLS).getParentFile(), "data"), "dtc"), "modules.tsv.gz") : null;
    if (!file || !file.isFile()) return MODULE_TITLES;
    var de = UI_LANG === "de", r = null, n = 0;
    try {
      r = new java.io.BufferedReader(new java.io.InputStreamReader(
        new java.util.zip.GZIPInputStream(new java.io.FileInputStream(file)), "UTF-8"));
      var line;
      while ((line = r.readLine()) !== null) {
        var f = String(line).split("\t");
        if (f.length < 2 || !/^[0-9a-fA-F]+$/.test(f[0])) continue;
        var t = f[1].split("|"), title = de && t[1] ? t[1] : t[0];
        if (title) { MODULE_TITLES[parseInt(f[0], 16)] = title; n++; }
      }
    } catch (eR) { log("Module titles: " + eR); }
    finally { try { if (r) r.close(); } catch (eC) {} }
    log("Module titles for SVT trees: " + n + " addresses (" + (de ? "German" : "English") + ")");
    return MODULE_TITLES;
  }
  var SVT_ECU_UO = /^com\.bmw\.esys\.domain\.(svt\.cmp\.EcuIdentifierCompare|jaxb\.svt\.TStandardSVT\$Ecu)$/;
  var SVT_PART_UO = /^com\.bmw\.esys\.domain\.(svt\.cmp\.TPartIdentCompare|jaxb\.svt\.TSVK\$PartIdentification)$/;
  // What a part is by its process class (E-Sys's TProcessClass), when KIS has no description of it.
  // Only the classes whose meaning is clear; others (HWFR, SWFF, SWFK, SWFS, ONPS, TLRT, TPRG) stay as they are.
  var PROCESS_CLASSES = {
    HWEL: { en: "Hardware (electronics)", de: "Hardware (Elektronik)", ko: "하드웨어(전자부)" },
    HWAP: { en: "Hardware (add-on part)", de: "Hardware (Anbauteil)", ko: "하드웨어(부착 부품)" },
    BTLD: { en: "Bootloader", de: "Bootloader", ko: "부트로더" },
    BLUP: { en: "Bootloader update", de: "Bootloader-Update", ko: "부트로더 업데이트" },
    FLSL: { en: "Flash loader", de: "Flashloader", ko: "플래시 로더" },
    FLUP: { en: "Flash loader update", de: "Flashloader-Update", ko: "플래시 로더 업데이트" },
    SWFL: { en: "Software", de: "Software", ko: "소프트웨어" },
    SWUP: { en: "Software update package", de: "Software-Update-Paket", ko: "소프트웨어 업데이트 패키지" },
    SWIP: { en: "Software installation package", de: "Software-Installationspaket", ko: "소프트웨어 설치 패키지" },
    CAFD: { en: "Coding data", de: "Codierdaten", ko: "코딩 데이터" },
    GWTB: { en: "Gateway table", de: "Gateway-Tabelle", ko: "게이트웨이 테이블" },
    NAVD: { en: "Navigation data", de: "Navigationsdaten", ko: "내비게이션 데이터" },
    ENTD: { en: "Entertainment data", de: "Entertainment-Daten", ko: "엔터테인먼트 데이터" },
    IBAD: { en: "Integrated owner's manual", de: "Integrierte Betriebsanleitung", ko: "통합 사용설명서" },
    FAFP: { en: "Vehicle order / vehicle profile", de: "Fahrzeugauftrag / Fahrzeugprofil", ko: "차량 오더 / 차량 프로필" },
    FCFA: { en: "Enabling code (vehicle order)", de: "Freischaltcode (Fahrzeugauftrag)", ko: "활성화 코드(차량 오더)" },
    FCFN: { en: "Enabling code (function)", de: "Freischaltcode (Funktion)", ko: "활성화 코드(기능)" }
  };
  // KIS descriptions: one reader per E-Sys session, kept over hot reloads (it reads the KIS once, in the background)
  var SVT_TREES = [];
  function kisTitles() {
    var props = System.getProperties(), k = props.get("ocm.kisTitles");
    if (k) return k;
    try {
      var f = new File(SCRIPT_FILE.getParentFile(), "kis_titles.js");
      if (!f.exists()) return null;
      k = load(f.getPath())({ log: log });
      props.put("ocm.kisTitles", k);
    } catch (eK) { log("Part titles not loaded: " + eK); return null; }
    return k;
  }
  function remeasure(tree) {   // rows already shown keep their old measured width (longer text would be cut)
    try {
      var mdl = tree.getModel();
      if (typeof mdl.nodeChanged === "function") {
        for (var r = 0; r < tree.getRowCount(); r++) mdl.nodeChanged(tree.getPathForRow(r).getLastPathComponent());
      }
      tree.repaint();
    } catch (eM) {}
  }
  function svtUserObject(value) {
    var uo = uoOf(value);
    if (!uo) try { uo = value.getUserObject(); } catch (eU) {}
    return uo ? String(uo.getClass().getName()) : "";
  }
  function svtModuleText(text, value) {
    if (/ - | > /.test(text)) return null;
    var m = /^(\S+) \[0x([0-9a-fA-F]{1,2})\]/.exec(text);   // "AAG [0x71]...": E-Sys's ECU label
    if (m) {
      if (!SVT_ECU_UO.test(svtUserObject(value))) return null;
      var title = moduleTitles()[parseInt(m[2], 16)];
      return title ? m[0] + " - " + title + text.substring(m[0].length) : null;
    }
    var p = /^([A-Z]{4})_[0-9A-Fa-f]{8}_\d{3}_\d{3}_\d{3}/.exec(text);   // "CAFD_00001B29_006_006_065": a part
    if (!p || !SVT_PART_UO.test(svtUserObject(value))) return null;
    var kis = kisTitles(), d = kis ? kis.title(p[0]) : null;
    if (!d && PROCESS_CLASSES[p[1]]) d = PROCESS_CLASSES[p[1]][UI_LANG] || PROCESS_CLASSES[p[1]].en;
    return d ? p[0] + " > " + d + text.substring(p[0].length) : null;
  }
  function installSvtTitleRenderer(tree) {
    var base = tree.getCellRenderer();
    if (!base || base === tree.getClientProperty("ocm.svtTitleRenderer")) return;
    var wrapper = new javax.swing.tree.TreeCellRenderer({
      getTreeCellRendererComponent: function (t, value, sel, exp, leaf, row, focus) {
        var c = base.getTreeCellRendererComponent(t, value, sel, exp, leaf, row, focus);
        try {
          var lbl = firstLabel(c);
          var txt = lbl ? svtModuleText(String(lbl.getText() || ""), value) : null;
          if (txt) lbl.setText(txt);
        } catch (eT) {}
        return c;
      }
    });
    tree.putClientProperty("ocm.svtTitleRenderer", wrapper);
    tree.setCellRenderer(wrapper);
    remeasure(tree);
    SVT_TREES.push(new java.lang.ref.WeakReference(tree));
    var kis = kisTitles();
    if (kis && SVT_TREES.length === 1) kis.onReady(function () {   // KIS read in the background: show its titles
      for (var i = 0; i < SVT_TREES.length; i++) { var tr = SVT_TREES[i].get(); if (tr) remeasure(tr); }
    });
    log("Module titles shown in the SVT tree (renderer " + base.getClass().getName() + ")");
  }

  // SpeicherInfo in E-Sys's FDL tree. E-Sys 26.x no longer adds the "SpeicherInfo" branch under a function (older
  // versions did with psdz-wizard.jar), although its labels (SpeicherInfo / Start / Ende / Groesse / Maske) are still
  // there. We add that branch ourselves, built from E-Sys's own tree nodes, so it looks exactly like E-Sys 3.x:
  //   AIRBAG_FAHRER_1 > SpeicherInfo > Start=0, Ende=0, Groesse=less than unit, Maske=00000001b
  // A "Storage Info" check box in the FDL editor's Filter shows/hides it. Display only: the CAF data is not touched,
  // the nodes are read-only. Launch option -Docm.feature.storageinfo=0 turns it off.
  var SI_PROP = "StorageInfo";
  var DVTN = null;
  try { DVTN = Java.type("com.bmw.esys.gui.component.DefaultValidatingTreeNode"); } catch (eDv) {}
  function siFormat(kind) {
    try { return new (Java.type("com.bmw.esys.commons.format." + kind))(); } catch (eF) { return null; }
  }
  function siShown() { return String(System.getProperty("ocm.storageInfo.show", "1")) !== "0"; }
  function kidsOf(n) {   // every child, also those E-Sys's own filters hide right now
    var out = [];
    var all = typeof n.getUnfilteredChildCount === "function";
    var cnt = all ? n.getUnfilteredChildCount() : n.getChildCount();
    for (var i = 0; i < cnt; i++) out.push(all ? n.getUnfilteredChildAt(i) : n.getChildAt(i));
    return out;
  }
  function propOf(n) { try { return String(n.getUserObjectPropertyName()); } catch (e) { return ""; } }
  function uoOf(n) { try { return n.getUserObjectNoWrapper(); } catch (e) { return null; } }
  function siOf(uo) {
    if (!uo) return null;
    try { return typeof uo.getStorageInfo === "function" ? uo.getStorageInfo() : null; } catch (e) { return null; }
  }
  // E-Sys's tree nodes keep two child lists: the shown (filtered) one, which DefaultMutableTreeNode.remove works on, and
  // the full one its filters (Default Values, Parameter) rebuild the shown list from. A SpeicherInfo branch removed
  // only from the shown list stayed in the full one: ticking Storage Info again then found it "already there" and added
  // nothing, so it never came back. This takes it out of every child list of the node.
  function detachEverywhere(parent, child) {
    var gone = false;
    try { if (parent.getIndex(child) >= 0) { parent.remove(child); gone = true; } } catch (eR) {}
    for (var c = parent.getClass(); c !== null && !/^javax?\./.test(String(c.getName())); c = c.getSuperclass()) {
      var fs = c.getDeclaredFields();
      for (var i = 0; i < fs.length; i++) {
        try {
          if (java.lang.reflect.Modifier.isStatic(fs[i].getModifiers())) continue;
          fs[i].setAccessible(true);
          var v = fs[i].get(parent);
          if (v instanceof java.util.Collection) while (v.remove(child)) gone = true;
        } catch (eF) {}
      }
    }
    try { child.setParent(null); } catch (eP) {}
    return gone;
  }
  function siNodeOf(fnNode) {
    var kids = kidsOf(fnNode);
    for (var i = 0; i < kids.length; i++) if (propOf(kids[i]) === SI_PROP) return kids[i];
    return null;
  }
  function buildSiNode(fnNode, si) {
    var node = new DVTN(si, SI_PROP);
    fnNode.add(node);                                  // the label lookup needs the parent
    var big = siFormat("BigIntegerFormat"), str = siFormat("StringFormat");
    ["Start", "End", "Size", "Mask"].forEach(function (p) {
      if (typeof si["get" + p] !== "function") return;   // caf2/caf3 have no Size
      var v = si["get" + p]();
      if (v === null || v === undefined) return;
      var child;
      if (p === "Mask" && typeof v.getValue === "function") child = node.createPropertyTreeNode(v, "Value", str);  // caf1
      else child = node.createPropertyTreeNode(si, p, v instanceof java.math.BigInteger ? big : str);
      child.setEditable(false);
      node.add(child);
    });
    node.setEditable(false);
    return node;
  }
  // E-Sys only has SpeicherInfo labels for caf1. For caf2/caf3 CAFDs the same rows would read
  // "<...caf3.TStorageInfo-Start+Label>", so E-Sys's label bundle is wrapped: a missing caf2/caf3 storage-info key
  // is answered with its caf1 twin (same words, same language). Every other label is E-Sys's own.
  var SI_LABEL_TWIN = { StorageInfo: "TFunction-StorageInfo", Start: "TStorageInfo-Start", End: "TStorageInfo-End",
                        Size: "TStorageInfo-Size", Mask: "TStorageInfo$Mask-Value" };
  function ensureCaf23Labels() {
    try {
      var Msgs = Java.type("com.bmw.esys.gui.Messages");
      var fld = Msgs.class.getDeclaredField("bundleLabel");
      fld.setAccessible(true);
      var orig = fld.get(null);
      if (!orig) {                                       // E-Sys loads its label bundle on first use
        try { Msgs.getLabel("com.bmw.esys.domain.jaxb.caf1.TFunction-StorageInfo"); } catch (eInit) {}
        orig = fld.get(null);
      }
      if (!orig || orig.containsKey("ocm.storageInfo.wrapped")) return;
      var RB = Java.extend(java.util.ResourceBundle, {
        handleGetObject: function (key) {
          if (key === "ocm.storageInfo.wrapped") return "1";
          if (orig.containsKey(key)) return orig.getObject(key);
          var m = /^com\.bmw\.esys\.domain\.jaxb\.caf[23]\.[A-Za-z$]+-(StorageInfo|Start|End|Size|Mask)\+Label$/.exec(String(key));
          if (m) {
            var twin = "com.bmw.esys.domain.jaxb.caf1." + SI_LABEL_TWIN[m[1]] + "+Label";
            if (orig.containsKey(twin)) return orig.getObject(twin);
          }
          return null;
        },
        getKeys: function () { return orig.getKeys(); },
        getLocale: function () { return orig.getLocale(); }   // E-Sys reads it for a missing key's "<key>" text
      });
      fld.set(null, new RB());
    } catch (eLbl) {
      log("Storage info: caf2/caf3 labels not added: " + eLbl);
    }
  }
  // Adds (shown) or removes (hidden) the SpeicherInfo branch of every function in this tree. Returns the count changed.
  function syncStorageInfo(tree, root) {
    var model = tree.getModel(), show = siShown(), changed = 0;
    (function walk(n, parentUo) {
      var uo = uoOf(n), si = siOf(uo);
      // a function's own node: property rows under it (Comment, DefVal, ...) carry the same user object
      if (si && uo !== parentUo && propOf(n) !== SI_PROP) {
        var have = siNodeOf(n);
        if (show && have && n.getIndex(have) < 0) {     // left over in the full child list only (see detachEverywhere)
          detachEverywhere(n, have);
          have = null;
        }
        if (show && !have) {
          var made = buildSiNode(n, si);
          var idx = n.getIndex(made);
          if (idx >= 0 && typeof model.nodesWereInserted === "function") model.nodesWereInserted(n, Java.to([idx], "int[]"));
          changed++;
        } else if (!show && have) {
          var at = n.getIndex(have);
          detachEverywhere(n, have);
          if (at >= 0 && typeof model.nodesWereRemoved === "function") model.nodesWereRemoved(n, Java.to([at], "int[]"), Java.to([have], "java.lang.Object[]"));
          changed++;
        }
        return;                                       // nothing below a function needs a branch
      }
      var kids = kidsOf(n);
      for (var i = 0; i < kids.length; i++) walk(kids[i], uo);
    })(root, null);
    return changed;
  }
  function installStorageInfoNodes(tree, root) {
    if (!SI_NODES) return false;
    if (tree.getClientProperty("ocm.siFailedRoot") === root) return false;      // this CAFD: [B.. M:..] tags
    var state = siShown() ? "1" : "0";
    if (tree.getClientProperty("ocm.siRoot") === root && tree.getClientProperty("ocm.siState") === state) return true;
    try {
      if (!/\.caf1\./.test(String(uoOf(root).getClass().getName()))) ensureCaf23Labels();
      var n = syncStorageInfo(tree, root);
      tree.putClientProperty("ocm.siRoot", root);
      tree.putClientProperty("ocm.siState", state);
      if (n) log("Storage info: SpeicherInfo " + (state === "1" ? "added to " : "removed from ") + n + " functions in the FDL tree");
      return true;
    } catch (eSi) {
      log("Storage info nodes failed for this CAFD, showing [B.. M:..] tags instead: " + eSi);
      tree.putClientProperty("ocm.siFailedRoot", root);
      tree.putClientProperty("ocm.siRoot", null);
      return false;
    }
  }
  // "Storage Info" check box in front of "Default Values" in the FDL editor's Filter group (E-Sys 3.x had one).
  // The Filter group lives in CafViewerOperationPanel (E-Sys 26.x, getCheckBoxDeliveryValue) or, in E-Sys 3.x and
  // 22.x to 25.x, in CafFileNamePanel (getJCheckBoxAnlieferungswert): both get the box.
  var SI_FILTER_PANELS = { "com.bmw.esys.gui.caf.view.CafViewerOperationPanel": "getCheckBoxDeliveryValue",
                           "com.bmw.esys.gui.caf.CafFileNamePanel": "getJCheckBoxAnlieferungswert" };
  function siCheckBoxText(like) {
    try {   // E-Sys's own text for it (messages_en: "Storage Info"), in the language E-Sys runs in
      var rb = java.util.ResourceBundle.getBundle("com.bmw.esys.gui.messages", java.util.Locale.getDefault(),
                                                  like.getClass().getClassLoader());
      var t = String(rb.getString("CafFileNamePanel.SpeicherInfo.name"));
      if (t) return t;
    } catch (eRb) {}
    return "Storage Info";
  }
  function installStorageInfoFilter(panel) {
    if (!SI_NODES || panel.getClientProperty("ocm.siFilter")) return;
    var dv = null, getter = SI_FILTER_PANELS[String(panel.getClass().getName())] || "getCheckBoxDeliveryValue";
    try { dv = panel[getter](); } catch (eDv2) {}
    if (!dv) {
      // E-Sys 3.x and 22.x to 25.x declare getJCheckBoxAnlieferungswert package-private: a script cannot call it as
      // panel[getter](), which threw and left these versions without the box. Reflection can.
      try {
        var gm = panel.getClass().getDeclaredMethod(getter);
        gm.setAccessible(true);
        dv = gm.invoke(panel);
      } catch (eDv3) { log("Storage info: no Default Values box in " + panel.getClass().getName() + ": " + eDv3); return; }
    }
    var box = dv ? dv.getParent() : null;
    if (!box) return;
    var cb = new javax.swing.JCheckBox(siCheckBoxText(panel), siShown());
    cb.setName("ocm.storageInfo");
    cb.setOpaque(dv.isOpaque());
    cb.setFont(dv.getFont());
    cb.addActionListener(function () {
      System.setProperty("ocm.storageInfo.show", cb.isSelected() ? "1" : "0");
      var r = System.getProperties().get("ocm.tick");
      if (r) r.run();                                 // apply now instead of on the next tick
    });
    var at = 0, kids = box.getComponents();
    for (var i = 0; i < kids.length; i++) if (kids[i] === dv) at = i;
    box.add(cb, at);
    box.revalidate();
    box.repaint();
    panel.putClientProperty("ocm.siFilter", cb);
    log("Storage info: 'Storage Info' check box added to the FDL editor's Filter");
  }

  function scanContainer(comp) {
    if (!comp) return;
    if (comp instanceof javax.swing.JList) {
      try { if (isTargetList(comp)) installTargetListRenderer(comp); } catch (eTl) { log("Open Connection list: " + eTl); }
    }
    if (SI_NODES && SI_FILTER_PANELS.hasOwnProperty(String(comp.getClass().getName()))) {
      try { installStorageInfoFilter(comp); } catch (eSf) { log("Storage info filter: " + eSf); }
    }
    if (comp instanceof JTree) {
      try {   // SVT trees (Coding / TAL-Calculating SVT, SVT editor): E-Sys's renderers live in com.bmw.esys.gui.svt
        var rnd = comp.getCellRenderer();
        if (rnd && /^com\.bmw\.esys\.gui\.svt\./.test(String(rnd.getClass().getName()))) installSvtTitleRenderer(comp);
      } catch (eSvt) { log("Module titles: " + eSvt); }
      try {
        var model = comp.getModel();
        var root = model ? model.getRoot() : null;
        if (root && typeof root.getUserObjectNoWrapper === "function") {
          var uo = root.getUserObjectNoWrapper();
          if (uo) {
            var clsName = uo.getClass().getName();
            if (/^com\.bmw\.esys\.domain\.jaxb\.fal\./.test(clsName)) {
              try { installFaTitleRenderer(comp); } catch (eFa) { log("Option titles: " + eFa); }
            }
            if (/^com\.bmw\.esys\.domain\.jaxb\.caf[123]\.Caf[123]$/.test(clsName)) {
              if (!installStorageInfoNodes(comp, root)) installStorageInfoRenderer(comp);
            } else if (isLegacyCaf(uo)) installStorageInfoRenderer(comp);
            if (clsName === "com.bmw.esys.domain.jaxb.caf1.Caf1") {
              if (applyAndDumpCaf(uo)) {
                refreshTreeNodesRecursively(model, root);
                comp.treeDidChange();
                comp.revalidate();
                comp.repaint();
              }
            } else if (clsName === "com.bmw.esys.domain.jaxb.fp.TFzgProfil") {
              if (applyAndDumpFp(uo)) {
                refreshTreeNodesRecursively(model, root);
                comp.treeDidChange();
                comp.revalidate();
                comp.repaint();
              }
            } else if (isLegacyCaf(uo)) {             // E-Sys 3.x CAF / FDL view
              if (applyAndDumpCaf(uo)) {
                refreshTreeNodesRecursively(model, root);
                comp.treeDidChange();
                comp.revalidate();
                comp.repaint();
              }
            }
          }
        }
      } catch (eTree) {
        log("Tree scan error: " + eTree);
      }
    }
    if (comp instanceof Container) {
      var children = comp.getComponents();
      for (var i = 0; i < children.length; i++) {
        scanContainer(children[i]);
      }
    }
  }

  // Launch options (ESYS_OpenLauncher_Free > Launch options): -Docm.feature.<name>=0 switches a feature off. Default: on.
  function feature(name) { return String(System.getProperty("ocm.feature." + name, "1")) !== "0"; }
  var LABELS = feature("labels");
  // When the launcher put psdz-wizard.jar on the classpath (-Docm.speicherInfo=1), E-Sys shows SpeicherInfo itself
  // (Options > Settings > Options > "Show function's memory layout in CafView"): our tags would only repeat it.
  var NATIVE_SPEICHERINFO = String(System.getProperty("ocm.speicherInfo", "0")) === "1";
  var STORAGE_INFO = feature("storageinfo") && !NATIVE_SPEICHERINFO;
  // E-Sys's own SpeicherInfo nodes (see installStorageInfoNodes); the [B.. M:..] tags remain the fallback.
  var SI_NODES = feature("storageinfo") && DVTN !== null;
  if (NATIVE_SPEICHERINFO) log("Storage info: E-Sys's own SpeicherInfo (psdz-wizard.jar) is used; [B.. M:..] tags off");
  var off = ["labels", "tools", "backup", "storageinfo"].filter(function (n) { return !feature(n); });
  if (off.length) log("Launch options: off for this session: " + off.join(", "));

  // ESYS_OpenLauncher_Free section in E-Sys's navigation bar (esys/tools.js). Optional: any problem only disables the tools.
  var tools = null;
  try {
    var toolsFile = new File(SCRIPT_FILE.getParentFile(), "tools.js");
    if (toolsFile.exists() && feature("tools")) {
      tools = load(toolsFile.getPath())({
        log: log, defDir: DEF_DIR, runtimeDir: RUNTIME_DIR, python: PYTHON, tools: TOOLS,
        logDir: LOG_FILE.getParentFile(), loadXmlDef: loadXmlDef,
        findDef: function (cid, ver) { var v = String(ver).split("_"); return findXmlDefFile(cid, v[0], v[1], v[2]); }
      });
      System.getProperties().put("ocm.toolsObj", tools);   // test hook (headless tests)
    }
  } catch (eTools) {
    log("ESYS_OpenLauncher_Free tools not loaded: " + eTools);
  }

  // FA / SVT read from the vehicle -> copy in E-Sys's data folder (esys/backup.js). Optional like the tools.
  var backup = null;
  try {
    var backupFile = new File(SCRIPT_FILE.getParentFile(), "backup.js");
    if (backupFile.exists() && feature("backup")) {
      backup = load(backupFile.getPath())({
        log: log, dataDir: System.getProperty("ocm.datadir") ? String(System.getProperty("ocm.datadir")) : null
      });
    }
  } catch (eBackup) {
    log("FA/SVT backup not loaded: " + eBackup);
  }

  // SVT Actual / SVT Target "Load" opens an SVT file without a vehicle (esys/svt_offline.js). Optional like the tools.
  var svtOffline = null;
  try {
    var svtOfflineFile = new File(SCRIPT_FILE.getParentFile(), "svt_offline.js");
    if (svtOfflineFile.exists() && feature("svtoffline")) svtOffline = load(svtOfflineFile.getPath())({ log: log });
  } catch (eSvtOffline) {
    log("SVT offline load not loaded: " + eSvtOffline);
  }

  // E-Sys's window title: "ESYS_OpenLauncher_Free E-Sys 26.10.01 (64bit)", so an E-Sys started by the launcher is
  // told apart from one started by E-Sys.bat. Put back whenever E-Sys sets its own title again.
  var TITLE_PREFIX = "ESYS_OpenLauncher_Free ";
  function markTitle() {
    var frames = java.awt.Frame.getFrames();
    for (var i = 0; i < frames.length; i++) {
      var t = String(frames[i].getTitle() || "");
      if (frames[i].isShowing() && t.indexOf("E-Sys") === 0) frames[i].setTitle(TITLE_PREFIX + t);
    }
  }

  // E-Sys started by ESYS_OpenLauncher_Free shows the launcher's icon (window and taskbar). E-Sys started on its own
  // never loads this script, so it keeps its own icon.
  var launcherIcons = null;   // java.util.List of images, [] if the icon file is missing
  function launcherIconList() {
    if (launcherIcons) return launcherIcons;
    launcherIcons = new java.util.ArrayList();
    var root = SCRIPT_FILE.getAbsoluteFile().getParentFile().getParentFile();
    var cands = [new File(root, "assets\\openlauncher.png"), new File(root, "workspace\\branding\\openlauncher.png")];
    for (var i = 0; i < cands.length; i++) {
      if (!cands[i].isFile()) continue;
      var src = javax.imageio.ImageIO.read(cands[i]);
      if (!src) continue;
      [16, 20, 24, 32, 40, 48, 64, 256].forEach(function (s) {
        var im = new java.awt.image.BufferedImage(s, s, java.awt.image.BufferedImage.TYPE_INT_ARGB), g = im.createGraphics();
        g.setRenderingHint(java.awt.RenderingHints.KEY_INTERPOLATION, java.awt.RenderingHints.VALUE_INTERPOLATION_BICUBIC);
        g.setRenderingHint(java.awt.RenderingHints.KEY_RENDERING, java.awt.RenderingHints.VALUE_RENDER_QUALITY);
        g.drawImage(src, 0, 0, s, s, null); g.dispose();
        launcherIcons.add(im);
      });
      break;
    }
    if (launcherIcons.isEmpty()) log("Launcher icon for E-Sys: no openlauncher.png under " + root);
    return launcherIcons;
  }
  function markIcon() {
    var icons = launcherIconList();
    if (icons.isEmpty()) return;
    var frames = java.awt.Frame.getFrames();
    for (var i = 0; i < frames.length; i++) {
      var f = frames[i];
      if (!f.isShowing() || String(f.getTitle() || "").indexOf(TITLE_PREFIX + "E-Sys") !== 0) continue;
      if (f.getIconImages().equals(icons)) continue;   // already ours (E-Sys may set its own again: put back)
      f.setIconImages(icons);
    }
  }

  var tickFn = new java.lang.Runnable({
    run: function() {
      try { markTitle(); } catch (eTitle) {}
      try { markIcon(); } catch (eIcon) { log("Launcher icon for E-Sys: " + eIcon); launcherIcons = new java.util.ArrayList(); }
      try {
        if (svtOffline) svtOffline.tick();
      } catch (eS) {
        log("SVT offline load error: " + eS);
        svtOffline = null;
      }
      try {
        if (tools) tools.tick();
      } catch (eT) {
        log("Tools error: " + eT);
        tools = null;
      }
      try {
        if (backup) backup.tick();
      } catch (eB) {
        log("FA/SVT backup error: " + eB);
        backup = null;
      }
      try {
        scanTargetSelector();  // independent of CAFD label injection; TargetSelector is SWT
      } catch (eTarget) {
        log("TargetSelector scan error: " + eTarget);
      }
      try {
        var wins = LABELS ? Window.getWindows() : [];   // labels off (Launch options): leave E-Sys's trees as they are
        for (var i = 0; i < wins.length; i++) {
          if (wins[i].isShowing()) {
            scanContainer(wins[i]);
          }
        }
      } catch (e) {
        log("Tick error: " + e);
      }
    }
  });

  System.getProperties().put("ocm.tick", tickFn);
  // Test hook (used by tools\test_agent.js to run the mapping headlessly on a JAXB Caf1).
  System.getProperties().put("ocm.applyCaf", function (caf) { return applyAndDumpCaf(caf); });
  System.getProperties().put("ocm.storageInfoSync", function (tree, root) { ensureCaf23Labels(); return syncStorageInfo(tree, root); });
  System.getProperties().put("ocm.storageInfoFilter", function (panel) { installStorageInfoFilter(panel); });
  System.getProperties().put("ocm.scan", function (comp) { scanContainer(comp); });
  System.getProperties().put("ocm.lastModified", java.lang.Long.valueOf(SCRIPT_FILE.lastModified()));
  log("ESYS_OpenLauncher_Free script loaded (timestamp=" + SCRIPT_FILE.lastModified() + ")");

  if (!System.getProperties().get("ocm.daemonStarted")) {
    System.getProperties().put("ocm.daemonStarted", "true");
    var daemon = new java.lang.Thread(new java.lang.Runnable({
      run: function() {
        log("ESYS_OpenLauncher_Free background daemon started");
        while (true) {
          try {
            java.lang.Thread.sleep(900);
            // Number(): Java 8's Nashorn hands longs over as java.lang.Long objects, and !== between two
            // Long objects compares identity, which made every tick look like an edit (endless hot reloads).
            var curMod = Number(SCRIPT_FILE.lastModified());
            var prevModObj = System.getProperties().get("ocm.lastModified");
            var prevMod = prevModObj ? Number(prevModObj.longValue()) : 0;
            if (curMod > 0 && curMod !== prevMod) {
              log("Detected change in agent.js, hot-reloading...");
              var sem = new javax.script.ScriptEngineManager();
              var eng = sem.getEngineByName("nashorn");
              var fr = new java.io.FileReader(SCRIPT_FILE);
              eng.eval(fr);
              fr.close();
            }
            var r = System.getProperties().get("ocm.tick");
            if (r) {
              SwingUtilities.invokeLater(r);
            }
          } catch (eLoop) {
            log("Daemon loop error: " + eLoop);
          }
        }
      }
    }), "ESYS_OpenLauncher_Free-Daemon");
    daemon.setDaemon(true);
    daemon.start();
  }
})();
