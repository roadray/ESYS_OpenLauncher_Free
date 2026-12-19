r"""Approval keys for EXE builds made with  installer\Build-EXE.ps1 -RequireLicense  (server: server\worker.js).

  python installer\license_tool.py shortcut             a Desktop shortcut "ESYS 승인 키 관리" that opens the key
                                                        manager window without a console window
  python installer\license_tool.py                      the same window
  python installer\license_tool.py menu                 a text menu in the console
  python installer\license_tool.py init                 make the private key and admin token (once)
  python installer\license_tool.py deploy               put the approval server on Cloudflare (npx wrangler; log in
                                                        with  npx wrangler login  first) and remember its address
  python installer\license_tool.py issue [--days N | --until YYYY-MM-DD] [--note TEXT]
                                                        a new key (no --days / --until: no time limit)
  python installer\license_tool.py period KEY (--days N | --until YYYY-MM-DD | --extend N | --no-limit)
                                                        change a key's usage period (the launcher picks it up at its
                                                        next start with internet)
  python installer\license_tool.py release KEY          unbind the key from its PC (e.g. a new PC replaces the old)
  python installer\license_tool.py revoke KEY / restore KEY / info KEY / list

Everything private stays OUTSIDE the repository, by default in  Documents\ESYS_OpenLauncher_Free_license\
(or --dir, or ESYS_OLF_LICENSE_DIR): private.key (signs the server's answers; its public key goes into the build)
and server.json (server address, admin token). Never commit or share them. Back them up: a lost private key needs
a new build and new keys.
"""
import argparse
import datetime
import json
import os
import re
import secrets
import shutil
import subprocess
import sys
import urllib.error
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "ocm"))
import pclicense  # noqa: E402


def default_dir():
    env = os.environ.get("ESYS_OLF_LICENSE_DIR")
    if env:
        return env
    docs = os.path.join(os.path.expanduser("~"), "Documents")
    if sys.platform == "win32":                          # the real Documents folder (it may be moved, e.g. OneDrive)
        try:
            import ctypes
            buf = ctypes.create_unicode_buffer(260)
            if ctypes.windll.shell32.SHGetFolderPathW(None, 5, None, 0, buf) == 0 and buf.value:
                docs = buf.value
        except Exception:  # noqa: BLE001
            pass
    return os.path.join(docs, "ESYS_OpenLauncher_Free_license")


class Store:
    def __init__(self, folder):
        self.dir = folder
        self.key_file = os.path.join(folder, "private.key")
        self.server_file = os.path.join(folder, "server.json")

    def secret(self, create=False):
        if not os.path.isfile(self.key_file):
            if not create:
                raise SystemExit(f"No private key at {self.key_file}\nRun:  python installer\\license_tool.py init")
            os.makedirs(self.dir, exist_ok=True)
            with open(self.key_file, "w", encoding="ascii") as f:
                f.write(secrets.token_bytes(32).hex() + "\n")
            print(f"Created a new private key: {self.key_file}")
        with open(self.key_file, encoding="ascii") as f:
            secret = bytes.fromhex(f.read().strip())
        if len(secret) != 32:
            raise SystemExit(f"{self.key_file} is not a private key (64 hex characters)")
        return secret

    def server(self):
        try:
            with open(self.server_file, encoding="utf-8") as f:
                data = json.load(f)
        except (OSError, ValueError):
            data = {}
        return data if isinstance(data, dict) else {}

    def save_server(self, **changes):
        data = self.server()
        data.update(changes)
        os.makedirs(self.dir, exist_ok=True)
        with open(self.server_file, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2)
        return data


def last_day(days=None, until=None, extend=None, current=0):
    """YYYYMMDD int (0 = no limit): --days N counts today as day 1; --until YYYY-MM-DD; --extend N adds N days to
    the current last day (or to today if it already passed / had no limit)."""
    if until:
        try:
            d = datetime.date.fromisoformat(until.strip())
        except ValueError:
            raise SystemExit("--until needs a date like 2027-12-31")
        return int(d.strftime("%Y%m%d"))
    if days:
        if days < 1:
            raise SystemExit("--days must be 1 or more")
        return int((datetime.date.today() + datetime.timedelta(days=days - 1)).strftime("%Y%m%d"))
    if extend:
        base = datetime.date.today() - datetime.timedelta(days=1)
        if current:
            cur = datetime.datetime.strptime(str(current), "%Y%m%d").date()
            base = max(base, cur)
        return int((base + datetime.timedelta(days=extend)).strftime("%Y%m%d"))
    return 0


