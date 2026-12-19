r"""Offline setup program for the Windows EXE build (built by installer\Build-EXE.ps1 into
dist\exe\ESYS_OpenLauncher_Free-Setup-<version>.exe, a single file).

It carries the EXE folder as payload.zip and installs it for the current user, without admin rights or internet:
  - into %LOCALAPPDATA%\Programs\ESYS_OpenLauncher_Free (or a folder the user picks)
  - Desktop / Start menu shortcuts (optional)
  - an entry in Settings > Apps, whose Uninstall runs "ESYS_OpenLauncher_Free.exe --uninstall"
Installing again into the same folder replaces the program files and keeps config.json, my_names.tsv and the
workspace (KEEP). The window speaks the Windows display language (one of the launcher's eight, else English).

Standalone on purpose: only the standard library, nothing from ocm\ (the setup EXE has no launcher files of its own)
except ocm\pclicense.py: a build made with -RequireLicense installs only with an approval key (one PC per key,
checked by the approval server).
"""
import json
import os
import shutil
import subprocess
import sys
import threading
import tkinter as tk
import winreg
import zipfile
from tkinter import filedialog, messagebox

if not getattr(sys, "frozen", False):                  # source run; the setup EXE bundles it (Build-EXE.ps1 --paths)
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "ocm"))
import pclicense  # noqa: E402

APP = "ESYS_OpenLauncher_Free"
EXE = APP + ".exe"
REG_KEY = r"Software\Microsoft\Windows\CurrentVersion\Uninstall\ESYS_OpenLauncher_Free_EXE"
KEEP = ("_internal/config.json", "_internal/workspace", "_internal/names/my_names.tsv", "_internal/license.json",
        "_internal/license.seen")
APPROVED = None                        # (key, token) approved for this PC in this run (a -RequireLicense build)
NO_WINDOW = 0x08000000
HERE = getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))
C = {"bg": "#0f1218", "side": "#0a0d13", "card": "#141a24", "card2": "#1c2330", "border": "#263042",
     "text": "#eef2f8", "muted": "#a3adbc", "faint": "#697586", "accent": "#2f7bff", "accent_hi": "#4d8dff",
     "accent_lo": "#1f4fa3", "check": "#151a22", "gray": "#56627a", "soft": "#7fb0ff", "bad": "#ff6b76",
     "ok": "#39c98a"}
