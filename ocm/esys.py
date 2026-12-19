#!/usr/bin/env python3
r"""Run E-Sys: headless helper scripts, or E-Sys itself with ESYS_OpenLauncher_Free's labels.

    python ocm\esys.py launch          start E-Sys with ESYS_OpenLauncher_Free (same as the ESYS_OpenLauncher_Free button)
    python ocm\esys.py run <script.js> [args...]   headless Nashorn script on E-Sys's classpath

How the labelling gets into E-Sys
  Only through ESYS_OpenLauncher_Free. E-Sys is started in a NEW process with E-Sys's own JRE, classpath and
  VM options (as in E-Sys.bat), but with Java's built-in JavaScript runner as the entry point:
  esys\bootstrap.js loads esys\agent.js and then calls E-Sys's normal main class.
  - nothing is written into the E-Sys folder (no patched .bat, jar, config or -javaagent hook);
  - E-Sys started any other way (E-Sys.exe, E-Sys.bat, another launcher) never sees our code;
  - bootstrap.js and agent.js refuse to run unless ESYS_OpenLauncher_Free's -Docm.launcher flag is present.
"""
import datetime
import functools
import hashlib
import json
import os
import re
import shlex
import subprocess
import sys
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import config  # noqa: E402
from esys_targets import CHASSIS_SERIES, TARGET_CHASSIS  # noqa: E402

# Built-in launch recipe = E-Sys 25.10's E-Sys.bat. Only used when the user's own E-Sys.bat can't be read.
MAIN_CLASS = "com.bmw.esys.gui.control.Framework"
CP_DIRS = ["3rd-party", "PsdZ", "UUID", "environment", "estcm", "", "fs", "odxchecker",
           os.path.join("odxchecker", "odx201", "lib"), "xml"]
NO_WINDOW = 0x08000000 if os.name == "nt" else 0
NASHORN_LAST = 14          # Java's JavaScript runner (Nashorn) was removed in Java 15
# E-Sys versions the in-E-Sys tools were made to work with (3.40, 22.06, 24.06, 25.10, 26.10); others: Cheat Sheet /
# FA Apply needs "Try anyway"
TESTED_ESYS = ("3.", "22.", "24.", "25.", "26.")


def check_esys(cfg):
    d = cfg.get("esys_dir") or ""
    need = [os.path.join(d, "jre", "bin", "java.exe"), os.path.join(d, "lib", "esysGui.jar")]
    missing = [p for p in need if not os.path.exists(p)]
    if not d or missing:
        raise SystemExit(f"E-Sys not found in '{d}' (missing {', '.join(missing) or 'folder'}). "
                         "Set the E-Sys folder in ESYS_OpenLauncher_Free.")
    return d


def builtin_classpath(esys_dir):
    lib = os.path.join(esys_dir, "lib")
    return [os.path.join(lib, d, "*") if d else os.path.join(lib, "*") for d in CP_DIRS]


def swt_classpath(esys_dir):
    """Find SWT runtime JARs shipped alongside E-Sys and add them to the launcher classpath."""
    roots = [os.path.join(esys_dir, name) for name in ("lib", "plugins", "dropins")]
    found = set()
    for root in roots:
        if not os.path.isdir(root):
            continue
        for current, dirs, files in os.walk(root):
            dirs[:] = [name for name in dirs if name.lower() not in ("jre", "data", "workspace", "logs")]
            for name in files:
                low = name.lower()
                if low.endswith(".jar") and (low.startswith("org.eclipse.swt") or low in ("swt.jar", "org.eclipse.swt.jar")):
                    found.add(os.path.join(current, name))
    return sorted(found, key=str.lower)


def classpath(esys_dir):
    return ";".join(launch_spec(esys_dir)["classpath"])


# ------------------------------------------------------------------ versions
@functools.lru_cache(maxsize=None)
def java_major(esys_dir):
    """Major version of E-Sys's bundled JRE (8, 11, ...), or 0 if unknown."""
    jre = os.path.join(esys_dir, "jre")
    try:
        m = re.search(r'JAVA_VERSION="([^"]+)"', open(os.path.join(jre, "release"), encoding="latin-1").read())
        if m:
            return _major(m.group(1))
    except OSError:
        pass
    if os.path.exists(os.path.join(jre, "lib", "rt.jar")):
        return 8                                   # only Java 8 and older ship rt.jar
    try:
        pr = subprocess.run([os.path.join(jre, "bin", "java.exe"), "-version"], capture_output=True, text=True,
                            errors="replace", creationflags=NO_WINDOW, stdin=subprocess.DEVNULL, timeout=30,
                            env=env_for(esys_dir))
        m = re.search(r'version "([^"]+)"', pr.stderr or "")
        return _major(m.group(1)) if m else 0
    except (OSError, subprocess.SubprocessError):
        return 0


def _major(v):
    parts = v.split(".")
    return int(parts[1]) if parts[0] == "1" and len(parts) > 1 else int(re.match(r"\d+", parts[0]).group())


@functools.lru_cache(maxsize=None)
def esys_version(esys_dir):
    """E-Sys version from esysGui.jar's manifest (e.g. '25.10.03', '3.35.3'), or '' if unknown."""
    try:
        with zipfile.ZipFile(os.path.join(esys_dir, "lib", "esysGui.jar")) as z:
            m = re.search(r"^Implementation-Version:\s*(\S+)", z.read("META-INF/MANIFEST.MF").decode("latin-1"), re.M)
            if m:
                return m.group(1)
    except (OSError, KeyError, zipfile.BadZipFile):
        pass
    for f in os.listdir(esys_dir) if os.path.isdir(esys_dir) else []:
        m = re.match(r"RELEASENOTES_(\d+(?:\.\d+)+)", f, re.I)
        if m:
            return m.group(1)
    return ""


