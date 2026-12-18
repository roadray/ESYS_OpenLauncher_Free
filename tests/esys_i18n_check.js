// Run by tests/test_esys_i18n.py with Nashorn (headless): the DTC and FA Helper screens come up in the launcher's
// language and change with it. Arguments: <repo>. Prints "OK" or throws.
var System = java.lang.System, File = java.io.File, Sw = javax.swing;
var repo = new File(String(arguments[0]));
var esys = new File(repo, "esys"), data = new File(repo, "data");
var logs = [];
function log(s) { logs.push(String(s)); }
function check(cond, what) { if (!cond) throw "check failed: " + what; }

var I = load(new File(esys, "i18n.js").getPath())({ log: log, uiLanguage: "ko", dataDir: data });
// option titles (data\fa\titles_i18n.tsv.gz): the launcher's language, or one asked for; English when not there
check(I.optTitle("Steering-wheel heating") === "스티어링 휠 열선", "option title in Korean: " + I.optTitle("Steering-wheel heating"));
check(I.optTitle("Steering-wheel heating", "de") === "Lenkradheizung", "option title in German");
check(I.optTitle("Steering-wheel heating", "en") === "Steering-wheel heating", "option title in English");
check(I.optTitle("no such option title") === "no such option title", "unknown title stays");
check(I.fpLabel("Antrieb / Drive Type (ANTR)") === "Antrieb / 구동 방식 (ANTR)", "FP category: " + I.fpLabel("Antrieb / Drive Type (ANTR)"));
check(I.fpLabel("SA248 Steering-wheel heating") === "SA248 스티어링 휠 열선", "FP option: " + I.fpLabel("SA248 Steering-wheel heating"));
check(I.fpLabel("HO A105") === "HO A105", "other FP labels stay");
check(I.trL("de")("known for {0}", "G030") !== I.tr("known for {0}", "G030"), "text in a language of its own");
check(I.tr("Code") === "Code" && I.tr("I-Step") === "I-Step", "Code and I-Step stay English");
check(I.tr("Read faults") === "고장 읽기", "Korean text: " + I.tr("Read faults"));
check(I.tr("Reading {0} ({1} of {2})", "DME", 3, 9) === "DME 읽는 중 (9개 중 3)", "arguments: " + I.tr("Reading {0} ({1} of {2})", "DME", 3, 9));
check(I.tr("not in the table at all") === "not in the table at all", "English for an unknown text");
check(System.getProperties().get("ocm.i18n") === I, "agent.js finds the translator");

// every row has a text for each language, and the same {n} placeholders as its English key
function holes(s) { return (String(s).match(/\{\d\}/g) || []).sort().join(""); }
Object.keys(I._text).forEach(function (k) {
  var row = I._text[k];
  check(row.length === 7, "7 languages for " + k);
  row.forEach(function (t, i) { check(t && holes(t) === holes(k), "language " + i + " of " + k + ": " + t); });
});
["ko", "ja", "zh", "es", "fr", "ru", "de"].forEach(function (lang) {
  I.setLanguage(lang);
  ["Compare NCD", "Read faults", "Apply to E-Sys FA", "{0}... add / remove"].forEach(function (k) {
    check(I.tr(k) !== k, lang + " has " + k);
  });
});

function texts(c, out) {
  out = out || [];
  try { if (c.getText && c.getText()) out.push(String(c.getText())); } catch (e) {}
  try {
    var b = c.getBorder && c.getBorder();
    if (b && b.getTitle) out.push(String(b.getTitle()));
  } catch (e) {}
  if (c.getComponents) { var k = c.getComponents(); for (var i = 0; i < k.length; i++) texts(k[i], out); }
  return out;
}
function tables(c, out) {
  out = out || [];
  if (c instanceof Sw.JTable) out.push(c);
  if (c.getComponents) { var k = c.getComponents(); for (var i = 0; i < k.length; i++) tables(k[i], out); }
  return out;
}
function settle() { Sw.SwingUtilities.invokeAndWait(function () {}); }

I.setLanguage("ko"); settle();
var dtc = load(new File(esys, "dtc.js").getPath())({ log: log, cls: function () { return null; }, dataDir: data, i18n: I });
var fa = load(new File(esys, "fahelper.js").getPath())({ log: log, cls: function () { return null; }, dataDir: data, i18n: I,
                                                       esysVersion: "26.10.01", applyEnabled: true });
var dv = null, fv = null;
Sw.SwingUtilities.invokeAndWait(function () { dv = dtc.build(); fv = fa.build(); });

var t = texts(dv).join(" | ");
check(t.indexOf("고장 읽기") >= 0 && t.indexOf("게이트웨이") >= 0 && t.indexOf("정보 메모리도 지우기") >= 0, "DTC in Korean: " + t);
check(String(tables(dv)[0].getColumnModel().getColumn(2).getHeaderValue()) === "고장 코드", "DTC headers in Korean");
var f = texts(fv).join(" | ");
check(f.indexOf("FA / VO 도우미") >= 0 && f.indexOf("E-Sys에서 읽기") >= 0 && f.indexOf("형식키") >= 0, "FA Helper in Korean: " + f);
check(String(tables(fv)[0].getColumnModel().getColumn(2).getHeaderValue()) === "설명", "FA Helper headers in Korean");

// the launcher's language changes: the same screens, now in German
I.setLanguage("de"); settle();
t = texts(dv).join(" | ");
check(t.indexOf("Fehler lesen") >= 0 && t.indexOf("고장") < 0, "DTC in German: " + t);
check(String(tables(dv)[0].getColumnModel().getColumn(2).getHeaderValue()) === "Fehlercode", "DTC headers in German");
f = texts(fv).join(" | ");
check(f.indexOf("FA / VO-Helfer") >= 0 && f.indexOf("Aus E-Sys lesen") >= 0, "FA Helper in German: " + f);

// English: the keys themselves
I.setLanguage("en"); settle();
check(texts(dv).join(" | ").indexOf("Read faults") >= 0, "DTC in English");

// the checks speak the language of the moment
I.setLanguage("ko");
var r = fa.check({ series: "G020", tk: "", ym: "", sa: {}, ho: {}, e: {} });
check(r.items[0].text === "FA에 형식키가 없습니다.", "check in Korean: " + r.items[0].text);
print("OK");
