// Cheat Sheet window (ESYS_OpenLauncher_Free section in E-Sys): E-Sys's own FDL Editor on the left, community and local cheat
// sheets on the right, each entry checked against the CAFD version open in the editor.
//
// Pane "Available Cheat Codes": Select / Description list (Filter, By Series, By Author), a message area and
// Refresh / Apply / Review / Auto Fetch Codes.
//   double click  selects the entry's function in the FDL tree.
//   Review  lists the ticked entries' functions with their current and target values, changes nothing.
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
    ko: ["치트시트 (ESYS_OpenLauncher_Free)","왼쪽 FDL 편집기에서 NCD(또는 CAF)를 불러오세요.","호환 항목","이 CAFD의 전체 항목","전체 시트","새로 고침","표시:","시트:","검색:","상태","설명","시트","그룹","기능","바이트 / 마스크","현재 값","목표 값","시트 설명","이동","적용","먼저 항목을 선택하세요.","이 CAFD 버전에는 해당 기능이 없습니다.","개 치트시트 항목","개 항목이 이 버전과 호환됩니다","개 값이 FDL 편집기에 설정되었습니다","건너뜀","평소처럼 E-Sys에서 저장하고 코딩하세요.","✓ 호환됨","● 이미 설정됨","◐ 일부 호환","✎ 사용자 값","✗ 이 버전에 없음","✗ 이 버전에 값 없음","✗ 이 버전에 적합하지 않음","선택한 치트","표시된 항목 모두 체크","사용 가능한 치트 코드","선택","필터:","시리즈:","작성자:","(전체)","검토","코드 자동 불러오기","코드를 선택하고 적용 또는 검토 버튼을 누르세요...","다른 CAFD가 열려 있습니다: 새로 고침을 눌러 코드를 불러오세요.","코드 자동 불러오기가 꺼져 있어 치트 코드를 읽지 않습니다. 체크하거나 새로 고침을 누르면 읽어옵니다."],
    en: ["Cheat sheets (ESYS_OpenLauncher_Free)","Load an NCD (or CAF) in the FDL editor on the left.","Compatible","All for this CAFD","All sheets","Refresh","Show:","Sheet:","Search:","Status","Description","Sheet","Group","Function","Byte / mask","Current","Target","Sheet comment","Go to","Apply","Pick an entry first.","That function isn't in this CAFD version.","cheat sheet entries","fit this version","value(s) set in the FDL editor","skipped","Save and code in E-Sys as usual.","✓ compatible","● already set","◐ partly compatible","✎ custom value","✗ not in this version","✗ value not in this version","✗ not for this version","Selected cheats","Check all shown","Available Cheat Codes","Select","Filter:","By Series:","By Author:","(All)","Review","Auto Fetch Codes","Select codes and press Apply or Review button...","Another CAFD is open: press Refresh to load its codes.","Auto Fetch Codes is off: no codes are read. Tick it (or press Refresh) to read them."],
    ja: ["チートシート (ESYS_OpenLauncher_Free)","左側のFDLエディターでNCD（またはCAF）を読み込んでください。","互換項目","このCAFDのすべて","すべてのシート","更新","表示:","シート:","検索:","状態","説明","シート","グループ","機能","バイト / マスク","現在値","目標値","シートのコメント","移動","適用","先に項目を選択してください。","このCAFDバージョンにその機能はありません。","チートシート項目","このバージョンに適合","個の値をFDLエディターに設定","スキップ","通常どおりE-Sysで保存してコーディングしてください。","✓ 互換","● 設定済み","◐ 一部互換","✎ カスタム値","✗ このバージョンにありません","✗ このバージョンに値がありません","✗ このバージョンには非対応","選択したチート","表示中の項目をすべてチェック","利用可能なチートコード","選択","フィルター:","シリーズ:","作成者:","(すべて)","確認","コードを自動取得","コードを選択して［適用］または［確認］を押してください...","別のCAFDが開いています: ［更新］を押してコードを読み込んでください。","コードの自動取得がオフのため、チートコードを読み込みません。チェックを入れるか［更新］を押すと読み込みます。"],
    zh: ["编码速查表 (ESYS_OpenLauncher_Free)","请在左侧 FDL 编辑器中加载 NCD（或 CAF）。","兼容项","此 CAFD 的全部项目","所有速查表","刷新","显示：","速查表：","搜索：","状态","说明","速查表","组","功能","字节 / 掩码","当前值","目标值","速查表备注","定位","应用","请先选择一个项目。","此 CAFD 版本中不存在该功能。","个速查表项目","项适用于此版本","个值已设置到 FDL 编辑器","已跳过","请像往常一样在 E-Sys 中保存并编码。","✓ 兼容","● 已设置","◐ 部分兼容","✎ 自定义值","✗ 此版本中不存在","✗ 此版本中没有该值","✗ 不适用于此版本","已选速查表","勾选所有显示的项目","可用编码","选择","筛选：","车系：","作者：","(全部)","预览","自动获取编码","请选择编码，然后点击“应用”或“预览”...","已打开另一个 CAFD：请点击“刷新”加载其编码。","已关闭自动获取编码，不会读取编码。勾选该项或点击“刷新”即可读取。"],
    es: ["Hojas de trucos (ESYS_OpenLauncher_Free)","Cargue un NCD (o CAF) en el editor FDL de la izquierda.","Compatibles","Todos para este CAFD","Todas las hojas","Actualizar","Mostrar:","Hoja:","Buscar:","Estado","Descripción","Hoja","Grupo","Función","Byte / máscara","Actual","Objetivo","Comentario","Ir a","Aplicar","Seleccione primero una entrada.","Esa función no existe en esta versión de CAFD.","entradas de hoja","compatibles con esta versión","valor(es) establecido(s) en el editor FDL","omitidos","Guarde y codifique en E-Sys como de costumbre.","✓ compatible","● ya configurado","◐ parcialmente compatible","✎ valor personalizado","✗ no está en esta versión","✗ valor no disponible en esta versión","✗ no compatible con esta versión","Trucos seleccionados","Marcar todos los mostrados","Códigos disponibles","Selec.","Filtro:","Por serie:","Por autor:","(Todos)","Revisar","Cargar códigos automáticamente","Seleccione códigos y pulse Aplicar o Revisar...","Hay otro CAFD abierto: pulse Actualizar para cargar sus códigos.","La carga automática está desactivada: no se leen códigos. Márquela (o pulse Actualizar) para leerlos."],
    fr: ["Fiches de codage (ESYS_OpenLauncher_Free)","Chargez un NCD (ou CAF) dans l’éditeur FDL à gauche.","Compatibles","Tout pour ce CAFD","Toutes les fiches","Actualiser","Afficher :","Fiche :","Rechercher :","État","Description","Fiche","Groupe","Fonction","Octet / masque","Actuel","Cible","Commentaire","Aller à","Appliquer","Sélectionnez d’abord une entrée.","Cette fonction n’existe pas dans cette version du CAFD.","entrées de fiche","compatibles avec cette version","valeur(s) définie(s) dans l’éditeur FDL","ignorés","Enregistrez et codez dans E-Sys comme d’habitude.","✓ compatible","● déjà défini","◐ partiellement compatible","✎ valeur personnalisée","✗ absent de cette version","✗ valeur absente de cette version","✗ incompatible avec cette version","Fiches sélectionnées","Cocher tous les éléments affichés","Codes disponibles","Sél.","Filtre :","Par série :","Par auteur :","(Tous)","Vérifier","Charger les codes automatiquement","Sélectionnez des codes puis cliquez sur Appliquer ou Vérifier...","Un autre CAFD est ouvert : cliquez sur Actualiser pour charger ses codes.","Le chargement automatique est désactivé : aucun code n’est lu. Cochez-le (ou cliquez sur Actualiser) pour les lire."],
    ru: ["Шпаргалки (ESYS_OpenLauncher_Free)","Загрузите NCD (или CAF) в редактор FDL слева.","Совместимые","Все для этого CAFD","Все шпаргалки","Обновить","Показать:","Шпаргалка:","Поиск:","Статус","Описание","Шпаргалка","Группа","Функция","Байт / маска","Текущее","Целевое","Комментарий","Перейти","Применить","Сначала выберите запись.","Этой функции нет в данной версии CAFD.","записей шпаргалки","подходят для этой версии","значение(я) установлено в редакторе FDL","пропущено","Сохраните и выполните кодирование в E-Sys как обычно.","✓ совместимо","● уже задано","◐ частично совместимо","✎ пользовательское значение","✗ отсутствует в этой версии","✗ значение отсутствует в этой версии","✗ не подходит для этой версии","Выбранные шпаргалки","Отметить все показанные","Доступные коды","Выбор","Фильтр:","Серия:","Автор:","(Все)","Проверить","Автозагрузка кодов","Выберите коды и нажмите «Применить» или «Проверить»...","Открыт другой CAFD: нажмите «Обновить», чтобы загрузить его коды.","Автозагрузка кодов выключена: коды не читаются. Включите её (или нажмите «Обновить»), чтобы прочитать их."],
    de: ["Codierhilfen (ESYS_OpenLauncher_Free)","Laden Sie links im FDL-Editor eine NCD (oder CAF).","Kompatibel","Alle für dieses CAFD","Alle Blätter","Aktualisieren","Anzeigen:","Blatt:","Suchen:","Status","Beschreibung","Blatt","Gruppe","Funktion","Byte / Maske","Aktuell","Ziel","Blattkommentar","Gehe zu","Anwenden","Wählen Sie zuerst einen Eintrag aus.","Diese Funktion ist in dieser CAFD-Version nicht vorhanden.","Einträge der Codierhilfe","passen zu dieser Version","Wert(e) im FDL-Editor gesetzt","übersprungen","Speichern und codieren Sie wie gewohnt in E-Sys.","✓ kompatibel","● bereits gesetzt","◐ teilweise kompatibel","✎ benutzerdefinierter Wert","✗ nicht in dieser Version","✗ Wert nicht in dieser Version","✗ nicht für diese Version","Ausgewählte Codierhilfen","Alle angezeigten ankreuzen","Verfügbare Codierungen","Auswahl","Filter:","Nach Baureihe:","Nach Autor:","(Alle)","Prüfen","Codes automatisch laden","Codes auswählen und Übernehmen oder Prüfen drücken...","Ein anderes CAFD ist geöffnet: Aktualisieren drücken, um seine Codes zu laden.","Codes automatisch laden ist aus: es werden keine Codes gelesen. Häkchen setzen (oder Aktualisieren drücken), um sie zu lesen."]
  };
  var KEYS = ["Cheat sheets (ESYS_OpenLauncher_Free)","Load an NCD (or CAF) in the FDL editor on the left.","Compatible","All for this CAFD","All sheets","Refresh","Show:","Sheet:","Search:","Status","Description","Sheet","Group","Function","Byte / mask","Current","Target","Sheet comment","Go to","Apply","Pick an entry first.","That function isn't in this CAFD version.","cheat sheet entries","fit this version","value(s) set in the FDL editor","skipped","Save and code in E-Sys as usual.","✓ compatible","● already set","◐ partly compatible","✎ custom value","✗ not in this version","✗ value not in this version","✗ not for this version","Selected cheats","Check all shown","Available Cheat Codes","Select","Filter:","By Series:","By Author:","(All)","Review","Auto Fetch Codes","Select codes and press Apply or Review button...","Another CAFD is open: press Refresh to load its codes.","Auto Fetch Codes is off: no codes are read. Tick it (or press Refresh) to read them."];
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

  // Your cheat sheet folder as the launcher has it now: read from its config.json, so a folder set (or changed) in the
  // launcher's Settings after E-Sys started is used without restarting E-Sys. Falls back to the folder E-Sys started with.
  function launcherConfig() {
    if (!h.configFile) return null;
    try {
      var f = new File(h.configFile);
      if (f.isFile()) return JSON.parse(String(new java.lang.String(java.nio.file.Files.readAllBytes(f.toPath()), "UTF-8")));
    } catch (eC) {}
    return null;
  }
  function cheatDir() {
    var cfg = launcherConfig();
    if (cfg && cfg.hasOwnProperty("cheat_sheets_dir")) return cfg.cheat_sheets_dir ? String(cfg.cheat_sheets_dir) : null;
    return h.localDir;
  }
  // The launcher's language changed in its Settings (no restart): the window is made again in that language.
  function followLanguage() {
    var cfg = launcherConfig();
    var lang = cfg && cfg.ui_language ? String(cfg.ui_language).toLowerCase() : null;
    if (!lang || lang === LANG || !PACKS[lang]) return;
    LANG = lang;
    log("Cheat Sheet: language changed to " + lang);
    if (!ui) return;                                   // not built yet: it is built in the new language
    var pane = buildPane();
    ui.pane = pane;
    noticed = null;
    if (split) {
      var at = split.getDividerLocation();
      split.setRightComponent(pane.panel);
      split.setDividerLocation(at);
      split.revalidate();
      split.repaint();
    }
    ui.reload(true);
  }
  // What the sheets were read from: the folder and each XML's name, size and time. Changes -> read them again.
  function sheetsSignature(dir) {
    var sig = String(dir || "");
    if (dir) xmlFiles(dir).forEach(function (f) { sig += "|" + f.getName() + ":" + f.length() + ":" + f.lastModified(); });
    return sig;
  }
  var loadedSig = null;

  function loadSheets() {
    sheetsByCafd = {};
    var localDir = cheatDir();
    loadedSig = sheetsSignature(localDir);
    sheetCount = 0;
    var sources = [];
    if (h.contribDir) allXml(h.contribDir).forEach(function (f) {
      var community = String(f.getParentFile().getName()) === "community-cheatsheets";
      sources.push({ f: f, kind: community ? "community (GPL-3.0)" : "contributed" });
    });
    if (localDir) xmlFiles(localDir).forEach(function (f) { sources.push({ f: f, kind: "local" }); });
    var dbf = javax.xml.parsers.DocumentBuilderFactory.newInstance();
    var loadOrder = 0, loadBlocks = 0;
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
          var blockNo = ++loadBlocks;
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
            // A code with no group id anywhere (sheets write `<group><function start="0" end="0" mask="0">00</function>`)
            // changes nothing: it is a title line (" ㆍSport Plus mode") or, with a blank description, a spacer. It is
            // kept as a label so the list shows the sheet's own layout: title, then its "├ on / └ off" codes.
            var label = !steps.some(function (s) { return s.addr; });
            if (label) steps = [];
            else if (!steps.length) continue;
            (sheetsByCafd[cid] || (sheetsByCafd[cid] = [])).push({
              order: loadOrder++,          // file order: sheets in load order, codes as written in each sheet
              block: blockNo,              // the <cafd> element it is written in: a title belongs to the codes of its block
              label: label,
              sheet: sheet, kind: sources[i].kind, author: String(ce.getAttribute("author") || sheet),
              series: String(ce.getAttribute("series") || ""),
              desc: String(code.getAttribute("description") || "(no description)"), steps: steps });
          }
        }
      } catch (e) {
        log("Cheat Sheet: skipped " + sources[i].f.getName() + ": " + e);
      }
    }
    log("Cheat Sheet: " + sheetCount + " sheets loaded (" + Object.keys(sheetsByCafd).length + " CAFD ids)" +
        (localDir ? " from " + localDir : ", no cheat sheet folder set"));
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
        // the group as E-Sys's FDL editor shows it ("3221 PfFesMaster, 24"), for Review and Apply messages
        var gLabel = "";
        try { gLabel = String(tree.convertValueToText(dgn, false, false, false, 0, false) || "").trim(); } catch (eL) {}
        if (gLabel.toUpperCase().indexOf(addr) !== 0) gLabel = addr + " " + String(dg.getName() || "");
        for (var c = 0; c < dgn.getChildCount(); c++) {
          var list = dgn.getChildAt(c);
          for (var f = 0; f < list.getChildCount(); f++) {
            var fnode = list.getChildAt(f), fn = uoOf(fnode);
            if (!fn || !fn.getStorageInfo) continue;
            var si = fn.getStorageInfo();
            var st = si && si.getStart() ? si.getStart().intValue() : 0;
            var en = si && si.getEnd() ? si.getEnd().intValue() : st;
            var mk = si && si.getMask() && si.getMask().getValue() ? normMask(si.getMask().getValue()) : "11111111b";
            res.fns[addr + "|" + st + "|" + en + "|" + mk] = { node: fnode, fn: fn, addr: addr, group: String(dg.getName() || ""), groupLabel: gLabel };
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
    // as the Review window shows it: "SportExpert ( 02 )"
    r.currentShown = interp && interp.getParamName() ? String(interp.getParamName()) + " ( " + showHex(curHex) + " )" : showHex(curHex);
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
    if (code.label) return { code: code, results: [], status: "label" };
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
  // E-Sys 3.x has no getCachedModules() / getCurrentModule(): the same maps and names are its fields cacheModules and
  // currentModule.
  function cachedModules(inst) {
    if (typeof inst.getCachedModules === "function") return inst.getCachedModules();
    return h.field(inst, inst.getClass(), "cacheModules").get(inst);
  }
  function currentModule(inst) {
    if (typeof inst.getCurrentModule === "function") return String(inst.getCurrentModule());
    return String(h.field(inst, inst.getClass(), "currentModule").get(inst));
  }
  function fdlController() {
    var ctl = h.cls("com.bmw.esys.gui.control.EsysController");
    var inst = h.field(null, ctl, "instance").get(null);
    var mc = cachedModules(inst).get("FDLEditor");
    if (!mc) return null;
    if (typeof mc.getFDLController === "function") return mc.getFDLController();
    if (typeof mc.setValue === "function") return mc;   // E-Sys 3.x: the FDL module is the FDLController itself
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
    // Ask for little space: E-Sys puts its module view in a scroll pane, so a tall preferred size made the whole FDL
    // editor taller than the window and the buttons were only reachable by scrolling. With this the pane takes the
    // height and width the window leaves it, at any resolution; the code list takes what the bottom part leaves.
    p.setPreferredSize(new Awt.Dimension(320, 100));
    var GBC = Awt.GridBagConstraints;
    function gbc(x, y, wx, w) {
      var c = new GBC(); c.gridx = x; c.gridy = y; c.weightx = wx; c.gridwidth = w || 1;
      c.fill = wx ? GBC.HORIZONTAL : GBC.NONE; c.anchor = GBC.WEST; c.insets = new Awt.Insets(2, 2, 2, 2); return c;
    }

    // checked: entries ticked in the Select column (kept while the list is filtered, cleared for another CAFD)
    var state = { ix: null, tree: null, codes: [], view: [], sel: null, selected: [], checked: [] };
    var ALL = tr("(All)");
    var codeCols = [tr("Select"), tr("Description")];
    // title / spacer lines of a sheet: shown in place, never ticked, applied or reviewed
    function isLabel(x) { return !!(x && x.code.label); }
    function isChecked(x) { return state.checked.indexOf(x.code) >= 0; }
    function setChecked(x, on) {
      if (isLabel(x)) return;
      var i = state.checked.indexOf(x.code);
      if (on && i < 0) state.checked.push(x.code);
      if (!on && i >= 0) state.checked.splice(i, 1);
    }
    var codeModel = new Sw.table.AbstractTableModel({
      getRowCount: function () { return state.view.length; },
      getColumnCount: function () { return 2; },
      getColumnName: function (c) { return codeCols[c]; },
      getColumnClass: function (c) { return c === 0 ? java.lang.Boolean.class : java.lang.Object.class; },
      isCellEditable: function (r, c) { return c === 0 && !isLabel(state.view[r]); },
      getValueAt: function (r, c) {
        var x = state.view[r];
        if (c !== 0) return x.code.desc;
        return isLabel(x) ? null : java.lang.Boolean.valueOf(isChecked(x));
      },
      setValueAt: function (v, r, c) {
        if (c !== 0 || r < 0 || r >= state.view.length) return;
        setChecked(state.view[r], v === true || String(v) === "true");
        codeModel.fireTableCellUpdated(r, 0);
        updateSelection();
      }
    });
    var codeTable = new Sw.JTable(codeModel);
    // the description's colour is the entry's status (green: fits, blue: already set, orange: partly / custom value);
    // its tooltip says the status, the sheet, the author and the series
    var baseRenderer = new Sw.table.DefaultTableCellRenderer();
    codeTable.setDefaultRenderer(java.lang.Object.class, new Sw.table.TableCellRenderer({
      getTableCellRendererComponent: function (t, v, sel, foc, row, col) {
        var c = baseRenderer.getTableCellRendererComponent(t, v, sel, foc, row, col);
        var x = state.view[row];
        c.setFont(t.getFont());
        if (isLabel(x)) {                               // a sheet's title line, in bold; a spacer stays an empty row
          c.setFont(t.getFont().deriveFont(Awt.Font.BOLD));
          if (!sel) c.setForeground(t.getForeground());
          c.setToolTipText(null);
        } else if (x) {
          if (!sel) c.setForeground(x.status === "ok" ? t.getForeground() : STATUS[x.status].color);
          c.setToolTipText("<html><b>" + x.code.desc + "</b><br>" + STATUS[x.status].text + "<br>" + x.code.sheet +
                           " · " + x.code.author + (x.code.series ? "<br>" + x.code.series : "") + "</html>");
        }
        return c;
      }
    }));
    // no check box on a title / spacer line
    var boolRenderer = codeTable.getDefaultRenderer(java.lang.Boolean.class), blankRenderer = new Sw.table.DefaultTableCellRenderer();
    codeTable.setDefaultRenderer(java.lang.Boolean.class, new Sw.table.TableCellRenderer({
      getTableCellRendererComponent: function (t, v, sel, foc, row, col) {
        if (isLabel(state.view[row])) return blankRenderer.getTableCellRendererComponent(t, "", sel, false, row, col);
        return boolRenderer.getTableCellRendererComponent(t, v, sel, foc, row, col);
      }
    }));
    codeTable.setSelectionMode(Sw.ListSelectionModel.MULTIPLE_INTERVAL_SELECTION);
    codeTable.setShowGrid(true);
    codeTable.setGridColor(new Awt.Color(0xE0, 0xE0, 0xE0));
    var checkCol = codeTable.getColumnModel().getColumn(0);
    checkCol.setPreferredWidth(44); checkCol.setMinWidth(34); checkCol.setMaxWidth(56);
    codeTable.getColumnModel().getColumn(1).setPreferredWidth(400);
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
    // a click on the "Select" header ticks every shown entry (or unticks them when all are ticked)
    function checkAllShown(on) {
      state.view.forEach(function (x) { setChecked(x, on); });
      codeModel.fireTableRowsUpdated(0, Math.max(0, state.view.length - 1));
      updateSelection();
    }
    codeTable.getTableHeader().addMouseListener(new Awt.event.MouseAdapter({
      mouseClicked: function (e) {
        var codes = state.view.filter(function (x) { return !isLabel(x); });
        if (codeTable.columnAtPoint(e.getPoint()) !== 0 || !codes.length) return;
        checkAllShown(!codes.every(isChecked));
      }
    }));
    codeTable.getTableHeader().setToolTipText(tr("Check all shown"));
    // a double click selects the entry's (first) function in the FDL tree
    codeTable.addMouseListener(new Awt.event.MouseAdapter({
      mouseClicked: function (e) {
        if (e.getClickCount() !== 2 || codeTable.columnAtPoint(e.getPoint()) === 0) return;
        var row = codeTable.rowAtPoint(e.getPoint());
        var x = row >= 0 ? state.view[codeTable.convertRowIndexToModel(row)] : null;
        if (!x || isLabel(x)) return;
        var hit = null;
        x.results.forEach(function (r) { if (!hit && r.hit) hit = r; });
        if (!hit) { say(tr("That function isn't in this CAFD version.")); return; }
        goTo(state.tree, hit.hit.node);
      }
    }));
    var listPanel = new Sw.JPanel(new Awt.BorderLayout());
    listPanel.setBorder(Sw.BorderFactory.createTitledBorder(tr("Available Cheat Codes")));
    listPanel.add(new Sw.JScrollPane(codeTable), Awt.BorderLayout.CENTER);
    p.add(listPanel, Awt.BorderLayout.CENTER);

    // ---- Filter / By Series / By Author
    var search = new Sw.JTextField();
    var seriesBox = new Sw.JComboBox(Java.to([ALL], "java.lang.Object[]"));
    var authorBox = new Sw.JComboBox(Java.to([ALL], "java.lang.Object[]"));
    seriesBox.setPrototypeDisplayValue("F015, F016");
    authorBox.setPrototypeDisplayValue("Almaretto____");
    var filters = new Sw.JPanel(new Awt.GridBagLayout());
    filters.add(new Sw.JLabel(tr("Filter:")), gbc(0, 0, 0));
    filters.add(search, gbc(1, 0, 1, 4));
    filters.add(new Sw.JLabel(tr("By Series:")), gbc(0, 1, 0));
    filters.add(seriesBox, gbc(1, 1, 0));
    filters.add(new Sw.JLabel(tr("By Author:")), gbc(2, 1, 0));
    filters.add(authorBox, gbc(3, 1, 0));
    filters.add(new Sw.JLabel(""), gbc(4, 1, 1));

    // ---- messages (review, apply results, hints)
    // a text pane, so Apply can colour its lines: the functions set in blue bold, then "Done." in bold
    var msg = new Sw.JTextPane();
    msg.setEditable(false);
    msg.setFont(new Awt.Font(Awt.Font.DIALOG, Awt.Font.PLAIN, 12));
    var HINT = tr("Select codes and press Apply or Review button...");
    msg.setText(HINT);
    function say(text) { msg.setText(String(text)); msg.setCaretPosition(0); }
    // lines: [{text, color, bold}]
    function sayStyled(lines) {
      msg.setText("");
      var doc = msg.getStyledDocument(), SC = Sw.text.StyleConstants;
      lines.forEach(function (l, i) {
        var a = new Sw.text.SimpleAttributeSet();
        SC.setBold(a, !!l.bold);
        if (l.color) SC.setForeground(a, l.color);
        doc.insertString(doc.getLength(), (i ? "\n" : "") + l.text, a);
      });
      msg.setCaretPosition(0);
    }
    var msgScroll = new Sw.JScrollPane(msg);
    msgScroll.setPreferredSize(new Awt.Dimension(300, 92));

    // ---- Refresh / Apply / Review / Auto Fetch Codes
    var refresh = new Sw.JButton(tr("Refresh")), bApply = new Sw.JButton(tr("Apply")), bReview = new Sw.JButton(tr("Review"));
    var autoFetch = new Sw.JCheckBox(tr("Auto Fetch Codes"), h.autoFetch !== false);
    bApply.setToolTipText(tr("Pick these values in the FDL editor (only the open NCD changes; save and code in E-Sys as usual)"));
    bReview.setToolTipText(tr("Review"));
    if (h.applyEnabled === false) {                 // untested E-Sys version without "Try anyway"
      bApply.setEnabled(false);
      bApply.setToolTipText(h.applyOffReason || tr("Apply is off on this E-Sys version"));
    }
    var buttons = new Sw.JPanel(new Awt.GridBagLayout());
    buttons.add(refresh, gbc(0, 0, 0));
    buttons.add(bApply, gbc(1, 0, 1));
    buttons.add(bReview, gbc(2, 0, 0));
    buttons.add(autoFetch, gbc(3, 0, 0));

    var bottom = new Sw.JPanel(new Awt.BorderLayout(0, 4));
    bottom.add(filters, Awt.BorderLayout.NORTH);
    bottom.add(msgScroll, Awt.BorderLayout.CENTER);
    bottom.add(buttons, Awt.BorderLayout.SOUTH);
    p.add(bottom, Awt.BorderLayout.SOUTH);

    // natural, case-insensitive order: "G20" < "G21" < "RR4" < "RR11", "Code 2" < "Code 10"
    function natCompare(a, b) {
      var x = String(a || "").toLowerCase().match(/\d+|\D+/g) || [], y = String(b || "").toLowerCase().match(/\d+|\D+/g) || [];
      for (var i = 0; i < x.length && i < y.length; i++) {
        if (x[i] === y[i]) continue;
        var dx = /^\d/.test(x[i]), dy = /^\d/.test(y[i]);
        if (dx && dy) { var n = parseInt(x[i], 10) - parseInt(y[i], 10); if (n) return n < 0 ? -1 : 1; return x[i].length - y[i].length; }
        return x[i] < y[i] ? -1 : 1;
      }
      return x.length - y.length;
    }
    function seriesOf(x) {
      return String(x.code.series || "").split(/[,;\/]+/).map(function (s) { return s.trim().toUpperCase(); }).filter(Boolean);
    }
    function filterView() {
      var se = seriesBox.getSelectedItem(), au = authorBox.getSelectedItem(), q = String(search.getText() || "").toLowerCase();
      se = se && String(se) !== ALL ? String(se) : null;
      au = au && String(au) !== ALL ? String(au) : null;
      function fits(x, headText) {
        if (x.status === "bad") return false;                     // only the codes this CAFD version can take
        if (se && seriesOf(x).indexOf(se) < 0) return false;
        if (au && x.code.author !== au) return false;
        if (q && (headText + " " + x.code.desc + " " + x.code.sheet + " " + x.code.author + " " +
                  x.results.map(function (r) { return r.fname + " " + r.step.comment; }).join(" ")).toLowerCase().indexOf(q) < 0) return false;
        return true;
      }
      // The list follows the sheet's layout. A section is its title line(s), then its codes, up to a spacer line, the
      // next title after codes, or the end of its <cafd> block. A section shows its titles when one of its codes is
      // shown (a search for the title shows all its codes); a title with no codes at all is a note, shown unfiltered.
      var sections = [], cur = null;
      state.codes.forEach(function (x) {
        var blank = isLabel(x) && !String(x.code.desc).trim();
        if (!cur || cur.block !== x.code.block || (isLabel(x) && !blank && cur.codes.length)) {
          cur = { block: x.code.block, heads: [], codes: [], spacer: null };
          sections.push(cur);
        }
        if (blank) { cur.spacer = x; cur = null; }
        else if (isLabel(x)) cur.heads.push(x);
        else cur.codes.push(x);
      });
      var out = [];
      sections.forEach(function (s) {
        var headText = s.heads.map(function (x) { return x.code.desc; }).join(" ");
        var rows;
        if (s.codes.length) {
          var shown = s.codes.filter(function (x) { return fits(x, headText); });
          if (!shown.length) return;
          rows = s.heads.concat(shown);
        } else {
          if (!s.heads.length) return;
          if ((se || au) || (q && headText.toLowerCase().indexOf(q) < 0)) return;
          rows = s.heads;
        }
        rows.forEach(function (x) { out.push(x); });
        if (s.spacer) out.push(s.spacer);
      });
      while (out.length && isLabel(out[out.length - 1]) && !String(out[out.length - 1].code.desc).trim()) out.pop();
      state.view = out;
      codeModel.fireTableDataChanged();
      updateSelection();
    }
    function fillBox(box, values) {
      var cur = box.getSelectedItem();
      var items = [ALL].concat(values.sort(natCompare));
      box.setModel(new Sw.DefaultComboBoxModel(Java.to(items, "java.lang.Object[]")));
      if (cur && items.indexOf(String(cur)) >= 0) box.setSelectedItem(cur);
    }
    var filling = false;
    function recheck(keepSel) {
      if (!state.ix) return;
      state.ix = indexCaf(state.tree);
      state.codes = (sheetsByCafd[state.ix.cid] || []).map(function (code) { return checkCode(state.ix, code); });
      // in file order (the order the codes are written in the sheet files), whatever the status: applying a code keeps its place
      state.codes.sort(function (a, b) { return a.code.order - b.code.order; });
      var fit = state.codes.filter(function (x) { return x.status !== "bad" && !isLabel(x); });
      var series = [], authors = [];
      fit.forEach(function (x) {
        seriesOf(x).forEach(function (s) { if (series.indexOf(s) < 0) series.push(s); });
        if (authors.indexOf(x.code.author) < 0) authors.push(x.code.author);
      });
      filling = true;
      fillBox(seriesBox, series);
      fillBox(authorBox, authors);
      filling = false;
      listPanel.setBorder(Sw.BorderFactory.createTitledBorder(tr("Available Cheat Codes")));   // title only, no CAFD / counts
      filterView();
      if (!keepSel) say(HINT);
    }
    function load(tree) {
      state.tree = tree;
      var prevCid = state.ix ? state.ix.cid + "_" + state.ix.ver : null;
      state.ix = tree ? indexCaf(tree) : null;
      if (!state.ix || state.ix.cid + "_" + state.ix.ver !== prevCid) state.checked = [];   // another CAFD
      if (!state.ix) {
        listPanel.setBorder(Sw.BorderFactory.createTitledBorder(tr("Available Cheat Codes")));
        state.codes = []; filterView();
        say(tr("Load an NCD (or CAF) in the FDL editor on the left."));
        return;
      }
      if (sheetsByCafd === null) loadSheets();
      recheck(false);
    }
    function updateSelection() {
      var selected = [];
      if (state.checked.length) {
        state.codes.forEach(function (x) { if (isChecked(x)) selected.push(x); });
      } else {
        var rows = codeTable.getSelectedRows();
        for (var n = 0; n < rows.length; n++) {
          var row = codeTable.convertRowIndexToModel(rows[n]);
          if (row >= 0 && row < state.view.length && !isLabel(state.view[row])) selected.push(state.view[row]);
        }
      }
      state.selected = selected;
      state.sel = selected.length ? selected[0] : null;
    }
    // "3221 PfFesMaster, 24" + "FesSportWorldMode1": the function's group as the FDL editor shows it, and its name
    function fdlGroup(r) { return r.hit ? r.hit.groupLabel || r.step.addr : r.step.addr; }
    function fdlName(r) { return r.fname || r.step.comment || ("[" + r.step.start + (r.step.end > r.step.start ? "-" + r.step.end : "") + " " + r.step.mask + "]"); }

    // Review: a "Cheat Sheet Review" window lists what the ticked codes would change (FDL / Current Value / New Value /
    // Comment), one row per function; nothing is changed. The same window is reused and brought to the front.
    var reviewWin = null, reviewModel = null, reviewRows = [];
    var reviewCols = ["FDL", "Current Value", "New Value", "Comment"];
    function review() {
      if (!state.selected.length) { say(tr("Pick an entry first.")); return; }
      reviewRows = [];
      state.selected.forEach(function (x) {
        x.results.forEach(function (r) {
          reviewRows.push([fdlGroup(r) + " -> " + fdlName(r),
                           r.hit ? (r.currentShown || "") : STATUS[r.status].text,
                           String(r.step.value),
                           r.step.comment || r.fname || x.code.desc]);
        });
      });
      if (!reviewWin) {
        reviewModel = new Sw.table.AbstractTableModel({
          getRowCount: function () { return reviewRows.length; },
          getColumnCount: function () { return reviewCols.length; },
          getColumnName: function (c) { return reviewCols[c]; },
          isCellEditable: function () { return false; },
          getValueAt: function (r, c) { return reviewRows[r][c]; }
        });
        var t = new Sw.JTable(reviewModel);
        t.setShowGrid(true);
        t.setGridColor(new Awt.Color(0xE0, 0xE0, 0xE0));
        t.setFillsViewportHeight(true);
        var cm = t.getColumnModel();
        [420, 190, 190, 420].forEach(function (w, i) { cm.getColumn(i).setPreferredWidth(w); });
        var owner = null;
        try { owner = h.esysFrame(); } catch (eO) {}
        reviewWin = new Sw.JDialog(owner, "Cheat Sheet Review", false);
        reviewWin.setDefaultCloseOperation(Sw.WindowConstants.HIDE_ON_CLOSE);
        reviewWin.getContentPane().add(new Sw.JScrollPane(t));
        reviewWin.setSize(1230, 460);
        reviewWin.setLocationRelativeTo(owner);
      }
      reviewModel.fireTableDataChanged();
      reviewWin.setVisible(true);
      reviewWin.toFront();
    }
    codeTable.getSelectionModel().addListSelectionListener(function (e) {
      if (e.getValueIsAdjusting()) return;
      updateSelection();
    });
    search.getDocument().addDocumentListener(new Sw.event.DocumentListener({
      insertUpdate: function () { filterView(); }, removeUpdate: function () { filterView(); }, changedUpdate: function () { filterView(); }
    }));
    seriesBox.addActionListener(function () { if (!filling) filterView(); });
    authorBox.addActionListener(function () { if (!filling) filterView(); });
    // Auto Fetch Codes ticked: the codes of the CAFD open in the FDL editor are read (now and for every CAFD opened).
    // Unticked: no codes are read; the list is emptied until it is ticked again (or Refresh is pressed).
    function clearCodes(text) {
      state.codes = []; state.checked = []; state.ix = null;
      listPanel.setBorder(Sw.BorderFactory.createTitledBorder(tr("Available Cheat Codes")));
      filterView();
      say(text);
    }
    autoFetch.addActionListener(function () {
      h.autoFetch = autoFetch.isSelected();
      if (h.autoFetch) ui.reload(true);
      else clearCodes(tr("Auto Fetch Codes is off: no codes are read. Tick it (or press Refresh) to read them."));
    });
    // Refresh: the launcher's cheat sheet folder and its files are read again (no E-Sys restart)
    refresh.addActionListener(function () { loadSheets(); ui.reload(true); });
    bReview.addActionListener(function () { review(); });
    bApply.addActionListener(function () {
      var entries = state.selected && state.selected.length ? state.selected.slice(0) : (state.sel ? [state.sel] : []);
      if (!entries.length) { say(tr("Pick an entry first.")); return; }
      var done = 0, skipped = [], errs = [], applied = [], shown = [];
      entries.forEach(function (entry) {
        entry.results.forEach(function (r) {
          // "3221 PfFesMaster, 24 > FesSportWorldMode1 |> 02"
          var line = fdlGroup(r) + " > " + fdlName(r) + " |> " + r.step.value;
          if (r.status === "ok" || r.status === "custom") {
            try {
              if (r.status === "ok") applyStep(state.tree, r); else applyCustom(state.tree, r);
              done++;
              shown.push({ text: line, color: BLUE, bold: true });
            } catch (e) {
              errs.push((r.fname || r.step.addr + "/" + r.step.start) + ": " + e);
              shown.push({ text: line + "  ✗ " + e, color: RED, bold: true });
            }
          } else if (r.status === "set") {
            shown.push({ text: line + "  (" + STATUS.set.text + ")", color: BLUE, bold: true });
          } else {
            skipped.push((r.fname || r.step.addr + "/" + r.step.start) + " (" + STATUS[r.status].text + ")");
            shown.push({ text: line + "  (" + STATUS[r.status].text + ")", color: RED, bold: true });
          }
        });
        applied.push(entry.code.desc);
      });
      log("Cheat Sheet: applied " + entries.length + " selected entr(y/ies) [" + applied.join(", ") + "]: " + done + " value(s)" +
          (skipped.length ? ", skipped " + skipped.join(", ") : "") + (errs.length ? ", errors " + errs.join("; ") : ""));
      recheck(true);
      shown.push({ text: "Done.", bold: true });
      sayStyled(shown);
    });
    return { panel: p, load: load, recheck: recheck, state: state, filterView: filterView, review: review, message: msg,
             search: search, seriesBox: seriesBox, authorBox: authorBox, autoFetch: autoFetch, table: codeTable,
             off: function () { clearCodes(tr("Auto Fetch Codes is off: no codes are read. Tick it (or press Refresh) to read them.")); } };
  }

  // ------------------------------------------------------------------ window = FDL Editor + pane
  var split = null, lastCaf = null;

  // E-Sys's FDL Editor module view (null when it was never opened), the frame's "currentView" field and its value
  function fdlState() {
    var ctlClass = h.cls("com.bmw.esys.gui.control.EsysController");     // EsysGUIController on E-Sys 26.04
    var inst = h.field(null, ctlClass, "instance").get(null);
    var frame = h.esysFrame();
    var curField = h.field(null, h.cls("com.bmw.esys.gui.control.EsysFrame"), "currentView");
    var fdl = null;
    try { var mc = cachedModules(inst).get("FDLEditor"); fdl = mc ? mc.getView() : null; } catch (eM) {}
    return { ctlClass: ctlClass, inst: inst, frame: frame, curField: curField, fdl: fdl, shown: curField.get(frame) };
  }
  // Put the cheat code pane next to the FDL Editor view that is on screen (view): E-Sys's view moves into our split.
  function dock(st, view) {
    if (!ui) {
      var pane = buildPane();
      ui = { pane: pane, reload: function (force) { lastCaf = null; if (force) forceLoad = true; } };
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
      st.curField.set(st.frame, split);
      split.setDividerLocation(0.6);
    }
    split.setVisible(true);   // E-Sys hides the view it switches away from (EsysFrame.setCurrentViewVisible)
    lastCaf = null;
    var w = Sw.SwingUtilities.getWindowAncestor(split);
    if (w) { w.validate(); w.repaint(); }
  }

  function open() {
    var st = fdlState();
    var ctl = Java.type(st.ctlClass.getName());                          // static openModule(...) below
    // Is E-Sys's FDL editor view (or our split around it) what's on screen? E-Sys's "current module" isn't enough: one
    // of our tool views (FA Helper, DTC, ...) can be showing while E-Sys still has FDLEditor as its module.
    if (st.shown !== split && (!st.fdl || st.shown !== st.fdl)) {
      if (st.fdl && currentModule(st.inst) === "FDLEditor") {
        // E-Sys is still in its FDL Editor, only covered by one of our views: put its view back as it is (re-opening
        // the module would exit it first and could drop the NCD that's open in it)
        Java.type("com.bmw.esys.gui.AbstractView").replace(st.shown, st.fdl);
        st.curField.set(st.frame, st.fdl);
        st.fdl.setVisible(true);
      } else {
        ctl.openModule("FDLEditor", "module.section.editors", new java.util.HashMap());   // E-Sys's own FDL Editor module
      }
    }
    st = fdlState();
    dock(st, st.shown);
    h.selectOurBar();
  }

  // Editors & Viewers > FDL-Editor (E-Sys's own button): the cheat code pane docks next to it there as well, so it is
  // always beside the FDL editor in an E-Sys started by ESYS_OpenLauncher_Free (-Docm.cheatAutoDock=0 turns this off).
  // java.lang.System by its full name: this file has no "System" shorthand (v0.6.5 used one, the file failed to load and
  // the Cheat Sheet button and window were gone)
  var AUTO_DOCK = true;
  try { AUTO_DOCK = String(java.lang.System.getProperty("ocm.cheatAutoDock", "1")) !== "0"; } catch (eA) {}
  var dockFailed = false;
  // The FDL editor view is recognised by what the agent put into it: the "Storage Info" box in its Filter (a panel with
  // the client property ocm.siFilter). E-Sys's module bookkeeping alone wasn't enough on E-Sys 26.x (v0.6.9 compared the
  // on-screen view with the cached module's view and the module name, and never docked).
  function hasSiFilter(comp, depth) {
    if (!comp || depth > 12) return false;
    try { if (comp instanceof Sw.JComponent && comp.getClientProperty("ocm.siFilter") != null) return true; } catch (e) {}
    if (comp instanceof Awt.Container) {
      var kids = comp.getComponents();
      for (var i = 0; i < kids.length; i++) if (hasSiFilter(kids[i], depth + 1)) return true;
    }
    return false;
  }
  var lastSeen = null, seenLogs = 0, dockErrors = 0;
  function autoDock() {
    if (!AUTO_DOCK || dockFailed) return;
    var st = null;
    // E-Sys's main window and controller come up some seconds after the agent: until then there is nothing to dock to.
    // (v0.7.0 counted that NullPointerException as a failure and never tried again.)
    try { st = fdlState(); } catch (eS) { return; }
    if (!st || !st.inst || !st.frame) return;
    try {
      var shown = st.shown;
      if (!shown || shown === split) return;
      var mod = "";
      try { mod = currentModule(st.inst); } catch (eM) {}
      var cname = cn(shown);
      var isFdl = (st.fdl && shown === st.fdl) || /fdl/i.test(mod) || /fdl/i.test(cname);
      var filter = hasSiFilter(shown, 0);
      if (shown !== lastSeen && seenLogs < 30) {   // what is on screen, once per view: tells why it did or didn't dock
        lastSeen = shown; seenLogs++;
        log("Cheat Sheet: view " + cname + ", module " + mod + ", FDL editor " + isFdl + ", Storage Info box " + filter);
      }
      if (!(isFdl && filter) && !(st.fdl && shown === st.fdl)) return;
      dock(st, shown);
      log("Cheat Sheet: docked next to E-Sys's FDL-Editor");
    } catch (e) {
      dockErrors++;
      log("Cheat Sheet: could not dock next to the FDL-Editor (" + dockErrors + "/3): " + e);
      if (dockErrors >= 3) dockFailed = true;   // E-Sys's FDL-Editor stays as it is; the Cheat Sheet button still works
    }
  }

  // While the window is showing: follow what the FDL editor has open. A newly opened CAFD is checked one tick later (after
  // the agent has labelled it, so value names like "aktiv" resolve) and once more ~5 s later (labels from a definition
  // that was built on demand).
  var pending = null, recheckAt = 0, ticks = 0, forceLoad = false, noticed = null;
  function tick() {
    ticks++;
    try { autoDock(); } catch (eD) {}   // never stops the Cheat Sheet window itself
    if (ticks % 5 === 0) { try { followLanguage(); } catch (eL) { log("Cheat Sheet: language switch failed: " + eL); } }
    // every ~5 s: the cheat sheet folder set in the launcher, or its files, changed -> read the sheets again
    if (ticks % 5 === 0 && sheetsByCafd !== null && ui) {
      try {
        if (sheetsSignature(cheatDir()) !== loadedSig) {
          log("Cheat Sheet: cheat sheet folder or files changed, reading them again");
          loadSheets();
          if (h.autoFetch !== false) ui.reload(true);
        }
      } catch (eW) {}
    }
    if (!split || !split.isShowing() || !ui) return;
    var tree = findTree(split.getLeftComponent());
    var caf = tree ? uoOf(tree.getModel().getRoot()) : null;
    if (caf !== lastCaf) {
      // Auto Fetch Codes off: the CAFD's codes aren't read (Refresh reads them once)
      if (h.autoFetch === false && !forceLoad) {
        if (noticed !== caf) { noticed = caf; try { ui.pane.off(); } catch (eN) {} }
        return;
      }
      if (pending !== caf) { pending = caf; return; }
      forceLoad = false; noticed = null;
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
                   fdlController: fdlController, tvalueHex: tvalueHex, buildPane: buildPane,
                   loadSheets: loadSheets, cheatDir: cheatDir, sheetCount: function () { return sheetCount; },
                   followLanguage: followLanguage, tr: function (s) { return tr(s); } } };
});
