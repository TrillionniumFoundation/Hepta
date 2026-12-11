"""Ordinary complete-byte archive checks; no historical control is executed."""
from contextlib import ExitStack
from hashlib import sha1, sha256
import importlib
import json
import os
from pathlib import Path
import socket
import subprocess
import unittest
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]


class NativeRetiredFixtureSourcesTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        guard = ExitStack()
        cls.addClassCleanup(guard.close)
        blocked = AssertionError("historical data checks must not launch processes or use networks")
        for owner, names in (
            (subprocess, ("Popen", "run", "call", "check_call", "check_output")),
            (os, ("fork", "forkpty", "posix_spawn", "posix_spawnp", "system")),
            (socket, ("create_connection",)),
            (socket.socket, ("connect", "connect_ex")),
        ):
            for name in names:
                if hasattr(owner, name):
                    guard.enter_context(mock.patch.object(owner, name, side_effect=blocked))
        cls.owner = importlib.import_module("tools.hia_native_retired_fixture_sources")

    def test_complete_58_sources_match_original_document_and_git_blobs(self):
        owner = self.owner
        document = json.loads((ROOT / owner.DOCUMENT).read_bytes())
        historical = owner.load()
        rows = document["deleted_native_sources"]
        self.assertEqual(list(historical), [row["path"] for row in rows])
        self.assertEqual(len(historical), 58)
        self.assertEqual(sum(map(len, historical.values())), 6123032)
        for row in rows:
            raw = historical[row["path"]]
            self.assertEqual((len(raw), sha256(raw).hexdigest()), (row["bytes"], row["sha256"]))
            self.assertEqual(sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest(), row["git_blob"])
        self.assertEqual(tuple(row[0] for row in owner.COMMITS),
                         (document["base_commit"], document["candidate_parent"]))

    def test_archive_reads_are_separate_from_all_current_and_retired_source_paths(self):
        owner = self.owner
        calls = []
        names = (owner.SELF, owner.DOCUMENT, owner.AUTHORITY, owner.ARCHIVE)
        before = {name: (ROOT / name).read_bytes() for name in names}

        def read(name):
            calls.append(name)
            return (ROOT / name).read_bytes()

        historical = owner.load(read)
        self.assertEqual(calls, list(names))
        self.assertEqual({name: (ROOT / name).read_bytes() for name in names}, before)
        current = json.loads(before[owner.AUTHORITY])["paths"]
        self.assertEqual(len(current), 1878)
        self.assertFalse(set(current).intersection(historical))
        self.assertTrue(all(not (ROOT / name).exists() for name in historical))
        self.assertEqual(owner.pin(before[owner.AUTHORITY]), owner.AUTHORITY_PIN)

    def test_observation_preserves_closed_history_provenance_and_no_qualification(self):
        owner = self.owner
        before = dict(vars(owner))
        report = owner.observation()
        self.assertEqual(dict(vars(owner)), before)
        self.assertEqual(report["historical_source_count"], 58)
        self.assertEqual(report["historical_source_bytes"], 6123032)
        self.assertEqual(report["declared_current_source_count"], 1878)
        self.assertTrue(report["historical_paths_disjoint_from_declared_current_domain"])
        self.assertEqual(report["source_commits"], [{"commit": commit, "tree": tree} for commit, tree in owner.COMMITS])
        self.assertTrue(all(row["git_mode"] == "100644" for row in report["historical_files"]))
        for name in (*owner.FALSE_FLAGS, "current_physical_capture_claimed"):
            self.assertIs(report[name], False)


if __name__ == "__main__":
    unittest.main()
