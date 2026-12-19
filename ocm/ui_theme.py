"""Modern theme system for ESYS_OpenLauncher_Free (Tk/ttk, standard library only)."""
import ctypes
import sys
import tkinter as tk
from tkinter import font as tkfont
from tkinter import ttk

PALETTES = {
    # default: blue-black with a blue accent (the launcher's blue "E")
    "blue": {
        "bg":"#0f1218","side":"#0a0d13","card":"#141a24","card2":"#1c2330","border":"#263042",
        "text":"#eef2f8","muted":"#a3adbc","faint":"#697586","accent":"#2f7bff","accent_hi":"#4d8dff",
        "accent_lo":"#1f4fa3","ok":"#39c98a","warn":"#f2b84b","bad":"#ff6b76","log":"#0b0e14",
    },
    # charcoal with an orange accent (the default up to v0.9.5)
    "carbon": {
        "bg":"#121212","side":"#0b0b0b","card":"#1a1a1a","card2":"#242424","border":"#2b2b2b",
        "text":"#f2f2f2","muted":"#a6a6a6","faint":"#6e6e6e","accent":"#ff7a1a","accent_hi":"#ff9a4d",
        "accent_lo":"#a8500f","ok":"#3ccf8e","warn":"#f5b94a","bad":"#ff5f5f","log":"#0e0e0e",
    },
    "dark": {
        "bg":"#111318","side":"#0b0d12","card":"#191d25","card2":"#222936","border":"#303847",
        "text":"#edf1f7","muted":"#a3adbc","faint":"#697586","accent":"#e63946","accent_hi":"#ff5964",
        "accent_lo":"#982b35","ok":"#39c98a","warn":"#f2b84b","bad":"#ff626d","log":"#0b0e13",
    },
    "light": {
        "bg":"#f3f5f9","side":"#e8edf4","card":"#ffffff","card2":"#edf1f6","border":"#dce2eb",
        "text":"#172033","muted":"#596579","faint":"#8994a5","accent":"#d92f43","accent_hi":"#ed4b5e",
        "accent_lo":"#a82235","ok":"#16865a","warn":"#a96b0b","bad":"#c72e3e","log":"#f8fafc",
    },
    "midnight": {
        "bg":"#080b12","side":"#05070c","card":"#101725","card2":"#172338","border":"#24334b",
        "text":"#eaf2ff","muted":"#9aabc4","faint":"#64758e","accent":"#4d8dff","accent_hi":"#79aaff",
        "accent_lo":"#2857a5","ok":"#36d399","warn":"#f5bd4f","bad":"#fb7185","log":"#060a11",
    },
    "graphite": {
        "bg":"#202124","side":"#17181a","card":"#292b2f","card2":"#34373d","border":"#41454d",
        "text":"#f1f3f4","muted":"#bdc1c6","faint":"#858b94","accent":"#d7a84b","accent_hi":"#efc36b",
        "accent_lo":"#8c692b","ok":"#65c995","warn":"#e9b65b","bad":"#f07878","log":"#181a1d",
    },
    "ocean": {
        "bg":"#0e1720","side":"#09121b","card":"#142331","card2":"#1c3042","border":"#2b4357",
        "text":"#e7f4fb","muted":"#9bb7c8","faint":"#648092","accent":"#21a6c7","accent_hi":"#50c6e2",
        "accent_lo":"#176c84","ok":"#45c99a","warn":"#e8b75d","bad":"#f07878","log":"#09131c",
    },
    "forest": {
        "bg":"#0f1612","side":"#0a100c","card":"#16211a","card2":"#1f2d24","border":"#2d4034",
        "text":"#e8f3ec","muted":"#a0b8a8","faint":"#67806f","accent":"#3fb871","accent_hi":"#63d491",
        "accent_lo":"#277548","ok":"#4fd18b","warn":"#e8bd5a","bad":"#f07878","log":"#0a110d",
    },
    "violet": {
        "bg":"#13111c","side":"#0d0b14","card":"#1c1928","card2":"#272236","border":"#372f4b",
        "text":"#efeaff","muted":"#b1a8c9","faint":"#766d90","accent":"#9b6bff","accent_hi":"#b794ff",
        "accent_lo":"#5f3fb0","ok":"#3ccf91","warn":"#f2b84b","bad":"#ff6b81","log":"#0d0b14",
    },
    "rose": {
        "bg":"#1a1115","side":"#130b0f","card":"#24171d","card2":"#312028","border":"#452c38",
        "text":"#fbecf1","muted":"#c9a7b4","faint":"#8d6b78","accent":"#f0568c","accent_hi":"#ff7eaa",
        "accent_lo":"#a3325b","ok":"#3ccf91","warn":"#f2b84b","bad":"#ff6b6b","log":"#130b0f",
    },
    "sunset": {
        "bg":"#1a130e","side":"#120d09","card":"#241a13","card2":"#31241a","border":"#473426",
        "text":"#fbefe4","muted":"#c9ae98","faint":"#8d735f","accent":"#f08c2e","accent_hi":"#ffaa55",
        "accent_lo":"#a35b17","ok":"#4fcf8b","warn":"#f5c75a","bad":"#f26b6b","log":"#120d09",
    },
    "nord": {
        "bg":"#2e3440","side":"#272c36","card":"#3b4252","card2":"#434c5e","border":"#4c566a",
        "text":"#eceff4","muted":"#c5ccd9","faint":"#8892a6","accent":"#88c0d0","accent_hi":"#a3d4e2",
        "accent_lo":"#5e8c99","ok":"#a3be8c","warn":"#ebcb8b","bad":"#bf616a","log":"#272c36",
    },
    "contrast": {
        "bg":"#000000","side":"#000000","card":"#0d0d0d","card2":"#1a1a1a","border":"#ffffff",
        "text":"#ffffff","muted":"#e6e6e6","faint":"#bfbfbf","accent":"#ffd400","accent_hi":"#ffe866",
        "accent_lo":"#b39500","ok":"#3dff8b","warn":"#ffd400","bad":"#ff5c5c","log":"#000000",
    },
    "sky": {
        "bg":"#eef4fb","side":"#e1eaf5","card":"#ffffff","card2":"#e8f0fa","border":"#cfdcec",
        "text":"#13233a","muted":"#4f6380","faint":"#8396b0","accent":"#2f6fdb","accent_hi":"#4f8af0",
        "accent_lo":"#1f4fa3","ok":"#16865a","warn":"#a96b0b","bad":"#c72e3e","log":"#f6f9fd",
    },
    "mint": {
        "bg":"#eef7f2","side":"#e1f0e8","card":"#ffffff","card2":"#e7f3ec","border":"#cde3d6",
        "text":"#13291e","muted":"#4c6b5a","faint":"#82a090","accent":"#16865a","accent_hi":"#25a571",
        "accent_lo":"#0f5e3f","ok":"#16865a","warn":"#a96b0b","bad":"#c72e3e","log":"#f6fbf8",
    },
    "sand": {
        "bg":"#f7f3ea","side":"#efe8da","card":"#fffdf8","card2":"#f3ecdf","border":"#e2d7c3",
        "text":"#2d2416","muted":"#6b5d47","faint":"#a19379","accent":"#b5651d","accent_hi":"#d07d2f",
        "accent_lo":"#7f4512","ok":"#3f7f4a","warn":"#a96b0b","bad":"#b8352f","log":"#fbf8f1",
    },
}
THEME_NAMES = {
    "blue":"Blue", "carbon":"Carbon", "system":"System default", "light":"Light", "dark":"Dark", "midnight":"Midnight",
    "graphite":"Graphite", "ocean":"Ocean", "forest":"Forest", "violet":"Violet", "rose":"Rose",
    "sunset":"Sunset", "nord":"Nord", "contrast":"High contrast", "sky":"Sky (light)", "mint":"Mint (light)",
    "sand":"Sand (light)",
}
C = dict(PALETTES["dark"])
ACTIVE_THEME = "dark"


