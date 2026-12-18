#!/usr/bin/env python3
"""ESYS_OpenLauncher_Free (ESYS_OpenLauncher_Free): set your paths, build the definitions, start E-Sys with labels, or open
the BimmerCode Backup Editor. Start it with OpenLauncher.bat (or: pythonw openlauncher.py)."""
import datetime
import glob
import os
import queue
import subprocess
import sys
import threading
import time
import tkinter as tk
import webbrowser
from tkinter import filedialog, messagebox, ttk
from tkinter import font as tkfont

ROOT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(ROOT, "ocm"))
import config  # noqa: E402
import esys  # noqa: E402
from esys_targets import CHASSIS_TARGET, SERIES_CHASSIS, TARGET_CHASSIS, explain  # noqa: E402
import pipeline  # noqa: E402
import updater  # noqa: E402
import appicon  # noqa: E402
import ui_theme as ui  # noqa: E402
import i18n  # noqa: E402
import uninstall  # noqa: E402
import single_instance  # noqa: E402

i18n.set_language(config.load().get("ui_language", "ko"))
i18n.install()  # language is selected in Settings and shared with E-Sys tools

FIELDS = [  # key, label, kind, help
    ("esys_dir", "E-Sys folder", "dir", "contains E-Sys.bat, jre\\ and lib\\"),
    ("psdzdata_dir", "psdzdata folder", "dir", "empty = the one E-Sys is set up with"),
    ("series", "Main series", "series",
     "Your car's main series (F030 for an F82). Value labels and their option codes are worked out for it; names "
     "don't depend on it. Not the E-Sys target: see the lookup below"),
    ("context", "Reference vehicle", "context", "shortens value labels to what matters for this vehicle class"),
    ("esys_ui_scale", "E-Sys UI scale", "uiscale", "Auto follows Windows display scaling and monitor changes; choose a fixed scale only if needed"),
    ("esys_language", "E-Sys language", "esyslang", "E-Sys's menus and messages, for E-Sys started by ESYS_OpenLauncher_Free"),
    ("esys_theme", "E-Sys color theme", "esystheme",
     "E-Sys 26.x window colors; applied to the open E-Sys within a few seconds, no restart"),
    ("workspace", "Workspace", "dir", "DB, decrypted cache, definitions, logs (never committed)"),
    ("bimmercode_backups_dir", "BimmerCode backups", "dir", "optional: folder with your .cod (iOS) or .dat (Android) backups"),
    ("cheat_sheets_dir", "Cheat sheets", "dir", "optional: FDL cheat-sheet XMLs (imported locally only)"),
    ("ista_db", "ISTA DiagDocDb", "file", "optional: decrypted DiagDocDb .sqlite (option-code titles)"),
]


# Main series codes used in CAFD/FP metadata. The Settings field also accepts other codes.
MAIN_SERIES = (
    "G001", "G005", "G007", "G008", "G011", "G015", "G020", "G029", "G030", "G038", "G042", "G060",
    "G070", "J029", "U006", "F001", "F010", "F015", "F020", "F025", "F030", "F040", "F045", "F056",
    "I001", "I020",
)


def series_label(code):
    """'F001' -> 'F001 // F01, F02, F03, F04, F07, RR4, RR5, RR6': the vehicle series from psdzdata's type-key table
    (data\\fa, issue #15), written like E-Sys's Open Connection target list."""
    code = series_code(code)
    chassis = SERIES_CHASSIS.get(code)
    return f"{code} // {', '.join(chassis)}" if chassis else code


def series_code(text):
    """'F001 // F01, F02, ...' (or the older 'F030   F30 F31 ...') -> 'F001' (or whatever code was typed)."""
    return (text or "").strip().split(" ")[0].upper()


def series_choices():
    """Every main series psdzdata's tables know (Check for updates brings them), else the built-in list."""
    return list(SERIES_CHASSIS) or list(MAIN_SERIES)


DOCS_FILE = os.path.join(ROOT, "README.md")   # Help > Documentation opens the copy in the install folder

PAGES = {  # key: (nav button, title, subtitle)
    "home": ("⌂   Home", "Home", "Start E-Sys, build definitions, stay up to date"),
    "settings": ("⚙   Settings", "Settings", "Paths and options, saved to config.json"),
    "activity": ("≡   Activity", "Activity", "Everything ESYS_OpenLauncher_Free did this session"),
}
VERSION = "v" + config.app_version() if config.app_version() else ""   # '' for a source checkout
pythonw = esys.pythonw

# Segoe Fluent Icons (Windows 11) / Segoe MDL2 Assets (Windows 10) glyphs; plain symbols if neither font is there
_ICON_GLYPHS = {"home": "\uE80F", "settings": "\uE713", "activity": "\uE81C", "download": "\uE896",
                "refresh": "\uE72C", "help": "\uE897", "folder": "\uE838", "play": "\uE768", "edit": "\uE70F"}
_ICON_PLAIN = {"home": "\u2302", "settings": "\u2699", "activity": "\u2261", "download": "\u2193",
               "refresh": "\u21bb", "help": "?", "folder": "\u25a4", "play": "\u25b6", "edit": "\u270e"}
ICON_FONT = None
ICONS = dict(_ICON_PLAIN)


def _pick_icon_font(root):
    global ICON_FONT, ICONS
    try:
        fams = set(tkfont.families(root))
    except tk.TclError:
        fams = set()
    for name in ("Segoe Fluent Icons", "Segoe MDL2 Assets"):
        if name in fams:
            ICON_FONT, ICONS = name, dict(_ICON_GLYPHS)
            return
    ICON_FONT, ICONS = None, dict(_ICON_PLAIN)


def installed_date(root=ROOT):
    """Return the install date recorded by the installer, or a clear fallback."""
    stamp = os.path.join(root, ".installed_at")
    try:
        with open(stamp, "r", encoding="ascii") as stream:
            raw = stream.read().strip()
        value = datetime.datetime.fromisoformat(raw.replace("Z", "+00:00"))
        return value.astimezone().strftime("%Y-%m-%d")
    except (OSError, ValueError):
        return "Not recorded"