def nashorn_options(esys_dir):
    """-Dnashorn.args only where the JRE's own Nashorn knows the flag (Java 11-14); Java 8 refuses to start with it,
    and the standalone Nashorn (Java 15+) doesn't warn."""
    return ["-Dnashorn.args=--no-deprecation-warning"] if 11 <= java_major(esys_dir) <= NASHORN_LAST else []


# Java 15+ (E-Sys 26.04: Java 17) has no Nashorn of its own: OpenJDK's standalone Nashorn (nashorn-core + its ASM
# jars) runs our scripts instead, put ahead of E-Sys's classpath. A git clone has them in lib\nashorn\. Release
# installs don't ship them (only E-Sys on Java 15+ needs them): the first start of such an E-Sys downloads them from
# the repository's lib\nashorn\ at NASHORN_COMMIT into workspace\lib\nashorn\, each file checked against its SHA-256.
NASHORN_DIR = os.path.join(config.ROOT, "lib", "nashorn")
STANDALONE_SHELL = "org.openjdk.nashorn.tools.Shell"
NASHORN_COMMIT = "882bca9dedf58e3dfd1c912ff920ca5469ebf6dc"   # lib/nashorn as added on java-17-compat
NASHORN_URL = "https://raw.githubusercontent.com/shamair28/OpenCAFDMap/" + NASHORN_COMMIT + "/lib/nashorn/{}"
NASHORN_FILES = {   # name: (bytes, sha256); the licence texts come along with the jars
    "nashorn-core-15.7.jar": (2139093, "3f2b62e55b5458ba2e8a0cc4599aa3abe81b1422e31c38bb8294a7096ceee6f2"),
    "asm-7.3.1.jar": (121836, "2f67e11ceec819ebd88ddee5300aba699b1cbab2e20c22e97cf027d3be93959b"),
    "asm-analysis-7.3.1.jar": (33446, "46b8a8efd4b94facb5ab4b35afe30ee0546ae7a43d2c64e6def56c2f168fefa5"),
    "asm-commons-7.3.1.jar": (71548, "87cd8bb3c6bf6bcbb33fca48060c5065f66ebf6a3d7de9bf18bff51bcf156ebc"),
    "asm-tree-7.3.1.jar": (52826, "f91a4a8aa868c5c4665bb4fd134019a91f9f8b9216527fba295e3c8b5422b78b"),
    "asm-util-7.3.1.jar": (84817, "182128592742ed4883ac82bf205f137b6bfbe1234c68e6feb13759e75a85b729"),
    "LICENSES.md": (1333, "1b8f070366303361f1abf172ed67988fe49c5883c833f2d59978b03ff15d8183"),
    "LICENSE-nashorn.txt": (19274, "4b9abebc4338048a7c2dc184e9f800deb349366bdf28eb23c2677a77b4c87726"),
    "ADDITIONAL_LICENSE_INFO-nashorn.txt": (2086, "69369283a3e40c098832bf4fd4fe38c7b780679a2a58d8f32fa892f639ed8424"),
}


def nashorn_download_dir(cfg=None):
    return os.path.join(config.Paths(cfg if cfg is not None else config.load()).workspace, "lib", "nashorn")


def _jars_in(folder):
    jars = sorted(os.path.join(folder, f) for f in (os.listdir(folder) if os.path.isdir(folder) else [])
                  if f.lower().endswith(".jar") and not f.lower().endswith("-sources.jar"))
    return jars if any(os.path.basename(j).startswith("nashorn-core-") for j in jars) else []


def _downloaded_ok(folder):
    """Every file of NASHORN_FILES there with its size (the SHA-256 was checked when it was downloaded)."""
    return all(os.path.isfile(os.path.join(folder, n)) and os.path.getsize(os.path.join(folder, n)) == size
               for n, (size, _h) in NASHORN_FILES.items())


def nashorn_jars(cfg=None):
    """The standalone Nashorn's jars: lib\nashorn (git clone) or the downloaded copy in the workspace; [] if neither."""
    jars = _jars_in(NASHORN_DIR)
    if jars:
        return jars
    d = nashorn_download_dir(cfg)
    return _jars_in(d) if _downloaded_ok(d) else []


def ensure_nashorn(cfg=None, out=print):
    """Download the standalone Nashorn into the workspace if this install has none (release installs). Only called
    for an E-Sys on Java 15+. SystemExit if it can't be downloaded or doesn't match its SHA-256."""
    if nashorn_jars(cfg):
        return
    import hashlib
    import shutil
    import updater   # noqa: E402  (GitHub download helper)
    d = nashorn_download_dir(cfg)
    tmp = d + ".download"
    shutil.rmtree(tmp, ignore_errors=True)
    os.makedirs(tmp)
    total = sum(size for size, _h in NASHORN_FILES.values())
    out(f"This E-Sys runs on Java 15 or newer: downloading the standalone Nashorn ({total // 1024} KB) from the "
        "upstream repository (once)")
    try:
        for name, (size, sha) in NASHORN_FILES.items():
            data = updater._get(NASHORN_URL.format(name), size)
            if len(data) != size or hashlib.sha256(data).hexdigest() != sha:
                raise SystemExit(f"{name}: the download doesn't match its SHA-256; nothing was installed")
            with open(os.path.join(tmp, name), "wb") as f:
                f.write(data)
    except updater.UpdateError as e:
        shutil.rmtree(tmp, ignore_errors=True)
        raise SystemExit(f"Couldn't download the standalone Nashorn this E-Sys needs: {e}") from e
    except BaseException:
        shutil.rmtree(tmp, ignore_errors=True)
        raise
    shutil.rmtree(d, ignore_errors=True)
    os.makedirs(os.path.dirname(d), exist_ok=True)
    os.replace(tmp, d)
    out(f"Standalone Nashorn installed in {d}")


