"""Frozen and source entry point for ESYS_OpenLauncher_Free.

Importing the application as a normal Python module lets PyInstaller analyze
and bundle it as executable code. Do not use runpy.run_path here: in a frozen
onedir build the bundled module may live inside _internal and runpy can treat
the .py resource as an archive/directory, producing "can't find __main__".
"""
from __future__ import annotations

import os
import traceback
from pathlib import Path

ROOT = Path(__file__).resolve().parent
LOG = ROOT / "workspace" / "logs" / "launcher_startup.log"


def report_startup_error() -> None:
    details = traceback.format_exc()
    fallback = Path(os.environ.get("LOCALAPPDATA", str(ROOT))) / "ESYS_OpenLauncher_Free-startup-error.log"
    log_path = LOG
    try:
        LOG.parent.mkdir(parents=True, exist_ok=True)
        LOG.write_text(details, encoding="utf-8")
    except Exception:
        log_path = fallback
        try:
            fallback.write_text(details, encoding="utf-8")
        except Exception:
            pass

    message = (
        "ESYS_OpenLauncher_Free could not start.\\n\\n"
        "The full error details were saved to:\\n"
        f"{log_path}\\n\\n"
        "Please send that log file for troubleshooting."
    )
    try:
        import tkinter as tk
        from tkinter import messagebox

        root = tk.Tk()
        root.withdraw()
        messagebox.showerror("ESYS_OpenLauncher_Free - Startup error", message)
        root.destroy()
    except Exception:
        try:
            import ctypes
            ctypes.windll.user32.MessageBoxW(0, message, "ESYS_OpenLauncher_Free - Startup error", 0x10)
        except Exception:
            pass


if __name__ == "__main__":
    try:
        # A direct import is visible to PyInstaller's module analysis.
        import openlauncher

        openlauncher.appicon.set_app_id()
        openlauncher.OpenLauncher().mainloop()
    except BaseException:
        report_startup_error()