class OpenLauncher(tk.Tk):
    def __init__(self):
        super().__init__()
        self.withdraw()
        self.title(f"ESYS_OpenLauncher_Free {VERSION}".strip())
        appicon.apply(self)
        self._startup_splash = appicon.show_splash(self)
        # 1120x780 where it fits; on a smaller screen, as big as the screen allows (the pages scroll)
        sw, sh = self.winfo_screenwidth(), self.winfo_screenheight()
        self.geometry(f"{min(1120, sw - 40)}x{min(780, sh - 90)}")
        self.minsize(min(980, sw - 40), min(480, sh - 90))
        self.cfg = config.load()
        self.f = ui.apply(self, self.cfg.get("ui_theme", "carbon"))
        _pick_icon_font(self)
        self.vars = {}
        self.busy = False
        self.q = queue.Queue()
        self._build()
        ui.dark_titlebar(self)
        ui.hide_titlebar(self)
        self.refresh_status()
        self.show_page("home")
        self._fit_home()
        self.after(100, self._drain)
        self.after(800, lambda: self.check_updates(silent=True))
        self.after(1200, lambda: self.check_launcher(silent=True, auto=False))
        self.after(1500, self.refresh_definitions)
        self.after(2500, self.refresh_shortcut_icons)

    # ---------------------------------------------------------------- layout
    def _fit_home(self):
        """Open tall enough that Home shows without its scrollbar, as far as the screen allows (the taskbar and
        title bar are left free); on a screen too short for it Home still scrolls."""
        try:
            self.update_idletasks()
            outer = self.pages["home"]
            canvas = [c for c in outer.winfo_children() if c.winfo_class() == "Canvas"][0]
            inner = canvas.winfo_children()[0]
            # everything around the page (title, progress slot, paddings) + what the page itself needs
            around = self.winfo_reqheight() - outer.winfo_reqheight()   # menu strip, title, paddings
            need = around + inner.winfo_reqheight() + 8
            sw, sh = self.winfo_screenwidth(), self.winfo_screenheight()
            top = sh - 90                                   # the start size's limit (taskbar + title bar)
            h = min(max(min(780, top), need), top)
            self.geometry(f"{min(1120, sw - 40)}x{h}")
        except (tk.TclError, IndexError, ValueError):
            pass

    def _build(self):
        C = ui.C
        self._build_menu()
        # icon rail ---------------------------------------------------------------
        rail = tk.Frame(self, bg=C["side"], width=68)
        rail.pack(side="left", fill="y")
        rail.pack_propagate(False)
        try:
            small = appicon.SMALL_PNG
            self._logo = tk.PhotoImage(file=small) if os.path.exists(small) else tk.PhotoImage(file=appicon.PNG).subsample(8)
            logo = tk.Label(rail, image=self._logo, bg=C["side"], bd=0)
            logo.pack(pady=(16, 18))
            ui.tooltip(logo, f"ESYS_OpenLauncher_Free {VERSION}".strip())
        except tk.TclError:
            pass
        self.nav, self.nav_bar = {}, {}
        for key, (text, _, _) in PAGES.items():
            item = tk.Frame(rail, bg=C["side"])
            item.pack(fill="x", pady=2)
            bar = tk.Frame(item, bg=C["side"], width=3)      # accent bar on the page that is shown
            bar.pack(side="left", fill="y")
            b = self._icon_button(item, ICONS[key], i18n.tr(PAGES[key][1]), lambda k=key: self.show_page(k),
                                  bg=C["side"], size=17, pad=(14, 10))
            b.pack(side="left", fill="x", expand=True, padx=(0, 3))
            self.nav[key], self.nav_bar[key] = b, bar
        ver = tk.Label(rail, text=(VERSION or "dev"), bg=C["side"], fg=C["faint"], font=self.f["small"])
        ver.pack(side="bottom", pady=(0, 12))
        tk.Frame(self, bg=C["border"], width=1).pack(side="left", fill="y")

        # main area ---------------------------------------------------------------
        main = ttk.Frame(self, padding=(26, 14, 26, 14))
        main.pack(side="left", fill="both", expand=True)
        head = ttk.Frame(main)
        head.pack(fill="x")
        self.page_title = tk.StringVar()
        ttk.Label(head, textvariable=self.page_title, style="Title.TLabel").pack(side="left")
        self.page_sub = tk.StringVar()
        ttk.Label(head, textvariable=self.page_sub, style="Muted.TLabel").pack(side="left", padx=14, pady=(8, 0))
        # top-right icon buttons, like a desktop app's title area
        for glyph, tip, cmd in ((ICONS["help"], "Documentation", lambda: self.open_dir(DOCS_FILE)),
                                (ICONS["folder"], "Open workspace folder",
                                 lambda: self.open_dir(config.paths().workspace)),
                                (ICONS["refresh"], "Check for launcher update", self.check_launcher),
                                (ICONS["download"], "Check for updates", self.check_updates)):
            self._icon_button(head, glyph, i18n.tr(tip), cmd, bg=C["bg"], size=13,
                              pad=(9, 6)).pack(side="right", padx=(4, 0))
        slot = tk.Frame(main, bg=ui.C["bg"], height=3)     # fixed-height slot: the bar shows only while busy
        slot.pack(fill="x", pady=(10, 12))
        slot.pack_propagate(False)
        self.progress = ttk.Progressbar(slot, mode="indeterminate", style="Busy.Horizontal.TProgressbar")
        self._progress_on = False
        # Home and Settings scroll when the window is too short for them (small laptop screens); Activity's log
        # scrolls on its own
        body = {k: (ttk.Frame(main) if k == "activity" else ui.scrollable(main)) for k in PAGES}
        self.pages = {k: getattr(f, "outer", f) for k, f in body.items()}
        self._build_activity(body["activity"])     # first: the other pages write to the log
        self._build_settings(body["settings"])
        self._build_home(body["home"])

    def _icon_button(self, parent, glyph, tip, command, bg, size=15, pad=(10, 8)):
        """A flat icon button (a Segoe icon-font glyph) with a hover colour and a tooltip."""
        C = ui.C
        b = tk.Label(parent, text=glyph, font=(ICON_FONT, size) if ICON_FONT else self.f["body"], bg=bg,
                     fg=C["muted"], padx=pad[0], pady=pad[1], cursor="hand2")
        b.on, b.base = False, bg

        def hover(inside):
            if not b.on:
                b.configure(fg=C["text"] if inside else C["muted"], bg=C["card"] if inside else b.base)

        b.bind("<Enter>", lambda e: hover(True))
        b.bind("<Leave>", lambda e: hover(False))
        b.bind("<Button-1>", lambda e: command())
        ui.tooltip(b, tip)
        return b

    def _build_menu(self):
        """Menu bar: the launcher's actions in one place, plus About and Uninstall."""
        bar = tk.Menu(self)
        m = tk.Menu(bar, tearoff=False)
        m.add_command(label="Start E-Sys", command=self.start_esys)
        m.add_command(label="BimmerCode Backup Editor", command=self.start_bc)
        m.add_separator()
        m.add_command(label="Open workspace folder", command=lambda: self.open_dir(config.paths().workspace))
        m.add_command(label="Open names folder", command=lambda: self.open_dir(config.NAMES))
        m.add_command(label="Open logs folder", command=lambda: self.open_dir(config.paths().logs))
        m.add_command(label="Open install folder", command=lambda: self.open_dir(ROOT))
        m.add_separator()
        m.add_command(label="Create desktop shortcut", command=self.make_shortcut)
        m.add_separator()
        m.add_command(label="Exit", command=self.destroy)
        bar.add_cascade(label="File", menu=m)
        m = tk.Menu(bar, tearoff=False)
        m.add_command(label="Build definitions", command=lambda: self.run_step("build"))
        m.add_command(label="Apply names", command=lambda: self.run_step("names"))
        m.add_command(label="Check contributions", command=lambda: self.run_step("check"))
        bar.add_cascade(label="Tools", menu=m)
        m = tk.Menu(bar, tearoff=False)
        m.add_command(label="Check for updates", command=self.check_updates)
        m.add_command(label="Check for launcher update", command=self.check_launcher)
        bar.add_cascade(label="Updates", menu=m)
        m = tk.Menu(bar, tearoff=False)
        for key in PAGES:
            m.add_command(label=PAGES[key][1], command=lambda k=key: self.show_page(k))
        bar.add_cascade(label="View", menu=m)
        m = tk.Menu(bar, tearoff=False)
        m.add_command(label="Documentation", command=lambda: self.open_dir(DOCS_FILE))
        m.add_separator()
        m.add_command(label="Uninstall ESYS_OpenLauncher_Free...", command=self.uninstall_clicked)
        m.add_separator()
        m.add_command(label="About ESYS_OpenLauncher_Free", command=self.show_about)
        bar.add_cascade(label="Help", menu=m)
        self.menubar = bar
        # a dark menu strip instead of Windows' white menu bar: each title opens the same menu as a popup
        C = ui.C
        strip = tk.Frame(self, bg=C["side"])
        strip.pack(side="top", fill="x")
        tk.Frame(self, bg=C["border"], height=1).pack(side="top", fill="x")
        for i in range(bar.index("end") + 1):
            menu = bar.nametowidget(bar.entrycget(i, "menu"))
            menu.configure(bg=C["card"], fg=C["text"], activebackground=C["accent"], activeforeground="#ffffff",
                           bd=0, relief="flat")
            lab = tk.Label(strip, text=bar.entrycget(i, "label"), bg=C["side"], fg=C["muted"], padx=12, pady=5,
                           font=self.f["small"], cursor="hand2")
            lab.pack(side="left")

            def open_menu(e, m=menu, w=lab):
                w.configure(bg=C["card"], fg=C["text"])
                try:
                    m.tk_popup(w.winfo_rootx(), w.winfo_rooty() + w.winfo_height())
                finally:
                    m.grab_release()
                    w.configure(bg=C["side"], fg=C["muted"])

            lab.bind("<Button-1>", open_menu)
            lab.bind("<Enter>", lambda e, w=lab: w.configure(fg=C["text"]))
            lab.bind("<Leave>", lambda e, w=lab: w.configure(fg=C["muted"]))
        # the window's own title bar is hidden (ui.hide_titlebar): this strip moves the window, and has its name and
        # the minimize / maximize / close buttons on the right
        def win_button(glyph, plain, tip, cmd, hot):
            b = tk.Label(strip, text=glyph if ICON_FONT else plain, font=(ICON_FONT, 9) if ICON_FONT else self.f["small"],
                         bg=C["side"], fg=C["muted"], padx=16, pady=7)
            b.pack(side="right")
            b.bind("<Enter>", lambda e: b.configure(bg=hot, fg="#ffffff"))
            b.bind("<Leave>", lambda e: b.configure(bg=C["side"], fg=C["muted"]))
            b.bind("<ButtonRelease-1>", lambda e: cmd())
            ui.tooltip(b, i18n.tr(tip))
            return b

        def toggle_max():
            self.state("normal" if self.state() == "zoomed" else "zoomed")

        win_button("\uE8BB", "\u2715", "Exit", self.destroy, "#c42b1c")
        win_button("\uE922", "\u25a1", "Maximize", toggle_max, C["card2"])
        win_button("\uE921", "\u2013", "Minimize", self.iconify, C["card2"])
        name = tk.Label(strip, text=f"ESYS_OpenLauncher_Free {VERSION}".strip(), bg=C["side"], fg=C["faint"],
                        font=self.f["small"])
        name.pack(side="right", padx=12)
        for w in (strip, name):
            w.bind("<Button-1>", lambda e: ui.start_move(self))
            w.bind("<Double-Button-1>", lambda e: toggle_max())

    def show_about(self):
        t = i18n.tr
        messagebox.showinfo(t("About ESYS_OpenLauncher_Free"),
                            f"ESYS_OpenLauncher_Free\n{t('Free, open-source launcher for BMW E-Sys.')}\n\n"
                            f"{t('Version')}: {VERSION or t('source checkout')}\n{t('Install folder')}: {ROOT}")

    def uninstall_clicked(self):
        """Help > Uninstall: after the user confirms, ESYS_OpenLauncher_Free closes and a helper deletes the install
        folder (settings, names, definitions, logs, workspace) and its Desktop / Start menu shortcuts."""
        t, title = i18n.tr, i18n.tr("Uninstall")
        why = uninstall.check(ROOT)
        if why == "git":
            messagebox.showinfo(title, t("This is a git clone (a source checkout), not an installed copy: delete the "
                                         "folder yourself if you don't need it.") + f"\n\n{ROOT}")
            return
        if why:
            messagebox.showerror(title, t("This folder doesn't look like an ESYS_OpenLauncher_Free install, so nothing "
                                          "was deleted:") + f"\n\n{ROOT}")
            return
        if self.busy or esys_running():
            messagebox.showwarning(title, t("Close E-Sys first: it is using files in the install folder."))
            return
        lnks = uninstall.shortcuts(ROOT)
        lines = [t("Uninstall ESYS_OpenLauncher_Free and delete everything it installed?"), "",
                 t("This deletes:"), f"  • {t('the install folder, with your settings, names (my_names.tsv), definitions, logs and workspace')}",
                 f"     {ROOT}"]
        if lnks:
            lines.append(f"  • {t('the Desktop and Start menu shortcuts')}")
        ws = config.paths().workspace
        if ws and not uninstall.inside(ws, ROOT):
            lines += ["", t("Your workspace is outside the install folder and is kept:"), f"     {ws}"]
        lines += ["", t("Kept: E-Sys, psdzdata, Python, E-Sys's FA / SVT backups and your BimmerCode backups."), "",
                  t("This can't be undone. ESYS_OpenLauncher_Free closes and the files are deleted.")]
        if not messagebox.askokcancel(title, "\n".join(lines), icon="warning", default="cancel"):
            return
        try:
            uninstall.start(ROOT, lnks, os.getpid(), "ESYS_OpenLauncher_Free",
                            t("ESYS_OpenLauncher_Free has been uninstalled."),
                            t("Some files couldn't be deleted (in use?). Delete this folder yourself:"))
        except OSError as e:
            messagebox.showerror(title, t("Uninstall couldn't start:") + f"\n{e}")
            return
        self.write("Uninstalling: ESYS_OpenLauncher_Free closes now.")
        self.destroy()

    def show_page(self, key):
        self.page_key = key                  # kept across a language switch
        for k, p in self.pages.items():
            p.pack_forget()
            on = k == key
            self.nav[k].on = on
            self.nav[k].configure(fg=ui.C["accent_hi"] if on else ui.C["muted"],
                                  bg=ui.C["card"] if on else ui.C["side"])
            self.nav_bar[k].configure(bg=ui.C["accent"] if on else ui.C["side"])
        self.pages[key].pack(fill="both", expand=True)
        _, title, sub = PAGES[key]
        self.page_title.set(title)
        self.page_sub.set(sub)

    def _build_home(self, page):
        # launch tiles: E-Sys and the BimmerCode Backup Editor, each a card with its version and a play button --
        tiles = ttk.Frame(page)
        tiles.pack(fill="x")
        tiles.columnconfigure(0, weight=3, uniform="tile")
        tiles.columnconfigure(1, weight=2, uniform="tile")
        hero = ui.card(tiles, padding=(20, 10))
        hero.outer.grid(row=0, column=0, sticky="nsew", padx=(0, 7))
        top = ttk.Frame(hero, style="Card.TFrame")
        top.pack(fill="x")
        ttk.Label(top, text="E-Sys", style="CardMuted.TLabel").pack(side="left")
        self.esys_info = tk.StringVar()
        ttk.Label(top, textvariable=self.esys_info, style="TileTag.TLabel").pack(side="right")
        self.tile_version = tk.StringVar(value="-")
        ttk.Label(hero, textvariable=self.tile_version, style="TileVer.TLabel").pack(anchor="w", pady=(2, 0))
        self.launch_sub = tk.StringVar(value="Launch E-Sys or BimmerCode Backup Editor")   # E-Sys version: refresh_status
        ttk.Label(hero, textvariable=self.launch_sub, style="CardMuted.TLabel").pack(anchor="w", pady=(0, 10))
        row = ttk.Frame(hero, style="Card.TFrame")
        row.pack(fill="x")
        self.btn_esys = ttk.Button(row, text="▶  Start E-Sys", style="Hero.TButton", command=self.start_esys)
        self.btn_esys.pack(side="left")
        self._build_launch_options(hero)

        bc = ui.card(tiles, padding=(20, 10))
        bc.outer.grid(row=0, column=1, sticky="nsew", padx=(7, 0))
        ttk.Label(bc, text="BimmerCode", style="CardMuted.TLabel").pack(anchor="w")
        ttk.Label(bc, text="Backup Editor", style="TileName.TLabel").pack(anchor="w", pady=(2, 0))
        bl = ttk.Label(bc, text="Edit a BimmerCode backup with readable names", style="CardMuted.TLabel",
                       justify="left")
        bl.pack(anchor="w", pady=(0, 10))
        ui.autowrap(bl, bc, reserve=lambda: 42)
        ttk.Button(bc, text="▶  Open", style="Accent.TButton", command=self.start_bc).pack(anchor="w")

        # status cards ------------------------------------------------------------
        stats = ttk.Frame(page)
        stats.pack(fill="x", pady=8)
        hidden = ttk.Label(page)                   # E-Sys's own card is the launch tile above
        self.stat = {"esys": (tk.StringVar(), tk.StringVar(), hidden)}
        for i, (key, title) in enumerate((("psdz", "PSDZDATA"), ("defs", "E-SYS LABELS"), ("db", "BACKUP EDITOR"))):
            c = ui.card(stats, padding=(16, 10))
            c.outer.grid(row=0, column=i, sticky="nsew", padx=(0 if i == 0 else 7, 0 if i == 2 else 7))
            stats.columnconfigure(i, weight=1, uniform="stat")
            tl = ttk.Label(c, text=title, style="CardMuted.TLabel", justify="left")
            tl.pack(anchor="w")
            ui.autowrap(tl, c, reserve=lambda: 34)
            v, d = tk.StringVar(), tk.StringVar()
            vl = ttk.Label(c, textvariable=v, style="Stat.TLabel", justify="left")
            vl.pack(anchor="w", pady=(2, 0))
            ui.autowrap(vl, c, reserve=lambda: 34)
            dl = ttk.Label(c, textvariable=d, style="StatOk.TLabel", justify="left")
            dl.pack(anchor="w")
            ui.autowrap(dl, c, reserve=lambda: 34)   # the card's padding (16 + 16) and border
            self.stat[key] = (v, d, dl)

        # definitions + updates ---------------------------------------------------
        cols = ttk.Frame(page)
        cols.pack(fill="x")
        cols.columnconfigure(0, weight=1, uniform="col")
        cols.columnconfigure(1, weight=1, uniform="col")
        d = ui.card(cols)
        d.outer.grid(row=0, column=0, sticky="nsew", padx=(0, 7))
        ttk.Label(d, text="Definitions", style="CardH.TLabel").pack(anchor="w", pady=(0, 4))
        self.btns = []
        for text, step, tip in (("Build definitions", "build", "Not needed: E-Sys and the BC Backup Editor build on demand"),
                                ("Apply names", "names", "After editing names"),
                                ("Check contributions", "check", "Before you contribute")):
            r = ttk.Frame(d, style="Card.TFrame")
            r.pack(fill="x", pady=3)
            w = ttk.Button(r, text=text, width=20, command=lambda s=step: self.run_step(s))
            w.pack(side="left")
            tl = ttk.Label(r, text=tip, style="CardMuted.TLabel", justify="left")
            tl.pack(side="left", padx=10)
            ui.autowrap(tl, r, reserve=lambda w=w: w.winfo_width() + 22)
            self.btns.append(w)

        u = ui.card(cols)
        u.outer.grid(row=0, column=1, sticky="nsew", padx=(7, 0))
        ttk.Label(u, text="Updates", style="CardH.TLabel").pack(anchor="w", pady=(0, 4))
        # each button has three states: "Check for updates" -> "Update now" | "... up to date"
        ttk.Label(u, text="DEFINITIONS (NAMES)", style="CardMuted.TLabel").pack(anchor="w")
        ur = ttk.Frame(u, style="Card.TFrame")
        ur.pack(fill="x", pady=(2, 4))
        self.btn_update = ttk.Button(ur, text="Check for updates", width=22, command=self.update_clicked)
        self.btn_update.pack(side="left")
        self.update_state = "check"
        self.update_label = tk.StringVar()
        # under the button, not beside it: beside it the date was cut off in a half-width card
        ul = ttk.Label(u, textvariable=self.update_label, style="CardMuted.TLabel", justify="left")
        ul.pack(anchor="w", after=ur, pady=(0, 6))
        ui.autowrap(ul, u, reserve=lambda: 34)
        self.show_versions(None)
        ttk.Label(u, text="LAUNCHER", style="CardMuted.TLabel").pack(anchor="w")
        lr = ttk.Frame(u, style="Card.TFrame")
        lr.pack(fill="x", pady=(2, 0))
        self.btn_launcher = ttk.Button(lr, text="Check for launcher update", width=22, command=self.launcher_clicked)
        self.btn_launcher.pack(side="left")
        # git clones only: move to origin/main even with local edits/commits (they are saved first)
        self.btn_force = ttk.Button(lr, text="Force update", style="Ghost.TButton", command=self.force_launcher_update)
        if updater.is_git_clone():
            self.btn_force.pack(side="left", padx=(6, 0))
        self.launcher_state = "check"
        self.launcher_new = None
        self.launcher_label = tk.StringVar()
        ll = ttk.Label(u, textvariable=self.launcher_label, style="CardMuted.TLabel", justify="left")
        ll.pack(anchor="w", pady=(6, 0))
        ui.autowrap(ll, u, reserve=lambda: 34)
        # v0 preview installs only: the way back to the stable release (Home has no "Try the preview" button)
        self.btn_stable = None
        if updater.is_preview():
            sr = lr
            if updater.is_git_clone():
                sr = ttk.Frame(u, style="Card.TFrame")
                sr.pack(fill="x", pady=(6, 0))
            self.btn_stable = ttk.Button(sr, text="Back to stable", style="Ghost.TButton", command=self.back_to_stable)
            self.btn_stable.pack(side="left", padx=(0 if sr is not lr else 6, 0))
            ui.tooltip(self.btn_stable, i18n.tr("You're on the v0 preview"))
        self.set_launcher_state("check")

        # folders + latest activity -----------------------------------------------
        fo = ui.card(page, padding=(16, 10))
        fo.outer.pack(fill="x", pady=(10, 0))
        for text, cmd in (("Workspace", lambda: self.open_dir(config.paths().workspace)),
                          ("Names", lambda: self.open_dir(config.NAMES)),
                          ("Logs", lambda: self.open_dir(config.paths().logs)),
                          ("Desktop shortcut", self.make_shortcut)):
            ttk.Button(fo, text=text, style="Ghost.TButton", command=cmd).pack(side="left", padx=(0, 6))
        # latest log line, shortened to the space left of the folder buttons (full text: Activity page)
        self.last_line = tk.StringVar(value="Ready.")
        self._last_full = "Ready."
        self._last_font = tkfont.Font(font=self.f["small"])
        self._last_box = ttk.Frame(fo, style="Card.TFrame")
        self._last_box.pack(side="left", fill="x", expand=True, padx=(12, 0))
        last = ttk.Label(self._last_box, textvariable=self.last_line, style="CardMuted.TLabel", cursor="hand2",
                         anchor="e")
        last.pack(fill="x")
        last.bind("<Button-1>", lambda e: self.show_page("activity"))
        self._last_box.bind("<Configure>", lambda e: self._fit_last())

    def _build_launch_options(self, parent):
        """Collapsible drop-down section for E-Sys launch options."""
        self.opt_vars = {k: tk.BooleanVar(value=esys.option(self.cfg, k)) for k in esys.OPTION_LABELS}
        row = ttk.Frame(parent, style="Card.TFrame")
        row.pack(fill="x", anchor="w", pady=(8, 0))
        self.opt_open = False
        self.opt_toggle = ttk.Button(row, text="▸  Launch options", style="Ghost.TButton",
                                     command=self._toggle_launch_options)
        head_row = ttk.Frame(row, style="Card.TFrame")
        head_row.pack(fill="x", anchor="w")
        self.opt_toggle.pack(in_=head_row, side="left")
        self.opt_toggle.lift(head_row)                 # created before head_row: keep it drawn above it
        self.opt_summary = ttk.Label(head_row, style="CardMuted.TLabel")
        self.opt_summary.pack(side="left", padx=(10, 0))
        self.opt_panel = ttk.Frame(row, style="Card.TFrame")
        panel_header = ttk.Frame(self.opt_panel, style="Card.TFrame")
        panel_header.pack(fill="x", pady=(8, 4))
        ttk.Button(panel_header, text="Turn all features on", style="Ghost.TButton",
                   command=self._all_options_on).pack(side="right")
        self.opt_checks = {}
        for key, label, help_text in esys.LAUNCH_OPTIONS:
            line = ttk.Frame(self.opt_panel, style="Card.TFrame")
            line.pack(fill="x", anchor="w", pady=2)
            check = ttk.Checkbutton(line, text=label, variable=self.opt_vars[key],
                                    onvalue=True, offvalue=False, style="Card.TCheckbutton",
                                    command=lambda k=key: self._set_option(k))
            check.pack(side="left", anchor="w")
            hl = ttk.Label(line, text=help_text, style="CardMuted.TLabel", justify="left")
            hl.pack(side="left", padx=(10, 0))
            ui.autowrap(hl, line, reserve=lambda c=check: c.winfo_width() + 12)
            self.opt_checks[key] = check
        clean_line = ttk.Frame(self.opt_panel, style="Card.TFrame")
        clean_line.pack(fill="x", anchor="w", pady=(4, 2))
        clean = ttk.Checkbutton(clean_line, text="Clean boot (troubleshooting)",
                                variable=self.opt_vars["launch_clean"], onvalue=True, offvalue=False,
                                style="Card.TCheckbutton",
                                command=lambda: self._set_option("launch_clean"))
        clean.pack(side="left", anchor="w")
        ttk.Label(clean_line, text="Start E-Sys.bat as-is, without launcher features",
                  style="CardMuted.TLabel").pack(side="left", padx=(10, 0))
        self.opt_checks["launch_clean"] = clean
        self._sync_options()

    def _toggle_launch_options(self):
        self.opt_open = not self.opt_open
        if self.opt_open:
            self.opt_panel.pack(fill="x", pady=(2, 0))
            self.opt_toggle.configure(text="▾  Launch options")
        else:
            self.opt_panel.pack_forget()
            self.opt_toggle.configure(text="▸  Launch options")

    def _all_options_on(self):
        for k, v in self.opt_vars.items():
            self.cfg[k] = k != "launch_clean"
            v.set(self.cfg[k])
        config.save(self.cfg)
        self._sync_options()
        self.write("Launch options: all features on (from the next E-Sys start)")

    def _set_option(self, key):
        self.cfg[key] = bool(self.opt_vars[key].get())
        config.save(self.cfg)
        self._sync_options()
        self.write(f"Launch option: {esys.OPTION_LABELS[key]} {'on' if self.cfg[key] else 'off'} "
                   "(from the next E-Sys start)")

    def _sync_options(self):
        """Disable dependent checkboxes and update the summary and Start button."""
        state = {k: bool(v.get()) for k, v in self.opt_vars.items()}
        clean = state["launch_clean"]
        for key, check in self.opt_checks.items():
            # Clean boot disables feature options, but must remain toggleable so the user can turn it off.
            dis = (clean and key != "launch_clean") or (key == "launch_on_demand" and not state["launch_labels"])
            check.state(["disabled"] if dis else ["!disabled"])
        off = esys.options_off(state)
        if clean:
            self.opt_summary.configure(text="Clean boot: E-Sys.bat as it is, no ESYS_OpenLauncher_Free features",
                                       style="StatWarn.TLabel")
        elif off:
            self.opt_summary.configure(text="Off: " + ", ".join(off), style="StatWarn.TLabel")
        else:
            self.opt_summary.configure(text="All features on", style="CardMuted.TLabel")
        self.btn_esys.configure(text="▶  Start E-Sys (clean boot)" if clean else "▶  Start E-Sys")

    def _build_settings(self, page):
        s = ui.card(page, padding=(22, 18))
        s.outer.pack(fill="x")
        ttk.Label(s, text="Paths", style="CardH.TLabel").grid(row=0, column=0, columnspan=3, sticky="w", pady=(0, 10))
        contexts = ["none"] + sorted(os.path.basename(p) for p in glob.glob(os.path.join(config.DATA, "contexts", "*.xml")))
        for i, (key, label, kind, hlp) in enumerate(FIELDS):
            r = 1 + i * 2
            ttk.Label(s, text=label, style="CardBold.TLabel").grid(row=r, column=0, sticky="w", padx=(0, 18))
            v = self.vars[key] = tk.StringVar(value=str(self.cfg.get(key) or ""))
            if kind == "context":
                w = ttk.Combobox(s, textvariable=v, values=contexts, state="readonly")
            elif kind == "series":            # editable: the list, or any other code typed in
                v.set(series_label(v.get()))
                w = ttk.Combobox(s, textvariable=v, values=[series_label(c) for c in series_choices()], height=16)

                def _fill_series(_e=None, v=v):      # a code typed in gets its vehicle series too: F001 -> F001 // F01, ...
                    v.set(series_label(v.get()))
                for ev in ("<<ComboboxSelected>>", "<FocusOut>", "<Return>"):
                    w.bind(ev, _fill_series, add="+")
            elif kind == "uiscale":           # the choices, or a number typed in
                v.set(esys.ui_scale_label(v.get()))
                w = ttk.Combobox(s, textvariable=v, values=[lbl for _, lbl in esys.UI_SCALES])
            elif kind == "esystheme":
                v.set(esys.esys_theme_label(v.get()))
                w = ttk.Combobox(s, textvariable=v, values=[lbl for _, lbl in esys.ESYS_THEMES],
                                 state="readonly", height=16)
                w.bind("<<ComboboxSelected>>", lambda _e: self.save(quiet=True))   # applied at once, like the launcher's
            elif kind == "esyslang":
                v.set(esys.esys_language_label(v.get()))
                w = ttk.Combobox(s, textvariable=v, values=[lbl for _, lbl in esys.ESYS_LANGUAGES],
                                 state="readonly")
            else:
                w = ttk.Entry(s, textvariable=v)
            w.grid(row=r, column=1, sticky="we")
            if kind in ("dir", "file"):
                ttk.Button(s, text="Browse", style="Ghost.TButton",
                           command=lambda k=key, t=kind: self.browse(k, t)).grid(row=r, column=2, padx=(8, 0))
            hl = ttk.Label(s, text=hlp[:1].upper() + hlp[1:], style="CardMuted.TLabel")
            hl.grid(row=r + 1, column=1, sticky="w", pady=(1, 8))
            hl.configure(justify="left")
            ui.autowrap(hl, w, reserve=lambda: 8)   # as wide as the field above it (column 1), which follows the window
            if key == "ista_db":              # live: decrypted (usable) or encrypted / not a DiagDocDb
                self.ista_status = hl
                v.trace_add("write", lambda *_: self._ista_status())
                self._ista_status()
        s.columnconfigure(1, weight=1)

        target = ui.card(page, padding=(22, 16))
        target.outer.pack(fill="x", pady=(14, 0))
        ttk.Label(target, text="Chassis lookup: main series and E-Sys connection target", style="CardH.TLabel"
                  ).pack(anchor="w", pady=(0, 4))
        intro = ttk.Label(target, text="BMW gives every chassis two codes that often look alike. The main series (setting "
                               "above) is what ESYS_OpenLauncher_Free works out value labels for. The E-Sys connection target is "
                               "what you select when connecting in E-Sys, the start of the car's I-step.",
                  style="CardMuted.TLabel", justify="left")
        ui.autowrap(intro, target, reserve=lambda: 48)
        intro.pack(anchor="w", pady=(0, 8))
        row = ttk.Frame(target, style="Card.TFrame")
        row.pack(fill="x")
        chassis = ttk.Combobox(row, values=list(CHASSIS_TARGET), state="readonly", width=12)
        chassis.pack(side="left")
        target_help = ttk.Label(row, text=("Choose your chassis code" if CHASSIS_TARGET else
                                           "No chassis list yet: Check for updates brings data\\fa"),
                                style="CardMuted.TLabel", justify="left")
        target_help.pack(side="left", padx=(12, 0))
        ui.autowrap(target_help, row, reserve=lambda: chassis.winfo_width() + 14)
        chassis.bind("<<ComboboxSelected>>",
                     lambda _: target_help.configure(text=explain(chassis.get())))


        o = ui.card(page, padding=(22, 16))
        o.outer.pack(fill="x", pady=(14, 0))
        ttk.Label(o, text="Appearance", style="CardH.TLabel").pack(anchor="w", pady=(0, 6))
        theme_row = ttk.Frame(o, style="Card.TFrame")
        theme_row.pack(fill="x", pady=(0, 12))
        ttk.Label(theme_row, text="Color theme", style="CardBold.TLabel").pack(side="left")
        self.theme_var = tk.StringVar(value=ui.THEME_NAMES.get(self.cfg.get("ui_theme", "carbon"), "Carbon"))
        theme_box = ttk.Combobox(theme_row, textvariable=self.theme_var, state="readonly", width=18,
                                 values=list(ui.THEME_NAMES.values()))
        theme_box.pack(side="left", padx=(14, 8))
        theme_box.bind("<<ComboboxSelected>>", self.change_theme)
        applies = ttk.Label(theme_row, text="Applies immediately and is saved automatically.",
                            style="CardMuted.TLabel", justify="left")
        applies.pack(side="left")
        ui.autowrap(applies, theme_row, reserve=lambda: theme_box.winfo_x() + theme_box.winfo_width() + 12)
        lang_row = ttk.Frame(o, style="Card.TFrame")
        lang_row.pack(fill="x", pady=(0, 10))
        ttk.Label(lang_row, text="UI language", style="CardBold.TLabel").pack(side="left")
        self.ui_language_var = tk.StringVar(value=i18n.SUPPORTED_LANGUAGES.get(self.cfg.get("ui_language", "ko"), "한국어"))
        lang_box = ttk.Combobox(lang_row, textvariable=self.ui_language_var, state="readonly",
                                width=18, values=list(i18n.SUPPORTED_LANGUAGES.values()))
        lang_box.pack(side="left", padx=(14, 8))
        lang_box.bind("<<ComboboxSelected>>", self.change_ui_language)
        ttk.Label(o, text="Options", style="CardH.TLabel").pack(anchor="w", pady=(0, 8))
        self.all_versions = tk.BooleanVar(value=bool(self.cfg.get("export_all_versions")))
        ttk.Checkbutton(o, text="Export every CAFD version (bigger; otherwise the newest 3 plus the versions in your "
                                "BimmerCode backups)", variable=self.all_versions,
                        style="Card.TCheckbutton").pack(anchor="w", pady=2)
        self.try_untested = tk.BooleanVar(value=bool(self.cfg.get("try_untested_esys")))
        ttk.Checkbutton(o, text="Try anyway: allow Cheat Sheet Apply on E-Sys versions ESYS_OpenLauncher_Free wasn't tested "
                                "with (tested: 25.x)", variable=self.try_untested,
                        style="Card.TCheckbutton").pack(anchor="w", pady=2)
        self.experimental17 = tk.BooleanVar(value=bool(self.cfg.get("experimental_java17")))
        ttk.Checkbutton(o, text="Experimental: E-Sys 26.x (Java 17)", variable=self.experimental17,
                        style="Card.TCheckbutton").pack(anchor="w", pady=2)
        exp_note = ttk.Label(o, text="Enables Java 17 support using OpenJDK standalone Nashorn. This is experimental; "
                          "verify coding changes in E-Sys before writing them to the vehicle.",
                  style="CardMuted.TLabel", justify="left")
        ui.autowrap(exp_note, o, reserve=lambda: 70)
        exp_note.pack(anchor="w", padx=(22, 0), pady=(0, 4))
        # under the options, not beside them: on a narrow window it would cut their text off
        ttk.Button(o, text="Save settings", style="Accent.TButton", command=self.save).pack(anchor="e", pady=(10, 0))

    def _build_activity(self, page):
        bar = ttk.Frame(page)
        bar.pack(fill="x", pady=(0, 8))
        ttk.Button(bar, text="Open logs folder", style="Ghost.TButton",
                   command=lambda: self.open_dir(config.paths().logs)).pack(side="right")
        ttk.Button(bar, text="Clear", style="Ghost.TButton",
                   command=lambda: self.log.delete("1.0", "end")).pack(side="right", padx=6)
        box = tk.Frame(page, bg=ui.C["border"])
        box.pack(fill="both", expand=True)
        inner = tk.Frame(box, bg=ui.C["log"])
        inner.pack(fill="both", expand=True, padx=1, pady=1)
        self.log = tk.Text(inner, wrap="none", bg=ui.C["log"], fg="#d6d6dd", insertbackground=ui.C["text"],
                           selectbackground=ui.C["accent"], relief="flat", bd=0, padx=12, pady=10,
                           font=self.f["mono"])
        self.log.tag_configure("err", foreground=ui.C["bad"])
        self.log.tag_configure("head", foreground=ui.C["accent_hi"])
        self.log.tag_configure("ok", foreground=ui.C["ok"])
        vs = ttk.Scrollbar(inner, orient="vertical", command=self.log.yview)
        hs = ttk.Scrollbar(inner, orient="horizontal", command=self.log.xview)
        self.log.configure(yscrollcommand=vs.set, xscrollcommand=hs.set)
        self.log.grid(row=0, column=0, sticky="nsew")
        vs.grid(row=0, column=1, sticky="ns")
        hs.grid(row=1, column=0, sticky="ew")
        inner.rowconfigure(0, weight=1)
        inner.columnconfigure(0, weight=1)

    # ---------------------------------------------------------------- settings
    def _ista_status(self):
        level, text = config.ista_db_status(self.vars["ista_db"].get())
        self.ista_status.configure(text=text, style={"ok": "StatOk.TLabel", "bad": "StatBad.TLabel"}.get(
            level, "CardMuted.TLabel"))

    def browse(self, key, kind):
        cur = self.vars[key].get()
        if kind == "dir":
            p = filedialog.askdirectory(initialdir=cur or None)
        else:
            p = filedialog.askopenfilename(initialdir=os.path.dirname(cur) if cur else None,
                                           filetypes=[("SQLite", "*.sqlite *.db"), ("All", "*.*")])
        if p:
            self.vars[key].set(os.path.normpath(p))

    def _selected_ui_language_code(self):
        """Resolve the combobox label even when Tk's i18n wrapper translated its display value."""
        label = (self.ui_language_var.get() or "").strip()
        for code, name in i18n.SUPPORTED_LANGUAGES.items():
            if label in {name, i18n.tr(name)}:
                return code
        return "ko"

    def change_ui_language(self, _event=None):
        """Track the pending choice; Save settings commits and applies it."""
        self._ui_language_selection_changed = (
            self._selected_ui_language_code() != self.cfg.get("ui_language", "ko")
        )

    def _switch_language(self, lang, quiet=False):
        self.apply_language(lang)
        if not quiet:
            self.write("Settings saved to config.json")
            self.write(i18n.tr("Language changed") + ": " + i18n.SUPPORTED_LANGUAGES.get(lang, lang) + ". "
                       + i18n.tr("E-Sys's Cheat Sheet window follows in a few seconds, no restart needed."))

    def apply_language(self, lang):
        """Switch the launcher's language without closing it: the window's widgets are made again (their texts are
        translated as they are made), on the same page, with the log, the update states and a running task kept."""
        i18n.set_language(lang)
        page = getattr(self, "page_key", "home")
        try:
            log = self.log.dump("1.0", "end-1c", text=True, tag=True)
        except (AttributeError, tk.TclError):
            log = []
        last = getattr(self, "_last_full", "")
        upd = getattr(self, "_update_args", None)
        lau = getattr(self, "_launcher_args", None)
        for w in list(self.winfo_children()):
            w.destroy()
        self.vars = {}
        self._build()
        ui.dark_titlebar(self)
        ui.hide_titlebar(self)
        tags = []
        for kind, value, _ in log:
            if kind == "tagon" and value != "sel":
                tags.append(value)
            elif kind == "tagoff" and value in tags:
                tags.remove(value)
            elif kind == "text":
                self.log.insert("end", value, tuple(tags))
        self.log.see("end")
        if last:
            self._last_full = last
            self._fit_last()
        if upd:
            self.set_update_state(*upd)
        if lau:
            self.set_launcher_state(*lau)
        if self.busy:
            self._lock(True)
        self.refresh_status()
        self.show_page(page)

    def change_theme(self, _event=None):
        label = self.theme_var.get()
        selected = next((key for key, name in ui.THEME_NAMES.items() if i18n.tr(name) == label), "dark")
        self.cfg["ui_theme"] = selected
        config.save(self.cfg)
        self.f = ui.apply(self, selected)
        ui.dark_titlebar(self)
        ui.hide_titlebar(self)
        if hasattr(self, "log"):
            self.log.tag_configure("head", foreground=ui.C["accent_hi"])
            self.log.tag_configure("ok", foreground=ui.C["ok"])
            self.log.tag_configure("err", foreground=ui.C["bad"])
        self.write(f"Appearance theme changed: {ui.THEME_NAMES[selected]}")

    def save(self, quiet=False):
        previous_ui_language = self.cfg.get("ui_language", "ko")
        selected_ui_language = self._selected_ui_language_code()
        for key, *_ in FIELDS:
            self.cfg[key] = self.vars[key].get().strip()
        self.cfg["series"] = series_code(self.cfg["series"]) or "G020"
        self.cfg["esys_ui_scale"] = esys.ui_scale_value(self.cfg["esys_ui_scale"])
        self.cfg["esys_language"] = esys.esys_language_value(self.cfg["esys_language"])
        self.cfg["esys_theme"] = esys.esys_theme_value(self.cfg["esys_theme"])
        self.cfg["export_all_versions"] = self.all_versions.get()
        self.cfg["try_untested_esys"] = self.try_untested.get()
        self.cfg["experimental_java17"] = self.experimental17.get()
        self.cfg["ui_language"] = selected_ui_language
        try:
            config.save(self.cfg)
        except (OSError, TypeError, ValueError) as exc:
            messagebox.showerror("Settings", "Could not save settings to config.json:\n" + str(exc))
            return
        self.cfg = config.load()
        self.vars["workspace"].set(self.cfg["workspace"])
        self.vars["series"].set(series_label(self.cfg["series"]))
        self.vars["esys_ui_scale"].set(esys.ui_scale_label(self.cfg["esys_ui_scale"]))
        self.vars["esys_language"].set(esys.esys_language_label(self.cfg["esys_language"]))
        self.vars["esys_theme"].set(esys.esys_theme_label(self.cfg["esys_theme"]))
        self.refresh_status()
        language_changed = selected_ui_language != previous_ui_language
        if language_changed:
            # in place, no restart: the window is rebuilt in the new language; E-Sys's Cheat Sheet window reads
            # ui_language from config.json and follows within a few seconds
            self.after(10, lambda: self._switch_language(selected_ui_language, quiet))
            return
        if not quiet:
            self.write("Settings saved to config.json")
            bad = config.ista_db_problem(self.cfg.get("ista_db"))
            if bad:
                self.write(f"ISTA DiagDocDb: {bad}. Builds use the shipped option titles instead.")
                messagebox.showwarning(
                    "ISTA DiagDocDb",
                    f"This file can't be used as the ISTA DiagDocDb:\n{self.cfg['ista_db']}\n\n{bad}.\n\n"
                    "It's optional: Build definitions uses the option titles that ship with ESYS_OpenLauncher_Free "
                    "instead. Clear the field if you don't have a decrypted copy.")

    def _set_stat(self, key, value, detail, level="ok"):
        v, d, dl = self.stat[key]
        v.set(value)
        d.set(detail)
        dl.configure(style={"ok": "StatOk.TLabel", "warn": "StatWarn.TLabel", "bad": "StatBad.TLabel",
                            "muted": "CardMuted.TLabel"}[level])

    def refresh_status(self):
        P = config.Paths(self.cfg)
        d = self.cfg.get("esys_dir") or ""
        esys_ok = os.path.exists(os.path.join(d, "lib", "esysGui.jar"))
        psdz_ok = bool(P.psdzdata) and os.path.isdir(os.path.join(P.psdzdata, "swe", "cafd"))
        n_defs = len(glob.glob(os.path.join(P.generated, "CAFD_*.xml")))
        ver = esys.esys_version(d) if esys_ok else ""
        self._set_stat("esys", ver or ("Found" if esys_ok else "Not found"),
                       os.path.basename(d.rstrip("\\/")) if esys_ok else "Set the E-Sys folder in Settings",
                       "ok" if esys_ok else "bad")
        self._set_stat("psdz", "Ready" if psdz_ok else "Not found",
                       (P.psdzdata or "-") if psdz_ok else "Check the psdzdata folder", "ok" if psdz_ok else "bad")
        # E-Sys labels: definitions are optional (built on demand when E-Sys opens a CAFD), so 0 isn't a problem
        if n_defs:
            self._set_stat("defs", f"{n_defs:,} CAFDs", "Others built on demand", "ok")
        else:
            self._set_stat("defs", "On demand", "Built as you open CAFDs", "ok")
        # the Backup Editor builds its own definitions from your backups' CAFD versions (bc_tool.ensure_defs)
        bc_cache = os.path.join(P.workspace, "cafd_cache", "backups")
        if os.path.exists(os.path.join(P.workspace, "cafd_defs_backups.sqlite")):
            n_cache = len(glob.glob(os.path.join(bc_cache, "cafd_*.xml.gz")))
            self._set_stat("db", "Ready", f"{n_cache:,} CAFD versions from your backups" if n_cache
                           else "Definitions built", "ok")
        else:
            self._set_stat("db", "On demand", "Built when you open it", "ok")
        self.esys_info.set(self.cfg.get("series", "") if esys_ok else "")
        self.tile_version.set(ver or ("E-Sys" if esys_ok else "Not found"))
        self.launch_sub.set(d if esys_ok else "Set the E-Sys folder in Settings")

    # ---------------------------------------------------------------- definition updates
    def show_versions(self, available):
        cur = updater.installed().get("version", "0")
        date_line = f"Last installed/updated: {installed_date()}"
        available_line = f"\nAvailable {available}" if available and available != cur else ""
        self.update_label.set(f"Installed\n{date_line}" + available_line)

    def set_update_state(self, state, available=None):
        self.update_state = state
        self._update_args = (state, available)   # shown again after a language switch
        self.btn_update.configure(text={"check": "Check for updates", "available": "Update now",
                                        "current": "Definitions up to date", "busy": "Working..."}[state])
        self.btn_update.state(["disabled"] if state == "busy" else ["!disabled"])
        self.show_versions(available)

    def update_clicked(self):
        if self.update_state == "available":
            self.do_update()
        else:  # "check" and "current" both (re)check
            self.check_updates()

    def check_updates(self, silent=False):
        if self.busy:
            return
        self.save(quiet=True)
        self.set_update_state("busy")

        def work():
            try:
                cur, new, avail = updater.check(self.cfg)
                self.q.put(lambda: self.set_update_state("available" if avail else "current", new))
                if not silent:
                    self.q.put(f"Definitions: installed {cur}, available {new}" + (" - update available" if avail else ""))
            except updater.UpdateError as e:
                self.q.put(lambda: self.set_update_state("check"))
                if not silent:
                    self.q.put(f"Update check: {e}")
        threading.Thread(target=work, daemon=True).start()

    def refresh_definitions(self):
        """First start after a launcher or definitions update (setup, Update launcher, git pull): apply the installed
        names to the definitions you already have, so nobody has to remember Apply names."""
        if self.busy or not pipeline.needs_refresh():
            return
        self._lock(True)
        self.write("Your definitions were made by another ESYS_OpenLauncher_Free or definitions version: applying the "
                   "installed names to them (Start E-Sys is available again when this is done)")

        def work():
            try:
                pipeline.refresh(self.q.put)
            except pipeline.StepFailed as e:
                self.q.put(f"FAILED: {e} (press Apply names to retry)")
            except Exception as e:  # noqa: BLE001
                self.q.put(f"FAILED: {type(e).__name__}: {e} (press Apply names to retry)")
            self.q.put(None)
        threading.Thread(target=work, daemon=True).start()

    def do_update(self):
        if self.busy:
            return
        changed = updater.local_changes()
        if changed and not messagebox.askyesno(
                "Update definitions", f"You changed or added {len(changed)} file(s) in names/definitions/data "
                                      f"(e.g. {changed[0]}).\nThey will be backed up to workspace\\backups and "
                                      "replaced by the published versions. Continue?"):
            return
        self._lock(True)
        self.set_update_state("busy")

        def work():
            try:
                if updater.update(self.cfg, self.q.put):
                    # definitions are never remade by themselves: without this they keep the names they were
                    # first made with (issue #7), also the ones E-Sys made on demand without a full build
                    pipeline.refresh(self.q.put)
                self.q.put(lambda: self.set_update_state("current", updater.installed().get("version")))
            except (updater.UpdateError, pipeline.StepFailed) as e:
                self.q.put(f"UPDATE FAILED: {e}")
                self.q.put(lambda: self.set_update_state("check"))
            except Exception as e:  # noqa: BLE001
                self.q.put(f"UPDATE FAILED: {type(e).__name__}: {e}")
                self.q.put(lambda: self.set_update_state("check"))
            self.q.put(None)
        threading.Thread(target=work, daemon=True).start()

    # ---------------------------------------------------------------- launcher updates
    def set_launcher_state(self, state, available=None, git=None):
        why = updater.launcher_blocker(self.cfg)
        if why:
            state = "blocked"
        self.launcher_state = state
        self._launcher_args = (state, available, git)   # shown again after a language switch
        if state == "available":
            self.launcher_new = available       # what "Update launcher" installs (a preview needs its tag)
        self.btn_launcher.configure(text={"check": "Check for launcher update", "available": "Update launcher",
                                          "current": "Launcher up to date", "busy": "Working...",
                                          "blocked": "Launcher updates off"}[state])
        self.btn_launcher.state(["disabled"] if state in ("busy", "blocked") else ["!disabled"])
        self.btn_force.state(["disabled"] if state in ("busy", "blocked") else ["!disabled"])
        if self.btn_stable is not None:
            self.btn_stable.state(["disabled"] if state in ("busy", "blocked") else ["!disabled"])
        if updater.is_git_clone():
            g = git or {}
            text = "Installed launcher: git clone" + (f", {g['branch']} @ {g['head']}" if g else "")
            if g:
                text += f"     origin/{g['target']} @ {g['latest']}" + (f" ({g['behind']} new commit(s))" if g["behind"] else "")
                local = [f"{g['dirty']} edited file(s)"] * bool(g["dirty"]) + [f"{g['ahead']} local commit(s)"] * bool(g["ahead"])
                if local:
                    text += f"     local: {', '.join(local)}"
        else:
            cur = updater.launcher_installed()
            text = (f"Installed launcher: {('v' + cur) if cur else 'source checkout'}"
                    + (f"     Available: {available}" if available and state == "available" else ""))
        if state == "available":
            text = "Launcher update available on GitHub. " + text
        self.launcher_label.set(text + (f"     ({why})" if why else ""))

    def launcher_clicked(self):
        if self.launcher_state == "available":
            self.do_launcher_update()
        else:
            self.check_launcher()

    def check_launcher(self, silent=False, auto=False):
        if updater.launcher_blocker(self.cfg):
            return
        self.set_launcher_state("busy")

        def work():
            try:
                if updater.is_git_clone():
                    g = updater.git_state()
                    avail = g["behind"] > 0
                    self.q.put(lambda: self.set_launcher_state("available" if avail else "current", git=g))
                    if not silent or avail:
                        self.q.put(f"Launcher (git clone): {g['branch']} @ {g['head']}, "
                                   f"origin/{g['target']} @ {g['latest']}"
                                   + (f" - {g['behind']} new commit(s)" if avail else ""))
                    if avail and auto:
                        self.q.put(lambda: self.auto_update_git_launcher(g))
                    return
                cur, new, avail = updater.launcher_check()
                self.q.put(lambda: self.set_launcher_state("available" if avail else "current", new))
                if not silent or avail:
                    self.q.put(f"Launcher: installed v{cur}, GitHub latest {new}"
                               + (" - update available" if avail else ""))
                if avail and auto:
                    self.q.put(lambda: self.auto_update_launcher(new))
            except (updater.UpdateError, OSError, subprocess.SubprocessError) as e:
                self.q.put(lambda: self.set_launcher_state("check"))
                if not silent:
                    self.q.put(f"Launcher update check: {e}")
        threading.Thread(target=work, daemon=True).start()

    def auto_update_git_launcher(self, state):
        """Auto-pull only a clean, correctly tracking clone; never overwrite local work."""
        if self.busy:
            self.write("Launcher update found; automatic installation is deferred until the current task finishes.")
            return
        if esys_running():
            self.write("Launcher update found; close E-Sys, then press Update launcher to install it safely.")
            return
        if state.get("dirty") or state.get("ahead") or state.get("branch") != state.get("target"):
            self.write("Launcher update found, but this git clone has local changes or is on another branch; "
                       "use Update launcher or Force update after reviewing the local work.")
            return
        self.write("A launcher update was found. Updating the clean git clone...")
        self._git_update(force=False)

    def auto_update_launcher(self, version):
        """Install a detected stable update automatically; defer safely if E-Sys is open."""
        if self.busy:
            self.write("Launcher update found; automatic installation is deferred until the current task finishes.")
            return
        if esys_running():
            self.write("Launcher update found; close E-Sys, then press Update launcher to install it safely.")
            return

        def work():
            try:
                changed = updater.local_changes()
                if changed:
                    bdir = updater.backup_local_changes(changed, "launcher-auto-update")
                    self.q.put(f"Backed up {len(changed)} edited shared file(s) to {bdir}")
                self.q.put("A launcher update was found. Installing the latest verified GitHub commit...")
                updater.launcher_update(self.cfg, self.q.put, version=version)
                self.q.put("Launcher update started; the installer will restart the launcher when finished.")
                self.q.put(lambda: self.after(300, self.destroy))
            except (updater.UpdateError, OSError, subprocess.SubprocessError) as e:
                self.q.put(f"LAUNCHER AUTO-UPDATE FAILED: {e}")
                self.q.put(lambda: self.set_launcher_state("available", version))
        threading.Thread(target=work, daemon=True).start()

    def _launcher_update_allowed(self, title):
        if self.busy:
            messagebox.showinfo(title, "Wait for the current task to finish first.")
            return False
        if esys_running():
            messagebox.showwarning(title, "Close E-Sys first: it runs ESYS_OpenLauncher_Free's files from this "
                                          "install, and the update replaces them.")
            return False
        return True

    def _git_update(self, force, target=None):
        """Pull (or force-move, or switch to target) the clone in the background, then restart ESYS_OpenLauncher_Free on the
        new code."""
        self.busy = True
        self.set_launcher_state("busy")

        def work():
            try:
                if updater.git_update(force, self.q.put, target=target):
                    self.q.put("Restarting ESYS_OpenLauncher_Free on the updated code...")
                    self.q.put(self.restart)
                    return
                self.q.put(lambda: self.set_launcher_state("current"))
            except (updater.UpdateError, OSError, subprocess.SubprocessError) as e:
                self.q.put(f"LAUNCHER UPDATE FAILED: {e}")
                if not force:
                    self.q.put("If the clone has local edits or commits, Force update saves them and updates anyway.")
                self.q.put(lambda: self.set_launcher_state("check"))
            self.q.put(None)
        threading.Thread(target=work, daemon=True).start()

    def restart(self):
        # the new launcher waits for this one to close (one launcher at a time, single_instance.py)
        env = dict(os.environ, **{single_instance.RESTART_ENV: "1"})
        subprocess.Popen([pythonw(), os.path.join(ROOT, "openlauncher.py")], cwd=ROOT, env=env)
        self.after(200, self.destroy)

    def force_launcher_update(self):
        if not self._launcher_update_allowed("Force update"):
            return
        if not messagebox.askyesno(
                "Force update", f"This moves the git clone in\n{ROOT}\nto origin/{updater.git_target()}, even if you changed files "
                                "or made commits. Nothing is lost:\n\n"
                                "  - uncommitted changes are saved to a git stash (git stash list)\n"
                                "  - local commits are saved to a branch named openlauncher-backup-<time>\n\n"
                                "Your workspace and config.json are not touched. Force update now?"):
            return
        self._git_update(force=True)

    def do_launcher_update(self):
        if not self._launcher_update_allowed("Update launcher"):
            return
        if updater.is_git_clone():
            self._git_update(force=False)
            return
        new = self.launcher_new
        target = (f"GitHub 최신 커밋 {new.split('@', 1)[1][:8]}" if isinstance(new, str) and "@" in new
                  else f"ESYS_OpenLauncher_Free v{new}" if new else "GitHub 최신 버전")
        self._install_release("Update launcher", target, "Update now?", version=new)

    def _install_release(self, title, what, question, version=None, extra=""):
        """Confirm, back up edited shared files, then run setup for this folder (latest release, or version)."""
        changed = updater.local_changes()
        note = (f"\n\nYou changed or added {len(changed)} file(s) in names/definitions/data (e.g. {changed[0]}); "
                "setup replaces those folders, so they are backed up to workspace\\backups first." if changed else "")
        if not messagebox.askyesno(
                title, f"ESYS_OpenLauncher_Free closes and {what} is installed into\n{ROOT}\n"
                       "Your workspace and settings are kept. ESYS_OpenLauncher_Free starts again when it's done."
                       + extra + note + "\n\n" + question):
            return
        try:
            if changed:
                bdir = updater.backup_local_changes(changed, "launcher-update")
                self.write(f"Backed up {len(changed)} edited file(s) to {bdir}")
            updater.launcher_update(self.cfg, self.write, version=version)
        except (updater.UpdateError, OSError) as e:
            messagebox.showerror(title, str(e))
            return
        self.after(300, self.destroy)

    def try_preview(self):
        """Updates > Try the preview (stable v0 installs): the newest v0 pre-release if it's newer than this
        version, or the v0-testing branch in a git clone."""
        title = "Try the preview"
        if not self._launcher_update_allowed(title):
            return
        back = "\n\nTo come back: Updates > Back to stable (installs the newest stable release)."
        if updater.is_git_clone():
            if messagebox.askyesno(
                    title, f"This switches the git clone in\n{ROOT}\nto the {updater.PREVIEW_BRANCH} branch (v0 "
                           "preview) and restarts ESYS_OpenLauncher_Free. Uncommitted changes are saved to a git stash and local "
                           "commits to a backup branch first. Your workspace and config.json are not touched."
                           + back + "\n\nSwitch now?"):
                self._git_update(force=True, target=updater.PREVIEW_BRANCH)
            return
        self.set_launcher_state("busy")

        def work():
            try:
                ver = updater.preview_latest()
            except updater.UpdateError as e:
                self.q.put(f"Looking for the preview: {e}")
                self.q.put(lambda: self.set_launcher_state("check"))
                return
            self.q.put(lambda: self.set_launcher_state("check"))
            cur = updater.launcher_installed()
            if not ver or (cur and updater.vtuple(ver) <= updater.vtuple(cur)):
                self.q.put(lambda: messagebox.showinfo(title, "There's no preview newer than this version right now. "
                                                              "Check again later."))
                return
            self.q.put(lambda: self._install_release(title, f"the ESYS_OpenLauncher_Free v{ver} preview",
                                                     "Install the preview now?", version=ver, extra=back))
        threading.Thread(target=work, daemon=True).start()

    def back_to_stable(self):
        """Updates > Back to stable (v0 preview only): the newest v0 release, or
        the main branch in a clone."""
        title = "Back to stable"
        if not self._launcher_update_allowed(title):
            return
        if updater.is_git_clone():
            if messagebox.askyesno(
                    title, f"This switches the git clone in\n{ROOT}\nback to the {updater.GIT_BRANCH} branch (stable "
                           "launcher) and restarts ESYS_OpenLauncher_Free. Uncommitted changes are saved to a git stash and local "
                           "commits to a backup branch first. Your workspace and config.json are not touched."
                           "\n\nSwitch now?"):
                self._git_update(force=True, target=updater.GIT_BRANCH)
            return
        self.set_launcher_state("busy")

        def work():
            try:
                ver = updater.stable_target()
            except updater.UpdateError as e:
                self.q.put(f"Looking for the stable release: {e}")
                self.q.put(lambda: self.set_launcher_state("check"))
                return
            self.q.put(lambda: self.set_launcher_state("check"))
            if not ver:
                self.q.put(lambda: messagebox.showinfo(title, "No stable release was found. Check again later."))
                return
            self.q.put(lambda: self._install_release(title, f"ESYS_OpenLauncher_Free v{ver}", "Go back to stable now?",
                                                     version=ver))
        threading.Thread(target=work, daemon=True).start()

    # ---------------------------------------------------------------- actions
    def _lock(self, busy):
        """Mark a background task as running (or finished): the task buttons and Start E-Sys follow."""
        self.busy = busy
        for w in self.btns + [self.btn_esys]:
            w.state(["disabled" if busy else "!disabled"])

    def write(self, line):
        up = line.lstrip().upper()
        tag = ("err" if up.startswith(("FAILED", "UPDATE FAILED", "LAUNCHER UPDATE FAILED", "ERROR")) else
               "head" if line.startswith("==") else
               "ok" if up.startswith(("DONE", "E-SYS STARTED", "SETTINGS SAVED", "SHORTCUT CREATED")) else None)
        self.log.insert("end", line + "\n", (tag,) if tag else ())
        self.log.see("end")
        if line.strip():
            self._last_full = line.strip()
            self._fit_last()

    def _fit_last(self):
        """Middle-ellipsis the latest log line to the width it has (paths keep their start and end)."""
        text, width = self._last_full, self._last_box.winfo_width() - 4
        if width <= 20 or self._last_font.measure(text) <= width:
            self.last_line.set(text)
            return
        lo, hi = 0, len(text)
        while lo < hi:                          # longest head+tail that fits around the ellipsis
            mid = (lo + hi + 1) // 2
            cand = text[:mid // 2] + " … " + text[len(text) - (mid - mid // 2):]
            if self._last_font.measure(cand) <= width:
                lo = mid
            else:
                hi = mid - 1
        self.last_line.set(text[:lo // 2] + " … " + text[len(text) - (lo - lo // 2):] if lo else "…")

    def _drain(self):
        if self.busy != self._progress_on:        # thin red bar under the title while something runs
            self._progress_on = self.busy
            if self.busy:
                self.progress.pack(fill="both", expand=True)
                self.progress.start(12)
            else:
                self.progress.stop()
                self.progress.pack_forget()
        try:
            while True:
                item = self.q.get_nowait()
                if callable(item):           # UI change requested by a worker thread
                    item()
                elif item is None:               # a background task finished
                    self._lock(False)
                    self.refresh_status()
                else:
                    self.write(item)
        except queue.Empty:
            pass
        self.after(100, self._drain)

    def _build_question(self):
        _, titles = config.ista_db_status(self.cfg.get("ista_db"))
        on_demand = esys.option(self.cfg, "launch_labels") and esys.option(self.cfg, "launch_on_demand")
        head, esys_line = (("You don't need a full build anymore.",
                            "\u2022 E-Sys: ESYS_OpenLauncher_Free names each CAFD the first time you open it.")
                           if on_demand else
                           ("The Backup Editor doesn't need a full build anymore.",
                            "\u2022 E-Sys: Build labels on demand is off in Launch options, so E-Sys only shows names "
                            "for CAFDs a full build has built. Turn it on and you don't need this."))
        return (f"{head}\n\n{esys_line}\n"
                "• BimmerCode Backup Editor: when you open it or import backups, it builds definitions for only "
                "the CAFDs in your backups, usually in under a minute.\n\n"
                "A full build reads every CAFD in your psdzdata for one main series and can take half an hour or "
                "more. It's only needed for the command-line search tools.\n\n"
                f"Option titles: {titles}.\n\nRun a full build anyway?")

    def run_step(self, step):
        if self.busy:
            return
        self.save(quiet=True)
        if step == "build" and not esys_ready(self.cfg):
            messagebox.showerror("E-Sys", "Set the E-Sys folder first (it is used to decrypt your psdzdata).")
            return
        if step == "build" and not messagebox.askyesno("Build definitions", self._build_question(), icon="question"):
            return
        self._lock(True)

        def work():
            try:
                if step == "check":
                    pipeline.check(self.q.put)
                else:
                    pipeline.build(self.q.put, full=(step == "build"))
            except (pipeline.StepFailed, SystemExit) as e:
                self.q.put(f"FAILED: {e}")
            except Exception as e:  # noqa: BLE001
                self.q.put(f"FAILED: {type(e).__name__}: {e}")
            self.q.put(None)
        threading.Thread(target=work, daemon=True).start()

    def _show_esys_starting(self):
        """Show a version-independent E-Sys-style interface while E-Sys starts."""
        self._close_esys_starting()
        win = tk.Toplevel(self)
        self._esys_starting = win
        win.overrideredirect(True)
        win.transient(self)
        win.configure(bg="#d7dce3")
        width, height = 720, 470
        x = self.winfo_rootx() + max(0, (self.winfo_width() - width) // 2)
        y = self.winfo_rooty() + max(0, (self.winfo_height() - height) // 2)
        win.geometry(f"{width}x{height}+{x}+{y}")

        # Draw the familiar E-Sys desktop layout with Tk widgets only. This is
        # deliberately independent of E-Sys version, Java, SWT themes and assets.
        title = tk.Frame(win, bg="#26384c", height=34)
        title.pack(fill="x")
        title.pack_propagate(False)
        tk.Label(title, text="E-Sys  |  Engineering Tool", bg="#26384c", fg="white",
                 font=("Segoe UI", 10, "bold")).pack(side="left", padx=12)
        tk.Label(title, text="BMW", bg="#26384c", fg="#9db8d2",
                 font=("Segoe UI", 9, "bold")).pack(side="right", padx=12)

        menu = tk.Frame(win, bg="#f3f5f7", height=28)
        menu.pack(fill="x")
        menu.pack_propagate(False)
        for label in ("File", "Edit", "View", "Window", "Help"):
            tk.Label(menu, text=label, bg="#f3f5f7", fg="#283747",
                     font=("Segoe UI", 9), padx=10).pack(side="left", pady=4)

        toolbar = tk.Frame(win, bg="#e7ebef", height=38,
                           highlightthickness=1, highlightbackground="#c6cdd5")
        toolbar.pack(fill="x")
        toolbar.pack_propagate(False)
        for icon, label in (("＋", "Connect"), ("▣", "Read"), ("↻", "Refresh"),
                            ("▤", "Save"), ("⚙", "Settings")):
            tk.Label(toolbar, text=f" {icon}  {label} ", bg="#e7ebef", fg="#34495e",
                     font=("Segoe UI", 9), padx=5).pack(side="left", pady=6)

        body = tk.Frame(win, bg="#ffffff")
        body.pack(fill="both", expand=True, padx=1, pady=1)
        tree = tk.Frame(body, bg="#f5f7f9", width=190,
                        highlightthickness=1, highlightbackground="#d2d8df")
        tree.pack(side="left", fill="y")
        tree.pack_propagate(False)
        tk.Label(tree, text="EXPLORER", anchor="w", bg="#e8edf2", fg="#43566a",
                 font=("Segoe UI", 8, "bold"), padx=10, pady=8).pack(fill="x")
        for label, indent in (("▾  Vehicle Order", 8), ("   ▸ FA", 22),
                              ("▾  Vehicle", 8), ("   ▸ SVT", 22),
                              ("   ▸ ECU", 22), ("   ▸ CAFD", 22),
                              ("▸  TAL Processing", 8)):
            tk.Label(tree, text=label, anchor="w", bg="#f5f7f9", fg="#34495e",
                     font=("Segoe UI", 9), padx=indent, pady=5).pack(fill="x")

        workspace = tk.Frame(body, bg="#ffffff")
        workspace.pack(side="left", fill="both", expand=True)
        tabs = tk.Frame(workspace, bg="#e9edf1")
        tabs.pack(fill="x")
        tk.Label(tabs, text="  Overview  ", bg="#ffffff", fg="#26384c",
                 font=("Segoe UI", 9, "bold"), padx=8, pady=8).pack(side="left")
        tk.Label(tabs, text="  Editors  ", bg="#e9edf1", fg="#536579",
                 font=("Segoe UI", 9), padx=8, pady=8).pack(side="left")
        tk.Label(workspace, text="Welcome to E-Sys", bg="#ffffff", fg="#26384c",
                 font=("Segoe UI", 17, "bold")).pack(anchor="w", padx=24, pady=(28, 5))
        tk.Label(workspace, text="BMW vehicle engineering and coding environment",
                 bg="#ffffff", fg="#68798a", font=("Segoe UI", 9)).pack(anchor="w", padx=25)
        tk.Frame(workspace, bg="#e2e7ec", height=1).pack(fill="x", padx=24, pady=18)
        self._esys_status = tk.StringVar(value="Initializing E-Sys environment...")
        tk.Label(workspace, textvariable=self._esys_status, bg="#ffffff", fg="#34495e",
                 font=("Segoe UI", 10), anchor="w").pack(fill="x", padx=25, pady=4)
        tk.Label(workspace, text="Preparing workspace and loading components",
                 bg="#ffffff", fg="#82909d", font=("Segoe UI", 9),
                 anchor="w").pack(fill="x", padx=25, pady=3)

        console = tk.Frame(win, bg="#202b36", height=76)
        console.pack(fill="x")
        console.pack_propagate(False)
        tk.Label(console, text="CONSOLE", bg="#202b36", fg="#9fb2c5",
                 font=("Segoe UI", 8, "bold"), anchor="w").pack(fill="x", padx=12, pady=(7, 2))
        self._esys_console = tk.StringVar(value="Starting BMW E-Sys...")
        tk.Label(console, textvariable=self._esys_console, bg="#202b36", fg="#d9e4ee",
                 font=("Consolas", 9), anchor="w").pack(fill="x", padx=12)

        status = tk.Frame(win, bg="#e9edf1", height=30)
        status.pack(fill="x")
        status.pack_propagate(False)
        tk.Label(status, text="  E-Sys startup", bg="#e9edf1", fg="#526477",
                 font=("Segoe UI", 8), anchor="w").pack(side="left", fill="y")
        tk.Label(status, text="Preparing...  ", bg="#e9edf1", fg="#526477",
                 font=("Segoe UI", 8), anchor="e").pack(side="right", fill="y")

        # A moving progress indicator keeps the splash active without assuming
        # a particular E-Sys release or waiting for a version-specific window.
        bar = tk.Canvas(status, width=150, height=8, bg="#d2d9e0", highlightthickness=0)
        bar.pack(side="right", padx=8, pady=10)
        self._esys_progress_canvas = bar
        bar.create_rectangle(0, 0, 150, 8, fill="#d2d9e0", outline="")
        self._esys_progress = bar.create_rectangle(0, 0, 38, 8, fill="#3686c8", outline="")
        self._esys_anim_phase = 0
        win.update_idletasks()
        self._animate_esys_starting()

    def _animate_esys_starting(self):
        win = getattr(self, "_esys_starting", None)
        if not win or not win.winfo_exists():
            return
        phase = getattr(self, "_esys_anim_phase", 0)
        messages = (
            ("Initializing E-Sys environment...", "Loading application components..."),
            ("Preparing workspace...", "Checking runtime configuration..."),
            ("Loading engineering interface...", "Preparing vehicle explorer..."),
            ("Finalizing startup...", "Waiting for E-Sys window..."),
        )
        try:
            self._esys_status.set(messages[phase % len(messages)][0])
            self._esys_console.set(messages[phase % len(messages)][1])
            x = (phase * 17) % 113
            # Locate the progress canvas through the stored widget reference.
            bar = getattr(self, "_esys_progress_canvas", None)
            if bar and bar.winfo_exists():
                bar.coords(self._esys_progress, x, 0, x + 38, 8)
            self._esys_anim_phase = phase + 1
            self._esys_anim_after = self.after(300, self._animate_esys_starting)
        except (tk.TclError, AttributeError):
            pass

    def _close_esys_starting(self):
        after_id = getattr(self, "_esys_anim_after", None)
        if after_id:
            try:
                self.after_cancel(after_id)
            except tk.TclError:
                pass
            self._esys_anim_after = None
        win = getattr(self, "_esys_starting", None)
        self._esys_starting = None
        self._esys_progress_canvas = None
        if win:
            try:
                if win.winfo_exists():
                    win.destroy()
            except tk.TclError:
                pass

    def start_esys(self):
        self.save(quiet=True)
        if esys_running() and not messagebox.askyesno(
                "E-Sys is already running", "An E-Sys window is already open. Two E-Sys instances can conflict "
                                            "(PsdZ). Start another one anyway?"):
            return
        try:
            esys.check_esys(self.cfg)
        except SystemExit as e:
            messagebox.showerror("Start E-Sys", str(e))
            return
        cfg = dict(self.cfg)
        self._show_esys_starting()
        if esys.option(cfg, "launch_clean"):
            try:
                pr = esys.launch_clean(cfg)
            except SystemExit as e:
                self._close_esys_starting()
                messagebox.showerror("Start E-Sys (clean boot)", str(e))
                return
            self._close_esys_starting()
            self.write(f"E-Sys started with a clean boot: {os.path.join(cfg['esys_dir'], 'E-Sys.bat')} as it is "
                       f"(pid {pr.pid}), without ESYS_OpenLauncher_Free's features. Turn Clean boot off in Launch options "
                       "for labels and tools.")
            return
        self.btn_esys.state(["disabled"])

        def work():
            try:
                if esys.option(cfg, "launch_labels"):
                    esys.prepare(cfg, self.q.put)
                d = cfg["esys_dir"]
                spec = esys.launch_spec(d)
                self.q.put(f"E-Sys {esys.esys_version(d) or '(unknown version)'}, Java {esys.java_major(d) or '?'}; "
                           f"launch recipe: {spec['source']}")
                pr = esys.launch(cfg)
                self.q.put(lambda: self._close_esys_starting())
                self.q.put(f"E-Sys started with ESYS_OpenLauncher_Free (pid {pr.pid}). Labels apply when you open a CAFD; "
                           f"one without a definition yet is labelled within seconds. "
                           f"Logs: {config.Paths(cfg).logs} (esys.log, agent.log)")
                self.q.put(lambda: self.btn_esys.state(["!disabled"]))
                for _ in range(90):
                    if pr.poll() is not None:
                        if pr.returncode == 0:
                            self.q.put("E-Sys closed.")
                            break
                        self.q.put(f"E-Sys stopped during startup (exit {pr.returncode}). Last lines of esys.log:")
                        for line in esys.log_tail(cfg):
                            self.q.put("    " + line)
                        break
                    time.sleep(1)
            except SystemExit as e:
                self.q.put(lambda: self._close_esys_starting())
                self.q.put(f"FAILED: {e}")
            except Exception as e:  # noqa: BLE001
                self.q.put(lambda: self._close_esys_starting())
                self.q.put(f"FAILED: {type(e).__name__}: {e}")
            self.q.put(lambda: self.btn_esys.state(["!disabled"]))
        threading.Thread(target=work, daemon=True).start()

    def start_bc(self):
        self.save(quiet=True)
        subprocess.Popen([pythonw(), os.path.join(ROOT, "ocm", "bc_gui.py")], cwd=ROOT)
        self.write("BimmerCode Backup Editor started.")

    def make_shortcut(self):
        """ESYS_OpenLauncher_Free.lnk on the desktop, with the ESYS_OpenLauncher_Free icon (a .bat can't have one)."""
        ps = ("$d=[Environment]::GetFolderPath('Desktop'); $s=(New-Object -ComObject WScript.Shell)"
              ".CreateShortcut((Join-Path $d 'ESYS_OpenLauncher_Free.lnk')); $s.TargetPath=$env:OCM_T; "
              "$s.Arguments='\"'+$env:OCM_A+'\"'; $s.WorkingDirectory=$env:OCM_W; $s.IconLocation=$env:OCM_I; "
              "$s.Description='ESYS_OpenLauncher_Free - ESYS_OpenLauncher_Free'; $s.Save(); Write-Output (Join-Path $d 'ESYS_OpenLauncher_Free.lnk')")
        env = dict(os.environ, OCM_T=pythonw(), OCM_A=os.path.join(ROOT, "openlauncher.py"), OCM_W=ROOT,
                   OCM_I=appicon.shortcut_ico())
        r = subprocess.run(["powershell", "-NoProfile", "-NonInteractive", "-Command", ps], env=env,
                           capture_output=True, text=True, creationflags=esys.NO_WINDOW)
        if r.returncode == 0:
            appicon.refresh_shell_icons()
            self.write(f"Shortcut created: {r.stdout.strip()}")
        else:
            messagebox.showerror("Desktop shortcut", r.stderr.strip() or "could not create the shortcut")

    def refresh_shortcut_icons(self):
        """Once per icon style: point this install's Desktop / Start menu shortcuts at the new icon, so they don't
        keep the old picture Windows cached for them (runs in the background at start)."""
        stamp = os.path.join(appicon.ASSETS, "shortcut_icon.txt")
        try:
            if open(stamp).read().strip() == appicon.ICON_STYLE:
                return
        except OSError:
            pass

        def work():
            ico = appicon.shortcut_ico()
            lnks = uninstall.shortcuts(ROOT)
            ps = ("$w=New-Object -ComObject WScript.Shell; foreach ($l in ($env:OCM_LNKS -split '\\|')) "
                  "{ if ($l) { $s=$w.CreateShortcut($l); $s.IconLocation=$env:OCM_I; $s.Save() } }")
            ok = True
            if lnks:
                r = subprocess.run(["powershell", "-NoProfile", "-NonInteractive", "-Command", ps],
                                   env=dict(os.environ, OCM_LNKS="|".join(lnks), OCM_I=ico),
                                   capture_output=True, text=True, creationflags=esys.NO_WINDOW, timeout=60)
                ok = r.returncode == 0
                appicon.refresh_shell_icons()
            if ok:
                try:
                    with open(stamp, "w") as f:
                        f.write(appicon.ICON_STYLE + "\n")
                except OSError:
                    pass
                if lnks:
                    self.q.put(lambda: self.write(f"Shortcut icon updated: {len(lnks)} shortcut(s)"))

        threading.Thread(target=work, daemon=True).start()

    def open_dir(self, path):
        os.makedirs(path, exist_ok=True)
        os.startfile(path)


def esys_ready(cfg):
    return os.path.exists(os.path.join(cfg.get("esys_dir") or "", "jre", "bin", "java.exe"))


def esys_running():
    try:
        out = subprocess.run(["tasklist", "/V", "/FO", "CSV", "/NH", "/FI", "IMAGENAME eq javaw.exe"],
                             capture_output=True, text=True, creationflags=esys.NO_WINDOW, timeout=15).stdout
        return "E-Sys" in out
    except Exception:  # noqa: BLE001
        return False


def run():
    """Start the launcher window: the one entry for openlauncher.py, launcher_start.py (desktop shortcut) and the exe."""
    appicon.set_app_id()
    if not single_instance.acquire():          # already running: say so, show that window, open no second one
        single_instance.tell_already_running(i18n.tr)
        return 0
    os.environ.pop(single_instance.RESTART_ENV, None)
    OpenLauncher().mainloop()
    return 0


if __name__ == "__main__":
    sys.exit(run())
