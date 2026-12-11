"""Ordinary data-only replay of complete public workflow predecessors."""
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


class NativeFinalWorkflowHistoryTests(unittest.TestCase):
    def setUp(self):
        guard = ExitStack()
        self.addCleanup(guard.close)
        blocked = AssertionError("source-only history must not launch a process or use the network")
        for owner, names in (
            (subprocess, ("Popen", "run", "call", "check_call", "check_output")),
            (os, ("fork", "forkpty", "posix_spawn", "posix_spawnp", "system")),
            (socket, ("create_connection",)),
            (socket.socket, ("connect", "connect_ex")),
        ):
            for name in names:
                if hasattr(owner, name):
                    guard.enter_context(mock.patch.object(owner, name, side_effect=blocked))
        self.history = importlib.import_module("tools.hia_native_final_workflow_history")

    def test_both_complete_workflows_reach_the_unchanged_service_reader(self):
        history = self.history
        for name in history.CURRENT:
            with self.subTest(workflow=name):
                physical = (ROOT / name).read_bytes()
                selected = history.service_workflow(name, physical)
                old = history.workflow_predecessor(name, physical)
                self.assertEqual(history.pin(selected), history.previous.IDENTITIES[name][1])
                self.assertEqual(history.pin(old), history.previous.IDENTITIES[name][0])
                self.assertEqual(old, history.previous.workflow_predecessor(name, selected))
                self.assertEqual((ROOT / name).read_bytes(), physical)

    def test_every_intermediate_public_git_blob_is_recovered_in_order(self):
        history = self.history
        recovered = {}
        for name in history.CURRENT:
            versions = history.workflow_versions(name)
            recovered[name] = len(versions)
            for identity, raw in versions:
                self.assertEqual(identity["bytes"], len(raw))
                self.assertEqual(identity["sha256"], sha256(raw).hexdigest())
                self.assertEqual(identity["git_blob"], sha1(
                    b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest())
            self.assertEqual(versions[-1][1], (ROOT / name).read_bytes())
        self.assertEqual(recovered, {
            ".github/workflows/hia-native-source-derivation.yml": 7,
            ".github/workflows/hia-release-input-custody.yml": 2,
        })

    def test_existing_current_and_generation_relations_keep_both_full_endpoints(self):
        history = self.history
        name = ".github/workflows/hia-native-source-derivation.yml"
        versions = history.workflow_versions(name)
        by_hash = {sha256(raw).hexdigest(): raw for _, raw in versions}
        for fixture in history.RETAINED_RELATIONS:
            with self.subTest(fixture=fixture):
                retained = json.loads((ROOT / fixture).read_bytes())["workflow"]
                before = by_hash[retained["before"]["sha256"]]
                after = by_hash[retained["after"]["sha256"]]
                self.assertEqual(history.splices.project(before, retained, reverse=False), after)
                self.assertEqual(history.splices.project(after, retained, reverse=True), before)

    def test_full_observation_keeps_source_and_qualification_boundaries(self):
        history = self.history
        protected = (*history.CURRENT, *history.READER_PINS, *history.RETAINED_RELATIONS,
                     history.AUTHORITY, history.FIXTURE)
        before = {name: (ROOT / name).read_bytes() for name in protected}
        result = history.observation()
        self.assertEqual(set(result["files"]), set(history.previous.IDENTITIES))
        for flag in history.FALSE_FIELDS:
            self.assertIs(result[flag], False)
        self.assertEqual(sum(len(row["public_versions"]) for row in result["files"].values()), 9)
        self.assertTrue(all(row["complete_inverse_and_forward_replay_verified"]
                            for row in result["files"].values()))
        self.assertEqual({name: (ROOT / name).read_bytes() for name in protected}, before)


if __name__ == "__main__":
    unittest.main()
