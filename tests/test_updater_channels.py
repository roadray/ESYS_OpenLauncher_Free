"""Regression tests for ESYS_OpenLauncher_Free's live-branch self updater."""

import json
import os
import sys
import tempfile
import unittest
from unittest import mock

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "ocm"))
import updater as U  # noqa: E402

SETUP = (b"@echo off\\r\\nset REPO_API=https://api.github.com/repos/roadray/ESYS_OpenLauncher_Free/contents/"
         b"installer/ESYS_OpenLauncher_Free-Setup.ps1?ref=main\\r\\nrem Git blob SHA-1 verified\\r\\n")
SETUP_PS1 = b"$env:OCM_SETUP_COMMIT; $env:OCM_SETUP_TAG\\r\\n"
SHA_A = "a" * 40
SHA_B = "b" * 40


class LiveBranchUpdates(unittest.TestCase):
    def check(self, installed="0.1.0", marker=SHA_A, latest=SHA_B, preview=False):
        with tempfile.TemporaryDirectory() as td:
            marker_path = os.path.join(td, ".source_commit")
            with open(marker_path, "w", encoding="ascii") as f:
                if marker:
                    f.write(marker)
            patches = [
                mock.patch.object(U, "SOURCE_MARKER", marker_path),
                mock.patch.object(U, "launcher_installed", return_value=installed),
                mock.patch.object(U, "is_git_clone", return_value=False),
                mock.patch.object(U, "is_preview", return_value=preview),
                mock.patch.object(U, "latest_branch_commit", return_value=latest),
                mock.patch.object(U, "_get", return_value=b"v0.1.1\n"),
            ]
            for p in patches:
                p.start()
            try:
                result = U.launcher_check()
                if os.path.exists(marker_path):
                    with open(marker_path, encoding="ascii") as marker_file:
                        saved = marker_file.read().strip() or None
                else:
                    saved = None
                return result, saved
            finally:
                for p in reversed(patches):
                    p.stop()

    def test_stable_install_tracks_latest_main_commit(self):
        result, _ = self.check()
        self.assertEqual(result, ("0.1.0", "main@" + SHA_B, True))

    def test_preview_install_tracks_preview_branch(self):
        result, _ = self.check(preview=True)
        self.assertEqual(result, ("0.1.0", "v0-testing@" + SHA_B, True))

    def test_older_legacy_install_is_offered_current_branch(self):
        result, saved = self.check(marker=None, installed="0.1.0")
        self.assertEqual(result, ("0.1.0", "main@" + SHA_B, True))
        self.assertIsNone(saved)

    def test_same_version_legacy_install_is_offered_current_branch(self):
        result, saved = self.check(marker=None, installed="0.1.1")
        self.assertEqual(result, ("0.1.1", "main@" + SHA_B, True))
        self.assertIsNone(saved)

    def test_setup_is_invoked_with_exact_commit_and_branch(self):
        with mock.patch.object(U, "_get", side_effect=[SETUP, SETUP_PS1]):
            with mock.patch.object(U, "launcher_blocker", return_value=None):
                with mock.patch.object(U.subprocess, "Popen") as popen:
                    U.launcher_update(version="main@" + SHA_B, out=lambda *_: None)
        env = popen.call_args.kwargs["env"]
        self.assertEqual(env["OCM_SETUP_COMMIT"], SHA_B)
        self.assertEqual(env["OCM_SETUP_BRANCH"], "main")
        self.assertNotIn("OCM_SETUP_TAG", env)
        # setup shows its own window: no console window for the update
        self.assertEqual(env["OCM_SETUP_MIN"], "1")
        self.assertTrue(popen.call_args.kwargs["creationflags"] & U.subprocess.CREATE_NO_WINDOW)
        self.assertFalse(popen.call_args.kwargs["creationflags"] & U.subprocess.CREATE_NEW_CONSOLE)

    def test_setup_script_source_is_the_official_repo(self):
        self.assertIn("roadray/ESYS_OpenLauncher_Free", U.SETUP_URL)
        self.assertIn("raw.githubusercontent.com", U.SETUP_URL)


SHA_C = "c" * 40
SHA_T = "d" * 40
# a smart-HTTP ref advertisement as github.com sends it (pkt-lines)
REFS = ("001e# service=git-upload-pack\n0000"
        "0155" + SHA_A + " HEAD\x00multi_ack side-band-64k symref=HEAD:refs/heads/main agent=git/github\n"
        "003f" + SHA_A + " refs/heads/main\n"
        "0045" + SHA_B + " refs/heads/v0-testing\n"
        "003f" + SHA_C + " refs/tags/v0.8.6\n"
        "003f" + SHA_T + " refs/tags/v0.8.7\n"
        "0042" + SHA_B + " refs/tags/v0.8.7^{}\n"
        "0047" + SHA_C + " refs/tags/v0.9.0-rc.1\n"
        "0040" + SHA_C + " refs/tags/not-a-tag\n0000").encode("ascii")


