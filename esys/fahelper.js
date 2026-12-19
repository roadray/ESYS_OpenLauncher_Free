// FA / VO Helper (ESYS_OpenLauncher_Free section in E-Sys): edit a vehicle order (FA) with option, HO-word and E-word lists, checked
// as you go against ESYS_OpenLauncher_Free's shipped tables (data\fa\) and E-Sys's own PsdZ:
//   - the type key exists (tables; PsdZ for your psdzdata);
//   - each option is offered for the type key and the build date (ISTA-based lists, or KIS class lists and windows);
//   - no two options from the same class (one transmission, one HiFi, ...);
//   - Check CAFDs: the target SVT PsdZ calculates for the FA, and which of its CAFDs your psdzdata doesn't have.
// Apply hands the edited FA to E-Sys's FA editor (E-Sys marks it changed); saving it and writing it to the car stay in
// E-Sys, as always. Nothing here writes to the car. Loaded by tools.js.
(function (h) {
  var System = java.lang.System, File = java.io.File, Sw = javax.swing, Awt = java.awt;
  var log = h.log, cls = h.cls;
  var DATA = new File(h.dataDir, "fa");
  var FA_DIR = h.esysDataDir ? new File(h.esysDataDir, "FA") : null;
  var RED = new Awt.Color(0xB4, 0x23, 0x18), ORANGE = new Awt.Color(0xB5, 0x5A, 0x00), GREEN = new Awt.Color(0x0B, 0x7A, 0x3E),
      GREY = new Awt.Color(0x80, 0x80, 0x88), BLUE = new Awt.Color(0x2A, 0x5D, 0xA8);
  var FLAG = { S: "standard", O: "optional", T: "with type key", C: "allowed (class)", V: "available" };
  // text in the launcher's language (esys/i18n.js, from tools.js); English without it
  var I = h.i18n || null;
  function tr(k) {
    if (I) return I.tr.apply(null, arguments);
    var t = String(k);
    for (var a = 1; a < arguments.length; a++) t = t.split("{" + (a - 1) + "}").join(String(arguments[a]));
    return t;
  }
  function say(c, k) {   // a label's text, again in a new language
    if (I) return I.text.apply(null, arguments);
    var a = Array.prototype.slice.call(arguments, 1);
    c.setText(typeof k === "function" ? k() : tr.apply(null, a));
    return c;
  }
  function tip(c, k) { if (I) return I.tip(c, k); c.setToolTipText(tr(k)); return c; }
  function flagText(f, t) { return FLAG[f] ? (t || tr)(FLAG[f]) : f; }
  function applyOff() {
    return h.esysVersion !== undefined
      ? tr("Apply is off on E-Sys {0}: ESYS_OpenLauncher_Free wasn't tested with this version. Use Save FA as..., or tick \"Try anyway\" in ESYS_OpenLauncher_Free and restart E-Sys.", h.esysVersion || "?")
      : h.applyOffReason || tr("Apply is off on this E-Sys version.");
  }

  // ------------------------------------------------------------------ shipped tables
  function gzReader(name) {
    return new java.io.BufferedReader(new java.io.InputStreamReader(
      new java.util.zip.GZIPInputStream(new java.io.FileInputStream(new File(DATA, name)), 65536), "UTF-8"), 65536);
  }
  var D = null;
  function tables() {
    if (D) return D;
    var d = { types: {}, codes: {}, series: {}, lists: {} }, r, line;
    r = gzReader("typekeys.tsv.gz"); r.readLine();
    while ((line = r.readLine()) !== null) {
      var f = String(line).split("\t");
      d.types[f[0]] = { tk: f[0], main: f[1] ? f[1].split(",") : [], series: f[2], model: f[3], body: f[4], market: f[5],
                        drive: f[6], engine: f[7], group: f[8], list: f[9], sources: f[10] || "" };
    }
    r.close();
    r = gzReader("codes.tsv.gz"); r.readLine();
    while ((line = r.readLine()) !== null) {
      var c = String(line).split("\t");
      d.codes[c[0]] = { kind: c[1], title: c[2] || "", classes: (c[3] ? c[3].split(",") : []).map(function (x) {
        var p = x.split(":"); return { group: p[0], cls: p[1], strict: p[2] !== "soft" };
      }) };
    }
    r.close();
    r = gzReader("series.tsv.gz"); r.readLine();
    while ((line = r.readLine()) !== null) {
      var s = String(line).split("\t");
      (d.series[s[0]] = d.series[s[0]] || {})[s[1]] = s[2] ? s[2].split(" ") : [];
    }
    r.close();
    D = d;
    log("FA Helper: tables loaded (" + Object.keys(d.types).length + " type keys, " + Object.keys(d.codes).length + " codes)");
    return d;
  }
  // option list of a type key: code -> [{flag, from, to}] (lists are stored in id order: stop after the id)
  function optionList(id) {
    var d = tables();
    if (!id) return null;
    if (d.lists[id]) return d.lists[id];
    var out = {}, want = parseInt(id, 10), r = gzReader("options.tsv.gz"), line;
    r.readLine();
    while ((line = r.readLine()) !== null) {
      var s = String(line), tab = s.indexOf("\t"), n = parseInt(s.substring(0, tab), 10);
      if (n < want) continue;
      if (n > want) break;
      var f = s.split("\t");
      (out[f[1]] = out[f[1]] || []).push({ flag: f[2], from: f[3], to: f[4] });
    }
    r.close();
    return (d.lists[id] = out);
  }
  function describe(t) {
    if (!t) return "";
    return [t.series, t.model, t.body, t.market, t.drive, t.engine].filter(function (x) { return x; }).join(" · ");
  }
  function ymOf(tc) {          // FA timeCriteria MMYY -> YYYYMM
    var m = /^(\d\d)(\d\d)$/.exec(String(tc || ""));
    return m ? (parseInt(m[2], 10) < 80 ? "20" : "19") + m[2] + m[1] : "";
  }
  function fmtYm(s) { return s ? s.substring(4, 6) + "/" + s.substring(0, 4) : "…"; }
  function inWindow(row, ym) { return !ym || ((!row.from || row.from <= ym) && (!row.to || ym <= row.to)); }

  // ------------------------------------------------------------------ checks (tables only; fast, run on every change)
  // st = { series, tk, ym, sa:{}, ho:{}, e:{} } -> { items: [{level, text}], code: {CODE: {level, note}} }
  function check(st) {
    var d = tables(), items = [], per = {};
    function mark(code, level, note) {
      var cur = per[code];
      var rank = { bad: 3, warn: 2, info: 1 };
      if (!cur || rank[level] > rank[cur.level]) per[code] = { level: level, note: note };
    }
    var t = d.types[st.tk];
    if (!st.tk) items.push({ level: "warn", text: tr("No type key in the FA.") });
    else if (!t) items.push({ level: "bad", text: tr("Type key {0} isn't in ESYS_OpenLauncher_Free's tables (not a known BMW type key, or newer than the tables: Check for updates).", st.tk) });
    else {
      items.push({ level: "ok", text: tr("Type key {0}: {1}", st.tk, describe(t)) + (t.main.length ? "  (" + tr("main series {0}", t.main.join(", ")) + ")" : "") });
      if (st.series && t.main.length && t.main.indexOf(st.series) < 0)
        items.push({ level: "warn", text: tr("The FA says main series {0}, but type key {1} belongs to {2}.", st.series, st.tk, t.main.join(", ")) });
    }
    if (!st.ym) items.push({ level: "warn", text: tr("No build date (time criteria, MMYY) in the FA.") });

    var opts = t ? optionList(t.list) : null, ista = t && t.sources.indexOf("I") >= 0;
    // build date against the type key's production run (its standard options' windows)
    if (opts && ista && st.ym) {
      var first = "", last = "";
      Object.keys(opts).forEach(function (o) {
        opts[o].forEach(function (r) {
          if (r.flag !== "S") return;
          if (r.from && (!first || r.from < first)) first = r.from;
          if (r.to && (!last || r.to > last)) last = r.to;
        });
      });
      if ((first && st.ym < first) || (last && st.ym > last))
        items.push({ level: "warn", text: tr("Build date {0} is outside {1}'s production ({2}–{3}).", fmtYm(st.ym), st.tk, fmtYm(first), fmtYm(last)) });
    }
    var selected = Object.keys(st.sa);
    // validity per option
    selected.forEach(function (code) {
      var c = d.codes[code], rows = opts ? opts[code] : null;
      var knownSeries = st.series && d.series[st.series] && (d.series[st.series].SA || []).indexOf(code) >= 0;
      if (!c && !knownSeries && !rows) { mark(code, "bad", tr("unknown option code")); return; }
      if (opts && ista) {
        if (!rows) { mark(code, "bad", tr("not offered for {0}", st.tk)); return; }
        if (st.ym && !rows.some(function (r) { return inWindow(r, st.ym); })) {
          mark(code, "warn", tr("not available in {0} ({1})", fmtYm(st.ym), rows.map(function (r) { return fmtYm(r.from) + "–" + fmtYm(r.to); }).join(", ")));
        }
      } else if (opts) {
        // KIS lists: class lists say which options of a class the type key allows; windows say when
        var group = t.group;
        (c ? c.classes : []).forEach(function (k) {
          if (k.group !== group) return;
          var allowed = Object.keys(opts).filter(function (o) {
            return (opts[o] || []).some(function (r) { return r.flag === "C"; }) &&
                   d.codes[o] && d.codes[o].classes.some(function (x) { return x.group === group && x.cls === k.cls; });
          });
          if (allowed.length && allowed.indexOf(code) < 0) mark(code, "bad", tr("not allowed for {0} ({1}: {2})", st.tk, k.cls, allowed.join(", ")));
        });
        var win = (rows || []).filter(function (r) { return r.flag === "V"; });
        if (st.ym && win.length && !win.some(function (r) { return inWindow(r, st.ym); }))
          mark(code, "warn", tr("not available in {0}", fmtYm(st.ym)));
      }
    });
    // conflicts: two options from one class (of this type key's KIS group)
    var byClass = {};
    selected.forEach(function (code) {
      var c = d.codes[code];
      (c ? c.classes : []).forEach(function (k) {
        if (t && t.group && k.group !== t.group) return;
        var key = k.cls;
        (byClass[key] = byClass[key] || { strict: k.strict, codes: [] });
        if (byClass[key].codes.indexOf(code) < 0) byClass[key].codes.push(code);
        byClass[key].strict = byClass[key].strict && k.strict;
      });
    });
    Object.keys(byClass).forEach(function (k) {
      var b = byClass[k];
      if (b.codes.length < 2) return;
      var names = b.codes.map(function (x) { return x + (d.codes[x] && d.codes[x].title ? " (" + optT(d.codes[x].title) + ")" : ""); });
      items.push({ level: b.strict ? "bad" : "warn", text: tr("Conflict: only one {0} option at a time, but the FA has {1}.", k, names.join(", ")) });
      b.codes.forEach(function (x) { mark(x, b.strict ? "bad" : "warn", tr("conflicts with {0}", b.codes.filter(function (y) { return y !== x; }).join(", "))); });
    });
    // standard options of this type key missing from the FA
    if (opts && ista) {
      var missing = Object.keys(opts).filter(function (o) {
        return !st.sa[o] && opts[o].some(function (r) { return r.flag === "S" && inWindow(r, st.ym); });
      });
      if (missing.length) items.push({ level: "info", text: tr("Standard for {0} but not in the FA: {1}.", st.tk, missing.join(" ")) });
    } else if (t && !ista) {
      items.push({ level: "info", text: tr("Only KIS class lists for {0}: options outside those classes can't be checked against the type key.", st.tk) });
    }
    // HO / E words this main series doesn't know
    ["ho", "e"].forEach(function (kind) {
      var list = st.series && d.series[st.series] ? d.series[st.series][kind === "ho" ? "HO" : "E"] || [] : [];
      Object.keys(st[kind]).forEach(function (w) {
        if (list.length && list.indexOf(w) < 0 && !d.codes[w]) mark(w, "warn", tr(kind === "ho" ? "not a known HO-Wort for {0}" : "not a known E-Wort for {0}", st.series));
      });
    });
    var bad = Object.keys(per).filter(function (k) { return per[k].level === "bad"; }).length;
    var warn = Object.keys(per).filter(function (k) { return per[k].level === "warn"; }).length;
    if (bad || warn) items.splice(1, 0, { level: bad ? "bad" : "warn", text: tr("{0} problem(s), {1} warning(s) in the codes (marked in the lists).", bad, warn) });
    else if (t) items.splice(1, 0, { level: "ok", text: st.ym ? tr("All codes fit {0} in {1}.", st.tk, fmtYm(st.ym)) : tr("All codes fit {0}.", st.tk) });
    return { items: items, code: per };
  }

  // ------------------------------------------------------------------ E-Sys: the FA it has open, PsdZ
  function getField(obj, clazz, name) {
    var c = clazz;
    while (c) {
      try { var f = c.getDeclaredField(name); f.setAccessible(true); return f.get(obj); } catch (e) { c = c.getSuperclass(); }
    }
    return null;
  }
  var FalLogic = cls("com.bmw.esys.domain.fa.FalLogic");
  var fileHandling = new java.util.IdentityHashMap();   // FalLogic -> its editor's DefaultFileHandlingController
  var moduleOf = new java.util.IdentityHashMap();       // FalLogic -> E-Sys module it belongs to (Coding, FA editor, ...)
  var logicOfView = new java.util.IdentityHashMap();    // E-Sys's FA tree view (FalView) -> its FalLogic
  function moduleName(lg) {
    var m = String(moduleOf.get(lg) || "");
    return /coding/i.test(m) ? "Coding" : /fa|fal/i.test(m) ? "FA editor" : (m || "E-Sys");
  }
  // every FalLogic E-Sys's modules hold (Coding's vehicle order, the FA editor), with a document loaded first
  function faLogics() {
    var out = [], seen = new java.util.IdentityHashMap(), Tree = cls("com.bmw.esys.gui.AbstractTreeController");
    var inst = getField(null, cls("com.bmw.esys.gui.control.EsysController"), "instance");
    var mods = inst ? getField(inst, cls("com.bmw.esys.gui.control.EsysController"), "cacheModules") : null;
    if (!mods || !FalLogic || !Tree) return out;
    var queue = [], it = mods.entrySet().iterator();
    while (it.hasNext()) { var me = it.next(); queue.push({ o: me.getValue(), d: 0, mod: String(me.getKey()) }); }
    while (queue.length) {
      var e = queue.shift(), o = e.o;
      if (!o || seen.containsKey(o)) continue;
      seen.put(o, true);
      if (Tree.isInstance(o)) {
        var lg = null;
        try { lg = o.getLogic(); } catch (eL) {}
        if (!lg) lg = getField(o, Tree, "logic");          // getLogic() is protected up to E-Sys 24.x
        if (lg && FalLogic.isInstance(lg) && out.indexOf(lg) < 0) {
          out.push(lg);
          var fh = getField(o, Tree, "fileHandling");      // E-Sys's file handling for that editor (shows the model)
          if (fh) fileHandling.put(lg, fh);
          var vw = getField(o, Tree, "view");              // its tree view (the FA tree's right-click menu)
          if (vw) logicOfView.put(vw, lg);
          moduleOf.put(lg, e.mod);
        }
      }
      if (e.d >= 3) continue;
      var c = o.getClass();
      while (c && String(c.getName()).indexOf("com.bmw.esys.gui") === 0) {
        var fs = c.getDeclaredFields();
        for (var i = 0; i < fs.length; i++) {
          if (fs[i].getType().isPrimitive() || java.lang.reflect.Modifier.isStatic(fs[i].getModifiers())) continue;
          try { fs[i].setAccessible(true); var v = fs[i].get(o); if (v && String(v.getClass().getName()).indexOf("com.bmw.esys.gui") === 0) queue.push({ o: v, d: e.d + 1, mod: e.mod }); } catch (eF) {}
        }
        c = c.getSuperclass();
      }
    }
    out.sort(function (a, b) { return (b.getModel() ? 1 : 0) - (a.getModel() ? 1 : 0); });
    return out;
  }
  function activeId(logic) {
    try { var id = logic.getActivatedFa(); if (id) return id; } catch (e) {}
    try { var m = logic.getModel(); return m && m.getId().size() ? m.getId().get(0) : null; } catch (e2) { return null; }
  }
  function stateOf(id) {
    var sfa = id && id.getFa() ? id.getFa().getStandardFA() : null;
    var st = { series: "", tk: "", ym: "", tc: "", sa: {}, ho: {}, e: {} };
    if (!sfa) return st;
    st.series = String(sfa.getSeries() || ""); st.tk = String(sfa.getTypeKey() || ""); st.tc = String(sfa.getTimeCriteria() || "");
    st.ym = ymOf(st.tc);
    function put(list, into) { if (list) for (var i = 0; i < list.size(); i++) into[String(list.get(i)).trim()] = true; }
    if (sfa.getSaCodes()) put(sfa.getSaCodes().getSaCode(), st.sa);
    if (sfa.getHoCodes()) put(sfa.getHoCodes().getHoCode(), st.ho);
    if (sfa.getECodes()) put(sfa.getECodes().getECode(), st.e);
    return st;
  }
  // copy of an FA (TFaList) through JAXB, so E-Sys's own document is only replaced on Apply
  var TFaList = cls("com.bmw.esys.domain.jaxb.fal.TFaList");
  // The JAXB API that matches a model class: javax.xml.bind up to E-Sys 25.x, jakarta.xml.bind from E-Sys 26.04 on
  // (its domain classes carry jakarta annotations; the wrong API reads and writes them empty).
  function jaxbFor(cls) {
    var anns = cls.getAnnotations();
    for (var i = 0; i < anns.length; i++) {
      if (String(anns[i].annotationType().getName()).indexOf("jakarta.") === 0) return Packages.jakarta.xml.bind;
    }
    return Packages.javax.xml.bind;
  }
  function JB() { return jaxbFor(TFaList); }
  // <faList> element around an FA list. Not `new JB().JAXBElement(...)`: that runs `new JB()` and then calls the class
  // as a function (TypeError "JAXBElement is not a function")
  function faListElement(list) {
    var JAXBElement = JB().JAXBElement;
    return new JAXBElement(new javax.xml.namespace.QName("", "faList"), TFaList, list);
  }
  function copyList(list) {
    var ctx = JB().JAXBContext.newInstance(Java.to([TFaList], "java.lang.Class[]"));
    var bos = new java.io.ByteArrayOutputStream();
    ctx.createMarshaller().marshal(faListElement(list), bos);
    return ctx.createUnmarshaller().unmarshal(new javax.xml.transform.stream.StreamSource(new java.io.ByteArrayInputStream(bos.toByteArray())), TFaList).getValue();
  }
  // write st into an FA id (in place)
  function applyState(id, st) {
    var sfa = id.getFa().getStandardFA();
    sfa.setTypeKey(st.tk);
    if (st.tc) sfa.setTimeCriteria(st.tc);
    function setList(getter, holderCls, setHolder, listGetter, codes) {
      var holder = getter();
      if (!holder) { holder = new (Java.type(holderCls))(); setHolder(holder); }
      var l = listGetter(holder);
      l.clear();
      Object.keys(codes).sort().forEach(function (c) { l.add(c); });
    }
    setList(function () { return sfa.getSaCodes(); }, "com.bmw.esys.domain.jaxb.fal.TStandardFA$SaCodes",
            function (x) { sfa.setSaCodes(x); }, function (x) { return x.getSaCode(); }, st.sa);
    setList(function () { return sfa.getHoCodes(); }, "com.bmw.esys.domain.jaxb.fal.TStandardFA$HoCodes",
            function (x) { sfa.setHoCodes(x); }, function (x) { return x.getHoCode(); }, st.ho);
    setList(function () { return sfa.getECodes(); }, "com.bmw.esys.domain.jaxb.fal.TStandardFA$ECodes",
            function (x) { sfa.setECodes(x); }, function (x) { return x.getECode(); }, st.e);
  }

  var cafdIndex = null;   // psdzdata CAFDs: id -> [versions]
  function cafds() {
    if (cafdIndex) return cafdIndex;
    var idx = {}, root = Java.type("com.bmw.esys.domain.psdz.PsdzConfiguration").getInstance().getRoot();
    var names = new File(root, "psdzdata\\swe\\cafd").list() || [];
    for (var i = 0; i < names.length; i++) {
      var m = /^cafd_([0-9a-f]{8})\.caf\.(\d{3})_(\d{3})_(\d{3})/i.exec(String(names[i]));
      if (m) (idx[m[1].toLowerCase()] = idx[m[1].toLowerCase()] || []).push(m[2] + "_" + m[3] + "_" + m[4]);
    }
    return (cafdIndex = idx);
  }
  function pad3(v) { var s = String(v); while (s.length < 3) s = "0" + s; return s; }
  // target SVT for an FA id at an I-Step: ECU:cafd -> {ecu, id, ver}
  function targetCafds(id, iStep) {
    var pl = Java.type("com.bmw.esys.domain.psdz.PsdzLogic").getInstance(), out = {};
    var svt = pl.generateSvtTarget(id, iStep);
    Java.from(svt.getStandardSVT().getEcu()).forEach(function (e) {
      var svk = e.getStandardSVK();
      (svk ? Java.from(svk.getPartIdentification()) : []).forEach(function (p) {
        if (!/CAFD/i.test(String(p.getProcessClass()))) return;
        var cid = String(p.getId()).toLowerCase();
        out[e.getBaseVariant() + ":" + cid] = { ecu: String(e.getBaseVariant()), id: cid,
          ver: pad3(p.getMainVersion()) + "_" + pad3(p.getSubVersion()) + "_" + pad3(p.getPatchVersion()) };
      });
    });
    return out;
  }
  function possibleISteps(id) {
    var pl = Java.type("com.bmw.esys.domain.psdz.PsdzLogic").getInstance();
    var psdzFa = Java.type("com.bmw.esys.domain.fa.FalLogic").getModelAsPsdz(id);   // static: needs the type, not the Class
    return Java.from(pl.getPossibleIStufe(psdzFa)).map(String);
  }

  // ------------------------------------------------------------------ the view
  function build() {
    var root = new Sw.JPanel(new Awt.BorderLayout(0, 6));
    root.setBorder(Sw.BorderFactory.createEmptyBorder(4, 4, 4, 4));
    var GBC = Awt.GridBagConstraints;
    function gbc(x, y, wx, fill, w) {
      var c = new GBC(); c.gridx = x; c.gridy = y; c.weightx = wx; c.fill = fill || GBC.NONE; c.gridwidth = w || 1;
      c.insets = new Awt.Insets(2, 4, 2, 4); c.anchor = GBC.WEST; return c;
    }
    var S = { logic: null, list: null, id: null, base: null, st: null, result: null, onlyThis: true, iSteps: [] };

    // --- top: source, type key, build date, I-Step
    var top = new Sw.JPanel(new Awt.GridBagLayout());
    if (I) I.title(top, "FA / VO Helper (ESYS_OpenLauncher_Free)"); else top.setBorder(Sw.BorderFactory.createTitledBorder("FA / VO Helper (ESYS_OpenLauncher_Free)"));
    var src = say(new Sw.JLabel(), "No FA yet: read E-Sys's FA (Coding > Vehicle order) or open an FA file.");
    var bRead = say(new Sw.JButton(), "Read from E-Sys"), bOpen = say(new Sw.JButton(), "Open FA file...");
    var tkBox = new Sw.JComboBox(); tkBox.setEditable(true); tkBox.setPrototypeDisplayValue("8888  G20 · 330i xDrive · SEDAN · USA · AWD · B46 ·····");
    var tkInfo = new Sw.JLabel(" ");
    var dateField = new Sw.JTextField(5); tip(dateField, "Build date as in the FA: MMYY, e.g. 0722 = July 2022");
    var iStepBox = new Sw.JComboBox(); iStepBox.setPrototypeDisplayValue("S18A-26-07-560 ····");
    var only = say(new Sw.JCheckBox("", true), "Only this type key's options");
    top.add(src, gbc(0, 0, 1, GBC.HORIZONTAL, 4)); top.add(bRead, gbc(4, 0, 0)); top.add(bOpen, gbc(5, 0, 0));
    top.add(say(new Sw.JLabel(), "Type key"), gbc(0, 1, 0)); top.add(tkBox, gbc(1, 1, 0.5, GBC.HORIZONTAL));
    top.add(say(new Sw.JLabel(), "Build date (MMYY)"), gbc(2, 1, 0)); top.add(dateField, gbc(3, 1, 0));
    top.add(say(new Sw.JLabel(), "I-Step"), gbc(4, 1, 0)); top.add(iStepBox, gbc(5, 1, 0));
    top.add(tkInfo, gbc(0, 2, 1, GBC.HORIZONTAL, 4)); top.add(only, gbc(4, 2, 0, GBC.NONE, 2));
    root.add(top, Awt.BorderLayout.NORTH);

    // --- three lists: options (SALAPA), HO-words, E-words
    var COLS = ["", "Code", "Description", "Note"];
    function column(kind, title) {
      var rows = [], search = new Sw.JTextField();
      var label = say(new Sw.JLabel(), title);
      var model = new Sw.table.AbstractTableModel({
        getRowCount: function () { return rows.length; },
        getColumnCount: function () { return 4; },
        getColumnName: function (c) { return COLS[c] ? tr(COLS[c]) : ""; },
        getColumnClass: function (c) { return c === 0 ? java.lang.Boolean.class : java.lang.String.class; },
        isCellEditable: function (r, c) { return c === 0 && !!S.st; },
        getValueAt: function (r, c) {
          var x = rows[r];
          if (c === 0) return java.lang.Boolean.valueOf(!!S.st[kind][x.code]);
          if (c === 1) return x.code;
          if (c === 2) return x.title;
          var p = S.result ? S.result.code[x.code] : null;
          return p && S.st[kind][x.code] ? p.note : x.note;
        },
        setValueAt: function (v, r, c) {
          var code = rows[r].code;
          if (v) S.st[kind][code] = true; else delete S.st[kind][code];
          changed();
        }
      });
      var base = new Sw.table.DefaultTableCellRenderer();
      var renderer = new Sw.table.TableCellRenderer({
        getTableCellRendererComponent: function (t, v, sel, foc, row, col) {
          var comp = base.getTableCellRendererComponent(t, v, sel, foc, row, col), x = rows[row];
          var p = S.result && x && S.st[kind][x.code] ? S.result.code[x.code] : null;
          if (!sel) comp.setForeground(p ? (p.level === "bad" ? RED : p.level === "warn" ? ORANGE : t.getForeground())
                                         : x && x.dim ? GREY : t.getForeground());
          comp.setFont(t.getFont().deriveFont(x && S.st && S.st[kind][x.code] ? Awt.Font.BOLD : Awt.Font.PLAIN));
          comp.setToolTipText(p ? p.note : x ? x.note : null);
          return comp;
        }
      });
      var table = new Sw.JTable(model);
      table.setDefaultRenderer(java.lang.String.class, renderer);
      table.setFillsViewportHeight(true);
      table.setRowHeight(20);
      var cm = table.getColumnModel();
      cm.getColumn(0).setMaxWidth(26); cm.getColumn(1).setPreferredWidth(52); cm.getColumn(1).setMaxWidth(70);
      cm.getColumn(2).setPreferredWidth(260); cm.getColumn(3).setPreferredWidth(140);
      var p = new Sw.JPanel(new Awt.BorderLayout(0, 2));
      var head = new Sw.JPanel(new Awt.BorderLayout(4, 0));
      head.add(label, Awt.BorderLayout.NORTH);
      head.add(say(new Sw.JLabel(), "Search"), Awt.BorderLayout.WEST); head.add(search, Awt.BorderLayout.CENTER);
      if (I) I.headers(table, COLS);
      p.add(head, Awt.BorderLayout.NORTH); p.add(new Sw.JScrollPane(table), Awt.BorderLayout.CENTER);
      var col = { kind: kind, title: title, panel: p, label: label, model: model, table: table, search: search,
                  set: function (r) { rows = r; model.fireTableDataChanged(); } };
      search.getDocument().addDocumentListener(new Sw.event.DocumentListener({
        insertUpdate: function () { fill(); }, removeUpdate: function () { fill(); }, changedUpdate: function () { fill(); }
      }));
      return col;
    }
    var cSa = column("sa", "Options (SALAPA)"), cHo = column("ho", "HO-Wort"), cE = column("e", "E-Wort");
    var lists = new Sw.JPanel(new Awt.GridLayout(1, 3, 6, 0));
    lists.add(cSa.panel); lists.add(cHo.panel); lists.add(cE.panel);

    // --- findings
    var findings = new Sw.JEditorPane("text/html", "");
    findings.setEditable(false);
    var split = new Sw.JSplitPane(Sw.JSplitPane.VERTICAL_SPLIT, lists, new Sw.JScrollPane(findings));
    split.setResizeWeight(0.72);
    root.add(split, Awt.BorderLayout.CENTER);

    // --- bottom: PsdZ check, Apply, Save
    var bottom = new Sw.JPanel(new Awt.FlowLayout(Awt.FlowLayout.LEFT, 6, 2));
    var bCafd = say(new Sw.JButton(), "Check CAFDs (PsdZ)"), bApply = say(new Sw.JButton(), "Apply to E-Sys FA"),
        bSave = say(new Sw.JButton(), "Save FA as..."), bRevert = say(new Sw.JButton(), "Revert");
    tip(bCafd, "Calculate the target SVT for this FA with E-Sys's PsdZ and list CAFDs your psdzdata doesn't have");
    tip(bApply, "Hand the edited FA to E-Sys's FA editor (E-Sys marks it changed; save or write it in E-Sys as usual)");
    var status = new Sw.JLabel(" ");
    [bCafd, bApply, bSave, bRevert].forEach(function (b) { bottom.add(b); b.setEnabled(false); });
    bottom.add(status);
    root.add(bottom, Awt.BorderLayout.SOUTH);

    var psdzHtml = function () { return ""; };
    function esc(s) { return String(s).replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;"); }
    function render() {
      var colorOf = { bad: "#b42318", warn: "#b55a00", ok: "#0b7a3e", info: "#555560" };
      var icon = { bad: "✗", warn: "▲", ok: "✓", info: "•" };
      var html = (S.result ? S.result.items : []).map(function (it) {
        return "<div style='color:" + colorOf[it.level] + "'>" + icon[it.level] + " " + esc(it.text) + "</div>";
      }).join("") + psdzHtml();
      findings.setText("<html><body style='font-family:sans-serif;font-size:11px'>" + (html || "&nbsp;") + "</body></html>");
      findings.setCaretPosition(0);
    }

    function rowsFor(kind) {
      var d = tables(), st = S.st, out = [], seen = {};
      if (!st) return out;
      var t = d.types[st.tk], opts = t ? optionList(t.list) : null;
      var q = String(kind === "sa" ? cSa.search.getText() : kind === "ho" ? cHo.search.getText() : cE.search.getText()).trim().toLowerCase();
      function add(code, note, dim) {
        if (seen[code]) return;
        var c = d.codes[code], title = c ? optT(c.title) : "", en = c ? c.title : "";
        if (q && code.toLowerCase().indexOf(q) < 0 && title.toLowerCase().indexOf(q) < 0 && en.toLowerCase().indexOf(q) < 0) return;
        seen[code] = true;
        out.push({ code: code, title: title, note: note || "", dim: !!dim });
      }
      Object.keys(st[kind]).forEach(function (c) { add(c, kind === "sa" && opts && opts[c] ? noteOf(opts[c]) : ""); });
      if (kind === "sa" && opts) Object.keys(opts).forEach(function (c) { add(c, noteOf(opts[c])); });
      var showAll = !S.onlyThis || kind !== "sa" || !opts;
      if (showAll) {
        var list = st.series && d.series[st.series] ? d.series[st.series][kind === "sa" ? "SA" : kind === "ho" ? "HO" : "E"] || [] : [];
        list.forEach(function (c) { add(c, kind === "sa" && opts ? tr("not listed for {0}", st.tk) : "", kind === "sa" && !!opts); });
        if (kind === "sa")   // every option code in the tables (the FA->FP mapping only lists options the FP uses)
          Object.keys(d.codes).forEach(function (c) {
            var k = d.codes[c].kind;
            if (c.length === 3 && (!k || k.indexOf("SA") >= 0)) add(c, opts ? tr("not listed for {0}", st.tk) : "", !!opts);
          });
      }
      out.sort(function (a, b) {
        var sa = st[kind][a.code] ? 0 : 1, sb = st[kind][b.code] ? 0 : 1;
        return sa - sb || (a.code < b.code ? -1 : a.code > b.code ? 1 : 0);
      });
      return out;
    }
    function noteOf(rows) {
      return rows.map(function (r) { return flagText(r.flag) + (r.from || r.to ? " " + fmtYm(r.from) + "–" + fmtYm(r.to) : ""); }).join("; ");
    }
    function counts() {
      [[cSa, "Options (SALAPA)", "sa"], [cHo, "HO-Wort", "ho"], [cE, "E-Wort", "e"]].forEach(function (x) {
        var n = Object.keys(S.st[x[2]]).length;
        say(x[0].label, function () { return "<html><b>" + tr(x[1]) + "</b>  " + tr("{0} in this FA", n) + "</html>"; });
      });
    }
    function fill() {
      if (!S.st) return;
      cSa.set(rowsFor("sa")); cHo.set(rowsFor("ho")); cE.set(rowsFor("e"));
      counts();
    }
    var timer = new Sw.Timer(250, function () { recheck(); });
    timer.setRepeats(false);
    function changed() { psdzHtml = function () { return ""; }; timer.restart(); bApply.setEnabled(!!S.logic); counts(); }
    function recheck() {
      if (!S.st) return;
      try { S.result = check(S.st); } catch (e) { S.result = { items: [{ level: "bad", text: tr("Check failed: {0}", e) }], code: {} }; log("FA Helper check: " + e); }
      fill(); render();
    }
    function typeKeyItems(series) {
      var d = tables(), items = [];
      Object.keys(d.types).forEach(function (k) {
        var t = d.types[k];
        if (!series || t.main.indexOf(series) >= 0) items.push(k + "  " + describe(t));
      });
      items.sort();
      return items;
    }
    var loading = false;
    function load(list, id, logic, label) {
      loading = true;
      S.list = list; S.id = id; S.logic = logic; S.base = stateOf(id); S.st = stateOf(id);
      var d = tables(), t = d.types[S.st.tk];
      tkBox.setModel(new Sw.DefaultComboBoxModel(Java.to(typeKeyItems(S.st.series), "java.lang.Object[]")));
      tkBox.setSelectedItem(S.st.tk + (t ? "  " + describe(t) : ""));
      dateField.setText(S.st.tc);
      var series = S.st.series || "?";
      say(src, function () { return "<html><b>" + esc(typeof label === "function" ? label() : label) + "</b>  " + esc(tr("main series {0}", series)) + "</html>"; });
      say(tkInfo, function () { return t ? describe(t) + "   ·   " + tr(t.sources.indexOf("I") >= 0 ? "option list from ESYS_OpenLauncher_Free's tables" : "KIS class lists only") : " "; });
      [bCafd, bSave, bRevert].forEach(function (b) { b.setEnabled(true); });
      bApply.setEnabled(false);
      psdzHtml = function () { return ""; };
      loading = false;
      recheck();
      // I-Steps PsdZ offers for this FA (background: the first PsdZ call can take a moment)
      iStepBox.setModel(new Sw.DefaultComboBoxModel(Java.to([tr("(working...)")], "java.lang.Object[]")));
      new java.lang.Thread(function () {
        var steps = [];
        try { steps = possibleISteps(id); } catch (e) { log("FA Helper: I-Steps: " + e); }
        Sw.SwingUtilities.invokeLater(function () {
          iStepBox.setModel(new Sw.DefaultComboBoxModel(Java.to(steps.length ? steps : [tr("(none from PsdZ)")], "java.lang.Object[]")));
        });
      }).start();
    }
    function readFromEsys() {
      var ls = faLogics().filter(function (l) { return !!l.getModel(); }), lg = null;
      if (!ls.length) { say(status, "E-Sys has no FA open: read or load one in Coding > Vehicle order (or the FA editor) first."); return; }
      lg = ls[0];
      if (ls.length > 1) {      // FAs open in more than one module: ask which
        var names = ls.map(function (l, i) { return (i + 1) + ". " + moduleName(l) + " (" + (stateOf(activeId(l)).tk || "?") + ")"; });
        var pick = Sw.JOptionPane.showInputDialog(root, tr("E-Sys has an FA open in more than one place. Which one?"), tr("FA Helper"),
                                                  Sw.JOptionPane.QUESTION_MESSAGE, null, Java.to(names, "java.lang.Object[]"), names[0]);
        if (pick === null) return;
        lg = ls[names.indexOf(String(pick))];
      }
      var act = activeId(lg);
      if (!act) { say(status, "E-Sys's FA list has no FA to use."); return; }
      // work on a copy; its FA at the same position as E-Sys's active one
      var list = copyList(lg.getModel()), pos = Math.max(0, lg.getModel().getId().indexOf(act));
      var mod = moduleName(lg);
      load(list, list.getId().get(Math.min(pos, list.getId().size() - 1)), lg, function () { return tr("E-Sys FA ({0})", mod); });
      say(status, "Read E-Sys's FA ({0}, {1} options). Edits stay here until you Apply.", S.st.tk || "?", Object.keys(S.st.sa).length);
      log("FA Helper: read E-Sys's FA " + S.st.series + " " + S.st.tk);
    }
    function openFile() {
      var fc = new Sw.JFileChooser(FA_DIR && FA_DIR.exists() ? FA_DIR : null);
      fc.setFileFilter(new Sw.filechooser.FileNameExtensionFilter(tr("FA files (*.xml)"), "xml"));
      if (fc.showOpenDialog(root) !== Sw.JFileChooser.APPROVE_OPTION) return;
      try {
        var f = fc.getSelectedFile();
        var ctx = JB().JAXBContext.newInstance(Java.to([TFaList], "java.lang.Class[]"));
        var list = ctx.createUnmarshaller().unmarshal(new javax.xml.transform.stream.StreamSource(f), TFaList).getValue();
        if (!list.getId().size()) { say(status, "That file has no FA."); return; }
        load(list, list.getId().get(0), null, String(f.getName()));
        var ls = faLogics();
        S.logic = ls.length ? ls[0] : null;          // Apply can still hand it to E-Sys's FA editor
        say(status, "Opened {0}.", f.getName());
      } catch (e) { say(status, "Could not open the FA: {0}", e); }
    }
    function current() {
      var t = String(tkBox.getEditor().getItem() || "").trim().split(/\s+/)[0].toUpperCase();
      S.st.tk = t;
      S.st.tc = String(dateField.getText()).trim();
      S.st.ym = ymOf(S.st.tc);
    }
    tkBox.addActionListener(function () {
      if (loading || !S.st) return;
      current();
      var t = tables().types[S.st.tk];
      say(tkInfo, function () { return t ? describe(t) + "   ·   " + tr(t.sources.indexOf("I") >= 0 ? "option list from ESYS_OpenLauncher_Free's tables" : "KIS class lists only") : tr("Type key not in the tables"); });
      changed();
    });
    dateField.getDocument().addDocumentListener(new Sw.event.DocumentListener({
      insertUpdate: function () { if (!loading && S.st) { current(); changed(); } },
      removeUpdate: function () { if (!loading && S.st) { current(); changed(); } },
      changedUpdate: function () {}
    }));
    only.addActionListener(function () { S.onlyThis = only.isSelected(); fill(); });
    bRead.addActionListener(function () { try { readFromEsys(); } catch (e) { say(status, "Could not read E-Sys's FA: {0}", e); log("FA Helper read: " + e); } });
    bOpen.addActionListener(function () { openFile(); });
    bRevert.addActionListener(function () {
      if (!S.base) return;
      S.st = JSON.parse(JSON.stringify(S.base));
      var tb = tables().types[S.st.tk];
      loading = true; dateField.setText(S.st.tc); tkBox.setSelectedItem(S.st.tk + (tb ? "  " + describe(tb) : "")); loading = false;
      psdzHtml = function () { return ""; }; bApply.setEnabled(false); recheck(); say(status, "Back to the FA as read.");
    });

    // Check CAFDs: target SVT for the edited FA; CAFDs not in psdzdata; which added option brought each one in
    bCafd.addActionListener(function () {
      if (!S.st || !S.id) return;
      current();
      var iStep = String(iStepBox.getSelectedItem() || "");
      if (!/^[A-Z0-9]{4}-\d\d-\d\d-\d{3}$/.test(iStep)) { say(status, "No I-Step from PsdZ for this FA."); return; }
      bCafd.setEnabled(false); say(status, "Calculating the target SVT with PsdZ ({0})...", iStep);
      var st = JSON.parse(JSON.stringify(S.st)), base = S.base, list = S.list, pos = list.getId().indexOf(S.id);
      new java.lang.Thread(function () {
        var html = function () { return ""; }, note = function () { return ""; };
        try {
          function idWith(s) { var l = copyList(list), id = l.getId().get(Math.max(0, pos)); applyState(id, s); return id; }
          var tgt = targetCafds(idWith(st), iStep), idx = cafds(), miss = [];
          Object.keys(tgt).forEach(function (k) {
            var x = tgt[k], have = idx[x.id];
            if (!have) miss.push({ x: x, why: ["CAFD {0} isn't in your psdzdata", x.id.toUpperCase()] });
            else if (have.indexOf(x.ver) < 0) miss.push({ x: x, why: ["CAFD {0} version {1} isn't in your psdzdata (it has {2})", x.id.toUpperCase(), x.ver, have.join(", ")] });
          });
          // attribute: options added compared with the FA as read (up to 15, one PsdZ call each)
          var added = Object.keys(st.sa).filter(function (c) { return !base.sa[c]; }).slice(0, 15), cause = {};
          added.forEach(function (c) {
            var s2 = JSON.parse(JSON.stringify(st)); delete s2.sa[c];
            try {
              var t2 = targetCafds(idWith(s2), iStep);
              Object.keys(tgt).forEach(function (k) { if (!t2[k]) (cause[k] = cause[k] || []).push(c); });
            } catch (eA) {}
          });
          var n = Object.keys(tgt).length;
          var ecus = Object.keys(tgt).map(function (k) { return tgt[k].ecu; }).filter(function (v, i, a) { return a.indexOf(v) === i; }).length;
          html = function () {
            var out = "<div style='color:#2a5da8'>• " + esc(tr("PsdZ target SVT at {0}: {1} CAFDs in {2} ECUs.", iStep, n, ecus)) + "</div>";
            miss.forEach(function (m) {
              var k = m.x.ecu + ":" + m.x.id;
              out += "<div style='color:#b42318'>✗ " + esc(m.x.ecu) + ": " + esc(tr.apply(null, m.why)) +
                     (cause[k] ? esc(tr(" (needed because of {0})", cause[k].join(", "))) : "") + ".</div>";
            });
            if (!miss.length) out += "<div style='color:#0b7a3e'>✓ " + esc(tr("Every CAFD this FA needs is in your psdzdata.")) + "</div>";
            else out += "<div style='color:#555560'>• " + esc(tr("Usually an ECU your psdzdata doesn't carry for this I-Step (e.g. coded with NCD 2.0 / newer data).")) + "</div>";
            return out;
          };
          var nMiss = miss.length;
          note = function () { return tr("{0} CAFD(s) missing from psdzdata.", nMiss); };
          log("FA Helper: target SVT " + st.tk + " @ " + iStep + ": " + n + " CAFDs, " + miss.length + " not in psdzdata");
        } catch (e) {
          var msg = String(e);
          html = function () {
            return "<div style='color:#b42318'>✗ " + esc(tr("PsdZ couldn't calculate a target SVT: {0}", msg.replace(/^.*Exception: /, "").substring(0, 300))) + "</div>" +
                   (/C019/.test(msg) ? "<div style='color:#555560'>• " + esc(tr("C019 usually means your psdzdata doesn't know this type key at this I-Step.")) + "</div>" : "");
          };
          note = function () { return tr("PsdZ check failed."); };
        }
        Sw.SwingUtilities.invokeLater(function () { psdzHtml = html; render(); say(status, note); bCafd.setEnabled(true); });
      }).start();
    });

    // Apply: E-Sys's FA editor gets a copy of its document with this FA edited (E-Sys marks it changed)
    bApply.addActionListener(function () {
      if (!S.st || !S.logic) return;
      if (h.applyEnabled === false) { say(status, function () { return applyOff(); }); return; }
      current();
      try {
        var model = S.logic.getModel(), list = model ? copyList(model) : copyList(S.list);
        var ids = list.getId(), target = null;
        var act = model ? activeId(S.logic) : null, pos = model && act ? model.getId().indexOf(act) : 0;
        target = ids.get(Math.max(0, Math.min(pos, ids.size() - 1)));
        applyState(target, S.st);
        S.logic.setModel(list);
        try { S.logic.activate(target); } catch (eA) {}
        // show it in E-Sys's editor the way E-Sys shows a changed document ("updated, not saved")
        faLogics();
        var fh = fileHandling.get(S.logic);
        if (fh) fh.openUpdated();
        else log("FA Helper apply: no editor view found for the FA; E-Sys has the new FA but may show the old one until reopened");
        S.list = copyList(list); S.id = S.list.getId().get(Math.max(0, Math.min(pos, S.list.getId().size() - 1)));
        S.base = stateOf(S.id);
        bApply.setEnabled(false);
        say(status, "Applied to E-Sys's FA. Save it or write it in E-Sys as usual.");
        log("FA Helper: applied FA " + S.st.tk + " (" + Object.keys(S.st.sa).length + " options) to E-Sys's " + moduleName(S.logic));
      } catch (e) {
        say(status, "Apply failed: {0}. Use Save FA as... and load the file in E-Sys instead.", e);
        log("FA Helper apply failed: " + e);
      }
    });

    bSave.addActionListener(function () {
      if (!S.st) return;
      current();
      var fc = new Sw.JFileChooser(FA_DIR && FA_DIR.exists() ? FA_DIR : null);
      fc.setSelectedFile(new File(FA_DIR && FA_DIR.exists() ? FA_DIR : new File("."), "FA_" + S.st.series + "_" + S.st.tk + "_edited.xml"));
      fc.setFileFilter(new Sw.filechooser.FileNameExtensionFilter(tr("FA files (*.xml)"), "xml"));
      if (fc.showSaveDialog(root) !== Sw.JFileChooser.APPROVE_OPTION) return;
      var out = fc.getSelectedFile();
      if (!/\.xml$/i.test(String(out.getName()))) out = new File(out.getPath() + ".xml");
      try {
        var l = copyList(S.list), id = l.getId().get(Math.max(0, S.list.getId().indexOf(S.id)));
        applyState(id, S.st);
        var ctx = JB().JAXBContext.newInstance(Java.to([TFaList], "java.lang.Class[]"));
        var m = ctx.createMarshaller();
        m.setProperty(JB().Marshaller.JAXB_FORMATTED_OUTPUT, java.lang.Boolean.TRUE);
        m.marshal(faListElement(l), out);
        say(status, "Saved to {0}. Load it in E-Sys's FA editor or Coding.", out);
      } catch (e) { say(status, "Could not save: {0}", e); }
    });

    try { tables(); } catch (e) {
      say(status, "ESYS_OpenLauncher_Free's FA tables are missing ({0}): use Check for updates in ESYS_OpenLauncher_Free.", DATA);
      log("FA Helper: tables not loaded: " + e);
    }
    render();
    // a new language: the checks and lists say it again (what was read and edited stays)
    if (I) I.live(function () { if (S.st) { fill(); recheck(); } else render(); });
    return root;
  }

  // ------------------------------------------------------------------ Options... (right-click in E-Sys's FA tree)
  // Every option code in the tables, with the FA's own ticked: tick / untick, then Apply puts the FA's option list
  // (SALAPA) into E-Sys's FA the same way the FA Helper's Apply does (E-Sys marks it changed; saving it and writing it
  // to the car stay in E-Sys). "Only for <type key>" lists what the tables offer for the FA's type key.
  function applyOptions(lg, key, codes) {
    var model = lg.getModel(), act = activeId(lg);
    var list = copyList(model), pos = Math.max(0, model.getId().indexOf(act));
    var target = list.getId().get(Math.min(pos, list.getId().size() - 1));
    var st = stateOf(target);
    st[key] = codes;
    applyState(target, st);
    lg.setModel(list);
    try { lg.activate(target); } catch (eA) {}
    faLogics();
    var fh = fileHandling.get(lg);
    if (fh) fh.openUpdated();
    return st;
  }
  // the three code lists of an FA: which codes the tables have for each, and what to call it
  // an option's title in the launcher's language, or in lang (the Options window's own choice)
  function optT(en, lang) { return I && I.optTitle ? I.optTitle(en, lang) : (en || ""); }
  var KINDS = {
    sa: { name: "Options (SALAPA)", kinds: ["SA", ""], word: "options", onlyFor: "Only options for {0}", onlyFa: "Only options in the FA" },
    ho: { name: "HO-Wort", kinds: ["HO"], word: "HO-Wort", onlyFor: "Only HO-Wort for {0}", onlyFa: "Only HO-Wort in the FA" },
    e:  { name: "E-Wort", kinds: ["E"], word: "E-Wort", onlyFor: "Only E-Wort for {0}", onlyFa: "Only E-Wort in the FA" }
  };
  // tr in a given language (the Options window's own), the launcher's when there's no i18n
  function trAt(lang) { return I && I.trL ? I.trL(lang) : tr; }
  function optionPicker(view, owner, key) {
    // the whole window speaks its "Title language" (the launcher's to start with): this tr shadows the module's
    var olang = I && I.lang ? I.lang() : "en";
    function tr() { return trAt(olang).apply(null, arguments); }
    key = KINDS[key] ? key : "sa";
    var K = KINDS[key];
    var lgs = faLogics(), lg = view ? logicOfView.get(view) : null;
    if (!lg) lg = lgs.filter(function (l) { return !!l.getModel(); })[0] || null;
    if (!lg || !lg.getModel() || !activeId(lg)) {
      Sw.JOptionPane.showMessageDialog(owner, tr("There is no FA here yet: read or load one first."), tr("Options"), Sw.JOptionPane.INFORMATION_MESSAGE);
      return;
    }
    if (h.applyEnabled === false) {
      Sw.JOptionPane.showMessageDialog(owner, h.esysVersion !== undefined || h.applyOffReason ? applyOff() : tr("Changing E-Sys's FA is off on this E-Sys version."),
                                       tr("Options"), Sw.JOptionPane.WARNING_MESSAGE);
      return;
    }
    var d = tables(), st = stateOf(activeId(lg)), t = d.types[st.tk], opts = t ? optionList(t.list) : null;
    var have = st[key];   // the FA's own codes of this list
    var codes = Object.keys(d.codes).filter(function (c) { return K.kinds.indexOf(d.codes[c].kind) >= 0; });
    Object.keys(have).forEach(function (c) { if (codes.indexOf(c) < 0) codes.push(c); });
    codes.sort();
    // HO / E words: the main series' word lists (the type key's option list is SA only)
    var known = key === "sa" ? null : (st.series && d.series[st.series] ? d.series[st.series][key === "ho" ? "HO" : "E"] || [] : []);
    var forWhat = key === "sa" ? (st.tk || tr("the type key")) : (st.series || tr("the series"));
    var narrow = key === "sa" ? !!opts : !!(known && known.length);
    function tl() { return tr; }
    function offer(c) {   // what the tables say about the code for this type key (series) and build date
      var t = tl();
      if (key !== "sa") return known && known.indexOf(c) >= 0 ? t("known for {0}", st.series) : (narrow ? "" : "?");
      var rows = opts ? opts[c] : null;
      if (!rows) return opts ? "" : "?";
      var inTime = rows.filter(function (r) { return inWindow(r, st.ym); });
      var r = (inTime.length ? inTime : rows)[0];
      return flagText(r.flag, t) + (inTime.length ? "" : t(" (not in {0})", fmtYm(st.ym)));
    }
    function titleOf(c) { return d.codes[c] ? optT(d.codes[c].title, olang) : tl()("(not in the tables)"); }
    var data = codes.map(function (c) {
      return Java.to([!!have[c], c, titleOf(c), offer(c)], "java.lang.Object[]");
    });
    var Model = Java.extend(Sw.table.DefaultTableModel, {
      getColumnClass: function (i) { return i === 0 ? java.lang.Boolean.class : java.lang.String.class; },
      isCellEditable: function (r, c) { return c === 0; }
    });
    var model = new Model(Java.to(data, "java.lang.Object[][]"),
                          Java.to(["FA", "Code", tr("Title"), tr("For {0}", forWhat)], "java.lang.Object[]"));
    var table = new Sw.JTable(model);
    table.setAutoCreateRowSorter(true);
    table.setRowHeight(Math.max(table.getRowHeight(), 22));
    var cm = table.getColumnModel();
    cm.getColumn(0).setMaxWidth(60); cm.getColumn(1).setPreferredWidth(60); cm.getColumn(1).setMaxWidth(80);
    cm.getColumn(2).setPreferredWidth(520); cm.getColumn(3).setPreferredWidth(170);
    var search = new Sw.JTextField(24), onlyTk = new Sw.JCheckBox(tr(K.onlyFor, forWhat), narrow);
    var onlyFa = new Sw.JCheckBox(tr(K.onlyFa), false), info = new Sw.JLabel(" ");
    onlyTk.setEnabled(narrow);
    function filter() {
      var q = String(search.getText() || "").trim().toLowerCase();
      table.getRowSorter().setRowFilter(new (Java.extend(Sw.RowFilter, {
        include: function (e) {
          var on = e.getValue(0) === true || String(e.getValue(0)) === "true";
          if (onlyFa.isSelected() && !on) return false;
          if (onlyTk.isSelected() && !on && !String(e.getValue(3))) return false;
          if (!q) return true;
          var code = String(e.getValue(1)), en = d.codes[code] ? d.codes[code].title : "";
          return (code + " " + String(e.getValue(2)) + " " + en).toLowerCase().indexOf(q) >= 0;
        }
      }))());
    }
    function picked() {
      var out = {};
      for (var i = 0; i < model.getRowCount(); i++) if (model.getValueAt(i, 0) === true || String(model.getValueAt(i, 0)) === "true") out[String(model.getValueAt(i, 1))] = true;
      return out;
    }
    function counts() {
      var p = picked(), add = Object.keys(p).filter(function (c) { return !have[c]; }), rem = Object.keys(have).filter(function (c) { return !p[c]; });
      info.setText(tr("{0} in the FA   ·   to add: {1}   ·   to remove: {2}", Object.keys(p).length, add.join(" ") || tr("none"), rem.join(" ") || tr("none")));
      return { add: add, rem: rem, codes: p };
    }
    search.getDocument().addDocumentListener(new Sw.event.DocumentListener({
      insertUpdate: filter, removeUpdate: filter, changedUpdate: filter }));
    onlyTk.addActionListener(function () { filter(); });
    onlyFa.addActionListener(function () { filter(); });
    model.addTableModelListener(function () { counts(); });

    var top = new Sw.JPanel(new Awt.FlowLayout(Awt.FlowLayout.LEFT, 8, 4));
    var lSearch = new Sw.JLabel(tr("Search:")), lLang = new Sw.JLabel(tr("Title language:"));
    top.add(lSearch); top.add(search); top.add(onlyTk); top.add(onlyFa);
    if (I && I.languages) {   // the titles in another of the launcher's languages, for this window only
      var langs = I.languages(), lbox = new Sw.JComboBox(Java.to(langs.map(function (l) { return I.languageName(l); }), "java.lang.String[]"));
      lbox.setSelectedIndex(Math.max(0, langs.indexOf(olang)));
      lbox.addActionListener(function () {
        var l = langs[lbox.getSelectedIndex()];
        if (!l || l === olang) return;
        olang = l;
        for (var i = 0; i < model.getRowCount(); i++) {
          var c = String(model.getValueAt(i, 1));
          model.setValueAt(titleOf(c), i, 2);
          model.setValueAt(offer(c), i, 3);
        }
        relabel();
      });
      top.add(lLang); top.add(lbox);
    }
    function headText() {
      return "FA " + st.series + " " + st.tk + (t ? "  ·  " + describe(t) : "") + (st.ym ? "  ·  " + tr("built {0}", fmtYm(st.ym)) : "") +
             "  (" + moduleName(lg) + ")";
    }
    var head = new Sw.JLabel(headText());
    head.setBorder(Sw.BorderFactory.createEmptyBorder(6, 8, 2, 8));
    var north = new Sw.JPanel(new Awt.BorderLayout()); north.add(head, Awt.BorderLayout.NORTH); north.add(top, Awt.BorderLayout.CENTER);
    var bApply = new Sw.JButton(tr("Apply to E-Sys FA")), bClose = new Sw.JButton(tr("Close"));
    var south = new Sw.JPanel(new Awt.BorderLayout());
    info.setBorder(Sw.BorderFactory.createEmptyBorder(4, 8, 4, 8));
    var btns = new Sw.JPanel(new Awt.FlowLayout(Awt.FlowLayout.RIGHT)); btns.add(bApply); btns.add(bClose);
    south.add(info, Awt.BorderLayout.CENTER); south.add(btns, Awt.BorderLayout.EAST);

    var win = Sw.SwingUtilities.getWindowAncestor(owner);
    // the constructor named outright: for E-Sys's frame (a Frame and a Window) Nashorn can't choose between
    // JDialog's (Window, ...) and (Frame, ...) overloads on its own
    var JD = Java.type("javax.swing.JDialog");
    var dlg = new JD["(java.awt.Window,java.lang.String,java.awt.Dialog.ModalityType)"](win, tr("{0} of the FA", tr(K.name)), Awt.Dialog.ModalityType.MODELESS);
    dlg.getContentPane().add(north, Awt.BorderLayout.NORTH);
    dlg.getContentPane().add(new Sw.JScrollPane(table), Awt.BorderLayout.CENTER);
    dlg.getContentPane().add(south, Awt.BorderLayout.SOUTH);
    bClose.addActionListener(function () { dlg.dispose(); });
    // every text of the window again, in the language picked
    function relabel() {
      dlg.setTitle(tr("{0} of the FA", tr(K.name)));
      head.setText(headText());
      lSearch.setText(tr("Search:")); lLang.setText(tr("Title language:"));
      onlyTk.setText(tr(K.onlyFor, forWhat)); onlyFa.setText(tr(K.onlyFa));
      bApply.setText(tr("Apply to E-Sys FA")); bClose.setText(tr("Close"));
      var cm2 = table.getColumnModel();
      cm2.getColumn(0).setHeaderValue("FA"); cm2.getColumn(1).setHeaderValue("Code");
      cm2.getColumn(2).setHeaderValue(tr("Title")); cm2.getColumn(3).setHeaderValue(tr("For {0}", forWhat));
      table.getTableHeader().repaint();
      counts();
      dlg.getContentPane().revalidate(); dlg.getContentPane().repaint();
    }
    bApply.addActionListener(function () {
      var c = counts();
      if (!c.add.length && !c.rem.length) { info.setText(tr("Nothing changed.")); return; }
      var st2 = JSON.parse(JSON.stringify(st)); st2[key] = c.codes;
      var res = check(st2), probs = res.items.filter(function (x) { return x.level === "bad" || x.level === "warn"; });
      Object.keys(res.code).forEach(function (k) { if (c.add.indexOf(k) >= 0) probs.push({ level: res.code[k].level, text: k + ": " + res.code[k].note }); });
      var msg = tr("Add: {0}", c.add.join(" ") || tr("none")) + "\n" + tr("Remove: {0}", c.rem.join(" ") || tr("none")) +
                (probs.length ? "\n\n" + tr("Checked against the tables:") + "\n" + probs.slice(0, 12).map(function (x) { return "• " + x.text; }).join("\n") : "") +
                "\n\n" + tr("Put this {0} list into E-Sys's FA? E-Sys marks it changed; save it or write it in E-Sys as usual.", tr(K.name));
      if (Sw.JOptionPane.showConfirmDialog(dlg, msg, tr("Apply options"), Sw.JOptionPane.OK_CANCEL_OPTION,
                                           probs.length ? Sw.JOptionPane.WARNING_MESSAGE : Sw.JOptionPane.QUESTION_MESSAGE) !== Sw.JOptionPane.OK_OPTION) return;
      try {
        st = applyOptions(lg, key, c.codes); have = st[key];
        counts();
        info.setText(tr("Applied to E-Sys's FA ({0} codes). Save it or write it in E-Sys as usual.", Object.keys(have).length));
        log("FA options: applied " + K.name + " " + st.tk + " (+" + c.add.join(",") + " -" + c.rem.join(",") + ") to E-Sys's " + moduleName(lg));
      } catch (e) {
        info.setText(tr("Apply failed: {0}", e));
        log("FA options apply failed: " + e);
      }
    });
    filter(); counts();
    dlg.setSize(980, 680);
    dlg.setLocationRelativeTo(win);
    dlg.setVisible(true);
    search.requestFocusInWindow();
  }
  // called by agent.js from the "Options..." item it adds to E-Sys's FA tree right-click menu
  System.getProperties().put("ocm.faOptions", function (view, owner, key) {
    try { optionPicker(view, owner, key); }
    catch (e) { log("FA options: " + e); Sw.JOptionPane.showMessageDialog(owner, tr("Options: {0}", e), tr("Options"), Sw.JOptionPane.ERROR_MESSAGE); }
  });

  return { build: build, check: check, tables: tables, optionList: optionList,
           // for headless tests
           _: { copyList: copyList, applyState: applyState, stateOf: stateOf, targetCafds: targetCafds,
                possibleISteps: possibleISteps, cafds: cafds } };
});