def script_runner(esys_dir, cfg=None):
    """(main class, classpath entries put first) that run our JavaScript on this E-Sys's Java."""
    if java_major(esys_dir) <= NASHORN_LAST:
        return "jdk.nashorn.tools.Shell", []
    return STANDALONE_SHELL, nashorn_jars(cfg)


EXPERIMENTAL_LABEL = "Experimental: E-Sys 26.x (Java 17)"


def experimental(cfg=None):
    """Settings > Options > Experimental: E-Sys 26.x (Java 17)."""
    return bool((cfg if cfg is not None else config.load()).get("experimental_java17"))


def check_java(esys_dir, cfg=None, out=print):
    """Validate E-Sys's Java runtime. Java 15+ uses the standalone Nashorn runtime.
    For Java 17 / E-Sys 26.x, enable the compatibility setting automatically: preserving an older
    config.json with the previous default (off) must not prevent the launcher from starting E-Sys."""
    j = java_major(esys_dir)
    if j > NASHORN_LAST:
        ver = esys_version(esys_dir) or "unknown version"
        if cfg is not None and not cfg.get("experimental_java17", False):
            cfg["experimental_java17"] = True
            try:
                config.save(cfg)
                out(f"Java {j} compatibility was enabled automatically for E-Sys {ver}.")
            except (OSError, TypeError, ValueError) as e:
                out(f"NOTE couldn't save the Java {j} compatibility setting ({e}); continuing this launch.")
        ensure_nashorn(cfg, out)
    return j


def module_options(spec):
    """E-Sys.bat's Java module options (--add-opens ...), which a Java 9+ E-Sys needs for its own reflection."""
    out, opts = [], spec["vm_options"]
    for i, o in enumerate(opts):
        if o in KEEP_WITH_VALUE and i + 1 < len(opts):
            out += [o, opts[i + 1]]
        elif o.split("=", 1)[0] in KEEP_WITH_VALUE and "=" in o:
            out.append(o)
    return out


# ------------------------------------------------------------------ E-Sys.bat
_VAR = re.compile(r"%([^%\s]+?)%")
KEEP_PREFIXES = ("-X", "-D")                       # VM options taken from E-Sys.bat; everything else is dropped
# Java 9+ module options E-Sys needs for its own reflection (E-Sys 26.04: --add-opens java.base/java.lang=ALL-UNNAMED).
# They take their value as the next token (or after '='); kept as given.
KEEP_WITH_VALUE = ("--add-opens", "--add-exports", "--add-modules", "--add-reads", "--enable-native-access")


def _expand(s, env, esys_dir):
    s = re.sub(r"%~dp0", lambda m: esys_dir.rstrip("\\/") + "\\", s, flags=re.I)
    return _VAR.sub(lambda m: env.get(m.group(1).split(":", 1)[0].upper(), ""), s)