def admin(store, path, body=None):
    cfg = store.server()
    url, token = cfg.get("url", "").rstrip("/"), cfg.get("admin_token", "")
    if not url or not token:
        raise SystemExit("No approval server yet: run  python installer\\license_tool.py deploy")
    req = urllib.request.Request(url + path, method="POST" if body is not None else "GET",
                                 data=json.dumps(body).encode("utf-8") if body is not None else None,
                                 headers={"authorization": "Bearer " + token, "content-type": "application/json",
                                          "user-agent": "ESYS_OpenLauncher_Free license_tool"})
    try:
        with urllib.request.urlopen(req, timeout=20) as r:
            return json.loads(r.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        try:
            err = json.loads(e.read().decode("utf-8")).get("error", e.code)
        except (ValueError, OSError):
            err = e.code
        raise SystemExit({"unknown_key": "That key doesn't exist.", "unauthorized": "The admin token is wrong.",
                          "bad_key": "That isn't a key (EOLF-XXXX-XXXX-XXXX-XXXX)."}.get(err, f"Server error: {err}"))
    except OSError as e:
        raise SystemExit(f"The approval server can't be reached: {e}")


def show(rec):
    until = rec.get("until", 0)
    state = "cancelled" if rec.get("revoked") else (
        "expired" if until and until < pclicense.today() else "active")
    print(f"  Key:          {rec.get('key')}")
    print(f"  Usable until: {pclicense.fmt_day(until) if until else 'no limit'}   ({state})")
    print(f"  PC:           {rec.get('pc') or '(not used yet)'}")
    if rec.get("note"):
        print(f"  Note:         {rec['note']}")


def to_clipboard(text):
    try:
        subprocess.run(["clip"], input=text.encode("utf-16-le"), check=True, creationflags=0x08000000)
        return True
    except (OSError, subprocess.SubprocessError):
        return False


def key_arg(key):
    k = pclicense.norm_key(key)
    if not k:
        raise SystemExit("A key looks like EOLF-XXXX-XXXX-XXXX-XXXX")
    return k


# ------------------------------------------------------------------ deploy (Cloudflare Workers)
def run(cmd, input_text=None, cwd=None):
    print("> " + " ".join(cmd))
    r = subprocess.run(cmd, input=input_text, capture_output=True, text=True, cwd=cwd, shell=sys.platform == "win32")
    out = (r.stdout or "") + (r.stderr or "")
    if r.returncode != 0:
        print(out)
        raise SystemExit(f"Failed: {' '.join(cmd)}")
    return out


def deploy(store, name):
    secret = store.secret()
    cfg = store.server()
    if not cfg.get("admin_token"):
        cfg = store.save_server(admin_token=secrets.token_urlsafe(32))
    work = os.path.join(store.dir, "server")
    os.makedirs(work, exist_ok=True)
    shutil.copy(os.path.join(ROOT, "server", "worker.js"), os.path.join(work, "worker.js"))
    with open(os.path.join(work, "package.json"), "w", encoding="utf-8") as f:
        f.write('{\n  "private": true,\n  "type": "module"\n}\n')
    kv = cfg.get("kv_id")
    if not kv:
        out = run(["npx", "--yes", "wrangler@4", "kv", "namespace", "create", "LICENSES"], cwd=work)
        m = re.search(r'id\s*=\s*"([0-9a-f]{32})"', out) or re.search(r'"id"\s*:\s*"([0-9a-f]{32})"', out)
        if not m:
            print(out)
            raise SystemExit("Couldn't read the new KV namespace id from wrangler's output.")
        kv = m.group(1)
        cfg = store.save_server(kv_id=kv)
    with open(os.path.join(work, "wrangler.toml"), "w", encoding="utf-8") as f:
        f.write(f'name = "{name}"\nmain = "worker.js"\ncompatibility_date = "2025-01-01"\n\n'
                f'[[kv_namespaces]]\nbinding = "LICENSES"\nid = "{kv}"\n')
    out = run(["npx", "--yes", "wrangler@4", "deploy"], cwd=work)
    m = re.search(r"https://[\w.-]+\.workers\.dev", out)
    run(["npx", "--yes", "wrangler@4", "secret", "put", "PRIVATE_KEY"], input_text=secret.hex() + "\n", cwd=work)
    run(["npx", "--yes", "wrangler@4", "secret", "put", "ADMIN_TOKEN"], input_text=cfg["admin_token"] + "\n", cwd=work)
    if m:
        store.save_server(url=m.group(0))
        print(f"\nApproval server: {m.group(0)}")
    else:
        print(out)
        print("Deployed, but the address wasn't in the output: set it with  license_tool.py server <https://...>")


# ------------------------------------------------------------------ menu
def menu(store):
    print("ESYS_OpenLauncher_Free 승인 키 관리")
    while True:
        print("\n 1) 새 키 발급   2) 사용기간 변경   3) PC 연결 해제   4) 키 정보   5) 키 목록   6) 사용 중지/재개   0) 끝")
        choice = input("선택: ").strip()
        try:
            if choice == "1":
                days = input("사용 일수 (Enter = 제한 없음): ").strip()
                note = input("메모 (누구에게 주는 키인지 등, Enter = 없음): ").strip()
                rec = admin(store, "/v1/admin/issue", {"until": last_day(days=int(days) if days else None),
                                                       "note": note})
                show(rec)
                if to_clipboard(rec["key"]):
                    print("  (키를 클립보드에 복사했습니다)")
            elif choice == "2":
                key = key_arg(input("키: "))
                cur = admin(store, "/v1/admin/get?key=" + key)
                show(cur)
                how = input("새 기간: 숫자 = 오늘부터 N일, +숫자 = 지금 기간에 N일 추가, 날짜 = 그날까지(YYYY-MM-DD), "
                            "0 = 제한 없음\n: ").strip()
                if how == "0":
                    day = 0
                elif how.startswith("+"):
                    day = last_day(extend=int(how[1:]), current=cur.get("until", 0))
                elif "-" in how:
                    day = last_day(until=how)
                else:
                    day = last_day(days=int(how))
                show(admin(store, "/v1/admin/set", {"key": key, "until": day}))
            elif choice == "3":
                key = key_arg(input("키: "))
                show(admin(store, "/v1/admin/set", {"key": key, "release_pc": True}))
                print("  이제 이 키를 다른 PC 1대에서 쓸 수 있습니다.")
            elif choice == "4":
                show(admin(store, "/v1/admin/get?key=" + key_arg(input("키: "))))
            elif choice == "5":
                for rec in admin(store, "/v1/admin/list")["keys"]:
                    show(rec)
                    print()
            elif choice == "6":
                key = key_arg(input("키: "))
                cur = admin(store, "/v1/admin/get?key=" + key)
                show(admin(store, "/v1/admin/set", {"key": key, "revoked": not cur.get("revoked")}))
            elif choice in ("0", ""):
                return 0
        except (SystemExit, ValueError) as e:
            print(f"  ! {e}")


# ------------------------------------------------------------------ window (License-Manager.pyw: no console)
def gui(store):
    import threading
    import tkinter as tk
    from tkinter import messagebox, simpledialog, ttk
    C = {"bg": "#0f1218", "card": "#141a24", "card2": "#1c2330", "border": "#263042", "text": "#eef2f8",
         "muted": "#a3adbc", "accent": "#2f7bff", "accent_hi": "#4d8dff", "bad": "#ff6b76", "ok": "#39c98a"}
    F = "Malgun Gothic"
    root = tk.Tk()
    root.title("ESYS_OpenLauncher_Free 승인 키 관리")
    root.configure(bg=C["bg"])
    root.geometry("980x560")
    icon = os.path.join(ROOT, "assets", "openlauncher.ico")
    if os.path.isfile(icon):
        try:
            root.iconbitmap(default=icon)
        except tk.TclError:
            pass
    st = ttk.Style(root)
    st.theme_use("clam")
    st.configure("K.Treeview", background=C["card"], fieldbackground=C["card"], foreground=C["text"],
                 bordercolor=C["border"], rowheight=30, font=(F, 10))
    st.configure("K.Treeview.Heading", background=C["card2"], foreground=C["muted"], relief="flat", font=(F, 9))
    st.map("K.Treeview", background=[("selected", C["accent"])], foreground=[("selected", "#ffffff")])
    tk.Frame(root, bg=C["accent"], height=3).pack(fill="x")
    head = tk.Frame(root, bg=C["bg"], padx=18, pady=12)
    head.pack(fill="x")
    tk.Label(head, text="승인 키 관리", bg=C["bg"], fg=C["text"], font=(F, 15, "bold")).pack(side="left")
    status = tk.StringVar(value=store.server().get("url", "승인 서버가 아직 없습니다 (license_tool.py deploy)"))
    tk.Label(head, textvariable=status, bg=C["bg"], fg=C["muted"], font=(F, 9)).pack(side="right")

    body = tk.Frame(root, bg=C["bg"], padx=18)
    body.pack(fill="both", expand=True)
    cols = ("key", "until", "state", "pc", "note")
    tree = ttk.Treeview(body, columns=cols, show="headings", style="K.Treeview", selectmode="browse")
    for c, t, w in (("key", "승인 키", 210), ("until", "사용기간", 110), ("state", "상태", 80),
                    ("pc", "PC", 200), ("note", "메모", 300)):
        tree.heading(c, text=t, anchor="w")
        tree.column(c, width=w, anchor="w", stretch=c == "note")
    tree.pack(side="left", fill="both", expand=True)
    sb = ttk.Scrollbar(body, orient="vertical", command=tree.yview)
    sb.pack(side="right", fill="y")
    tree.configure(yscrollcommand=sb.set)
    tree.tag_configure("expired", foreground=C["bad"])
    tree.tag_configure("cancelled", foreground=C["muted"])
    records = {}

    def state_of(rec):
        until = rec.get("until", 0)
        if rec.get("revoked"):
            return "cancelled", "사용 중지"
        if until and until < pclicense.today():
            return "expired", "기간 만료"
        return "active", "사용 중" if rec.get("pc") else "미사용"

    def background(job, done):
        status.set("서버와 통신하는 중...")

        def work():
            try:
                res, err = job(), None
            except SystemExit as e:
                res, err = None, str(e)
            except Exception as e:  # noqa: BLE001
                res, err = None, str(e)
            root.after(0, lambda: finish(res, err, done))
        threading.Thread(target=work, daemon=True).start()

    def finish(res, err, done):
        status.set(store.server().get("url", ""))
        if err:
            messagebox.showerror("승인 키 관리", err, parent=root)
            return
        done(res)

    def fill(res):
        sel = selected(quiet=True)
        tree.delete(*tree.get_children())
        records.clear()
        for rec in sorted(res["keys"], key=lambda r: r.get("created", ""), reverse=True):
            tag, text = state_of(rec)
            until = rec.get("until", 0)
            records[rec["key"]] = rec
            tree.insert("", "end", iid=rec["key"], tags=(tag,), values=(
                rec["key"], pclicense.fmt_day(until) if until else "제한 없음", text, rec.get("pc") or "-",
                rec.get("note", "")))
        if sel in records:
            tree.selection_set(sel)

    def refresh(_res=None):
        background(lambda: admin(store, "/v1/admin/list"), fill)

    def selected(quiet=False):
        sel = tree.selection()
        if not sel:
            if not quiet:
                messagebox.showinfo("승인 키 관리", "목록에서 키를 먼저 고르세요.", parent=root)
            return None
        return sel[0]

    def ask_period(title, current=0):
        text = simpledialog.askstring(
            title, "숫자 = 오늘부터 N일\n+숫자 = 지금 기간에 N일 추가\n날짜 = 그날까지 (YYYY-MM-DD)\n"
                   "0 또는 빈칸 = 제한 없음", parent=root)
        if text is None:
            return None
        text = text.strip()
        if text in ("", "0"):
            return 0
        if text.startswith("+"):
            return last_day(extend=int(text[1:]), current=current)
        if "-" in text:
            return last_day(until=text)
        return last_day(days=int(text))

    def issue():
        try:
            until = ask_period("새 키 발급")
        except (SystemExit, ValueError) as e:
            messagebox.showerror("승인 키 관리", str(e), parent=root)
            return
        if until is None:
            return
        note = simpledialog.askstring("새 키 발급", "메모 (누구에게 주는 키인지 등)", parent=root) or ""

        def done(rec):
            root.clipboard_clear()
            root.clipboard_append(rec["key"])
            messagebox.showinfo("새 키 발급", f"{rec['key']}\n\n사용기간: "
                                f"{pclicense.fmt_day(rec['until']) if rec['until'] else '제한 없음'}\n"
                                "(키를 클립보드에 복사했습니다)", parent=root)
            refresh()
        background(lambda: admin(store, "/v1/admin/issue", {"until": until, "note": note}), done)

    def period():
        key = selected()
        if not key:
            return
        try:
            until = ask_period(f"사용기간 변경: {key}", records[key].get("until", 0))
        except (SystemExit, ValueError) as e:
            messagebox.showerror("승인 키 관리", str(e), parent=root)
            return
        if until is not None:
            background(lambda: admin(store, "/v1/admin/set", {"key": key, "until": until}), refresh)

    def release():
        key = selected()
        if key and messagebox.askyesno("PC 연결 해제", f"{key}\n\n이 키를 지금 PC에서 떼어 냅니다. 지금 PC는 다음 실행 때 "
                                       "잠기고, 키는 다른 PC 1대에서 쓸 수 있게 됩니다. 계속할까요?", parent=root):
            background(lambda: admin(store, "/v1/admin/set", {"key": key, "release_pc": True}), refresh)

    def toggle():
        key = selected()
        if not key:
            return
        stop = not records[key].get("revoked")
        if stop and not messagebox.askyesno("사용 중지", f"{key}\n\n이 키를 쓰는 PC는 다음 실행 때(인터넷 연결 시) "
                                             "잠깁니다. 계속할까요?", parent=root):
            return
        background(lambda: admin(store, "/v1/admin/set", {"key": key, "revoked": stop}), refresh)

    def copy():
        key = selected()
        if key:
            root.clipboard_clear()
            root.clipboard_append(key)
            status.set(f"{key} 복사됨")

    bar = tk.Frame(root, bg=C["bg"], padx=18, pady=14)
    bar.pack(fill="x")

    def button(text, cmd, primary=False):
        bg, fg = (C["accent"], "#ffffff") if primary else (C["card2"], C["text"])
        b = tk.Label(bar, text=text, bg=bg, fg=fg, font=(F, 10, "bold" if primary else "normal"), padx=16, pady=7,
                     cursor="hand2", highlightthickness=1,
                     highlightbackground=C["accent"] if primary else C["border"])
        b.bind("<Button-1>", lambda _e: cmd())
        b.bind("<Enter>", lambda _e: b.configure(bg=C["accent_hi"] if primary else C["border"]))
        b.bind("<Leave>", lambda _e: b.configure(bg=bg))
        b.pack(side="left", padx=(0, 8))
    button("새 키 발급", issue, primary=True)
    button("사용기간 변경", period)
    button("PC 연결 해제", release)
    button("사용 중지 / 재개", toggle)
    button("키 복사", copy)
    button("새로고침", refresh)
    tree.bind("<Double-1>", lambda _e: period())
    if store.server().get("url"):
        refresh()
    root.mainloop()
    return 0


def shortcut(store):
    """Desktop shortcut to the key manager, which pythonw.exe (no console window) runs from a copy kept in the
    issuer folder (store.dir\\tool), so it keeps working wherever this checkout goes."""
    tool = os.path.join(store.dir, "tool")
    for rel in (("installer", "license_tool.py"), ("ocm", "pclicense.py"), ("assets", "openlauncher.ico"),
                ("server", "worker.js")):
        os.makedirs(os.path.join(tool, rel[0]), exist_ok=True)
        shutil.copy(os.path.join(ROOT, *rel), os.path.join(tool, *rel))
    exe = os.path.join(os.path.dirname(sys.executable), "pythonw.exe")
    if not os.path.isfile(exe):
        exe = sys.executable
    script = os.path.join(tool, "installer", "license_tool.py")
    icon = os.path.join(tool, "assets", "openlauncher.ico")
    ps = ("$s=(New-Object -ComObject WScript.Shell).CreateShortcut([IO.Path]::Combine("
          "[Environment]::GetFolderPath('Desktop'),'ESYS 승인 키 관리.lnk'));"
          f"$s.TargetPath='{exe}';$s.Arguments='\"{script}\"';"
          f"$s.WorkingDirectory='{tool}';$s.IconLocation='{icon},0';$s.Save()")
    subprocess.run(["powershell", "-NoProfile", "-Command", ps], check=True, creationflags=0x08000000)
    print(f"Desktop shortcut: ESYS 승인 키 관리 -> {script}")

def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("command", nargs="?", choices=("menu", "shortcut", "init", "deploy", "server", "public", "build-info", "issue",
                                                   "period", "release", "revoke", "restore", "info", "list"))
    ap.add_argument("arg", nargs="?")
    ap.add_argument("--days", type=int)
    ap.add_argument("--until")
    ap.add_argument("--extend", type=int)
    ap.add_argument("--no-limit", action="store_true")
    ap.add_argument("--note", default="")
    ap.add_argument("--name", default="esys-openlauncher-approval", help="Cloudflare Worker name for deploy")
    ap.add_argument("--dir", default=default_dir())
    a = ap.parse_args(argv)
    store = Store(a.dir)
    if a.command is None:
        return gui(store)
    if a.command == "menu":
        return menu(store)
    if a.command == "shortcut":
        shortcut(store)
        return 0
    if a.command == "init":
        secret = store.secret(create=True)
        cfg = store.server()
        if not cfg.get("admin_token"):
            store.save_server(admin_token=secrets.token_urlsafe(32))
        print(f"Folder:     {store.dir}")
        print(f"Public key: {pclicense.public_key(secret).hex()}")
        return 0
    if a.command == "deploy":
        deploy(store, a.name)
        return 0
    if a.command == "server":
        if not a.arg or not a.arg.startswith("http"):
            raise SystemExit("server <https://...workers.dev>")
        store.save_server(url=a.arg.rstrip("/"))
        return 0
    if a.command == "public":
        print(pclicense.public_key(store.secret()).hex())
        return 0
    if a.command == "build-info":
        url = store.server().get("url", "")
        if not url:
            raise SystemExit("No approval server yet: run  python installer\\license_tool.py deploy")
        with open(a.arg, "w", encoding="ascii") as f:
            json.dump({"public_key": pclicense.public_key(store.secret()).hex(), "server": url}, f)
        print(f"{url} {pclicense.public_key(store.secret()).hex()}")
        return 0
    if a.command == "issue":
        rec = admin(store, "/v1/admin/issue", {"until": last_day(a.days, a.until), "note": a.note})
        show(rec)
        if to_clipboard(rec["key"]):
            print("  (the key is on the clipboard)")
        return 0
    if a.command == "list":
        for rec in admin(store, "/v1/admin/list")["keys"]:
            show(rec)
            print()
        return 0
    key = key_arg(a.arg or "")
    if a.command == "info":
        show(admin(store, "/v1/admin/get?key=" + key))
    elif a.command == "period":
        if a.no_limit:
            day = 0
        elif a.extend:
            day = last_day(extend=a.extend, current=admin(store, "/v1/admin/get?key=" + key).get("until", 0))
        elif a.days or a.until:
            day = last_day(a.days, a.until)
        else:
            raise SystemExit("period needs --days N, --until YYYY-MM-DD, --extend N or --no-limit")
        show(admin(store, "/v1/admin/set", {"key": key, "until": day}))
    elif a.command == "release":
        show(admin(store, "/v1/admin/set", {"key": key, "release_pc": True}))
    elif a.command in ("revoke", "restore"):
        show(admin(store, "/v1/admin/set", {"key": key, "revoked": a.command == "revoke"}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
