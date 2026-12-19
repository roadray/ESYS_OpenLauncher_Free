"""ESYS application icon and animated startup splash.

The ESYS mark is drawn locally with the Python standard library; no network request,
third-party image package or external artwork is required.
"""
import math
import os
import struct
import sys
import zlib

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
# A source checkout must stay clean: generated branding goes into the ignored workspace.
# Release installs can refresh the bundled assets in place so existing shortcut paths keep working.
ASSETS = (os.path.join(ROOT, "workspace", "branding") if os.path.isdir(os.path.join(ROOT, ".git"))
          else os.path.join(ROOT, "assets"))
ICO = os.path.join(ASSETS, "openlauncher.ico")
PNG = os.path.join(ASSETS, "openlauncher.png")
SMALL_PNG = os.path.join(ASSETS, "openlauncher-40.png")


ICON_STYLE = "3"   # bump when the mark below changes: installed assets are redrawn once


def _mix(a, b, t):
    return tuple(int(round(a[i] + (b[i] - a[i]) * t)) for i in range(len(a)))


def _round_rect(u, v, x0, y0, x1, y1, r):
    """Is (u, v) inside the rounded rectangle (unit coordinates)?"""
    if not (x0 <= u <= x1 and y0 <= v <= y1):
        return False
    cx = min(max(u, x0 + r), x1 - r)
    cy = min(max(v, y0 + r), y1 - r)
    return (u - cx) ** 2 + (v - cy) ** 2 <= r * r


def _mark(u, v):
    """The "E" mark: a spine and three bars whose right ends lean forward. -> True inside."""
    if 0.28 <= u <= 0.41 and 0.25 <= v <= 0.75:
        return True
    for top, bottom, right in ((0.25, 0.37, 0.74), (0.445, 0.555, 0.64), (0.63, 0.75, 0.74)):
        if top <= v <= bottom and 0.28 <= u <= right - (v - top) * 0.45:
            return True
    return False