def parse_bat(esys_dir):
    """Read the launch recipe from E-Sys's own E-Sys.bat: classpath, working folder, VM options, main class.

    Only a small, safe subset is interpreted: `set`, `cd`, the `findstr` property lookups and the line that
    starts java/javaw. Older E-Sys 3.x launchers may invoke java.exe, while newer launchers use javaw.exe.
    Anything else is ignored, and from the Java line we keep only -X/-D and supported module VM options, the
    classpath and the main class (no -javaagent or other launcher additions). Returns None if the bat is
    missing or doesn't look like an E-Sys launcher."""
    bat = os.path.join(esys_dir, "E-Sys.bat")
    if not os.path.exists(bat):
        return None
    props = config.esys_properties({"esys_dir": esys_dir})
    env = {k.upper(): v for k, v in os.environ.items()}
    env.pop("CLASSPATH", None)
    cwd, dropped = os.path.join(esys_dir, "lib", "environment"), []
    for raw in open(bat, encoding="latin-1"):
        line = raw.strip()
        low = line.lower()
        if not line or low.startswith(("rem", "::", "@", "echo")):
            continue
        m = re.match(r'for\s+/f\s.*findstr\s+/r\s+"\^([^"=]+?)="\s.*\bdo\s+set\s+"?(\w+)=([^"%]*)%%a"?\s*$', line, re.I)
        if m:                                       # for /f ... findstr "^Key=" ... do set "VAR=prefix%%a"
            key = m.group(1).replace("\\.", ".")
            if key in props:
                env[m.group(2).upper()] = m.group(3) + props[key]
            continue
        if low.startswith(("if ", "for ", "goto", ":", "pushd", "popd", "exit")):
            continue                                # conditionals (e.g. the optional TLS -javaagent) are skipped
        m = re.match(r'set\s+"?(\w+)=(.*?)"?\s*$', line, re.I)
        if m:
            env[m.group(1).upper()] = _expand(m.group(2), env, esys_dir)
            continue
        m = re.match(r"cd\s+(?:/d\s+)?(.+)$", line, re.I)
        if m:
            cwd = os.path.normpath(_expand(m.group(1).strip('"'), env, esys_dir))
            continue
        if re.search(r'(^|\s|")javaw?(\.exe)?"?(\s|$)', low):
            toks = shlex.split(_expand(line, env, esys_dir).replace("\\", "/"), posix=True)
            i = next(n for n, t in enumerate(toks) if re.search(r"javaw?(\.exe)?$", t, re.I))
            opts, cp, main, splash, rest = [], None, None, None, toks[i + 1:]
            k = 0
            while k < len(rest):
                t = rest[k]
                if t in ("-cp", "-classpath", "--class-path") and k + 1 < len(rest):
                    cp = rest[k + 1].split(";")
                    k += 2
                    continue
                if t in KEEP_WITH_VALUE and k + 1 < len(rest):
                    opts += [t, rest[k + 1]]
                    k += 2
                    continue
                if t.split("=", 1)[0] in KEEP_WITH_VALUE:
                    opts.append(t)
                elif t.startswith("-splash:"):
                    splash = t[len("-splash:"):]
                elif t.startswith(KEEP_PREFIXES):
                    opts.append(t.replace("/", "\\"))
                elif t.startswith("-"):
                    dropped.append(t)
                else:
                    main = t
                    break
                k += 1
            if cp is None:
                cp = env.get("CLASSPATH", "").split(";")
            cp = [os.path.normpath(c) for c in cp if c.strip()]
            if not main or not cp:
                return None
            if splash:
                splash = os.path.normpath(splash)
            sp = env.get("SP") or None              # E-Sys's lib folder in many E-Sys.bat files (%SP%\environment)
            if sp:
                sp = os.path.normpath(sp if os.path.isabs(sp) else os.path.join(esys_dir, sp))
            return {"source": "E-Sys.bat", "classpath": cp, "cwd": cwd, "vm_options": opts, "main": main,
                    "splash": splash, "dropped": dropped, "sp": sp}
    return None


# E-Sys's own storage info (SpeicherInfo in the FDL / CAF tree) needs psdz-wizard.jar on the classpath. E-Sys 3.31's
# E-Sys.bat had it; newer ones (3.34, 3.36, ...) dropped it although the jar still ships in lib\environment.
WIZARD_JAR = re.compile(r"^psdz-wizard.*\.jar$", re.I)


def _on_classpath(jar, classpath):
    """True if the classpath already loads this jar: the jar itself, or a dir\\* wildcard of its folder."""
    key = os.path.normcase(os.path.normpath(jar))
    folder = os.path.dirname(key)
    for entry in classpath:
        e = os.path.normcase(os.path.normpath(entry))
        if e == key or (e.endswith("*") and os.path.normpath(e[:-1]) == folder):
            return True
    return False


def wizard_classpath(esys_dir, spec):
    """(jars to add, found) for E-Sys's storage info: psdz-wizard.jar from %SP%\\environment or E-Sys's lib folder.
    found is True when E-Sys will load one (already on its classpath, or added here)."""
    roots = []
    if spec.get("sp"):
        roots += [os.path.join(spec["sp"], "environment"), spec["sp"]]
    roots.append(os.path.join(esys_dir, "lib"))
    jars = []
    for root in roots:
        if not os.path.isdir(root):
            continue
        for current, dirs, files in os.walk(root):
            dirs[:] = [n for n in dirs if n.lower() not in ("jre", "data", "workspace", "logs")]
            jars += [os.path.join(current, n) for n in sorted(files) if WIZARD_JAR.match(n)]
        if jars:
            break
    if not jars:
        return [], False
    if any(_on_classpath(j, spec["classpath"]) for j in jars):
        return [], True
    return [jars[0]], True


# E-Sys color theme (esys/theme.js) switches E-Sys's look with FlatLaf. E-Sys 25.x and 26.x ship it
# (lib\3rd-party\flatlaf-*.jar); older ones (3.x, 22.x, 24.x) don't, so the launcher's own copy
# (lib\flatlaf, FormDev's FlatLaf 3.5.2, Apache License 2.0) is put at the end of their classpath.
FLATLAF_DIR = os.path.join(config.ROOT, "lib", "flatlaf")
FLATLAF_JAR = re.compile(r"^flatlaf-\d[\w.\-]*\.jar$", re.I)
FLATLAF_SHA256 = {"flatlaf-3.5.2.jar": "5eca889c0da57ea0278c41f270929c7354e4348cb5f6956db417afa6d86a9253"}


def esys_has_flatlaf(esys_dir):
    lib = os.path.join(esys_dir, "lib")
    for current, dirs, files in os.walk(lib):
        dirs[:] = [n for n in dirs if n.lower() not in ("jre", "data", "workspace", "logs")]
        if any(FLATLAF_JAR.match(n) for n in files):
            return True
    return False


def flatlaf_classpath(esys_dir):
    """[] when this E-Sys has FlatLaf itself; else the launcher's checked copy (or [] if it's missing or changed)."""
    if esys_has_flatlaf(esys_dir):
        return []
    out = []
    for name, sha in FLATLAF_SHA256.items():
        path = os.path.join(FLATLAF_DIR, name)
        try:
            with open(path, "rb") as f:
                if hashlib.sha256(f.read()).hexdigest() == sha:
                    out.append(path)
        except OSError:
            pass
    return out


