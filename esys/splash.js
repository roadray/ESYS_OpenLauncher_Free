// ESYS_OpenLauncher_Free: E-Sys's start screen when ESYS_OpenLauncher_Free starts E-Sys (loaded first by bootstrap.js).
//
// Java shows the launcher's still picture (-splash, made here on an earlier start) the moment the JVM is up; this
// script puts the same picture, animated, in its place and closes Java's splash. With no splash screen E-Sys's
// Framework.main skips its own drawing (version, status text, progress bar), so nothing is painted over ours.
// The window fades out once E-Sys's main window is showing. E-Sys started any other way never runs this.
(function () {
  var System = java.lang.System, Awt = java.awt, Sw = javax.swing, File = java.io.File;
  var DESIGN = "2";                         // bump when the picture changes: the launcher looks for this name
  var W = 560, H = 315;
  var ORANGE = new Awt.Color(0xFF, 0x7A, 0x1A), ORANGE_SOFT = new Awt.Color(0xFF, 0x9A, 0x4D);
  var BG = new Awt.Color(0x0F, 0x10, 0x12), TEXT = new Awt.Color(0xF3, 0xF3, 0xF3), MUTED = new Awt.Color(0x8B, 0x8F, 0x96),
      FAINT = new Awt.Color(0x4A, 0x4D, 0x52), TRACK = new Awt.Color(255, 255, 255, 20);

  function note(msg) {
    try {
      var w = new java.io.FileWriter(String(System.getProperty("ocm.log")), true);
      w.write("[" + new java.text.SimpleDateFormat("yyyy-MM-dd HH:mm:ss.SSS").format(new java.util.Date()) + "] " + msg + "\r\n");
      w.close();
    } catch (e) {}
  }

  var agentFile = new File(String(System.getProperty("ocm.agent")));
  var root = agentFile.getAbsoluteFile().getParentFile().getParentFile();
  var logFile = new File(String(System.getProperty("ocm.log") || ""));
  var workspace = logFile.getParentFile() ? logFile.getParentFile().getParentFile() : null;
  var esysVersion = String(System.getProperty("ocm.esysVersion") || "");
  var lang = String(System.getProperty("ocm.uiLanguage") || "en");
  var STEPS = {
    ko: ["Java 시작 중", "E-Sys 구성 요소 불러오는 중", "E-Sys 설정 읽는 중", "E-Sys 창 여는 중"],
    de: ["Java wird gestartet", "E-Sys-Komponenten werden geladen", "E-Sys-Einstellungen werden gelesen", "E-Sys-Fenster wird geöffnet"],
    en: ["Starting Java", "Loading E-Sys components", "Reading E-Sys settings", "Opening the E-Sys window"]
  };
  var steps = STEPS[lang] || STEPS.en;
  var uiFont = lang === "ko" ? "Malgun Gothic" : "Segoe UI";

  var logo = null;
  [new File(root, "assets\\openlauncher.png"), workspace ? new File(workspace, "branding\\openlauncher.png") : null].some(function (f) {
    try { if (f && f.isFile()) logo = javax.imageio.ImageIO.read(f); } catch (e) {}
    return !!logo;
  });

  function hints(g) {
    g.setRenderingHint(Awt.RenderingHints.KEY_ANTIALIASING, Awt.RenderingHints.VALUE_ANTIALIAS_ON);
    g.setRenderingHint(Awt.RenderingHints.KEY_TEXT_ANTIALIASING, Awt.RenderingHints.VALUE_TEXT_ANTIALIAS_LCD_HRGB);
    g.setRenderingHint(Awt.RenderingHints.KEY_INTERPOLATION, Awt.RenderingHints.VALUE_INTERPOLATION_BICUBIC);
    g.setRenderingHint(Awt.RenderingHints.KEY_RENDERING, Awt.RenderingHints.VALUE_RENDER_QUALITY);
    g.setRenderingHint(Awt.RenderingHints.KEY_STROKE_CONTROL, Awt.RenderingHints.VALUE_STROKE_PURE);
  }
  function floats(a) { return Java.to(a, "float[]"); }
  // drawString named outright: with a fractional y Nashorn can't choose between its (int, int) and (float, float) forms
  function text(g, s, x, y) { g["drawString(java.lang.String,float,float)"](s, x, y); }

  // one frame at t seconds; still = the picture Java shows before this script runs (no moving parts)
  function paint(g, t, still) {
    hints(g);
    g.setColor(BG); g.fillRect(0, 0, W, H);
    // a soft orange light drifting behind the logo
    var gx = 92 + Math.cos(t * 0.5) * 30, gy = H / 2 - 8;
    g.setPaint(new Awt.RadialGradientPaint(gx, gy, 260, floats([0, 1]),
               Java.to([new Awt.Color(255, 122, 26, 34), new Awt.Color(255, 122, 26, 0)], "java.awt.Color[]")));
    g.fillRect(0, 0, W, H);
    // logo with a ring around it; the bright arc runs round it
    var cx = 92, cy = H / 2 - 8, r = 42;
    g.setStroke(new Awt.BasicStroke(3, Awt.BasicStroke.CAP_ROUND, Awt.BasicStroke.JOIN_ROUND));
    g.setColor(TRACK); g.drawOval(cx - r, cy - r, 2 * r, 2 * r);
    if (!still) {
      var start = -(t * 190) % 360, len = 70 + 40 * Math.sin(t * 1.7);
      g.setColor(ORANGE); g.draw(new Awt.geom.Arc2D.Double(cx - r, cy - r, 2 * r, 2 * r, start, len, Awt.geom.Arc2D.OPEN));
    }
    var s = still ? 52 : 52 * (1 + 0.02 * Math.sin(t * 2.2));
    if (logo) g.drawImage(logo, Math.round(cx - s / 2), Math.round(cy - s / 2), Math.round(s), Math.round(s), null);
    // name, version, what's going on
    g.setColor(TEXT); g.setFont(new Awt.Font("Segoe UI", Awt.Font.BOLD, 30)); text(g, "E-Sys", 160, H / 2 - 14);
    g.setColor(ORANGE_SOFT); g.setFont(new Awt.Font("Segoe UI", Awt.Font.PLAIN, 14));
    text(g, (esysVersion ? esysVersion + "  ·  " : "") + "ESYS_OpenLauncher_Free", 161, H / 2 + 10);
    g.setColor(MUTED); g.setFont(new Awt.Font(uiFont, Awt.Font.PLAIN, 12));
    // (not on the shipped picture, which has no E-Sys version and serves every launcher language)
    if (!still || esysVersion) text(g, steps[still ? 0 : Math.min(steps.length - 1, Math.floor(t / 4))], 161, H / 2 + 36);
    // progress line: a light gliding along a thin track
    var bx = 32, by = H - 42, bw = W - 64;
    g.setColor(TRACK); g.fill(new Awt.geom.RoundRectangle2D.Double(bx, by, bw, 3, 3, 3));
    if (!still) {
      var p = (t * 0.45) % 1, lw = bw * 0.28, lx = bx + (bw + lw) * p - lw;
      var clip = g.getClip();
      g.clipRect(bx, by - 1, bw, 5);
      g.setPaint(new Awt.LinearGradientPaint(lx, 0, lx + lw, 0, floats([0, 0.5, 1]),
                 Java.to([new Awt.Color(255, 122, 26, 0), ORANGE, new Awt.Color(255, 122, 26, 0)], "java.awt.Color[]")));
      g.fillRect(Math.floor(lx), by, Math.ceil(lw), 3);
      g.setClip(clip);
    }
    g.setColor(FAINT); g.setFont(new Awt.Font("Segoe UI", Awt.Font.PLAIN, 11));
    text(g, "Copyright(C) ESYS_OpenLauncher_Free, powered by Edward", 32, H - 16);
  }

  // the still picture for the launcher's -splash, one per design and E-Sys version
  function writeStill(out) {
    var im = new Awt.image.BufferedImage(W, H, Awt.image.BufferedImage.TYPE_INT_RGB), g = im.createGraphics();
    paint(g, 0, true); g.dispose();
    out.getAbsoluteFile().getParentFile().mkdirs();
    javax.imageio.ImageIO.write(im, "png", out);
  }
  function savePoster() {
    if (!workspace) return;
    var out = new File(workspace, "branding\\esys_splash_" + DESIGN + "_" + esysVersion.replace(/[^0-9A-Za-z.]/g, "") + ".png");
    if (!out.isFile()) writeStill(out);
  }
  // build step: the picture the launcher ships (assets\esys_splash_<DESIGN>.png, no E-Sys version) for a first start
  if (System.getProperty("ocm.splashRender")) { writeStill(new File(String(System.getProperty("ocm.splashRender")))); return; }

  var t0 = System.nanoTime(), win = null, timer = null, closing = false;
  var Canvas = Java.extend(Sw.JComponent, {
    paintComponent: function (g) {
      var g2 = g.create();
      try { paint(g2, (System.nanoTime() - t0) / 1e9, false); } finally { g2.dispose(); }
    }
  });
  function esysUp() {
    var fs = Awt.Frame.getFrames();
    for (var i = 0; i < fs.length; i++) {
      if (fs[i].isShowing() && /^(ESYS_OpenLauncher_Free )?E-Sys \d/.test(String(fs[i].getTitle() || ""))) return true;
    }
    return false;
  }
  function close(why) {
    if (closing || !win) return;
    closing = true;
    var a = 1.0, fade = new Sw.Timer(16, null);
    fade.addActionListener(function () {
      a -= 0.08;
      if (a <= 0) { fade.stop(); timer.stop(); win.dispose(); return; }
      try { win.setOpacity(a); } catch (e) { a = 0; }
    });
    fade.start();
    note("Start screen closed (" + why + ", " + Math.round((System.nanoTime() - t0) / 1e8) / 10 + " s)");
  }

  Sw.SwingUtilities.invokeAndWait(function () {
    win = new Sw.JWindow();
    win.setSize(W, H);
    win.setLocationRelativeTo(null);              // centred, where Java's splash is
    try { win.setShape(new Awt.geom.RoundRectangle2D.Double(0, 0, W, H, 14, 14)); } catch (e) {}
    win.setContentPane(new Canvas());
    win.setVisible(true);
    win.toFront();
    var ticks = 0;
    timer = new Sw.Timer(16, function () {
      win.getContentPane().repaint();
      if (++ticks % 12 === 0) {
        if (esysUp()) close("E-Sys window up");
        else if (ticks > 60 * 60 * 5) close("timed out");          // about 5 minutes
      }
    });
    timer.start();
  });
  // ours is up: Java's still picture goes, and E-Sys then finds no splash screen to draw on
  try { var js = Awt.SplashScreen.getSplashScreen(); if (js) js.close(); } catch (e) {}
  try { savePoster(); } catch (e) { note("Start screen: couldn't save the still picture: " + e); }
  System.getProperties().put("ocm.splashClose", function (why) { Sw.SwingUtilities.invokeLater(function () { close(why); }); });
})();