def _system_theme():
    if sys.platform == "win32":
        try:
            import winreg
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER,
                                r"Software\Microsoft\Windows\CurrentVersion\Themes\Personalize") as key:
                return "light" if winreg.QueryValueEx(key, "AppsUseLightTheme")[0] else "dark"
        except (OSError, ImportError):
            pass
    return "dark"


def resolve_theme(name):
    name = name if name in THEME_NAMES else "dark"
    return _system_theme() if name == "system" else name


def fonts(root):
    available = set(tkfont.families(root))
    fam = next((name for name in ("Segoe UI", "Malgun Gothic", "맑은 고딕") if name in available), "TkDefaultFont")
    mono = next((m for m in ("Cascadia Mono", "Consolas", "Courier New") if m in available), "TkFixedFont")
    return {
        "body":(fam,10),"small":(fam,9),"bold":(fam,10,"bold"),"title":(fam,20,"bold"),
        "h2":(fam,12,"bold"),"stat":(fam,16,"bold"),"big":(fam,13,"bold"),"mono":(mono,9),
        "brand":(fam,14,"bold"),
    }


def dark_titlebar(win):
    if sys.platform != "win32":
        return
    try:
        win.update_idletasks()
        hwnd = ctypes.windll.user32.GetParent(win.winfo_id())
        dark = resolve_theme(ACTIVE_THEME) not in ("light", "sky", "mint", "sand")
        on = ctypes.c_int(1 if dark else 0)
        for attr in (20,19):
            if ctypes.windll.dwmapi.DwmSetWindowAttribute(hwnd,attr,ctypes.byref(on),ctypes.sizeof(on)) == 0:
                break
    except Exception:
        pass


