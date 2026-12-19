r"""Offline setup program for the Windows EXE build (built by installer\Build-EXE.ps1 into
dist\exe\ESYS_OpenLauncher_Free-Setup-<version>.exe, a single file).

It carries the EXE folder as payload.zip and installs it for the current user, without admin rights or internet:
  - into %LOCALAPPDATA%\Programs\ESYS_OpenLauncher_Free (or a folder the user picks)
  - Desktop / Start menu shortcuts (optional)
  - an entry in Settings > Apps, whose Uninstall runs "ESYS_OpenLauncher_Free.exe --uninstall"
Installing again into the same folder replaces the program files and keeps config.json, my_names.tsv and the
workspace (KEEP). The window speaks the Windows display language (one of the launcher's eight, else English).

Standalone on purpose: only the standard library, nothing from ocm\ (the setup EXE has no launcher files of its own).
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

APP = "ESYS_OpenLauncher_Free"
EXE = APP + ".exe"
REG_KEY = r"Software\Microsoft\Windows\CurrentVersion\Uninstall\ESYS_OpenLauncher_Free_EXE"
KEEP = ("_internal/config.json", "_internal/workspace", "_internal/names/my_names.tsv")
NO_WINDOW = 0x08000000
HERE = getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))
C = {"bg": "#121212", "side": "#0b0b0b", "card": "#1a1a1a", "card2": "#242424", "border": "#2b2b2b",
     "text": "#f2f2f2", "muted": "#a6a6a6", "accent": "#ff7a1a", "accent_hi": "#ff9a4d", "bad": "#ff5f5f"}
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


def register(folder, size_bytes):
    exe = os.path.join(folder, EXE)
    with winreg.CreateKey(winreg.HKEY_CURRENT_USER, REG_KEY) as k:
        for name, value in (("DisplayName", APP), ("DisplayVersion", VERSION.lstrip("v")), ("Publisher", "Edward"),
                            ("DisplayIcon", exe + ",0"), ("InstallLocation", folder),
                            ("UninstallString", f'"{exe}" --uninstall')):
            winreg.SetValueEx(k, name, 0, winreg.REG_SZ, value)
        for name, value in (("NoModify", 1), ("NoRepair", 1), ("EstimatedSize", int(size_bytes / 1024))):
            winreg.SetValueEx(k, name, 0, winreg.REG_DWORD, value)


def install(folder, desktop, startmenu, progress):
    os.makedirs(folder, exist_ok=True)
    if is_install(folder):
        clear_old(folder)
    size = extract(folder, progress)
    shortcuts(folder, desktop, startmenu)
    register(folder, size)


class Setup(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title(t("title"))
        self.configure(bg=C["bg"])
        self.k = max(1.0, self.winfo_fpixels("1i") / 96.0)      # Windows display scaling (the process is DPI aware)
        self.geometry(f"{self.px(640)}x{self.px(440)}")
        self.resizable(False, False)
        try:
            self.iconbitmap(default=os.path.join(HERE, "openlauncher.ico"))
        except tk.TclError:
            pass
        family = "Malgun Gothic" if LANG == "ko" else ("Yu Gothic UI" if LANG == "ja" else "Segoe UI")
        self.f = {"h": (family, 15, "bold"), "b": (family, 10), "s": (family, 9)}
        self.dir = tk.StringVar(value=default_dir())
        self.desk = tk.BooleanVar(value=True)
        self.start = tk.BooleanVar(value=True)
        self.run_now = tk.BooleanVar(value=True)
        self.busy = False

        side = tk.Frame(self, bg=C["side"], width=self.px(150))
        side.pack(side="left", fill="y")
        side.pack_propagate(False)
        try:
            self.logo = tk.PhotoImage(file=os.path.join(HERE, "logo.png"))
            tk.Label(side, image=self.logo, bg=C["side"]).pack(pady=(28, 10))
        except tk.TclError:
            pass
        tk.Label(side, text=APP.replace("_", "\n", 1), bg=C["side"], fg=C["text"], font=self.f["s"],
                 justify="center").pack()
        tk.Label(side, text=VERSION, bg=C["side"], fg=C["accent"], font=self.f["s"]).pack(pady=(4, 0))

        self.body = tk.Frame(self, bg=C["bg"])
        self.body.pack(side="top", fill="both", expand=True, padx=self.px(26), pady=(self.px(24), 0))
        bar = tk.Frame(self, bg=C["bg"])
        bar.pack(side="bottom", fill="x", padx=20, pady=16)
        self.b_cancel = self.button(bar, t("cancel"), self.cancel)
        self.b_cancel.pack(side="right")
        self.b_next = self.button(bar, t("next"), self.next, primary=True)
        self.b_next.pack(side="right", padx=(0, 8))
        self.b_back = self.button(bar, t("back"), self.back)
        self.b_back.pack(side="right", padx=(0, 8))
        self.protocol("WM_DELETE_WINDOW", self.cancel)
        self.bind("<Return>", lambda e: self.b_next["state"] == "normal" and self.next())
        self.bind("<Escape>", lambda e: self.cancel())
        self.page = 0
        self.show()

    def px(self, n):
        return int(round(n * self.k))

    def button(self, parent, text, cmd, primary=False):
        bg = C["accent"] if primary else C["card2"]
        b = tk.Button(parent, text=text, command=cmd, bg=bg, fg="#ffffff" if primary else C["text"],
                      activebackground=C["accent_hi"] if primary else C["border"], activeforeground="#ffffff",
                      relief="flat", bd=0, padx=16, pady=6, font=self.f["b"], cursor="hand2",
                      disabledforeground=C["muted"])
        return b

    def clear(self):
        for w in self.body.winfo_children():
            w.destroy()

    def heading(self, text):
        tk.Label(self.body, text=text, bg=C["bg"], fg=C["text"], font=self.f["h"], anchor="w").pack(fill="x")

    def text(self, text, fg=None):
        tk.Label(self.body, text=text, bg=C["bg"], fg=fg or C["muted"], font=self.f["b"], justify="left",
                 anchor="w", wraplength=self.px(430)).pack(fill="x", pady=(12, 0))

    def check(self, text, var):
        tk.Checkbutton(self.body, text=text, variable=var, bg=C["bg"], fg=C["text"], selectcolor=C["card2"],
                       activebackground=C["bg"], activeforeground=C["text"], font=self.f["b"],
                       anchor="w").pack(fill="x", pady=(6, 0))

    def show(self):
        self.clear()
        self.b_back.configure(state="normal" if self.page == 1 else "disabled")
        if self.page == 0:
            self.heading(t("welcome"))
            self.text(t("intro"))
            self.b_next.configure(text=t("next"), state="normal")
        elif self.page == 1:
            self.heading(t("folder"))
            row = tk.Frame(self.body, bg=C["bg"])
            row.pack(fill="x", pady=(14, 4))
            e = tk.Entry(row, textvariable=self.dir, bg=C["card"], fg=C["text"], insertbackground=C["text"],
                         relief="flat", font=self.f["b"], highlightthickness=1, highlightbackground=C["border"],
                         highlightcolor=C["accent"])
            e.pack(side="left", fill="x", expand=True, ipady=5)
            self.button(row, t("browse"), self.browse).pack(side="left", padx=(8, 0))
            self.note = tk.Label(self.body, text="", bg=C["bg"], fg=C["accent_hi"], font=self.f["s"], justify="left",
                                 anchor="w", wraplength=self.px(430))
            self.note.pack(fill="x", pady=(2, 8))
            self.check(t("desktop"), self.desk)
            self.check(t("startmenu"), self.start)
            self.dir.trace_add("write", lambda *_: self.update_note())
            self.update_note()
            self.b_next.configure(text=t("install"), state="normal")
        elif self.page == 2:
            self.heading(t("installing"))
            self.bar_bg = tk.Frame(self.body, bg=C["card2"], height=10)
            self.bar_bg.pack(fill="x", pady=(30, 8))
            self.bar_fg = tk.Frame(self.bar_bg, bg=C["accent"], height=10)
            self.bar_fg.place(x=0, y=0, relheight=1, relwidth=0)
            self.pct = tk.Label(self.body, text="0%", bg=C["bg"], fg=C["muted"], font=self.f["s"], anchor="w")
            self.pct.pack(fill="x")
            self.b_next.configure(state="disabled")
            self.b_cancel.configure(state="disabled")
        else:
            self.heading(t("done"))
            self.text(t("done_text", dir=self.dir.get()), fg=C["text"])
            self.check(t("launch"), self.run_now)
            self.b_next.configure(text=t("finish"), state="normal")
            self.b_cancel.pack_forget()
            self.b_back.pack_forget()

    def update_note(self):
        folder = self.dir.get().strip()
        self.note.configure(text=t("update_note") if folder and is_install(folder) else "")

    def browse(self):
        d = filedialog.askdirectory(parent=self, initialdir=os.path.dirname(self.dir.get()) or None)
        if d:
            d = os.path.normpath(d)
            if os.path.basename(d).lower() != APP.lower() and not is_install(d) and os.listdir(d):
                d = os.path.join(d, APP)     # a parent folder was picked: install in a folder of its own inside
            self.dir.set(d)

    def back(self):
        if self.page == 1:
            self.page = 0
            self.show()

    def next(self):
        if self.page == 0:
            self.page = 1
            self.show()
        elif self.page == 1:
            self.begin()
        elif self.page == 3:
            if self.run_now.get():
                exe = os.path.join(self.dir.get(), EXE)
                subprocess.Popen([exe], cwd=self.dir.get(), close_fds=True)
            self.destroy()

    def begin(self):
        folder = os.path.abspath(os.path.expandvars(self.dir.get().strip()))
        if folder_problem(folder):
            messagebox.showerror(t("title"), t("not_empty"), parent=self)
            return
        while is_install(folder) and running_from(folder):
            if not messagebox.askokcancel(t("title"), t("running"), icon="warning", parent=self):
                return
        self.dir.set(folder)
        self.page = 2
        self.show()
        self.busy = True

        def work():
            try:
                install(folder, self.desk.get(), self.start.get(),
                        lambda f: self.after(0, lambda: self.set_progress(f)))
                self.after(0, self.finished)
            except Exception as e:  # noqa: BLE001
                self.after(0, lambda e=e: self.failed(e))
        threading.Thread(target=work, daemon=True).start()

    def set_progress(self, frac):
        self.bar_fg.place_configure(relwidth=max(0.0, min(1.0, frac)))
        self.pct.configure(text=f"{int(frac * 100)}%")

    def finished(self):
        self.busy = False
        self.page = 3
        self.b_cancel.configure(state="normal")
        self.show()

    def failed(self, e):
        self.busy = False
        messagebox.showerror(t("title"), t("failed") + f"\n\n{e}", parent=self)
        self.destroy()

    def cancel(self):
        if self.busy:
            return
        if self.page == 3 or messagebox.askyesno(t("title"), t("cancel_q"), parent=self):
            self.destroy()


def main():
    try:
        import ctypes
        ctypes.windll.shcore.SetProcessDpiAwareness(1)
    except Exception:
        pass
    Setup().mainloop()
    return 0


if __name__ == "__main__":
    sys.exit(main())
