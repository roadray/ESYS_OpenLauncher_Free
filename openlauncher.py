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
from esys_targets import (CHASSIS_SERIES, CHASSIS_TARGET, SERIES_CHASSIS, TARGET_CHASSIS,  # noqa: E402
                          explain, target_label)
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
    # the main series and the reference vehicle (config "series", "context") are not settings any more: E-Sys
    # labels the connected car's own main series on demand, and both keep their config.json / default values
    ("esys_ui_scale", "E-Sys UI scale", "uiscale", "Auto follows Windows display scaling and monitor changes; choose a fixed scale only if needed"),
    ("esys_language", "E-Sys language", "esyslang", "E-Sys's menus and messages, for E-Sys started by ESYS_OpenLauncher_Free"),
    ("esys_theme", "E-Sys color theme", "esystheme",
     "E-Sys 26.x window colors; applied to the open E-Sys within a few seconds, no restart"),
    ("workspace", "Workspace", "dir", "DB, decrypted cache, definitions, logs (kept on this PC)"),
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
    "settings": ("⚙   Settings", "Settings", "Paths and options"),
    "activity": ("≡   Activity", "Activity", "Everything ESYS_OpenLauncher_Free did this session"),
}
VERSION = "v" + config.app_version() if config.app_version() else ""   # '' for a source checkout
pythonw = esys.pythonw

# Segoe Fluent Icons (Windows 11) / Segoe MDL2 Assets (Windows 10) glyphs; plain symbols if neither font is there
_ICON_GLYPHS = {"home": "\uE80F", "settings": "\uE713", "activity": "\uE81C", "download": "\uE896",
                "refresh": "\uE72C", "help": "\uE897", "folder": "\uE838", "play": "\uE768", "edit": "\uE70F",
                "tag": "\uE8EC", "tools": "\uE90F", "save": "\uE74E", "warn": "\uE7BA", "globe": "\uE774",
                "scale": "\uE740", "db": "\uE8F1", "sheet": "\uE8A5", "export": "\uE72D", "code": "\uE943"}
_ICON_PLAIN = {"home": "\u2302", "settings": "\u2699", "activity": "\u2261", "download": "\u2193",
               "refresh": "\u21bb", "help": "?", "folder": "\u25a4", "play": "\u25b6", "edit": "\u270e",
               "tag": "#", "tools": "\u2692", "save": "\u2193", "warn": "!", "globe": "A", "scale": "\u2922",
               "db": "\u2261", "sheet": "\u2263", "export": "\u21e7", "code": "J"}