def _hwnd(win):
    win.update_idletasks()
    return ctypes.windll.user32.GetParent(win.winfo_id())


def hide_titlebar(win):
    """No Windows title bar: the window keeps its border (resize), taskbar button, Alt+Tab and Win+arrow snapping;
    the launcher draws its own minimize / maximize / close buttons and lets the menu strip move the window."""
    if sys.platform != "win32":
        return False
    try:
        u = ctypes.windll.user32
        hwnd = _hwnd(win)
        get = getattr(u, "GetWindowLongPtrW", u.GetWindowLongW)
        put = getattr(u, "SetWindowLongPtrW", u.SetWindowLongW)
        style = get(hwnd, -16)                                    # GWL_STYLE
        put(hwnd, -16, (style & ~0x00C00000) | 0x00040000 | 0x00020000 | 0x00010000)   # -caption +frame +min +max
        u.SetWindowPos(hwnd, 0, 0, 0, 0, 0, 0x0001 | 0x0002 | 0x0004 | 0x0020)   # nosize|nomove|nozorder|framechanged
        return True
    except Exception:
        return False


def start_move(win):
    """Let Windows move the window as if its title bar was dragged (snap and double-click rules included).

    Posted, not sent: SendMessage would run Windows' move loop inside this Python callback with the GIL released
    by ctypes, and any Tk callback during the drag (a tooltip, a hover colour) then aborts Python. Posted, the loop
    runs from Tk's own event loop, as a drag of a real title bar does."""
    try:
        hwnd = _hwnd(win)
        ctypes.windll.user32.ReleaseCapture()
        ctypes.windll.user32.PostMessageW(hwnd, 0x00A1, 2, 0)    # WM_NCLBUTTONDOWN, HTCAPTION
    except Exception:
        pass


def _checkbox_images(root):
    def box(fill,border,tick=None):
        img=tk.PhotoImage(master=root,width=20,height=16)
        for y in range(1,15):
            row=[]
            for x in range(1,15):
                row.append(border if x in (1,14) or y in (1,14) else fill)
            img.put("{"+" ".join(row)+"}",to=(1,y))
        if tick:
            for x,y in [(4,8),(5,9),(6,10),(7,11),(8,10),(9,9),(10,8),(11,7),(12,6)]:
                for dx,dy in ((0,0),(0,-1),(1,0)):
                    img.put(tick,to=(x+dx,y+dy))
        return img
    return {
        "off":box(C["card2"],C["muted"]),"on":box(C["accent"],C["accent"],"#ffffff"),
        "off_dis":box(C["card"],C["border"]),"on_dis":box(C["card"],C["faint"],C["muted"]),
    }


def _rgb(color):
    color = color.lstrip("#")
    return tuple(int(color[i:i + 2], 16) for i in (0, 2, 4))


def _rounded_png(size, radius, fill, line=None, ss=4):
    """PNG bytes of a size x size rounded rectangle (fill, optional 1 px line), smooth edges, see-through corners."""
    import struct
    import zlib
    fr, line_rgb = _rgb(fill), _rgb(line) if line else None

    def inside(px, py, inset):
        lo, hi, r = inset, size - inset, radius - inset
        cx = min(max(px, lo + r), hi - r)
        cy = min(max(py, lo + r), hi - r)
        return (px - cx) ** 2 + (py - cy) ** 2 <= r * r and lo <= px <= hi and lo <= py <= hi

    rows = []
    for y in range(size):
        row = bytearray(b"\x00")
        for x in range(size):
            cover = ring = 0
            for sy in range(ss):
                for sx in range(ss):
                    px, py = x + (sx + 0.5) / ss, y + (sy + 0.5) / ss
                    if inside(px, py, 0):
                        cover += 1
                        if line_rgb and not inside(px, py, 1):
                            ring += 1
            n = ss * ss
            if not cover:
                row += b"\x00\x00\x00\x00"
                continue
            t = ring / cover
            c = tuple(int(round(fr[i] + ((line_rgb[i] if line_rgb else fr[i]) - fr[i]) * t)) for i in range(3))
            row += bytes(c) + bytes([int(round(255 * cover / n))])
        rows.append(bytes(row))

    def chunk(kind, data):
        return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data) & 0xffffffff)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">2I5B", size, size, 8, 6, 0, 0, 0)) +
            chunk(b"IDAT", zlib.compress(b"".join(rows), 9)) + chunk(b"IEND", b""))


