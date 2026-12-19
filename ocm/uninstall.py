"""Uninstall ESYS_OpenLauncher_Free: delete the install folder and the shortcuts setup made.

What setup (installer/ESYS_OpenLauncher_Free-Setup.ps1) installs: the release files in one folder (by default
%LOCALAPPDATA%\\ESYS_OpenLauncher_Free, with config.json and the workspace inside it) and ESYS_OpenLauncher_Free.lnk on
the Desktop and in the Start menu. Python, E-Sys and psdzdata are the user's own and stay.

The launcher's own files can't be deleted while it runs, so start() hands the work to a hidden PowerShell that waits
for this process to exit, deletes, and shows the result.
"""
import base64
import os
import subprocess
import sys

SHORTCUT = "ESYS_OpenLauncher_Free.lnk"
MARKERS = ("openlauncher.py", "launcher_start.py", os.path.join("ocm", "uninstall.py"))
NO_WINDOW = 0x08000000      # a console of its own, never shown (DETACHED_PROCESS would make PowerShell quit at once)
NEW_GROUP = 0x00000200      # not stopped by a Ctrl+C / close sent to the launcher's console
BREAKAWAY = 0x01000000      # outlives the launcher even when it runs inside a job (some shells use one)


# The Windows EXE install (installer/setup_gui.py): the EXE and its _internal folder (config.ROOT) in one folder,
# listed under Settings > Apps by this key. Uninstalling it deletes the whole folder, or all but KEEP_EXE.
EXE_NAME = "ESYS_OpenLauncher_Free.exe"
EXE_REG_KEY = r"Software\Microsoft\Windows\CurrentVersion\Uninstall\ESYS_OpenLauncher_Free_EXE"
KEEP_EXE = (os.path.join("_internal", "config.json"), os.path.join("_internal", "workspace"),
            os.path.join("_internal", "names", "my_names.tsv"))


def is_exe():
    return bool(getattr(sys, "frozen", False))


def install_root(root):
    """The folder to delete: root (config.ROOT) for a script install, the EXE's folder for the EXE."""
    return os.path.dirname(os.path.abspath(sys.executable)) if is_exe() else root


def forget_exe():
    """Remove the EXE install from Settings > Apps (HKCU; nothing to do if it isn't there)."""
    try:
        import winreg
        winreg.DeleteKey(winreg.HKEY_CURRENT_USER, EXE_REG_KEY)
    except OSError:
        pass


def _norm(p):
    return os.path.normcase(os.path.abspath(p)).rstrip("\\/")


def inside(path, folder):
    path, folder = _norm(path), _norm(folder)
    return path == folder or path.startswith(folder + os.sep)


def check(root):
    """None if root can be uninstalled, else why not: 'git' (a source checkout) or 'notinstall'."""
    if os.path.isdir(os.path.join(root, ".git")):
        return "git"
    markers = [m for m in MARKERS if m != "launcher_start.py"] if is_exe() else MARKERS   # built into the EXE
    if not all(os.path.isfile(os.path.join(root, m)) for m in markers):
        return "notinstall"
    if is_exe() and not os.path.isfile(os.path.join(install_root(root), EXE_NAME)):
        return "notinstall"
    root = install_root(root)          # the folder that gets deleted is the one checked below
    # never a drive root or a whole profile / system folder, whatever the markers say
    home = os.path.expanduser("~")
    if _norm(root) in {_norm(os.path.splitdrive(root)[0] + os.sep), _norm(home)} or len(_norm(root)) < 8:
        return "notinstall"
    for var in ("LOCALAPPDATA", "APPDATA", "PROGRAMFILES", "PROGRAMFILES(X86)", "WINDIR", "USERPROFILE"):
        if os.environ.get(var) and _norm(os.environ[var]) == _norm(root):
            return "notinstall"
    return None


def shortcut_folders():
    """Desktop and Start menu > Programs of this user (where setup puts the shortcut)."""
    out = []
    try:
        r = subprocess.run(["powershell", "-NoProfile", "-NonInteractive", "-Command",
                            "[Environment]::GetFolderPath('Desktop'); [Environment]::GetFolderPath('Programs')"],
                           capture_output=True, text=True, creationflags=NO_WINDOW, timeout=20)
        out = [line.strip() for line in r.stdout.splitlines() if line.strip()]
    except (OSError, subprocess.SubprocessError):
        pass
    if not out:
        out = [os.path.join(os.path.expanduser("~"), "Desktop"),
               os.path.join(os.environ.get("APPDATA", ""), "Microsoft", "Windows", "Start Menu", "Programs")]
    return out