def builtin_spec(esys_dir):
    props = config.esys_properties({"esys_dir": esys_dir})
    cacerts = os.path.join(esys_dir, "jre", "lib", "security", "cacerts")
    opts = ["-Xmx1024m", "-XX:ThreadStackSize=1024", "-Dcom.sun.management.jmxremote", "-XX:+UseG1GC",
            f"-Djavax.net.ssl.trustStore={cacerts}", "-Djavax.net.ssl.trustStoreType=jks",
            "-Dcom.sun.security.enableAIAcaIssuers=true",
            f"-DmaxHttpThroughput={props.get('HttpUpdate.MaxHttpThroughput', '10000000')}",
            "-Dsun.java2d.uiScale.enabled=true", f"-Dsun.java2d.uiScale={props.get('UI.Scale', 'auto')}"]
    return {"source": "built-in (E-Sys 25.10 layout)", "classpath": builtin_classpath(esys_dir),
            "cwd": os.path.join(esys_dir, "lib", "environment"), "vm_options": opts, "main": MAIN_CLASS,
            "splash": None, "dropped": [], "sp": None}


def launch_spec(esys_dir):
    """How this E-Sys is started: from its own E-Sys.bat, or the built-in 25.10 recipe as a fallback."""
    try:
        spec = parse_bat(esys_dir)
    except Exception as e:  # noqa: BLE001 - a bat we don't understand must never block the launch
        spec = None
        print(f"NOTE could not read E-Sys.bat ({type(e).__name__}: {e}); using the built-in recipe")
    if spec and not os.path.isdir(spec["cwd"]):
        spec = None
    return spec or builtin_spec(esys_dir)


def env_for(esys_dir):
    env = dict(os.environ)
    jre = os.path.join(esys_dir, "jre")
    env["JAVA_HOME"] = jre
    env["PATH"] = os.pathsep.join([os.path.join(jre, "bin"), env.get("PATH", ""), r"C:\EDIABAS\Bin",
                                   r"C:\EC-Apps\EDIABAS\Bin"])
    for k in ("JAVA_TOOL_OPTIONS", "_JAVA_OPTIONS", "JDK_JAVA_OPTIONS"):
        env.pop(k, None)  # start from a clean JVM: nobody else's agents in our process
    return env


def pythonw():
    """Python without a console window, for the agent's on-demand definition builds."""
    exe = sys.executable
    w = os.path.join(os.path.dirname(exe), "pythonw.exe")
    return w if os.path.exists(w) else exe


def prepare(cfg=None, out=print):
    """Before E-Sys starts: the FA->FP mapping (option-code labels) and FP_<series>.xml, if there's no build yet.
    Quick, and only does anything the first time."""
    cfg = cfg or config.load()
    p = config.Paths(cfg)
    if os.path.exists(p.fafp) and os.path.exists(os.path.join(p.generated, f"FP_{cfg['series']}.xml")):
        return 0
    py = sys.executable
    if py.lower().endswith("pythonw.exe"):
        py = py[:-len("pythonw.exe")] + "python.exe"
    pr = subprocess.run([py, "-u", os.path.join(HERE, "runtime_defs.py"),
                         "--prepare"], capture_output=True, text=True, encoding="utf-8", errors="replace",
                        env=dict(os.environ, PYTHONIOENCODING="utf-8"), creationflags=NO_WINDOW,
                        stdin=subprocess.DEVNULL)
    for line in (pr.stdout or "").splitlines():
        if line.startswith(("Reading", "PROGRESS", "NOTE", "wrote")):
            out(line)
    if pr.returncode:
        out(f"Preparing labels failed (exit {pr.returncode}); E-Sys starts anyway. {(pr.stderr or '').strip()[-300:]}")
    return pr.returncode


# Launch options (ESYS_OpenLauncher_Free > Launch options; config.json). All on by default; "launch_clean" starts E-Sys.bat as is.
LAUNCH_OPTIONS = [  # key, label, help
    ("launch_labels", "Name Injection", "Names and value labels in the CAF / FDL trees and the vehicle profile"),
    ("launch_on_demand", "Build labels on demand", "New CAFD versions are labelled in the background"),
    ("launch_tools", "Additional Utilities", "Compare NCD, Cheat Sheet, FDL Cheat Address, FA Helper and DTC in E-Sys's navigation bar"),
    ("launch_backup", "FA / SVT auto-backup", "Copies every FA / SVT read from the car to FA\\FABak and SVT\\SVTBak"),
]
OPTION_LABELS = {k: label for k, label, _ in LAUNCH_OPTIONS}
OPTION_LABELS["launch_clean"] = "Clean boot"
FEATURES = (("labels", "launch_labels"), ("tools", "launch_tools"), ("backup", "launch_backup"))  # -Docm.feature.*


def option(cfg, key):
    """A launch option's value (defaults: config.DEFAULTS, i.e. every feature on, clean boot off)."""
    return bool(cfg.get(key, config.DEFAULTS[key]))


def options_off(cfg):
    """Labels of the features that are off ('Build labels on demand' also counts as off when labels are off)."""
    labels = option(cfg, "launch_labels")
    return [lbl for k, lbl, _ in LAUNCH_OPTIONS
            if not option(cfg, k) or (k == "launch_on_demand" and not labels)]


SPLASH_DESIGN = "3"   # esys/splash.js DESIGN: the still picture it saves is named after it


