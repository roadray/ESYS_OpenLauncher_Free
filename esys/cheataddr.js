// FDL Cheat Address (ESYS_OpenLauncher_Free section in E-Sys): pick an NCD file, choose functions and the value each
// should have, and get the cheat sheet XML for them (the format the Cheat Sheet window reads):
//
//   <cafd id="00000DED" name="HU_ENTRYNAV" author="..." series="">
//     <code description="...">
//       <group id="3001">
//         <function start="65" end="65" mask="01000000b">01</function>
//       </group>
//     </code>
//   </cafd>
//
// Reads the NCD and the CAFD's definition with the same code as Compare NCD (tools.js); writes nothing unless you
// press Save. Loaded by tools.js.
(function (api) {
  var File = java.io.File;
  var Sw = javax.swing;
  var Awt = java.awt;
  var log = api.log;

  // Text in the launcher's UI language (Settings > Language); English is the key. Follows a change in the launcher's
  // Settings without restarting E-Sys (tick). CAFD names, function names and values stay as the definition has them.
  var LANG = String(api.uiLanguage || "ko").toLowerCase();
  var TEXT = {"FDL Cheat Address (ESYS_OpenLauncher_Free)":{"ko":"FDL 치트 주소 (ESYS_OpenLauncher_Free)","ja":"FDL チートアドレス (ESYS_OpenLauncher_Free)","zh":"FDL 编码地址 (ESYS_OpenLauncher_Free)","es":"Direcciones FDL de trucos (ESYS_OpenLauncher_Free)","fr":"Adresses FDL de codage (ESYS_OpenLauncher_Free)","ru":"Адреса FDL для шпаргалок (ESYS_OpenLauncher_Free)","de":"FDL-Codieradressen (ESYS_OpenLauncher_Free)"},
    "Load":{"ko":"불러오기","ja":"読み込み","zh":"加载","es":"Cargar","fr":"Charger","ru":"Загрузить","de":"Laden"},
    "Pick an NCD file":{"ko":"NCD 파일 선택","ja":"NCD ファイルを選択","zh":"选择 NCD 文件","es":"Elegir un archivo NCD","fr":"Choisir un fichier NCD","ru":"Выбрать файл NCD","de":"NCD-Datei wählen"},
    "NCD file:":{"ko":"NCD 파일:","ja":"NCD ファイル:","zh":"NCD 文件：","es":"Archivo NCD:","fr":"Fichier NCD :","ru":"Файл NCD:","de":"NCD-Datei:"},
    "Pick the NCD of the ECU (CAFD_xxxxxxxx_xxx_xxx_xxx.ncd), then Load.":{"ko":"ECU의 NCD 파일(CAFD_xxxxxxxx_xxx_xxx_xxx.ncd)을 고른 뒤 불러오기를 누르세요.","ja":"ECU の NCD（CAFD_xxxxxxxx_xxx_xxx_xxx.ncd）を選んで「読み込み」を押してください。","zh":"选择 ECU 的 NCD（CAFD_xxxxxxxx_xxx_xxx_xxx.ncd），然后点击“加载”。","es":"Elija el NCD de la ECU (CAFD_xxxxxxxx_xxx_xxx_xxx.ncd) y pulse Cargar.","fr":"Choisissez le NCD de l’ECU (CAFD_xxxxxxxx_xxx_xxx_xxx.ncd), puis Charger.","ru":"Выберите NCD блока (CAFD_xxxxxxxx_xxx_xxx_xxx.ncd) и нажмите «Загрузить».","de":"Wählen Sie die NCD des Steuergeräts (CAFD_xxxxxxxx_xxx_xxx_xxx.ncd) und dann Laden."},
    "Search":{"ko":"검색","ja":"検索","zh":"搜索","es":"Buscar","fr":"Rechercher","ru":"Найти","de":"Suchen"},
    "Search for:":{"ko":"검색어:","ja":"検索語:","zh":"搜索：","es":"Buscar:","fr":"Rechercher :","ru":"Искать:","de":"Suchen nach:"},
    "Add  >":{"ko":"추가  >","ja":"追加  >","zh":"添加  >","es":"Añadir  >","fr":"Ajouter  >","ru":"Добавить  >","de":"Hinzufügen  >"},
    "Add the selected functions (or double-click a function, or one of its values)":{"ko":"선택한 기능을 추가합니다 (값을 더블클릭해도 추가됩니다)","ja":"選択した機能を追加します（値をダブルクリックしても追加できます）","zh":"添加所选功能（也可双击某个值）","es":"Añade las funciones seleccionadas (o haga doble clic en un valor)","fr":"Ajoute les fonctions sélectionnées (ou double-cliquez sur une valeur)","ru":"Добавить выбранные функции (или дважды щёлкните значение)","de":"Fügt die gewählten Funktionen hinzu (oder Doppelklick auf einen Wert)"},
    "Functions of the CAFD":{"ko":"CAFD 기능 목록","ja":"CAFD の機能","zh":"CAFD 的功能","es":"Funciones del CAFD","fr":"Fonctions du CAFD","ru":"Функции CAFD","de":"Funktionen des CAFD"},
    "Group":{"ko":"그룹","ja":"グループ","zh":"组","es":"Grupo","fr":"Groupe","ru":"Группа","de":"Gruppe"},
    "Function":{"ko":"기능","ja":"機能","zh":"功能","es":"Función","fr":"Fonction","ru":"Функция","de":"Funktion"},
    "Value":{"ko":"값","ja":"値","zh":"值","es":"Valor","fr":"Valeur","ru":"Значение","de":"Wert"},
    "Remove":{"ko":"삭제","ja":"削除","zh":"移除","es":"Quitar","fr":"Retirer","ru":"Удалить","de":"Entfernen"},
    "Clear":{"ko":"모두 지우기","ja":"すべて消去","zh":"全部清除","es":"Vaciar","fr":"Tout effacer","ru":"Очистить","de":"Leeren"},
    "Remove the selected functions":{"ko":"선택한 기능을 목록에서 뺍니다","ja":"選択した機能を外します","zh":"移除所选功能","es":"Quita las funciones seleccionadas","fr":"Retire les fonctions sélectionnées","ru":"Убрать выбранные функции","de":"Entfernt die gewählten Funktionen"},
    "Remove every chosen function":{"ko":"추가한 기능을 모두 뺍니다","ja":"追加した機能をすべて外します","zh":"移除全部已选功能","es":"Quita todas las funciones elegidas","fr":"Retire toutes les fonctions choisies","ru":"Убрать все выбранные функции","de":"Entfernt alle gewählten Funktionen"},
    "Chosen functions (pick each value in the Value column)":{"ko":"선택한 기능 (값 칸에서 값을 고르세요)","ja":"選択した機能（値の列で値を選んでください）","zh":"已选功能（在“值”列中选择值）","es":"Funciones elegidas (elija cada valor en la columna Valor)","fr":"Fonctions choisies (choisissez chaque valeur dans la colonne Valeur)","ru":"Выбранные функции (выберите значение в столбце «Значение»)","de":"Gewählte Funktionen (Wert in der Spalte Wert wählen)"},
    "Description:":{"ko":"설명:","ja":"説明:","zh":"描述：","es":"Descripción:","fr":"Description :","ru":"Описание:","de":"Beschreibung:"},
    "Author:":{"ko":"작성자:","ja":"作成者:","zh":"作者：","es":"Autor:","fr":"Auteur :","ru":"Автор:","de":"Autor:"},
    "Series:":{"ko":"시리즈:","ja":"シリーズ:","zh":"车系：","es":"Serie:","fr":"Série :","ru":"Серия:","de":"Baureihe:"},
    "Copy":{"ko":"복사","ja":"コピー","zh":"复制","es":"Copiar","fr":"Copier","ru":"Копировать","de":"Kopieren"},
    "Save XML...":{"ko":"XML 저장...","ja":"XML を保存...","zh":"保存 XML...","es":"Guardar XML...","fr":"Enregistrer le XML...","ru":"Сохранить XML...","de":"XML speichern..."},
    "Copy the XML to the clipboard":{"ko":"XML을 클립보드에 복사합니다","ja":"XML をクリップボードにコピーします","zh":"将 XML 复制到剪贴板","es":"Copia el XML al portapapeles","fr":"Copie le XML dans le presse-papiers","ru":"Скопировать XML в буфер обмена","de":"Kopiert das XML in die Zwischenablage"},
    "Save as a cheat sheet file (the Cheat Sheet window reads it from your cheat sheet folder)":{"ko":"치트시트 파일로 저장합니다 (치트시트 폴더에 저장하면 Cheat Sheet 창에서 읽습니다)","ja":"チートシートファイルとして保存します（チートシートフォルダーに保存すると Cheat Sheet 画面で読み込まれます）","zh":"保存为速查表文件（保存到速查表文件夹后，Cheat Sheet 窗口会读取它）","es":"Guarda como hoja de trucos (la ventana Cheat Sheet la lee de su carpeta de hojas)","fr":"Enregistre comme fiche de codage (la fenêtre Cheat Sheet la lit dans votre dossier de fiches)","ru":"Сохранить как шпаргалку (окно Cheat Sheet читает её из вашей папки шпаргалок)","de":"Als Codierhilfe speichern (das Cheat-Sheet-Fenster liest sie aus Ihrem Ordner)"},
    "OUTPUT":{"ko":"출력","ja":"出力","zh":"输出","es":"SALIDA","fr":"SORTIE","ru":"ВЫВОД","de":"AUSGABE"},
    "NCD files (*.ncd)":{"ko":"NCD 파일 (*.ncd)","ja":"NCD ファイル (*.ncd)","zh":"NCD 文件 (*.ncd)","es":"Archivos NCD (*.ncd)","fr":"Fichiers NCD (*.ncd)","ru":"Файлы NCD (*.ncd)","de":"NCD-Dateien (*.ncd)"},
    "Cheat sheet (*.xml)":{"ko":"치트시트 (*.xml)","ja":"チートシート (*.xml)","zh":"速查表 (*.xml)","es":"Hoja de trucos (*.xml)","fr":"Fiche de codage (*.xml)","ru":"Шпаргалка (*.xml)","de":"Codierhilfe (*.xml)"},
    "Pick an NCD file first.":{"ko":"먼저 NCD 파일을 고르세요.","ja":"先に NCD ファイルを選んでください。","zh":"请先选择 NCD 文件。","es":"Elija primero un archivo NCD.","fr":"Choisissez d’abord un fichier NCD.","ru":"Сначала выберите файл NCD.","de":"Wählen Sie zuerst eine NCD-Datei."},
    "Loading ...":{"ko":"불러오는 중...","ja":"読み込み中...","zh":"加载中...","es":"Cargando...","fr":"Chargement...","ru":"Загрузка...","de":"Wird geladen..."},
    "Error: {0}":{"ko":"오류: {0}","ja":"エラー: {0}","zh":"错误：{0}","es":"Error: {0}","fr":"Erreur : {0}","ru":"Ошибка: {0}","de":"Fehler: {0}"},
    "{0} functions":{"ko":"기능 {0}개","ja":"機能 {0} 件","zh":"{0} 个功能","es":"{0} funciones","fr":"{0} fonctions","ru":"функций: {0}","de":"{0} Funktionen"},
    "Open a group, select functions and press Add (or double-click a value), then pick their values on the right.":{"ko":"그룹을 펼쳐 기능을 고르고 추가를 누르세요(값을 더블클릭해도 됩니다). 그다음 오른쪽에서 값을 고르세요.","ja":"グループを開いて機能を選び「追加」を押してください（値のダブルクリックでも可）。その後、右側で値を選びます。","zh":"展开组，选择功能后点击“添加”（或双击某个值），再在右侧选择值。","es":"Abra un grupo, elija funciones y pulse Añadir (o doble clic en un valor); luego elija sus valores a la derecha.","fr":"Ouvrez un groupe, choisissez des fonctions et cliquez sur Ajouter (ou double-cliquez sur une valeur), puis choisissez leurs valeurs à droite.","ru":"Откройте группу, выберите функции и нажмите «Добавить» (или дважды щёлкните значение), затем выберите значения справа.","de":"Gruppe öffnen, Funktionen wählen und Hinzufügen drücken (oder Doppelklick auf einen Wert), dann rechts die Werte wählen."},
    "No definition for {0}: check psdzdata (E-Sys) and try again.":{"ko":"{0}의 정의를 찾지 못했습니다. psdzdata(E-Sys)를 확인하고 다시 시도하세요.","ja":"{0} の定義がありません。psdzdata（E-Sys）を確認して再試行してください。","zh":"找不到 {0} 的定义：请检查 psdzdata（E-Sys）后重试。","es":"No hay definición para {0}: revise psdzdata (E-Sys) e inténtelo de nuevo.","fr":"Aucune définition pour {0} : vérifiez psdzdata (E-Sys) et réessayez.","ru":"Нет определения для {0}: проверьте psdzdata (E-Sys) и повторите.","de":"Keine Definition für {0}: psdzdata (E-Sys) prüfen und erneut versuchen."},
    "{0} function(s) match \"{1}\".":{"ko":"\"{1}\"에 맞는 기능 {0}개","ja":"「{1}」に一致する機能 {0} 件","zh":"{0} 个功能匹配“{1}”。","es":"{0} función(es) coinciden con \"{1}\".","fr":"{0} fonction(s) correspondent à « {1} ».","ru":"Найдено функций по «{1}»: {0}.","de":"{0} Funktion(en) passen zu „{1}“."},
    "Nothing to copy: add functions first.":{"ko":"복사할 내용이 없습니다. 먼저 기능을 추가하세요.","ja":"コピーする内容がありません。先に機能を追加してください。","zh":"没有可复制的内容：请先添加功能。","es":"Nada que copiar: añada funciones primero.","fr":"Rien à copier : ajoutez d’abord des fonctions.","ru":"Нечего копировать: сначала добавьте функции.","de":"Nichts zu kopieren: zuerst Funktionen hinzufügen."},
    "Copied the XML to the clipboard.":{"ko":"XML을 클립보드에 복사했습니다.","ja":"XML をクリップボードにコピーしました。","zh":"已将 XML 复制到剪贴板。","es":"XML copiado al portapapeles.","fr":"XML copié dans le presse-papiers.","ru":"XML скопирован в буфер обмена.","de":"XML in die Zwischenablage kopiert."},
    "Nothing to save: add functions first.":{"ko":"저장할 내용이 없습니다. 먼저 기능을 추가하세요.","ja":"保存する内容がありません。先に機能を追加してください。","zh":"没有可保存的内容：请先添加功能。","es":"Nada que guardar: añada funciones primero.","fr":"Rien à enregistrer : ajoutez d’abord des fonctions.","ru":"Нечего сохранять: сначала добавьте функции.","de":"Nichts zu speichern: zuerst Funktionen hinzufügen."},
    "Saved {0}":{"ko":"저장했습니다: {0}","ja":"保存しました: {0}","zh":"已保存：{0}","es":"Guardado: {0}","fr":"Enregistré : {0}","ru":"Сохранено: {0}","de":"Gespeichert: {0}"},
    "Could not save: {0}":{"ko":"저장하지 못했습니다: {0}","ja":"保存できませんでした: {0}","zh":"无法保存：{0}","es":"No se pudo guardar: {0}","fr":"Enregistrement impossible : {0}","ru":"Не удалось сохранить: {0}","de":"Speichern fehlgeschlagen: {0}"}};
  function tr(key) {
    var row = TEXT[key], t = row && row[LANG] ? row[LANG] : String(key);
    for (var i = 1; i < arguments.length; i++) t = t.split("{" + (i - 1) + "}").join(String(arguments[i]));
    return t;
  }
  function launcherLanguage() {
    if (!api.configFile) return null;
    try {
      var f = new File(api.configFile);
      if (!f.isFile()) return null;
      var cfg = JSON.parse(String(new java.lang.String(java.nio.file.Files.readAllBytes(f.toPath()), "UTF-8")));
      return cfg && cfg.ui_language ? String(cfg.ui_language).toLowerCase() : null;
    } catch (e) { return null; }
  }
  // What was loaded and chosen: kept when the window is made again in another language
  var S = { ncd: null, def: null, file: null, all: [], picks: [], fileText: "", search: "",
            desc: "Enter cheat description here.", author: "ESYS_OpenLauncher_Free", series: "" };
  var host = null;

  function xmlAttr(s) {
    return String(s === null || s === undefined ? "" : s).replace(/&/g, "&amp;").replace(/"/g, "&quot;")
      .replace(/</g, "&lt;").replace(/>/g, "&gt;");
  }
  function xmlText(s) { return String(s || "").replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;"); }
  function hexOf(s) { return String(s || "").replace(/^0x/i, "").replace(/[\s,;]+/g, "").toUpperCase(); }

  // All functions of the NCD's CAFD, in address order: {addr, gname, fname, start, end, mask, values, current, comment}
  function functionsOf(ncd, def) {
    var out = [];
    if (!def) return out;
    var addrs = Object.keys(def.groups).sort(function (a, b) { return parseInt(a, 16) - parseInt(b, 16); });
    for (var i = 0; i < addrs.length; i++) {
      var g = def.groups[addrs[i]];
      for (var j = 0; j < g.functions.length; j++) {
        var fn = g.functions[j];
        out.push({ addr: addrs[i], gname: g.name, fname: fn.name, start: fn.start, end: fn.end, mask: fn.mask,
                   values: fn.values, comment: fn.comment,
                   current: api.extract(ncd.groups[addrs[i]], fn.start, fn.end, fn.mask) });
      }
    }
    return out;
  }

  // The XML for the chosen functions; groups follow the order their first function was added in.
  function buildXml(info, picks) {
    var L = ['<cafd id="' + xmlAttr(info.cid) + '" name="' + xmlAttr(info.ecu) + '" author="' + xmlAttr(info.author) +
             '" series="' + xmlAttr(info.series) + '">',
             '  <code description="' + xmlAttr(info.description) + '">'];
    var order = [], byAddr = {};
    for (var i = 0; i < picks.length; i++) {
      var a = picks[i].fn.addr;
      if (!byAddr[a]) { byAddr[a] = []; order.push(a); }
      byAddr[a].push(picks[i]);
    }
    for (var o = 0; o < order.length; o++) {
      L.push('    <group id="' + xmlAttr(order[o]) + '">');
      var list = byAddr[order[o]];
      for (var k = 0; k < list.length; k++) {
        var f = list[k].fn;
        L.push('      <function start="' + f.start + '" end="' + f.end + '" mask="' + xmlAttr(f.mask) + '">' +
               xmlText(hexOf(list[k].value)) + '</function>');
      }
      L.push("    </group>");
    }
    L.push("  </code>", "</cafd>");
    return L.join("\n");
  }

  // A cheat sheet file as the Cheat Sheet window reads it: <FDL> around the <cafd> block, CRLF line ends.
  function sheetFile(xml) {
    var body = String(xml).split("\n").map(function (l) { return "  " + l; }).join("\r\n");
    return '<?xml version="1.0" encoding="UTF-8"?>\r\n<FDL>\r\n' + body + "\r\n</FDL>\r\n";
  }

  function buildInner() {
    var MONO = new Awt.Font(Awt.Font.MONOSPACED, Awt.Font.PLAIN, 13);
    var root = new Sw.JPanel(new Awt.BorderLayout(0, 6));
    root.setBorder(Sw.BorderFactory.createEmptyBorder(4, 4, 4, 4));
    var state = S;

    // --- top: NCD file
    var GBC = Awt.GridBagConstraints;
    function gbc(x, y, wx, fill) {
      var c = new GBC();
      c.gridx = x; c.gridy = y; c.weightx = wx; c.fill = fill || GBC.NONE;
      c.insets = new Awt.Insets(2, 4, 2, 4); c.anchor = GBC.WEST;
      return c;
    }
    var top = new Sw.JPanel(new Awt.GridBagLayout());
    top.setBorder(Sw.BorderFactory.createTitledBorder(tr("FDL Cheat Address (ESYS_OpenLauncher_Free)")));
    var fileField = new Sw.JTextField();
    var bPick = new Sw.JButton("..."), bLoad = new Sw.JButton(tr("Load"));
    bPick.setToolTipText(tr("Pick an NCD file"));
    top.add(new Sw.JLabel(tr("NCD file:")), gbc(0, 0, 0));
    top.add(fileField, gbc(1, 0, 1, GBC.HORIZONTAL));
    top.add(bPick, gbc(2, 0, 0));
    top.add(bLoad, gbc(3, 0, 0, GBC.HORIZONTAL));
    var info = new Sw.JLabel(tr("Pick the NCD of the ECU (CAFD_xxxxxxxx_xxx_xxx_xxx.ncd), then Load."));
    var ic = gbc(0, 1, 1, GBC.HORIZONTAL); ic.gridwidth = 4;
    top.add(info, ic);
    root.add(top, Awt.BorderLayout.NORTH);

    // --- left: the CAFD as a tree, like E-Sys's FDL Editor: CAF > Daten > "3000 EcuHwConfiguration, 16" > function > value
    var TN = Sw.tree.DefaultMutableTreeNode;
    var nodeData = new java.util.IdentityHashMap();   // tree node -> {fn, value} (value nodes) or {fn} (function nodes)
    var tRoot = new TN("CAF");
    var tModel = new Sw.tree.DefaultTreeModel(tRoot);
    var tree = new Sw.JTree(tModel);
    tree.setRootVisible(true);
    tree.setShowsRootHandles(true);
    tree.getSelectionModel().setSelectionMode(Sw.tree.TreeSelectionModel.DISCONTIGUOUS_TREE_SELECTION);
    var search = new Sw.JTextField(), bSearch = new Sw.JButton(tr("Search"));
    var sRow = new Sw.JPanel(new Awt.BorderLayout(6, 0));
    sRow.setBorder(Sw.BorderFactory.createEmptyBorder(2, 4, 4, 4));
    sRow.add(new Sw.JLabel(tr("Search for:")), Awt.BorderLayout.WEST);
    sRow.add(search, Awt.BorderLayout.CENTER);
    sRow.add(bSearch, Awt.BorderLayout.EAST);
    var bAdd = new Sw.JButton(tr("Add  >"));
    bAdd.setToolTipText(tr("Add the selected functions (or double-click a function, or one of its values)"));
    var left = new Sw.JPanel(new Awt.BorderLayout(0, 4));
    var lTitle = new Sw.JLabel(tr("Functions of the CAFD"));
    lTitle.setBorder(Sw.BorderFactory.createEmptyBorder(2, 4, 2, 4));
    var lHead = new Sw.JPanel(new Awt.BorderLayout());
    lHead.add(sRow, Awt.BorderLayout.NORTH);
    lHead.add(lTitle, Awt.BorderLayout.SOUTH);
    left.add(lHead, Awt.BorderLayout.NORTH);
    left.add(new Sw.JScrollPane(tree), Awt.BorderLayout.CENTER);
    var lb = new Sw.JPanel(new Awt.FlowLayout(Awt.FlowLayout.RIGHT, 4, 0));
    lb.add(bAdd);
    left.add(lb, Awt.BorderLayout.SOUTH);

    // --- right top: the chosen functions and their values
    var RCOLS = [tr("Group"), tr("Function"), tr("Value")];
    var rModel = new Sw.table.AbstractTableModel({
      getRowCount: function () { return state.picks.length; },
      getColumnCount: function () { return RCOLS.length; },
      getColumnName: function (c) { return RCOLS[c]; },
      isCellEditable: function (r, c) { return c === 2; },
      getValueAt: function (r, c) {
        var p = state.picks[r];
        if (c === 0) return p.fn.addr;
        if (c === 1) return p.fn.fname;
        return valueLabel(p.fn, p.value);
      },
      setValueAt: function (v, r, c) {
        if (c !== 2 || !state.picks[r]) return;
        var t = String(v || "").trim(), m = /^([0-9A-Fa-f]+)\b/.exec(t);
        if (m) state.picks[r].value = m[1].toUpperCase();
        rModel.fireTableRowsUpdated(r, r);
        refreshOutput();
      }
    });
    function valueLabel(fn, hx) { return hx + (fn.values[hx] ? "  " + fn.values[hx] : ""); }
    var rTable = new Sw.JTable(rModel);
    rTable.setFillsViewportHeight(true);
    rTable.setRowHeight(Math.max(rTable.getRowHeight(), 22));
    var rw = [60, 220, 220];
    for (var j = 0; j < rw.length; j++) rTable.getColumnModel().getColumn(j).setPreferredWidth(rw[j]);
    // value column: a drop-down with the function's values; a hex value can also be typed
    var combo = new Sw.JComboBox();
    combo.setEditable(true);
    rTable.getColumnModel().getColumn(2).setCellEditor(new Sw.DefaultCellEditor(combo));
    rTable.getSelectionModel().addListSelectionListener(function () {
      var r = rTable.getSelectedRow();
      if (r < 0 || !state.picks[r]) return;
      var fn = state.picks[r].fn;
      combo.removeAllItems();
      var codes = Object.keys(fn.values).sort();
      for (var k = 0; k < codes.length; k++) combo.addItem(valueLabel(fn, codes[k]));
    });
    var bRemove = new Sw.JButton(tr("Remove")), bClearPicks = new Sw.JButton(tr("Clear"));
    bRemove.setToolTipText(tr("Remove the selected functions"));
    bClearPicks.setToolTipText(tr("Remove every chosen function"));
    var picked = new Sw.JPanel(new Awt.BorderLayout(0, 4));
    var pTitle = new Sw.JLabel(tr("Chosen functions (pick each value in the Value column)"));
    pTitle.setBorder(Sw.BorderFactory.createEmptyBorder(2, 4, 2, 4));
    picked.add(pTitle, Awt.BorderLayout.NORTH);
    picked.add(new Sw.JScrollPane(rTable), Awt.BorderLayout.CENTER);
    var pb = new Sw.JPanel(new Awt.FlowLayout(Awt.FlowLayout.RIGHT, 4, 0));
    pb.add(bRemove); pb.add(bClearPicks);
    picked.add(pb, Awt.BorderLayout.SOUTH);

    // --- right bottom: description / author / series and the XML output
    var desc = new Sw.JTextField(S.desc), author = new Sw.JTextField(S.author), series = new Sw.JTextField(S.series);
    var meta = new Sw.JPanel(new Awt.GridBagLayout());
    meta.add(new Sw.JLabel(tr("Description:")), gbc(0, 0, 0));
    meta.add(desc, gbc(1, 0, 1, GBC.HORIZONTAL));
    meta.add(new Sw.JLabel(tr("Author:")), gbc(0, 1, 0));
    meta.add(author, gbc(1, 1, 1, GBC.HORIZONTAL));
    meta.add(new Sw.JLabel(tr("Series:")), gbc(0, 2, 0));
    meta.add(series, gbc(1, 2, 1, GBC.HORIZONTAL));
    var out = new Sw.JTextArea();
    out.setEditable(false);
    out.setFont(MONO);
    out.setTabSize(2);
    var bCopy = new Sw.JButton(tr("Copy")), bSave = new Sw.JButton(tr("Save XML..."));
    bCopy.setToolTipText(tr("Copy the XML to the clipboard"));
    bSave.setToolTipText(tr("Save as a cheat sheet file (the Cheat Sheet window reads it from your cheat sheet folder)"));
    var output = new Sw.JPanel(new Awt.BorderLayout(0, 4));
    var oTitle = new Sw.JLabel(tr("OUTPUT"));
    oTitle.setBorder(Sw.BorderFactory.createEmptyBorder(2, 4, 2, 4));
    var oTop = new Sw.JPanel(new Awt.BorderLayout());
    oTop.add(oTitle, Awt.BorderLayout.NORTH);
    oTop.add(meta, Awt.BorderLayout.CENTER);
    output.add(oTop, Awt.BorderLayout.NORTH);
    output.add(new Sw.JScrollPane(out), Awt.BorderLayout.CENTER);
    var ob = new Sw.JPanel(new Awt.FlowLayout(Awt.FlowLayout.RIGHT, 4, 0));
    ob.add(bCopy); ob.add(bSave);
    output.add(ob, Awt.BorderLayout.SOUTH);

    var right = new Sw.JSplitPane(Sw.JSplitPane.VERTICAL_SPLIT, picked, output);
    right.setResizeWeight(0.45);
    var split = new Sw.JSplitPane(Sw.JSplitPane.HORIZONTAL_SPLIT, left, right);
    split.setResizeWeight(0.55);
    root.add(split, Awt.BorderLayout.CENTER);

    // --- behaviour
    function hex2(n) { var t = (n & 0xFF).toString(16).toUpperCase(); return t.length < 2 ? "0" + t : t; }
    function fnText(f) {
      return f.fname + "   [" + f.start + (f.end > f.start ? "-" + f.end : "") + " / " + f.mask + "]" +
        (f.current === null ? "" : " = " + f.current + (f.values[f.current] ? " " + f.values[f.current] : ""));
    }
    // (Re)build the tree; with a search text only the groups / functions that match it, opened
    function applyFilter() {
      var q = String(search.getText() || "").trim().toLowerCase();
      nodeData.clear();
      tRoot.removeAllChildren();
      if (!state.ncd) { tRoot.setUserObject("CAF"); tModel.reload(); return; }
      tRoot.setUserObject("CAF [CAFD_" + state.ncd.cid + "]");
      var daten = new TN("Daten [Layout: BYTE]");
      tRoot.add(daten);
      var groups = [], byAddr = {};
      for (var k = 0; k < state.all.length; k++) {
        var f = state.all[k];
        if (!byAddr[f.addr]) { byAddr[f.addr] = []; groups.push(f.addr); }
        byAddr[f.addr].push(f);
      }
      var opened = [], shown = 0;
      for (var g = 0; g < groups.length; g++) {
        var list = byAddr[groups[g]], buf = state.ncd.groups[groups[g]];
        var gText = groups[g] + " " + (list[0].gname || "") + (buf ? ", " + hex2(buf.length) : "");
        var gHit = !q || gText.toLowerCase().indexOf(q) >= 0;
        var gNode = new TN(gText);
        for (var n = 0; n < list.length; n++) {
          var fn = list[n];
          if (!gHit && (fn.fname + " " + (fn.comment || "")).toLowerCase().indexOf(q) < 0) continue;
          var fNode = new TN(fnText(fn));
          nodeData.put(fNode, { fn: fn });
          var codes = Object.keys(fn.values).sort();
          for (var c = 0; c < codes.length; c++) {
            var vNode = new TN((codes[c] === fn.current ? "* " : "") + codes[c] + "  " + fn.values[codes[c]]);
            nodeData.put(vNode, { fn: fn, value: codes[c] });
            fNode.add(vNode);
          }
          gNode.add(fNode);
          shown++;
        }
        if (gNode.getChildCount()) { daten.add(gNode); if (q) opened.push(gNode); }
      }
      tModel.reload();
      tree.expandPath(new Sw.tree.TreePath(daten.getPath()));
      for (var o = 0; o < opened.length && o < 60; o++) tree.expandPath(new Sw.tree.TreePath(opened[o].getPath()));
      if (q) info.setText(tr("{0} function(s) match \"{1}\".", shown, search.getText()));
    }
    function showLoaded() {
      var ncd = state.ncd, def = state.def;
      var title = (def && def.ecu ? def.ecu + " - " : "") + "CAFD_" + ncd.cid + "_" + ncd.ver;
      lTitle.setText("<html><b>" + title + "</b>  " + tr("{0} functions", state.all.length) + "</html>");
      info.setText(def ? tr("Open a group, select functions and press Add (or double-click a value), then pick their values on the right.")
                       : tr("No definition for {0}: check psdzdata (E-Sys) and try again.", "CAFD_" + ncd.cid + "_" + ncd.ver));
      return title;
    }
    function refreshOutput() {
      if (!state.ncd || !state.picks.length) { out.setText(""); return; }
      out.setText(buildXml({ cid: state.ncd.cid, ecu: state.def ? state.def.ecu : "", author: author.getText(),
                             series: series.getText(), description: desc.getText() }, state.picks));
      out.setCaretPosition(0);
    }
    // items: [{fn, value?}] from function / value nodes; a value node sets that value (also on a function already added)
    function addItems(items) {
      for (var k = 0; k < items.length; k++) {
        var f = items[k].fn, val = items[k].value;
        if (!f) continue;
        var have = null;
        for (var p = 0; p < state.picks.length; p++) if (state.picks[p].fn === f) have = state.picks[p];
        if (have) { if (val !== undefined) have.value = val; continue; }
        var first = Object.keys(f.values).sort()[0] || "00";
        state.picks.push({ fn: f, value: val !== undefined ? val : (f.current !== null ? f.current : first) });
      }
      rModel.fireTableDataChanged();
      refreshOutput();
    }
    function chooser() {
      var cur = String(fileField.getText() || "").trim();
      var dir = cur ? new File(cur).getParentFile() : (api.cafDir ? new File(api.cafDir) : null);
      var fc = new Sw.JFileChooser(dir && dir.exists() ? dir : null);
      fc.setFileFilter(new Sw.filechooser.FileNameExtensionFilter(tr("NCD files (*.ncd)"), "ncd"));
      if (fc.showOpenDialog(root) === Sw.JFileChooser.APPROVE_OPTION) {
        fileField.setText(fc.getSelectedFile().getPath());
        load();
      }
    }
    function load() {
      var f = new File(String(fileField.getText() || "").trim());
      if (!f.isFile()) { info.setText(tr("Pick an NCD file first.")); return; }
      bLoad.setEnabled(false);
      info.setText(tr("Loading ..."));
      new java.lang.Thread(function () {
        var ncd = null, def = null, err = null;
        try {
          ncd = api.parseNcd(f);
          def = api.definition(ncd.cid, ncd.ver, function (msg) {
            Sw.SwingUtilities.invokeLater(function () { info.setText(msg); });
          });
        } catch (e) { err = e; }
        Sw.SwingUtilities.invokeLater(function () {
          bLoad.setEnabled(true);
          if (err) { info.setText(tr("Error: {0}", err)); log("FDL Cheat Address error: " + err); return; }
          state.ncd = ncd; state.def = def; state.file = f; state.picks = [];
          state.all = functionsOf(ncd, def);
          applyFilter();
          rModel.fireTableDataChanged();
          refreshOutput();
          var title = showLoaded();
          log("FDL Cheat Address: " + f.getName() + " (" + title + ", " + state.all.length + " functions)");
        });
      }).start();
    }

    bPick.addActionListener(function () { chooser(); });
    bLoad.addActionListener(function () { load(); });
    fileField.addActionListener(function () { load(); });
    bSearch.addActionListener(function () { applyFilter(); });
    search.addActionListener(function () { applyFilter(); });
    function selectedItems() {
      var paths = tree.getSelectionPaths(), items = [];
      for (var k = 0; paths && k < paths.length; k++) {
        var node = paths[k].getLastPathComponent(), d = nodeData.get(node);
        if (d) { items.push(d); continue; }
        // a group node: all its functions
        for (var c = 0; c < node.getChildCount(); c++) { var dd = nodeData.get(node.getChildAt(c)); if (dd) items.push(dd); }
      }
      return items;
    }
    bAdd.addActionListener(function () { addItems(selectedItems()); });
    tree.addMouseListener(new Awt.event.MouseAdapter({
      mouseClicked: function (e) {
        if (e.getClickCount() !== 2) return;
        var path = tree.getPathForLocation(e.getX(), e.getY());
        var d = path ? nodeData.get(path.getLastPathComponent()) : null;
        if (d && d.value !== undefined) addItems([d]);   // a value: add / set it (a function's double-click opens it)
      }
    }));
    bRemove.addActionListener(function () {
      if (rTable.isEditing()) rTable.getCellEditor().stopCellEditing();
      var rows = rTable.getSelectedRows();
      for (var k = rows.length - 1; k >= 0; k--) state.picks.splice(rows[k], 1);
      rModel.fireTableDataChanged();
      refreshOutput();
    });
    bClearPicks.addActionListener(function () {
      if (rTable.isEditing()) rTable.getCellEditor().stopCellEditing();
      state.picks = [];
      rModel.fireTableDataChanged();
      refreshOutput();
    });
    function metaChanged() {
      S.desc = String(desc.getText()); S.author = String(author.getText()); S.series = String(series.getText());
      refreshOutput();
    }
    var metaListener = new Sw.event.DocumentListener({
      insertUpdate: function () { metaChanged(); }, removeUpdate: function () { metaChanged(); },
      changedUpdate: function () { metaChanged(); }
    });
    desc.getDocument().addDocumentListener(metaListener);
    author.getDocument().addDocumentListener(metaListener);
    series.getDocument().addDocumentListener(metaListener);
    bCopy.addActionListener(function () {
      if (!out.getText()) { info.setText(tr("Nothing to copy: add functions first.")); return; }
      Awt.Toolkit.getDefaultToolkit().getSystemClipboard().setContents(
        new Awt.datatransfer.StringSelection(out.getText()), null);
      info.setText(tr("Copied the XML to the clipboard."));
    });
    bSave.addActionListener(function () {
      if (!out.getText() || !state.ncd) { info.setText(tr("Nothing to save: add functions first.")); return; }
      var dir = api.cheatDir ? new File(api.cheatDir) : (state.file ? state.file.getParentFile() : null);
      var name = "CAFD_" + state.ncd.cid + "_" + (String(desc.getText() || "cheat").replace(/[^A-Za-z0-9_-]+/g, "_")
                                                   .replace(/^_+|_+$/g, "").substring(0, 40) || "cheat") + ".xml";
      var fc = new Sw.JFileChooser(dir && dir.exists() ? dir : null);
      fc.setSelectedFile(new File(dir && dir.exists() ? dir : new File("."), name));
      fc.setFileFilter(new Sw.filechooser.FileNameExtensionFilter(tr("Cheat sheet (*.xml)"), "xml"));
      if (fc.showSaveDialog(root) !== Sw.JFileChooser.APPROVE_OPTION) return;
      var f = fc.getSelectedFile();
      if (!/\.xml$/i.test(String(f.getName()))) f = new File(f.getPath() + ".xml");
      try {
        var w = new java.io.OutputStreamWriter(new java.io.FileOutputStream(f), "UTF-8");
        try { w.write(sheetFile(String(out.getText()))); }
        finally { w.close(); }
        info.setText(tr("Saved {0}", f));
        log("FDL Cheat Address: saved " + f);
      } catch (e) { info.setText(tr("Could not save: {0}", e)); }
    });
    function keepText() { S.fileText = String(fileField.getText()); S.search = String(search.getText()); }
    var keep = new Sw.event.DocumentListener({
      insertUpdate: function () { keepText(); }, removeUpdate: function () { keepText(); }, changedUpdate: function () { keepText(); }
    });
    // made again (another language): show what was loaded and chosen (before the listeners, which would overwrite S)
    fileField.setText(S.fileText);
    search.setText(S.search);
    fileField.getDocument().addDocumentListener(keep);
    search.getDocument().addDocumentListener(keep);
    if (S.ncd) { applyFilter(); showLoaded(); rModel.fireTableDataChanged(); refreshOutput(); }
    return root;
  }

  // The view E-Sys shows: a holder, so a language change in the launcher can swap what is inside it.
  function build() {
    host = new Sw.JPanel(new Awt.BorderLayout());
    host.add(buildInner(), Awt.BorderLayout.CENTER);
    return host;
  }
  // Called from tools.js's tick: follow the launcher's language
  function tick() {
    var lang = launcherLanguage();
    if (!lang || lang === LANG || !TEXT["Load"][lang] && lang !== "en") return;
    LANG = lang;
    log("FDL Cheat Address: language changed to " + lang);
    if (!host) return;
    Sw.SwingUtilities.invokeLater(function () {
      try {
        host.removeAll();
        host.add(buildInner(), Awt.BorderLayout.CENTER);
        host.revalidate();
        host.repaint();
      } catch (e) { log("FDL Cheat Address: could not change the language: " + e); }
    });
  }

  return { build: build, tick: tick, tr: tr, buildXml: buildXml, functionsOf: functionsOf, sheetFile: sheetFile };
})
