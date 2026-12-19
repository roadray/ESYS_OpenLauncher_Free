#!/usr/bin/env python3
r"""Prepare the offline Windows EXE build (run by installer\Build-EXE.ps1 with the build's Python).

    python installer\exe_prepare.py <work dir>

Writes into <work dir>:
  nashorn\            the standalone Nashorn for E-Sys on Java 15+ (lib\nashorn of a git clone, else downloaded from
                      esys.NASHORN_URL), every file checked against esys.NASHORN_FILES: bundled as _internal\lib\nashorn
                      so the EXE never downloads it
  exe_modules.txt     every standard-library module the launcher and its tools import (openlauncher.py, ocm\*.py):
                      PyInstaller only sees what launcher_start.py imports, and the tools run from plain .py files
                      inside the EXE (launcher_start.run_script), so each of these is passed as --hidden-import
"""
import ast
import hashlib
import os
import shutil
import sys
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "ocm"))
import esys  # noqa: E402


def nashorn(dest):
    os.makedirs(dest, exist_ok=True)
    local = os.path.join(ROOT, "lib", "nashorn")
    for name, (size, sha) in esys.NASHORN_FILES.items():
        out = os.path.join(dest, name)
        src = os.path.join(local, name)
        if os.path.isfile(src):
            shutil.copyfile(src, out)
        elif not (os.path.isfile(out) and os.path.getsize(out) == size):
            url = esys.NASHORN_URL.format(name)
            print("Downloading", url, flush=True)
            with urllib.request.urlopen(url, timeout=120) as r, open(out, "wb") as f:
                f.write(r.read())
        data = open(out, "rb").read()
        if len(data) != size or hashlib.sha256(data).hexdigest() != sha:
            os.remove(out)
            raise SystemExit(f"{name}: size or SHA-256 doesn't match esys.NASHORN_FILES")
    print("Nashorn:", len(esys.NASHORN_FILES), "files checked in", dest)


def modules():
    """Standard-library modules imported anywhere in the launcher's Python files (dotted names kept)."""
    files = [os.path.join(ROOT, "openlauncher.py"), os.path.join(ROOT, "launcher_start.py")]
    files += [os.path.join(ROOT, "ocm", f) for f in os.listdir(os.path.join(ROOT, "ocm")) if f.endswith(".py")]
    local = {os.path.splitext(os.path.basename(f))[0] for f in files}
    stdlib = set(sys.stdlib_module_names)
    found = set()
    for f in files:
        tree = ast.parse(open(f, encoding="utf-8").read(), f)
        for node in ast.walk(tree):
            names = []
            if isinstance(node, ast.Import):
                names = [a.name for a in node.names]
            elif isinstance(node, ast.ImportFrom) and node.module and not node.level:
                names = [node.module] + [node.module + "." + a.name for a in node.names]
            for n in names:
                top = n.split(".")[0]
                if top in local or top not in stdlib:
                    continue          # the launcher's own modules ship as files; third-party ones are optional
                parts = n.split(".")
                for i in range(1, len(parts) + 1):   # "xml.etree.ElementTree" needs xml and xml.etree too
                    cand = ".".join(parts[:i])
                    try:
                        __import__(cand)
                    except ImportError:
                        break          # "from tkinter import messagebox" names a module; "from os import path" not
                    if cand in sys.modules:
                        found.add(cand)
    # what PyInstaller's analysis can't see: text codecs for files and pipes, and the Windows console
    found |= {"encodings.utf_8", "encodings.utf_8_sig", "encodings.utf_16_le", "encodings.cp1252",
              "encodings.latin_1", "encodings.ascii", "encodings.mbcs", "encodings.cp949", "msvcrt", "runpy"}
    return sorted(found)


def main():
    work = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, "build", "exe_prepare"))
    nashorn(os.path.join(work, "nashorn"))
    mods = modules()
    with open(os.path.join(work, "exe_modules.txt"), "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(mods) + "\n")
    print("Modules for the EXE:", len(mods))


if __name__ == "__main__":
    main()
