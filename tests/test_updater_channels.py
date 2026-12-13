"""Regression tests for ESYS_OpenLauncher_Free's v0 release channel."""

import json
import os
import sys
import unittest
from unittest import mock

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "ocm"))
import updater as U  # noqa: E402

SETUP = b"@echo off\r\nrem OCM_SETUP_TAG\r\n#PS-START\r\n$Repo = '" + U.UPDATE_REPO.encode() + b"'\r\n"


def gh(*rels):
    return json.dumps([{"tag_name": t, "prerelease": p, "draft": bool(d[0]) if d else False}
                       for t, p, *d in rels]).encode()


STABLES = gh(("v0.1.1", False), ("v0.1.0", False), ("v0.1.2", False, True),
            ("v2.3.12", False), ("not-a-tag", False))
PREVIEWS = gh(("v0.2.0-rc.2", True), ("v0.2.0-rc.1", True), ("v0.1.1", False))


class Channels(unittest.TestCase):
    def check(self, installed, answer, preview=False):
        patches = [
            mock.patch.object(U, "_get", return_value=answer),
            mock.patch.object(U, "launcher_installed", return_value=installed),
            mock.patch.object(U, "is_git_clone", return_value=False),
            mock.patch.object(U, "is_preview", return_value=preview),
        ]
        for p in patches:
            p.start()
        try:
            return U.launcher_check()
        finally:
            for p in reversed(patches):
                p.stop()

    def test_stable_install_tracks_only_v0_stable_releases(self):
        self.assertEqual(self.check("0.1.0", STABLES), ("0.1.0", "0.1.1", True))

    def test_preview_install_tracks_newer_v0_preview(self):
        self.assertEqual(self.check("0.2.0-rc.1", PREVIEWS, preview=True),
                         ("0.2.0-rc.1", "0.2.0-rc.2", True))

    def test_stable_install_does_not_track_previews(self):
        self.assertEqual(self.check("0.1.1", PREVIEWS), ("0.1.1", "0.1.1", False))

    def test_stable_target_is_latest_v0_stable(self):
        with mock.patch.object(U, "_get", return_value=STABLES):
            self.assertEqual(U.stable_target(), "0.1.1")

    def test_drafts_and_invalid_tags_are_ignored(self):
        with mock.patch.object(U, "_get", return_value=STABLES):
            rels = U.releases()
        self.assertNotIn(("v0.1.2", False), rels)
        self.assertNotIn(("not-a-tag", False), rels)

    def test_setup_always_gets_exact_requested_tag(self):
        with mock.patch.object(U, "_get", side_effect=lambda url, *a, **k: SETUP if url == U.SETUP_URL else STABLES):
            with mock.patch.object(U, "launcher_blocker", return_value=None):
                with mock.patch.object(U.subprocess, "Popen") as popen:
                    U.launcher_update(version="0.1.0", out=lambda *_: None)
        self.assertEqual(popen.call_args.kwargs["env"]["OCM_SETUP_TAG"], "v0.1.0")

    def test_default_update_uses_newest_v0_release(self):
        with mock.patch.object(U, "_get", side_effect=lambda url, *a, **k: SETUP if url == U.SETUP_URL else STABLES):
            with mock.patch.object(U, "launcher_blocker", return_value=None):
                with mock.patch.object(U.subprocess, "Popen") as popen:
                    U.launcher_update(out=lambda *_: None)
        self.assertEqual(popen.call_args.kwargs["env"]["OCM_SETUP_TAG"], "v0.1.1")


if __name__ == "__main__":
    unittest.main()
