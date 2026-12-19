r"""Frozen and source entry point for ESYS_OpenLauncher_Free.

Source install: imports openlauncher.py next to this file and starts the window.

Windows EXE (PyInstaller onedir, installer/Build-EXE.ps1): the launcher's own files (openlauncher.py, ocm\, esys\,
data\, ...) sit as plain files in the EXE's _internal folder, and they are loaded from there exactly like a source
install, so every path (config.ROOT, ocm\, data\, workspace\) is the same. The EXE also stands in for python.exe:
the launcher and E-Sys start helper scripts as "<python> -u ocm\some_tool.py args" (definition builds, vehicle
profile labels, the BimmerCode tools), and here sys.executable is the EXE, so

    ESYS_OpenLauncher_Free.exe [-u] <script.py> [args...]

runs that script (openlauncher.py itself starts the window). Nothing is downloaded: the standalone Nashorn for
E-Sys on Java 17 is in _internal\lib\nashorn (bundled by the build), so the EXE works offline.
"""
from __future__ import annotations

import os
import sys
import traceback
from pathlib import Path

FROZEN = bool(getattr(sys, "frozen", False))
ROOT = Path(getattr(sys, "_MEIPASS", "")) if FROZEN else Path(__file__).resolve().parent
LOG = ROOT / "workspace" / "logs" / "launcher_startup.log"
# python.exe options the launcher may put before the script; the EXE accepts and ignores them
INTERPRETER_FLAGS = {"-u", "-B", "-E", "-s", "-S", "-I", "-O", "-OO", "-X", "-W"}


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


def split_args(argv):
    """(script or None, its arguments): python.exe's options before the script are dropped."""
    args = list(argv)
    while args and (args[0] in INTERPRETER_FLAGS or (args[0][:2] in ("-X", "-W") and len(args[0]) > 2)):
        flag = args.pop(0)
        if flag in ("-X", "-W") and args:      # "-X utf8", "-W ignore": the value too
            args.pop(0)
    if args and args[0].lower().endswith((".py", ".pyw")):
        return args[0], args[1:]
    return None, args


def std_streams() -> None:
    """A windowed EXE has no sys.stdout / sys.stderr: take the handles the parent gave (pipes when the launcher reads
    a tool's output), so print() reaches it; unbuffered like python -u."""
    import io
    try:
        import ctypes
        import msvcrt
        k32 = ctypes.windll.kernel32
        k32.GetStdHandle.restype = ctypes.c_void_p
    except Exception:
        return
    enc = os.environ.get("PYTHONIOENCODING", "utf-8").split(":")[0] or "utf-8"
    for name, std in (("stdin", -10), ("stdout", -11), ("stderr", -12)):
        if getattr(sys, name) is not None:
            continue
        stream = None
        try:
            h = k32.GetStdHandle(std)
            if h and h != ctypes.c_void_p(-1).value:
                fd = msvcrt.open_osfhandle(h, os.O_RDONLY if name == "stdin" else os.O_WRONLY)
                raw = io.FileIO(fd, "r" if name == "stdin" else "w", closefd=False)
                stream = io.TextIOWrapper(raw if name == "stdin" else raw, encoding=enc, errors="replace",
                                          line_buffering=name != "stdin", write_through=name != "stdin")
        except Exception:
            stream = None
        if stream is None:
            stream = open(os.devnull, "r" if name == "stdin" else "w", encoding=enc)
        setattr(sys, name, stream)


def run_script(script: str, args) -> int:
    """Run one of the launcher's Python tools in this process, as python.exe would."""
    import runpy
    std_streams()
    script = os.path.abspath(script)
    sys.argv = [script] + list(args)
    sys.path.insert(0, os.path.dirname(script))
    try:
        runpy.run_path(script, run_name="__main__")
        return 0
    except SystemExit as e:
        code = e.code
        if code is None or isinstance(code, int):
            return code or 0
        print(code, file=sys.stderr)
        return 1
    except Exception:
        traceback.print_exc()
        return 1
    finally:
        for s in (sys.stdout, sys.stderr):
            try:
                s.flush()
            except Exception:
                pass


def load_launcher():
    """openlauncher.py as a module, from its file (in the EXE: _internal\\openlauncher.py, not a frozen copy)."""
    import importlib
    if str(ROOT) not in sys.path:
        sys.path.insert(0, str(ROOT))
    return importlib.import_module("openlauncher")


def self_test() -> int:
    """Build-time check of the packaged EXE (installer/Build-EXE.ps1): the launcher loads, every module its tools
    import is bundled, the shipped files and the standalone Nashorn are there (nothing left to download)."""
    openlauncher = load_launcher()
    required = ("OpenLauncher", "appicon", "config", "esys", "pipeline", "updater", "i18n")
    missing = [name for name in required if not hasattr(openlauncher, name)]
    if missing:
        raise RuntimeError("Missing launcher components: " + ", ".join(missing))
    import importlib
    needed = (ROOT / "ocm" / "exe_modules.txt")
    if needed.is_file():
        absent = []
        for name in needed.read_text(encoding="utf-8").split():
            try:
                importlib.import_module(name)
            except ImportError:
                absent.append(name)
        if absent:
            raise RuntimeError("Python modules not bundled: " + ", ".join(absent))
    for rel in ("data/fa/codes.tsv.gz", "esys/agent.js", "ocm/runtime_defs.py", "VERSION"):
        if not (ROOT / rel).is_file():
            raise RuntimeError("Missing file: " + rel)
    if FROZEN:
        esys = openlauncher.esys
        if not esys._jars_in(esys.NASHORN_DIR):
            raise RuntimeError("The standalone Nashorn is not bundled (lib\\nashorn)")
    return 0


def approved() -> bool:
    """An EXE built with -RequireLicense runs only with a valid approval key for this PC (ocm/pclicense.py: checked
    with the approval server at each start, the saved period counts offline). Other builds: always True."""
    if not FROZEN:
        return True
    sys.path.insert(0, str(ROOT / "ocm"))
    import pclicense
    lang = ""
    try:
        import json
        lang = json.loads((ROOT / "config.json").read_text(encoding="utf-8")).get("ui_language") or ""
    except (OSError, ValueError):
        pass
    if lang not in pclicense.LANGS:
        lang = pclicense.windows_lang()
    icon = ROOT / "assets" / "openlauncher.ico"
    return pclicense.ensure(str(ROOT), lang, icon=str(icon) if icon.is_file() else None)


def main() -> int:
    script, args = split_args(sys.argv[1:])
    if "--self-test" in args and script is None:
        return self_test()
    if "--uninstall" in args and script is None:     # Settings > Apps > Uninstall (EXE install, setup_gui.py)
        return load_launcher().uninstall_from_apps()
    if not approved():
        return 1
    if script and os.path.basename(script).lower() != "openlauncher.py":
        return run_script(script, args)
    # the launcher window (also for "<exe> openlauncher.py": restart and desktop shortcuts)
    return load_launcher().run()   # one launcher at a time: a second start says so and shows the open window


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
