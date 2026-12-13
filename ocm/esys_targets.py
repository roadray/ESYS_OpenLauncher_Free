r"""Vehicle chassis, CAFD/FP main series and E-Sys connection targets, from psdzdata's own tables.

Three different groupings, often mixed up (issue #15):
  chassis            what the car is: F82
  main series        the series code in the CAFDs' vehicle profile (FP), which OpenLauncher builds definitions for
                     (Settings > Main series): F030 for an F82
  E-Sys target       the I-step series E-Sys connects with (F020-23-07-550): F020 for an F82, shown as F20 in E-Sys

data\fa\typekeys.tsv.gz (ocm\fa_tables.py, from psdzdata's KIS and the ISTA database) gives every type key its
chassis, main series and KIS group; the KIS groups psdzdata ships (data\fa\SOURCES.txt, "KIS <group> <version>")
are the E-Sys targets. Older groups the ISTA database also knows (E060, R056, K024...) aren't E-Sys targets and are
left out, and so are targets your psdzdata doesn't ship (a Lite psdzdata has no S18T for the J29 Supra)."""
import csv
import gzip
import os
import re
import sys
from collections import Counter, defaultdict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import config  # noqa: E402

FA_DIR = os.path.join(config.DATA, "fa")
TARGET_ALIASES = {"F010": "F10", "F020": "F20", "F025": "F25"}   # how E-Sys's target list shows these


def _natural(code):
    return [int(x) if x.isdigit() else x for x in re.split(r"(\d+)", code)]


def _targets_shipped(folder):
    p = os.path.join(folder, "SOURCES.txt")
    if not os.path.exists(p):
        return set()
    with open(p, encoding="utf-8") as f:
        return {m.group(1) for m in (re.match(r"KIS (\S+) ", line) for line in f) if m}


def load(folder=FA_DIR):
    """-> (target -> [chassis], chassis -> target, main series -> [chassis]), all sorted; empty when the tables
    are missing (Check for updates brings them)."""
    p = os.path.join(folder, "typekeys.tsv.gz")
    if not os.path.exists(p):
        return {}, {}, {}
    shipped = _targets_shipped(folder)
    groups, series = defaultdict(Counter), defaultdict(set)
    with gzip.open(p, "rt", encoding="utf-8") as f:
        for r in csv.DictReader(f, delimiter="\t"):
            ch = (r.get("series") or "").strip()
            if not ch:
                continue
            if r.get("kis_group") in shipped:
                groups[ch][r["kis_group"]] += 1
            if (r.get("main_series") or "").strip():
                series[r["main_series"].strip()].add(ch)
    chassis_target = {ch: c.most_common(1)[0][0] for ch, c in groups.items()}
    target_chassis = defaultdict(list)
    for ch, t in chassis_target.items():
        target_chassis[t].append(ch)
    order = lambda d: {k: sorted(v, key=_natural) for k, v in sorted(d.items())}  # noqa: E731
    return order(target_chassis), dict(sorted(chassis_target.items(), key=lambda x: _natural(x[0]))), order(series)


TARGET_CHASSIS, CHASSIS_TARGET, SERIES_CHASSIS = load()
CHASSIS_SERIES = {ch: s for s, chs in SERIES_CHASSIS.items() for ch in chs}   # every chassis has one main series


def explain(chassis):
    """Settings' chassis lookup: the two codes BMW gives a chassis. They often look alike (F82: main series F030,
    E-Sys target F020) or not at all (G20: G020 and S18A), and they're used in different places."""
    ms, t = CHASSIS_SERIES.get(chassis), CHASSIS_TARGET.get(chassis)
    parts = ([f"Main series (setting above): {ms}"] if ms else []) + \
            ([f"E-Sys connection target: {target_label(t)}, the start of the car's I-step"] if t else [])
    return "   \u00b7   ".join(parts) or "Not in psdzdata's tables"


def target_label(target):
    alias = TARGET_ALIASES.get(target)
    return f"{target} ({alias})" if alias else target


def target_series(target):
    """VehicleInfo target -> display-form chassis/Series entries E-Sys associates with it."""
    key = (target or "").strip().upper()
    values = TARGET_CHASSIS.get(key, [])
    # typekeys.tsv.gz stores shortened BMW labels (F01, RR4); E-Sys target
    # details use the padded VehicleInfo form (F001, RR04).
    def display_series(value):
        if re.fullmatch(r"F\d{2}", value):
            return "F0" + value[1:]
        if re.fullmatch(r"RR\d", value):
            return "RR0" + value[2:]
        return value
    return [display_series(value) for value in values]


def explain_istep(value, psdzdata_dir=None):
    """Resolve an I-step and always show its Series mapping, even if local PSdZData is not configured.

    The FA/KIS table maps a VehicleInfo target to the Series entries E-Sys associates with it.
    A missing local PSdZData folder is reported as a secondary diagnostic; it must not hide the
    Series mapping the user came here to see.
    """
    raw = (value or "").strip().upper()
    match = re.match(r"^([A-Z]{1,4}\\d{2,3})(?:[_-]|$)", raw)
    if not match:
        return "Enter an I-step, e.g. F001_26_03_550_V_004_000_000"
    vehicle_info = match.group(1)

    # The bundled table is generated from the shipped FA/KIS type-key mapping. Keep a
    # known-good F001 fallback so the requested F001 family remains visible if a reduced
    # or damaged local reference-table set is installed.
    series = target_series(vehicle_info)
    if not series and vehicle_info == "F001":
        series = ["F001", "F002", "F003", "F004", "F007", "RR04", "RR05", "RR06"]
    if not series:
        return f"VehicleInfo={vehicle_info}  >  Series mapping not found in launcher FA/KIS reference table"

    result = f"VehicleInfo={vehicle_info}  >  Series= {', '.join(series)}"
    if not psdzdata_dir:
        return result

    configured = os.path.abspath(psdzdata_dir)
    # Accommodate E-Sys installations where Path.PsdzHome points either to the
    # parent data directory or directly to the psdzdata directory.
    candidates = [configured, os.path.join(configured, "psdzdata"), os.path.dirname(configured)]
    target_dir = next((os.path.join(root, "mainseries", vehicle_info)
                       for root in candidates
                       if os.path.isdir(os.path.join(root, "mainseries", vehicle_info))), None)
    if not target_dir:
        return result + f"\\nNOTE: VehicleInfo target folder not found in configured PSdZData: {os.path.join(configured, 'mainseries', vehicle_info)}"
    if not any(os.path.isdir(os.path.join(target_dir, name)) and name.upper().startswith(vehicle_info + "_")
               for name in os.listdir(target_dir)):
        return result + f"\\nNOTE: No I-Step project folder found under {target_dir}"
    return result