LANGS = ("en", "ko", "ja", "zh", "es", "fr", "ru", "de")
T = {
    "title": ("{app} {ver} Setup", "{app} {ver} 설치", "{app} {ver} セットアップ", "{app} {ver} 安装程序",
              "Instalación de {app} {ver}", "Installation de {app} {ver}", "Установка {app} {ver}",
              "{app} {ver} Setup"),
    "welcome": ("Welcome", "환영합니다", "ようこそ", "欢迎", "Bienvenido", "Bienvenue", "Добро пожаловать", "Willkommen"),
    "intro": ("This installs {app} {ver} on this PC. No internet connection and no Python are needed.\n\n"
              "E-Sys and psdzdata are not part of it: they stay installed separately.",
              "이 PC에 {app} {ver}를 설치합니다. 인터넷 연결과 Python이 필요 없습니다.\n\n"
              "E-Sys와 psdzdata는 포함되지 않으며, 지금처럼 따로 설치되어 있어야 합니다.",
              "この PC に {app} {ver} をインストールします。インターネット接続と Python は不要です。\n\n"
              "E-Sys と psdzdata は含まれません。別途インストールされている必要があります。",
              "将在此电脑上安装 {app} {ver}。无需网络连接，也无需 Python。\n\n"
              "不包含 E-Sys 和 psdzdata，它们需要另行安装。",
              "Se instalará {app} {ver} en este PC. No se necesita conexión a Internet ni Python.\n\n"
              "E-Sys y psdzdata no se incluyen: deben estar instalados por separado.",
              "{app} {ver} va être installé sur ce PC. Aucune connexion Internet ni Python n’est nécessaire.\n\n"
              "E-Sys et psdzdata ne sont pas inclus : ils restent installés séparément.",
              "На этот ПК будет установлен {app} {ver}. Подключение к интернету и Python не нужны.\n\n"
              "E-Sys и psdzdata не входят в комплект: они устанавливаются отдельно.",
              "{app} {ver} wird auf diesem PC installiert. Keine Internetverbindung und kein Python nötig.\n\n"
              "E-Sys und psdzdata gehören nicht dazu: sie bleiben separat installiert."),
    "folder": ("Install folder", "설치 폴더", "インストール先", "安装文件夹", "Carpeta de instalación",
               "Dossier d’installation", "Папка установки", "Installationsordner"),
    "browse": ("Browse...", "찾아보기...", "参照...", "浏览...", "Examinar...", "Parcourir...", "Обзор...",
               "Durchsuchen..."),
    "desktop": ("Desktop shortcut", "바탕화면 바로가기", "デスクトップのショートカット", "桌面快捷方式",
                "Acceso directo en el escritorio", "Raccourci sur le Bureau", "Ярлык на рабочем столе",
                "Desktop-Verknüpfung"),
    "startmenu": ("Start menu shortcut", "시작 메뉴 바로가기", "スタートメニューのショートカット", "开始菜单快捷方式",
                  "Acceso directo en el menú Inicio", "Raccourci dans le menu Démarrer", "Ярлык в меню «Пуск»",
                  "Startmenü-Verknüpfung"),
    "update_note": ("{app} is already installed here: the program files are replaced, your settings and workspace "
                    "are kept.",
                    "이 폴더에 {app}가 이미 설치되어 있습니다. 프로그램 파일만 바꾸고 설정과 작업 폴더는 그대로 둡니다.",
                    "このフォルダーには {app} がインストール済みです。プログラムファイルのみ置き換え、設定と作業フォルダーは残します。",
                    "此文件夹中已安装 {app}：仅替换程序文件，保留设置和工作文件夹。",
                    "{app} ya está instalado aquí: se reemplazan los archivos del programa y se conservan la "
                    "configuración y el espacio de trabajo.",
                    "{app} est déjà installé ici : les fichiers du programme sont remplacés, vos paramètres et "
                    "l’espace de travail sont conservés.",
                    "{app} уже установлен здесь: файлы программы будут заменены, настройки и рабочая папка сохранятся.",
                    "{app} ist hier bereits installiert: die Programmdateien werden ersetzt, Einstellungen und "
                    "Arbeitsordner bleiben erhalten."),
    "back": ("< Back", "< 뒤로", "< 戻る", "< 上一步", "< Atrás", "< Précédent", "< Назад", "< Zurück"),
    "next": ("Next >", "다음 >", "次へ >", "下一步 >", "Siguiente >", "Suivant >", "Далее >", "Weiter >"),
    "install": ("Install", "설치", "インストール", "安装", "Instalar", "Installer", "Установить", "Installieren"),
    "cancel": ("Cancel", "취소", "キャンセル", "取消", "Cancelar", "Annuler", "Отмена", "Abbrechen"),
    "finish": ("Finish", "마침", "完了", "完成", "Finalizar", "Terminer", "Готово", "Fertig stellen"),
    "installing": ("Installing...", "설치하는 중...", "インストール中...", "正在安装...", "Instalando...",
                   "Installation...", "Установка...", "Installation läuft..."),
    "done": ("Installation complete", "설치 완료", "インストール完了", "安装完成", "Instalación completada",
             "Installation terminée", "Установка завершена", "Installation abgeschlossen"),
    "done_text": ("{app} {ver} has been installed in:\n{dir}\n\nUninstall it in Windows Settings > Apps.",
                  "{app} {ver}를 다음 위치에 설치했습니다:\n{dir}\n\n제거는 Windows 설정 > 앱에서 할 수 있습니다.",
                  "{app} {ver} を次の場所にインストールしました：\n{dir}\n\nアンインストールは Windows の設定 > アプリから行えます。",
                  "{app} {ver} 已安装到：\n{dir}\n\n可在 Windows 设置 > 应用中卸载。",
                  "{app} {ver} se ha instalado en:\n{dir}\n\nPuedes desinstalarlo en Configuración de Windows > Aplicaciones.",
                  "{app} {ver} a été installé dans :\n{dir}\n\nDésinstallez-le dans Paramètres Windows > Applications.",
                  "{app} {ver} установлен в:\n{dir}\n\nУдалить его можно в Параметры Windows > Приложения.",
                  "{app} {ver} wurde installiert in:\n{dir}\n\nDeinstallieren über Windows-Einstellungen > Apps."),
    "launch": ("Start {app} now", "지금 {app} 실행", "今すぐ {app} を起動", "立即启动 {app}", "Iniciar {app} ahora",
               "Lancer {app} maintenant", "Запустить {app} сейчас", "{app} jetzt starten"),
    "running": ("{app} or E-Sys is running from this folder. Close it, then press OK to try again.",
                "이 폴더의 {app} 또는 E-Sys가 실행 중입니다. 닫은 뒤 확인을 눌러 다시 시도하세요.",
                "このフォルダーの {app} または E-Sys が実行中です。閉じてから OK を押して再試行してください。",
                "此文件夹中的 {app} 或 E-Sys 正在运行。请关闭后按“确定”重试。",
                "{app} o E-Sys se está ejecutando desde esta carpeta. Ciérralo y pulsa Aceptar para reintentar.",
                "{app} ou E-Sys s’exécute depuis ce dossier. Fermez-le, puis cliquez sur OK pour réessayer.",
                "{app} или E-Sys запущен из этой папки. Закройте его и нажмите OK, чтобы повторить.",
                "{app} oder E-Sys läuft aus diesem Ordner. Schließen Sie es und klicken Sie auf OK."),
    "not_empty": ("This folder is not empty and has no {app} install in it. Choose an empty or new folder.",
                  "이 폴더는 비어 있지 않고 {app} 설치 폴더도 아닙니다. 비어 있거나 새 폴더를 선택하세요.",
                  "このフォルダーは空ではなく、{app} のインストール先でもありません。空のフォルダーか新しいフォルダーを選んでください。",
                  "此文件夹不为空，也不是 {app} 的安装文件夹。请选择空文件夹或新文件夹。",
                  "Esta carpeta no está vacía y no contiene una instalación de {app}. Elige una carpeta vacía o nueva.",
                  "Ce dossier n’est pas vide et ne contient pas {app}. Choisissez un dossier vide ou nouveau.",
                  "Эта папка не пуста и не содержит установку {app}. Выберите пустую или новую папку.",
                  "Dieser Ordner ist nicht leer und enthält keine {app}-Installation. Wählen Sie einen leeren Ordner."),
    "failed": ("Installation failed:", "설치하지 못했습니다:", "インストールに失敗しました：", "安装失败：",
               "La instalación falló:", "L’installation a échoué :", "Не удалось установить:",
               "Installation fehlgeschlagen:"),
    "cancel_q": ("Cancel the installation?", "설치를 취소할까요?", "インストールをキャンセルしますか？", "取消安装？",
                 "¿Cancelar la instalación?", "Annuler l’installation ?", "Отменить установку?",
                 "Installation abbrechen?"),
    "subtitle": ("E-Sys coding · diagnostics launcher", "E-Sys 코딩 · 진단 런처", "E-Sys コーディング・診断ランチャー",
                 "E-Sys 编码 · 诊断启动器", "Lanzador de codificación y diagnóstico E-Sys",
                 "Lanceur de codage et diagnostic E-Sys", "Лаунчер кодирования и диагностики E-Sys",
                 "E-Sys Codier- und Diagnose-Launcher"),
    "installed": ("Already installed on this PC", "이 PC에 이미 설치되어 있습니다", "この PC にインストール済みです",
                  "此电脑上已安装", "Ya está instalado en este PC", "Déjà installé sur ce PC",
                  "Уже установлен на этом ПК", "Bereits auf diesem PC installiert"),
    "installed_ver": ("Installed version", "설치된 버전", "インストール済みのバージョン", "已安装版本",
                      "Versión instalada", "Version installée", "Установленная версия", "Installierte Version"),
    "this_ver": ("This setup", "이 설치 파일", "このセットアップ", "此安装程序", "Este instalador",
                 "Ce programme d’installation", "Этот установщик", "Dieses Setup"),
    "location": ("Location", "설치 위치", "場所", "位置", "Ubicación", "Emplacement", "Расположение", "Speicherort"),
    "reinstall": ("Reinstall", "다시 설치", "再インストール", "重新安装", "Reinstalar", "Réinstaller",
                  "Переустановить", "Neu installieren"),
    "update": ("Update", "업데이트", "アップデート", "更新", "Actualizar", "Mettre à jour", "Обновить", "Aktualisieren"),
    "keep_note": ("Settings and workspace are kept.", "설정과 작업 폴더는 그대로 유지됩니다.",
                  "設定と作業フォルダーはそのまま残ります。", "设置和工作文件夹将保留。",
                  "Se conservan la configuración y el espacio de trabajo.",
                  "Les paramètres et l’espace de travail sont conservés.",
                  "Настройки и рабочая папка сохраняются.", "Einstellungen und Arbeitsordner bleiben erhalten."),
    "older_note": ("This setup is older than the installed version.", "이 설치 파일이 설치된 버전보다 오래되었습니다.",
                   "このセットアップはインストール済みのバージョンより古いです。", "此安装程序比已安装的版本旧。",
                   "Este instalador es más antiguo que la versión instalada.",
                   "Ce programme d’installation est plus ancien que la version installée.",
                   "Этот установщик старее установленной версии.",
                   "Dieses Setup ist älter als die installierte Version."),
    "remove": ("Remove", "제거", "削除", "卸载", "Desinstalar", "Supprimer", "Удалить", "Entfernen"),
    "removing": ("Removing...", "제거하는 중...", "削除中...", "正在卸载...", "Desinstalando...", "Suppression...",
                 "Удаление...", "Wird entfernt..."),
    "removed": ("{app} has been removed from this PC.", "이 PC에서 {app}를 제거했습니다.",
                "この PC から {app} を削除しました。", "已从此电脑卸载 {app}。", "{app} se ha desinstalado de este PC.",
                "{app} a été supprimé de ce PC.", "{app} удалён с этого ПК.", "{app} wurde von diesem PC entfernt."),
    "close": ("Close", "닫기", "閉じる", "关闭", "Cerrar", "Fermer", "Закрыть", "Schließen"),
    "start": ("Start", "실행", "起動", "启动", "Iniciar", "Lancer", "Запустить", "Starten"),
    "done_short": ("Installed in:", "설치 위치:", "インストール先:", "安装位置：", "Instalado en:", "Installé dans :",
                   "Установлено в:", "Installiert in:"),
}


