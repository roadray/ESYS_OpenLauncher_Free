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

  function build() {
    var MONO = new Awt.Font(Awt.Font.MONOSPACED, Awt.Font.PLAIN, 13);
    var root = new Sw.JPanel(new Awt.BorderLayout(0, 6));
    root.setBorder(Sw.BorderFactory.createEmptyBorder(4, 4, 4, 4));
    var state = { ncd: null, def: null, file: null, all: [], picks: [] };

    // --- top: NCD file
    var GBC = Awt.GridBagConstraints;
    function gbc(x, y, wx, fill) {
      var c = new GBC();
      c.gridx = x; c.gridy = y; c.weightx = wx; c.fill = fill || GBC.NONE;
      c.insets = new Awt.Insets(2, 4, 2, 4); c.anchor = GBC.WEST;
      return c;
    }
    var top = new Sw.JPanel(new Awt.GridBagLayout());
    top.setBorder(Sw.BorderFactory.createTitledBorder("FDL Cheat Address (ESYS_OpenLauncher_Free)"));
    var fileField = new Sw.JTextField();
    var bPick = new Sw.JButton("..."), bLoad = new Sw.JButton("Load");
    bPick.setToolTipText("Pick an NCD file");
    top.add(new Sw.JLabel("NCD file:"), gbc(0, 0, 0));
    top.add(fileField, gbc(1, 0, 1, GBC.HORIZONTAL));
    top.add(bPick, gbc(2, 0, 0));
    top.add(bLoad, gbc(3, 0, 0, GBC.HORIZONTAL));
    var info = new Sw.JLabel("Pick the NCD of the ECU (CAFD_xxxxxxxx_xxx_xxx_xxx.ncd), then Load.");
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
    var search = new Sw.JTextField(), bSearch = new Sw.JButton("Search");
    var sRow = new Sw.JPanel(new Awt.BorderLayout(6, 0));
    sRow.setBorder(Sw.BorderFactory.createEmptyBorder(2, 4, 4, 4));
    sRow.add(new Sw.JLabel("Search for:"), Awt.BorderLayout.WEST);
    sRow.add(search, Awt.BorderLayout.CENTER);
    sRow.add(bSearch, Awt.BorderLayout.EAST);
    var bAdd = new Sw.JButton("Add  >");
    bAdd.setToolTipText("Add the selected functions (or double-click a function, or one of its values)");
    var left = new Sw.JPanel(new Awt.BorderLayout(0, 4));
    var lTitle = new Sw.JLabel("Functions of the CAFD");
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
    var RCOLS = ["Group", "Function", "Value"];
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
    var bRemove = new Sw.JButton("Remove"), bClearPicks = new Sw.JButton("Clear");
    bRemove.setToolTipText("Remove the selected functions");
    bClearPicks.setToolTipText("Remove every chosen function");
    var picked = new Sw.JPanel(new Awt.BorderLayout(0, 4));
    var pTitle = new Sw.JLabel("Chosen functions (pick each value in the Value column)");
    pTitle.setBorder(Sw.BorderFactory.createEmptyBorder(2, 4, 2, 4));
    picked.add(pTitle, Awt.BorderLayout.NORTH);
    picked.add(new Sw.JScrollPane(rTable), Awt.BorderLayout.CENTER);
    var pb = new Sw.JPanel(new Awt.FlowLayout(Awt.FlowLayout.RIGHT, 4, 0));
    pb.add(bRemove); pb.add(bClearPicks);
    picked.add(pb, Awt.BorderLayout.SOUTH);

    // --- right bottom: description / author / series and the XML output
    var desc = new Sw.JTextField("Enter cheat description here."), author = new Sw.JTextField("ESYS_OpenLauncher_Free"),
        series = new Sw.JTextField();
    var meta = new Sw.JPanel(new Awt.GridBagLayout());
    meta.add(new Sw.JLabel("Description:"), gbc(0, 0, 0));
    meta.add(desc, gbc(1, 0, 1, GBC.HORIZONTAL));
    meta.add(new Sw.JLabel("Author:"), gbc(0, 1, 0));
    meta.add(author, gbc(1, 1, 1, GBC.HORIZONTAL));
    meta.add(new Sw.JLabel("Series:"), gbc(0, 2, 0));
    meta.add(series, gbc(1, 2, 1, GBC.HORIZONTAL));
    var out = new Sw.JTextArea();
    out.setEditable(false);
    out.setFont(MONO);
    out.setTabSize(2);
    var bCopy = new Sw.JButton("Copy"), bSave = new Sw.JButton("Save XML...");
    bCopy.setToolTipText("Copy the XML to the clipboard");
    bSave.setToolTipText("Save as a cheat sheet file (the Cheat Sheet window reads it from your cheat sheet folder)");
    var output = new Sw.JPanel(new Awt.BorderLayout(0, 4));
    var oTitle = new Sw.JLabel("OUTPUT");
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
      if (q) info.setText(shown + " function(s) match \"" + search.getText() + "\".");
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
      fc.setFileFilter(new Sw.filechooser.FileNameExtensionFilter("NCD files (*.ncd)", "ncd"));
      if (fc.showOpenDialog(root) === Sw.JFileChooser.APPROVE_OPTION) {
        fileField.setText(fc.getSelectedFile().getPath());
        load();
      }
    }
    function load() {
      var f = new File(String(fileField.getText() || "").trim());
      if (!f.isFile()) { info.setText("Pick an NCD file first."); return; }
      bLoad.setEnabled(false);
      info.setText("Loading ...");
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
          if (err) { info.setText("Error: " + err); log("FDL Cheat Address error: " + err); return; }
          state.ncd = ncd; state.def = def; state.file = f; state.picks = [];
          state.all = functionsOf(ncd, def);
          applyFilter();
          rModel.fireTableDataChanged();
          refreshOutput();
          var title = (def && def.ecu ? def.ecu + " - " : "") + "CAFD_" + ncd.cid + "_" + ncd.ver;
          lTitle.setText("<html><b>" + title + "</b>  " + state.all.length + " functions</html>");
          info.setText(def ? "Open a group, select functions and press Add (or double-click a value), then pick their values on the right."
                           : "No definition for CAFD_" + ncd.cid + "_" + ncd.ver + ": check psdzdata (E-Sys) and try again.");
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
    var metaListener = new Sw.event.DocumentListener({
      insertUpdate: function () { refreshOutput(); }, removeUpdate: function () { refreshOutput(); },
      changedUpdate: function () { refreshOutput(); }
    });
    desc.getDocument().addDocumentListener(metaListener);
    author.getDocument().addDocumentListener(metaListener);
    series.getDocument().addDocumentListener(metaListener);
    bCopy.addActionListener(function () {
      if (!out.getText()) { info.setText("Nothing to copy: add functions first."); return; }
      Awt.Toolkit.getDefaultToolkit().getSystemClipboard().setContents(
        new Awt.datatransfer.StringSelection(out.getText()), null);
      info.setText("Copied the XML to the clipboard.");
    });
    bSave.addActionListener(function () {
      if (!out.getText() || !state.ncd) { info.setText("Nothing to save: add functions first."); return; }
      var dir = api.cheatDir ? new File(api.cheatDir) : (state.file ? state.file.getParentFile() : null);
      var name = "CAFD_" + state.ncd.cid + "_" + (String(desc.getText() || "cheat").replace(/[^A-Za-z0-9_-]+/g, "_")
                                                   .replace(/^_+|_+$/g, "").substring(0, 40) || "cheat") + ".xml";
      var fc = new Sw.JFileChooser(dir && dir.exists() ? dir : null);
      fc.setSelectedFile(new File(dir && dir.exists() ? dir : new File("."), name));
      fc.setFileFilter(new Sw.filechooser.FileNameExtensionFilter("Cheat sheet (*.xml)", "xml"));
      if (fc.showSaveDialog(root) !== Sw.JFileChooser.APPROVE_OPTION) return;
      var f = fc.getSelectedFile();
      if (!/\.xml$/i.test(String(f.getName()))) f = new File(f.getPath() + ".xml");
      try {
        var w = new java.io.OutputStreamWriter(new java.io.FileOutputStream(f), "UTF-8");
        try { w.write(sheetFile(String(out.getText()))); }
        finally { w.close(); }
        info.setText("Saved " + f);
        log("FDL Cheat Address: saved " + f);
      } catch (e) { info.setText("Could not save: " + e); }
    });
    return root;
  }

  return { build: build, buildXml: buildXml, functionsOf: functionsOf, sheetFile: sheetFile };
})
