#!/usr/bin/env python3
"""Build the release assets: dist/ESYS_OpenLauncher_Free.zip (every tracked file + VERSION) and its SHA-256.

    python installer/build_release.py v1.0.0

Run by .github/workflows/release.yml when a v* tag is pushed; the release then carries
ESYS_OpenLauncher_Free.zip, ESYS_OpenLauncher_Free.zip.sha256 and installer/ESYS_OpenLauncher_Free-Setup.bat.
"""
import hashlib
import os
import subprocess
import sys
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DIST = os.path.join(ROOT, "dist")
# not needed in an install; must match $SkipInstall / $SkipInstallPaths in installer/ESYS_OpenLauncher_Free-Setup.ps1
SKIP = (".github/", "installer/", ".gitattributes", ".gitignore", "tests/", "CONTRIBUTING.md", "docs/images/",
        "docs/make_coverage_chart.py", "assets/openlauncher.gif", "assets/kofi-16.png", "assets/make_icon.py")


def main():
    version = (sys.argv[1] if len(sys.argv) > 1 else "dev").lstrip("v")
    files = subprocess.run(["git", "-C", ROOT, "ls-files", "-z"], capture_output=True, check=True).stdout
    files = [f for f in files.decode("utf-8").split("\0") if f and f != "VERSION" and not f.startswith(SKIP)]
    os.makedirs(DIST, exist_ok=True)
    out = os.path.join(DIST, "ESYS_OpenLauncher_Free.zip")
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        for f in sorted(files):
            z.write(os.path.join(ROOT, f), f)   # bytes as checked out (definitions stay byte-exact)
        z.writestr("VERSION", "v" + version + "\n")
    digest = hashlib.sha256(open(out, "rb").read()).hexdigest()
    with open(out + ".sha256", "w", newline="\n") as f:
        f.write(f"{digest}  ESYS_OpenLauncher_Free.zip\n")
    print(f"ESYS_OpenLauncher_Free {version}: {len(files)} files -> {out} ({os.path.getsize(out) // 1024} KB) sha256 {digest}")


if __name__ == "__main__":
    main()