def launcher_splash(workspace, version):
    """The still picture of the launcher's E-Sys start screen: the one esys/splash.js saved on an earlier start (per
    design and E-Sys version, it shows the version), else the one the launcher ships (assets), else None."""
    name = f"esys_splash_{SPLASH_DESIGN}_{re.sub(r'[^0-9A-Za-z.]', '', version or '')}.png"
    for path in (os.path.join(workspace, "branding", name),
                 os.path.join(os.path.dirname(HERE), "assets", f"esys_splash_{SPLASH_DESIGN}.png")):
        if os.path.isfile(path):
            return path
    return None


def splash_image(spec=None, esys_dir=None):
    """Return E-Sys's own splash image from its launch recipe; never substitute launcher artwork."""
    candidate = (spec or {}).get("splash")
    if candidate:
        if not os.path.isabs(candidate) and esys_dir:
            candidate = os.path.join(esys_dir, candidate)
        candidate = os.path.normpath(candidate)
        if os.path.isfile(candidate):
            return candidate
    if esys_dir:
        # Fallback for E-Sys builds whose batch file does not declare -splash.
        for name in ("splash.gif", "splash.png", "splash.jpg", "splash.jpeg"):
            for folder in (esys_dir, os.path.join(esys_dir, "lib"), os.path.join(esys_dir, "resources")):
                path = os.path.join(folder, name)
                if os.path.isfile(path):
                    return path
    return None


