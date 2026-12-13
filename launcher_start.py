"""Visible error reporting for ESYS_OpenLauncher_Free startup.

The normal launcher is started with pythonw.exe, so uncaught exceptions would
otherwise close silently. This wrapper records the full traceback and shows it.
"""
from __future__ import annotations

import os
import runpy
import traceback
from pathlib import Path

ROOT = Path(__file__).resolve().parent
LOG = ROOT / "workspace" / "logs" / "launcher_startup.log"


def report_startup_error() -> None:
    details = traceback.format_exc()
    try:
        LOG.parent.mkdir(parents=True, exist_ok=True)
        LOG.write_text(details, encoding="utf-8")
    except Exception:
        fallback = Path(os.environ.get("LOCALAPPDATA", str(ROOT))) / "ESYS_OpenLauncher_Free-startup-error.log"
        try:
            fallback.write_text(details, encoding="utf-8")
        except Exception:
            fallback = None

    message = (
        "ESYS_OpenLauncher_Free could not start.\n\n"
        "The full error details were saved to:\n"
        f"{LOG if LOG.exists() else fallback}\n\n"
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
        # Last-resort fallback for environments where Tk itself cannot initialize.
        try:
            import ctypes
            ctypes.windll.user32.MessageBoxW(0, message, "ESYS_OpenLauncher_Free - Startup error", 0x10)
        except Exception:
            pass


if __name__ == "__main__":
    try:
        runpy.run_path(str(ROOT / "openlauncher.py"), run_name="__main__")
    except BaseException:
        report_startup_error()
