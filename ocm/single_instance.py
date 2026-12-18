"""One ESYS_OpenLauncher_Free window per Windows user.

A second start (desktop shortcut, OpenLauncher.bat, Start menu) finds the named mutex taken, says so in a message box in
the launcher's language and brings the window that is already open to the front, instead of opening a second launcher.
A restart of the launcher itself (after a launcher update) waits for the old window to close first.
"""
import os
import sys
import time

MUTEX_NAME = "Local\\ESYS_OpenLauncher_Free.Launcher"
TITLE_PREFIX = "ESYS_OpenLauncher_Free"   # the launcher window's title: "ESYS_OpenLauncher_Free v0.7.1"
RESTART_ENV = "OCM_RESTART"               # set by OpenLauncher.restart(): the old window is still closing
ERROR_ALREADY_EXISTS = 183

_handle = None   # kept for the life of the process: Windows frees the mutex when the process ends


def _k32():
    import ctypes
    from ctypes import wintypes
    k = ctypes.WinDLL("kernel32", use_last_error=True)
    k.CreateMutexW.restype = wintypes.HANDLE
    k.CreateMutexW.argtypes = (wintypes.LPVOID, wintypes.BOOL, wintypes.LPCWSTR)
    k.CloseHandle.argtypes = (wintypes.HANDLE,)
    return ctypes, k


def _try_once():
    """True: this process now holds the mutex. False: another launcher holds it."""
    global _handle
    ctypes, k = _k32()
    h = k.CreateMutexW(None, False, MUTEX_NAME)
    err = ctypes.get_last_error()
    if not h:
        return True                     # no mutex at all: never block the launcher over this
    if err == ERROR_ALREADY_EXISTS:
        k.CloseHandle(h)
        return False
    _handle = h
    return True


def acquire(wait=None):
    """Take the launcher's mutex. Waits up to `wait` seconds for another launcher to close (default: 20 s when this
    is a restart, else 1.5 s, which covers a window that is just closing). True when this launcher may start."""
    if sys.platform != "win32":
        return True
    if wait is None:
        wait = 20.0 if os.environ.get(RESTART_ENV) == "1" else 1.5
    end = time.monotonic() + wait
    while True:
        try:
            if _try_once():
                return True
        except Exception:  # noqa: BLE001 - a failure here must never stop the launcher from starting
            return True
        if time.monotonic() >= end:
            return False
        time.sleep(0.25)


def find_window():
    """The open launcher window (a Tk toplevel titled "ESYS_OpenLauncher_Free ..."), or None."""
    if sys.platform != "win32":
        return None
    import ctypes
    from ctypes import wintypes
    u = ctypes.WinDLL("user32")
    found = []
    proc = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)

    def cb(hwnd, _):
        n = u.GetWindowTextLengthW(hwnd)
        if n <= 0:
            return True
        buf = ctypes.create_unicode_buffer(n + 1)
        u.GetWindowTextW(hwnd, buf, n + 1)
        cls = ctypes.create_unicode_buffer(64)
        u.GetClassNameW(hwnd, cls, 64)
        title = buf.value
        if cls.value == "TkTopLevel" and (title == TITLE_PREFIX or title.startswith(TITLE_PREFIX + " ")):
            found.append(hwnd)
            return False
        return True

    try:
        u.EnumWindows(proc(cb), 0)
    except Exception:  # noqa: BLE001
        return None
    return found[0] if found else None


def bring_to_front(hwnd):
    if not hwnd:
        return
    try:
        import ctypes
        u = ctypes.WinDLL("user32")
        if u.IsIconic(hwnd):
            u.ShowWindow(hwnd, 9)        # SW_RESTORE
        else:
            u.ShowWindow(hwnd, 5)        # SW_SHOW
        u.SetForegroundWindow(hwnd)
    except Exception:  # noqa: BLE001 - cosmetic only
        pass


def tell_already_running(tr=lambda s: s):
    """Message box: the launcher is already running. Then the open window comes to the front."""
    win = find_window()
    bring_to_front(win)   # now, while this start (a click on the shortcut) may still bring a window forward
    text = (tr("ESYS_OpenLauncher_Free is already running.") + "\n\n"
            + tr("The window that is already open is brought to the front."))
    try:
        import ctypes
        # MB_OK | MB_ICONINFORMATION | MB_SETFOREGROUND | MB_TOPMOST
        ctypes.WinDLL("user32").MessageBoxW(None, text, "ESYS_OpenLauncher_Free", 0x0 | 0x40 | 0x10000 | 0x40000)
    except Exception:  # noqa: BLE001
        pass
    bring_to_front(win or find_window())