class FakeResponse:
    def __init__(self, data):
        self.data = data

    def read(self, n=-1):
        return self.data

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False


class NoApiFallback(unittest.TestCase):
    """GitHub's REST API refuses after 60 anonymous requests an hour per address: the git refs give the same answers."""

    def refs(self):
        with mock.patch.object(U.urllib.request, "urlopen", return_value=FakeResponse(REFS)) as op:
            refs = U.git_refs()
        req = op.call_args.args[0]
        self.assertEqual(req.full_url, "https://github.com/roadray/ESYS_OpenLauncher_Free.git/info/refs?service=git-upload-pack")
        self.assertNotIn("Authorization", req.headers)
        return refs

    def test_refs_are_parsed_from_pkt_lines(self):
        refs = self.refs()
        self.assertEqual(refs["refs/heads/main"], SHA_A)
        self.assertEqual(refs["refs/heads/v0-testing"], SHA_B)
        self.assertEqual(U.ref_commit("refs/tags/v0.8.7", refs), SHA_B)    # annotated: the commit, not the tag object
        self.assertEqual(U.ref_commit("refs/tags/v0.8.6", refs), SHA_C)    # lightweight

    def test_branch_commit_falls_back_to_git_refs_when_api_is_limited(self):
        limited = U.UpdateError("https://api.github.com/...: HTTP 403")
        with mock.patch.object(U, "_get", side_effect=limited):
            with mock.patch.object(U, "git_refs", return_value=self.refs()):
                self.assertEqual(U.latest_branch_commit("main"), SHA_A)
                self.assertEqual(U.latest_branch_commit("v0-testing"), SHA_B)

    def test_api_error_is_kept_when_git_refs_fail_too(self):
        limited = U.UpdateError("https://api.github.com/...: HTTP 403")
        with mock.patch.object(U, "_get", side_effect=limited):
            with mock.patch.object(U, "git_refs", side_effect=U.UpdateError("can't reach GitHub")):
                with self.assertRaises(U.UpdateError) as cm:
                    U.latest_branch_commit("main")
        self.assertIs(cm.exception, limited)

    def test_releases_fall_back_to_tags(self):
        with mock.patch.object(U, "_get", side_effect=U.UpdateError("HTTP 403")):
            with mock.patch.object(U, "git_refs", return_value=self.refs()):
                rels = U.releases()
                self.assertEqual(rels, [("v0.9.0-rc.1", True), ("v0.8.7", False), ("v0.8.6", False)])
                self.assertEqual(U.stable_target(), "0.8.7")

    def test_api_answer_is_used_when_available(self):
        with mock.patch.object(U, "_get", return_value=json.dumps({"sha": SHA_C}).encode()):
            with mock.patch.object(U, "git_refs") as refs:
                self.assertEqual(U.latest_branch_commit("main"), SHA_C)
        refs.assert_not_called()


class SetupScriptsWithoutApi(unittest.TestCase):
    def read(self, *parts):
        with open(os.path.join(os.path.dirname(HERE), *parts), encoding="utf-8-sig") as f:
            return f.read()

    def test_setup_bat_downloads_the_ps1_without_the_api(self):
        for bat in (("installer", "ESYS_OpenLauncher_Free-Setup.bat"), ("ESYS_OpenLauncher_Free-Setup.bat",)):
            text = self.read(*bat)
            self.assertIn("REPO_API=", text)          # the launcher checks for these before running it
            self.assertIn("blob SHA", text)
            self.assertIn("https://github.com/roadray/ESYS_OpenLauncher_Free.git/info/refs?service=git-upload-pack", text)
            self.assertIn("https://raw.githubusercontent.com/roadray/ESYS_OpenLauncher_Free/' + $commit + '/installer/", text)

    def test_setup_ps1_falls_back_to_git_refs_and_codeload(self):
        text = self.read("installer", "ESYS_OpenLauncher_Free-Setup.ps1")
        self.assertIn("$ZipUrl = 'https://codeload.github.com/roadray/ESYS_OpenLauncher_Free/zip/'", text)
        self.assertIn("function Get-RefSha([string]$Ref)", text)
        self.assertIn("function Test-ApiLimit($err)", text)
        self.assertIn("$script:NoApi = $env:OCM_SETUP_NO_API -eq '1'", text)
        self.assertIn("$sourceCommit = Get-RefSha 'refs/heads/main'", text)
        self.assertIn('$sourceCommit = Get-RefSha "refs/tags/$tag"', text)
        self.assertNotIn("Save-Url \"$ApiUrl/zipball/", text.replace("Save-Url \"$ApiUrl/zipball/$Sha\"", ""))


if __name__ == "__main__":
    unittest.main()