def launch_clean(cfg=None):
    """Clean boot (troubleshooting): run the E-Sys folder's own E-Sys.bat exactly as it is - none of ESYS_OpenLauncher_Free's
    launch changes, no agent, the normal environment. Returns the process of the .bat (E-Sys.bat starts javaw itself
    and exits), so ESYS_OpenLauncher_Free can't watch E-Sys's startup in this mode."""
    cfg = cfg or config.load()
    d = check_esys(cfg)
    bat = os.path.join(d, "E-Sys.bat")
    if not os.path.exists(bat):
        raise SystemExit(f"Clean boot needs {bat}, which doesn't exist in this E-Sys folder.")
    return subprocess.Popen(["cmd", "/c", bat], cwd=d, creationflags=NO_WINDOW, stdin=subprocess.DEVNULL,
                            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


# ESYS_OpenLauncher_Free > Settings > E-Sys UI scale: for E-Sys started by ESYS_OpenLauncher_Free only, overrides E-Sys's own UI.Scale
# (config\Esys.properties, which isn't changed). "" = E-Sys's own setting. A fixed scale can stop the window from being
# redrawn in the wrong places when Windows scales the display (125 %, 150 %, ...).
UI_SCALES = [("", "Auto (Windows display)"), ("1", "1 - no scaling"), ("1.25", "1.25"), ("1.5", "1.5"),
             ("2", "2")]


def ui_scale_label(value):
    return dict(UI_SCALES).get((value or "").strip(), (value or "").strip())


def _shown(label):
    """A list label as Settings may show it: as written, or translated to the UI language."""
    try:
        from i18n import tr
        return {label, tr(label)}
    except Exception:  # noqa: BLE001 - headless use without Tk
        return {label}


def ui_scale_value(text):
    """Settings text -> value for config.json ('' = E-Sys default): a listed label, or a number typed in."""
    t = (text or "").strip()
    for v, label in UI_SCALES:
        if t in _shown(label):
            return v
    m = re.match(r"^\d+(\.\d+)?$", t.split(" ")[0]) if t else None
    return m.group(0) if m else ""

# ESYS_OpenLauncher_Free > Settings > E-Sys language: for E-Sys started by ESYS_OpenLauncher_Free only. E-Sys picks its language once while
# it starts, from language= in config\Esys.properties (which isn't changed): esys/bootstrap.js sets it in E-Sys's
# settings in memory for that start-up. "" = E-Sys's own setting.
ESYS_LANGUAGES = [("", "E-Sys default (its own language setting)"), ("en", "English"), ("de", "German (Deutsch)")]


# ESYS_OpenLauncher_Free > Settings > E-Sys color theme: applied live to E-Sys 26.x (FlatLaf) by esys/theme.js, which
# reads "esys_theme" from config.json. "" = E-Sys's own look. Values must match THEMES in esys/theme.js.
ESYS_THEMES = [("", "E-Sys default (its own look)"), ("light", "Light"), ("dark", "Dark"), ("intellij", "IntelliJ"),
               ("darcula", "Darcula"), ("maclight", "macOS Light"), ("macdark", "macOS Dark"),
               ("dark_red", "Dark, red accent"), ("dark_blue", "Dark, blue accent"),
               ("dark_green", "Dark, green accent"), ("dark_orange", "Dark, orange accent"),
               ("dark_purple", "Dark, purple accent"), ("light_red", "Light, red accent"),
               ("light_blue", "Light, blue accent"), ("light_green", "Light, green accent")]


def esys_theme_label(value):
    return dict(ESYS_THEMES).get((value or "").strip(), dict(ESYS_THEMES)[""])


def esys_theme_value(text):
    """Settings text (or a stored value) -> value for config.json ('' = E-Sys's own look)."""
    t = (text or "").strip()
    for v, label in ESYS_THEMES:
        if t and (t == v or t in _shown(label)):
            return v
    return ""


def esys_language_label(value):
    return dict(ESYS_LANGUAGES).get((value or "").strip(), dict(ESYS_LANGUAGES)[""])


def esys_language_value(text):
    """Settings text (or a stored value) -> value for config.json: '', 'en' or 'de'."""
    t = (text or "").strip()
    for v, label in ESYS_LANGUAGES:
        if t and (t == v or t in _shown(label)):
            return v
    return ""


def vm_options(cfg, spec):
    """Preserve E-Sys VM options and enable SWT's Windows HiDPI scaling.

    Auto mode uses SWT's native Windows display DPI in 25% steps and follows monitor
    changes. A manually selected scale is applied to both SWT and Java2D.
    """
    opts = [o for o in spec["vm_options"]
            if not o.startswith(("-Dsun.java2d.uiScale=", "-Dswt.autoScale=",
                                 "-Dswt.autoScale.updateOnRuntime="))]
    scale = ui_scale_value(cfg.get("esys_ui_scale"))
    if scale:
        percent = int(round(float(scale) * 100))
        opts.extend([f"-Dswt.autoScale={percent}", f"-Dsun.java2d.uiScale={scale}"])
        if "-Dsun.java2d.uiScale.enabled=true" not in opts:
            opts.append("-Dsun.java2d.uiScale.enabled=true")
    else:
        # SWT supports 'quarter' for native Windows DPI and runtime monitor changes.
        opts.extend(["-Dswt.autoScale=quarter", "-Dswt.autoScale.updateOnRuntime=true"])
    return opts

def launch_command(cfg, spec=None):
    d = check_esys(cfg)
    check_java(d, cfg)
    spec = spec or launch_spec(d)
    p = config.Paths(cfg)
    # no build needed: CAFDs without a definition file get one on demand (ocm/runtime_defs.py)
    os.makedirs(p.generated, exist_ok=True)
    os.makedirs(p.logs, exist_ok=True)
    javaw = os.path.join(d, "jre", "bin", "javaw.exe")
    home = config.esys_properties(cfg).get("Path.Home", "")
    # VehicleInfo is an E-Sys target (KIS group), not a main-series key.
    # Derive target -> main-series names through the shared chassis mapping.
    target_series = {target: sorted({CHASSIS_SERIES[ch] for ch in chassis if ch in CHASSIS_SERIES})
                     for target, chassis in TARGET_CHASSIS.items()}
    props = [
        "-Docm.launcher=1",                                   # the only switch that enables our code
        f"-Docm.defs={p.generated}",
        f"-Docm.contrib={config.CONTRIB}",                    # contributed definition XMLs (fallback)
        f"-Docm.agent={os.path.join(config.ESYS_SCRIPTS, 'agent.js')}",
        f"-Docm.log={os.path.join(p.logs, 'agent.log')}",
        f"-Docm.series={cfg['series']}",
        f"-Docm.targetSeries={json.dumps(target_series, separators=(',', ':'))}",
        # Open Connection list: "VehicleInfo=F001 // Series = F01, F02, F03, F04, F07, RR4, RR5, RR6"
        f"-Docm.targetChassis={json.dumps(TARGET_CHASSIS, separators=(',', ':'))}",
        f"-Docm.python={pythonw()}",
    ] + [f"-Docm.feature.{name}={int(option(cfg, key))}" for name, key in FEATURES] + [  # the agent skips what is off
        f"-Docm.tools={HERE}",
        f"-Docm.cafdir={os.path.join(home, 'CAF')}",          # Compare NCD default
        f"-Docm.datadir={home}",                              # FA/SVT backups (FA\FABak, SVT\SVTBak)
        f"-Docm.cheatdir={cfg.get('cheat_sheets_dir') or ''}",  # your local cheat sheets (Cheat Sheet window)
        f"-Docm.config={config.CONFIG_FILE}",                  # re-read by the Cheat Sheet window: folder changed later
        f"-Docm.main={spec['main']}",                         # E-Sys's main class (from E-Sys.bat)
        f"-Docm.esysVersion={esys_version(d)}",
        f"-Docm.testedEsys={','.join(TESTED_ESYS)}",
        f"-Docm.tryUntested={'1' if cfg.get('try_untested_esys') else '0'}",
        # experimental Java 15+ E-Sys (check_java let it through): the opt-in also allows the Apply buttons
        f"-Docm.experimental={'1' if java_major(d) > NASHORN_LAST else '0'}",
        f"-Docm.esysLanguage={esys_language_value(cfg.get('esys_language'))}",  # E-Sys's language, "" = its own  # Cheat Sheet Apply on untested versions
        f"-Docm.uiLanguage={cfg.get('ui_language', 'ko')}",  # same UI language as the launcher, used by E-Sys tools
    ] + nashorn_options(d)
    if option(cfg, "launch_labels") and option(cfg, "launch_on_demand"):   # CAFDs without a definition get one on demand
        props.append(f"-Docm.runtime={os.path.join(p.workspace, 'runtime_cafd', cfg['series'])}")
    shell, extra_cp = script_runner(d, cfg)
    swt_cp = swt_classpath(d)
    props.append(f"-Docm.swtClasspathCount={len(swt_cp)}")
    # E-Sys's own storage info: put psdz-wizard.jar back on the classpath (E-Sys.bat itself is never changed).
    # With it, E-Sys shows SpeicherInfo itself and the agent leaves its own [B.. M:..] tags off.
    wizard_cp, wizard = wizard_classpath(d, spec)
    if wizard_cp:
        print(f"NOTE storage info: added {wizard_cp[0]} to E-Sys's classpath")
    props.append(f"-Docm.speicherInfo={'1' if wizard else '0'}")
    flatlaf_cp = flatlaf_classpath(d)                     # E-Sys color theme on E-Sys without FlatLaf
    if flatlaf_cp:
        print(f"NOTE color theme: added {flatlaf_cp[0]} to E-Sys's classpath")
    # the launcher's start screen (esys/splash.js) as Java's first picture; until it has made one, E-Sys's own
    # (splash.js covers it and closes it as soon as it runs)
    splash = launcher_splash(p.workspace, esys_version(d)) or splash_image(spec, d)
    splash_args = [f"-splash:{splash}"] if splash else []
    return [javaw] + vm_options(cfg, spec) + props + [
        "-cp", ";".join(extra_cp + swt_cp + spec["classpath"] + wizard_cp + flatlaf_cp)] + splash_args + [
        shell, os.path.join(config.ESYS_SCRIPTS, "bootstrap.js")]


def esys_log(cfg):
    return os.path.join(config.Paths(cfg).logs, "esys.log")


def launch(cfg=None):
    """Start E-Sys. Its console output goes to logs\\esys.log (the previous run's is kept as esys.prev.log)."""
    cfg = cfg or config.load()
    d = check_esys(cfg)
    spec = launch_spec(d)
    cmd = launch_command(cfg, spec)
    log = esys_log(cfg)
    if os.path.exists(log):
        try:
            os.replace(log, log[:-4] + ".prev.log")
        except OSError:
            pass
    lf = open(log, "w", encoding="utf-8")
    off = options_off(cfg)
    lf.write(f"# ESYS_OpenLauncher_Free {config.app_version() or '(source checkout)'} starting E-Sys {datetime.datetime.now():%Y-%m-%d %H:%M:%S}\n"
             f"# E-Sys {esys_version(d) or '?'} in {d}, Java {java_major(d) or '?'}\n"
             f"# launch recipe: {spec['source']}; main class {spec['main']}; working folder {spec['cwd']}\n"
             + (f"# options in E-Sys.bat not used: {' '.join(spec['dropped'])}\n" if spec["dropped"] else "")
             + (f"# {EXPERIMENTAL_LABEL}: on (standalone Nashorn from "
                f"{os.path.dirname((nashorn_jars(cfg) or [NASHORN_DIR])[0])})\n"
                if java_major(d) > NASHORN_LAST else "")
             + (f"# launch options off: {', '.join(off)}\n" if off else "")
             + (f"# UI scale set in ESYS_OpenLauncher_Free: {ui_scale_value(cfg.get('esys_ui_scale'))}\n"
                if ui_scale_value(cfg.get("esys_ui_scale")) else "")
             + (f"# E-Sys language set in ESYS_OpenLauncher_Free: {esys_language_label(cfg.get('esys_language'))}\n"
                if esys_language_value(cfg.get("esys_language")) else "")
             + f"# command: {subprocess.list2cmdline(cmd)}\n\n")
    lf.flush()
    try:
        return subprocess.Popen(cmd, cwd=spec["cwd"], env=env_for(d), creationflags=NO_WINDOW,
                                stdin=subprocess.DEVNULL, stdout=lf, stderr=subprocess.STDOUT)
    finally:
        lf.close()   # the child keeps its own handle


def log_tail(cfg, n=15):
    """Last lines of E-Sys's console output (for "E-Sys stopped during startup" messages)."""
    try:
        lines = [l.rstrip() for l in open(esys_log(cfg), encoding="utf-8", errors="replace")
                 if l.strip() and not l.startswith("#")]
        return lines[-n:]
    except OSError:
        return []


def run_script(script, args, cfg=None, log=None, on_line=None):
    """Headless Nashorn script with E-Sys's classpath (PsdZ decryption etc.). stderr lines go to
    on_line (progress) and the log; PsdZ's very noisy stdout is discarded. Returns the exit code."""
    cfg = cfg or config.load()
    d = check_esys(cfg)
    check_java(d, cfg)
    spec = launch_spec(d)
    java = os.path.join(d, "jre", "bin", "java.exe")
    dopts = [o for o in spec["vm_options"] if o.startswith("-D")]   # e.g. java.endorsed.dirs on E-Sys 3.x
    shell, extra_cp = script_runner(d, cfg)
    cmd = ([java, "-Xmx2048m"] + module_options(spec) + dopts + nashorn_options(d)
           + ["-cp", ";".join(extra_cp + spec["classpath"]), shell, script, "--"] + [str(a) for a in args])
    lf = open(log, "a", encoding="utf-8") if log else None
    pr = subprocess.Popen(cmd, cwd=spec["cwd"], env=env_for(d), creationflags=NO_WINDOW,
                          stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE,
                          text=True, encoding="utf-8", errors="replace")
    for line in pr.stderr:
        line = line.rstrip()
        if lf:
            lf.write(line + "\n")
        if on_line and line.startswith(("PROGRESS", "DONE", "ERR", "OK", "RESULT", "SAMPLE", "NOTE")):
            on_line(line)
    rc = pr.wait()
    if lf:
        lf.close()
    return rc


def main():
    if len(sys.argv) < 2 or sys.argv[1] not in ("launch", "run"):
        sys.exit(__doc__)
    if sys.argv[1] == "launch":
        prepare()
        pr = launch()
        print(f"E-Sys started with ESYS_OpenLauncher_Free (pid {pr.pid})")
    else:
        sys.exit(run_script(os.path.abspath(sys.argv[2]), sys.argv[3:], on_line=print))


if __name__ == "__main__":
    main()
