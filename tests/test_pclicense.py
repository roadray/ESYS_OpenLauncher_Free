"""Approval keys for EXE builds made with Build-EXE.ps1 -RequireLicense: ocm/pclicense.py (setup and launcher),
installer/license_tool.py (issuer) and server/worker.js (approval server, run here by server/dev_server.mjs)."""
import base64
import datetime
import json
import os
import shutil
import socket
import subprocess
import sys
import tempfile
import time
import unittest
from unittest import mock

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "ocm"))
sys.path.insert(0, os.path.join(ROOT, "installer"))
import pclicense as L  # noqa: E402
import license_tool as T  # noqa: E402

PC1 = "ABCDE-FGHIJ-KLMNO-PQRST"
PC2 = "ZZZZZ-YYYYY-XXXXX-WWWWW"


def day(offset):
    return int((datetime.date.today() + datetime.timedelta(days=offset)).strftime("%Y%m%d"))


class Ed25519(unittest.TestCase):
    def test_rfc8032_vector_1(self):
        sk = bytes.fromhex("9d61b19deffd5a60ba844af492ec2cc44449c5697b326919703bac031cae7f60")
        pk = L.public_key(sk)
        self.assertEqual(pk.hex(), "d75a980182b10ab7d54bfed3c964073a0ee172f3daa62325af021a68f707511a")
        sig = L.sign(sk, b"")
        self.assertTrue(L.verify(pk, b"", sig))
        self.assertFalse(L.verify(pk, b"x", sig))

    def test_pc_code_from_hardware_ids(self):
        code = L.pc_code(["UUID-1", "SERIAL", "DISK"])
        self.assertRegex(code, r"^[A-Z2-7]{5}(-[A-Z2-7]{5}){3}$")
        self.assertNotEqual(code, L.pc_code(["UUID-1", "SERIAL", "OTHER DISK"]))
        self.assertEqual(L.pc_code(["", "", ""]), "")

    def test_period_arithmetic(self):
        self.assertEqual(T.last_day(), 0)
        self.assertEqual(T.last_day(days=1), day(0))
        self.assertEqual(T.last_day(until="2027-03-31"), 20270331)
        self.assertEqual(T.last_day(extend=10, current=20991231), 21000110)
        self.assertEqual(T.last_day(extend=1, current=20000101), day(0))      # already ended: from today

    def test_clock_turned_back_still_counts_the_latest_day(self):
        with tempfile.TemporaryDirectory() as d:
            with mock.patch.object(L, "today", return_value=20270601):
                self.assertEqual(L.seen_day(d), 20270601)
            with mock.patch.object(L, "today", return_value=20260101):
                self.assertEqual(L.seen_day(d), 20270601)
                self.assertEqual(L.seen_day(d, server_day=20270705), 20270705)


def free_port():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


