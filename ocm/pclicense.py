r"""Approval keys for the EXE build (installer\Build-EXE.ps1 -RequireLicense), checked by an approval server.

A build made with -RequireLicense carries license_required.json: the approval server's address and its public key.
Its setup program and the launcher run only with an approval key, used on one PC:

  - The issuer makes a key (EOLF-XXXX-XXXX-XXXX-XXXX) with a last day, or none, on the server
    (installer\license_tool.py issue --days N) and sends it.
  - Entered at setup or at the first start, it is sent to the server with this PC's code: 20 characters hashed from
    the BIOS UUID, BIOS serial number and system disk serial number (the numbers themselves never leave the PC).
    An unused key is bound to this PC; a key bound to another PC is refused; this PC may remove and reinstall.
  - The server answers with a token, signed with the issuer's key, holding the key's current last day. It is saved
    (license.json) and checked against the public key, so it can't be edited or faked.
  - Every start asks the server again (a few seconds at most): a period changed on the server replaces the saved
    one, a revoked key or one moved to another PC locks. Without internet the saved token counts, up to its last
    day. Turning the clock back doesn't help: the latest date seen (here or from the server) counts (license.seen).

Builds without -RequireLicense (and every source / Setup.bat install) never ask for a key.
Standard library only: the setup program uses this module too.
"""
import base64
import hashlib
import json
import os
import subprocess
import sys

INFO_FILE = "license_required.json"
LICENSE_FILE = "license.json"
SEEN_FILE = "license.seen"
TIMEOUT = 4
NO_WINDOW = 0x08000000

