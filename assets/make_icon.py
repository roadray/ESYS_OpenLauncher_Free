#!/usr/bin/env python3
"""Generate the ESYS launcher icon PNG and multi-resolution Windows ICO used by the launcher.

    python assets/make_icon.py

The rasterizer itself lives in ocm/appicon.py and uses only the Python standard library.
"""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ASSETS = os.path.join(ROOT, "assets")
sys.path.insert(0, os.path.join(ROOT, "ocm"))
import appicon  # noqa: E402

# Build release assets in the tracked assets directory even when this script is run
# from a git checkout (the running launcher itself writes generated files to workspace).
appicon.ASSETS = ASSETS
appicon.ICO = os.path.join(ASSETS, "openlauncher.ico")
appicon.PNG = os.path.join(ASSETS, "openlauncher.png")
appicon.SMALL_PNG = os.path.join(ASSETS, "openlauncher-40.png")

if __name__ == "__main__":
    appicon.ensure_esys_assets()
    print("wrote ESYS launcher PNG, 40px logo and multi-resolution ICO")