# rounded buttons: (style, radius, {state: (fill, line)}) in palette keys, "" = no line
BUTTON_LOOKS = (
    ("TButton", 8, {"normal": ("card2", "border"), "active": ("border", "faint"), "pressed": ("card", "border"),
                    "disabled": ("card", "card2")}),
    ("Accent.TButton", 8, {"normal": ("accent", ""), "active": ("accent_hi", ""), "pressed": ("accent_lo", ""),
                           "disabled": ("accent_lo", "")}),
    ("Hero.TButton", 11, {"normal": ("accent", ""), "active": ("accent_hi", ""), "pressed": ("accent_lo", ""),
                          "disabled": ("accent_lo", "")}),
    ("Ghost.TButton", 8, {"normal": ("card", ""), "active": ("card2", ""), "pressed": ("border", ""),
                          "disabled": ("card", "")}),
)


def _rounded_buttons(root, st):
    """Rounded ttk buttons: one image element per style and theme (images drawn here, kept on the root)."""
    import base64
    cache = root.__dict__.setdefault("_esys_button_imgs", {})
    for style, radius, looks in BUTTON_LOOKS:
        key = (ACTIVE_THEME, style)
        if key not in cache:
            size = radius * 2 + 8
            imgs = {}
            for state, (fill, line) in looks.items():
                data = _rounded_png(size, radius, C[fill], C[line] if line else None)
                imgs[state] = tk.PhotoImage(master=root, data=base64.b64encode(data).decode("ascii"), format="png")
            element = f"esys.{style}.round.{ACTIVE_THEME}"
            try:
                st.element_create(element, "image", imgs["normal"], ("disabled", imgs["disabled"]),
                                  ("pressed", imgs["pressed"]), ("active", imgs["active"]),
                                  border=radius + 2, padding=0, sticky="nsew")   # size from the style's padding
            except tk.TclError:
                pass
            cache[key] = (element, imgs)
        element = cache[key][0]
        # Tk fills a widget with its background before drawing the image: the card colour behind the round corners
        st.configure(style, background=C["card"])
        st.map(style, background=[])
        st.layout(style, [(element, {"sticky": "nsew", "children": [
            ("Button.padding", {"sticky": "nsew", "children": [("Button.label", {"sticky": "nsew"})]})]})])


def _recolor_widgets(root, old):
    mapping = {old[k]:C[k] for k in C if old.get(k) != C[k]}
    def walk(widget):
        try:
            cls = widget.winfo_class()
            if cls in ("Frame","Label","Canvas","Text","Menu","Listbox"):
                opts = widget.configure()
                for option in ("background","bg","foreground","fg","insertbackground","selectbackground",
                               "selectforeground","activebackground","activeforeground"):
                    if option in opts:
                        try:
                            value = widget.cget(option)
                            if value in mapping:
                                widget.configure(**{option:mapping[value]})
                        except (tk.TclError,TypeError):
                            pass
            if cls == "Text":
                widget.configure(insertbackground=C["text"],selectbackground=C["accent"],selectforeground="#ffffff")
            if cls == "Menu":
                widget.configure(bg=C["card2"],fg=C["text"],activebackground=C["accent"],activeforeground="#ffffff")
        except tk.TclError:
            pass
        for child in widget.winfo_children():
            walk(child)
    walk(root)


