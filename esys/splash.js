// ESYS_OpenLauncher_Free: E-Sys's start screen when ESYS_OpenLauncher_Free starts E-Sys (loaded first by bootstrap.js).
//
// Java shows the launcher's still picture (-splash, made here on an earlier start) the moment the JVM is up; this
// script puts the same picture, animated, in its place and closes Java's splash. With no splash screen E-Sys's
// Framework.main skips its own drawing (version, status text, progress bar), so nothing is painted over ours.
// The window fades out once E-Sys's main window is showing. E-Sys started any other way never runs this.
(function () {
  var System = java.lang.System, Awt = java.awt, Sw = javax.swing, File = java.io.File;
  var DESIGN = "3";                         // bump when the picture changes: the launcher looks for this name
  var W = 560, H = 315;
  // same picture as the launcher's start screen (ocm/appicon.py show_splash)
  var BLUE = new Awt.Color(0x2F, 0x7B, 0xFF), BLUE_SOFT = new Awt.Color(0x7F, 0xB0, 0xFF);
  var BG = new Awt.Color(0x0F, 0x12, 0x18), CHECK = new Awt.Color(0x15, 0x1A, 0x22), TEXT = new Awt.Color(0xEE, 0xF2, 0xF8),
      MUTED = new Awt.Color(0xA3, 0xAD, 0xBC), FAINT = new Awt.Color(0x69, 0x75, 0x86), TRACK = new Awt.Color(0x1C, 0x23, 0x30),
      EDGE = new Awt.Color(0x26, 0x30, 0x42), STRIPE_BLUE = new Awt.Color(47, 123, 255, 224), STRIPE_GRAY = new Awt.Color(86, 98, 122, 191);
  var checkPaint = (function () {
    var tile = new Awt.image.BufferedImage(8, 8, Awt.image.BufferedImage.TYPE_INT_RGB), tg = tile.createGraphics();
    tg.setColor(BG); tg.fillRect(0, 0, 8, 8); tg.setColor(CHECK); tg.fillRect(0, 0, 4, 4); tg.fillRect(4, 4, 4, 4); tg.dispose();
    return new Awt.TexturePaint(tile, new Awt.geom.Rectangle2D.Double(0, 0, 8, 8));
  })();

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

  function stripe(g, pts, dx, color) {
    var path = new Awt.geom.Path2D.Double();
    path.moveTo(pts[0] - dx, pts[1]);
    for (var i = 2; i < pts.length; i += 2) path.lineTo(pts[i] - dx, pts[i + 1]);
    path.closePath();
    g.setColor(color); g.fill(path);
  }
  function centred(g, s, cx, y) { text(g, s, cx - g.getFontMetrics().stringWidth(s) / 2, y); }

  // one frame at t seconds; still = the picture Java shows before this script runs (no moving parts)
  function paint(g, t, still) {
    hints(g);
    g.setPaint(checkPaint); g.fillRect(0, 0, W, H);
    // two stripes leaning forward behind the mark, sliding in from the left
    var slide = still ? 0 : Math.pow(1 - Math.min(1, t / 0.55), 3) * 60;
    stripe(g, [170, 200, 225, 36, 265, 36, 210, 200], slide, STRIPE_BLUE);
    stripe(g, [228, 200, 283, 36, 301, 36, 246, 200], slide, STRIPE_GRAY);
    var s = 104;
    if (logo) g.drawImage(logo, 336 - s / 2, 118 - s / 2, s, s, null);
    // name, version, what's going on
    var mid = W / 2;
    g.setColor(TEXT); g.setFont(new Awt.Font("Segoe UI", Awt.Font.BOLD, 24));
    centred(g, "E-Sys" + (esysVersion ? " " + esysVersion : ""), mid, 234);
    g.setColor(BLUE_SOFT); g.setFont(new Awt.Font("Segoe UI", Awt.Font.PLAIN, 12));
    centred(g, "ESYS_OpenLauncher_Free", mid, 254);
    // progress line: a light gliding along a thin track
    var bx = mid - 120, by = 266, bw = 240;
    g.setColor(TRACK); g.fill(new Awt.geom.RoundRectangle2D.Double(bx, by, bw, 3, 3, 3));
    if (!still) {
      var p = (t * 0.45) % 1, lw = bw * 0.3, lx = bx + (bw + lw) * p - lw;
      var clip = g.getClip();
      g.clipRect(bx, by - 1, bw, 5);
      g.setPaint(new Awt.LinearGradientPaint(lx, 0, lx + lw, 0, floats([0, 0.5, 1]),
                 Java.to([new Awt.Color(47, 123, 255, 0), BLUE, new Awt.Color(47, 123, 255, 0)], "java.awt.Color[]")));
      g.fillRect(Math.floor(lx), by, Math.ceil(lw), 3);
      g.setClip(clip);
    }
    g.setColor(MUTED); g.setFont(new Awt.Font(uiFont, Awt.Font.PLAIN, 12));
    // (not on the shipped picture, which has no E-Sys version and serves every launcher language)
    if (!still || esysVersion) centred(g, steps[still ? 0 : Math.min(steps.length - 1, Math.floor(t / 4))], mid, 286);
    g.setColor(FAINT); g.setFont(new Awt.Font("Segoe UI", Awt.Font.PLAIN, 10));
    centred(g, "Copyright(C) ESYS_OpenLauncher_Free, powered by Edward", mid, H - 10);
    g.setColor(EDGE); g.drawRect(0, 0, W - 1, H - 1);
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
