"""Positive fixture construction, physical custody and source graph checks only."""
import ast
from contextlib import ExitStack
import importlib
import json
import os
from pathlib import Path
import socket
import subprocess
import unittest
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]


class NativeFinalCurrentProfileFixtureTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        guard = ExitStack()
        cls.addClassCleanup(guard.close)
        blocked = AssertionError("ordinary fixture checks must not launch processes or use networks")
        for owner, names in (
            (subprocess, ("Popen", "run", "call", "check_call", "check_output")),
            (os, ("fork", "forkpty", "posix_spawn", "posix_spawnp", "system")),
            (socket, ("create_connection",)),
            (socket.socket, ("connect", "connect_ex")),
        ):
            for name in names:
                if hasattr(owner, name):
                    guard.enter_context(mock.patch.object(owner, name, side_effect=blocked))
        cls.owner = importlib.import_module("tests.hia_native_final_current_profile_fixture")
        cls.fixture = cls.owner.Fixture()
        cls.addClassCleanup(cls.fixture.close)

    def test_real_current_capture_keeps_all_1878_physical_native_inputs(self):
        fixture, owner = self.fixture, self.owner
        record = fixture.observation()
        paths = json.loads((ROOT / owner.retained.AUTHORITY).read_bytes())["paths"]
        self.assertEqual(tuple(paths), fixture.native_paths)
        self.assertEqual(set(record["current_native_sources"]), set(paths))
        self.assertEqual(record["current_native_source_count"], 1878)
        for name, row in record["current_native_sources"].items():
            self.assertEqual(row, owner.custody.pin((ROOT / name).read_bytes()))
        self.assertFalse(set(paths).intersection(owner.final_capture.current.RETIRED))
        self.assertEqual(owner.pin(fixture.physical.rows[owner.retained.AUTHORITY][0]),
                         owner.final_capture.current.AUTHORITY_PIN)
        self.assertEqual(set(record["historical_data"]),
                         {owner.retained.AUTHORITY, owner.metadata_history.METADATA})
        for name in ("current_physical_capture_rewritten", "retired_sources_claimed_physical",
                     "historical_qualification_transferred", "native_execution_claimed",
                     "whole_cold_qualified", "whole_native_delivery_qualified"):
            self.assertIs(record[name], False)

    def test_original_eleven_methods_and_physical_fixture_data_are_unchanged(self):
        fixture, owner = self.fixture, self.owner
        before = {module.__name__: dict(vars(module)) for module in (owner.retained, owner.custody)}
        namespace = fixture.module()
        loader = unittest.TestLoader()
        suite = unittest.TestSuite(loader.loadTestsFromTestCase(namespace[name]) for name in owner.CLASSES)
        self.assertEqual(suite.countTestCases(), 11)
        self.assertEqual(namespace["ROOT"], fixture.root)
        original = (ROOT / owner.MODULE).read_bytes()
        self.assertEqual((fixture.root / owner.MODULE).read_bytes(), original)
        self.assertEqual(owner.pin(original), owner.MODULE_PIN)
        for node in ast.parse(original).body:
            if isinstance(node, ast.ClassDef) and node.name in owner.CLASSES:
                expected = sorted(item.name for item in node.body
                    if isinstance(item, ast.FunctionDef) and item.name.startswith("test_"))
                self.assertEqual(loader.getTestCaseNames(namespace[node.name]), expected)
        raw = (fixture.root / owner.retained.AUTHORITY).read_bytes()
        self.assertEqual(owner.pin(raw), owner.retained.AUTHORITY_PIN)
        self.assertEqual(len(json.loads(raw)["paths"]), 1912)
        self.assertEqual(owner.pin((fixture.root / owner.metadata_history.METADATA).read_bytes()),
                         owner.retained.borrowed.CURRENT_METADATA)
        self.assertEqual({module.__name__: dict(vars(module)) for module in (owner.retained, owner.custody)}, before)
        fixture.verify()

    def test_ordinary_historical_graph_keeps_seven_stages_and_sixty_phases(self):
        fixture, owner = self.fixture, self.owner
        catalog = owner.retained.borrowed.checked_sources(fixture.root)
        graph = owner.retained.borrowed.graph(fixture.root)
        self.assertEqual(len(catalog), 60)
        self.assertEqual(len(graph.stages), 7)
        self.assertTrue(all(len(stage.bindings) <= 64 for stage in graph.stages))
        fixture.verify()


if __name__ == "__main__":
    unittest.main()