def shortcuts(root, folders=None):
    """ESYS_OpenLauncher_Free.lnk files that start this install (a shortcut stores its target as UTF-16 or ANSI)."""
    found = []
    for folder in (folders if folders is not None else shortcut_folders()):
        lnk = os.path.join(folder, SHORTCUT)
        try:
            data = open(lnk, "rb").read()
        except OSError:
            continue
        r = os.path.abspath(root).rstrip("\\/")
        if any(n.encode(enc, "ignore").lower() in data.lower() for n in (r,) for enc in ("utf-16-le", "mbcs", "utf-8")):
            found.append(lnk)
    return found


# Waits for the launcher (OCM_PID) to exit, deletes the folder (a few tries: Windows may still hold a file for a
# moment) and the shortcuts, then says how it went. Every path comes in through the environment, never the command.
_SCRIPT = r"""
$ErrorActionPreference = 'SilentlyContinue'
try { Wait-Process -Id ([int]$env:OCM_PID) -Timeout 120 } catch {}
Start-Sleep -Milliseconds 700
Set-Location -LiteralPath ([IO.Path]::GetTempPath())
$root = $env:OCM_ROOT
$gone = $root
if ($env:OCM_KEEP) {
    # delete everything but the kept paths (settings and workspace of an EXE install)
    $keep = @($env:OCM_KEEP -split '\|' | Where-Object { $_ } | ForEach-Object { (Join-Path $root $_).TrimEnd('\') })
    function Remove-AllBut([string]$dir) {
        foreach ($c in Get-ChildItem -LiteralPath $dir -Force) {
            $f = $c.FullName.TrimEnd('\')
            if ($keep -contains $f) { continue }
            if (@($keep | Where-Object { $_.StartsWith($f + '\') }).Count) { Remove-AllBut $f }
            else { Remove-Item -LiteralPath $f -Recurse -Force }
        }
    }
    $gone = Join-Path $root $env:OCM_EXE
    for ($i = 0; $i -lt 10 -and (Test-Path -LiteralPath $gone); $i++) {
        Remove-AllBut $root
        if (Test-Path -LiteralPath $gone) { Start-Sleep -Seconds 1 }
    }
} else {
    for ($i = 0; $i -lt 10 -and (Test-Path -LiteralPath $root); $i++) {
        Remove-Item -LiteralPath $root -Recurse -Force
        if (Test-Path -LiteralPath $root) { Start-Sleep -Seconds 1 }
    }
}
foreach ($l in ($env:OCM_LNKS -split '\|')) { if ($l) { Remove-Item -LiteralPath $l -Force } }
if ($env:OCM_QUIET -eq '1') { exit 0 }
Add-Type -AssemblyName PresentationFramework
if (Test-Path -LiteralPath $gone) {
    [System.Windows.MessageBox]::Show($env:OCM_MSG_FAIL + "`n`n" + $root, $env:OCM_TITLE, 'OK', 'Warning') | Out-Null
} else {
    [System.Windows.MessageBox]::Show($env:OCM_MSG_DONE, $env:OCM_TITLE, 'OK', 'Information') | Out-Null
}
"""


def encoded():
    """_SCRIPT for -EncodedCommand (UTF-16LE base64): no quoting of quotes or line breaks on the command line."""
    return base64.b64encode(_SCRIPT.encode("utf-16-le")).decode("ascii")


def start(root, lnks, pid, title, msg_done, msg_fail, quiet=False, keep=()):
    """Start the hidden PowerShell that deletes root and lnks once process pid has exited. Returns the Popen.
    keep: paths under root to leave (an EXE install's settings and workspace); the EXE is gone when it's done."""
    env = dict(os.environ, OCM_ROOT=os.path.abspath(root), OCM_LNKS="|".join(lnks), OCM_PID=str(pid),
               OCM_TITLE=title, OCM_MSG_DONE=msg_done, OCM_MSG_FAIL=msg_fail, OCM_QUIET="1" if quiet else "0",
               OCM_KEEP="|".join(keep), OCM_EXE=EXE_NAME)
    cmd = ["powershell", "-NoProfile", "-NonInteractive", "-ExecutionPolicy", "Bypass", "-WindowStyle", "Hidden",
           "-EncodedCommand", encoded()]
    kw = dict(env=env, cwd=os.environ.get("TEMP") or None, close_fds=True, stdin=subprocess.DEVNULL,
              stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        return subprocess.Popen(cmd, creationflags=NO_WINDOW | NEW_GROUP | BREAKAWAY, **kw)
    except OSError:     # the job doesn't allow breaking away: a plain child still outlives a normal exit
        return subprocess.Popen(cmd, creationflags=NO_WINDOW | NEW_GROUP, **kw)