@unittest.skipUnless(shutil.which("node"), "Node.js runs the approval server here")
class WithServer(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.mkdtemp()
        cls.store = T.Store(os.path.join(cls.tmp, "issuer"))
        cls.secret = cls.store.secret(create=True)
        cls.admin_token = "t" * 40
        cls.port = free_port()
        cls.proc = subprocess.Popen(["node", os.path.join(ROOT, "server", "dev_server.mjs"), str(cls.port),
                                     cls.secret.hex(), cls.admin_token],
                                    stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        url = f"http://127.0.0.1:{cls.port}"
        cls.store.save_server(url=url, admin_token=cls.admin_token)
        for _ in range(100):
            try:
                with socket.create_connection(("127.0.0.1", cls.port), timeout=0.2):
                    break
            except OSError:
                time.sleep(0.1)
        cls.build = os.path.join(cls.tmp, "build")
        os.makedirs(cls.build)
        T.main(["build-info", os.path.join(cls.build, L.INFO_FILE), "--dir", cls.store.dir])

    @classmethod
    def tearDownClass(cls):
        cls.proc.kill()
        cls.proc.wait()
        shutil.rmtree(cls.tmp, ignore_errors=True)

    def issue(self, until=0):
        return T.admin(self.store, "/v1/admin/issue", {"until": until, "note": "test"})["key"]

    def install(self, pc, typed=None, folder=None):
        """check() in a fresh (or given) install folder on PC pc; the window 'types' typed. Returns (result,
        messages the window showed)."""
        folder = folder or tempfile.mkdtemp(dir=self.tmp)
        if not os.path.isfile(os.path.join(folder, L.INFO_FILE)):
            shutil.copy(os.path.join(self.build, L.INFO_FILE), folder)
        shown = []

        def ask(submit, lang, key="", message="", icon=None):
            shown.append(message)
            if typed is None:
                return None
            ok, value = submit(typed)
            if not ok:
                shown.append(value)
                return None
            return value
        with mock.patch.object(L, "pc_code", return_value=pc):
            return L.check(folder, "ko", ask=ask), shown, folder

    def test_key_binds_to_the_first_pc_only(self):
        key = self.issue(day(30))
        got, _, folder = self.install(PC1, key)
        self.assertEqual(got[0], key)
        self.assertEqual(L.read_license(folder)["key"], key)
        got, shown, _ = self.install(PC2, key)                              # another PC: refused
        self.assertFalse(got)
        self.assertIn(L._t("other_pc", "ko"), shown)
        got, _, _ = self.install(PC1, key.lower().replace("-", " "))       # same PC, removed and reinstalled
        self.assertTrue(got)

    def test_next_start_needs_no_typing(self):
        key = self.issue(0)
        _, _, folder = self.install(PC1, key)
        got, shown, _ = self.install(PC1, None, folder)
        self.assertTrue(got)
        self.assertEqual(shown, [])

    def test_period_changed_on_the_server_is_picked_up(self):
        key = self.issue(day(30))
        _, _, folder = self.install(PC1, key)
        T.admin(self.store, "/v1/admin/set", {"key": key, "until": day(-1)})    # shortened: ended yesterday
        got, shown, _ = self.install(PC1, None, folder)
        self.assertFalse(got)
        self.assertEqual(shown[0], L._t("expired", "ko", day=L.fmt_day(day(-1))))
        T.admin(self.store, "/v1/admin/set", {"key": key, "until": day(60)})    # extended again
        got, shown, _ = self.install(PC1, None, folder)
        self.assertTrue(got)
        token = L.read_license(folder)["token"]
        self.assertEqual(L.token_data(L.required(folder)["public_key"], token, key, PC1)["until"], day(60))

    def test_offline_the_saved_period_counts(self):
        key = self.issue(day(5))
        _, _, folder = self.install(PC1, key)
        with mock.patch.object(L, "ask_server", return_value=("offline", None)):
            got, shown, _ = self.install(PC1, None, folder)
            self.assertTrue(got)
            with mock.patch.object(L, "today", return_value=day(6)):
                got, shown, _ = self.install(PC1, None, folder)
                self.assertFalse(got)

    def test_expired_key_cant_be_installed(self):
        key = self.issue(day(-1))
        got, shown, _ = self.install(PC1, key)
        self.assertFalse(got)
        self.assertIn(L._t("expired", "ko", day=L.fmt_day(day(-1))), shown)

    def test_release_lets_another_pc_use_it_and_locks_the_old_one(self):
        key = self.issue(0)
        _, _, folder1 = self.install(PC1, key)
        T.admin(self.store, "/v1/admin/set", {"key": key, "release_pc": True})
        got, _, _ = self.install(PC2, key)
        self.assertTrue(got)
        got, shown, _ = self.install(PC1, None, folder1)                    # the old PC: locked at next start
        self.assertFalse(got)
        self.assertEqual(shown[0], L._t("other_pc", "ko"))

    def test_revoked_and_unknown_keys(self):
        key = self.issue(0)
        _, _, folder = self.install(PC1, key)
        T.admin(self.store, "/v1/admin/set", {"key": key, "revoked": True})
        got, shown, _ = self.install(PC1, None, folder)
        self.assertFalse(got)
        self.assertEqual(shown[0], L._t("revoked", "ko"))
        got, shown, _ = self.install(PC1, "EOLF-AAAA-BBBB-CCCC-DDDD")
        self.assertIn(L._t("unknown_key", "ko"), shown)

    def test_edited_token_is_not_trusted(self):
        key = self.issue(day(3))
        _, _, folder = self.install(PC1, key)
        lic = L.read_license(folder)
        body, sig = lic["token"].split(".")
        data = json.loads(base64.b64decode(body))
        data["until"] = 0
        forged = base64.b64encode(json.dumps(data).encode()).decode() + "." + sig
        L.write_license(folder, key, forged)
        public = L.required(folder)["public_key"]
        self.assertIsNone(L.token_data(public, forged, key, PC1))
        self.assertIsNone(L.token_data(public, lic["token"], key, PC2))     # copied to another PC

    def test_admin_needs_the_token(self):
        bad = T.Store(os.path.join(self.tmp, "other"))
        bad.save_server(url=self.store.server()["url"], admin_token="x" * 40)
        with self.assertRaises(SystemExit):
            T.admin(bad, "/v1/admin/list")

    def test_builds_without_the_switch_never_ask(self):
        with tempfile.TemporaryDirectory() as d:
            self.assertIsNone(L.check(d))


class Wiring(unittest.TestCase):
    def read(self, rel):
        with open(os.path.join(ROOT, rel), encoding="utf-8-sig") as f:
            return f.read()

    def test_setup_keeps_and_writes_the_license(self):
        src = self.read("installer/setup_gui.py")
        self.assertIn('"_internal/license.json"', src)
        self.assertIn("pclicense.write_license", src)
        self.assertIn("if not approve():", src)

    def test_launcher_checks_before_the_window(self):
        src = self.read("launcher_start.py")
        self.assertLess(src.index("if not approved():"), src.index("return load_launcher().run()"))

    def test_build_switch(self):
        src = self.read("installer/Build-EXE.ps1")
        self.assertIn("[switch]$RequireLicense", src)
        self.assertIn("build-info", src)


if __name__ == "__main__":
    unittest.main()
