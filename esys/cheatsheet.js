// Cheat Sheet window (ESYS_OpenLauncher_Free section in E-Sys): E-Sys's own FDL Editor on the left, community and local cheat
// sheets on the right, each entry checked against the CAFD version open in the editor.
//
//   Go to   selects the entry's function in the FDL tree.
//   Apply   picks the entry's value in the FDL editor through E-Sys's own FDLController.setValue, exactly like choosing it
//           from the value list by hand. Only the editor's open NCD changes; saving and coding stay with E-Sys and you.
//
// Loaded by tools.js. The FDL Editor is E-Sys's real module (same view object); this file only docks a pane next to it.
(function (h) {
  var File = java.io.File;
  var Sw = javax.swing;
  var Awt = java.awt;
  var log = h.log;
  // Cheat Sheet uses the launcher's selected UI language. User-authored sheet text is left unchanged.
  var LANG = String(h.uiLanguage || "ko").toLowerCase();
  var PACKS = {
    ko: ["치트시트 (ESYS_OpenLauncher_Free)","왼쪽 FDL 편집기에서 NCD(또는 CAF)를 불러오세요.","호환 항목","이 CAFD의 전체 항목","전체 시트","새로 고침","표시:","시트:","검색:","상태","설명","시트","그룹","기능","바이트 / 마스크","현재 값","목표 값","시트 설명","이동","적용","먼저 항목을 선택하세요.","이 CAFD 버전에는 해당 기능이 없습니다.","개 치트시트 항목","개 항목이 이 버전과 호환됩니다","개 값이 FDL 편집기에 설정되었습니다","건너뜀","평소처럼 E-Sys에서 저장하고 코딩하세요.","✓ 호환됨","● 이미 설정됨","◐ 일부 호환","✎ 사용자 값","✗ 이 버전에 없음","✗ 이 버전에 값 없음","✗ 이 버전에 적합하지 않음","선택한 치트","표시된 항목 모두 체크"],
    en: ["Cheat sheets (ESYS_OpenLauncher_Free)","Load an NCD (or CAF) in the FDL editor on the left.","Compatible","All for this CAFD","All sheets","Refresh","Show:","Sheet:","Search:","Status","Description","Sheet","Group","Function","Byte / mask","Current","Target","Sheet comment","Go to","Apply","Pick an entry first.","That function isn't in this CAFD version.","cheat sheet entries","fit this version","value(s) set in the FDL editor","skipped","Save and code in E-Sys as usual.","✓ compatible","● already set","◐ partly compatible","✎ custom value","✗ not in this version","✗ value not in this version","✗ not for this version","Selected cheats","Check all shown"],
    ja: ["チートシート (ESYS_OpenLauncher_Free)","左側のFDLエディターでNCD（またはCAF）を読み込んでください。","互換項目","このCAFDのすべて","すべてのシート","更新","表示:","シート:","検索:","状態","説明","シート","グループ","機能","バイト / マスク","現在値","目標値","シートのコメント","移動","適用","先に項目を選択してください。","このCAFDバージョンにその機能はありません。","チートシート項目","このバージョンに適合","個の値をFDLエディターに設定","スキップ","通常どおりE-Sysで保存してコーディングしてください。","✓ 互換","● 設定済み","◐ 一部互換","✎ カスタム値","✗ このバージョンにありません","✗ このバージョンに値がありません","✗ このバージョンには非対応","選択したチート","表示中の項目をすべてチェック"],
    zh: ["编码速查表 (ESYS_OpenLauncher_Free)","请在左侧 FDL 编辑器中加载 NCD（或 CAF）。","兼容项","此 CAFD 的全部项目","所有速查表","刷新","显示：","速查表：","搜索：","状态","说明","速查表","组","功能","字节 / 掩码","当前值","目标值","速查表备注","定位","应用","请先选择一个项目。","此 CAFD 版本中不存在该功能。","个速查表项目","项适用于此版本","个值已设置到 FDL 编辑器","已跳过","请像往常一样在 E-Sys 中保存并编码。","✓ 兼容","● 已设置","◐ 部分兼容","✎ 自定义值","✗ 此版本中不存在","✗ 此版本中没有该值","✗ 不适用于此版本","已选速查表","勾选所有显示的项目"],
    es: ["Hojas de trucos (ESYS_OpenLauncher_Free)","Cargue un NCD (o CAF) en el editor FDL de la izquierda.","Compatibles","Todos para este CAFD","Todas las hojas","Actualizar","Mostrar:","Hoja:","Buscar:","Estado","Descripción","Hoja","Grupo","Función","Byte / máscara","Actual","Objetivo","Comentario","Ir a","Aplicar","Seleccione primero una entrada.","Esa función no existe en esta versión de CAFD.","entradas de hoja","compatibles con esta versión","valor(es) establecido(s) en el editor FDL","omitidos","Guarde y codifique en E-Sys como de costumbre.","✓ compatible","● ya configurado","◐ parcialmente compatible","✎ valor personalizado","✗ no está en esta versión","✗ valor no disponible en esta versión","✗ no compatible con esta versión","Trucos seleccionados","Marcar todos los mostrados"],
    fr: ["Fiches de codage (ESYS_OpenLauncher_Free)","Chargez un NCD (ou CAF) dans l’éditeur FDL à gauche.","Compatibles","Tout pour ce CAFD","Toutes les fiches","Actualiser","Afficher :","Fiche :","Rechercher :","État","Description","Fiche","Groupe","Fonction","Octet / masque","Actuel","Cible","Commentaire","Aller à","Appliquer","Sélectionnez d’abord une entrée.","Cette fonction n’existe pas dans cette version du CAFD.","entrées de fiche","compatibles avec cette version","valeur(s) définie(s) dans l’éditeur FDL","ignorés","Enregistrez et codez dans E-Sys comme d’habitude.","✓ compatible","● déjà défini","◐ partiellement compatible","✎ valeur personnalisée","✗ absent de cette version","✗ valeur absente de cette version","✗ incompatible avec cette version","Fiches sélectionnées","Cocher tous les éléments affichés"],
    ru: ["Шпаргалки (ESYS_OpenLauncher_Free)","Загрузите NCD (или CAF) в редактор FDL слева.","Совместимые","Все для этого CAFD","Все шпаргалки","Обновить","Показать:","Шпаргалка:","Поиск:","Статус","Описание","Шпаргалка","Группа","Функция","Байт / маска","Текущее","Целевое","Комментарий","Перейти","Применить","Сначала выберите запись.","Этой функции нет в данной версии CAFD.","записей шпаргалки","подходят для этой версии","значение(я) установлено в редакторе FDL","пропущено","Сохраните и выполните кодирование в E-Sys как обычно.","✓ совместимо","● уже задано","◐ частично совместимо","✎ пользовательское значение","✗ отсутствует в этой версии","✗ значение отсутствует в этой версии","✗ не подходит для этой версии","Выбранные шпаргалки","Отметить все показанные"],
    de: ["Codierhilfen (ESYS_OpenLauncher_Free)","Laden Sie links im FDL-Editor eine NCD (oder CAF).","Kompatibel","Alle für dieses CAFD","Alle Blätter","Aktualisieren","Anzeigen:","Blatt:","Suchen:","Status","Beschreibung","Blatt","Gruppe","Funktion","Byte / Maske","Aktuell","Ziel","Blattkommentar","Gehe zu","Anwenden","Wählen Sie zuerst einen Eintrag aus.","Diese Funktion ist in dieser CAFD-Version nicht vorhanden.","Einträge der Codierhilfe","passen zu dieser Version","Wert(e) im FDL-Editor gesetzt","übersprungen","Speichern und codieren Sie wie gewohnt in E-Sys.","✓ kompatibel","● bereits gesetzt","◐ teilweise kompatibel","✎ benutzerdefinierter Wert","✗ nicht in dieser Version","✗ Wert nicht in dieser Version","✗ nicht für diese Version","Ausgewählte Codierhilfen","Alle angezeigten ankreuzen"]
  };
  var KEYS = ["Cheat sheets (ESYS_OpenLauncher_Free)","Load an NCD (or CAF) in the FDL editor on the left.","Compatible","All for this CAFD","All sheets","Refresh","Show:","Sheet:","Search:","Status","Description","Sheet","Group","Function","Byte / mask","Current","Target","Sheet comment","Go to","Apply","Pick an entry first.","That function isn't in this CAFD version.","cheat sheet entries","fit this version","value(s) set in the FDL editor","skipped","Save and code in E-Sys as usual.","✓ compatible","● already set","◐ partly compatible","✎ custom value","✗ not in this version","✗ value not in this version","✗ not for this version","Selected cheats","Check all shown"];
  function tr(value) {
    var key = String(value), pack = PACKS[LANG] || PACKS.ko, i = KEYS.indexOf(key);
    return i >= 0 && pack[i] ? pack[i] : key;
  }

  var GREEN = new Awt.Color(0x0B, 0x7A, 0x3E), BLUE = new Awt.Color(0x2A, 0x5D, 0xA8),
      ORANGE = new Awt.Color(0xB5, 0x5A, 0x00), RED = new Awt.Color(0xB4, 0x23, 0x18);
  var STATUS = {
    ok:      { text: tr("✓ compatible"), color: GREEN },
    set:     { text: tr("● already set"), color: BLUE },
    partial: { text: tr("◐ partly compatible"), color: ORANGE },
    custom:  { text: tr("✎ custom value"), color: ORANGE },
    nofunc:  { text: tr("✗ not in this version"), color: RED },
    noval:   { text: tr("✗ value not in this version"), color: RED },
    bad:     { text: tr("✗ not for this version"), color: RED }
  };

  // ------------------------------------------------------------------ cheat sheets
  var sheetsByCafd = null;   // cafd id -> [code]; code = {sheet, kind, author, desc, steps: [{addr,start,end,mask,value,comment}]}
  var sheetCount = 0;

  function normMask(m) {
    var s = String(m || "").trim();
    if (/^[01]+b$/i.test(s)) return s.toLowerCase();
    if (/^[0-9a-f]{1,2}$/i.test(s)) { var b = parseInt(s, 16).toString(2); while (b.length < 8) b = "0" + b; return b + "b"; }
    return s.toLowerCase();
  }

  function xmlFiles(dir) {
    var out = [], d = new File(dir);
    var kids = d.listFiles();
    if (!kids) return out;
    java.util.Arrays.sort(kids);
    for (var i = 0; i < kids.length; i++) if (kids[i].isFile() && /\.xml$/i.test(String(kids[i].getName()))) out.push(kids[i]);
    return out;
  }

  function allXml(dir) {
    var out = [], stack = [new File(dir)];
    while (stack.length) {
      var d = stack.pop(), kids = d.listFiles();
      if (!kids) continue;
      java.util.Arrays.sort(kids);
      for (var i = 0; i < kids.length; i++) {
        if (kids[i].isDirectory()) { if (String(kids[i].getName()) !== "untrimmed") stack.push(kids[i]); }
        else if (/\.xml$/i.test(String(kids[i].getName()))) out.push(kids[i]);
      }
    }
    return out;
  }

  function loadSheets() {
    sheetsByCafd = {};
    sheetCount = 0;
    var sources = [];
    if (h.contribDir) allXml(h.contribDir).forEach(function (f) {
      var community = String(f.getParentFile().getName()) === "community-cheatsheets";
      sources.push({ f: f, kind: community ? "community (GPL-3.0)" : "contributed" });
    });
    if (h.localDir) xmlFiles(h.localDir).forEach(function (f) { sources.push({ f: f, kind: "local" }); });
    var dbf = javax.xml.parsers.DocumentBuilderFactory.newInstance();
    for (var i = 0; i < sources.length; i++) {
      try {
        var doc = dbf.newDocumentBuilder().parse(sources[i].f);
        var root = doc.getDocumentElement();
        if (String(root.getTagName()) !== "FDL") continue;
        sheetCount++;
        var sheet = String(sources[i].f.getName()).replace(/\.xml$/i, "");
        var cafds = root.getElementsByTagName("cafd");
        for (var c = 0; c < cafds.getLength(); c++) {
          var ce = cafds.item(c);
          var cid = String(ce.getAttribute("id")).toUpperCase();
          while (cid.length < 8) cid = "0" + cid;
          if (!/^[0-9A-F]{8}$/.test(cid)) continue;
          var codes = ce.getElementsByTagName("code");
          for (var k = 0; k < codes.getLength(); k++) {
            var code = codes.item(k);
            var steps = [];
            var groups = code.getElementsByTagName("group");
            for (var g = 0; g < groups.getLength(); g++) {
              var ge = groups.item(g);
              var addr = String(ge.getAttribute("id")).toUpperCase();
              var fns = ge.getElementsByTagName("function");
              for (var f = 0; f < fns.getLength(); f++) {
                var fe = fns.item(f);
                var st = parseInt(fe.getAttribute("start"), 10), en = parseInt(fe.getAttribute("end"), 10);
                if (isNaN(st)) continue;
                steps.push({ addr: addr, start: st, end: isNaN(en) ? st : en, mask: normMask(fe.getAttribute("mask") || "FF"),
                             value: String(fe.getTextContent()).trim(), comment: String(fe.getAttribute("comment") || "") });
              }
            }
            if (!steps.length) continue;
            (sheetsByCafd[cid] || (sheetsByCafd[cid] = [])).push({
              sheet: sheet, kind: sources[i].kind, author: String(ce.getAttribute("author") || sheet),
              desc: String(code.getAttribute("description") || "(no description)"), steps: steps });
          }
        }
      } catch (e) {
        log("Cheat Sheet: skipped " + sources[i].f.getName() + ": " + e);
      }
    }
    log("Cheat Sheet: " + sheetCount + " sheets loaded (" + Object.keys(sheetsByCafd).length + " CAFD ids)");
  }

  // ------------------------------------------------------------------ the CAFD open in the FDL editor
  function tvalueHex(tval) {
    if (!tval) return "";
    var uvs = tval.getUnitVal();
    if (!uvs) return "";
    var s = "";
    for (var i = 0; i < uvs.size(); i++) {
      var b = uvs.get(i).getValue();
      if (!b) continue;
      for (var j = 0; j < b.length; j++) { var x = (b[j] & 0xFF).toString(16).toUpperCase(); s += x.length < 2 ? "0" + x : x; }
    }
    return s;
  }
  function padHex(s, n) { s = String(s || "").toUpperCase(); while (s.length < n) s = "0" + s; return s; }
  function cn(o) { return o ? String(o.getClass().getName()) : ""; }
  function uoOf(node) { try { return node.getUserObjectNoWrapper(); } catch (e) { return node.getUserObject(); } }

  // BMW / community value name from a label: "wert_02 nicht_aktiv [default]" -> "nicht_aktiv"
  function valueName(label) {
    var m = /^\*?\s*wert_\d+\s+(.*?)(\s*\[[^\]]*\])?$/.exec(String(label || ""));
    return m ? m[1] : String(label || "").replace(/\s*\[[^\]]*\]$/, "");
  }
  function normName(s) { return String(s || "").toLowerCase().replace(/[\s_]+/g, "_").replace(/^_|_$/g, ""); }

  function findTree(comp) {
    if (!comp) return null;
    if (comp instanceof Sw.JTree) {
      try { var r = comp.getModel().getRoot(); if (r && /caf1\.Caf1$/.test(cn(uoOf(r)))) return comp; } catch (e) {}
    }
    if (comp instanceof Awt.Container) {
      var kids = comp.getComponents();
      for (var i = 0; i < kids.length; i++) { var t = findTree(kids[i]); if (t) return t; }
    }
    return null;
  }

  // Index the open CAFD: "ADDR|start|end|mask" -> function tree node.
  function indexCaf(tree) {
    var root = tree.getModel().getRoot();
    var caf = uoOf(root);
    var ident = caf.getSweHeader() ? caf.getSweHeader().getCafIdent() : null;
    var res = { caf: caf, cid: ident ? padHex(ident.getId(), 8) : "?", ver: ident ? padHex(ident.getMainVersion(), 3) + "_" +
                padHex(ident.getSubVersion(), 3) + "_" + padHex(ident.getPatchVersion(), 3) : "?",
                ecu: caf.getSweHeader() ? String(caf.getSweHeader().getEcuName()) : "", fns: {} };
    for (var i = 0; i < root.getChildCount(); i++) {
      var data = root.getChildAt(i);
      if (!/caf1\.TData$/.test(cn(uoOf(data)))) continue;
      for (var d = 0; d < data.getChildCount(); d++) {
        var dgn = data.getChildAt(d), dg = uoOf(dgn);
        if (!dg || !dg.getAddress) continue;
        var addr = String(dg.getAddress()).toUpperCase();
        for (var c = 0; c < dgn.getChildCount(); c++) {
          var list = dgn.getChildAt(c);
          for (var f = 0; f < list.getChildCount(); f++) {
            var fnode = list.getChildAt(f), fn = uoOf(fnode);
            if (!fn || !fn.getStorageInfo) continue;
            var si = fn.getStorageInfo();
            var st = si && si.getStart() ? si.getStart().intValue() : 0;
            var en = si && si.getEnd() ? si.getEnd().intValue() : st;
            var mk = si && si.getMask() && si.getMask().getValue() ? normMask(si.getMask().getValue()) : "11111111b";
            res.fns[addr + "|" + st + "|" + en + "|" + mk] = { node: fnode, fn: fn, addr: addr, group: String(dg.getName() || "") };
          }
        }
      }
    }
    return res;
  }

  // One cheat-sheet step against the open CAFD.
  // Cheat-sheet value as hex: "07", "0x07", or a byte list like "04, 52, 44" / "04 52 44" (whole records such as Lmm1).
  // Anything else (aktiv, nicht_aktiv) is a value name. Returns null for names.
  function sheetHex(v) {
    var t = String(v || "").trim();
    if (/^[0-9A-Fa-f]{1,2}([\s,;]+[0-9A-Fa-f]{1,2})+$/.test(t))
      return t.split(/[\s,;]+/).map(function (b) { return b.length < 2 ? "0" + b : b; }).join("").toUpperCase();
    t = t.replace(/^0x/i, "");
    return /^[0-9A-Fa-f]+$/.test(t) ? t.toUpperCase() : null;
  }
  // Long values (whole records) are shown shortened: "04 52 44 64 00 00 ... (252 bytes)"
  function showHex(hx) {
    hx = String(hx || "");
    if (hx.length <= 16) return hx;
    return hx.substring(0, 12).replace(/(..)/g, "$1 ") + "... (" + (hx.length / 2) + " bytes)";
  }

  function checkStep(ix, s) {
    var hit = ix.fns[s.addr + "|" + s.start + "|" + s.end + "|" + s.mask];
    var r = { step: s, hit: hit, cp: null, status: "nofunc", fname: "", current: "", target: s.value };
    if (!hit) return r;
    r.fname = String(hit.fn.getName() || "");
    var interp = hit.fn.getInterpretation();
    var curHex = interp ? tvalueHex(interp.getValues()) : "";
    r.current = showHex(curHex) + (interp && interp.getParamName() ? "  " + interp.getParamName() : "");
    var cps = hit.fn.getCondParam(), hexv = sheetHex(s.value), want = normName(s.value);
    for (var i = 0; cps && i < cps.size(); i++) {
      var cp = cps.get(i), hx = tvalueHex(cp.getValues()), pn = String(cp.getParamName() || "");
      if ((hexv !== null && padHex(hexv, hx.length) === hx) ||
          (hexv === null && (normName(valueName(pn)) === want || normName(pn) === want))) {
        r.cp = cp; r.cpHex = hx;
        break;
      }
    }
    if (r.cp) {
      r.target = showHex(r.cpHex) + "  " + r.cp.getParamName();
      r.status = r.cpHex === curHex ? "set" : "ok";
      return r;
    }
    if (hexv === null) { r.status = "noval"; return r; }
    // a raw value that isn't one of the function's werte: applied through E-Sys's raw value field (Werte=)
    var nBytes = s.end - s.start + 1;
    if (s.end > s.start && hexv.length !== nBytes * 2) {
      r.status = "noval";
      r.target = showHex(hexv) + "  (" + hexv.length / 2 + " bytes, the function has " + nBytes + ")";
      return r;
    }
    r.customHex = s.end > s.start ? hexv : padHex(hexv, Math.max(2, curHex.length || 2));
    r.target = showHex(r.customHex) + "  (custom value)";
    r.status = r.customHex === curHex ? "set" : "custom";
    return r;
  }

  function checkCode(ix, code) {
    var rs = code.steps.map(function (s) { return checkStep(ix, s); });
    var n = rs.length, set = 0, bad = 0, custom = 0;
    rs.forEach(function (r) {
      if (r.status === "set") set++;
      else if (r.status === "custom") custom++;
      else if (r.status !== "ok") bad++;
    });
    var st = bad === n ? "bad" : set === n ? "set" : bad > 0 ? "partial" : (custom > 0 && custom === n - set) ? "custom" : "ok";
    return { code: code, results: rs, status: st };
  }

  // ------------------------------------------------------------------ FDL editor access (E-Sys's own controller)
  // The controller whose setValue(AttributeWrapper, value) sets a value like an edit by hand: the FDL module's
  // FDLController up to E-Sys 25.x (getFDLController()); from 26.04 on, the FdlTreeController the FDL module
  // (FdlEditorController) keeps in its private field fdlTreeController, with the same setValue.
  function fdlController() {
    var ctl = h.cls("com.bmw.esys.gui.control.EsysController");
    var inst = h.field(null, ctl, "instance").get(null);
    var mc = inst.getCachedModules().get("FDLEditor");
    if (!mc) return null;
    if (typeof mc.getFDLController === "function") return mc.getFDLController();
    for (var c = mc.getClass(); c !== null; c = c.getSuperclass()) {
      try {
        var f = c.getDeclaredField("fdlTreeController");
        f.setAccessible(true);
        return f.get(mc);
      } catch (eF) {}
    }
    return null;
  }

  function goTo(tree, node) {
    var path = new Sw.tree.TreePath(node.getPath());
    tree.expandPath(path);
    tree.setSelectionPath(path);
    tree.scrollPathToVisible(path);
  }

  // Choose the step's value in the FDL editor: select the "Ausgelesen" value node and call FDLController.setValue with the
  // werte name, the same call E-Sys makes when the value is picked from its drop-down list.
  function applyStep(tree, r) {
    var fnode = r.hit.node, enumNode = null;
    for (var i = 0; i < fnode.getChildCount() && !enumNode; i++) {
      var c = fnode.getChildAt(i);
      if (!/TInterpretations$/.test(cn(uoOf(c)))) continue;
      for (var j = 0; j < c.getChildCount(); j++) {
        var w = c.getChildAt(j).getUserObject();
        if (/AttributeWrapper$/.test(cn(w)) && /SimpleEnumerationFormat$/.test(cn(w.getFormat()))) { enumNode = c.getChildAt(j); break; }
      }
    }
    if (!enumNode) throw "no value selector for " + r.fname;
    var name = String(r.cp.getParamName());
    var cps = r.hit.fn.getCondParam();
    for (var k = 0; k < cps.size(); k++)
      if (cps.get(k) !== r.cp && String(cps.get(k).getParamName()) === name && tvalueHex(cps.get(k).getValues()) !== r.cpHex)
        throw "two values of " + r.fname + " share the name '" + name + "'; pick it by hand";
    var path = new Sw.tree.TreePath(enumNode.getPath());
    tree.expandPath(path.getParentPath());
    tree.setSelectionPath(path);
    fdlController().setValue(enumNode.getUserObject(), name);
    tree.getModel().nodeChanged(enumNode);
    tree.scrollPathToVisible(path);
  }

  // Custom value: set the "Ausgelesen" raw value (Werte=) with a TValue parsed by E-Sys's own TValueFormat, through
  // FDLController.setValue like an edit by hand. The parsed value is checked byte for byte before it's set.
  function applyCustom(tree, r) {
    var fnode = r.hit.node, wrapNode = null;
    for (var i = 0; i < fnode.getChildCount() && !wrapNode; i++) {
      var c = fnode.getChildAt(i);
      if (!/TInterpretations$/.test(cn(uoOf(c)))) continue;
      for (var j = 0; j < c.getChildCount(); j++) {
        var w = c.getChildAt(j).getUserObject();
        if (/AttributeWrapper$/.test(cn(w)) && /TValueFormat$/.test(cn(w.getFormat()))) { wrapNode = c.getChildAt(j); break; }
      }
    }
    if (!wrapNode) throw "no raw value field for " + r.fname;
    var wrapper = wrapNode.getUserObject(), fmt = wrapper.getFormat();
    // write the value the way this format writes values (same separator between bytes)
    var sample = String(fmt.format(wrapper.getValue()) || "");
    var sepM = /[0-9A-Fa-f]{2}([^0-9A-Fa-f]+)[0-9A-Fa-f]{2}/.exec(sample);
    var sep = sepM ? sepM[1] : "";
    var bytes = r.customHex.match(/../g);
    // FDLController.setValue only takes text (what you'd type); E-Sys parses it with this same format
    var text = null, tried = [bytes.join(sep), bytes.join(" "), bytes.join(""), bytes.join(", ")];
    for (var t = 0; t < tried.length && text === null; t++) {
      try { if (tvalueHex(fmt.parseObject(tried[t])) === r.customHex) text = tried[t]; } catch (eP) {}
    }
    if (text === null) throw "E-Sys did not accept the value for " + r.fname;
    var path = new Sw.tree.TreePath(wrapNode.getPath());
    tree.expandPath(path.getParentPath());
    tree.setSelectionPath(path);
    fdlController().setValue(wrapper, text);
    if (tvalueHex(r.hit.fn.getInterpretation().getValues()) !== r.customHex) throw "E-Sys did not take the value for " + r.fname;
    var parent = wrapNode.getParent();
    for (var k = 0; k < parent.getChildCount(); k++) tree.getModel().nodeChanged(parent.getChildAt(k));
    tree.getModel().nodeChanged(parent);
    tree.scrollPathToVisible(path);
  }

  // ------------------------------------------------------------------ the pane
  var ui = null;

  function buildPane() {
    var p = new Sw.JPanel(new Awt.BorderLayout(0, 4));
    p.setBorder(Sw.BorderFactory.createEmptyBorder(4, 4, 4, 4));
    p.setMinimumSize(new Awt.Dimension(320, 100));
    // Ask for little space: E-Sys puts its module view in a scroll pane, so a tall preferred size (the tables' default
    // ~400 px each) made the whole FDL editor taller than the window and the Go to / Apply buttons were only reachable
    // by scrolling. With this the pane takes the height and width the window leaves it, at any resolution.
    p.setPreferredSize(new Awt.Dimension(320, 100));

    var head = new Sw.JPanel(new Awt.GridBagLayout());
    head.setBorder(Sw.BorderFactory.createTitledBorder(tr("Cheat sheets (ESYS_OpenLauncher_Free)")));
    var GBC = Awt.GridBagConstraints;
    function gbc(x, y, wx, w) {
      var c = new GBC(); c.gridx = x; c.gridy = y; c.weightx = wx; c.gridwidth = w || 1;
      c.fill = wx ? GBC.HORIZONTAL : GBC.NONE; c.anchor = GBC.WEST; c.insets = new Awt.Insets(2, 4, 2, 4); return c;
    }
    var info = new Sw.JLabel(tr("Load an NCD (or CAF) in the FDL editor on the left."));
    var show = new Sw.JComboBox(Java.to([tr("Compatible"), tr("All for this CAFD")], "java.lang.Object[]"));
    var sheetBox = new Sw.JComboBox();
    var search = new Sw.JTextField();
    var refresh = new Sw.JButton(tr("Refresh"));
    head.add(info, gbc(0, 0, 1, 4));
    head.add(new Sw.JLabel(tr("Show:")), gbc(0, 1, 0));
    head.add(show, gbc(1, 1, 0));
    head.add(new Sw.JLabel(tr("Sheet:")), gbc(2, 1, 0));
    head.add(sheetBox, gbc(3, 1, 1));
    head.add(new Sw.JLabel(tr("Search:")), gbc(0, 2, 0));
    head.add(search, gbc(1, 2, 1, 2));
    head.add(refresh, gbc(3, 2, 0));
    var checkAll = new Sw.JCheckBox(tr("Check all shown"));
    head.add(checkAll, gbc(0, 3, 0, 4));
    p.add(head, Awt.BorderLayout.NORTH);

    // checked: entries ticked in the first column (kept while the list is filtered or searched, cleared for another CAFD)
    var state = { ix: null, tree: null, codes: [], view: [], sel: null, selected: [], detailRows: [], checked: [] };
    var codeCols = [""].concat(["Status", "Description", "Sheet"].map(tr));
    function isChecked(x) { return state.checked.indexOf(x.code) >= 0; }
    function setChecked(x, on) {
      var i = state.checked.indexOf(x.code);
      if (on && i < 0) state.checked.push(x.code);
      if (!on && i >= 0) state.checked.splice(i, 1);
    }
    var codeModel = new Sw.table.AbstractTableModel({
      getRowCount: function () { return state.view.length; },
      getColumnCount: function () { return 4; },
      getColumnName: function (c) { return codeCols[c]; },
      getColumnClass: function (c) { return c === 0 ? java.lang.Boolean.class : java.lang.Object.class; },
      isCellEditable: function (r, c) { return c === 0; },
      getValueAt: function (r, c) {
        var x = state.view[r];
        return c === 0 ? java.lang.Boolean.valueOf(isChecked(x)) : c === 1 ? STATUS[x.status].text : c === 2 ? x.code.desc : x.code.sheet;
      },
      setValueAt: function (v, r, c) {
        if (c !== 0 || r < 0 || r >= state.view.length) return;
        setChecked(state.view[r], v === true || String(v) === "true");
        codeModel.fireTableCellUpdated(r, 0);
        updateSelection();
      }
    });
    var stepCols = ["Status", "Group", "Function", "Byte / mask", "Current", "Target", "Sheet comment"].map(tr);
    var stepModel = new Sw.table.AbstractTableModel({
      getRowCount: function () { return state.detailRows.length; },
      getColumnCount: function () { return stepCols.length; },
      getColumnName: function (c) { return stepCols[c]; },
      getValueAt: function (r, c) {
        var item = state.detailRows[r], x = item.result, s = x.step;
        switch (c) {
          case 0: return STATUS[x.status].text;
          case 1: return s.addr + (x.hit && x.hit.group ? "  " + x.hit.group : "");
          case 2: return x.fname || "-";
          case 3: return s.start + (s.end > s.start ? "-" + s.end : "") + "  " + s.mask;
          case 4: return x.current;
          case 5: return x.target;
          default: return s.comment;
        }
      }
    });
    function statusRenderer(getStatus, statusCol) {
      var base = new Sw.table.DefaultTableCellRenderer();
      return new Sw.table.TableCellRenderer({
        getTableCellRendererComponent: function (t, v, sel, foc, row, col) {
          var c = base.getTableCellRendererComponent(t, v, sel, foc, row, col);
          if (!sel) c.setForeground(col === (statusCol || 0) ? STATUS[getStatus(row)].color : t.getForeground());
          return c;
        }
      });
    }
    var codeTable = new Sw.JTable(codeModel);
    codeTable.setDefaultRenderer(java.lang.Object.class, statusRenderer(function (r) { return state.view[r].status; }, 1));
    // Tick the check boxes to pick several entries (also across searches); without any tick the highlighted rows count
    // (Ctrl/Shift multi-selection). Apply processes every picked entry.
    codeTable.setSelectionMode(Sw.ListSelectionModel.MULTIPLE_INTERVAL_SELECTION);
    var checkCol = codeTable.getColumnModel().getColumn(0);
    checkCol.setPreferredWidth(34); checkCol.setMinWidth(28); checkCol.setMaxWidth(44);
    codeTable.getColumnModel().getColumn(1).setPreferredWidth(130);
    codeTable.getColumnModel().getColumn(2).setPreferredWidth(330);
    codeTable.getColumnModel().getColumn(3).setPreferredWidth(110);
    // Space ticks / unticks every highlighted row
    codeTable.getInputMap(Sw.JComponent.WHEN_FOCUSED).put(Sw.KeyStroke.getKeyStroke("SPACE"), "ocmToggleCheck");
    codeTable.getActionMap().put("ocmToggleCheck", new (Java.extend(Sw.AbstractAction, {
      actionPerformed: function () {
        var rows = codeTable.getSelectedRows();
        if (!rows.length) return;
        var on = !isChecked(state.view[codeTable.convertRowIndexToModel(rows[0])]);
        for (var n = 0; n < rows.length; n++) setChecked(state.view[codeTable.convertRowIndexToModel(rows[n])], on);
        codeModel.fireTableRowsUpdated(0, Math.max(0, state.view.length - 1));
        updateSelection();
      }
    }))());
    var stepTable = new Sw.JTable(stepModel);
    stepTable.setDefaultRenderer(java.lang.Object.class, statusRenderer(function (r) { return state.detailRows[r].result.status; }));
    stepTable.setSelectionMode(Sw.ListSelectionModel.SINGLE_SELECTION);
    var detail = new Sw.JLabel(" ");
    // Visible list of all selected cheats; the table below always aggregates every selected entry.
    var selectedModel = new Sw.DefaultListModel();
    var selectedList = new Sw.JList(selectedModel);
    selectedList.setVisibleRowCount(4);
    selectedList.setSelectionMode(Sw.ListSelectionModel.SINGLE_SELECTION);
    selectedList.setFocusable(true);
    var selectedScroll = new Sw.JScrollPane(selectedList);
    selectedScroll.setPreferredSize(new Awt.Dimension(300, 104));
    var selectedPanel = new Sw.JPanel(new Awt.BorderLayout(4, 2));
    selectedPanel.setBorder(Sw.BorderFactory.createTitledBorder(tr("Selected cheats") + " (0)"));
    selectedPanel.setPreferredSize(new Awt.Dimension(300, 126));
    selectedPanel.setMinimumSize(new Awt.Dimension(120, 90));
    selectedPanel.add(selectedScroll, Awt.BorderLayout.CENTER);
    function updateSelectedList(entries) {
      selectedModel.clear();
      entries.forEach(function (entry) {
        selectedModel.addElement(entry.code.desc + "  [" + entry.code.sheet + "]");
      });
      selectedPanel.setBorder(Sw.BorderFactory.createTitledBorder(tr("Selected cheats") + " (" + entries.length + ")"));
      selectedPanel.revalidate();
      selectedPanel.repaint();
    }
    var bGo = new Sw.JButton(tr("Go to")), bApply = new Sw.JButton(tr("Apply")), status = new Sw.JLabel(" ");
    bGo.setToolTipText(tr("Select this function in the FDL tree (the selected step, or the first one)"));
    bApply.setToolTipText(tr("Pick these values in the FDL editor (only the open NCD changes; save and code in E-Sys as usual)"));
    if (h.applyEnabled === false) {                 // untested E-Sys version without "Try anyway"
      bApply.setEnabled(false);
      bApply.setToolTipText(h.applyOffReason || tr("Apply is off on this E-Sys version"));
    }
    var actions = new Sw.JPanel(new Awt.FlowLayout(Awt.FlowLayout.RIGHT, 4, 0));
    actions.add(bGo); actions.add(bApply);
    var stepHead = new Sw.JPanel(new Awt.BorderLayout(4, 2));
    stepHead.add(detail, Awt.BorderLayout.CENTER);
    stepHead.add(actions, Awt.BorderLayout.EAST);
    stepHead.add(status, Awt.BorderLayout.SOUTH);
    var stepPanel = new Sw.JPanel(new Awt.BorderLayout(4, 3));
    stepPanel.add(selectedPanel, Awt.BorderLayout.NORTH);
    stepPanel.add(new Sw.JScrollPane(stepTable), Awt.BorderLayout.CENTER);
    stepPanel.add(stepHead, Awt.BorderLayout.SOUTH);
    selectedList.addListSelectionListener(function (e) {
      if (e.getValueIsAdjusting()) return;
      var index = selectedList.getSelectedIndex();
      if (index >= 0 && index < state.selected.length) {
        var entry = state.selected[index];
        detail.setText("<html><b>" + entry.code.desc + "</b>  (" + entry.code.sheet + ", " + entry.code.kind + ") — " +
          state.detailRows.length + " FDL functions from " + state.selected.length + " selected cheats are shown below.</html>");
      }
    });
    var vsplit = new Sw.JSplitPane(Sw.JSplitPane.VERTICAL_SPLIT, new Sw.JScrollPane(codeTable), stepPanel);
    vsplit.setResizeWeight(0.6);
    p.add(vsplit, Awt.BorderLayout.CENTER);


    function filterView() {
      var mode = show.getSelectedIndex(), sh = sheetBox.getSelectedItem(), q = String(search.getText() || "").toLowerCase();
      state.view = state.codes.filter(function (x) {
        if (mode === 0 && x.status === "bad") return false;
        if (sh && String(sh) !== tr("All sheets") && x.code.sheet !== String(sh)) return false;
        if (q && (x.code.desc + " " + x.code.sheet + " " + x.results.map(function (r) { return r.fname + " " + r.step.comment; }).join(" ")).toLowerCase().indexOf(q) < 0) return false;
        return true;
      });
      codeModel.fireTableDataChanged();
      state.sel = null; state.selected = []; state.detailRows = [];
      selectedModel.clear();
      stepModel.fireTableDataChanged(); detail.setText(" ");
      updateSelection();
    }
    function recheck(keepSel) {
      if (!state.ix) return;
      var oldDesc = keepSel && state.sel ? state.sel.code : null;
      state.ix = indexCaf(state.tree);
      state.codes = (sheetsByCafd[state.ix.cid] || []).map(function (code) { return checkCode(state.ix, code); });
      var order = { ok: 0, custom: 1, partial: 2, set: 3, bad: 4 };
      state.codes.sort(function (a, b) { return (order[a.status] - order[b.status]) || (a.code.desc < b.code.desc ? -1 : 1); });
      var n = state.codes.filter(function (x) { return x.status !== "bad"; }).length;
      info.setText("<html><b>" + state.ix.ecu + "  CAFD_" + state.ix.cid + "_" + state.ix.ver + "</b>: " + state.codes.length +
                   " " + tr("cheat sheet entries") + ", " + n + " " + tr("fit this version") + "</html>");
      var sheets = [tr("All sheets")];
      state.codes.forEach(function (x) { if (sheets.indexOf(x.code.sheet) < 0) sheets.push(x.code.sheet); });
      var cur = sheetBox.getSelectedItem();
      sheetBox.setModel(new Sw.DefaultComboBoxModel(Java.to(sheets, "java.lang.Object[]")));
      if (cur && sheets.indexOf(String(cur)) >= 0) sheetBox.setSelectedItem(cur);
      filterView();
      if (oldDesc) for (var i = 0; i < state.view.length; i++) if (state.view[i].code === oldDesc) { codeTable.setRowSelectionInterval(i, i); break; }
    }
    function load(tree) {
      state.tree = tree;
      status.setText(" ");
      var prevCid = state.ix ? state.ix.cid + "_" + state.ix.ver : null;
      state.ix = tree ? indexCaf(tree) : null;
      if (!state.ix || state.ix.cid + "_" + state.ix.ver !== prevCid) state.checked = [];   // another CAFD
      if (!state.ix) { info.setText(tr("Load an NCD (or CAF) in the FDL editor on the left.")); state.codes = []; filterView(); return; }
      if (sheetsByCafd === null) loadSheets();
      recheck(false);
    }
    var syncingAll = false;
    function updateSelection() {
      var selected = [];
      if (state.checked.length) {
        state.codes.forEach(function (x) { if (isChecked(x)) selected.push(x); });
      } else {
        var rows = codeTable.getSelectedRows();
        for (var n = 0; n < rows.length; n++) {
          var row = codeTable.convertRowIndexToModel(rows[n]);
          if (row >= 0 && row < state.view.length) selected.push(state.view[row]);
        }
      }
      syncingAll = true;
      checkAll.setSelected(state.view.length > 0 && state.view.every(isChecked));
      syncingAll = false;
      state.selected = selected;
      state.sel = selected.length ? selected[0] : null;
      state.detailRows = [];
      selected.forEach(function (entry) {
        entry.results.forEach(function (result) {
          state.detailRows.push({ entry: entry, result: result });
        });
      });
      updateSelectedList(selected);
      if (selected.length) selectedList.setSelectedIndex(0);
      else selectedList.clearSelection();
      stepModel.fireTableDataChanged();
      detail.setText(selected.length ? "<html><b>" + selected.length + " cheat sheet entries selected — " +
        state.detailRows.length + " FDL functions shown below</b></html>" : " ");
    }
    codeTable.getSelectionModel().addListSelectionListener(function (e) {
      if (e.getValueIsAdjusting()) return;
      updateSelection();
    });
    checkAll.addActionListener(function () {
      if (syncingAll) return;
      var on = checkAll.isSelected();
      state.view.forEach(function (x) { setChecked(x, on); });
      codeModel.fireTableRowsUpdated(0, Math.max(0, state.view.length - 1));
      updateSelection();
    });
    show.addActionListener(function () { filterView(); });
    sheetBox.addActionListener(function () { filterView(); });
    search.addActionListener(function () { filterView(); });
    refresh.addActionListener(function () { if (sheetsByCafd !== null) loadSheets(); ui.reload(); });
    bGo.addActionListener(function () {
      if (!state.selected.length) { status.setText(tr("Pick an entry first.")); return; }
      var i = stepTable.getSelectedRow(); if (i < 0) i = 0;
      var item = state.detailRows[i], r = item && item.result;
      if (!r || !r.hit) { status.setText(tr("That function isn't in this CAFD version.")); return; }
      state.sel = item.entry;
      goTo(state.tree, r.hit.node);
      status.setText(" ");
    });
    bApply.addActionListener(function () {
      var entries = state.selected && state.selected.length ? state.selected.slice(0) : (state.sel ? [state.sel] : []);
      if (!entries.length) { status.setText(tr("Pick an entry first.")); return; }
      var done = 0, skipped = [], errs = [], applied = [];
      entries.forEach(function (entry) {
        entry.results.forEach(function (r) {
          if (r.status === "ok" || r.status === "custom") {
            try { if (r.status === "ok") applyStep(state.tree, r); else applyCustom(state.tree, r); done++; }
            catch (e) { errs.push((r.fname || r.step.addr + "/" + r.step.start) + ": " + e); }
          } else if (r.status !== "set") skipped.push((r.fname || r.step.addr + "/" + r.step.start) + " (" + STATUS[r.status].text + ")");
        });
        applied.push(entry.code.desc);
      });
      log("Cheat Sheet: applied " + entries.length + " selected entr(y/ies) [" + applied.join(", ") + "]: " + done + " value(s)" +
          (skipped.length ? ", skipped " + skipped.join(", ") : "") + (errs.length ? ", errors " + errs.join("; ") : ""));
      recheck(true);
      status.setText(done + " " + tr("value(s) set in the FDL editor") + (skipped.length ? ", " + skipped.length + " " + tr("skipped") : "") +
                     (errs.length ? ", " + errs.join("; ") : "") + (done ? ". Save and code in E-Sys as usual." : ""));
    });
    return { panel: p, load: load, recheck: recheck, state: state, filterView: filterView };
  }

  // ------------------------------------------------------------------ window = FDL Editor + pane
  var split = null, lastCaf = null;

  function open() {
    var ctlClass = h.cls("com.bmw.esys.gui.control.EsysController");     // EsysGUIController on E-Sys 26.04
    var ctl = Java.type(ctlClass.getName());                             // static openModule(...) below
    var inst = h.field(null, ctlClass, "instance").get(null);
    var frame = h.esysFrame();
    var curField = h.field(null, h.cls("com.bmw.esys.gui.control.EsysFrame"), "currentView");
    // Is E-Sys's FDL editor view (or our split around it) what's on screen? E-Sys's "current module" isn't enough: one
    // of our tool views (FA Helper, DTC, ...) can be showing while E-Sys still has FDLEditor as its module.
    var fdl = null;
    try { var mc = inst.getCachedModules().get("FDLEditor"); fdl = mc ? mc.getView() : null; } catch (eM) {}
    var shown = curField.get(frame);
    if (shown !== split && (!fdl || shown !== fdl)) {
      if (fdl && String(inst.getCurrentModule()) === "FDLEditor") {
        // E-Sys is still in its FDL Editor, only covered by one of our views: put its view back as it is (re-opening
        // the module would exit it first and could drop the NCD that's open in it)
        Java.type("com.bmw.esys.gui.AbstractView").replace(shown, fdl);
        curField.set(frame, fdl);
        fdl.setVisible(true);
      } else {
        ctl.openModule("FDLEditor", "module.section.editors", new java.util.HashMap());   // E-Sys's own FDL Editor module
      }
    }
    var view = curField.get(frame);
    if (!ui) {
      var pane = buildPane();
      ui = { pane: pane, reload: function () { lastCaf = null; } };
    }
    if (!split) {
      split = new Sw.JSplitPane(Sw.JSplitPane.HORIZONTAL_SPLIT);
      split.setResizeWeight(0.6);
      split.setRightComponent(ui.pane.panel);
      split.putClientProperty("ocmCheatSheet", java.lang.Boolean.TRUE);
    }
    if (view !== split) {
      // a Cheat Sheet split from an earlier agent instance (hot reload) is unwrapped: keep only E-Sys's FDL view
      var inner = (view instanceof Sw.JSplitPane && view.getClientProperty("ocmCheatSheet")) ? view.getLeftComponent() : view;
      Java.type("com.bmw.esys.gui.AbstractView").replace(view, split);
      split.setLeftComponent(inner);
      inner.setVisible(true);
      curField.set(frame, split);
      split.setDividerLocation(0.6);
    }
    split.setVisible(true);   // E-Sys hides the view it switches away from (EsysFrame.setCurrentViewVisible)
    h.selectOurBar();
    lastCaf = null;
    var w = Sw.SwingUtilities.getWindowAncestor(split);
    if (w) { w.validate(); w.repaint(); }
  }

  // While the window is showing: follow what the FDL editor has open. A newly opened CAFD is checked one tick later (after
  // the agent has labelled it, so value names like "aktiv" resolve) and once more ~5 s later (labels from a definition
  // that was built on demand).
  var pending = null, recheckAt = 0, ticks = 0;
  function tick() {
    ticks++;
    if (!split || !split.isShowing() || !ui) return;
    var tree = findTree(split.getLeftComponent());
    var caf = tree ? uoOf(tree.getModel().getRoot()) : null;
    if (caf !== lastCaf) {
      if (pending !== caf) { pending = caf; return; }
      lastCaf = caf; pending = null; recheckAt = ticks + 5;
      try { ui.pane.load(tree); } catch (e) { log("Cheat Sheet: " + e); }
      return;
    }
    if (recheckAt && ticks >= recheckAt) {
      recheckAt = 0;
      try { ui.pane.recheck(true); } catch (e2) {}
    }
  }

  return { open: open, tick: tick, view: function () { return split; },   // view: for the section's selection mark
           // for tests (esys/test_apply.js): Apply's own steps on whatever CAFD the FDL editor shows
           test: { findTree: findTree, indexCaf: indexCaf, applyStep: applyStep, applyCustom: applyCustom,
                   fdlController: fdlController, tvalueHex: tvalueHex, buildPane: buildPane } };
});
