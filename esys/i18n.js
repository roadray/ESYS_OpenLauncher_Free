// Text of the ESYS_OpenLauncher_Free tools in E-Sys (Compare NCD, FA Helper and its Options window, DTC, the tool names
// and the FA tree's right-click item) in the launcher's UI language (Settings > Language). English is the key; a text
// missing from the table shows in English. Follows a change in the launcher's Settings without restarting E-Sys: what
// was put up with text() / live() is put up again in the new language, so files, FAs and faults shown stay.
// Cheat Sheet and FDL Cheat Address have tables of their own (cheatsheet.js, cheataddr.js). Loaded by tools.js.
(function (api) {
  var System = java.lang.System, File = java.io.File, Sw = javax.swing;
  var log = api.log || function () {};
  var LANGS = ["ko", "ja", "zh", "es", "fr", "ru", "de"];     // columns of TEXT; "en" is the key itself
  var LANG = String(api.uiLanguage || "ko").toLowerCase();

  var TEXT = {
    // ---------------------------------------------------------------- tool names (E-Sys's left bar)
    "Compare NCD": ["NCD 비교", "NCD 比較", "NCD 比较", "Comparar NCD", "Comparer NCD", "Сравнить NCD", "NCD vergleichen"],
    "Cheat Sheet": ["치트 시트", "チートシート", "速查表", "Hoja de trucos", "Fiche de codage", "Шпаргалка", "Codierhilfe"],
    "FDL Cheat Address": ["FDL 치트 주소", "FDL チートアドレス", "FDL 编码地址", "Direcciones FDL", "Adresses FDL", "Адреса FDL", "FDL-Codieradressen"],
    "FA Helper": ["FA 도우미", "FA ヘルパー", "FA 助手", "Asistente FA", "Assistant FA", "Помощник FA", "FA-Helfer"],
    "DTC": ["고장 코드", "故障コード", "故障码", "Averías (DTC)", "Défauts (DTC)", "Ошибки (DTC)", "Fehlerspeicher"],
    "Compare two NCD files side by side (ESYS_OpenLauncher_Free)":
      ["NCD 파일 두 개를 나란히 비교합니다 (ESYS_OpenLauncher_Free)", "2 つの NCD ファイルを並べて比較します (ESYS_OpenLauncher_Free)",
       "并排比较两个 NCD 文件 (ESYS_OpenLauncher_Free)", "Compara dos archivos NCD lado a lado (ESYS_OpenLauncher_Free)",
       "Compare deux fichiers NCD côte à côte (ESYS_OpenLauncher_Free)", "Сравнить два файла NCD рядом (ESYS_OpenLauncher_Free)",
       "Zwei NCD-Dateien nebeneinander vergleichen (ESYS_OpenLauncher_Free)"],
    "FDL Editor with community cheat sheets, checked against the open CAFD":
      ["커뮤니티 치트 시트가 들어간 FDL 편집기 (열린 CAFD와 대조)", "コミュニティのチートシート付き FDL エディター（開いている CAFD と照合）",
       "带社区速查表的 FDL 编辑器（与打开的 CAFD 核对）", "Editor FDL con hojas de la comunidad, comprobadas con el CAFD abierto",
       "Éditeur FDL avec les fiches de la communauté, vérifiées sur le CAFD ouvert", "Редактор FDL со шпаргалками сообщества, сверенными с открытым CAFD",
       "FDL-Editor mit Codierhilfen der Community, geprüft gegen das offene CAFD"],
    "Pick functions of an NCD's CAFD and their values: get the cheat sheet XML (start / end / mask per function)":
      ["NCD의 CAFD에서 기능과 값을 골라 치트 시트 XML(기능별 시작 / 끝 / 마스크)을 만듭니다",
       "NCD の CAFD から機能と値を選び、チートシート XML（機能ごとの開始 / 終了 / マスク）を作ります",
       "从 NCD 的 CAFD 中选择功能和值，生成速查表 XML（每个功能的起始 / 结束 / 掩码）",
       "Elija funciones del CAFD de un NCD y sus valores: obtenga el XML de la hoja (inicio / fin / máscara por función)",
       "Choisissez des fonctions du CAFD d’un NCD et leurs valeurs : obtenez le XML de la fiche (début / fin / masque par fonction)",
       "Выберите функции CAFD из NCD и их значения: получите XML шпаргалки (начало / конец / маска для каждой функции)",
       "Funktionen des CAFD einer NCD und ihre Werte wählen: Codierhilfe-XML (Start / Ende / Maske je Funktion)"],
    "Vehicle order (FA / VO) editor: options checked against the type key, conflicts and the CAFDs your psdzdata has":
      ["차량 오더(FA / VO) 편집기: 형식키 기준 옵션, 충돌, psdzdata에 있는 CAFD를 확인합니다",
       "車両オーダー（FA / VO）エディター：型式キーに対するオプション、競合、psdzdata にある CAFD を確認します",
       "车辆订单（FA / VO）编辑器：按型号代码检查选装、冲突以及 psdzdata 中的 CAFD",
       "Editor de orden de vehículo (FA / VO): opciones según la clave de tipo, conflictos y los CAFD de su psdzdata",
       "Éditeur d’ordre véhicule (FA / VO) : options selon la clé de type, conflits et CAFD présents dans votre psdzdata",
       "Редактор заказа автомобиля (FA / VO): опции по ключу типа, конфликты и CAFD в вашей psdzdata",
       "Fahrzeugauftrag-Editor (FA / VO): Optionen gegen den Typschlüssel, Konflikte und die CAFDs Ihrer psdzdata"],
    "Read and clear fault codes": ["고장 코드를 읽고 지웁니다", "故障コードを読み取り・消去します", "读取并清除故障码", "Leer y borrar códigos de avería",
       "Lire et effacer les codes défaut", "Чтение и удаление кодов неисправностей", "Fehlercodes lesen und löschen"],

    // ---------------------------------------------------------------- shared
    "Clear": ["모두 지우기", "クリア", "清除", "Vaciar", "Effacer", "Очистить", "Leeren"],
    "Close": ["닫기", "閉じる", "关闭", "Cerrar", "Fermer", "Закрыть", "Schließen"],
    "Error: {0}": ["오류: {0}", "エラー: {0}", "错误：{0}", "Error: {0}", "Erreur : {0}", "Ошибка: {0}", "Fehler: {0}"],
    "Could not save: {0}": ["저장하지 못했습니다: {0}", "保存できませんでした: {0}", "无法保存：{0}", "No se pudo guardar: {0}",
       "Enregistrement impossible : {0}", "Не удалось сохранить: {0}", "Speichern fehlgeschlagen: {0}"],
    "Search": ["검색", "検索", "搜索", "Buscar", "Rechercher", "Поиск", "Suchen"],
    "Search:": ["검색:", "検索:", "搜索：", "Buscar:", "Rechercher :", "Поиск:", "Suchen:"],
    "none": ["없음", "なし", "无", "ninguno", "aucun", "нет", "keine"],

    // ---------------------------------------------------------------- Compare NCD
    "Compare Net Coding Data (ESYS_OpenLauncher_Free)": ["NCD(넷 코딩 데이터) 비교 (ESYS_OpenLauncher_Free)",
       "NCD（ネットコーディングデータ）の比較 (ESYS_OpenLauncher_Free)", "比较 NCD（网络编码数据）(ESYS_OpenLauncher_Free)",
       "Comparar datos de codificación NCD (ESYS_OpenLauncher_Free)", "Comparer les données de codage NCD (ESYS_OpenLauncher_Free)",
       "Сравнение данных кодирования NCD (ESYS_OpenLauncher_Free)", "Netz-Codierdaten (NCD) vergleichen (ESYS_OpenLauncher_Free)"],
    "NCD File 1:": ["NCD 파일 1:", "NCD ファイル 1:", "NCD 文件 1：", "Archivo NCD 1:", "Fichier NCD 1 :", "Файл NCD 1:", "NCD-Datei 1:"],
    "NCD File 2:": ["NCD 파일 2:", "NCD ファイル 2:", "NCD 文件 2：", "Archivo NCD 2:", "Fichier NCD 2 :", "Файл NCD 2:", "NCD-Datei 2:"],
    "Pick NCD 1": ["NCD 1 선택", "NCD 1 を選択", "选择 NCD 1", "Elegir NCD 1", "Choisir NCD 1", "Выбрать NCD 1", "NCD 1 wählen"],
    "Pick NCD 2": ["NCD 2 선택", "NCD 2 を選択", "选择 NCD 2", "Elegir NCD 2", "Choisir NCD 2", "Выбрать NCD 2", "NCD 2 wählen"],
    "Compare": ["비교", "比較", "比较", "Comparar", "Comparer", "Сравнить", "Vergleichen"],
    "Save diff": ["차이 저장", "差分を保存", "保存差异", "Guardar diferencias", "Enregistrer les écarts", "Сохранить различия", "Unterschiede speichern"],
    "Differences only": ["다른 것만", "差分のみ", "仅显示差异", "Solo diferencias", "Écarts seulement", "Только различия", "Nur Unterschiede"],
    "NCD files (*.ncd)": ["NCD 파일 (*.ncd)", "NCD ファイル (*.ncd)", "NCD 文件 (*.ncd)", "Archivos NCD (*.ncd)", "Fichiers NCD (*.ncd)", "Файлы NCD (*.ncd)", "NCD-Dateien (*.ncd)"],
    "Tab-separated text (*.tsv)": ["탭 구분 텍스트 (*.tsv)", "タブ区切りテキスト (*.tsv)", "制表符分隔文本 (*.tsv)", "Texto separado por tabulaciones (*.tsv)",
       "Texte séparé par tabulations (*.tsv)", "Текст с табуляцией (*.tsv)", "Tabulatorgetrennter Text (*.tsv)"],
    "Group": ["그룹", "グループ", "组", "Grupo", "Groupe", "Группа", "Gruppe"],
    "Function": ["기능", "機能", "功能", "Función", "Fonction", "Функция", "Funktion"],
    "Byte / mask": ["바이트 / 마스크", "バイト / マスク", "字节 / 掩码", "Byte / máscara", "Octet / masque", "Байт / маска", "Byte / Maske"],
    "Hex": ["16진수", "16 進", "十六进制", "Hex", "Hex", "Hex", "Hex"],
    "Value": ["값", "値", "值", "Valor", "Valeur", "Значение", "Wert"],
    "NCD 1": ["NCD 1", "NCD 1", "NCD 1", "NCD 1", "NCD 1", "NCD 1", "NCD 1"],
    "(not in NCD 1's CAFD)": ["(NCD 1의 CAFD에 없음)", "（NCD 1 の CAFD にない）", "（NCD 1 的 CAFD 中没有）", "(no está en el CAFD del NCD 1)",
       "(absent du CAFD du NCD 1)", "(нет в CAFD NCD 1)", "(nicht im CAFD von NCD 1)"],
    "(not in NCD 2's CAFD)": ["(NCD 2의 CAFD에 없음)", "（NCD 2 の CAFD にない）", "（NCD 2 的 CAFD 中没有）", "(no está en el CAFD del NCD 2)",
       "(absent du CAFD du NCD 2)", "(нет в CAFD NCD 2)", "(nicht im CAFD von NCD 2)"],
    "(missing)": ["(없음)", "（なし）", "（缺失）", "(falta)", "(manquant)", "(нет)", "(fehlt)"],
    "(custom value)": ["(사용자 값)", "（カスタム値）", "（自定义值）", "(valor propio)", "(valeur personnalisée)", "(своё значение)", "(eigener Wert)"],
    "byte {0}": ["바이트 {0}", "バイト {0}", "字节 {0}", "byte {0}", "octet {0}", "байт {0}", "Byte {0}"],
    "(no definition: raw bytes)": ["(정의 없음: 바이트 그대로)", "（定義なし：生バイト）", "（无定义：原始字节）", "(sin definición: bytes en bruto)",
       "(pas de définition : octets bruts)", "(нет определения: сырые байты)", "(keine Definition: Rohbytes)"],
    "Pick two NCD files first.": ["먼저 NCD 파일 두 개를 고르세요.", "先に NCD ファイルを 2 つ選んでください。", "请先选择两个 NCD 文件。",
       "Elija primero dos archivos NCD.", "Choisissez d’abord deux fichiers NCD.", "Сначала выберите два файла NCD.", "Wählen Sie zuerst zwei NCD-Dateien."],
    "Comparing ...": ["비교하는 중...", "比較中...", "正在比较...", "Comparando...", "Comparaison...", "Сравнение...", "Wird verglichen..."],
    "Building the definition for {0} ...": ["{0}의 정의를 만드는 중...", "{0} の定義を作成中...", "正在生成 {0} 的定义...", "Creando la definición de {0}...",
       "Création de la définition de {0}...", "Создание определения для {0}...", "Definition für {0} wird erstellt..."],
    "Different CAFDs ({0} vs {1}): only datagroups both share line up.": ["서로 다른 CAFD({0} / {1})입니다: 둘 다 가진 데이터 그룹만 맞춰 보여 줍니다.",
       "異なる CAFD（{0} と {1}）です：両方にあるデータグループだけを並べます。", "CAFD 不同（{0} 与 {1}）：只对齐两者共有的数据组。",
       "CAFD distintos ({0} frente a {1}): solo se alinean los grupos de datos comunes.", "CAFD différents ({0} et {1}) : seuls les groupes de données communs sont alignés.",
       "Разные CAFD ({0} и {1}): сопоставлены только общие группы данных.", "Unterschiedliche CAFDs ({0} und {1}): nur gemeinsame Datengruppen werden gegenübergestellt."],
    "{0} of {1} functions differ.": ["기능 {1}개 중 {0}개가 다릅니다.", "{1} 機能中 {0} 件が異なります。", "{1} 个功能中有 {0} 个不同。",
       "{0} de {1} funciones son distintas.", "{0} fonctions sur {1} diffèrent.", "Различаются {0} из {1} функций.", "{0} von {1} Funktionen unterscheiden sich."],
    "{0} of {1} bytes differ.": ["바이트 {1}개 중 {0}개가 다릅니다.", "{1} バイト中 {0} 件が異なります。", "{1} 个字节中有 {0} 个不同。",
       "{0} de {1} bytes son distintos.", "{0} octets sur {1} diffèrent.", "Различаются {0} из {1} байт.", "{0} von {1} Bytes unterscheiden sich."],
    "Saved {0} difference(s) to {1}": ["차이 {0}개를 저장했습니다: {1}", "差分 {0} 件を保存しました: {1}", "已将 {0} 处差异保存到 {1}",
       "{0} diferencia(s) guardada(s) en {1}", "{0} écart(s) enregistré(s) dans {1}", "Сохранено различий: {0} в {1}", "{0} Unterschied(e) gespeichert in {1}"],

    // ---------------------------------------------------------------- DTC
    "Gateway": ["게이트웨이", "ゲートウェイ", "网关", "Pasarela", "Passerelle", "Шлюз", "Gateway"],
    "From E-Sys": ["E-Sys에서", "E-Sys から", "从 E-Sys 获取", "Desde E-Sys", "Depuis E-Sys", "Из E-Sys", "Aus E-Sys"],
    "Read faults": ["고장 읽기", "故障を読み取る", "读取故障", "Leer averías", "Lire les défauts", "Прочитать ошибки", "Fehler lesen"],
    "Clear all faults...": ["모든 고장 지우기...", "すべての故障を消去...", "清除所有故障...", "Borrar todas las averías...", "Effacer tous les défauts...",
       "Удалить все ошибки...", "Alle Fehler löschen..."],
    "Also clear info memory": ["정보 메모리도 지우기", "情報メモリも消去", "同时清除信息存储器", "Borrar también la memoria de información",
       "Effacer aussi la mémoire d’info", "Также очистить инфо-память", "Auch Infospeicher löschen"],
    "Connect E-Sys to the car, then Read faults.": ["E-Sys를 차에 연결한 뒤 고장 읽기를 누르세요.", "E-Sys を車両に接続してから「故障を読み取る」を押してください。",
       "将 E-Sys 连接到车辆，然后点击“读取故障”。", "Conecte E-Sys al coche y pulse Leer averías.", "Connectez E-Sys à la voiture, puis Lire les défauts.",
       "Подключите E-Sys к автомобилю и нажмите «Прочитать ошибки».", "E-Sys mit dem Fahrzeug verbinden, dann Fehler lesen."],
    "Module": ["모듈", "モジュール", "模块", "Módulo", "Module", "Блок", "Steuergerät"],
    "Address": ["주소", "アドレス", "地址", "Dirección", "Adresse", "Адрес", "Adresse"],
    "Fault code": ["고장 코드", "故障コード", "故障码", "Código de avería", "Code défaut", "Код ошибки", "Fehlercode"],
    "Status": ["상태", "状態", "状态", "Estado", "État", "Статус", "Status"],
    "Description": ["설명", "説明", "描述", "Descripción", "Description", "Описание", "Beschreibung"],
    "Also:": ["다른 뜻:", "その他:", "另见：", "También:", "Aussi :", "Также:", "Auch:"],
    "present": ["현재", "現在", "当前", "presente", "présent", "активна", "aktiv"],
    "stored": ["저장됨", "記録済み", "已存储", "memorizada", "mémorisé", "сохранена", "gespeichert"],
    "pending": ["대기", "保留", "待定", "pendiente", "en attente", "ожидает", "vorläufig"],
    "status {0}": ["상태 {0}", "状態 {0}", "状态 {0}", "estado {0}", "état {0}", "статус {0}", "Status {0}"],
    "no answer": ["응답 없음", "応答なし", "无应答", "sin respuesta", "pas de réponse", "нет ответа", "keine Antwort"],
    "refused ({0})": ["거부됨 ({0})", "拒否 ({0})", "被拒绝 ({0})", "rechazado ({0})", "refusé ({0})", "отклонено ({0})", "abgelehnt ({0})"],
    "unexpected answer {0}": ["예상하지 못한 응답 {0}", "想定外の応答 {0}", "意外应答 {0}", "respuesta inesperada {0}", "réponse inattendue {0}",
       "неожиданный ответ {0}", "unerwartete Antwort {0}"],
    "No faults": ["고장 없음", "故障なし", "无故障", "Sin averías", "Aucun défaut", "Ошибок нет", "Keine Fehler"],
    "Not a gateway address: {0}": ["게이트웨이 주소가 아닙니다: {0}", "ゲートウェイのアドレスではありません: {0}", "不是网关地址：{0}",
       "No es una dirección de pasarela: {0}", "Pas une adresse de passerelle : {0}", "Это не адрес шлюза: {0}", "Keine Gateway-Adresse: {0}"],
    "E-Sys is busy.": ["E-Sys가 다른 작업 중입니다.", "E-Sys は処理中です。", "E-Sys 正忙。", "E-Sys está ocupado.", "E-Sys est occupé.", "E-Sys занят.", "E-Sys ist beschäftigt."],
    "Reading...": ["읽는 중...", "読み取り中...", "正在读取...", "Leyendo...", "Lecture...", "Чтение...", "Wird gelesen..."],
    "Clearing...": ["지우는 중...", "消去中...", "正在清除...", "Borrando...", "Effacement...", "Удаление...", "Wird gelöscht..."],
    "Connect E-Sys to the car first.": ["먼저 E-Sys를 차에 연결하세요.", "先に E-Sys を車両に接続してください。", "请先将 E-Sys 连接到车辆。",
       "Conecte primero E-Sys al coche.", "Connectez d’abord E-Sys à la voiture.", "Сначала подключите E-Sys к автомобилю.", "Zuerst E-Sys mit dem Fahrzeug verbinden."],
    "Finding the car's modules...": ["차의 모듈을 찾는 중...", "車両のモジュールを検索中...", "正在查找车辆模块...", "Buscando los módulos del coche...",
       "Recherche des modules de la voiture...", "Поиск блоков автомобиля...", "Steuergeräte des Fahrzeugs werden gesucht..."],
    "No connection: {0}": ["연결되지 않았습니다: {0}", "接続できません: {0}", "无连接：{0}", "Sin conexión: {0}", "Pas de connexion : {0}", "Нет соединения: {0}", "Keine Verbindung: {0}"],
    "E-Sys's connection couldn't be reopened: use Open Connection.": ["E-Sys 연결을 다시 열지 못했습니다. Open Connection을 사용하세요.",
       "E-Sys の接続を再度開けませんでした。Open Connection を使ってください。", "无法重新打开 E-Sys 的连接：请使用 Open Connection。",
       "No se pudo reabrir la conexión de E-Sys: use Open Connection.", "Impossible de rouvrir la connexion d’E-Sys : utilisez Open Connection.",
       "Не удалось снова открыть соединение E-Sys: используйте Open Connection.", "E-Sys-Verbindung konnte nicht wieder geöffnet werden: Open Connection verwenden."],
    "Reading {0} ({1} of {2})": ["{0} 읽는 중 ({2}개 중 {1})", "{0} を読み取り中 ({1} / {2})", "正在读取 {0}（{1} / {2}）", "Leyendo {0} ({1} de {2})",
       "Lecture de {0} ({1} sur {2})", "Чтение {0} ({1} из {2})", "{0} wird gelesen ({1} von {2})"],
    "{0} fault(s) in {1} modules.": ["모듈 {1}개에서 고장 {0}개.", "{1} モジュールで故障 {0} 件。", "{1} 个模块中有 {0} 个故障。",
       "{0} avería(s) en {1} módulos.", "{0} défaut(s) dans {1} modules.", "Ошибок: {0} в {1} блоках.", "{0} Fehler in {1} Steuergeräten."],
    "Gateway from E-Sys: {0}": ["E-Sys의 게이트웨이: {0}", "E-Sys のゲートウェイ: {0}", "来自 E-Sys 的网关：{0}", "Pasarela de E-Sys: {0}",
       "Passerelle d’E-Sys : {0}", "Шлюз из E-Sys: {0}", "Gateway aus E-Sys: {0}"],
    "E-Sys isn't connected to a car.": ["E-Sys가 차에 연결되어 있지 않습니다.", "E-Sys は車両に接続されていません。", "E-Sys 未连接车辆。",
       "E-Sys no está conectado a un coche.", "E-Sys n’est pas connecté à une voiture.", "E-Sys не подключён к автомобилю.", "E-Sys ist mit keinem Fahrzeug verbunden."],
    "Clear all faults?": ["모든 고장을 지울까요?", "すべての故障を消去しますか？", "清除所有故障？", "¿Borrar todas las averías?", "Effacer tous les défauts ?",
       "Удалить все ошибки?", "Alle Fehler löschen?"],
    "Clear all faults and the info memory?": ["모든 고장과 정보 메모리를 지울까요?", "すべての故障と情報メモリを消去しますか？", "清除所有故障和信息存储器？",
       "¿Borrar todas las averías y la memoria de información?", "Effacer tous les défauts et la mémoire d’info ?", "Удалить все ошибки и инфо-память?",
       "Alle Fehler und den Infospeicher löschen?"],
    "Clear all faults": ["모든 고장 지우기", "すべての故障を消去", "清除所有故障", "Borrar todas las averías", "Effacer tous les défauts", "Удалить все ошибки", "Alle Fehler löschen"],
    "Cleared {0} of {1} modules": ["모듈 {1}개 중 {0}개를 지웠습니다", "{1} モジュール中 {0} 件を消去しました", "已清除 {1} 个模块中的 {0} 个",
       "Borrados {0} de {1} módulos", "{0} modules sur {1} effacés", "Очищено {0} из {1} блоков", "{0} von {1} Steuergeräten gelöscht"],
    "; refused by {0}": ["; 거부: {0}", "; 拒否: {0}", "；拒绝：{0}", "; rechazado por {0}", " ; refusé par {0}", "; отказ: {0}", "; abgelehnt von {0}"],
    "; no answer from {0}": ["; 응답 없음: {0}", "; 応答なし: {0}", "；无应答：{0}", "; sin respuesta de {0}", " ; pas de réponse de {0}", "; нет ответа: {0}", "; keine Antwort von {0}"],
    ". Read again: ": [". 다시 읽음: ", "。再読み取り: ", "。重新读取：", ". Nueva lectura: ", ". Nouvelle lecture : ", ". Повторное чтение: ", ". Neu gelesen: "],

    // ---------------------------------------------------------------- FA Helper
    "FA / VO Helper (ESYS_OpenLauncher_Free)": ["FA / VO 도우미 (ESYS_OpenLauncher_Free)", "FA / VO ヘルパー (ESYS_OpenLauncher_Free)",
       "FA / VO 助手 (ESYS_OpenLauncher_Free)", "Asistente FA / VO (ESYS_OpenLauncher_Free)", "Assistant FA / VO (ESYS_OpenLauncher_Free)",
       "Помощник FA / VO (ESYS_OpenLauncher_Free)", "FA / VO-Helfer (ESYS_OpenLauncher_Free)"],
    "No FA yet: read E-Sys's FA (Coding > Vehicle order) or open an FA file.": ["아직 FA가 없습니다. E-Sys의 FA(Coding > Vehicle order)를 읽거나 FA 파일을 여세요.",
       "まだ FA がありません。E-Sys の FA（Coding > Vehicle order）を読み取るか、FA ファイルを開いてください。",
       "还没有 FA：请读取 E-Sys 的 FA（Coding > Vehicle order）或打开 FA 文件。",
       "Aún no hay FA: lea el FA de E-Sys (Coding > Vehicle order) o abra un archivo FA.",
       "Pas encore de FA : lisez le FA d’E-Sys (Coding > Vehicle order) ou ouvrez un fichier FA.",
       "FA пока нет: прочитайте FA из E-Sys (Coding > Vehicle order) или откройте файл FA.",
       "Noch kein FA: FA aus E-Sys lesen (Coding > Vehicle order) oder eine FA-Datei öffnen."],
    "Read from E-Sys": ["E-Sys에서 읽기", "E-Sys から読み取る", "从 E-Sys 读取", "Leer de E-Sys", "Lire depuis E-Sys", "Прочитать из E-Sys", "Aus E-Sys lesen"],
    "Open FA file...": ["FA 파일 열기...", "FA ファイルを開く...", "打开 FA 文件...", "Abrir archivo FA...", "Ouvrir un fichier FA...", "Открыть файл FA...", "FA-Datei öffnen..."],
    "Build date as in the FA: MMYY, e.g. 0722 = July 2022": ["FA에 적힌 생산 날짜: MMYY (예: 0722 = 2022년 7월)", "FA の製造年月：MMYY（例：0722 = 2022 年 7 月）",
       "FA 中的生产日期：MMYY（例如 0722 = 2022 年 7 月）", "Fecha de fabricación como en el FA: MMAA, p. ej. 0722 = julio de 2022",
       "Date de production comme dans le FA : MMAA, p. ex. 0722 = juillet 2022", "Дата выпуска как в FA: MMYY, например 0722 = июль 2022",
       "Baudatum wie im FA: MMJJ, z. B. 0722 = Juli 2022"],
    "Only this type key's options": ["이 형식키의 옵션만", "この型式キーのオプションのみ", "仅此型号代码的选装", "Solo opciones de esta clave de tipo",
       "Options de cette clé de type seulement", "Только опции этого ключа типа", "Nur Optionen dieses Typschlüssels"],
    "Type key": ["형식키", "型式キー", "型号代码", "Clave de tipo", "Clé de type", "Ключ типа", "Typschlüssel"],
    "Build date (MMYY)": ["생산 날짜 (MMYY)", "製造年月 (MMYY)", "生产日期 (MMYY)", "Fecha de fabricación (MMAA)", "Date de production (MMAA)", "Дата выпуска (MMYY)", "Baudatum (MMJJ)"],
    "I-Step": ["I-Step", "I-Step", "I-Step", "I-Step", "I-Step", "I-Step", "I-Step"],
    "Note": ["참고", "備考", "备注", "Nota", "Remarque", "Примечание", "Hinweis"],
    "Options (SALAPA)": ["옵션 (SALAPA)", "オプション (SALAPA)", "选装 (SALAPA)", "Opciones (SALAPA)", "Options (SALAPA)", "Опции (SALAPA)", "Optionen (SALAPA)"],
    "{0} in this FA": ["이 FA에 {0}개", "この FA に {0} 件", "此 FA 中 {0} 个", "{0} en este FA", "{0} dans ce FA", "в этом FA: {0}", "{0} in diesem FA"],
    "Check CAFDs (PsdZ)": ["CAFD 확인 (PsdZ)", "CAFD を確認 (PsdZ)", "检查 CAFD (PsdZ)", "Comprobar CAFD (PsdZ)", "Vérifier les CAFD (PsdZ)", "Проверить CAFD (PsdZ)", "CAFDs prüfen (PsdZ)"],
    "Apply to E-Sys FA": ["E-Sys FA에 적용", "E-Sys の FA に適用", "应用到 E-Sys FA", "Aplicar al FA de E-Sys", "Appliquer au FA d’E-Sys", "Применить к FA в E-Sys", "Auf E-Sys-FA anwenden"],
    "Save FA as...": ["FA 다른 이름으로 저장...", "FA を名前を付けて保存...", "FA 另存为...", "Guardar FA como...", "Enregistrer le FA sous...", "Сохранить FA как...", "FA speichern unter..."],
    "Revert": ["되돌리기", "元に戻す", "还原", "Deshacer", "Rétablir", "Вернуть", "Zurücksetzen"],
    "Calculate the target SVT for this FA with E-Sys's PsdZ and list CAFDs your psdzdata doesn't have":
      ["E-Sys의 PsdZ로 이 FA의 목표 SVT를 계산하고, psdzdata에 없는 CAFD를 보여 줍니다",
       "E-Sys の PsdZ でこの FA の目標 SVT を計算し、psdzdata にない CAFD を一覧にします",
       "用 E-Sys 的 PsdZ 计算此 FA 的目标 SVT，并列出 psdzdata 中没有的 CAFD",
       "Calcula el SVT objetivo de este FA con el PsdZ de E-Sys y lista los CAFD que faltan en su psdzdata",
       "Calcule le SVT cible de ce FA avec le PsdZ d’E-Sys et liste les CAFD absents de votre psdzdata",
       "Рассчитать целевой SVT для этого FA через PsdZ E-Sys и показать CAFD, которых нет в вашей psdzdata",
       "Ziel-SVT für dieses FA mit dem PsdZ von E-Sys berechnen und CAFDs auflisten, die Ihre psdzdata nicht hat"],
    "Hand the edited FA to E-Sys's FA editor (E-Sys marks it changed; save or write it in E-Sys as usual)":
      ["수정한 FA를 E-Sys의 FA 편집기에 넘깁니다 (E-Sys에 변경됨으로 표시되니 평소처럼 E-Sys에서 저장하거나 쓰세요)",
       "編集した FA を E-Sys の FA エディターに渡します（E-Sys で変更済みになります。いつも通り E-Sys で保存または書き込みしてください）",
       "将编辑后的 FA 交给 E-Sys 的 FA 编辑器（E-Sys 会标记为已更改；照常在 E-Sys 中保存或写入）",
       "Pasa el FA editado al editor FA de E-Sys (E-Sys lo marca como cambiado; guárdelo o escríbalo en E-Sys como siempre)",
       "Transmet le FA modifié à l’éditeur FA d’E-Sys (E-Sys le marque modifié ; enregistrez-le ou écrivez-le dans E-Sys comme d’habitude)",
       "Передать изменённый FA в редактор FA E-Sys (E-Sys отметит его изменённым; сохраните или запишите его в E-Sys как обычно)",
       "Bearbeitetes FA an den FA-Editor von E-Sys übergeben (E-Sys markiert es geändert; wie gewohnt in E-Sys speichern oder schreiben)"],
    "Check failed: {0}": ["확인하지 못했습니다: {0}", "確認できませんでした: {0}", "检查失败：{0}", "La comprobación falló: {0}", "Échec de la vérification : {0}",
       "Проверка не удалась: {0}", "Prüfung fehlgeschlagen: {0}"],
    "main series {0}": ["메인 시리즈 {0}", "メインシリーズ {0}", "主车系 {0}", "serie principal {0}", "série principale {0}", "основная серия {0}", "Hauptbaureihe {0}"],
    "option list from ESYS_OpenLauncher_Free's tables": ["ESYS_OpenLauncher_Free 표의 옵션 목록", "ESYS_OpenLauncher_Free の表のオプション一覧",
       "来自 ESYS_OpenLauncher_Free 表格的选装列表", "lista de opciones de las tablas de ESYS_OpenLauncher_Free", "liste d’options des tables d’ESYS_OpenLauncher_Free",
       "список опций из таблиц ESYS_OpenLauncher_Free", "Optionsliste aus den Tabellen von ESYS_OpenLauncher_Free"],
    "KIS class lists only": ["KIS 클래스 목록만", "KIS クラス一覧のみ", "仅 KIS 类别列表", "solo listas de clases KIS", "listes de classes KIS seulement", "только списки классов KIS", "nur KIS-Klassenlisten"],
    "Type key not in the tables": ["표에 없는 형식키", "表にない型式キー", "表格中没有此型号代码", "Clave de tipo que no está en las tablas", "Clé de type absente des tables",
       "Ключа типа нет в таблицах", "Typschlüssel nicht in den Tabellen"],
    "(working...)": ["(확인하는 중...)", "（処理中...）", "（处理中...）", "(trabajando...)", "(en cours...)", "(обработка...)", "(wird ermittelt...)"],
    "(none from PsdZ)": ["(PsdZ에서 없음)", "（PsdZ からなし）", "（PsdZ 未提供）", "(ninguno de PsdZ)", "(aucun de PsdZ)", "(нет от PsdZ)", "(keine von PsdZ)"],
    "E-Sys has no FA open: read or load one in Coding > Vehicle order (or the FA editor) first.":
      ["E-Sys에 열린 FA가 없습니다. 먼저 Coding > Vehicle order(또는 FA 편집기)에서 FA를 읽거나 불러오세요.",
       "E-Sys に開いている FA がありません。先に Coding > Vehicle order（または FA エディター）で FA を読み取るか読み込んでください。",
       "E-Sys 中没有打开的 FA：请先在 Coding > Vehicle order（或 FA 编辑器）中读取或加载。",
       "E-Sys no tiene ningún FA abierto: lea o cargue uno primero en Coding > Vehicle order (o en el editor FA).",
       "E-Sys n’a aucun FA ouvert : lisez ou chargez-en un d’abord dans Coding > Vehicle order (ou l’éditeur FA).",
       "В E-Sys нет открытого FA: сначала прочитайте или загрузите его в Coding > Vehicle order (или в редакторе FA).",
       "In E-Sys ist kein FA offen: zuerst in Coding > Vehicle order (oder im FA-Editor) lesen oder laden."],
    "E-Sys has an FA open in more than one place. Which one?": ["E-Sys에 FA가 여러 곳에 열려 있습니다. 어느 것을 쓸까요?",
       "E-Sys で FA が複数の場所に開いています。どれを使いますか？", "E-Sys 在多个位置打开了 FA。使用哪一个？",
       "E-Sys tiene un FA abierto en más de un sitio. ¿Cuál?", "E-Sys a un FA ouvert à plusieurs endroits. Lequel ?",
       "В E-Sys FA открыт в нескольких местах. Какой использовать?", "E-Sys hat ein FA an mehreren Stellen offen. Welches?"],
    "E-Sys's FA list has no FA to use.": ["E-Sys의 FA 목록에 쓸 수 있는 FA가 없습니다.", "E-Sys の FA 一覧に使える FA がありません。", "E-Sys 的 FA 列表中没有可用的 FA。",
       "La lista de FA de E-Sys no tiene un FA utilizable.", "La liste de FA d’E-Sys n’a aucun FA utilisable.", "В списке FA E-Sys нет подходящего FA.",
       "Die FA-Liste von E-Sys hat kein verwendbares FA."],
    "E-Sys FA ({0})": ["E-Sys FA ({0})", "E-Sys の FA ({0})", "E-Sys FA ({0})", "FA de E-Sys ({0})", "FA d’E-Sys ({0})", "FA из E-Sys ({0})", "E-Sys-FA ({0})"],
    "Read E-Sys's FA ({0}, {1} options). Edits stay here until you Apply.": ["E-Sys의 FA를 읽었습니다 ({0}, 옵션 {1}개). 적용을 누르기 전까지는 여기서만 바뀝니다.",
       "E-Sys の FA を読み取りました（{0}、オプション {1} 件）。適用するまで変更はここだけです。", "已读取 E-Sys 的 FA（{0}，{1} 个选装）。点击应用之前，修改只保留在这里。",
       "FA de E-Sys leído ({0}, {1} opciones). Los cambios quedan aquí hasta que pulse Aplicar.", "FA d’E-Sys lu ({0}, {1} options). Les modifications restent ici jusqu’à Appliquer.",
       "FA из E-Sys прочитан ({0}, опций: {1}). Изменения остаются здесь, пока вы не нажмёте «Применить».",
       "FA aus E-Sys gelesen ({0}, {1} Optionen). Änderungen bleiben hier, bis Sie anwenden."],
    "FA files (*.xml)": ["FA 파일 (*.xml)", "FA ファイル (*.xml)", "FA 文件 (*.xml)", "Archivos FA (*.xml)", "Fichiers FA (*.xml)", "Файлы FA (*.xml)", "FA-Dateien (*.xml)"],
    "That file has no FA.": ["그 파일에는 FA가 없습니다.", "そのファイルには FA がありません。", "该文件中没有 FA。", "Ese archivo no tiene FA.", "Ce fichier n’a pas de FA.",
       "В этом файле нет FA.", "Diese Datei enthält kein FA."],
    "Opened {0}.": ["{0}을(를) 열었습니다.", "{0} を開きました。", "已打开 {0}。", "Abierto {0}.", "{0} ouvert.", "Открыт {0}.", "{0} geöffnet."],
    "Could not open the FA: {0}": ["FA를 열지 못했습니다: {0}", "FA を開けませんでした: {0}", "无法打开 FA：{0}", "No se pudo abrir el FA: {0}", "Impossible d’ouvrir le FA : {0}",
       "Не удалось открыть FA: {0}", "FA konnte nicht geöffnet werden: {0}"],
    "Could not read E-Sys's FA: {0}": ["E-Sys의 FA를 읽지 못했습니다: {0}", "E-Sys の FA を読み取れませんでした: {0}", "无法读取 E-Sys 的 FA：{0}",
       "No se pudo leer el FA de E-Sys: {0}", "Impossible de lire le FA d’E-Sys : {0}", "Не удалось прочитать FA из E-Sys: {0}", "FA aus E-Sys konnte nicht gelesen werden: {0}"],
    "Back to the FA as read.": ["읽었을 때의 FA로 되돌렸습니다.", "読み取ったときの FA に戻しました。", "已恢复为读取时的 FA。", "Vuelta al FA tal como se leyó.",
       "Retour au FA tel qu’il a été lu.", "Возвращён FA в прочитанном виде.", "Zurück zum FA wie gelesen."],
    "No I-Step from PsdZ for this FA.": ["이 FA에 대한 PsdZ의 I-Step이 없습니다.", "この FA に対する PsdZ の I-Stepがありません。", "PsdZ 未提供此 FA 的 I-Step。",
       "PsdZ no da ningún I-Step para este FA.", "PsdZ ne donne aucun I-Step pour ce FA.", "PsdZ не дал I-Step для этого FA.", "PsdZ liefert keine I-Step für dieses FA."],
    "Calculating the target SVT with PsdZ ({0})...": ["PsdZ로 목표 SVT를 계산하는 중 ({0})...", "PsdZ で目標 SVT を計算中 ({0})...", "正在用 PsdZ 计算目标 SVT（{0}）...",
       "Calculando el SVT objetivo con PsdZ ({0})...", "Calcul du SVT cible avec PsdZ ({0})...", "Расчёт целевого SVT через PsdZ ({0})...", "Ziel-SVT wird mit PsdZ berechnet ({0})..."],
    "CAFD {0} isn't in your psdzdata": ["CAFD {0}이(가) psdzdata에 없습니다", "CAFD {0} が psdzdata にありません", "psdzdata 中没有 CAFD {0}",
       "CAFD {0} no está en su psdzdata", "CAFD {0} absent de votre psdzdata", "CAFD {0} нет в вашей psdzdata", "CAFD {0} ist nicht in Ihrer psdzdata"],
    "CAFD {0} version {1} isn't in your psdzdata (it has {2})": ["CAFD {0} 버전 {1}이(가) psdzdata에 없습니다 (있는 버전: {2})",
       "CAFD {0} のバージョン {1} が psdzdata にありません（あるのは {2}）", "psdzdata 中没有 CAFD {0} 版本 {1}（现有 {2}）",
       "La versión {1} del CAFD {0} no está en su psdzdata (tiene {2})", "CAFD {0} version {1} absent de votre psdzdata (il a {2})",
       "CAFD {0} версии {1} нет в вашей psdzdata (есть {2})", "CAFD {0} Version {1} ist nicht in Ihrer psdzdata (vorhanden: {2})"],
    "PsdZ target SVT at {0}: {1} CAFDs in {2} ECUs.": ["{0} 기준 PsdZ 목표 SVT: ECU {2}개에 CAFD {1}개.", "{0} の PsdZ 目標 SVT：{2} ECU に CAFD {1} 件。",
       "{0} 的 PsdZ 目标 SVT：{2} 个 ECU 中有 {1} 个 CAFD。", "SVT objetivo de PsdZ en {0}: {1} CAFD en {2} ECU.", "SVT cible PsdZ à {0} : {1} CAFD dans {2} ECU.",
       "Целевой SVT PsdZ для {0}: {1} CAFD в {2} блоках.", "PsdZ-Ziel-SVT bei {0}: {1} CAFDs in {2} Steuergeräten."],
    " (needed because of {0})": [" ({0} 때문에 필요)", "（{0} のため必要）", "（因 {0} 而需要）", " (necesario por {0})", " (nécessaire à cause de {0})", " (нужен из-за {0})", " (nötig wegen {0})"],
    "Every CAFD this FA needs is in your psdzdata.": ["이 FA에 필요한 CAFD가 psdzdata에 모두 있습니다.", "この FA に必要な CAFD はすべて psdzdata にあります。",
       "此 FA 需要的 CAFD 都在 psdzdata 中。", "Todos los CAFD que necesita este FA están en su psdzdata.", "Tous les CAFD dont ce FA a besoin sont dans votre psdzdata.",
       "Все CAFD, нужные этому FA, есть в вашей psdzdata.", "Alle CAFDs, die dieses FA braucht, sind in Ihrer psdzdata."],
    "Usually an ECU your psdzdata doesn't carry for this I-Step (e.g. coded with NCD 2.0 / newer data).":
      ["보통 이 I-Step에서 psdzdata에 없는 ECU입니다 (예: NCD 2.0 / 더 새 데이터로 코딩된 경우).",
       "通常はこの I-Stepの psdzdata にない ECU です（例：NCD 2.0 / より新しいデータでコーディング）。",
       "通常是 psdzdata 在此 I-Step中没有的 ECU（例如用 NCD 2.0 / 更新的数据编码）。",
       "Suele ser una ECU que su psdzdata no tiene para este I-Step (p. ej. codificada con NCD 2.0 / datos más nuevos).",
       "Souvent un ECU que votre psdzdata n’a pas pour cet I-Step (p. ex. codé avec NCD 2.0 / des données plus récentes).",
       "Обычно это блок, которого нет в вашей psdzdata для этого I-Step (например, закодирован с NCD 2.0 / более новыми данными).",
       "Meist ein Steuergerät, das Ihre psdzdata für diese I-Step nicht hat (z. B. mit NCD 2.0 / neueren Daten codiert)."],
    "{0} CAFD(s) missing from psdzdata.": ["psdzdata에 없는 CAFD {0}개.", "psdzdata にない CAFD {0} 件。", "psdzdata 中缺少 {0} 个 CAFD。",
       "Faltan {0} CAFD en psdzdata.", "{0} CAFD absent(s) de psdzdata.", "В psdzdata нет CAFD: {0}.", "{0} CAFD(s) fehlen in psdzdata."],
    "PsdZ couldn't calculate a target SVT: {0}": ["PsdZ가 목표 SVT를 계산하지 못했습니다: {0}", "PsdZ は目標 SVT を計算できませんでした: {0}", "PsdZ 无法计算目标 SVT：{0}",
       "PsdZ no pudo calcular un SVT objetivo: {0}", "PsdZ n’a pas pu calculer de SVT cible : {0}", "PsdZ не смог рассчитать целевой SVT: {0}",
       "PsdZ konnte kein Ziel-SVT berechnen: {0}"],
    "C019 usually means your psdzdata doesn't know this type key at this I-Step.": ["C019는 보통 psdzdata가 이 I-Step에서 이 형식키를 모른다는 뜻입니다.",
       "C019 は通常、psdzdata がこの I-Stepでこの型式キーを知らないことを意味します。", "C019 通常表示 psdzdata 在此 I-Step中不认识此型号代码。",
       "C019 suele indicar que su psdzdata no conoce esta clave de tipo en este I-Step.", "C019 signifie souvent que votre psdzdata ne connaît pas cette clé de type à cet I-Step.",
       "C019 обычно значит, что ваша psdzdata не знает этот ключ типа на этом I-Step.", "C019 heißt meist, dass Ihre psdzdata diesen Typschlüssel bei dieser I-Step nicht kennt."],
    "PsdZ check failed.": ["PsdZ 확인에 실패했습니다.", "PsdZ の確認に失敗しました。", "PsdZ 检查失败。", "Falló la comprobación de PsdZ.", "Échec de la vérification PsdZ.",
       "Проверка PsdZ не удалась.", "PsdZ-Prüfung fehlgeschlagen."],
    "Apply is off on this E-Sys version.": ["이 E-Sys 버전에서는 적용이 꺼져 있습니다.", "この E-Sys バージョンでは適用はオフです。", "此 E-Sys 版本已关闭应用功能。",
       "Aplicar está desactivado en esta versión de E-Sys.", "Appliquer est désactivé sur cette version d’E-Sys.", "«Применить» отключено в этой версии E-Sys.",
       "Anwenden ist bei dieser E-Sys-Version aus."],
    "Apply is off on E-Sys {0}: ESYS_OpenLauncher_Free wasn't tested with this version. Use Save FA as..., or tick \"Try anyway\" in ESYS_OpenLauncher_Free and restart E-Sys.":
      ["E-Sys {0}에서는 적용이 꺼져 있습니다. ESYS_OpenLauncher_Free가 이 버전에서 테스트되지 않았습니다. FA 다른 이름으로 저장을 쓰거나, ESYS_OpenLauncher_Free에서 \"Try anyway\"를 켜고 E-Sys를 다시 시작하세요.",
       "E-Sys {0} では適用はオフです。ESYS_OpenLauncher_Free はこのバージョンでテストされていません。「FA を名前を付けて保存」を使うか、ESYS_OpenLauncher_Free で \"Try anyway\" をオンにして E-Sys を再起動してください。",
       "E-Sys {0} 上已关闭应用：ESYS_OpenLauncher_Free 未在此版本上测试。请使用“FA 另存为”，或在 ESYS_OpenLauncher_Free 中勾选 \"Try anyway\" 并重启 E-Sys。",
       "Aplicar está desactivado en E-Sys {0}: ESYS_OpenLauncher_Free no se probó con esta versión. Use Guardar FA como... o marque \"Try anyway\" en ESYS_OpenLauncher_Free y reinicie E-Sys.",
       "Appliquer est désactivé sur E-Sys {0} : ESYS_OpenLauncher_Free n’a pas été testé avec cette version. Utilisez Enregistrer le FA sous... ou cochez \"Try anyway\" dans ESYS_OpenLauncher_Free et redémarrez E-Sys.",
       "«Применить» отключено в E-Sys {0}: ESYS_OpenLauncher_Free не проверялся с этой версией. Используйте «Сохранить FA как...» или включите \"Try anyway\" в ESYS_OpenLauncher_Free и перезапустите E-Sys.",
       "Anwenden ist bei E-Sys {0} aus: ESYS_OpenLauncher_Free wurde mit dieser Version nicht getestet. „FA speichern unter...“ verwenden oder in ESYS_OpenLauncher_Free \"Try anyway\" aktivieren und E-Sys neu starten."],
    "Applied to E-Sys's FA. Save it or write it in E-Sys as usual.": ["E-Sys의 FA에 적용했습니다. 평소처럼 E-Sys에서 저장하거나 쓰세요.",
       "E-Sys の FA に適用しました。いつも通り E-Sys で保存または書き込みしてください。", "已应用到 E-Sys 的 FA。请照常在 E-Sys 中保存或写入。",
       "Aplicado al FA de E-Sys. Guárdelo o escríbalo en E-Sys como siempre.", "Appliqué au FA d’E-Sys. Enregistrez-le ou écrivez-le dans E-Sys comme d’habitude.",
       "Применено к FA в E-Sys. Сохраните или запишите его в E-Sys как обычно.", "Auf das FA in E-Sys angewendet. Wie gewohnt in E-Sys speichern oder schreiben."],
    "Apply failed: {0}. Use Save FA as... and load the file in E-Sys instead.": ["적용하지 못했습니다: {0}. 대신 FA 다른 이름으로 저장 후 E-Sys에서 그 파일을 불러오세요.",
       "適用できませんでした: {0}。代わりに「FA を名前を付けて保存」して、E-Sys でそのファイルを読み込んでください。", "应用失败：{0}。请改用“FA 另存为”，再在 E-Sys 中加载该文件。",
       "No se pudo aplicar: {0}. Use Guardar FA como... y cargue el archivo en E-Sys.", "Échec de l’application : {0}. Utilisez Enregistrer le FA sous... et chargez le fichier dans E-Sys.",
       "Не удалось применить: {0}. Используйте «Сохранить FA как...» и загрузите файл в E-Sys.", "Anwenden fehlgeschlagen: {0}. Stattdessen „FA speichern unter...“ und die Datei in E-Sys laden."],
    "Saved to {0}. Load it in E-Sys's FA editor or Coding.": ["{0}에 저장했습니다. E-Sys의 FA 편집기나 Coding에서 불러오세요.",
       "{0} に保存しました。E-Sys の FA エディターまたは Coding で読み込んでください。", "已保存到 {0}。请在 E-Sys 的 FA 编辑器或 Coding 中加载。",
       "Guardado en {0}. Cárguelo en el editor FA de E-Sys o en Coding.", "Enregistré dans {0}. Chargez-le dans l’éditeur FA d’E-Sys ou Coding.",
       "Сохранено в {0}. Загрузите его в редакторе FA E-Sys или в Coding.", "Gespeichert in {0}. Im FA-Editor von E-Sys oder in Coding laden."],
    "ESYS_OpenLauncher_Free's FA tables are missing ({0}): use Check for updates in ESYS_OpenLauncher_Free.":
      ["ESYS_OpenLauncher_Free의 FA 표가 없습니다 ({0}). ESYS_OpenLauncher_Free에서 업데이트 확인을 하세요.",
       "ESYS_OpenLauncher_Free の FA 表がありません ({0})。ESYS_OpenLauncher_Free で更新を確認してください。",
       "缺少 ESYS_OpenLauncher_Free 的 FA 表格（{0}）：请在 ESYS_OpenLauncher_Free 中检查更新。",
       "Faltan las tablas FA de ESYS_OpenLauncher_Free ({0}): busque actualizaciones en ESYS_OpenLauncher_Free.",
       "Les tables FA d’ESYS_OpenLauncher_Free manquent ({0}) : recherchez les mises à jour dans ESYS_OpenLauncher_Free.",
       "Нет таблиц FA ESYS_OpenLauncher_Free ({0}): проверьте обновления в ESYS_OpenLauncher_Free.",
       "Die FA-Tabellen von ESYS_OpenLauncher_Free fehlen ({0}): in ESYS_OpenLauncher_Free nach Updates suchen."],
    // checks
    "No type key in the FA.": ["FA에 형식키가 없습니다.", "FA に型式キーがありません。", "FA 中没有型号代码。", "El FA no tiene clave de tipo.", "Le FA n’a pas de clé de type.",
       "В FA нет ключа типа.", "Kein Typschlüssel im FA."],
    "Type key {0} isn't in ESYS_OpenLauncher_Free's tables (not a known BMW type key, or newer than the tables: Check for updates).":
      ["형식키 {0}이(가) ESYS_OpenLauncher_Free 표에 없습니다 (알려진 BMW 형식키가 아니거나 표보다 새것입니다: 업데이트 확인).",
       "型式キー {0} は ESYS_OpenLauncher_Free の表にありません（既知の BMW 型式キーではないか、表より新しいです：更新を確認）。",
       "型号代码 {0} 不在 ESYS_OpenLauncher_Free 的表格中（不是已知的 BMW 型号代码，或比表格更新：请检查更新）。",
       "La clave de tipo {0} no está en las tablas de ESYS_OpenLauncher_Free (no es una clave BMW conocida o es más nueva que las tablas: busque actualizaciones).",
       "La clé de type {0} n’est pas dans les tables d’ESYS_OpenLauncher_Free (clé BMW inconnue ou plus récente que les tables : recherchez les mises à jour).",
       "Ключа типа {0} нет в таблицах ESYS_OpenLauncher_Free (неизвестный ключ BMW или новее таблиц: проверьте обновления).",
       "Typschlüssel {0} ist nicht in den Tabellen von ESYS_OpenLauncher_Free (kein bekannter BMW-Typschlüssel oder neuer als die Tabellen: nach Updates suchen)."],
    "Type key {0}: {1}": ["형식키 {0}: {1}", "型式キー {0}：{1}", "型号代码 {0}：{1}", "Clave de tipo {0}: {1}", "Clé de type {0} : {1}", "Ключ типа {0}: {1}", "Typschlüssel {0}: {1}"],
    "The FA says main series {0}, but type key {1} belongs to {2}.": ["FA의 메인 시리즈는 {0}인데, 형식키 {1}은(는) {2}에 속합니다.",
       "FA のメインシリーズは {0} ですが、型式キー {1} は {2} のものです。", "FA 的主车系是 {0}，但型号代码 {1} 属于 {2}。",
       "El FA indica la serie principal {0}, pero la clave de tipo {1} pertenece a {2}.", "Le FA indique la série principale {0}, mais la clé de type {1} appartient à {2}.",
       "В FA основная серия {0}, но ключ типа {1} относится к {2}.", "Das FA nennt Hauptbaureihe {0}, aber Typschlüssel {1} gehört zu {2}."],
    "No build date (time criteria, MMYY) in the FA.": ["FA에 생산 날짜(시간 기준, MMYY)가 없습니다.", "FA に製造年月（時間基準、MMYY）がありません。",
       "FA 中没有生产日期（时间条件，MMYY）。", "El FA no tiene fecha de fabricación (criterio de tiempo, MMAA).", "Le FA n’a pas de date de production (critère de temps, MMAA).",
       "В FA нет даты выпуска (критерий времени, MMYY).", "Kein Baudatum (Zeitkriterium, MMJJ) im FA."],
    "Build date {0} is outside {1}'s production ({2}–{3}).": ["생산 날짜 {0}이(가) {1}의 생산 기간({2}–{3}) 밖입니다.",
       "製造年月 {0} は {1} の生産期間（{2}–{3}）外です。", "生产日期 {0} 不在 {1} 的生产期间（{2}–{3}）内。",
       "La fecha {0} está fuera de la producción de {1} ({2}–{3}).", "La date {0} est hors de la production de {1} ({2}–{3}).",
       "Дата выпуска {0} вне периода производства {1} ({2}–{3}).", "Baudatum {0} liegt außerhalb der Produktion von {1} ({2}–{3})."],
    "unknown option code": ["알 수 없는 옵션 코드", "不明なオプションコード", "未知选装代码", "código de opción desconocido", "code d’option inconnu", "неизвестный код опции", "unbekannter Optionscode"],
    "not offered for {0}": ["{0}에는 없음", "{0} には設定なし", "{0} 不提供", "no se ofrece para {0}", "non proposé pour {0}", "не предлагается для {0}", "für {0} nicht angeboten"],
    "not available in {0} ({1})": ["{0}에는 없음 ({1})", "{0} には設定なし ({1})", "{0} 不可用（{1}）", "no disponible en {0} ({1})", "non disponible en {0} ({1})",
       "недоступно в {0} ({1})", "in {0} nicht verfügbar ({1})"],
    "not available in {0}": ["{0}에는 없음", "{0} には設定なし", "{0} 不可用", "no disponible en {0}", "non disponible en {0}", "недоступно в {0}", "in {0} nicht verfügbar"],
    "not allowed for {0} ({1}: {2})": ["{0}에 허용되지 않음 ({1}: {2})", "{0} では不可 ({1}: {2})", "{0} 不允许（{1}：{2}）", "no permitido para {0} ({1}: {2})",
       "non autorisé pour {0} ({1} : {2})", "не допускается для {0} ({1}: {2})", "für {0} nicht erlaubt ({1}: {2})"],
    "Conflict: only one {0} option at a time, but the FA has {1}.": ["충돌: {0} 옵션은 하나만 넣을 수 있는데 FA에 {1}이(가) 있습니다.",
       "競合：{0} オプションは 1 つだけですが、FA には {1} があります。", "冲突：{0} 选装只能有一个，但 FA 中有 {1}。",
       "Conflicto: solo una opción {0} a la vez, pero el FA tiene {1}.", "Conflit : une seule option {0} à la fois, mais le FA a {1}.",
       "Конфликт: допускается только одна опция {0}, а в FA есть {1}.", "Konflikt: nur eine {0}-Option zugleich, aber das FA hat {1}."],
    "conflicts with {0}": ["{0}와(과) 충돌", "{0} と競合", "与 {0} 冲突", "en conflicto con {0}", "en conflit avec {0}", "конфликтует с {0}", "Konflikt mit {0}"],
    "Standard for {0} but not in the FA: {1}.": ["{0}의 기본 사양인데 FA에 없음: {1}.", "{0} の標準装備ですが FA にありません：{1}。", "{0} 的标准配置但 FA 中没有：{1}。",
       "De serie en {0} pero no está en el FA: {1}.", "De série pour {0} mais absent du FA : {1}.", "Стандарт для {0}, но нет в FA: {1}.", "Serie bei {0}, aber nicht im FA: {1}."],
    "Only KIS class lists for {0}: options outside those classes can't be checked against the type key.":
      ["{0}은(는) KIS 클래스 목록만 있습니다. 그 클래스 밖의 옵션은 형식키와 대조할 수 없습니다.",
       "{0} には KIS クラス一覧しかありません。そのクラス外のオプションは型式キーと照合できません。",
       "{0} 只有 KIS 类别列表：这些类别以外的选装无法按型号代码检查。",
       "Solo hay listas de clases KIS para {0}: las opciones fuera de esas clases no se pueden comprobar con la clave de tipo.",
       "Seulement des listes de classes KIS pour {0} : les options hors de ces classes ne peuvent pas être vérifiées par rapport à la clé de type.",
       "Для {0} есть только списки классов KIS: опции вне этих классов нельзя сверить с ключом типа.",
       "Nur KIS-Klassenlisten für {0}: Optionen außerhalb dieser Klassen lassen sich nicht gegen den Typschlüssel prüfen."],
    "not a known HO-Wort for {0}": ["{0}에 없는 HO-Wort", "{0} の既知の HO-Wort ではありません", "不是 {0} 的已知 HO-Wort", "no es un HO-Wort conocido de {0}", "pas un HO-Wort connu de {0}", "неизвестный HO-Wort для {0}", "kein bekanntes HO-Wort für {0}"],
    "not a known E-Wort for {0}": ["{0}에 없는 E-Wort", "{0} の既知の E-Wort ではありません", "不是 {0} 的已知 E-Wort", "no es un E-Wort conocido de {0}", "pas un E-Wort connu de {0}", "неизвестный E-Wort для {0}", "kein bekanntes E-Wort für {0}"],
    "{0} problem(s), {1} warning(s) in the codes (marked in the lists).": ["코드에 문제 {0}개, 경고 {1}개 (목록에 표시).", "コードに問題 {0} 件、警告 {1} 件（一覧に表示）。",
       "代码中有 {0} 个问题、{1} 个警告（已在列表中标出）。", "{0} problema(s) y {1} aviso(s) en los códigos (marcados en las listas).",
       "{0} problème(s), {1} avertissement(s) dans les codes (marqués dans les listes).", "Проблем: {0}, предупреждений: {1} в кодах (отмечены в списках).",
       "{0} Problem(e), {1} Warnung(en) in den Codes (in den Listen markiert)."],
    "All codes fit {0}.": ["모든 코드가 {0}에 맞습니다.", "すべてのコードが {0} に合っています。", "所有代码都适合 {0}。", "Todos los códigos encajan con {0}.",
       "Tous les codes conviennent à {0}.", "Все коды подходят для {0}.", "Alle Codes passen zu {0}."],
    "All codes fit {0} in {1}.": ["모든 코드가 {1} 기준 {0}에 맞습니다.", "すべてのコードが {1} の {0} に合っています。", "所有代码都适合 {1} 的 {0}。",
       "Todos los códigos encajan con {0} en {1}.", "Tous les codes conviennent à {0} en {1}.", "Все коды подходят для {0} в {1}.", "Alle Codes passen zu {0} in {1}."],
    "standard": ["기본", "標準", "标准", "de serie", "de série", "стандарт", "Serie"],
    "optional": ["선택", "オプション", "选装", "opcional", "en option", "опция", "optional"],
    "with type key": ["형식키에 포함", "型式キーに含む", "随型号代码", "con la clave de tipo", "avec la clé de type", "с ключом типа", "mit Typschlüssel"],
    "allowed (class)": ["허용 (클래스)", "可（クラス）", "允许（类别）", "permitido (clase)", "autorisé (classe)", "допускается (класс)", "erlaubt (Klasse)"],
    "available": ["가능", "設定あり", "可用", "disponible", "disponible", "доступно", "verfügbar"],
    "not listed for {0}": ["{0} 목록에 없음", "{0} の一覧にない", "{0} 未列出", "no figura para {0}", "non listé pour {0}", "не указано для {0}", "für {0} nicht gelistet"],
    // Options window (right-click in E-Sys's FA tree)
    "There is no FA here yet: read or load one first.": ["아직 FA가 없습니다. 먼저 FA를 읽거나 불러오세요.", "まだ FA がありません。先に FA を読み取るか読み込んでください。",
       "这里还没有 FA：请先读取或加载。", "Aún no hay FA aquí: lea o cargue uno primero.", "Il n’y a pas encore de FA ici : lisez-en ou chargez-en un d’abord.",
       "Здесь пока нет FA: сначала прочитайте или загрузите его.", "Hier ist noch kein FA: zuerst eines lesen oder laden."],
    "Options": ["옵션", "オプション", "选装", "Opciones", "Options", "Опции", "Optionen"],
    "Changing E-Sys's FA is off on this E-Sys version.": ["이 E-Sys 버전에서는 E-Sys의 FA 변경이 꺼져 있습니다.", "この E-Sys バージョンでは E-Sys の FA の変更はオフです。",
       "此 E-Sys 版本已关闭修改 E-Sys FA 的功能。", "Cambiar el FA de E-Sys está desactivado en esta versión.", "La modification du FA d’E-Sys est désactivée sur cette version.",
       "Изменение FA в E-Sys отключено в этой версии.", "FA-Änderungen in E-Sys sind bei dieser Version aus."],
    "the type key": ["형식키", "型式キー", "型号代码", "la clave de tipo", "la clé de type", "ключ типа", "den Typschlüssel"],
    "the series": ["시리즈", "シリーズ", "车系", "la serie", "la série", "серию", "die Baureihe"],
    "known for {0}": ["{0}에 있음", "{0} にあり", "{0} 已知", "conocido para {0}", "connu pour {0}", "есть для {0}", "bekannt für {0}"],
    " (not in {0})": [" ({0}에는 없음)", "（{0} にはなし）", "（{0} 中没有）", " (no en {0})", " (pas en {0})", " (нет в {0})", " (nicht in {0})"],
    "(not in the tables)": ["(표에 없음)", "（表にない）", "（表格中没有）", "(no está en las tablas)", "(absent des tables)", "(нет в таблицах)", "(nicht in den Tabellen)"],
    "Title": ["설명", "説明", "说明", "Descripción", "Description", "Описание", "Beschreibung"],
    "For {0}": ["{0} 기준", "{0} の場合", "适用于 {0}", "Para {0}", "Pour {0}", "Для {0}", "Für {0}"],
    "Only options for {0}": ["{0}의 옵션만", "{0} のオプションのみ", "仅 {0} 的选装", "Solo opciones para {0}", "Options pour {0} seulement", "Только опции для {0}", "Nur Optionen für {0}"],
    "Only HO-Wort for {0}": ["{0}의 HO-Wort만", "{0} の HO-Wort のみ", "仅 {0} 的 HO-Wort", "Solo HO-Wort para {0}", "HO-Wort pour {0} seulement", "Только HO-Wort для {0}", "Nur HO-Wort für {0}"],
    "Only E-Wort for {0}": ["{0}의 E-Wort만", "{0} の E-Wort のみ", "仅 {0} 的 E-Wort", "Solo E-Wort para {0}", "E-Wort pour {0} seulement", "Только E-Wort для {0}", "Nur E-Wort für {0}"],
    "Only options in the FA": ["FA에 있는 옵션만", "FA にあるオプションのみ", "仅 FA 中的选装", "Solo opciones del FA", "Options du FA seulement", "Только опции из FA", "Nur Optionen im FA"],
    "Only HO-Wort in the FA": ["FA에 있는 HO-Wort만", "FA にある HO-Wort のみ", "仅 FA 中的 HO-Wort", "Solo HO-Wort del FA", "HO-Wort du FA seulement", "Только HO-Wort из FA", "Nur HO-Wort im FA"],
    "Only E-Wort in the FA": ["FA에 있는 E-Wort만", "FA にある E-Wort のみ", "仅 FA 中的 E-Wort", "Solo E-Wort del FA", "E-Wort du FA seulement", "Только E-Wort из FA", "Nur E-Wort im FA"],
    "{0} in the FA   ·   to add: {1}   ·   to remove: {2}": ["FA에 {0}개   ·   추가: {1}   ·   삭제: {2}", "FA に {0} 件   ·   追加: {1}   ·   削除: {2}",
       "FA 中 {0} 个   ·   添加：{1}   ·   移除：{2}", "{0} en el FA   ·   añadir: {1}   ·   quitar: {2}", "{0} dans le FA   ·   à ajouter : {1}   ·   à retirer : {2}",
       "в FA: {0}   ·   добавить: {1}   ·   удалить: {2}", "{0} im FA   ·   hinzufügen: {1}   ·   entfernen: {2}"],
    "built {0}": ["생산 {0}", "製造 {0}", "生产于 {0}", "fabricado {0}", "construit {0}", "выпуск {0}", "gebaut {0}"],
    "{0} of the FA": ["FA의 {0}", "FA の {0}", "FA 的 {0}", "{0} del FA", "{0} du FA", "{0} в FA", "{0} des FA"],
    "Nothing changed.": ["바뀐 것이 없습니다.", "変更はありません。", "没有更改。", "No hay cambios.", "Rien n’a changé.", "Ничего не изменено.", "Nichts geändert."],
    "Add: {0}": ["추가: {0}", "追加: {0}", "添加：{0}", "Añadir: {0}", "Ajouter : {0}", "Добавить: {0}", "Hinzufügen: {0}"],
    "Remove: {0}": ["삭제: {0}", "削除: {0}", "移除：{0}", "Quitar: {0}", "Retirer : {0}", "Удалить: {0}", "Entfernen: {0}"],
    "Checked against the tables:": ["표와 대조한 결과:", "表との照合結果:", "按表格检查：", "Comprobado con las tablas:", "Vérifié avec les tables :", "Сверено с таблицами:", "Gegen die Tabellen geprüft:"],
    "Put this {0} list into E-Sys's FA? E-Sys marks it changed; save it or write it in E-Sys as usual.":
      ["이 {0} 목록을 E-Sys의 FA에 넣을까요? E-Sys에 변경됨으로 표시되니 평소처럼 E-Sys에서 저장하거나 쓰세요.",
       "この {0} の一覧を E-Sys の FA に入れますか？E-Sys で変更済みになります。いつも通り E-Sys で保存または書き込みしてください。",
       "将此 {0} 列表放入 E-Sys 的 FA？E-Sys 会标记为已更改；照常在 E-Sys 中保存或写入。",
       "¿Poner esta lista de {0} en el FA de E-Sys? E-Sys lo marca como cambiado; guárdelo o escríbalo en E-Sys como siempre.",
       "Mettre cette liste {0} dans le FA d’E-Sys ? E-Sys le marque modifié ; enregistrez-le ou écrivez-le dans E-Sys comme d’habitude.",
       "Записать этот список {0} в FA E-Sys? E-Sys отметит его изменённым; сохраните или запишите его в E-Sys как обычно.",
       "Diese {0}-Liste ins FA von E-Sys übernehmen? E-Sys markiert es geändert; wie gewohnt in E-Sys speichern oder schreiben."],
    // ---------------------------------------------------------------- Vehicle Profile categories (data\fp_categories.tsv, English half)
    "Drive Type": ["구동 방식", "駆動方式", "驱动方式", "Tipo de tracción", "Type de transmission", "Тип привода", "Antriebsart"],
    "Dev Series": ["개발 시리즈", "開発シリーズ", "开发系列", "Serie de desarrollo", "Série de développement", "Серия разработки", "Entwicklungsbaureihe"],
    "Battery Capacity": ["배터리 용량", "バッテリー容量", "蓄电池容量", "Capacidad de la batería", "Capacité de la batterie", "Ёмкость АКБ", "Batteriekapazität"],
    "Body Style": ["차체 형태", "ボディ形状", "车身形式", "Tipo de carrocería", "Type de carrosserie", "Тип кузова", "Karosserieform"],
    "Service & Retrofit Words": ["서비스·개조 워드", "サービス・後付けワード", "服务与加装字", "Palabras de servicio y reequipamiento", "Mots service et post-équipement", "Сервисные слова и дооснащение", "Service- und Nachrüstworte"],
    "Country Package": ["국가 패키지", "国別パッケージ", "国家套件", "Paquete de país", "Pack pays", "Пакет страны", "Länderpaket"],
    "Steering Side": ["핸들 위치", "ハンドル位置", "转向位置", "Lado de la dirección", "Côté de direction", "Сторона руля", "Lenkungsseite"],
    "Development Words": ["개발 워드", "開発ワード", "开发字", "Palabras de desarrollo", "Mots de développement", "Слова разработки", "Entwicklungsworte"],
    "Factory SA Options": ["공장 SA 옵션", "工場 SA オプション", "工厂 SA 选装", "Opciones SA de fábrica", "Options SA d'usine", "Заводские опции SA", "Werks-SA-Optionen"],
    "Fuel & Powertrain Type": ["연료·파워트레인 종류", "燃料・パワートレイン種類", "燃料与动力总成类型", "Tipo de combustible y propulsión", "Type de carburant et de motorisation", "Тип топлива и силовой установки", "Kraftstoff- und Antriebsart"],
    "Engine Power Class": ["엔진 출력 등급", "エンジン出力クラス", "发动机功率等级", "Clase de potencia del motor", "Classe de puissance moteur", "Класс мощности двигателя", "Motorleistungsklasse"],
    "Engine Family & Code": ["엔진 계열·코드", "エンジン系列・コード", "发动机系列与代码", "Familia y código del motor", "Famille et code moteur", "Семейство и код двигателя", "Motorfamilie und -code"],
    "Market Region": ["시장 지역", "市場地域", "市场区域", "Región de mercado", "Région de marché", "Регион рынка", "Marktregion"],
    "Wheelbase Variant": ["휠베이스 사양", "ホイールベース仕様", "轴距版本", "Variante de batalla", "Variante d'empattement", "Вариант колёсной базы", "Radstandvariante"],
    "Platform Architecture": ["플랫폼 구조", "プラットフォーム構成", "平台架构", "Arquitectura de plataforma", "Architecture de plateforme", "Архитектура платформы", "Plattformarchitektur"],
    "Hybridization Type": ["하이브리드 방식", "ハイブリッド方式", "混合动力类型", "Tipo de hibridación", "Type d'hybridation", "Тип гибридизации", "Hybridisierungsart"],
    "Vehicle Diff": ["차량 추가 구분", "車両追加区分", "车辆附加区分", "Diferenciación del vehículo", "Différenciation du véhicule", "Доп. различие автомобиля", "Fahrzeugzusatzdifferenzierung"],
    "Assembly Plant Country": ["조립 공장 국가", "組立工場の国", "装配工厂国家", "País de la planta de montaje", "Pays de l'usine d'assemblage", "Страна сборочного завода", "Montageland"],
    "Maintenance & Special SA": ["정비·특수 SA", "整備・特別 SA", "保养与特殊 SA", "Mantenimiento y SA especial", "Entretien et SA spéciale", "Обслуживание и спец. SA", "Wartung und Sonder-SA"],
    "Electric Range Class": ["전기 주행거리 등급", "電動航続距離クラス", "电动续航等级", "Clase de autonomía eléctrica", "Classe d'autonomie électrique", "Класс запаса хода на электричестве", "Elektrische Reichweitenklasse"],
    "Engine Tech Update": ["엔진 기술 개선", "エンジン技術改良", "发动机技术更新", "Actualización técnica del motor", "Mise à jour technique moteur", "Техническое обновление двигателя", "Motorüberarbeitung"],
    "Lifecycle Impulse Status": ["모델 개선 단계", "モデルライフサイクル段階", "车型生命周期阶段", "Estado del ciclo de vida", "Statut du cycle de vie", "Этап жизненного цикла модели", "Modellpflegestand"],
    "M Division Classification": ["M 디비전 분류", "M ディビジョン分類", "M 部门分类", "Clasificación M Division", "Classification M Division", "Классификация M Division", "M-Division-Einstufung"],
    "Cylinder Count": ["실린더 수", "気筒数", "气缸数", "Número de cilindros", "Nombre de cylindres", "Число цилиндров", "Zylinderzahl"],
    "Engine Displacement": ["배기량", "排気量", "排量", "Cilindrada", "Cylindrée", "Рабочий объём", "Hubraum"],
    "Production Build Date": ["생산 날짜", "生産日", "生产日期", "Fecha de producción", "Date de production", "Дата производства", "Produktionsdatum"],
    "Title language:": ["설명 언어:", "タイトルの言語:", "标题语言：", "Idioma del título:", "Langue du titre :", "Язык названий:", "Sprache der Titel:"],
    "Apply options": ["옵션 적용", "オプションを適用", "应用选装", "Aplicar opciones", "Appliquer les options", "Применить опции", "Optionen anwenden"],
    "Applied to E-Sys's FA ({0} codes). Save it or write it in E-Sys as usual.": ["E-Sys의 FA에 적용했습니다 (코드 {0}개). 평소처럼 E-Sys에서 저장하거나 쓰세요.",
       "E-Sys の FA に適用しました（コード {0} 件）。いつも通り E-Sys で保存または書き込みしてください。", "已应用到 E-Sys 的 FA（{0} 个代码）。请照常在 E-Sys 中保存或写入。",
       "Aplicado al FA de E-Sys ({0} códigos). Guárdelo o escríbalo en E-Sys como siempre.", "Appliqué au FA d’E-Sys ({0} codes). Enregistrez-le ou écrivez-le dans E-Sys comme d’habitude.",
       "Применено к FA в E-Sys (кодов: {0}). Сохраните или запишите его в E-Sys как обычно.", "Auf das FA in E-Sys angewendet ({0} Codes). Wie gewohnt in E-Sys speichern oder schreiben."],
    "Apply failed: {0}": ["적용하지 못했습니다: {0}", "適用できませんでした: {0}", "应用失败：{0}", "No se pudo aplicar: {0}", "Échec de l’application : {0}", "Не удалось применить: {0}", "Anwenden fehlgeschlagen: {0}"],
    "Options: {0}": ["옵션: {0}", "オプション: {0}", "选装：{0}", "Opciones: {0}", "Options : {0}", "Опции: {0}", "Optionen: {0}"],
    // FA tree right-click item (agent.js)
    "{0}... add / remove": ["{0}... 추가 / 삭제", "{0}... 追加 / 削除", "{0}... 添加 / 移除", "{0}... añadir / quitar", "{0}... ajouter / retirer", "{0}... добавить / удалить", "{0}... hinzufügen / entfernen"],
    "Options... (right-click SALAPA-Element, HO-Wort or E-Wort)": ["옵션... (SALAPA-Element, HO-Wort, E-Wort에서 오른쪽 클릭)",
       "オプション...（SALAPA-Element、HO-Wort、E-Wort で右クリック）", "选装...（在 SALAPA-Element、HO-Wort 或 E-Wort 上右键）",
       "Opciones... (clic derecho en SALAPA-Element, HO-Wort o E-Wort)", "Options... (clic droit sur SALAPA-Element, HO-Wort ou E-Wort)",
       "Опции... (правый клик по SALAPA-Element, HO-Wort или E-Wort)", "Optionen... (Rechtsklick auf SALAPA-Element, HO-Wort oder E-Wort)"],
    "ESYS_OpenLauncher_Free: every code of this list, with this FA's ticked; tick to add, untick to remove":
      ["ESYS_OpenLauncher_Free: 이 목록의 모든 코드 (이 FA에 있는 것은 체크됨). 체크하면 추가, 풀면 삭제",
       "ESYS_OpenLauncher_Free：この一覧のすべてのコード（この FA にあるものはチェック済み）。チェックで追加、外すと削除",
       "ESYS_OpenLauncher_Free：此列表的所有代码（此 FA 已有的已勾选）；勾选添加，取消勾选移除",
       "ESYS_OpenLauncher_Free: todos los códigos de esta lista, con los del FA marcados; marque para añadir, desmarque para quitar",
       "ESYS_OpenLauncher_Free : tous les codes de cette liste, ceux du FA cochés ; cochez pour ajouter, décochez pour retirer",
       "ESYS_OpenLauncher_Free: все коды этого списка, коды из FA отмечены; отметьте, чтобы добавить, снимите, чтобы удалить",
       "ESYS_OpenLauncher_Free: alle Codes dieser Liste, die des FA angehakt; anhaken zum Hinzufügen, abhaken zum Entfernen"],
    "The FA tables aren't loaded (data\\fa): use Check for updates in ESYS_OpenLauncher_Free.":
      ["FA 표를 불러오지 못했습니다 (data\\fa). ESYS_OpenLauncher_Free에서 업데이트 확인을 하세요.",
       "FA 表が読み込まれていません (data\\fa)。ESYS_OpenLauncher_Free で更新を確認してください。",
       "FA 表格未加载（data\\fa）：请在 ESYS_OpenLauncher_Free 中检查更新。",
       "Las tablas FA no están cargadas (data\\fa): busque actualizaciones en ESYS_OpenLauncher_Free.",
       "Les tables FA ne sont pas chargées (data\\fa) : recherchez les mises à jour dans ESYS_OpenLauncher_Free.",
       "Таблицы FA не загружены (data\\fa): проверьте обновления в ESYS_OpenLauncher_Free.",
       "Die FA-Tabellen sind nicht geladen (data\\fa): in ESYS_OpenLauncher_Free nach Updates suchen."]
  };

  function trIn(lang, key, args) {
    var row = TEXT[key], i = LANGS.indexOf(String(lang || "").toLowerCase()), t = row && i >= 0 && row[i] ? row[i] : String(key);
    for (var a = 0; a < (args || []).length; a++) t = t.split("{" + a + "}").join(String(args[a]));
    return t;
  }
  function tr(key) { return trIn(LANG, key, Array.prototype.slice.call(arguments, 1)); }
  // tr in a language of its own (the Options window's title language): trL("de")("Key {0}", x)
  function trL(lang) { return function (key) { return trIn(lang, key, Array.prototype.slice.call(arguments, 1)); }; }

  // ---------------------------------------------------------------- put up again on a language change
  var bound = [];   // { c: component, slot, f }: one per component and slot, the latest text wins
  function bind(c, slot, f) {
    for (var i = 0; i < bound.length; i++) if (bound[i].c === c && bound[i].slot === slot) { bound[i].f = f; f(); return c; }
    bound.push({ c: c, slot: slot, f: f });
    f();
    return c;
  }
  // text(label, "Key {0}", arg) or text(label, function () { return tr(...) + ...; }): the text, now and after a change
  function textOf(key, args) {
    return typeof key === "function" ? function () { return String(key()); }
                                     : function () { return tr.apply(null, [key].concat(args)); };
  }
  function text(c, key) {
    var get = textOf(key, Array.prototype.slice.call(arguments, 2));
    return bind(c, "text", function () { c.setText(get()); });
  }
  function tip(c, key) {
    var get = textOf(key, Array.prototype.slice.call(arguments, 2));
    return bind(c, "tip", function () { c.setToolTipText(get()); });
  }
  // a titled border on c (created here)
  function title(c, key) {
    var b = Sw.BorderFactory.createTitledBorder(tr(key));
    c.setBorder(b);
    return bind(c, "title", function () { b.setTitle(tr(key)); c.repaint(); });
  }
  // a table's column headers (keys, or functions)
  function headers(table, keys) {
    return bind(table, "headers", function () {
      var cm = table.getColumnModel();
      for (var i = 0; i < keys.length && i < cm.getColumnCount(); i++)
        cm.getColumn(i).setHeaderValue(typeof keys[i] === "function" ? keys[i]() : keys[i] ? tr(keys[i]) : "");
      if (table.getTableHeader()) table.getTableHeader().repaint();
    });
  }
  // anything else (a table's cells, a re-run check): run now and after each change
  var lives = [];
  function live(fn) { lives.push(fn); fn(); }

  function launcherLanguage() {
    var cfgFile = System.getProperty("ocm.config");
    if (!cfgFile) return null;
    try {
      var f = new File(String(cfgFile));
      if (!f.isFile()) return null;
      var cfg = JSON.parse(String(new java.lang.String(java.nio.file.Files.readAllBytes(f.toPath()), "UTF-8")));
      return cfg && cfg.ui_language ? String(cfg.ui_language).toLowerCase() : null;
    } catch (e) { return null; }
  }
  function setLanguage(lang) {
    lang = String(lang || "").toLowerCase();
    if (!lang || lang === LANG || (lang !== "en" && LANGS.indexOf(lang) < 0)) return false;
    LANG = lang;
    log("E-Sys tools: language changed to " + lang);
    Sw.SwingUtilities.invokeLater(function () {
      bound.forEach(function (b) { try { b.f(); } catch (e) {} });
      lives.forEach(function (fn) { try { fn(); } catch (e) { log("E-Sys tools: language: " + e); } });
    });
    return true;
  }
  // ---------------------------------------------------------------- option titles (data\fa\titles_i18n.tsv.gz)
  // English title -> the same title in the 7 languages (translated for ESYS_OpenLauncher_Free; ISTA's own translations
  // are in its encrypted database). A title missing from the table stays English.
  var NAMES = { en: "English", ko: "한국어", ja: "日本語", zh: "中文", es: "Español", fr: "Français", ru: "Русский", de: "Deutsch" };
  var OPT = null;
  function dataDir() {
    if (api.dataDir) return new File(String(api.dataDir));
    var a = System.getProperty("ocm.agent");          // <launcher>\esys\agent.js -> <launcher>\data
    return a ? new File(new File(String(a)).getParentFile().getParentFile(), "data") : null;
  }
  function optTable() {
    if (OPT) return OPT;
    OPT = {};
    var d = dataDir(), f = d ? new File(new File(d, "fa"), "titles_i18n.tsv.gz") : null, r = null, n = 0;
    if (!f || !f.isFile()) { log("Option titles: no translations (" + f + ")"); return OPT; }
    try {
      r = new java.io.BufferedReader(new java.io.InputStreamReader(
            new java.util.zip.GZIPInputStream(new java.io.FileInputStream(f), 65536), "UTF-8"), 65536);
      var line;
      while ((line = r.readLine()) !== null) {
        var c = String(line).split("\t");
        if (c.length < 8 || c[0] === "en") continue;
        OPT[c[0]] = c.slice(1, 8); n++;
      }
      log("Option titles: " + n + " translated");
    } catch (e) { log("Option titles: " + e); }
    finally { try { if (r) r.close(); } catch (eC) {} }
    return OPT;
  }
  // the title in lang (default: the launcher's language)
  function optTitle(en, lang) {
    en = en == null ? "" : String(en);
    lang = String(lang || LANG).toLowerCase();
    if (!en || lang === "en") return en;
    var row = optTable()[en], i = LANGS.indexOf(lang);
    return row && i >= 0 && row[i] ? row[i] : en;
  }

  // a Vehicle Profile label in the launcher's language: "Antrieb / Drive Type (ANTR)" -> "Antrieb / 구동 방식 (ANTR)",
  // "SA248 Steering-wheel heating" -> "SA248 스티어링 휠 열선"; anything else as it is
  function fpLabel(s) {
    s = s == null ? "" : String(s);
    var m = /^(.+?) \/ (.+?) \(([^()]+)\)$/.exec(s);
    if (m && TEXT[m[2]]) return m[1] + " / " + tr(m[2]) + " (" + m[3] + ")";
    m = /^(SA[0-9A-Z]{3}) (.+)$/.exec(s);
    if (m) return m[1] + " " + optTitle(m[2]);
    return s;
  }

  var ticks = 0;
  function tick() { if (++ticks % 3 === 0) setLanguage(launcherLanguage()); }

  var I = { tr: tr, text: text, tip: tip, title: title, headers: headers, live: live, tick: tick,
            setLanguage: setLanguage, lang: function () { return LANG; }, has: function (k) { return !!TEXT[k]; }, _text: TEXT,
            optTitle: optTitle, fpLabel: fpLabel, trL: trL, languages: function () { return ["en"].concat(LANGS); }, languageName: function (l) { return NAMES[l] || l; } };
  System.getProperties().put("ocm.i18n", I);     // agent.js (FA tree right-click item) asks for its text here
  return I;
});