ICON_FONT = None
ICONS = dict(_ICON_PLAIN)
OPTION_ICONS = {"launch_labels": "tag", "launch_on_demand": "refresh", "launch_tools": "tools",
                "launch_backup": "save"}   # the icon on each launch option's card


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
        self.f = ui.apply(self, self.cfg.get("ui_theme", "blue"))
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
                                (ICONS["download"], "Check for updates", self.update_clicked)):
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
        m.add_command(label="Check for updates", command=self.update_clicked)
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
            if bar.type(i) != "cascade":       # Tk 8.6 (Python 3.14 and older) puts a tear-off entry first
                continue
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
        if confirm_uninstall(self, self.busy):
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
        # the E-Sys card, across the page: a blue line on top, the version, Start on the right, launch options under it
        hero = ui.card(page, padding=(22, 12))
        hero.outer.pack(fill="x")
        tk.Frame(hero.outer, bg=ui.C["accent"], height=3).place(x=0, y=0, relwidth=1)
        top = ttk.Frame(hero, style="Card.TFrame")
        top.pack(fill="x")
        words = ttk.Frame(top, style="Card.TFrame")
        words.pack(side="left", fill="x", expand=True)
        ttk.Label(words, text="E-Sys", style="CardMuted.TLabel").pack(anchor="w")
        self.esys_info = tk.StringVar()             # kept for refresh_status; not shown
        self.tile_version = tk.StringVar(value="-")
        ttk.Label(words, textvariable=self.tile_version, style="TileVer.TLabel").pack(anchor="w", pady=(2, 0))
        self.launch_sub = tk.StringVar(value="Launch E-Sys or BimmerCode Backup Editor")   # E-Sys version: refresh_status
        ttk.Label(words, textvariable=self.launch_sub, style="CardMuted.TLabel").pack(anchor="w")
        self.btn_esys = ttk.Button(top, text="Start E-Sys", style="Hero.TButton", command=self.start_esys)
        self.btn_esys.pack(side="right", anchor="center")
        self._build_launch_options(hero)

        # status cards ------------------------------------------------------------
        stats = ttk.Frame(page)
        stats.pack(fill="x", pady=8)
        hidden = ttk.Label(page)                   # E-Sys's own card is the launch tile above
        self.stat = {"esys": (tk.StringVar(), tk.StringVar(), hidden)}
        self.stat_dot = {}
        for i, (key, title) in enumerate((("psdz", "PSDZDATA"), ("defs", "E-SYS LABELS"), ("db", "BACKUP EDITOR"))):
            c = ui.card(stats, padding=(16, 10))
            c.outer.grid(row=0, column=i, sticky="nsew", padx=(0 if i == 0 else 7, 0 if i == 2 else 7))
            stats.columnconfigure(i, weight=1, uniform="stat")
            head = ttk.Frame(c, style="Card.TFrame")
            head.pack(fill="x")
            dot = tk.Canvas(head, width=10, height=10, bg=ui.C["card"], highlightthickness=0, bd=0)
            dot.pack(side="left", padx=(0, 7))
            tl = ttk.Label(head, text=title, style="CardMuted.TLabel", justify="left")
            tl.pack(side="left", anchor="w")
            v, d = tk.StringVar(), tk.StringVar()
            vl = ttk.Label(c, textvariable=v, style="Stat.TLabel", justify="left")
            vl.pack(anchor="w", pady=(2, 0))
            ui.autowrap(vl, c, reserve=lambda: 34)
            dl = ttk.Label(c, textvariable=d, style="StatOk.TLabel", justify="left")
            dl.pack(anchor="w")
            ui.autowrap(dl, c, reserve=lambda: 34)   # the card's padding (16 + 16) and border
            self.stat[key] = (v, d, dl)
            self.stat_dot[key] = dot

        # definitions + updates ---------------------------------------------------
        # BimmerCode Backup Editor, definitions and updates side by side
        cols = ttk.Frame(page)
        cols.pack(fill="x")
        for i in range(3):
            cols.columnconfigure(i, weight=1, uniform="col")
        bc = ui.card(cols)
        bc.outer.grid(row=0, column=0, sticky="nsew", padx=(0, 7))
        ttk.Label(bc, text="BimmerCode", style="CardMuted.TLabel").pack(anchor="w")
        ttk.Label(bc, text="Backup Editor", style="TileName.TLabel").pack(anchor="w", pady=(2, 0))
        bl = ttk.Label(bc, text="Edit a BimmerCode backup with readable names", style="CardMuted.TLabel",
                       justify="left")
        bl.pack(anchor="w", pady=(0, 10))
        ui.autowrap(bl, bc, reserve=lambda: 42)
        ttk.Button(bc, text="Open", style="Accent.TButton", command=self.start_bc).pack(anchor="w")
        d = ui.card(cols)
        d.outer.grid(row=0, column=1, sticky="nsew", padx=7)
        ttk.Label(d, text="Definitions", style="CardH.TLabel").pack(anchor="w", pady=(0, 4))
        self.btns = []
        for text, step, tip in (("Build definitions", "build", "Not needed: E-Sys and the BC Backup Editor build on demand"),
                                ("Apply names", "names", "After editing names"),
                                ("Check contributions", "check", "Before you contribute")):
            w = ttk.Button(d, text=text, width=22, command=lambda s=step: self.run_step(s))
            w.pack(anchor="w", pady=(4, 0))
            ui.tooltip(w, i18n.tr(tip))           # a third of the page: the hint shows on hover
            self.btns.append(w)

        u = ui.card(cols)
        u.outer.grid(row=0, column=2, sticky="nsew", padx=(7, 0))
        ttk.Label(u, text="Launcher", style="CardH.TLabel").pack(anchor="w", pady=(0, 4))
        # definitions (names): no row of their own; the header's download icon and Updates menu check / update
        # them, and their installed date shows at the bottom of this card. The button keeps the state.
        self.btn_update = ttk.Button(u, text="Check for updates", width=22, command=self.update_clicked)
        self.update_state = "check"
        self.update_label = tk.StringVar()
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
        ul = ttk.Label(u, textvariable=self.update_label, style="CardMuted.TLabel", justify="left")
        ul.pack(anchor="w", pady=(8, 0), side="bottom")
        ui.autowrap(ul, u, reserve=lambda: 34)
        self.show_versions(None)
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
        """Collapsible section of the E-Sys card: one card per launch option (icon, name, what it does, a switch)
        and the clean boot row under them."""
        C = ui.C
        self.opt_vars = {k: tk.BooleanVar(value=esys.option(self.cfg, k)) for k in esys.OPTION_LABELS}
        tk.Frame(parent, bg=C["border"], height=1).pack(fill="x", pady=(12, 0))
        row = ttk.Frame(parent, style="Card.TFrame")
        row.pack(fill="x", anchor="w", pady=(6, 0))
        self.opt_open = False
        head_row = ttk.Frame(row, style="Card.TFrame")
        head_row.pack(fill="x", anchor="w")
        self.opt_toggle = ttk.Button(head_row, text="▸  Launch options", style="Ghost.TButton",
                                     command=self._toggle_launch_options)
        self.opt_toggle.pack(side="left")
        self.opt_summary = tk.Label(head_row, bg=C["card2"], fg=C["accent_hi"], font=self.f["small"], padx=8, pady=1)
        self.opt_summary.pack(side="left", padx=(8, 0))
        self.opt_all = ttk.Button(head_row, text="Turn all features on", style="Ghost.TButton",
                                  command=self._all_options_on)
        self.opt_panel = ttk.Frame(row, style="Card.TFrame")
        grid = ttk.Frame(self.opt_panel, style="Card.TFrame")
        grid.pack(fill="x", pady=(8, 0))
        grid.columnconfigure(0, weight=1, uniform="opt")
        grid.columnconfigure(1, weight=1, uniform="opt")
        self.opt_cards = {}
        for i, (key, label, help_text) in enumerate(esys.LAUNCH_OPTIONS):
            self.opt_cards[key] = self._option_card(grid, key, label, help_text, OPTION_ICONS.get(key, "edit"))
            self.opt_cards[key]["outer"].grid(row=i // 2, column=i % 2, sticky="nsew",
                                              padx=(0 if i % 2 == 0 else 5, 5 if i % 2 == 0 else 0), pady=(0, 10))
        self.opt_cards["launch_clean"] = self._option_card(self.opt_panel, "launch_clean", "Clean boot (troubleshooting)",
                                                           "Start E-Sys.bat as-is, without launcher features", "warn",
                                                           warn=True)
        self.opt_cards["launch_clean"]["outer"].pack(fill="x", pady=(0, 2))
        self._sync_options()
        if self.cfg.get("launch_options_open", True):   # open after install; afterwards as the user left it
            self._toggle_launch_options(save=False)

    def _option_card(self, parent, key, title, text, icon, warn=False):
        """One launch option: a bordered card with an icon tile, its name and help, and a switch."""
        C = ui.C
        outer = tk.Frame(parent, bg=C["border"])
        body = tk.Frame(outer, bg=C["bg"], padx=12, pady=10)
        body.pack(fill="both", expand=True, padx=1, pady=1)
        tile = tk.Label(body, text=ICONS.get(icon, "•"), font=(ICON_FONT, 13) if ICON_FONT else self.f["bold"],
                        bg=C["card2"], fg=C["accent_hi"], width=3, pady=4)
        tile.pack(side="left", anchor="n" if not warn else "center")
        sw = ui.Switch(body, self.opt_vars[key], command=lambda k=key: self._set_option(k), bg=C["bg"])
        sw.pack(side="right", padx=(10, 0))
        words = tk.Frame(body, bg=C["bg"])
        words.pack(side="left", fill="x", expand=True, padx=(12, 0))
        name = tk.Label(words, text=title, bg=C["bg"], fg=C["warn"] if warn else C["text"], font=self.f["bold"],
                        anchor="w", justify="left")
        name.pack(fill="x")
        desc = tk.Label(words, text=text, bg=C["bg"], fg=C["muted"], font=self.f["small"], anchor="w", justify="left")
        desc.pack(fill="x")
        desc.bind("<Configure>", lambda e, d=desc: d.configure(wraplength=max(80, e.width - 4)))
        for w in (body, words, name, desc, tile):
            w.bind("<Button-1>", lambda e, s=sw: s.toggle())
        return {"outer": outer, "tile": tile, "name": name, "desc": desc, "switch": sw, "warn": warn}

    def _toggle_launch_options(self, save=True):
        self.opt_open = not self.opt_open
        if save:
            self.cfg["launch_options_open"] = self.opt_open
            config.save(self.cfg)
        if self.opt_open:
            self.opt_panel.pack(fill="x", pady=(2, 0))
            self.opt_all.pack(side="right")
            self.opt_toggle.configure(text="▾  Launch options")
        else:
            self.opt_panel.pack_forget()
            self.opt_all.pack_forget()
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
        """Lock dependent switches, colour each option card by its state, update the summary and Start button."""
        C = ui.C
        state = {k: bool(v.get()) for k, v in self.opt_vars.items()}
        clean = state["launch_clean"]
        for key, card in self.opt_cards.items():
            # Clean boot locks the feature options, but stays switchable itself so it can be turned off again.
            locked = (clean and key != "launch_clean") or (key == "launch_on_demand" and not state["launch_labels"])
            on = state[key] and not locked
            card["switch"].set_enabled(not locked)
            if card["warn"]:
                edge = C["warn"] if state[key] else C["border"]
                tile_fg = C["warn"]
            else:
                edge = C["accent"] if on else C["border"]
                tile_fg = C["accent_hi"] if on else C["faint"]
            card["outer"].configure(bg=edge)
            card["tile"].configure(fg=tile_fg)
            card["name"].configure(fg=C["warn"] if card["warn"] else (C["text"] if not locked else C["faint"]))
            card["desc"].configure(fg=C["muted"] if not locked else C["faint"])
        off = esys.options_off(state)
        if clean:
            self.opt_summary.configure(text=i18n.tr("Clean boot: E-Sys.bat as it is, no ESYS_OpenLauncher_Free features"),
                                       fg=C["warn"])
        elif off:
            self.opt_summary.configure(text=i18n.tr("Off: ") + ", ".join(off), fg=C["warn"])
        else:
            self.opt_summary.configure(text=i18n.tr("All features on"), fg=C["accent_hi"])
        self.btn_esys.configure(text="Start E-Sys (clean boot)" if clean else "Start E-Sys")

    def _build_settings(self, page):
        """Settings in the home page's look: an E-Sys card on top (blue line, version), folder tiles, theme and
        chassis lookup side by side, and the advanced switches as cards. Every change is saved at once."""
        C = ui.C
        self._settings_page = page
        fields = {f[0]: f for f in FIELDS}
        label_w = int(260 * max(1.0, self.winfo_fpixels("1i") / 96))

        def icon_tile(parent, icon):
            return tk.Label(parent, text=ICONS.get(icon, "•"), font=(ICON_FONT, 12) if ICON_FONT else self.f["bold"],
                            bg=C["card2"], fg=C["accent_hi"], width=3, pady=3)

        def control(parent, key):
            _, label, kind, hlp = fields[key]
            v = self.vars[key] = tk.StringVar(value=str(self.cfg.get(key) or ""))
            if kind == "uiscale":           # the choices, or a number typed in
                v.set(esys.ui_scale_label(v.get()))
                w = ttk.Combobox(parent, textvariable=v, values=[lbl for _, lbl in esys.UI_SCALES], width=22)
            elif kind == "esystheme":
                v.set(esys.esys_theme_label(v.get()))
                w = ttk.Combobox(parent, textvariable=v, values=[lbl for _, lbl in esys.ESYS_THEMES],
                                 state="readonly", height=16, width=22)
            elif kind == "esyslang":
                v.set(esys.esys_language_label(v.get()))
                w = ttk.Combobox(parent, textvariable=v, values=[lbl for _, lbl in esys.ESYS_LANGUAGES],
                                 state="readonly", width=22)
            else:
                w = ttk.Entry(parent, textvariable=v)
            if isinstance(w, ttk.Combobox):
                w.bind("<<ComboboxSelected>>", lambda _e: self._autosave(), add="+")
            for ev in ("<FocusOut>", "<Return>"):
                w.bind(ev, lambda _e: self._autosave(), add="+")
            ui.tooltip(w, i18n.tr(hlp[:1].upper() + hlp[1:]))
            return w

        def setting_row(parent, row, icon, title, desc, keys, browse=None):
            """icon tile | title and help | the control(s) (and Browse)"""
            icon_tile(parent, icon).grid(row=row, column=0, sticky="nw", pady=(10, 0))
            words = ttk.Frame(parent, style="Card.TFrame")
            words.grid(row=row, column=1, sticky="nw", padx=(12, 16), pady=(9, 0))
            ttk.Label(words, text=title, style="CardBold.TLabel").pack(anchor="w")
            hl = ttk.Label(words, text=desc, style="CardMuted.TLabel", justify="left")
            hl.pack(anchor="w")
            hl.configure(wraplength=label_w - 24)
            box = ttk.Frame(parent, style="Card.TFrame")
            box.grid(row=row, column=2, sticky="we", pady=(12, 0))
            for i, key in enumerate(keys):
                w = control(box, key)
                w.pack(side="left", fill="x", expand=len(keys) == 1, padx=(0 if i == 0 else 8, 0))
            if browse:
                ttk.Button(parent, text="Browse", style="Ghost.TButton",
                           command=lambda k=browse: self.browse(k, "dir")).grid(row=row, column=3, sticky="ne",
                                                                              padx=(8, 0), pady=(10, 0))

        # E-Sys: the same card as on Home -------------------------------------
        hero = ui.card(page, padding=(22, 12))
        hero.outer.pack(fill="x")
        tk.Frame(hero.outer, bg=C["accent"], height=3).place(x=0, y=0, relwidth=1)
        top = ttk.Frame(hero, style="Card.TFrame")
        top.pack(fill="x")
        words = ttk.Frame(top, style="Card.TFrame")
        words.pack(side="left")
        ttk.Label(words, text="E-Sys", style="CardMuted.TLabel").pack(anchor="w")
        self.settings_ver = tk.StringVar()
        ttk.Label(words, textvariable=self.settings_ver, style="TileVer.TLabel").pack(anchor="w")
        self.esys_badge = tk.Label(top, bg=C["card2"], font=self.f["small"], padx=10, pady=2)
        self.esys_badge.pack(side="right", anchor="n", pady=(4, 0))
        tk.Frame(hero, bg=C["border"], height=1).pack(fill="x", pady=(8, 2))
        rows = ttk.Frame(hero, style="Card.TFrame")
        rows.pack(fill="x", pady=(0, 6))
        rows.columnconfigure(1, minsize=label_w)
        rows.columnconfigure(2, weight=1)
        for r, key in enumerate(("esys_dir", "psdzdata_dir")):
            _, label, _, hlp = fields[key]
            setting_row(rows, r, "folder", label, i18n.tr(hlp[:1].upper() + hlp[1:]), [key], browse=key)
        setting_row(rows, 2, "globe", fields["esys_language"][1], i18n.tr("E-Sys's menus and messages"),
                    ["esys_language"])
        setting_row(rows, 3, "scale", "Window scale · colors", i18n.tr("Size and colors of the E-Sys window"),
                    ["esys_ui_scale", "esys_theme"])
        self._esys_badge()

        # folders: a tile each ------------------------------------------------
        tiles = ttk.Frame(page)
        tiles.pack(fill="x", pady=(12, 0))
        self._path_tiles = {}
        for i, (key, icon) in enumerate((("workspace", "folder"), ("bimmercode_backups_dir", "download"),
                                         ("cheat_sheets_dir", "sheet"), ("ista_db", "db"))):
            tiles.columnconfigure(i, weight=1, uniform="tile")
            _, label, kind, hlp = fields[key]
            self.vars[key] = tk.StringVar(value=str(self.cfg.get(key) or ""))
            outer = tk.Frame(tiles, bg=C["border"])
            outer.grid(row=0, column=i, sticky="nsew", padx=(0 if i == 0 else 6, 0 if i == 3 else 6))
            inner = tk.Frame(outer, bg=C["card"], padx=14, pady=12, cursor="hand2")
            inner.pack(fill="both", expand=True, padx=1, pady=1)
            head = tk.Frame(inner, bg=C["card"])
            head.pack(fill="x")
            icon_tile(head, icon).pack(side="left")
            dot = tk.Canvas(head, width=10, height=10, bg=C["card"], highlightthickness=0, bd=0)
            dot.pack(side="right", anchor="n")
            name = tk.Label(inner, text=i18n.tr(label), bg=C["card"], fg=C["text"], font=self.f["bold"], anchor="w",
                            cursor="hand2")
            name.pack(fill="x", pady=(10, 0))
            state = tk.Label(inner, bg=C["card"], fg=C["muted"], font=self.f["small"], anchor="w", justify="left",
                             cursor="hand2")
            state.pack(fill="x")
            state.bind("<Configure>", lambda ev, l=state: l.configure(wraplength=max(80, ev.width - 4)))
            acts = tk.Frame(inner, bg=C["card"])
            acts.pack(fill="x", pady=(8, 0))
            pick = tk.Label(acts, bg=C["card"], fg=C["accent_hi"], font=self.f["small"], cursor="hand2")
            pick.pack(side="left")
            pick.bind("<Button-1>", lambda ev, k=key, t=kind: self.browse(k, t))
            clear = tk.Label(acts, text=i18n.tr("Clear"), bg=C["card"], fg=C["muted"], font=self.f["small"],
                             cursor="hand2")
            clear.bind("<Button-1>", lambda ev, k=key: (self.vars[k].set(""), self._autosave()))
            for w in (inner, name, state):
                w.bind("<Button-1>", lambda ev, k=key, t=kind: self.browse(k, t))
            ui.tooltip(name, i18n.tr(hlp[:1].upper() + hlp[1:]))
            self._path_tiles[key] = {"outer": outer, "state": state, "clear": clear, "dot": dot, "pick": pick,
                                     "required": key == "workspace"}
            self.vars[key].trace_add("write", lambda *_a, k=key: self._path_tile(k))
            self._path_tile(key)

        # appearance | chassis lookup -----------------------------------------
        pair = ttk.Frame(page)
        pair.pack(fill="x", pady=(12, 0))
        pair.columnconfigure(0, weight=1, uniform="pair")
        pair.columnconfigure(1, weight=1, uniform="pair")
        o = ui.card(pair, padding=(20, 14))
        o.outer.grid(row=0, column=0, sticky="nsew", padx=(0, 6))
        ttk.Label(o, text="Appearance", style="CardH.TLabel").pack(anchor="w", pady=(0, 8))
        self.theme_var = tk.StringVar(value=i18n.tr(ui.THEME_NAMES.get(self.cfg.get("ui_theme", "blue"), "Blue")))
        sw_box = ttk.Frame(o, style="Card.TFrame")
        sw_box.pack(fill="x")
        self._swatches = {}
        per_row = 9
        for i, key in enumerate(ui.THEME_NAMES):
            pal = ui.PALETTES.get(key) or ui.PALETTES["dark"]
            frame = tk.Frame(sw_box, bg=C["border"], cursor="hand2")
            frame.grid(row=i // per_row, column=i % per_row, padx=(0, 6), pady=(0, 6))
            cv = tk.Canvas(frame, width=30, height=20, highlightthickness=0, bd=0, bg=pal["bg"], cursor="hand2")
            cv.pack(padx=2, pady=2)
            if key == "system":          # half light, half dark
                cv.create_rectangle(0, 0, 15, 20, fill=ui.PALETTES["light"]["bg"], outline="")
                cv.create_rectangle(15, 0, 30, 20, fill=ui.PALETTES["dark"]["bg"], outline="")
            else:
                cv.create_rectangle(15, 5, 26, 15, fill=pal["accent"], outline="")
            for w in (frame, cv):
                w.bind("<Button-1>", lambda ev, k=key: self._pick_theme(k))
            ui.tooltip(cv, i18n.tr(ui.THEME_NAMES[key]))
            self._swatches[key] = frame
        ttk.Label(o, textvariable=self.theme_var, style="CardMuted.TLabel").pack(anchor="w")
        self._sync_swatches()
        lang_row = ttk.Frame(o, style="Card.TFrame")
        lang_row.pack(fill="x", pady=(12, 0))
        ttk.Label(lang_row, text="UI language", style="CardBold.TLabel").pack(side="left")
        self.ui_language_var = tk.StringVar(value=i18n.SUPPORTED_LANGUAGES.get(self.cfg.get("ui_language", "ko"), "한국어"))
        lang_box = ttk.Combobox(lang_row, textvariable=self.ui_language_var, state="readonly",
                                width=16, values=list(i18n.SUPPORTED_LANGUAGES.values()))
        lang_box.pack(side="left", padx=(14, 0))
        lang_box.bind("<<ComboboxSelected>>", self.change_ui_language)

        target = ui.card(pair, padding=(20, 14))
        target.outer.grid(row=0, column=1, sticky="nsew", padx=(6, 0))
        ttk.Label(target, text="Chassis lookup", style="CardH.TLabel").pack(anchor="w")
        intro = ttk.Label(target, text="Choose a chassis code: the E-Sys connection target and the main series",
                          style="CardMuted.TLabel", justify="left")
        intro.pack(anchor="w", pady=(2, 8))
        ui.autowrap(intro, target, reserve=lambda: 44)
        ui.tooltip(intro, i18n.tr("BMW gives every chassis two codes that often look alike. The main series is what "
                                  "ESYS_OpenLauncher_Free works out value labels for. The E-Sys connection target is "
                                  "what you select when connecting in E-Sys, the start of the car's I-step."))
        chassis = ttk.Combobox(target, values=list(CHASSIS_TARGET), state="readonly", width=12)
        chassis.pack(anchor="w")
        result = tk.Frame(target, bg=C["card2"], padx=12, pady=8)
        result.pack(fill="x", pady=(10, 0))
        result.columnconfigure(1, weight=1)
        res = {}
        for r, (k, title) in enumerate((("target", "E-Sys connection target"), ("series", "Main series"))):
            tk.Label(result, text=i18n.tr(title), bg=C["card2"], fg=C["muted"], font=self.f["small"],
                     anchor="w").grid(row=r, column=0, sticky="w", padx=(0, 14))
            res[k] = tk.Label(result, text="–", bg=C["card2"], fg=C["accent_hi"], font=self.f["bold"], anchor="w")
            res[k].grid(row=r, column=1, sticky="w")
        if not CHASSIS_TARGET:
            res["target"].configure(text=i18n.tr("No chassis list yet: Check for updates brings data\\fa"),
                                    fg=C["muted"], font=self.f["small"])

        def lookup(_e=None):
            c = chassis.get()
            t, ms = CHASSIS_TARGET.get(c), CHASSIS_SERIES.get(c)
            res["target"].configure(text=target_label(t) if t else "–")
            res["series"].configure(text=ms or "–")
        chassis.bind("<<ComboboxSelected>>", lookup)

        # advanced: switch cards -----------------------------------------------
        adv = ui.card(page, padding=(20, 14))
        adv.outer.pack(fill="x", pady=(12, 0))
        ttk.Label(adv, text="Advanced", style="CardH.TLabel").pack(anchor="w", pady=(0, 8))
        self.all_versions = tk.BooleanVar(value=bool(self.cfg.get("export_all_versions")))
        self.try_untested = tk.BooleanVar(value=bool(self.cfg.get("try_untested_esys")))
        self.experimental17 = tk.BooleanVar(value=bool(self.cfg.get("experimental_java17")))
        grid = ttk.Frame(adv, style="Card.TFrame")
        grid.pack(fill="x")
        self._adv_cards = []
        for i, (var, icon, title, text) in enumerate((
                (self.all_versions, "export", "Export every CAFD version",
                 "Bigger; otherwise the newest 3 plus the versions in your BimmerCode backups"),
                (self.try_untested, "warn", "Try anyway",
                 "Allow Cheat Sheet Apply on E-Sys versions ESYS_OpenLauncher_Free wasn't tested with (tested: 3.x, 22.x, 24.x, 25.x, 26.x)"),
                (self.experimental17, "code", "E-Sys 26.x (Java 17)",
                 "Experimental: OpenJDK standalone Nashorn. Check coding changes in E-Sys before writing them."))):
            grid.columnconfigure(i, weight=1, uniform="adv")
            card_ = self._switch_card(grid, var, icon, i18n.tr(title), i18n.tr(text))
            card_["outer"].grid(row=0, column=i, sticky="nsew", padx=(0 if i == 0 else 6, 0 if i == 2 else 6))
            self._adv_cards.append(card_)

        # saved state ---------------------------------------------------------
        foot = tk.Frame(page, bg=C["bg"])
        foot.pack(fill="x", pady=(12, 0))
        self._saved_dot = tk.Canvas(foot, width=10, height=10, bg=C["bg"], highlightthickness=0, bd=0)
        self._saved_dot.pack(side="left", padx=(4, 8))
        self.saved_label = tk.Label(foot, bg=C["bg"], fg=C["muted"], font=self.f["small"], anchor="w")
        self.saved_label.pack(side="left")
        self._show_saved(True, "Saved automatically to config.json")

    # ---------------------------------------------------------------- settings helpers
    def _switch_card(self, parent, var, icon, title, text):
        """A setting that is on or off, in the launch options' card look: icon tile, name, help, switch."""
        C = ui.C
        outer = tk.Frame(parent, bg=C["border"])
        body = tk.Frame(outer, bg=C["bg"], padx=12, pady=10)
        body.pack(fill="both", expand=True, padx=1, pady=1)
        head = tk.Frame(body, bg=C["bg"])
        head.pack(fill="x")
        tile = tk.Label(head, text=ICONS.get(icon, "•"), font=(ICON_FONT, 12) if ICON_FONT else self.f["bold"],
                        bg=C["card2"], fg=C["warn"] if icon == "warn" else C["accent_hi"], width=3, pady=3)
        tile.pack(side="left")

        def changed():
            outer.configure(bg=C["accent"] if var.get() else C["border"])
            self._autosave()
        sw = ui.Switch(head, var, command=changed, bg=C["bg"])
        sw.pack(side="right")
        name = tk.Label(body, text=title, bg=C["bg"], fg=C["text"], font=self.f["bold"], anchor="w", justify="left")
        name.pack(fill="x", pady=(8, 0))
        desc = tk.Label(body, text=text, bg=C["bg"], fg=C["muted"], font=self.f["small"], anchor="w", justify="left")
        desc.pack(fill="x")
        for lbl in (name, desc):
            lbl.bind("<Configure>", lambda e, d=lbl: d.configure(wraplength=max(80, e.width - 4)))
        for w in (body, head, name, desc, tile):
            w.bind("<Button-1>", lambda e, s=sw: s.toggle())
        outer.configure(bg=C["accent"] if var.get() else C["border"])
        return {"outer": outer, "var": var}

    def _esys_badge(self):
        d = self.cfg.get("esys_dir") or ""
        ver = esys.esys_version(d) if os.path.exists(os.path.join(d, "lib", "esysGui.jar")) else ""
        if hasattr(self, "settings_ver"):
            self.settings_ver.set(ver or "–")
        if hasattr(self, "esys_badge"):
            self.esys_badge.configure(text=i18n.tr("Found") if ver else i18n.tr("Not found"),
                                      fg=ui.C["ok"] if ver else ui.C["bad"])

    def _path_tile(self, key):
        """A folder tile: what is set (or not), its dot and border coloured by whether it can be used."""
        C = ui.C
        tile = self._path_tiles[key]
        value = self.vars[key].get().strip()
        if key == "ista_db":
            level, text = config.ista_db_status(value)
            if not value:
                level, text = "muted", i18n.tr("Not set: the shipped option titles are used")
        elif value:
            ok = os.path.isdir(value) or tile["required"]          # the workspace is made when missing
            parts = os.path.normpath(value).split(os.sep)
            short = value if len(parts) <= 3 else os.sep.join([parts[0], "…"] + parts[-2:])   # full path: tooltip
            level, text = ("ok" if ok else "bad"), (short if ok else i18n.tr("Folder not found") + ": " + short)
        else:
            level, text = "muted", i18n.tr("Not set")
        color = {"ok": C["ok"], "bad": C["bad"]}.get(level, C["faint"])
        tile["state"].configure(text=text, fg={"ok": C["ok"], "bad": C["bad"]}.get(level, C["muted"]))
        tile["outer"].configure(bg=C["accent"] if level == "ok" else (C["bad"] if level == "bad" else C["border"]))
        tile["dot"].delete("all")
        tile["dot"].create_oval(1, 1, 9, 9, outline="", fill=color)
        tile["pick"].configure(text=i18n.tr("Change") if value else i18n.tr("Choose"))
        if value and not tile["required"]:
            tile["clear"].pack(side="left", padx=(12, 0))
        else:
            tile["clear"].pack_forget()

    def _sync_swatches(self):
        current = self.cfg.get("ui_theme", "blue")
        for key, frame in getattr(self, "_swatches", {}).items():
            frame.configure(bg=ui.C["accent"] if key == current else ui.C["border"])
        if hasattr(self, "theme_var"):
            self.theme_var.set(i18n.tr(ui.THEME_NAMES.get(current, "Blue")))

    def _pick_theme(self, key):
        self.theme_var.set(i18n.tr(ui.THEME_NAMES[key]))
        self.change_theme()

    def _show_saved(self, ok, text):
        try:
            self._saved_dot.delete("all")
            self._saved_dot.create_oval(1, 1, 9, 9, outline="", fill=ui.C["ok"] if ok else ui.C["bad"])
            self.saved_label.configure(text=i18n.tr(text), fg=ui.C["muted"] if ok else ui.C["bad"])
        except (tk.TclError, AttributeError):
            pass

    def _autosave(self):
        """Save Settings after a change (paths when their field is left); only when something changed."""
        if getattr(self, "_autosaving", False):
            return
        self._autosaving = True
        try:
            self.save(quiet=True)
        finally:
            self._autosaving = False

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
    def browse(self, key, kind):
        cur = self.vars[key].get()
        if kind == "dir":
            p = filedialog.askdirectory(initialdir=cur or None)
        else:
            p = filedialog.askopenfilename(initialdir=os.path.dirname(cur) if cur else None,
                                           filetypes=[("SQLite", "*.sqlite *.db"), ("All", "*.*")])
        if p:
            self.vars[key].set(os.path.normpath(p))
            self._autosave()

    def _selected_ui_language_code(self):
        """Resolve the combobox label even when Tk's i18n wrapper translated its display value."""
        label = (self.ui_language_var.get() or "").strip()
        for code, name in i18n.SUPPORTED_LANGUAGES.items():
            if label in {name, i18n.tr(name)}:
                return code
        return "ko"

    def change_ui_language(self, _event=None):
        """Saved and applied at once: the window is rebuilt in the new language."""
        self._autosave()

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
        self._sync_options()                    # option cards, swatches and status dots are coloured by hand
        self._sync_swatches()
        self.refresh_status()
        self.write(f"Appearance theme changed: {ui.THEME_NAMES[selected]}")

    def save(self, quiet=False):
        previous_ui_language = self.cfg.get("ui_language", "ko")
        selected_ui_language = self._selected_ui_language_code()
        for key, *_ in FIELDS:
            self.cfg[key] = self.vars[key].get().strip()
        self.cfg["series"] = series_code(self.cfg.get("series", "")) or "G020"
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
            self._show_saved(False, "Could not save settings to config.json")
            messagebox.showerror("Settings", "Could not save settings to config.json:\n" + str(exc))
            return
        self._show_saved(True, "Saved automatically to config.json")
        self.cfg = config.load()
        self.vars["workspace"].set(self.cfg["workspace"])
        self.vars["esys_ui_scale"].set(esys.ui_scale_label(self.cfg["esys_ui_scale"]))
        self.vars["esys_language"].set(esys.esys_language_label(self.cfg["esys_language"]))
        self.vars["esys_theme"].set(esys.esys_theme_label(self.cfg["esys_theme"]))
        self._esys_badge()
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
        dot = getattr(self, "stat_dot", {}).get(key)
        if dot is not None:                      # green ready, amber check, red missing
            dot.delete("all")
            dot.create_oval(1, 1, 9, 9, outline="", fill=ui.C[{"ok": "ok", "warn": "warn", "bad": "bad"}.get(level, "faint")])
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
            text = f"Installed launcher: {('v' + cur) if cur else 'source checkout'}"
        if state == "available":
            text = "Update available. " + text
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
                    self.q.put(f"Launcher: installed v{cur}, latest {self._version_label(new, cur) or new}"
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
                self.q.put("A launcher update was found. Installing the latest verified version...")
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
        self._install_release("Update launcher", "Install the new version?", "Update", version=new)

    @staticmethod
    def _version_label(v, cur=None):
        """'v0.9.11' for a release. A branch install (main@<sha>) shows the VERSION at that commit, plus the short
        commit when it is the same version as the installed one ('v0.9.11 · 9ddd1980'); '' if unknown."""
        if not v:
            return ""
        v = str(v)
        if "@" in v:
            sha = v.split("@", 1)[1][:8]
            ver = updater.version_at(v)
            if not ver:
                return sha
            return f"v{ver} · {sha}" if cur and ver == str(cur).lstrip("v") else "v" + ver
        return v if v.startswith("v") else "v" + v

    def confirm_install(self, title, heading, new, yes, changed=0, extra=""):
        """The launcher's own confirm window (blue dark, like Setup) before setup replaces this install. True = go."""
        C, f = ui.C, self.f
        win = tk.Toplevel(self)
        win.withdraw()
        win.title(i18n.tr(title))
        win.overrideredirect(True)                 # no title bar: the card itself is the window
        win.configure(bg=C["border"])
        win.resizable(False, False)
        win.transient(self)
        try:
            appicon.set_window_icon(win)
        except Exception:
            pass
        answer = {"ok": False}

        def close(ok):
            answer["ok"] = ok
            win.destroy()

        outer = tk.Frame(win, bg=C["bg"], padx=18, pady=16)
        outer.pack(fill="both", expand=True, padx=1, pady=1)

        def start_drag(e):
            win._drag = (e.x_root - win.winfo_x(), e.y_root - win.winfo_y())

        def drag(e):
            dx, dy = getattr(win, "_drag", (0, 0))
            win.geometry(f"+{e.x_root - dx}+{e.y_root - dy}")
        tk.Frame(outer, bg=C["accent"], height=3).pack(fill="x")
        head = tk.Frame(outer, bg=C["card"], padx=16, pady=14)
        head.pack(fill="x")
        tile = tk.Label(head, text=ICONS.get("download", "\u2193"), bg=C["card2"], fg=C["accent_hi"], width=3, height=1,
                        font=(ICON_FONT, 18) if ICON_FONT else f["big"], pady=8)
        tile.grid(row=0, column=0, rowspan=3, sticky="n", padx=(0, 14))
        tk.Label(head, text=i18n.tr(heading), bg=C["card"], fg=C["text"], font=f["h2"], anchor="w").grid(
            row=0, column=1, sticky="w")
        pills = tk.Frame(head, bg=C["card"])
        pills.grid(row=1, column=1, sticky="w", pady=(8, 6))
        installed = updater.launcher_installed()
        cur = self._version_label(installed)
        nxt = self._version_label(new, installed)
        if cur:
            tk.Label(pills, text=cur, bg=C["card2"], fg=C["muted"], font=f["small"], padx=10, pady=2).pack(side="left")
            tk.Label(pills, text="\u2192", bg=C["card"], fg=C["faint"], font=f["small"], padx=8).pack(side="left")
        tk.Label(pills, text=nxt or i18n.tr("latest version"), bg=C["accent_lo"], fg="#ffffff", font=f["small"],
                 padx=10, pady=2).pack(side="left")
        parts = ROOT.split(os.sep)
        where = ROOT if len(parts) <= 3 else os.sep.join([parts[0], "\u2026"] + parts[-1:])
        tk.Label(head, text=i18n.tr("Install folder:") + " " + where, bg=C["card"], fg=C["faint"], font=f["small"],
                 anchor="w").grid(row=2, column=1, sticky="w")

        lines = [(C["ok"], "Your workspace and settings are kept."),
                 (C["accent_hi"], "The launcher closes, installs it and starts again when it's done.")]
        if changed:
            lines.append((C["warn"], i18n.tr("Files you changed in names / definitions / data are backed up first:")
                          + f" {changed}"))
        for line in [x for x in extra.split("\n") if x.strip()]:
            lines.append((C["faint"], line))
        body = tk.Frame(outer, bg=C["bg"], pady=12)
        body.pack(fill="x")
        for color, text in lines:
            row = tk.Frame(body, bg=C["bg"])
            row.pack(fill="x", pady=3)
            dot = tk.Canvas(row, width=10, height=10, bg=C["bg"], highlightthickness=0, bd=0)
            dot.create_oval(1, 1, 9, 9, outline="", fill=color)
            dot.pack(side="left", padx=(2, 10))
            tk.Label(row, text=i18n.tr(text), bg=C["bg"], fg=C["text"] if color != C["faint"] else C["muted"],
                     font=f["body"], anchor="w", justify="left", wraplength=470).pack(side="left", fill="x")

        btns = tk.Frame(outer, bg=C["bg"])
        btns.pack(fill="x", pady=(6, 0))

        def button(text, primary, cmd):
            bg, fg = (C["accent"], "#ffffff") if primary else (C["card2"], C["muted"])
            b = tk.Label(btns, text=i18n.tr(text), bg=bg, fg=fg, font=f["bold"] if primary else f["body"],
                         padx=22, pady=7, cursor="hand2", highlightthickness=1,
                         highlightbackground=C["accent"] if primary else C["border"])
            b.bind("<Button-1>", lambda _e: cmd())
            b.bind("<Enter>", lambda _e: b.configure(bg=C["accent_hi"] if primary else C["border"]))
            b.bind("<Leave>", lambda _e: b.configure(bg=bg))
            return b
        button(yes, True, lambda: close(True)).pack(side="right")
        button("Later", False, lambda: close(False)).pack(side="right", padx=(0, 8))
        for w in (head, pills, tile, outer):
            w.bind("<ButtonPress-1>", start_drag)
            w.bind("<B1-Motion>", drag)
        win.bind("<Return>", lambda _e: close(True))
        win.bind("<Escape>", lambda _e: close(False))
        win.protocol("WM_DELETE_WINDOW", lambda: close(False))

        win.update_idletasks()
        x = self.winfo_rootx() + max(0, (self.winfo_width() - win.winfo_reqwidth()) // 2)
        y = self.winfo_rooty() + max(0, (self.winfo_height() - win.winfo_reqheight()) // 3)
        win.geometry(f"+{x}+{y}")
        win.deiconify()
        win.lift()
        win.attributes("-topmost", True)
        win.grab_set()
        win.focus_force()
        self.wait_window(win)
        return answer["ok"]

    def _install_release(self, title, heading, yes, version=None, extra=""):
        """Confirm, back up edited shared files, then run setup for this folder (latest release, or version)."""
        changed = updater.local_changes()
        if not self.confirm_install(title, heading, version, yes, changed=len(changed), extra=extra):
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
            self.q.put(lambda: self._install_release(title, "Install the preview?", "Install", version=ver,
                                                     extra=back))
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
            self.q.put(lambda: self._install_release(title, "Go back to the stable version?", "Install",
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
        # The launcher closes as soon as E-Sys is on its way: hidden now, gone once E-Sys's process is started (E-Sys
        # runs on its own; its output goes to esys.log). It comes back only if E-Sys couldn't be started.
        self.withdraw()
        if esys.option(cfg, "launch_clean"):
            try:
                esys.launch_clean(cfg)
            except SystemExit as e:
                self._esys_not_started(f"Start E-Sys (clean boot): {e}")
                return
            self._close_for_esys()
            return
        self.btn_esys.state(["disabled"])

        def work():
            try:
                if esys.option(cfg, "launch_labels"):
                    esys.prepare(cfg, self.q.put)
                esys.launch(cfg)
                self.q.put(lambda: self._close_for_esys())
            except SystemExit as e:
                msg = str(e)
                self.q.put(lambda: self._esys_not_started(msg))
            except Exception as e:  # noqa: BLE001
                msg = f"{type(e).__name__}: {e}"
                self.q.put(lambda: self._esys_not_started(msg))
        threading.Thread(target=work, daemon=True).start()

    def _esys_not_started(self, msg):
        """E-Sys couldn't be started: the launcher shows itself again and says why."""
        self.deiconify()
        self.lift()
        self.btn_esys.state(["!disabled"])
        self.write(f"FAILED: {msg}")
        messagebox.showerror("Start E-Sys", msg)

    def _close_for_esys(self):
        """E-Sys's process is started: close the launcher (E-Sys keeps running)."""
        try:
            self.save(quiet=True)
        except Exception:  # noqa: BLE001
            pass
        self.destroy()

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


def confirm_uninstall(parent=None, busy=False):
    """Ask, then start the helper that deletes this install once the launcher has exited (uninstall.start). True if
    it started. Help > Uninstall, and Settings > Apps for the EXE install ("ESYS_OpenLauncher_Free.exe --uninstall")."""
    t, title = i18n.tr, i18n.tr("Uninstall")
    why = uninstall.check(ROOT)
    target = uninstall.install_root(ROOT)
    if why == "git":
        messagebox.showinfo(title, t("This is a git clone (a source checkout), not an installed copy: delete the "
                                     "folder yourself if you don't need it.") + f"\n\n{ROOT}", parent=parent)
        return False
    if why:
        messagebox.showerror(title, t("This folder doesn't look like an ESYS_OpenLauncher_Free install, so nothing "
                                      "was deleted:") + f"\n\n{target}", parent=parent)
        return False
    if busy or esys_running():
        messagebox.showwarning(title, t("Close E-Sys first: it is using files in the install folder."), parent=parent)
        return False
    keep = ()
    if uninstall.is_exe():
        # the EXE install can keep its settings and workspace for a later reinstall into the same folder
        ans = messagebox.askyesnocancel(title, t("Also delete your settings and workspace (config.json, my_names.tsv, "
                                                 "workspace)?") + "\n\n" +
                                        t("Yes: delete them too.  No: keep them in the install folder for a later "
                                          "reinstall."), parent=parent)
        if ans is None:
            return False
        keep = () if ans else uninstall.KEEP_EXE
    lnks = uninstall.shortcuts(target)
    lines = [t("Uninstall ESYS_OpenLauncher_Free and delete everything it installed?"), "", t("This deletes:")]
    if keep:
        lines.append(f"  • {t('the program files (your settings and workspace are kept)')}")
    else:
        lines.append(f"  • {t('the install folder, with your settings, names (my_names.tsv), definitions, logs and workspace')}")
    lines.append(f"     {target}")
    if lnks:
        lines.append(f"  • {t('the Desktop and Start menu shortcuts')}")
    ws = config.paths().workspace
    if ws and not uninstall.inside(ws, target):
        lines += ["", t("Your workspace is outside the install folder and is kept:"), f"     {ws}"]
    lines += ["", t("Kept: E-Sys, psdzdata, Python, E-Sys's FA / SVT backups and your BimmerCode backups."), "",
              t("This can't be undone. ESYS_OpenLauncher_Free closes and the files are deleted.")]
    if not messagebox.askokcancel(title, "\n".join(lines), icon="warning", default="cancel", parent=parent):
        return False
    try:
        uninstall.start(target, lnks, os.getpid(), "ESYS_OpenLauncher_Free",
                        t("ESYS_OpenLauncher_Free has been uninstalled."),
                        t("Some files couldn't be deleted (in use?). Delete this folder yourself:"), keep=keep)
    except OSError as e:
        messagebox.showerror(title, t("Uninstall couldn't start:") + f"\n{e}", parent=parent)
        return False
    if uninstall.is_exe():
        uninstall.forget_exe()
    return True


def uninstall_from_apps():
    """Settings > Apps > Uninstall of the EXE install: the same questions as Help > Uninstall, without the window."""
    appicon.set_app_id()
    root = tk.Tk()
    root.withdraw()
    appicon.set_window_icon(root)
    if not single_instance.acquire():
        messagebox.showwarning(i18n.tr("Uninstall"), i18n.tr("Close ESYS_OpenLauncher_Free first, then uninstall "
                                                             "again."), parent=root)
        root.destroy()
        return 1
    ok = confirm_uninstall(root)
    root.destroy()
    return 0 if ok else 1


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
