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


ICON_STYLE = "2"   # bump when the mark below changes: installed assets are redrawn once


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
    """Charcoal rounded square with an orange "E" (2x2 supersampled for smooth edges)."""
    pixels = bytearray(size * size * 4)
    top_bg, bottom_bg, edge = (38, 38, 40), (14, 14, 15), (58, 58, 62)
    top_mark, bottom_mark = (255, 160, 80), (255, 106, 0)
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


def show_splash(root, duration=2100):
    """Show the ESYS animated startup screen while the main UI initializes."""
    import tkinter as tk

    splash = tk.Toplevel(root)
    splash.overrideredirect(True)
    splash.configure(bg="#121212")
    width, height = 620, 350
    x = max(0, (splash.winfo_screenwidth() - width) // 2)
    y = max(0, (splash.winfo_screenheight() - height) // 2)
    splash.geometry(f"{width}x{height}+{x}+{y}")
    splash.attributes("-topmost", True)
    canvas = tk.Canvas(splash, width=width, height=height, bg="#121212",
                       highlightthickness=1, highlightbackground="#2b2b2b")
    canvas.pack(fill="both", expand=True)
    logo = tk.PhotoImage(file=PNG)
    canvas.create_image(width // 2, 75, image=logo)
    splash._esys_logo = logo
    canvas.create_text(width // 2, 145, text="ESYS", fill="#f2f2f2",
                       font=("Segoe UI", 17, "bold"))
    canvas.create_text(width // 2, 176, text="ESYS_OpenLauncher_Free",
                       fill="#ff9a4d", font=("Segoe UI", 14, "bold"))
    canvas.create_text(width // 2, 200, text="E-Sys 코딩 · 진단 런처",
                       fill="#a6a6a6", font=("Malgun Gothic", 10))
    # Sedan side profile and glass.
    canvas.create_polygon(122, 260, 145, 229, 196, 218, 236, 190, 365, 190,
                          408, 224, 477, 235, 500, 258, 492, 281, 132, 281,
                          fill="#1f1f1f", outline="#ff7a1a", width=2)
    canvas.create_polygon(211, 220, 245, 194, 356, 194, 389, 222,
                          fill="#2a2a2a", outline="#8a8a8a", width=2)
    canvas.create_line(300, 195, 300, 221, fill="#555555", width=2)
    # Front grille and headlights.
    canvas.create_rectangle(475, 244, 483, 265, fill="#121212", outline="#ff9a4d", width=2)
    canvas.create_rectangle(484, 244, 492, 265, fill="#121212", outline="#ff9a4d", width=2)
    canvas.create_polygon(137, 241, 164, 234, 171, 243, 141, 251,
                          fill="#ffd2a8", outline="#ffffff")
    wheels = []
    for cx in (218, 410):
        canvas.create_oval(cx - 31, 250, cx + 31, 312, fill="#0b0b0b",
                            outline="#6e6e6e", width=3)
        canvas.create_oval(cx - 19, 262, cx + 19, 300, fill="#3a3a3a",
                            outline="#a6a6a6", width=2)
        hub = canvas.create_oval(cx - 6, 275, cx + 6, 287, fill="#ff7a1a", outline="#ffd2a8")
        spokes = [canvas.create_line(cx, 281, cx, 265, fill="#d0d0d0", width=2) for _ in range(5)]
        wheels.append((cx, spokes))
    road = canvas.create_line(70, 319, 550, 319, fill="#2b2b2b", width=2)
    dashes = [canvas.create_line(i, 333, i + 42, 333, fill="#ff7a1a", width=3)
              for i in range(40, 620, 100)]
    status = canvas.create_text(width // 2, 338, text="ESYS 초기화 중",
                                fill="#a6a6a6", font=("Malgun Gothic", 8, "bold"))
    state = {"frame": 0, "closed": False}

    def animate():
        if state["closed"]:
            return
        frame = state["frame"]
        for j, (cx, spokes) in enumerate(wheels):
            angle = frame * 0.20 + j * 0.4
            for k, item in enumerate(spokes):
                a = angle + k * (2 * math.pi / len(spokes))
                canvas.coords(item, cx, 281, cx + 15 * math.sin(a), 281 + 15 * math.cos(a))
        for i, item in enumerate(dashes):
            x1 = ((i * 100 - frame * 5) % 650) - 20
            canvas.coords(item, x1, 333, x1 + 42, 333)
        canvas.itemconfigure(status, text=("ESYS 초기화 중" if frame % 12 < 6 else "ESYS 런처 준비 완료"))
        state["frame"] += 1
        splash.after(45, animate)

    def finish():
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

    animate()
    root.after(duration, finish)
    return splash
