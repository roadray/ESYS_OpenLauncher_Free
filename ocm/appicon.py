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


def _inside_circle(x, y, cx, cy, radius):
    return (x - cx) ** 2 + (y - cy) ** 2 <= radius ** 2


def _monogram(size):
    """Draw a distinctive ESYS launcher mark with a dark navy field and cyan lettering."""
    pixels = bytearray(size * size * 4)
    center = (size - 1) / 2
    outer, ring, inner = (0.485, 0.445, 0.405)
    for y in range(size):
        for x in range(size):
            dx, dy = (x - center) / size, (y - center) / size
            radius = math.hypot(dx, dy)
            rgba = (0, 0, 0, 0)
            if radius <= outer:
                if radius > ring:
                    rgba = (166, 190, 211, 255)
                elif radius > inner:
                    rgba = (26, 53, 77, 255)
                else:
                    rgba = (5, 18, 34, 255)
            k = (y * size + x) * 4
            pixels[k:k + 4] = bytes(rgba)

    # ESYS monogram, rasterized from a compact 5x7 vector-like font.
    glyphs = {
        "E": ("11111", "10000", "10000", "11110", "10000", "10000", "11111"),
        "S": ("01111", "10000", "10000", "01110", "00001", "00001", "11110"),
        "Y": ("10001", "10001", "01010", "00100", "00100", "00100", "00100"),
    }
    unit = max(1, size // 48)
    letters = "ESYS" if size >= 32 else "E"
    gap = max(1, unit // 2)
    total = len(letters) * 5 * unit + (len(letters) - 1) * gap
    x0 = int(center - total / 2)
    y0 = int(center - 3.5 * unit)
    for letter in letters:
        for gy, row in enumerate(glyphs[letter]):
            for gx, bit in enumerate(row):
                if bit == "1":
                    for yy in range(unit):
                        for xx in range(unit):
                            px, py = x0 + gx * unit + xx, y0 + gy * unit + yy
                            if 0 <= px < size and 0 <= py < size:
                                k = (py * size + px) * 4
                                pixels[k:k + 4] = bytes((75, 190, 255, 255))
        x0 += 5 * unit + gap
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
    try:
        with open(PNG, "wb") as f:
            f.write(_png(256))
        with open(SMALL_PNG, "wb") as f:
            f.write(_png(40))
        with open(ICO, "wb") as f:
            f.write(_ico())
        return True
    except OSError:
        return False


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


def show_splash(root, duration=2100):
    """Show the ESYS animated startup screen while the main UI initializes."""
    import tkinter as tk

    splash = tk.Toplevel(root)
    splash.overrideredirect(True)
    splash.configure(bg="#071323")
    width, height = 620, 350
    x = max(0, (splash.winfo_screenwidth() - width) // 2)
    y = max(0, (splash.winfo_screenheight() - height) // 2)
    splash.geometry(f"{width}x{height}+{x}+{y}")
    splash.attributes("-topmost", True)
    canvas = tk.Canvas(splash, width=width, height=height, bg="#071323",
                       highlightthickness=1, highlightbackground="#1d4770")
    canvas.pack(fill="both", expand=True)
    logo = tk.PhotoImage(file=PNG)
    canvas.create_image(width // 2, 75, image=logo)
    splash._esys_logo = logo
    canvas.create_text(width // 2, 145, text="ESYS", fill="#f4f7fb",
                       font=("Segoe UI", 17, "bold"))
    canvas.create_text(width // 2, 176, text="ESYS_OpenLauncher_Free",
                       fill="#8db9df", font=("Segoe UI", 14, "bold"))
    canvas.create_text(width // 2, 200, text="E-Sys 코딩 · 진단 런처",
                       fill="#c4d7e9", font=("Malgun Gothic", 10))
    # Sedan side profile and glass.
    canvas.create_polygon(122, 260, 145, 229, 196, 218, 236, 190, 365, 190,
                          408, 224, 477, 235, 500, 258, 492, 281, 132, 281,
                          fill="#155b91", outline="#70bce9", width=2)
    canvas.create_polygon(211, 220, 245, 194, 356, 194, 389, 222,
                          fill="#10263c", outline="#6eaed6", width=2)
    canvas.create_line(300, 195, 300, 221, fill="#477b9e", width=2)
    # Front grille and headlights.
    canvas.create_rectangle(475, 244, 483, 265, fill="#071323", outline="#a9d8f5", width=2)
    canvas.create_rectangle(484, 244, 492, 265, fill="#071323", outline="#a9d8f5", width=2)
    canvas.create_polygon(137, 241, 164, 234, 171, 243, 141, 251,
                          fill="#d9efff", outline="#ffffff")
    wheels = []
    for cx in (218, 410):
        canvas.create_oval(cx - 31, 250, cx + 31, 312, fill="#050a11",
                            outline="#9bb6ca", width=3)
        canvas.create_oval(cx - 19, 262, cx + 19, 300, fill="#8ea5b8",
                            outline="#dce8f1", width=2)
        hub = canvas.create_oval(cx - 6, 275, cx + 6, 287, fill="#173d5b", outline="#e7f2fa")
        spokes = [canvas.create_line(cx, 281, cx, 265, fill="#e6f0f7", width=2) for _ in range(5)]
        wheels.append((cx, spokes))
    road = canvas.create_line(70, 319, 550, 319, fill="#2b4b68", width=2)
    dashes = [canvas.create_line(i, 333, i + 42, 333, fill="#4d789b", width=3)
              for i in range(40, 620, 100)]
    status = canvas.create_text(width // 2, 338, text="ESYS 초기화 중",
                                fill="#6f9ec5", font=("Malgun Gothic", 8, "bold"))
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
