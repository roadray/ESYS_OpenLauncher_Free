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


if __name__ == "__main__":
    unittest.main()