def ui_language():
    try:
        import ctypes
        primary = ctypes.windll.kernel32.GetUserDefaultUILanguage() & 0x3FF
        return {0x12: "ko", 0x11: "ja", 0x04: "zh", 0x0A: "es", 0x0C: "fr", 0x19: "ru", 0x07: "de"}.get(primary, "en")
    except Exception:
        return "en"


LANG = ui_language()


def info():
    try:
        with open(os.path.join(HERE, "setup_info.json"), encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return {"version": ""}


VERSION = info().get("version", "")


def t(key, **kw):
    row = T[key]
    text = row[LANGS.index(LANG)] if LANG in LANGS else row[0]
    return text.format(app=APP, ver=VERSION, **kw)


def default_dir():
    base = os.environ.get("LOCALAPPDATA") or os.path.expanduser("~")
    return os.path.join(base, "Programs", APP)


def is_install(folder):
    return os.path.isfile(os.path.join(folder, EXE)) and os.path.isdir(os.path.join(folder, "_internal"))


def folder_problem(folder):
    """None if setup may install into folder, else the reason ('not_empty')."""
    if not os.path.exists(folder) or is_install(folder):
        return None
    if os.path.isdir(folder) and not os.listdir(folder):
        return None
    return "not_empty"


def running_from(folder):
    """Processes started from folder or with it on their command line (the launcher, its E-Sys, helpers)."""
    ps = ("$d=$env:OCM_DIR.TrimEnd('\\'); Get-CimInstance Win32_Process | Where-Object { "
          "($_.ExecutablePath -and $_.ExecutablePath.StartsWith($d + '\\', 'OrdinalIgnoreCase')) -or "
          "($_.CommandLine -and $_.CommandLine.IndexOf($d + '\\', [StringComparison]::OrdinalIgnoreCase) -ge 0) } | "
          "Where-Object { $_.ProcessId -ne $PID } | ForEach-Object { $_.Name }")
    try:
        r = subprocess.run(["powershell", "-NoProfile", "-NonInteractive", "-Command", ps], capture_output=True,
                           text=True, env=dict(os.environ, OCM_DIR=os.path.abspath(folder)),
                           creationflags=NO_WINDOW, timeout=60)
        return [n for n in r.stdout.split() if n.lower() != "powershell.exe"]
    except (OSError, subprocess.SubprocessError):
        return []


def _kept(rel):
    rel = rel.replace("\\", "/")
    return any(rel == k or rel.startswith(k + "/") or k.startswith(rel + "/") for k in KEEP)


def clear_old(folder):
    """Delete an earlier install's program files; KEEP (settings, names, workspace) stays."""
    for dirpath, dirnames, filenames in os.walk(folder, topdown=False):
        for name in filenames:
            path = os.path.join(dirpath, name)
            if not _kept(os.path.relpath(path, folder)):
                os.remove(path)
        for name in dirnames:
            path = os.path.join(dirpath, name)
            rel = os.path.relpath(path, folder)
            if not _kept(rel) and os.path.isdir(path) and not os.listdir(path):
                os.rmdir(path)


def extract(folder, progress):
    """Unpack payload.zip (its top folder is ESYS_OpenLauncher_Free\\) into folder; never over a kept file."""
    with zipfile.ZipFile(os.path.join(HERE, "payload.zip")) as z:
        items = [i for i in z.infolist() if not i.filename.endswith(("/", "\\"))]
        total = sum(i.file_size for i in items) or 1
        done = 0
        for i in items:
            name = i.filename.replace("\\", "/")          # Windows PowerShell 5's Compress-Archive writes backslashes
            rel = name.split("/", 1)[1] if "/" in name else name
            if not rel or ".." in rel.split("/"):
                continue
            out = os.path.join(folder, *rel.split("/"))
            if _kept(rel) and os.path.exists(out):
                continue
            os.makedirs(os.path.dirname(out), exist_ok=True)
            with z.open(i) as src, open(out, "wb") as dst:
                shutil.copyfileobj(src, dst, 1024 * 1024)
            done += i.file_size
            progress(done / total)
        return total


def shortcuts(folder, desktop, startmenu):
    places = (["Desktop"] if desktop else []) + (["Programs"] if startmenu else [])
    if not places:
        return
    ps = ("foreach ($p in ($env:OCM_PLACES -split ',')) { $d=[Environment]::GetFolderPath($p); "
          "$s=(New-Object -ComObject WScript.Shell).CreateShortcut((Join-Path $d ($env:OCM_APP + '.lnk'))); "
          "$s.TargetPath=$env:OCM_EXE; $s.WorkingDirectory=$env:OCM_DIR; $s.IconLocation=$env:OCM_EXE + ',0'; "
          "$s.Description=$env:OCM_APP; $s.Save() }")
    env = dict(os.environ, OCM_PLACES=",".join(places), OCM_APP=APP, OCM_DIR=folder,
               OCM_EXE=os.path.join(folder, EXE))
    subprocess.run(["powershell", "-NoProfile", "-NonInteractive", "-Command", ps], env=env, capture_output=True,
                   creationflags=NO_WINDOW, timeout=60)


def folder_size(folder):
    total = 0
    for dirpath, _dirs, files in os.walk(folder):
        for name in files:
            try:
                total += os.path.getsize(os.path.join(dirpath, name))
            except OSError:
                pass
    return total


def register(folder, size_bytes):
    """The entry in Settings > Apps and Control Panel > Programs and Features."""
    import datetime
    exe = os.path.join(folder, EXE)
    size_bytes = max(size_bytes, folder_size(folder))
    with winreg.CreateKey(winreg.HKEY_CURRENT_USER, REG_KEY) as k:
        for name, value in (("DisplayName", APP), ("DisplayVersion", VERSION.lstrip("v")), ("Publisher", "Edward"),
                            ("DisplayIcon", exe + ",0"), ("InstallLocation", folder),
                            ("InstallDate", datetime.date.today().strftime("%Y%m%d")),
                            ("Comments", "E-Sys coding launcher"),
                            ("UninstallString", f'"{exe}" --uninstall'),
                            ("QuietUninstallString", f'"{exe}" --uninstall')):
            winreg.SetValueEx(k, name, 0, winreg.REG_SZ, value)
        for name, value in (("NoModify", 1), ("NoRepair", 1), ("EstimatedSize", int(size_bytes / 1024))):
            winreg.SetValueEx(k, name, 0, winreg.REG_DWORD, value)


def installed():
    """(folder, version) of the install registered in Settings > Apps, if its files are still there."""
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, REG_KEY) as k:
            folder = winreg.QueryValueEx(k, "InstallLocation")[0]
            try:
                ver = winreg.QueryValueEx(k, "DisplayVersion")[0]
            except OSError:
                ver = ""
    except OSError:
        folder, ver = default_dir(), ""
    return (folder, ver) if folder and is_install(folder) else (None, "")


