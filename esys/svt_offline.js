// SVT Load without a vehicle: the "Load" of SVT Actual / SVT Target (Coding, TAL-Calculating, ...) opens an SVT file even
// when no vehicle is connected. Loaded by agent.js, only in an E-Sys started by OpenLauncher.
//
// Why: when an SVT file lacks ECU information (an SVT saved by another tool or an older E-Sys), E-Sys asks to update it
// (G248), opens the connection dialog, and without a connection doesn't open the file at all
// (SvtFileUtils.checkAndUpdateSvtFile -> fillEcuInfos). Here, with no vehicle connected, such a file is opened as it is:
// the same steps as E-Sys's SvtFileHandlingCompareController.open, without the vehicle update. E-Sys's other checks
// (bit5/bit6 entries, smart actuators) still run. The file isn't changed. With a vehicle connected, or for a file with
// complete ECU information, E-Sys's own Load runs unchanged.
//
// How: the Load button's action is E-Sys's FileHandlingSupport$OpenAction (file chooser -> openFile -> controller.open).
// Our listener runs that same action; only while it runs, and only with no vehicle connected, the file handling's
// controller is a stand-in that answers open(file) as above and passes everything else to E-Sys's controller.
(function (api) {
  var System = java.lang.System;
  var log = api.log;

  // Look classes up without initialising them: Class.forName(name) runs static initialisers, and E-Sys's Messages
  // then loads its texts before E-Sys has set its language (Esys.properties language=en), falling back to the German
  // base bundle for the whole session. Each class initialises itself when E-Sys (or a Load) first uses it.
  var LOADER = java.lang.Thread.currentThread().getContextClassLoader() || java.lang.ClassLoader.getSystemClassLoader();
  function cls(name) { try { return java.lang.Class.forName(name, false, LOADER); } catch (e) { return null; } }
  var C = {
    support: cls("com.bmw.esys.gui.FileHandlingSupport"),
    openAction: cls("com.bmw.esys.gui.FileHandlingSupport$OpenAction"),
    iface: cls("com.bmw.esys.gui.IFileHandlingController"),
    dfh: cls("com.bmw.esys.gui.DefaultFileHandlingController"),
    svtFh: cls("com.bmw.esys.gui.svt.SvtCompareController$SvtFileHandlingCompareController"),
    utils: cls("com.bmw.esys.gui.svt.SvtFileUtils"),
    logic: cls("com.bmw.esys.domain.svt.SvtLogicExtended"),
    psdz: cls("com.bmw.esys.domain.psdz.PsdzConnection"),
    messages: cls("com.bmw.esys.gui.Messages"),
    ep: cls("com.bmw.esys.gui.commons.ExtensionPoint")
  };
  var File = java.io.File, Frame = java.awt.Frame;

  // Older E-Sys (3.x) check an SVT file against their own, older schema and refuse the whole file for one attribute
  // a newer E-Sys writes (pdxInfos programmingProtectionLevel: "corrupt or not of type XML" [C087]). JAXB itself skips
  // attributes it doesn't know, so without the schema such a file opens. Only the cached unmarshaller of E-Sys's SVT
  // reader is changed; once the main window is up (creating SvtLogic earlier could load E-Sys's texts too early).
  var svtRelaxed = false;
  function relaxSvtSchema() {
    if (svtRelaxed || !cls("com.bmw.esys.gui.control.EsysFrame")) return;
    var frame = null;
    try { frame = field(cls("com.bmw.esys.gui.control.EsysFrame"), "instance").get(null); } catch (eF) {}
    if (!frame || !frame.isShowing()) return;
    svtRelaxed = true;
    ["com.bmw.esys.domain.svt.SvtLogic", "com.bmw.esys.domain.svt.SvtLogicExtended"].forEach(function (n) {
      var c = cls(n);
      if (!c) return;
      try {
        var logic = c.getDeclaredConstructor().newInstance();
        var md = method(c, "getMarshallData").invoke(logic);
        var u = field(md.getClass(), "unmarshaller").get(md);
        if (u.getSchema() == null) return;
        u.setSchema(null);
        log("SVT files: " + c.getSimpleName() + " no longer refuses items of newer E-Sys versions");
      } catch (eR) { log("SVT files: schema stays on for " + n + ": " + eR); }
    });
  }

  function method(c, name, types) {
    while (c) {
      try { var m = c.getDeclaredMethod(name, Java.to(types || [], "java.lang.Class[]")); m.setAccessible(true); return m; }
      catch (e) { c = c.getSuperclass(); }
    }
    return null;
  }
  function field(c, name) {
    while (c) {
      try { var f = c.getDeclaredField(name); f.setAccessible(true); return f; } catch (e) { c = c.getSuperclass(); }
    }
    return null;
  }
  // Everything the offline open needs; if this E-Sys lacks any of it, E-Sys's own Load is left alone.
  var M = {}, F = {};
  if (Object.keys(C).every(function (k) { return C[k]; })) {
    M.isConnected = method(C.psdz, "isConnected");
    M.bit5 = method(C.utils, "removeBit5EntriesFromFile", [File.class, Frame.class]);
    M.bit6 = method(C.utils, "removeBit6EntriesFromFile", [File.class, Frame.class]);
    M.logicOpen = method(C.logic, "open", [File.class]);
    M.infoMissing = method(C.logic, "isSvtEcuInfoMissing");
    M.doOpen = method(C.dfh, "doOpen", [File.class]);
    M.buildModel = method(C.svtFh, "buildModel", [java.lang.Object.class]);
    M.showInView = method(C.svtFh, "showInView", [java.lang.Object.class]);
    M.setCurrentFile = method(C.dfh, "setCurrentFile", [File.class]);
    M.postOpen = method(C.dfh, "postOpen");
    M.postExecute = method(C.dfh, "postExecute", [java.lang.Object.class]);
    M.getString = method(C.messages, "getString", [java.lang.String.class]);
    M.getView = method(C.support, "getView");
    F.controller = field(C.support, "controller");
    F.handleActual = field(C.svtFh, "handleActual");
    F.supportOfAction = field(C.openAction, "this$0");
    F.epOpen = field(C.ep, "EP_PARAM_EXECUTE_OPEN");
  }
  // SVT Target kept in memory (E-Sys 25.x on): older versions have no such store, the open works without it
  var IN_MEMORY = cls("com.bmw.esys.gui.SvtTargetInMemory");
  // E-Sys 3.x also lacks the smart-actuator check and the "HW-IDs copied from SVT Actual" note: skipped there
  var OPT = {
    smac: C.utils ? method(C.utils, "areSmacValuesValid", [C.logic, Frame.class]) : null,
    copyHw: C.svtFh ? method(C.svtFh, "shouldCopyHwIdsFromSvtActual") : null,
    setCurrentDesc: C.dfh ? method(C.dfh, "setCurrentFileUsingDescription", [java.lang.String.class]) : null
  };
  var inMemorySet = IN_MEMORY ? method(IN_MEMORY, "setSvtTargetInMemoryAsFile", [File.class]) : null;
  var missing = Object.keys(C).filter(function (k) { return !C[k]; })
    .concat(Object.keys(M).filter(function (k) { return !M[k]; }))
    .concat(Object.keys(F).filter(function (k) { return !F[k]; }));
  if (missing.length || !Object.keys(M).length) {
    log("SVT offline load off: this E-Sys " + (System.getProperty("ocm.esysVersion") || "") + " lacks " + missing.join(", "));
    return { tick: function () { try { relaxSvtSchema(); } catch (eRx) {} } };
  }

  function call(m, obj, args) {
    try { return m.invoke(obj, Java.to(args || [], "java.lang.Object[]")); }
    catch (e) { throw (e instanceof java.lang.reflect.InvocationTargetException) ? e.getCause() : e; }
  }
  function connected() { try { return !!call(M.isConnected, null); } catch (e) { return true; } }

  // E-Sys's SvtFileHandlingCompareController.open(file), without SvtFileUtils.fillEcuInfos (the vehicle update).
  function openOffline(ctl, file, frame) {
    call(M.bit5, null, [file, frame]);
    call(M.bit6, null, [file, frame]);
    var logic = C.logic.getDeclaredConstructor().newInstance();
    call(M.logicOpen, logic, [file]);
    if (!call(M.infoMissing, logic)) { ctl.open(file); return; }         // complete: E-Sys's own open works offline
    if (OPT.smac && !call(OPT.smac, null, [logic, frame])) return;
    var model = call(M.doOpen, ctl, [file]);
    var cmp = call(M.buildModel, ctl, [model]);
    call(M.showInView, ctl, [cmp]);
    var actual = !!F.handleActual.get(ctl);
    if (!actual && OPT.copyHw && OPT.setCurrentDesc && call(OPT.copyHw, ctl))
      call(OPT.setCurrentDesc, ctl, [call(M.getString, null, ["SvtCompareController.svthwcopied"])]);
    else call(M.setCurrentFile, ctl, [file]);
    if (!actual && inMemorySet) call(inMemorySet, null, [file]);
    call(M.postOpen, ctl);
    call(M.postExecute, ctl, [F.epOpen.get(null)]);
    log("SVT offline load: opened " + file + " as SVT " + (actual ? "Actual" : "Target")
        + " without a vehicle (its ECU information is incomplete and wasn't updated)");
  }

  // A stand-in for E-Sys's controller while its Load action runs: open(file) offline, everything else to E-Sys's.
  function standIn(ctl, frame) {
    var handler = new java.lang.reflect.InvocationHandler({
      invoke: function (proxy, m, args) {
        var a = args ? Java.from(args) : [];
        if (String(m.getName()) === "open" && a.length === 1 && a[0] instanceof File) {
          try { openOffline(ctl, a[0], frame); }
          catch (eO) { log("SVT offline load: " + a[0] + " couldn't be opened: " + eO); throw eO; }
          return null;
        }
        // a method without arguments gets args == null: pass an empty array (Nashorn would pass [null] for null)
        try { return m.invoke(ctl, args || Java.to([], "java.lang.Object[]")); }
        catch (e) { throw (e instanceof java.lang.reflect.InvocationTargetException) ? e.getCause() : e; }
      }
    });
    return java.lang.reflect.Proxy.newProxyInstance(C.iface.getClassLoader(), Java.to([C.iface], "java.lang.Class[]"), handler);
  }

  // Our listener on the Load button (survives hot reloads: it calls through a System property to the current code).
  System.getProperties().put("ocm.svtOfflineLoad", function (action, ev) {
    var support = F.supportOfAction.get(action);
    var ctl = support ? F.controller.get(support) : null;
    var online = connected();
    log("SVT offline load: Load pressed (" + (online ? "vehicle connected: E-Sys's own Load"
        : ctl && C.svtFh.isInstance(ctl) ? "no vehicle: opens without the update" : "not an SVT compare controller") + ")");
    if (!ctl || !C.svtFh.isInstance(ctl) || online) { action.actionPerformed(ev); return; }
    var frame = null;
    try { frame = call(M.getView, support).getFrame(); } catch (eF) {}
    F.controller.set(support, standIn(ctl, frame));
    try { action.actionPerformed(ev); }
    finally { F.controller.set(support, ctl); }
  });

  // The button's action: E-Sys's own for everything (text, icon, enabled, listeners), ours only for the click.
  function mirror(action) {
    return new javax.swing.Action({
      getValue: function (k) { return action.getValue(k); },
      putValue: function (k, v) { action.putValue(k, v); },
      isEnabled: function () { return action.isEnabled(); },
      setEnabled: function (on) { action.setEnabled(on); },
      addPropertyChangeListener: function (l) { action.addPropertyChangeListener(l); },
      removePropertyChangeListener: function (l) { action.removePropertyChangeListener(l); },
      accept: function (sender) { return action.accept(sender); },
      actionPerformed: function (ev) {
        var f = System.getProperties().get("ocm.svtOfflineLoad");
        if (f) f(action, ev); else action.actionPerformed(ev);
      }
    });
  }

  // Find the Load buttons of SVT Actual / SVT Target and give them the mirror of E-Sys's action.
  function hookButton(b) {
    if (b.getClientProperty("ocm.svtOffline")) return;
    var action = b.getAction();
    if (!action || !C.openAction.isInstance(action)) return;
    var support = F.supportOfAction.get(action);
    var ctl = support ? F.controller.get(support) : null;
    if (!ctl || !C.svtFh.isInstance(ctl)) return;
    b.putClientProperty("ocm.svtOffline", action);
    // E-Sys sets the button's own text and icon after giving it the action ("Load", no icon; the action's own name is
    // "Open..." with a folder icon). setAction takes the action's: put the button's back.
    var look = { text: b.getText(), icon: b.getIcon(), tip: b.getToolTipText(), mn: b.getMnemonic(),
                 cmd: b.getActionCommand() };
    b.setAction(mirror(action));       // not removeActionListener(action): that does setAction(null) and empties the text
    b.setText(look.text); b.setIcon(look.icon); b.setToolTipText(look.tip); b.setMnemonic(look.mn);
    b.setActionCommand(look.cmd);
    log("SVT offline load: Load of SVT " + (F.handleActual.get(ctl) ? "Actual" : "Target") + " can open files without a vehicle");
  }
  function scan(c) {
    if (c instanceof javax.swing.AbstractButton) hookButton(c);
    if (c instanceof java.awt.Container) {
      var kids = c.getComponents();
      for (var i = 0; i < kids.length; i++) scan(kids[i]);
    }
  }

  var last = 0;
  log("SVT offline load on");
  return {
    tick: function () {
      try { relaxSvtSchema(); } catch (eRx) {}
      var now = System.currentTimeMillis();
      if (now - last < 2000) return;               // modules build their panels on first use: look again now and then
      last = now;
      var wins = java.awt.Window.getWindows();
      for (var i = 0; i < wins.length; i++) if (wins[i].isShowing()) scan(wins[i]);
    },
    openOffline: openOffline, standIn: standIn, mirror: mirror     // test hooks
  };
})