def apply(root, theme="dark"):
    global ACTIVE_THEME
    old = dict(C)
    ACTIVE_THEME = theme if theme in THEME_NAMES else "dark"
    C.clear()
    C.update(PALETTES[resolve_theme(ACTIVE_THEME)])
    f=fonts(root)
    root.configure(bg=C["bg"])
    st=ttk.Style(root)
    st.theme_use("clam")
    st.configure(".",background=C["bg"],foreground=C["text"],font=f["body"],bordercolor=C["border"],
                 lightcolor=C["border"],darkcolor=C["border"],troughcolor=C["card"],focuscolor=C["accent"],
                 selectbackground=C["accent"],selectforeground="#ffffff",fieldbackground=C["card2"],
                 insertcolor=C["text"])
    for name,bg in (("TFrame",C["bg"]),("Side.TFrame",C["side"]),("Card.TFrame",C["card"])):
        st.configure(name,background=bg)
    labels=(
        ("TLabel",C["bg"],C["text"],f["body"]),("Muted.TLabel",C["bg"],C["muted"],f["small"]),
        ("Title.TLabel",C["bg"],C["text"],f["title"]),("Side.TLabel",C["side"],C["text"],f["brand"]),
        ("SideMuted.TLabel",C["side"],C["faint"],f["small"]),("SideBold.TLabel",C["side"],C["muted"],f["bold"]),
        ("SideLink.TLabel",C["side"],C["muted"],f["small"]),("SideLinkHover.TLabel",C["side"],C["accent_hi"],f["small"]),
        ("SideNote.TLabel",C["side"],C["faint"],(f["small"][0],8)),
        ("SideSection.TLabel",C["side"],C["faint"],(f["small"][0],8,"bold")),("Card.TLabel",C["card"],C["text"],f["body"]),
        ("CardBold.TLabel",C["card"],C["text"],f["bold"]),("CardH.TLabel",C["card"],C["text"],f["h2"]),
        ("CardMuted.TLabel",C["card"],C["muted"],f["small"]),("Stat.TLabel",C["card"],C["text"],f["stat"]),
        ("StatOk.TLabel",C["card"],C["ok"],f["small"]),("StatWarn.TLabel",C["card"],C["warn"],f["small"]),
        ("StatBad.TLabel",C["card"],C["bad"],f["small"]),
    )
    for name,bg,fg,ft in labels: st.configure(name,background=bg,foreground=fg,font=ft)
    st.configure("TButton",background=C["card2"],foreground=C["text"],borderwidth=0,focusthickness=0,padding=(14,8),relief="flat")
    st.map("TButton",background=[("disabled",C["card"]),("pressed",C["border"]),("active",C["border"])],
           foreground=[("disabled",C["faint"])])
    for name,ft,pad in (("Accent.TButton",f["bold"],(16,9)),("Hero.TButton",f["big"],(28,15))):
        st.configure(name,background=C["accent"],foreground="#ffffff",font=ft,padding=pad)
        st.map(name,background=[("disabled",C["accent_lo"]),("pressed",C["accent_lo"]),("active",C["accent_hi"])],
               foreground=[("disabled","#e6c5c8")])
    st.configure("Ghost.TButton",background=C["card"],foreground=C["muted"],padding=(12,7))
    st.map("Ghost.TButton",background=[("active",C["card2"]),("pressed",C["border"])],
           foreground=[("active",C["text"]),("disabled",C["faint"])])
    _rounded_buttons(root, st)
    st.configure("TileVer.TLabel", background=C["card"], foreground=C["text"], font=(f["title"][0], 22, "bold"))
    st.configure("TileName.TLabel", background=C["card"], foreground=C["text"], font=(f["title"][0], 18, "bold"))
    st.configure("TileTag.TLabel", background=C["card"], foreground=C["accent_hi"], font=f["bold"])
    st.configure("Nav.TButton",background=C["side"],foreground=C["muted"],anchor="w",padding=(14,10),font=f["body"],
                 focusthickness=0,focuscolor=C["side"])
    st.map("Nav.TButton",background=[("active",C["card"])],foreground=[("active",C["text"])])
    st.configure("NavOn.TButton",background=C["card"],foreground=C["accent_hi"],anchor="w",padding=(14,10),
                 font=f["bold"],focusthickness=0,focuscolor=C["card"])
    st.map("NavOn.TButton",background=[("active",C["card2"])])
    st.configure("TEntry",fieldbackground=C["card2"],foreground=C["text"],bordercolor=C["border"],
                 lightcolor=C["card2"],darkcolor=C["card2"],padding=(8,7))
    st.map("TEntry",bordercolor=[("focus",C["accent"])],lightcolor=[("focus",C["accent"])])
    st.configure("TCombobox",fieldbackground=C["card2"],background=C["card2"],foreground=C["text"],
                 arrowcolor=C["muted"],bordercolor=C["border"],lightcolor=C["card2"],darkcolor=C["card2"],padding=(8,7))
    st.map("TCombobox",background=[("readonly",C["card2"]),("active",C["border"])],
           arrowcolor=[("active",C["text"])],fieldbackground=[("readonly",C["card2"])],
           foreground=[("readonly",C["text"])],selectbackground=[("readonly",C["card2"])],
           selectforeground=[("readonly",C["text"])],bordercolor=[("focus",C["accent"])])
    root.option_add("*TCombobox*Listbox.background",C["card2"])
    root.option_add("*TCombobox*Listbox.foreground",C["text"])
    root.option_add("*TCombobox*Listbox.selectBackground",C["accent"])
    root.option_add("*TCombobox*Listbox.selectForeground","#ffffff")
    root.option_add("*TCombobox*Listbox.font",f["body"])
    ci=_checkbox_images(root)
    element=f"esys.Checkbutton.indicator.{ACTIVE_THEME}"
    try: st.element_create(element,"image",ci["off"],("disabled","selected",ci["on_dis"]),("selected",ci["on"]),("disabled",ci["off_dis"]))
    except tk.TclError: pass
    st.layout("Card.TCheckbutton",[("Checkbutton.padding",{"sticky":"nswe","children":[
        (element,{"side":"left","sticky":""}),("Checkbutton.focus",{"side":"left","sticky":"w","children":[
            ("Checkbutton.label",{"sticky":"nswe"})]})]})])
    st.configure("Card.TCheckbutton",background=C["card"],foreground=C["text"],focusthickness=0)
    st.map("Card.TCheckbutton",background=[("active",C["card"])],foreground=[("disabled",C["faint"])])
    for orient in ("Vertical","Horizontal"):
        st.configure(f"{orient}.TScrollbar",background=C["card2"],troughcolor=C["log"],bordercolor=C["log"],
                     arrowcolor=C["muted"],lightcolor=C["card2"],darkcolor=C["card2"],gripcount=0)
        st.map(f"{orient}.TScrollbar",background=[("active",C["border"])])
    st.configure("Busy.Horizontal.TProgressbar",background=C["accent"],troughcolor=C["bg"],bordercolor=C["bg"],
                 lightcolor=C["accent"],darkcolor=C["accent"],thickness=3)
    _recolor_widgets(root,old)
    root._esys_checkbox_imgs=ci
    for redraw in list(_REDRAW):          # hand-drawn widgets (switches, ...) repaint in the new colours
        try:
            redraw()
        except tk.TclError:
            _REDRAW.remove(redraw)
    return f