# ------------------------------------------------------------------ Ed25519 (RFC 8032), pure Python
_p = 2 ** 255 - 19
_L = 2 ** 252 + 27742317777372353535851937790883648493
_d = -121665 * pow(121666, _p - 2, _p) % _p
_I = pow(2, (_p - 1) // 4, _p)


def _inv(x):
    return pow(x, _p - 2, _p)


def _recover_x(y, sign):
    if y >= _p:
        return None
    x2 = (y * y - 1) * _inv(_d * y * y + 1)
    if x2 == 0:
        return None if sign else 0
    x = pow(x2, (_p + 3) // 8, _p)
    if (x * x - x2) % _p != 0:
        x = x * _I % _p
    if (x * x - x2) % _p != 0:
        return None
    if (x & 1) != sign:
        x = _p - x
    return x


_Gy = 4 * _inv(5) % _p
_Gx = _recover_x(_Gy, 0)
_G = (_Gx, _Gy, 1, _Gx * _Gy % _p)


def _add(P, Q):
    A = (P[1] - P[0]) * (Q[1] - Q[0]) % _p
    B = (P[1] + P[0]) * (Q[1] + Q[0]) % _p
    C = 2 * P[3] * Q[3] * _d % _p
    D = 2 * P[2] * Q[2] % _p
    E, F, G, H = B - A, D - C, D + C, B + A
    return (E * F, G * H, F * G, E * H)


def _mul(s, P):
    Q = (0, 1, 1, 0)
    while s > 0:
        if s & 1:
            Q = _add(Q, P)
        P = _add(P, P)
        s >>= 1
    return Q


def _equal(P, Q):
    if (P[0] * Q[2] - Q[0] * P[2]) % _p != 0:
        return False
    return (P[1] * Q[2] - Q[1] * P[2]) % _p == 0


def _compress(P):
    zinv = _inv(P[2])
    x, y = P[0] * zinv % _p, P[1] * zinv % _p
    return int.to_bytes(y | ((x & 1) << 255), 32, "little")


def _decompress(s):
    if len(s) != 32:
        return None
    y = int.from_bytes(s, "little")
    sign = y >> 255
    y &= (1 << 255) - 1
    x = _recover_x(y, sign)
    if x is None:
        return None
    return (x, y, 1, x * y % _p)


def _sha512_int(b):
    return int.from_bytes(hashlib.sha512(b).digest(), "little")


def _secret_expand(secret):
    h = hashlib.sha512(secret).digest()
    a = int.from_bytes(h[:32], "little")
    a &= (1 << 254) - 8
    a |= 1 << 254
    return a, h[32:]


def public_key(secret):
    a, _ = _secret_expand(secret)
    return _compress(_mul(a, _G))


def sign(secret, msg):
    a, prefix = _secret_expand(secret)
    A = _compress(_mul(a, _G))
    r = _sha512_int(prefix + msg) % _L
    R = _compress(_mul(r, _G))
    h = _sha512_int(R + A + msg) % _L
    return R + int.to_bytes((r + h * a) % _L, 32, "little")


def verify(public, msg, signature):
    if len(public) != 32 or len(signature) != 64:
        return False
    A = _decompress(public)
    R = _decompress(signature[:32])
    if not A or not R:
        return False
    s = int.from_bytes(signature[32:], "little")
    if s >= _L:
        return False
    h = _sha512_int(signature[:32] + public + msg) % _L
    return _equal(_mul(s, _G), _add(R, _mul(h, A)))


# ------------------------------------------------------------------ PC code and keys
def _ps(command):
    """Output of a PowerShell command (hidden window), '' on failure."""
    try:
        r = subprocess.run(["powershell", "-NoProfile", "-NonInteractive", "-Command", command],
                           capture_output=True, text=True, timeout=30,
                           creationflags=NO_WINDOW if sys.platform == "win32" else 0)
        return (r.stdout or "").strip()
    except (OSError, subprocess.SubprocessError):
        return ""


def _smbios():
    """(system UUID, system serial) from the firmware's SMBIOS table (type 1), read through Windows directly."""
    import ctypes
    k32 = ctypes.windll.kernel32
    sig = 0x52534D42                                     # 'RSMB'
    size = k32.GetSystemFirmwareTable(sig, 0, None, 0)
    if not size:
        return "", ""
    buf = ctypes.create_string_buffer(size)
    if k32.GetSystemFirmwareTable(sig, 0, buf, size) != size:
        return "", ""
    data = buf.raw[8:8 + int.from_bytes(buf.raw[4:8], "little")]
    i = 0
    while i + 4 <= len(data):
        typ, length = data[i], data[i + 1]
        if length < 4:
            break
        end = data.find(b"\0\0", i + length)
        if end < 0:
            break
        strings = data[i + length:end].split(b"\0")
        if typ == 1 and length >= 0x19:
            u = data[i + 8:i + 24]
            uuid = "" if u in (b"\0" * 16, b"\xff" * 16) else (
                u[3::-1] + u[5:3:-1] + u[7:5:-1] + u[8:]).hex().upper()
            if uuid:                                     # the form Windows shows: 8-4-4-4-12
                uuid = "-".join((uuid[:8], uuid[8:12], uuid[12:16], uuid[16:20], uuid[20:]))
            n = data[i + 7]
            serial = strings[n - 1].decode("ascii", "replace").strip() if 0 < n <= len(strings) else ""
            return uuid, serial
        if typ == 127:
            break
        i = end + 2
    return "", ""


def _disk_serial():
    """Serial number of the disk Windows is installed on (storage property query; no admin rights needed)."""
    import ctypes
    from ctypes import wintypes
    k32 = ctypes.windll.kernel32
    k32.CreateFileW.restype = wintypes.HANDLE
    k32.CreateFileW.argtypes = [wintypes.LPCWSTR, wintypes.DWORD, wintypes.DWORD, ctypes.c_void_p, wintypes.DWORD,
                                wintypes.DWORD, wintypes.HANDLE]
    k32.DeviceIoControl.argtypes = [wintypes.HANDLE, wintypes.DWORD, ctypes.c_void_p, wintypes.DWORD,
                                    ctypes.c_void_p, wintypes.DWORD, ctypes.POINTER(wintypes.DWORD), ctypes.c_void_p]
    bad = wintypes.HANDLE(-1).value

    def open_(path):
        return k32.CreateFileW(path, 0, 3, None, 3, 0, None)        # no access needed for these queries

    got = wintypes.DWORD()
    drive = (os.environ.get("SystemDrive") or "C:").rstrip("\\")
    disk = 0
    h = open_("\\\\.\\" + drive)
    if h and h != bad:
        out = ctypes.create_string_buffer(1024)
        if k32.DeviceIoControl(h, 0x00560000, None, 0, out, 1024, ctypes.byref(got), None):   # disk extents
            if int.from_bytes(out.raw[0:4], "little"):
                disk = int.from_bytes(out.raw[8:12], "little")
        k32.CloseHandle(h)
    h = open_(f"\\\\.\\PhysicalDrive{disk}")
    if not h or h == bad:
        return ""
    try:
        query = (0).to_bytes(4, "little") + (0).to_bytes(4, "little") + b"\0" * 4   # device property, standard
        out = ctypes.create_string_buffer(4096)
        if not k32.DeviceIoControl(h, 0x002D1400, query, len(query), out, 4096, ctypes.byref(got), None):
            return ""
        off = int.from_bytes(out.raw[24:28], "little")
        if not off or off >= got.value:
            return ""
        return out.raw[off:out.raw.index(b"\0", off)].decode("ascii", "replace").strip()
    finally:
        k32.CloseHandle(h)


def hardware_parts():
    """[BIOS UUID, BIOS serial, system disk serial] of this PC (each '' if Windows doesn't report it)."""
    if sys.platform == "win32":
        try:
            uuid, serial = _smbios()
            disk = _disk_serial()
            if uuid or serial or disk:
                return [" ".join(x.split()).upper() for x in (uuid, serial, disk)]
        except Exception:  # noqa: BLE001  (any failure: ask PowerShell instead)
            pass
    out = _ps(
        "$ErrorActionPreference='SilentlyContinue';"
        "$u=(Get-CimInstance Win32_ComputerSystemProduct).UUID;"
        "$b=(Get-CimInstance Win32_BIOS).SerialNumber;"
        "$n=(Get-Partition -DriveLetter ($env:SystemDrive.TrimEnd(':')) | Get-Disk).SerialNumber;"
        "if (-not $n) { $n=(Get-CimInstance Win32_DiskDrive | Sort-Object Index | Select-Object -First 1).SerialNumber };"
        "Write-Output ('U=' + $u); Write-Output ('B=' + $b); Write-Output ('D=' + $n)")
    vals = {}
    for line in out.splitlines():
        if "=" in line:
            k, v = line.split("=", 1)
            vals[k.strip()] = " ".join(v.split()).upper()
    return [vals.get("U", ""), vals.get("B", ""), vals.get("D", "")]


def pc_code(parts=None):
    """'ABCDE-FGHIJ-KLMNO-PQRST', or '' if no hardware id could be read at all."""
    parts = hardware_parts() if parts is None else parts
    if not any(parts):
        return ""
    digest = hashlib.sha256(("ESYS_OLF-PC|" + "|".join(parts)).encode("utf-8")).digest()
    code = base64.b32encode(digest).decode("ascii")[:20]
    return "-".join(code[i:i + 5] for i in range(0, 20, 5))


def norm_key(key):
    """'EOLF-ABCD-EFGH-JKLM-NPQR' from what was typed (case, spaces and dashes don't matter), or ''."""
    k = "".join(ch for ch in (key or "").upper() if ch.isalnum())
    if not k.startswith("EOLF") or len(k) != 20:
        return ""
    return "-".join(("EOLF", k[4:8], k[8:12], k[12:16], k[16:20]))


def norm_pc(code):
    return "".join(ch for ch in (code or "").upper() if ch.isalnum())


def today():
    import datetime
    return int(datetime.date.today().strftime("%Y%m%d"))


def fmt_day(day):
    s = str(day)
    return f"{s[:4]}-{s[4:6]}-{s[6:]}" if len(s) == 8 else s


def required(folder):
    """{'public_key': bytes, 'server': url} if the build in folder needs an approval key, else None."""
    path = os.path.join(folder, INFO_FILE)
    if not os.path.isfile(path):
        return None
    try:
        with open(path, encoding="utf-8") as f:
            info = json.load(f)
        return {"public_key": bytes.fromhex(info["public_key"]), "server": info["server"].rstrip("/")}
    except (OSError, ValueError, KeyError, AttributeError):
        return {"public_key": b"\0" * 32, "server": ""}     # damaged: nothing verifies, so it stays locked


def token_data(public, token, key, code):
    """The token's content ({'k', 'pc', 'until', 'today', 't'}) if the server signed it for this key and PC."""
    try:
        body, sig = token.split(".")
        payload = base64.b64decode(body)
        if not verify(public, payload, base64.b64decode(sig)):
            return None
        data = json.loads(payload.decode("utf-8"))
    except (ValueError, AttributeError, TypeError):
        return None
    if data.get("k") != norm_key(key) or data.get("pc") != norm_pc(code):
        return None
    if not isinstance(data.get("until"), int):
        return None
    return data


def read_license(folder):
    try:
        with open(os.path.join(folder, LICENSE_FILE), encoding="utf-8") as f:
            data = json.load(f)
        return data if isinstance(data, dict) else {}
    except (OSError, ValueError):
        return {}


def write_license(folder, key, token):
    os.makedirs(folder, exist_ok=True)
    with open(os.path.join(folder, LICENSE_FILE), "w", encoding="utf-8") as f:
        json.dump({"key": norm_key(key), "token": token}, f)


def seen_day(folder, server_day=0):
    """today, or a later date seen before (here or from the server) if the clock was turned back; kept."""
    path = os.path.join(folder, SEEN_FILE)
    try:
        with open(path, encoding="ascii") as f:
            seen = int(f.read().strip() or 0)
    except (OSError, ValueError):
        seen = 0
    day = max(today(), seen, int(server_day or 0))
    if day > seen:
        try:
            os.makedirs(folder, exist_ok=True)
            with open(path, "w", encoding="ascii") as f:
                f.write(f"{day}\n")
        except OSError:
            pass
    return day


def ask_server(info, key, code):
    """('ok', token) / ('unknown_key' | 'other_pc' | 'revoked' | 'offline' | 'error', None)."""
    import urllib.error
    import urllib.request
    if not info.get("server"):
        return "error", None
    req = urllib.request.Request(info["server"] + "/v1/license", method="POST",
                                 data=json.dumps({"key": norm_key(key), "pc": norm_pc(code)}).encode("utf-8"),
                                 headers={"content-type": "application/json",
                                          "user-agent": "ESYS_OpenLauncher_Free"})
    try:
        with urllib.request.urlopen(req, timeout=TIMEOUT) as r:
            data = json.loads(r.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        try:
            err = json.loads(e.read().decode("utf-8")).get("error", "")
        except (ValueError, OSError):
            err = ""
        return (err if err in ("unknown_key", "other_pc", "revoked") else "error"), None
    except (OSError, ValueError):
        return "offline", None
    token = data.get("token") if isinstance(data, dict) else None
    if not token or not token_data(info["public_key"], token, key, code):
        return "error", None
    return "ok", token


# ------------------------------------------------------------------ the approval window
TEXT = {
    "title": ("Approval key", "승인 키", "承認キー", "授权密钥", "Clave de aprobación", "Clé d’autorisation",
              "Ключ подтверждения", "Freigabeschlüssel"),
    "head": ("Enter your approval key", "승인 키를 입력하세요", "承認キーを入力してください", "请输入授权密钥",
             "Introduce tu clave de aprobación", "Saisissez votre clé d’autorisation", "Введите ключ подтверждения",
             "Freigabeschlüssel eingeben"),
    "intro": ("Enter the approval key you received for ESYS_OpenLauncher_Free. A key works on one PC: the first PC "
              "it is used on. An internet connection is needed for this step.",
              "ESYS_OpenLauncher_Free 승인 키를 입력하세요. 키 하나는 처음 사용한 PC 1대에서만 쓸 수 있습니다. "
              "이 단계에는 인터넷 연결이 필요합니다.",
              "ESYS_OpenLauncher_Free の承認キーを入力してください。1 つのキーは最初に使った PC 1 台でのみ使えます。"
              "この手順にはインターネット接続が必要です。",
              "请输入 ESYS_OpenLauncher_Free 授权密钥。一个密钥只能用于第一次使用它的那台电脑。此步骤需要联网。",
              "Introduce la clave de aprobación de ESYS_OpenLauncher_Free. Una clave sirve en un solo PC: el primero "
              "en que se usa. Este paso necesita conexión a Internet.",
              "Saisissez la clé d’autorisation d’ESYS_OpenLauncher_Free. Une clé ne fonctionne que sur un PC : le "
              "premier où elle est utilisée. Une connexion Internet est nécessaire.",
              "Введите ключ подтверждения ESYS_OpenLauncher_Free. Ключ работает на одном ПК — первом, где он "
              "использован. Нужно подключение к интернету.",
              "Geben Sie den Freigabeschlüssel für ESYS_OpenLauncher_Free ein. Ein Schlüssel gilt für einen PC: den "
              "ersten, auf dem er benutzt wird. Dafür ist eine Internetverbindung nötig."),
    "key": ("Approval key", "승인 키", "承認キー", "授权密钥", "Clave de aprobación", "Clé d’autorisation",
            "Ключ подтверждения", "Freigabeschlüssel"),
    "ok": ("Approve", "승인", "承認", "授权", "Aprobar", "Autoriser", "Подтвердить", "Freigeben"),
    "cancel": ("Cancel", "취소", "キャンセル", "取消", "Cancelar", "Annuler", "Отмена", "Abbrechen"),
    "checking": ("Checking the key...", "키를 확인하는 중...", "キーを確認しています...", "正在验证密钥...",
                 "Comprobando la clave...", "Vérification de la clé...", "Проверка ключа...", "Schlüssel wird geprüft..."),
    "format": ("An approval key looks like EOLF-XXXX-XXXX-XXXX-XXXX.", "승인 키는 EOLF-XXXX-XXXX-XXXX-XXXX 형식입니다.",
               "承認キーは EOLF-XXXX-XXXX-XXXX-XXXX の形式です。", "授权密钥格式为 EOLF-XXXX-XXXX-XXXX-XXXX。",
               "Una clave tiene la forma EOLF-XXXX-XXXX-XXXX-XXXX.", "Une clé a la forme EOLF-XXXX-XXXX-XXXX-XXXX.",
               "Ключ выглядит так: EOLF-XXXX-XXXX-XXXX-XXXX.", "Ein Schlüssel sieht so aus: EOLF-XXXX-XXXX-XXXX-XXXX."),
    "unknown_key": ("This approval key doesn't exist. Check it and try again.",
                    "없는 승인 키입니다. 키를 확인하고 다시 입력하세요.", "この承認キーは存在しません。確認して再入力してください。",
                    "此授权密钥不存在。请检查后重试。", "Esta clave no existe. Compruébala e inténtalo de nuevo.",
                    "Cette clé n’existe pas. Vérifiez-la et réessayez.", "Такого ключа нет. Проверьте и повторите.",
                    "Diesen Schlüssel gibt es nicht. Prüfen Sie ihn und versuchen Sie es erneut."),
    "other_pc": ("This approval key is already used on another PC. A key works on one PC only.",
                 "이 승인 키는 이미 다른 PC에서 사용 중입니다. 키 하나는 PC 1대에서만 쓸 수 있습니다.",
                 "この承認キーは別の PC で使用中です。1 つのキーは PC 1 台でのみ使えます。",
                 "此授权密钥已在另一台电脑上使用。一个密钥只能用于一台电脑。",
                 "Esta clave ya se usa en otro PC. Una clave sirve en un solo PC.",
                 "Cette clé est déjà utilisée sur un autre PC. Une clé ne vaut que pour un PC.",
                 "Этот ключ уже используется на другом ПК. Ключ работает только на одном ПК.",
                 "Dieser Schlüssel wird schon auf einem anderen PC benutzt. Ein Schlüssel gilt nur für einen PC."),
    "revoked": ("This approval key has been cancelled.", "이 승인 키는 사용이 중지되었습니다.",
                "この承認キーは無効にされました。", "此授权密钥已被停用。", "Esta clave ha sido anulada.",
                "Cette clé a été annulée.", "Этот ключ отозван.", "Dieser Schlüssel wurde gesperrt."),
    "offline": ("The approval server can't be reached. Check the internet connection and try again.",
                "승인 서버에 연결할 수 없습니다. 인터넷 연결을 확인하고 다시 시도하세요.",
                "承認サーバーに接続できません。インターネット接続を確認して再試行してください。",
                "无法连接授权服务器。请检查网络连接后重试。",
                "No se puede conectar con el servidor de aprobación. Revisa la conexión e inténtalo de nuevo.",
                "Le serveur d’autorisation est injoignable. Vérifiez la connexion Internet et réessayez.",
                "Сервер подтверждения недоступен. Проверьте подключение к интернету и повторите.",
                "Der Freigabeserver ist nicht erreichbar. Prüfen Sie die Internetverbindung und versuchen Sie es erneut."),
    "error": ("The approval server gave an unexpected answer. Try again later.",
              "승인 서버의 응답이 올바르지 않습니다. 잠시 후 다시 시도하세요.",
              "承認サーバーの応答が正しくありません。しばらくしてから再試行してください。",
              "授权服务器返回了异常响应。请稍后重试。",
              "El servidor de aprobación respondió de forma inesperada. Inténtalo más tarde.",
              "Réponse inattendue du serveur d’autorisation. Réessayez plus tard.",
              "Неожиданный ответ сервера подтверждения. Повторите позже.",
              "Unerwartete Antwort des Freigabeservers. Später erneut versuchen."),
    "expired": ("This approval key's usage period ended on {day}.", "이 승인 키의 사용기간이 {day}에 끝났습니다.",
                "この承認キーの使用期間は {day} に終了しました。", "此授权密钥的有效期已于 {day} 结束。",
                "El período de uso de esta clave terminó el {day}.", "La période d’utilisation de cette clé a pris fin le {day}.",
                "Срок действия этого ключа закончился {day}.", "Der Nutzungszeitraum dieses Schlüssels endete am {day}."),
    "noid": ("This PC's hardware IDs could not be read, so it can't be approved.",
             "이 PC의 하드웨어 정보를 읽을 수 없어 승인할 수 없습니다.",
             "この PC のハードウェア情報を読み取れないため、承認できません。",
             "无法读取此电脑的硬件信息，无法授权。",
             "No se pudieron leer los datos de hardware de este PC, así que no se puede aprobar.",
             "Les identifiants matériels de ce PC sont illisibles : il ne peut pas être autorisé.",
             "Не удалось прочитать данные оборудования этого ПК, подтверждение невозможно.",
             "Die Hardware-Kennungen dieses PCs sind nicht lesbar, daher kann er nicht freigegeben werden."),
}
LANGS = ("en", "ko", "ja", "zh", "es", "fr", "ru", "de")


def windows_lang():
    """The Windows display language, if it is one of the eight, else 'en'."""
    try:
        import ctypes
        primary = ctypes.windll.kernel32.GetUserDefaultUILanguage() & 0x3FF
        return {0x12: "ko", 0x11: "ja", 0x04: "zh", 0x0A: "es", 0x0C: "fr", 0x19: "ru", 0x07: "de"}.get(primary, "en")
    except Exception:  # noqa: BLE001
        return "en"


def _t(key, lang, **kw):
    return TEXT[key][LANGS.index(lang) if lang in LANGS else 0].format(**kw)


def ask_key(submit, lang="en", key="", message="", icon=None):
    """The approval window (blue dark, like the launcher). submit(key) -> (True, result) or (False, message), run
    in a worker thread. Returns the result of the accepted key, or None when cancelled."""
    import threading
    import tkinter as tk
    C = {"bg": "#0f1218", "card": "#141a24", "card2": "#1c2330", "border": "#263042", "text": "#eef2f8",
         "muted": "#a3adbc", "faint": "#697586", "accent": "#2f7bff", "accent_hi": "#4d8dff", "bad": "#ff6b76"}
    family = "Malgun Gothic" if lang == "ko" else ("Yu Gothic UI" if lang == "ja" else "Segoe UI")
    win = tk.Tk()
    win.withdraw()
    win.title(_t("title", lang))
    win.configure(bg=C["bg"])
    win.resizable(False, False)
    if icon and os.path.isfile(icon):
        try:
            win.iconbitmap(default=icon)
        except tk.TclError:
            pass
    state = {"result": None, "busy": False}
    outer = tk.Frame(win, bg=C["bg"], padx=22, pady=18)
    outer.pack(fill="both", expand=True)
    tk.Frame(outer, bg=C["accent"], height=3).pack(fill="x")
    head = tk.Frame(outer, bg=C["card"], padx=16, pady=14)
    head.pack(fill="x")
    tk.Label(head, text=_t("head", lang), bg=C["card"], fg=C["text"], font=(family, 13, "bold"),
             anchor="w").pack(fill="x")
    tk.Label(head, text=_t("intro", lang), bg=C["card"], fg=C["muted"], font=(family, 10), anchor="w",
             justify="left", wraplength=460).pack(fill="x", pady=(6, 0))
    tk.Label(outer, text=_t("key", lang), bg=C["bg"], fg=C["muted"], font=(family, 9),
             anchor="w").pack(fill="x", pady=(14, 2))
    var = tk.StringVar(value=key)
    entry = tk.Entry(outer, textvariable=var, bg=C["card"], fg=C["accent_hi"], insertbackground=C["text"],
                     relief="flat", font=("Consolas", 15, "bold"), highlightthickness=1, justify="center",
                     highlightbackground=C["border"], highlightcolor=C["accent"])
    entry.pack(fill="x", ipady=8)
    entry.focus_set()
    msg = tk.StringVar(value=message)
    msg_label = tk.Label(outer, textvariable=msg, bg=C["bg"], fg=C["bad"], font=(family, 9), anchor="w",
                         justify="left", wraplength=470)
    msg_label.pack(fill="x", pady=(8, 0))

    def button(parent_, text, cmd, primary=False):
        bg, fg = (C["accent"], "#ffffff") if primary else (C["card2"], C["muted"])
        b = tk.Label(parent_, text=text, bg=bg, fg=fg, font=(family, 10, "bold" if primary else "normal"),
                     padx=18, pady=6, cursor="hand2", highlightthickness=1,
                     highlightbackground=C["accent"] if primary else C["border"])
        b.bind("<Button-1>", lambda _e: cmd())
        b.bind("<Enter>", lambda _e: b.configure(bg=C["accent_hi"] if primary else C["border"]))
        b.bind("<Leave>", lambda _e: b.configure(bg=bg))
        return b

    def close(result=None):
        if state["busy"] and result is None:
            return
        state["result"] = result
        win.destroy()

    def done(ok, value):
        state["busy"] = False
        if ok:
            close(value)
        else:
            msg_label.configure(fg=C["bad"])
            msg.set(value)

    def approve():
        if state["busy"]:
            return
        if not norm_key(var.get()):
            msg_label.configure(fg=C["bad"])
            msg.set(_t("format", lang))
            return
        state["busy"] = True
        msg_label.configure(fg=C["muted"])
        msg.set(_t("checking", lang))
        typed = var.get()

        def work():
            try:
                ok, value = submit(typed)
            except Exception:  # noqa: BLE001
                ok, value = False, _t("error", lang)
            win.after(0, lambda: done(ok, value))
        threading.Thread(target=work, daemon=True).start()

    btns = tk.Frame(outer, bg=C["bg"])
    btns.pack(fill="x", pady=(14, 0))
    button(btns, _t("ok", lang), approve, primary=True).pack(side="right")
    button(btns, _t("cancel", lang), lambda: close(None)).pack(side="right", padx=(0, 8))
    win.bind("<Return>", lambda _e: approve())
    win.bind("<Escape>", lambda _e: close(None))
    win.protocol("WM_DELETE_WINDOW", lambda: close(None))
    win.update_idletasks()
    x = (win.winfo_screenwidth() - win.winfo_reqwidth()) // 2
    y = (win.winfo_screenheight() - win.winfo_reqheight()) // 3
    win.geometry(f"+{x}+{y}")
    win.deiconify()
    win.lift()
    win.focus_force()
    win.after(150, entry.focus_force)               # the cursor in the key field, ready to type or paste
    win.mainloop()
    return state["result"]


# ------------------------------------------------------------------ the check
def check(folder, lang="en", icon=None, ask=None, store=None):
    """Approval for the build whose license_required.json is in folder. Returns (key, token) of a valid key for
    this PC (saved to store\\license.json, store = folder unless given), None when the build needs none, or False
    when it stays locked.
    The saved key is asked about online first: a changed period replaces the saved token, a refused key asks for
    another; offline, the saved token counts up to its last day."""
    info = required(folder)
    if info is None:
        return None
    ask = ask or ask_key
    code = pc_code()
    if not code:
        ask(lambda _k: (False, _t("noid", lang)), lang, message=_t("noid", lang), icon=icon)
        return False
    public = info["public_key"]
    folder = store or folder
    saved = read_license(folder)
    key, token = saved.get("key", ""), saved.get("token", "")
    message = ""
    if norm_key(key):
        status, fresh = ask_server(info, key, code)
        if status == "ok":
            token = fresh
            write_license(folder, key, token)
        elif status in ("unknown_key", "other_pc", "revoked"):
            token, message = "", _t(status, lang)
            write_license(folder, key, "")
        data = token_data(public, token, key, code) if token else None
        if data:
            now = seen_day(folder, data.get("today", 0))
            if data["until"] == 0 or now <= data["until"]:
                return key, token
            message = _t("expired", lang, day=fmt_day(data["until"]))

    def submit(typed):
        status, fresh = ask_server(info, typed, code)
        if status != "ok":
            return False, _t(status, lang)
        data = token_data(public, fresh, typed, code)
        now = seen_day(folder, data.get("today", 0))
        if data["until"] and now > data["until"]:
            return False, _t("expired", lang, day=fmt_day(data["until"]))
        return True, (norm_key(typed), fresh)

    got = ask(submit, lang, key=norm_key(key), message=message, icon=icon)
    if not got:
        return False
    try:
        write_license(folder, *got)
    except OSError:
        pass                         # approved for this run; asked again next time
    return got


def ensure(folder, lang="en", icon=None):
    """True if the launcher in folder may start (no key needed, or a valid key for this PC)."""
    return check(folder, lang, icon) is not False