def _monogram(size):
    """Blue-black rounded square with a blue "E" (2x2 supersampled for smooth edges)."""
    pixels = bytearray(size * size * 4)
    top_bg, bottom_bg, edge = (30, 37, 50), (10, 13, 19), (48, 60, 82)
    top_mark, bottom_mark = (121, 170, 255), (36, 112, 255)
    inset, radius = 0.035, 0.22
    offs = (0.25, 0.75)
    for y in range(size):
        for x in range(size):
            acc = [0, 0, 0, 0]
            for oy in offs:
                for ox in offs:
                    u, v = (x + ox) / size, (y + oy) / size
                    if not _round_rect(u, v, inset, inset, 1 - inset, 1 - inset, radius):
                        continue
                    if not _round_rect(u, v, inset + 0.018, inset + 0.018, 1 - inset - 0.018, 1 - inset - 0.018,
                                       radius - 0.018):
                        c = edge
                    elif _mark(u, v):
                        c = _mix(top_mark, bottom_mark, (v - 0.25) / 0.5)
                    else:
                        c = _mix(top_bg, bottom_bg, v)
                    acc[0] += c[0]; acc[1] += c[1]; acc[2] += c[2]; acc[3] += 255
            n = len(offs) ** 2
            a = acc[3] // n
            rgba = (acc[0] * 255 // acc[3], acc[1] * 255 // acc[3], acc[2] * 255 // acc[3], a) if acc[3] else (0, 0, 0, 0)
            k = (y * size + x) * 4
            pixels[k:k + 4] = bytes(min(255, c) for c in rgba)
    return pixels

def _png(size):
    rgba = _monogram(size)
    raw = b"".join(b"\x00" + bytes(rgba[y * size * 4:(y + 1) * size * 4]) for y in range(size))
    def chunk(kind, data):
        body = kind + data
        return struct.pack(">I", len(data)) + body + struct.pack(">I", zlib.crc32(body) & 0xffffffff)
    return (b"\x89PNG\r\n\x1a\n" +
            chunk(b"IHDR", struct.pack(">2I5B", size, size, 8, 6, 0, 0, 0)) +
            chunk(b"IDAT", zlib.compress(raw, 9)) + chunk(b"IEND", b""))


def _ico():
    """Build a multi-resolution Windows ICO containing PNG-compressed RGBA frames."""
    sizes = (16, 24, 32, 48, 64, 128, 256)
    frames = [_png(n) for n in sizes]
    offset = 6 + 16 * len(frames)
    header = struct.pack("<HHH", 0, 1, len(frames))
    entries = bytearray()
    for n, data in zip(sizes, frames):
        entries.extend(struct.pack("<BBBBHHII", 0 if n == 256 else n,
                                   0 if n == 256 else n, 0, 0, 1, 32, len(data), offset))
        offset += len(data)
    return header + entries + b"".join(frames)


def ensure_esys_assets():
    """Create PNG/ICO assets from vector-like geometry using only the standard library."""
    os.makedirs(ASSETS, exist_ok=True)
    stamp = os.path.join(ASSETS, "icon_style.txt")
    try:
        if all(os.path.exists(p) for p in (PNG, SMALL_PNG, ICO)) and open(stamp).read().strip() == ICON_STYLE:
            return True                                   # already drawn in this style
    except OSError:
        pass
    try:
        with open(PNG, "wb") as f:
            f.write(_png(256))
        with open(SMALL_PNG, "wb") as f:
            f.write(_png(40))
        with open(ICO, "wb") as f:
            f.write(_ico())
        with open(stamp, "w") as f:
            f.write(ICON_STYLE + "\n")
        return True
    except OSError:
        return False


def shortcut_ico():
    """The icon file shortcuts use: named after the icon style, so Windows (which caches a shortcut's icon by its
    path) shows a redrawn icon at once instead of the old picture it remembers for openlauncher.ico."""
    path = os.path.join(ASSETS, f"openlauncher-s{ICON_STYLE}.ico")
    if not os.path.exists(path):
        try:
            ensure_esys_assets()
            with open(ICO, "rb") as src, open(path, "wb") as dst:
                dst.write(src.read())
        except OSError:
            return ICO
    return path


def refresh_shell_icons():
    """Ask Explorer to redraw icons (desktop and Start menu) after a shortcut's icon changed."""
    if sys.platform == "win32":
        try:
            import ctypes
            ctypes.windll.shell32.SHChangeNotify(0x08000000, 0x0000, None, None)   # SHCNE_ASSOCCHANGED
        except Exception:  # noqa: BLE001 - cosmetic only
            pass


def set_app_id(app_id="ESYS_OpenLauncher_Free.Launcher"):
    """Group the app's windows under its own Windows taskbar identity."""
    if sys.platform == "win32":
        try:
            import ctypes
            ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(app_id)
        except Exception:  # noqa: BLE001 - cosmetic only
            pass


def apply(win):
    """Set the generated ESYS launcher icon on a Tk / Toplevel window."""
    ensure_esys_assets()
    try:
        import tkinter as tk
        if sys.platform == "win32" and os.path.exists(ICO):
            win.iconbitmap(default=ICO)
        if os.path.exists(PNG):
            win._ocm_icon = tk.PhotoImage(file=PNG)
            win.iconphoto(True, win._ocm_icon)
    except Exception:  # noqa: BLE001 - cosmetic only
        pass
    if sys.platform == "win32":
        # Tk only sets its window class's icon; the taskbar reads the window's own (WM_GETICON) and, with none,
        # shows pythonw.exe's Python icon. Give the frame window both sizes once it exists (and again a bit later).
        for delay in (0, 300, 1500):
            try:
                win.after(delay, lambda: set_window_icon(win))
            except Exception:  # noqa: BLE001
                pass


def set_window_icon(win):
    """WM_SETICON (big and small) from openlauncher.ico on a Tk window's frame, for the taskbar and Alt+Tab."""
    if sys.platform != "win32" or not os.path.exists(ICO):
        return False
    try:
        import ctypes
        u = ctypes.windll.user32
        u.LoadImageW.restype = ctypes.c_void_p
        u.LoadImageW.argtypes = [ctypes.c_void_p, ctypes.c_wchar_p, ctypes.c_uint, ctypes.c_int, ctypes.c_int, ctypes.c_uint]
        u.SendMessageW.restype = ctypes.c_ssize_t
        u.SendMessageW.argtypes = [ctypes.c_void_p, ctypes.c_uint, ctypes.c_size_t, ctypes.c_void_p]
        hwnd = int(win.wm_frame(), 16)
        icons = getattr(win, "_ocm_hicons", None)
        if not icons:          # loaded once per window, kept for its life (the window uses the handles)
            big = u.LoadImageW(None, ICO, 1, u.GetSystemMetrics(11), u.GetSystemMetrics(12), 0x10)    # SM_CXICON
            small = u.LoadImageW(None, ICO, 1, u.GetSystemMetrics(49), u.GetSystemMetrics(50), 0x10)  # SM_CXSMICON
            if not big or not small:
                return False
            icons = win._ocm_hicons = (big, small)
        u.SendMessageW(hwnd, 0x80, 1, icons[0])   # WM_SETICON ICON_BIG
        u.SendMessageW(hwnd, 0x80, 0, icons[1])   # ICON_SMALL
        return True
    except Exception:  # noqa: BLE001 - cosmetic only
        return False


SPLASH_TEXTS = {
    "ko": ("E-Sys 코딩 · 진단 런처", ("설정 불러오는 중", "라벨 준비 중", "화면 준비 중")),
    "de": ("E-Sys Codier- und Diagnose-Launcher", ("Einstellungen werden geladen", "Labels werden vorbereitet",
                                                  "Oberfläche wird vorbereitet")),
    "en": ("E-Sys coding and diagnostics launcher", ("Loading settings", "Preparing labels", "Preparing the window")),
}


def _hex(c):
    return "#%02x%02x%02x" % tuple(max(0, min(255, int(round(v)))) for v in c)


def _splash_language():
    """The launcher's UI language before its settings are loaded (config.json's ui_language, else Korean)."""
    try:
        import json
        with open(os.path.join(ROOT, "config.json"), encoding="utf-8") as f:
            lang = json.load(f).get("ui_language") or "ko"
        return lang if lang in SPLASH_TEXTS else "en"
    except (OSError, ValueError):
        return "ko"


# the start screens' look (launcher: show_splash below; E-Sys: esys/splash.js draws the same picture in Java)
SPLASH_BG, SPLASH_CHECK = (0x0F, 0x12, 0x18), (0x15, 0x1A, 0x22)
SPLASH_BLUE, SPLASH_BLUE_SOFT, SPLASH_GRAY = (0x2F, 0x7B, 0xFF), (0x7F, 0xB0, 0xFF), (0x56, 0x62, 0x7A)
SPLASH_TRACK, SPLASH_EDGE = (0x1C, 0x23, 0x30), (0x26, 0x30, 0x42)


def _logo_photo(tk, size):
    """The launcher mark as a Tk image of size x size (drawn now, so it is sharp at any size)."""
    import base64
    return tk.PhotoImage(data=base64.b64encode(_png(size)).decode("ascii"), format="png")


def show_splash(root, duration=2100):
    """The launcher's start screen while its window is built: a fine check pattern, two diagonal stripes sliding in
    behind the large launcher mark, the name, and a light gliding along a thin line; fading in and out (same picture as
    E-Sys's start screen, esys/splash.js)."""
    import tkinter as tk

    lang = _splash_language()
    subtitle, steps = SPLASH_TEXTS[lang]
    ui_font = "Malgun Gothic" if lang == "ko" else "Segoe UI"
    try:
        with open(os.path.join(ROOT, "VERSION"), encoding="utf-8") as f:
            version = f.read().strip()
    except OSError:
        version = ""

    splash = tk.Toplevel(root)
    splash.overrideredirect(True)
    width, height = 560, 315
    x = max(0, (splash.winfo_screenwidth() - width) // 2)
    y = max(0, (splash.winfo_screenheight() - height) // 2)
    splash.geometry(f"{width}x{height}+{x}+{y}")
    splash.configure(bg=_hex(SPLASH_BG))
    splash.attributes("-topmost", True)
    try:
        splash.attributes("-alpha", 0.0)
    except tk.TclError:
        pass
    canvas = tk.Canvas(splash, width=width, height=height, bg=_hex(SPLASH_BG), highlightthickness=0)
    canvas.pack(fill="both", expand=True)

    # fine check pattern: one 8x8 tile repeated over the whole window
    try:
        tile = tk.PhotoImage(width=8, height=8)
        tile.put(_hex(SPLASH_BG), to=(0, 0, 8, 8))
        tile.put(_hex(SPLASH_CHECK), to=(0, 0, 4, 4))
        tile.put(_hex(SPLASH_CHECK), to=(4, 4, 8, 8))
        texture = tk.PhotoImage(width=width, height=height)
        texture.tk.call(texture, "copy", tile, "-to", 0, 0, width, height)
        canvas.create_image(0, 0, image=texture, anchor="nw")
        splash._esys_texture = (tile, texture)
    except tk.TclError:
        pass
    # two stripes leaning forward behind the mark (they slide in from the left)
    blue_pts = [170, 200, 225, 36, 265, 36, 210, 200]
    gray_pts = [228, 200, 283, 36, 301, 36, 246, 200]
    stripes = [(canvas.create_polygon(*blue_pts, fill=_hex(_mix(SPLASH_BG, SPLASH_BLUE, 0.88)), outline=""), blue_pts),
               (canvas.create_polygon(*gray_pts, fill=_hex(_mix(SPLASH_BG, SPLASH_GRAY, 0.75)), outline=""), gray_pts)]
    cx, cy, logo_size = 336, 118, 104
    try:
        logo = _logo_photo(tk, logo_size)
        canvas.create_image(cx, cy, image=logo)
        splash._esys_logo = logo
    except tk.TclError:
        pass
    mid = width // 2
    canvas.create_text(mid, 226, text="ESYS_OpenLauncher_Free", fill="#eef2f8", font=("Segoe UI", -24, "bold"))
    canvas.create_text(mid, 250, text=subtitle, fill=_hex(SPLASH_BLUE_SOFT), font=(ui_font, -12))
    # progress line: a thin track and a light gliding along it (segments shading out to both ends)
    bx0, bx1, by = mid - 120, mid + 120, 272
    canvas.create_line(bx0, by, bx1, by, fill=_hex(SPLASH_TRACK), width=3, capstyle="round")
    glide = []
    for k in range(18):
        glide.append(canvas.create_line(0, by, 0, by, width=3, fill=_hex(
            _mix(SPLASH_TRACK, SPLASH_BLUE, math.sin(math.pi * (k + 0.5) / 18) ** 1.4))))
    status = canvas.create_text(mid, 292, text=steps[0], fill="#a3adbc", font=(ui_font, -12))
    if version:
        canvas.create_text(width - 14, height - 12, text=version, anchor="e", fill="#697586", font=("Segoe UI", -11))
    canvas.create_rectangle(0, 0, width - 1, height - 1, outline=_hex(SPLASH_EDGE))
    state = {"frame": 0, "closed": False, "alpha": 0.0, "fading": False}

    def animate():
        if state["closed"]:
            return
        f = state["frame"]
        t = f * 0.033       # ~33 ms a frame
        slide = (1 - min(1.0, t / 0.55)) ** 3 * 60          # stripes: 60 px to the left, easing into place
        for item, pts in stripes:
            canvas.coords(item, *[v - slide if i % 2 == 0 else v for i, v in enumerate(pts)])
        span = bx1 - bx0
        lw = span * 0.3
        lx = bx0 + (span + lw) * ((t * 0.45) % 1) - lw
        seg = lw / len(glide)
        for k, item in enumerate(glide):
            a, b = lx + k * seg, lx + (k + 1) * seg
            a, b = max(a, bx0), min(b, bx1)
            canvas.coords(item, a, by, b if b > a else a, by)
            canvas.itemconfigure(item, state="normal" if b > a else "hidden")
        canvas.itemconfigure(status, text=steps[min(len(steps) - 1, int(t / 0.8))])
        if not state["fading"] and state["alpha"] < 1:
            state["alpha"] = min(1.0, state["alpha"] + 0.12)
            try:
                splash.attributes("-alpha", state["alpha"])
            except tk.TclError:
                pass
        state["frame"] += 1
        splash.after(33, animate)

    def finish():
        state["fading"] = True

        def fade():
            state["alpha"] -= 0.15
            if state["alpha"] > 0:
                try:
                    splash.attributes("-alpha", state["alpha"])
                except tk.TclError:
                    pass
                splash.after(25, fade)
                return
            state["closed"] = True
            try:
                splash.destroy()
            except tk.TclError:
                pass
            try:
                root.deiconify()
                root.lift()
            except tk.TclError:
                pass
        fade()

    animate()
    root.after(duration, finish)
    return splash