_REDRAW = []   # repaint callbacks of hand-drawn widgets, run after a theme change


class Switch(tk.Canvas):
    """An on/off switch (a pill with a sliding knob) bound to a BooleanVar. Click or Space toggles it."""

    def __init__(self, parent, variable, command=None, bg=None):
        k = max(1.0, parent.winfo_fpixels("1i") / 96)
        self.w, self.h = int(38 * k), int(20 * k)
        super().__init__(parent, width=self.w, height=self.h, highlightthickness=0, bd=0,
                         bg=bg or C["card"], cursor="hand2", takefocus=1)
        self.var, self.command, self.enabled = variable, command, True
        self.bind("<Button-1>", lambda e: self.toggle())
        self.bind("<space>", lambda e: self.toggle())
        variable.trace_add("write", lambda *_: self.draw())
        _REDRAW.append(self.draw)
        self.draw()

    def toggle(self):
        if not self.enabled:
            return
        self.var.set(not self.var.get())
        if self.command:
            self.command()

    def set_enabled(self, on):
        self.enabled = bool(on)
        self.configure(cursor="hand2" if on else "arrow")
        self.draw()

    def draw(self):
        self.delete("all")
        on, w, h = bool(self.var.get()), self.w, self.h
        r = h / 2
        track = C["accent"] if on else C["card2"]
        knob = "#ffffff" if on else C["muted"]
        if not self.enabled:
            track, knob = (C["accent_lo"] if on else C["card2"]), C["faint"]
        edge = track if on else C["border"]
        for x0 in (0, w - h):
            self.create_oval(x0, 0, x0 + h - 1, h - 1, fill=track, outline=edge)
        self.create_rectangle(r, 0, w - r, h - 1, fill=track, outline="")
        self.create_line(r, 0, w - r, 0, fill=edge)
        self.create_line(r, h - 1, w - r, h - 1, fill=edge)
        pad = max(3, h // 6)
        cx = w - r if on else r
        self.create_oval(cx - r + pad, pad, cx + r - pad, h - pad, fill=knob, outline="")


_SCROLLERS = []   # (canvas, inner) of every scrollable page, for the mouse wheel


def _dropdown_open(widget):
    """Is any combobox's drop-down list showing? (its popdown toplevel is mapped)"""
    try:
        tops = widget.tk.splitlist(widget.tk.call("wm", "stackorder", "."))
        return any(".popdown" in str(t) and widget.tk.call("winfo", "ismapped", str(t)) for t in tops)
    except tk.TclError:
        return False


def _wheel(event):
    """Mouse wheel anywhere on a scrollable page scrolls that page (when it's taller than the window)."""
    w = str(event.widget)
    if ".popdown" in w:
        # the wheel over an open dropdown's list scrolls that list; the page under it stays where it is (the list is
        # a child of the combobox, so it would otherwise move the page and leave the open list floating elsewhere)
        return None
    if _dropdown_open(event.widget):
        return "break"      # a dropdown is open: the page stays still under it, wherever the pointer is
    for canvas, inner in _SCROLLERS:
        if (w == str(canvas) or w.startswith(str(inner))) and canvas.winfo_ismapped():
            if inner.winfo_reqheight() > canvas.winfo_height():
                canvas.yview_scroll(int(-event.delta / 120) or (-1 if event.delta > 0 else 1), "units")
            return "break"
    return None


def _user_sizing(widget):
    """True while the left mouse button is down (the window's edge being dragged)."""
    if sys.platform != "win32":
        return False
    try:
        return bool(ctypes.windll.user32.GetAsyncKeyState(0x01) & 0x8000)
    except Exception:
        return False


def scrollable(parent):
    """A page that scrolls when it doesn't fit (short laptop screens). Returns the frame to build into; pack
    `frame.outer`. The scrollbar only shows while the content is taller than the window, and the content fills the
    window's height otherwise, so pages lay out exactly as before on a big screen."""
    outer = ttk.Frame(parent)
    canvas = tk.Canvas(outer, bg=C["bg"], highlightthickness=0, bd=0)
    bar = ttk.Scrollbar(outer, orient="vertical", command=canvas.yview)
    # the scrollbar's place is always kept (an empty strip while it's hidden), so showing or hiding it never changes
    # the page's width: a narrower page rewraps its text taller, which used to show and hide the bar in a loop
    spacer = tk.Frame(outer, bg=C["bg"], width=bar.winfo_reqwidth() + 6)
    spacer.pack(side="right", fill="y")
    inner = ttk.Frame(canvas)
    win = canvas.create_window(0, 0, window=inner, anchor="nw")
    canvas.configure(yscrollcommand=bar.set)
    canvas.pack(side="left", fill="both", expand=True)

    pending = {"id": None, "grow": False, "need": None}

    def grow(need, have, exact=False):
        """Make the window taller so the page fits, as far as the screen allows (not when maximized or hidden);
        exact (a page opening): also shorter, so the window is just the page's size. True if it changed."""
        root = outer.winfo_toplevel()
        try:
            if not outer.winfo_ismapped() or root.state() == "zoomed":
                return False
            limit = root.winfo_screenheight() - 90          # taskbar + a margin
            h = root.winfo_height()
            new = min(limit, h + (need - have) + 4)
            if exact:
                new = max(new, min(480, limit))                # never smaller than the launcher's minimum
                if abs(new - h) <= 4:
                    return False
            elif new <= h:
                return False
            y = root.winfo_y()
            y = min(y, max(0, limit - new + 40))              # keep the bottom on the screen (above the taskbar)
            root.geometry(f"{root.winfo_width()}x{new}+{root.winfo_x()}+{y}")
            root._auto_h = new                                # the height the launcher chose (not the user)
            return True
        except tk.TclError:
            return False

    def layout(_=None):
        root = outer.winfo_toplevel()
        # a resize the launcher asked for that hasn't reached the window yet: measuring now would read the old
        # height and overshoot (the window then bounced between two sizes); look again once it has
        asked = getattr(root, "_auto_h", None)
        if asked and abs(root.winfo_height() - asked) > 2 and pending.get("waits", 0) < 20:
            pending["waits"] = pending.get("waits", 0) + 1
            pending["id"] = canvas.after(30, layout)
            return
        pending["waits"] = 0
        try:
            root.update_idletasks()                         # the page's own size, after that resize
        except tk.TclError:
            return
        need, have = inner.winfo_reqheight(), canvas.winfo_height()
        hand = getattr(root, "_sized_by_hand", False)
        changed = pending["grow"] == "content" and need != pending["need"]
        # a page opening, or its content getting taller or shorter, fits the window to it exactly, until the
        # window is resized by hand; after that it only grows when the content no longer fits
        if pending["grow"] == "map":
            root._sized_by_hand = hand = False              # opening a page fits it again
        pending_exact = not hand                            # fit the page exactly (the window follows it)
        may_grow = changed
        pending["id"], pending["grow"], pending["need"] = None, False, need
        canvas.itemconfigure(win, width=canvas.winfo_width(), height=max(need, have))
        canvas.configure(scrollregion=(0, 0, canvas.winfo_width(), max(need, have)))
        # need > 100: a page that has just been shown may not have measured its content yet
        if pending_exact and have > 1 and need > 100 and abs(need - have) > 4 and grow(need, have, exact=True):
            return                                          # the window's <Configure> lays out again
        if need > have > 1:
            if may_grow and grow(need, have):
                return                                      # the window's <Configure> lays out again
            if not bar.winfo_ismapped():
                spacer.pack_forget()
                bar.pack(side="right", fill="y", padx=(6, 0), before=canvas)
        else:
            if bar.winfo_ismapped():
                bar.pack_forget()
                spacer.pack(side="right", fill="y", before=canvas)
                canvas.yview_moveto(0)

    def schedule(_=None, may_grow=False):
        # one layout after the burst of <Configure> events (rewrapping labels fire many), not one per event
        if may_grow and pending["grow"] != "map":
            pending["grow"] = may_grow
        if pending["id"] is None:
            pending["id"] = canvas.after(30, layout)

    # the window grows to fit only when a page opens or its content changes; resizing the window by hand never
    # makes it grow back (that fought the mouse: the window jumped back and forth while being resized)
    def resized(e):
        root = outer.winfo_toplevel()
        # the window's edge dragged: the mouse is down and the height isn't the one the launcher set
        if _user_sizing(outer) and abs(root.winfo_height() - getattr(root, "_auto_h", root.winfo_height())) > 4:
            root._sized_by_hand = True
        schedule(e)

    def watch():
        # the page's frame has a fixed height inside the canvas, so a card getting taller or shorter fires no
        # <Configure>: look at what the content needs a few times a second instead
        try:
            if outer.winfo_ismapped() and pending["need"] is not None and inner.winfo_reqheight() != pending["need"]:
                schedule(None, may_grow=False if _user_sizing(outer) else "content")
            canvas.after(300, watch)
        except tk.TclError:
            pass                                            # the window is gone
    canvas.after(1000, watch)

    canvas.bind("<Configure>", resized)
    inner.bind("<Configure>", lambda e: schedule(e, may_grow=False if _user_sizing(outer) else "content"))
    outer.bind("<Map>", lambda e: schedule(e, may_grow="map"))
    if not _SCROLLERS:
        root = parent.winfo_toplevel()
        root.bind_all("<MouseWheel>", _wheel, add="+")
        # a closed dropdown under the pointer scrolls the page instead of changing its value by accident
        root.bind_class("TCombobox", "<MouseWheel>", _wheel)
    _SCROLLERS.append((canvas, inner))
    inner.outer = outer
    return inner


def autowrap(label, ref=None, reserve=None, minimum=60):
    """Wrap a label to the width it really gets instead of a fixed wraplength, so longer translations (Korean, ...)
    wrap instead of being cut off at the card's edge. The width is ref's (default: the label's parent) minus
    reserve() pixels: whatever else shares the row (a button, padding)."""
    ref = ref or label.master

    def fit(_=None):
        width = ref.winfo_width() - (reserve() if reserve else 0)
        if width > 1:
            want = max(minimum, width)
            if int(str(label.cget("wraplength") or 0)) != want:
                label.configure(wraplength=want)

    ref.bind("<Configure>", fit, add="+")
    label.configure(wraplength=minimum * 3)   # a sane width until the first layout pass measures the real one
    return label


def card(parent, padding=16):
    """A flat card: a 1-px border around a padded surface. Returns the inner frame."""
    outer = tk.Frame(parent, bg=C["border"], highlightthickness=0, bd=0)
    inner = ttk.Frame(outer, style="Card.TFrame", padding=padding)
    inner.pack(fill="both", expand=True, padx=1, pady=1)
    inner.outer = outer
    return inner


def tooltip(widget, text):
    """A small hint that shows while the pointer rests on widget (for notes there is no room for on the page)."""
    state = {"win": None, "job": None}

    def show():
        state["job"] = None
        if state["win"] or not widget.winfo_ismapped():
            return
        tw = tk.Toplevel(widget)
        tw.wm_overrideredirect(True)
        tw.attributes("-topmost", True)
        tk.Label(tw, text=text, justify="left", wraplength=360, bg=C.get("card", "#1c2330"),
                 fg=C.get("text", "#e6e6e6"), bd=1, relief="solid", padx=8, pady=5).pack()
        tw.update_idletasks()
        x = widget.winfo_rootx()
        y = widget.winfo_rooty() + widget.winfo_height() + 4
        tw.geometry(f"+{x}+{y}")
        state["win"] = tw

    def enter(_=None):
        if not state["job"]:
            state["job"] = widget.after(450, show)

    def leave(_=None):
        if state["job"]:
            widget.after_cancel(state["job"])
            state["job"] = None
        if state["win"]:
            state["win"].destroy()
            state["win"] = None

    widget.bind("<Enter>", enter, add="+")
    widget.bind("<Leave>", leave, add="+")
    widget.bind("<ButtonPress>", leave, add="+")