def version_key(v):
    out = []
    for part in str(v or "").lstrip("vV").split("."):
        digits = "".join(ch for ch in part if ch.isdigit())
        out.append(int(digits) if digits else 0)
    return tuple(out + [0] * (4 - len(out)))[:4]


def install(folder, desktop, startmenu, progress):
    os.makedirs(folder, exist_ok=True)
    if is_install(folder):
        clear_old(folder)
    size = extract(folder, progress)
    if APPROVED:
        pclicense.write_license(os.path.join(folder, "_internal"), *APPROVED)
    shortcuts(folder, desktop, startmenu)
    register(folder, size)


class Setup(tk.Tk):
    """One page: a banner (check pattern, stripes, logo, name, version) and below it, by state:
    install (folder, shortcuts, Install), installed (versions, Reinstall/Update, Remove), working (bar), done."""

    W, BANNER = 540, 214

    def __init__(self):
        super().__init__()
        self.title(t("title"))
        self.configure(bg=C["border"])
        self.k = max(1.0, self.winfo_fpixels("1i") / 96.0)      # Windows display scaling (the process is DPI aware)
        try:
            self.iconbitmap(default=os.path.join(HERE, "openlauncher.ico"))
        except tk.TclError:
            pass
        family = "Malgun Gothic" if LANG == "ko" else ("Yu Gothic UI" if LANG == "ja" else "Segoe UI")
        self.f = {"title": (family, 17, "bold"), "h": (family, 11, "bold"), "b": (family, 10), "s": (family, 9),
                  "btn": (family, 11, "bold")}
        self.dir = tk.StringVar(value=default_dir())
        self.desk = tk.BooleanVar(value=True)
        self.start = tk.BooleanVar(value=True)
        self.busy = False
        self.found, self.found_ver = installed()
        if self.found:
            self.dir.set(self.found)

        self.frame = tk.Frame(self, bg=C["bg"])
        self.frame.pack(fill="both", expand=True, padx=1, pady=1)
        self._titlebar()
        self._banner()
        self.body = tk.Frame(self.frame, bg=C["bg"])
        self.body.pack(fill="both", expand=True, padx=self.px(30), pady=(self.px(14), self.px(22)))
        self.protocol("WM_DELETE_WINDOW", self.cancel)
        self.bind("<Escape>", lambda e: self.cancel())
        if self.found:
            self.show_installed()
        else:
            self.show_install()
        self._borderless()

    # ------------------------------------------------------------------ frame
    def px(self, n):
        return int(round(n * self.k))

    def _borderless(self):
        """No Windows frame (our own dark title bar), but still a taskbar button and Alt+Tab entry."""
        self.update_idletasks()
        w, h = self.px(self.W) + 2, self.frame.winfo_reqheight() + 2
        x = (self.winfo_screenwidth() - w) // 2
        y = max(0, (self.winfo_screenheight() - h) // 2 - self.px(30))
        self.geometry(f"{w}x{h}+{x}+{y}")
        self.overrideredirect(True)
        try:
            import ctypes
            hwnd = ctypes.windll.user32.GetParent(self.winfo_id())
            style = ctypes.windll.user32.GetWindowLongW(hwnd, -20)
            style = (style & ~0x00000080) | 0x00040000              # not a tool window, an app window
            ctypes.windll.user32.SetWindowLongW(hwnd, -20, style)
            self.withdraw()
            self.after(10, self.deiconify)
        except Exception:  # noqa: BLE001
            pass

    def _fit(self):
        self.update_idletasks()
        w, h = self.px(self.W) + 2, self.frame.winfo_reqheight() + 2
        self.geometry(f"{w}x{h}+{self.winfo_x()}+{self.winfo_y()}")

    def _titlebar(self):
        bar = tk.Frame(self.frame, bg=C["side"], height=self.px(34))
        bar.pack(fill="x")
        bar.pack_propagate(False)
        try:
            self.small = tk.PhotoImage(file=os.path.join(HERE, "logo.png")).subsample(max(1, int(256 / self.px(18))))
            tk.Label(bar, image=self.small, bg=C["side"]).pack(side="left", padx=(self.px(10), self.px(6)))
        except tk.TclError:
            pass
        title = tk.Label(bar, text=t("title"), bg=C["side"], fg=C["muted"], font=self.f["s"])
        title.pack(side="left")
        close = tk.Label(bar, text="✕", bg=C["side"], fg=C["muted"], font=self.f["b"], width=4, cursor="hand2")
        close.pack(side="right", fill="y")
        close.bind("<Button-1>", lambda e: self.cancel())
        close.bind("<Enter>", lambda e: close.configure(bg="#c42b1c", fg="#ffffff"))
        close.bind("<Leave>", lambda e: close.configure(bg=C["side"], fg=C["muted"]))
        for w in (bar, title):
            w.bind("<ButtonPress-1>", self._drag_start)
            w.bind("<B1-Motion>", self._drag)

    def _drag_start(self, e):
        self._dx, self._dy = e.x_root - self.winfo_x(), e.y_root - self.winfo_y()

    def _drag(self, e):
        self.geometry(f"+{e.x_root - self._dx}+{e.y_root - self._dy}")

    def _banner(self):
        """Same look as the launcher's start screen: check pattern, blue and gray stripes, logo, name."""
        w, h = self.px(self.W), self.px(self.BANNER)
        cv = tk.Canvas(self.frame, width=w, height=h, bg=C["bg"], highlightthickness=0, bd=0)
        cv.pack()
        step = self.px(8)
        for yy in range(0, h, step):
            for xx in range(0, w, step):
                if (xx // step + yy // step) % 2:
                    cv.create_rectangle(xx, yy, xx + step, yy + step, fill=C["check"], outline="")
        cx, top, bottom, px = w // 2, int(h * 0.08), int(h * 0.57), self.px
        for dx, fill in ((0, C["accent"]), (32, C["gray"])):       # two slanted stripes right of the logo
            cv.create_polygon(cx + px(40 + dx), bottom, cx + px(78 + dx), top, cx + px(98 + dx), top,
                              cx + px(60 + dx), bottom, fill=fill, outline="")
        try:
            self.logo = tk.PhotoImage(file=os.path.join(HERE, "logo.png"))
            n = max(1, int(round(256 / self.px(84))))
            self.logo = self.logo.subsample(n)
            cv.create_image(w // 2, int(h * 0.36), image=self.logo)
        except tk.TclError:
            cv.create_text(w // 2, int(h * 0.36), text="E", fill=C["accent"], font=(self.f["title"][0], 40, "bold"))
        cv.create_text(w // 2, int(h * 0.70), text=APP, fill=C["text"], font=self.f["title"])
        cv.create_text(w // 2, int(h * 0.84), text=t("subtitle"), fill=C["soft"], font=self.f["s"])
        cv.create_text(w - self.px(12), h - self.px(10), text=VERSION, fill=C["faint"], font=self.f["s"], anchor="e")
        cv.create_line(0, h - 1, w, h - 1, fill=C["border"])

    # ------------------------------------------------------------------ widgets
    def clear(self):
        for w in self.body.winfo_children():
            w.destroy()

    def button(self, parent, text, cmd, primary=False, danger=False):
        bg = C["accent"] if primary else C["card2"]
        fg = "#ffffff" if primary else (C["bad"] if danger else C["text"])
        b = tk.Label(parent, text=text, bg=bg, fg=fg, font=self.f["btn"] if primary else self.f["b"],
                     padx=self.px(16), pady=self.px(9 if primary else 6), cursor="hand2")
        hover = C["accent_hi"] if primary else C["border"]
        b.bind("<Enter>", lambda e: b.configure(bg=hover))
        b.bind("<Leave>", lambda e: b.configure(bg=bg))
        b.bind("<Button-1>", lambda e: cmd())
        return b

    def label(self, text, fg=None, font=None, **pack):
        lbl = tk.Label(self.body, text=text, bg=C["bg"], fg=fg or C["muted"], font=font or self.f["b"],
                       justify="left", anchor="w", wraplength=self.px(self.W - 60))
        lbl.pack(fill="x", **pack)
        return lbl

    def check(self, parent, text, var):
        tk.Checkbutton(parent, text=text, variable=var, bg=C["bg"], fg=C["text"], selectcolor=C["card2"],
                       activebackground=C["bg"], activeforeground=C["text"], font=self.f["b"],
                       anchor="w", highlightthickness=0, bd=0).pack(side="left", padx=(0, self.px(18)))

    def checks(self):
        row = tk.Frame(self.body, bg=C["bg"])
        row.pack(fill="x", pady=(self.px(10), 0))
        self.check(row, t("desktop"), self.desk)
        self.check(row, t("startmenu"), self.start)

    # ------------------------------------------------------------------ states
    def show_install(self):
        self.clear()
        self.label(t("folder"), fg=C["text"], font=self.f["h"])
        row = tk.Frame(self.body, bg=C["bg"])
        row.pack(fill="x", pady=(self.px(6), 0))
        e = tk.Entry(row, textvariable=self.dir, bg=C["card"], fg=C["text"], insertbackground=C["text"],
                     relief="flat", font=self.f["b"], highlightthickness=1, highlightbackground=C["border"],
                     highlightcolor=C["accent"])
        e.pack(side="left", fill="x", expand=True, ipady=self.px(6))
        self.button(row, t("browse"), self.browse).pack(side="left", padx=(self.px(8), 0))
        self.note = self.label("", fg=C["soft"], font=self.f["s"], pady=(self.px(4), 0))
        self.dir.trace_add("write", lambda *_: self.update_note())
        self.update_note()
        self.checks()
        self.button(self.body, t("install"), lambda: self.begin(), primary=True).pack(fill="x", pady=(self.px(18), 0))
        self.bind("<Return>", lambda e: self.begin())
        self._fit_later()

    def show_installed(self):
        self.clear()
        self.label(t("installed"), fg=C["text"], font=self.f["h"])
        card = tk.Frame(self.body, bg=C["card"], highlightthickness=1, highlightbackground=C["border"])
        card.pack(fill="x", pady=(self.px(8), 0))
        inner = tk.Frame(card, bg=C["card"])
        inner.pack(fill="x", padx=self.px(14), pady=self.px(10))
        newer = version_key(VERSION) > version_key(self.found_ver)
        older = version_key(VERSION) < version_key(self.found_ver)
        for r, (k, v, fg) in enumerate(((t("installed_ver"), self.found_ver or "?", C["text"]),
                                        (t("this_ver"), VERSION.lstrip("v"), C["accent_hi"] if newer else C["text"]),
                                        (t("location"), self.found, C["muted"]))):
            tk.Label(inner, text=k, bg=C["card"], fg=C["muted"], font=self.f["s"], anchor="w").grid(
                row=r, column=0, sticky="nw", padx=(0, self.px(16)), pady=1)
            tk.Label(inner, text=v, bg=C["card"], fg=fg, font=self.f["b"], anchor="w", justify="left",
                     wraplength=self.px(self.W - 230)).grid(row=r, column=1, sticky="w", pady=1)
        self.label(t("older_note") if older else t("keep_note"), fg=C["bad"] if older else C["faint"],
                   font=self.f["s"], pady=(self.px(6), 0))
        self.checks()
        row = tk.Frame(self.body, bg=C["bg"])
        row.pack(fill="x", pady=(self.px(18), 0))
        self.button(row, t("remove"), self.remove, danger=True).pack(side="right", padx=(self.px(8), 0), fill="y")
        self.button(row, t("update") if newer else t("reinstall"), lambda: self.begin(), primary=True).pack(
            side="left", fill="x", expand=True)
        self.bind("<Return>", lambda e: self.begin())
        self._fit_later()

    def show_working(self, text):
        self.clear()
        self.unbind("<Return>")
        self.label(text, fg=C["text"], font=self.f["h"])
        track = tk.Frame(self.body, bg=C["card2"], height=self.px(6))
        track.pack(fill="x", pady=(self.px(16), self.px(6)))
        self.bar = tk.Frame(track, bg=C["accent"], height=self.px(6))
        self.bar.place(x=0, y=0, relheight=1, relwidth=0)
        self.pct = self.label("", font=self.f["s"])
        self._fit_later()

    def show_done(self):
        self.clear()
        self.label(t("done"), fg=C["ok"], font=self.f["h"])
        self.label(t("done_short"), font=self.f["s"], pady=(self.px(8), 0))
        self.label(self.dir.get(), fg=C["text"])
        row = tk.Frame(self.body, bg=C["bg"])
        row.pack(fill="x", pady=(self.px(18), 0))
        self.button(row, t("close"), self.destroy).pack(side="right", padx=(self.px(8), 0), fill="y")
        self.button(row, t("start"), self.launch, primary=True).pack(side="left", fill="x", expand=True)
        self.bind("<Return>", lambda e: self.launch())
        self._fit_later()

    def show_removed(self):
        self.clear()
        self.label(t("removed"), fg=C["text"], font=self.f["h"])
        self.button(self.body, t("close"), self.destroy).pack(anchor="e", pady=(self.px(18), 0))
        self.bind("<Return>", lambda e: self.destroy())
        self._fit_later()

    def _fit_later(self):
        if self.winfo_ismapped() or getattr(self, "_shown", False):
            self.after(1, self._fit)
        self._shown = True

    # ------------------------------------------------------------------ actions
    def update_note(self):
        folder = self.dir.get().strip()
        try:
            self.note.configure(text=t("update_note") if folder and is_install(folder) else "")
        except tk.TclError:
            pass

    def browse(self):
        d = filedialog.askdirectory(parent=self, initialdir=os.path.dirname(self.dir.get()) or None)
        if d:
            d = os.path.normpath(d)
            if os.path.basename(d).lower() != APP.lower() and not is_install(d) and os.listdir(d):
                d = os.path.join(d, APP)     # a parent folder was picked: install in a folder of its own inside
            self.dir.set(d)

    def launch(self):
        exe = os.path.join(self.dir.get(), EXE)
        try:
            subprocess.Popen([exe], cwd=self.dir.get(), close_fds=True)
        except OSError as e:
            messagebox.showerror(t("title"), str(e), parent=self)
            return
        self.destroy()

    def begin(self):
        if self.busy:
            return
        folder = os.path.abspath(os.path.expandvars(self.dir.get().strip()))
        if folder_problem(folder):
            messagebox.showerror(t("title"), t("not_empty"), parent=self)
            return
        while is_install(folder) and running_from(folder):
            if not messagebox.askokcancel(t("title"), t("running"), icon="warning", parent=self):
                return
        self.dir.set(folder)
        self.show_working(t("installing"))
        self.busy = True

        def work():
            try:
                install(folder, self.desk.get(), self.start.get(),
                        lambda f: self.after(0, lambda: self.set_progress(f)))
                self.after(0, self.finished)
            except Exception as e:  # noqa: BLE001
                self.after(0, lambda e=e: self.failed(e))
        threading.Thread(target=work, daemon=True).start()

    def remove(self):
        """The installed launcher's own uninstall (as in Settings > Apps): it asks whether to delete settings and
        workspace too, then removes the files after it exits."""
        if self.busy:
            return
        folder = self.found
        while running_from(folder):
            if not messagebox.askokcancel(t("title"), t("running"), icon="warning", parent=self):
                return
        self.busy = True
        self.show_working(t("removing"))
        self.bar.place_configure(relwidth=0.15)

        def work():
            try:
                r = subprocess.run([os.path.join(folder, EXE), "--uninstall"], cwd=folder, timeout=600)
                ok = r.returncode == 0
            except (OSError, subprocess.SubprocessError):
                ok = False
            gone = False
            if ok:                       # the files go once the launcher has exited
                import time
                for i in range(120):
                    if not is_install(folder):
                        gone = True
                        break
                    self.after(0, lambda i=i: self.bar.place_configure(relwidth=min(0.95, 0.2 + i / 80)))
                    time.sleep(0.5)
            self.after(0, lambda: self.removed(gone))
        threading.Thread(target=work, daemon=True).start()

    def removed(self, gone):
        self.busy = False
        if gone:
            self.found, self.found_ver = None, ""
            self.show_removed()
        else:                            # cancelled in the launcher's own dialog: nothing changed
            self.found, self.found_ver = installed()
            self.show_installed() if self.found else self.show_removed()

    def set_progress(self, frac):
        self.bar.place_configure(relwidth=max(0.0, min(1.0, frac)))
        self.pct.configure(text=f"{int(frac * 100)}%")

    def finished(self):
        self.busy = False
        self.show_done()

    def failed(self, e):
        self.busy = False
        messagebox.showerror(t("title"), t("failed") + f"\n\n{e}", parent=self)
        self.destroy()

    def cancel(self):
        if self.busy:
            return
        self.destroy()


def main():
    try:
        import ctypes
        ctypes.windll.shcore.SetProcessDpiAwareness(1)
    except Exception:
        pass
    if not approve():
        return 1
    Setup().mainloop()
    return 0


def approve():
    """A -RequireLicense build: True once this PC has a valid approval key (the installed one, or one entered now,
    which install() then saves). Other builds: always True."""
    global APPROVED
    if pclicense.required(HERE) is None:
        return True
    found, _ver = installed()
    store = os.path.join(found, "_internal") if found else os.path.join(
        os.environ.get("TEMP") or os.path.expanduser("~"), APP + "-setup-license")
    got = pclicense.check(HERE, LANG, icon=os.path.join(HERE, "openlauncher.ico"), store=store)
    if not got:
        return False
    APPROVED = got
    return True


if __name__ == "__main__":
    sys.exit(main())
