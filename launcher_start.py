"""Frozen and source entry point for ESYS_OpenLauncher_Free.

Importing the application as a normal Python module lets PyInstaller analyze
and bundle it as executable code. Do not use runpy.run_path here: in a frozen
onedir build the bundled module may live inside _internal and runpy can treat
the .py resource as an archive/directory, producing "can't find __main__".
"""
from __future__ import annotations

import os
import sys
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
        "ESYS_OpenLauncher_Free could not start.\n\n"
        "The full error details were saved to:\n"
        f"{log_path}\n\n"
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


def main() -> int:
    # A direct import is visible to PyInstaller's module analysis and bundles
    # the launcher as Python bytecode instead of treating openlauncher.py as data.
    import openlauncher

    if "--self-test" in sys.argv:
        # Build-time smoke test: verify the frozen executable can import the
        # complete GUI module and its core dependencies without opening a window.
        required = ("OpenLauncher", "appicon", "config", "esys", "pipeline", "updater", "i18n")
        missing = [name for name in required if not hasattr(openlauncher, name)]
        if missing:
            raise RuntimeError("Missing launcher components: " + ", ".join(missing))
        return 0

    return openlauncher.run()   # one launcher at a time: a second start says so and shows the open window


if __name__ == "__main__":
    # SystemExit(0) is the normal result of closing the Tk window. Keep it
    # outside the startup-error handler so a clean shutdown is never reported
    # as a traceback or startup failure.
    try:
        exit_code = main()
    except Exception:
        report_startup_error()
        raise
    raise SystemExit(exit_code)
