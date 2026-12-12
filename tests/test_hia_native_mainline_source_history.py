"""Positive whole-source continuity for the native mainline repair inputs.

These are source controls. They do not run native code, replace old assertions,
or claim the complete retained/default release gates have run on this patch.
"""
import ast
from hashlib import sha256
import json
from pathlib import Path
import unittest
from copy import deepcopy
from unittest.mock import patch

from tests import hia_borrowed_u64_retained_inputs as borrowed
from tests import hia_current_caller_input_profile as custody
from tests import hia_mcp_pagination_source_history as pagination
from tools import hia_native_mainline_audit_source_history as history
from tools import hia_public_typed_native_package_successor as typed

ROOT = Path(__file__).resolve().parents[1]


class MainlineSourceHistoryTests(unittest.TestCase):
    def test_three_complete_files_recover_and_replay_without_changing_physical_capture(self):
        capture = custody.Capture(ROOT)
        selected, previous = history.historical_buffers(capture)
        self.assertEqual(set(previous), set(history.PATHS))
        self.assertEqual(len(previous), 3)
        for name in history.PATHS:
            with self.subTest(source=name):
                current = capture.read(name)
                self.assertEqual(history.pin(current), history.RELATIONS[name]["after"])
                self.assertEqual(history.pin(previous[name]), history.RELATIONS[name]["before"])
                self.assertEqual(history.forward(name, previous[name]), current)
                self.assertEqual(selected.historical_read(name), previous[name])
                self.assertEqual(capture.rows[name][0], current)
                self.assertEqual(selected.physical.rows[name][0], current)
                self.assertEqual((ROOT / name).read_bytes(), current)
        selected.verify()
        capture.verify()

    def test_original_public_typed_reader_accepts_the_complete_selfhost_preimage(self):
        selected = history.MainlineHistory(ROOT)
        raw = selected.physical.read(typed.PROFILE)
        self.assertEqual(history.pin(raw), typed.PROFILE_PIN)
        profile = json.loads(raw)
        name = "hepta/hia_program_selfhost.py"
        row = profile["source_relations"][name]
        previous = selected.historical_read(name)
        self.assertEqual(history.pin(previous), row["after"])
        # This is the existing complete relation reader, including its old
        # before/after checks and forward replay, not a replacement check.
        original = typed.roundtrip(previous, row)
        self.assertEqual(history.pin(original), row["before"])
        self.assertEqual(len(original), 30220)
        self.assertEqual(selected.physical.read(name), (ROOT / name).read_bytes())
        selected.verify()

    def test_original_borrowed_input_identities_receive_their_whole_preimages(self):
        selected = history.MainlineHistory(ROOT)
        for name in ("hepta/hia_optimization.py", "tools/hia_agent_native_transport.py"):
            with self.subTest(source=name):
                expected = borrowed.HISTORICAL_INPUTS[name]
                self.assertNotIn(name, borrowed.CURRENT_RELATIONS)
                previous = selected.historical_read(name)
                self.assertEqual(borrowed._pin(previous),
                                 {key: expected[key] for key in ("bytes", "sha256")})
                self.assertEqual(expected["mode"], 0o644)
                self.assertEqual(selected.physical.rows[name][1][2] & 0o777, expected["mode"])
        self.assertEqual(len(borrowed.HISTORICAL_INPUTS), 544)
        selected.verify()

    def test_transport_preimage_agrees_with_the_independent_deadline_boundary(self):
        name = "tools/hia_agent_native_transport.py"
        current = (ROOT / name).read_bytes()
        previous = history.predecessor(name, current)
        self.assertEqual(previous, pagination.predecessor(current))
        self.assertEqual(pagination.forward(previous), current)

    def test_old_readers_fixtures_and_original_selfhost_test_source_remain_complete(self):
        expected = {
            "tools/hia_public_typed_native_package_successor.py":
                (32353, "3d78d7ca083c6baf44da163230bf4d87d175f7680ecc404d673aa7eb8b0df9d0"),
            "tests/hia_borrowed_u64_retained_inputs.py":
                (282079, "081e56b3af3af04db7b79bc94e6f0a285f5da26b1fed65e95c6b3db2cfa7d188"),
            "tests/fixtures/hia_public_typed_native_package_source_successor_v1.json":
                (9796027, "afa068ebcd25264061b34a49af5c1535f87df7ee6e20b0892eafcaea61365de4"),
            "tests/fixtures/hia_mcp_transport_deadline_history_v1.json":
                (17507, "39b963d4b720f9c9d7a8d167f31946fe775db66d48d0ea92d20f4784cfabd2ca"),
            "tests/test_hia_program_selfhost.py":
                (52005, "779b1829875aeba75a24d27e6d17414a56b5b0ecc5bc72f94c70d53a4192ed6c"),
        }
        for name, wanted in expected.items():
            with self.subTest(source=name):
                raw = (ROOT / name).read_bytes()
                self.assertEqual((len(raw), sha256(raw).hexdigest()), wanted)
        prepared = next(node for node in ast.parse((ROOT / borrowed.SELF).read_bytes()).body
                        if isinstance(node, ast.ClassDef) and node.name == "PreparedInputs")
        initializer = next(node for node in prepared.body
                           if isinstance(node, ast.FunctionDef) and node.name == "__init__")
        self.assertIn("HISTORICAL_INPUTS", ast.dump(initializer))
        self.assertIn("historical input complete current source differs", ast.dump(initializer))

    def test_observation_retains_its_source_only_scope(self):
        record = history.MainlineHistory(ROOT).observation()
        self.assertEqual(record["registered_whole_predecessors"], 3)
        self.assertEqual(record["scope"], "EXPLICIT_RETAINED_SOURCE_INPUTS_ONLY")
        self.assertTrue(record["complete_inverse_and_forward_verified"])
        for name in ("physical_capture_rewritten", "historical_qualification_transferred",
                     "native_execution_claimed", "whole_cold_qualified", "whole_native_delivery_qualified"):
            self.assertIs(record[name], False)


class NominalOptimizationHistoryTests(unittest.TestCase):
    def test_actual_custody_reader_keeps_its_existing_whole_package_selector_predecessor(self):
        selected = history.MainlineHistory(ROOT)
        actual = selected.support[history.CUSTODY]
        previous = history.custody_predecessor(actual, selected.physical.read)
        self.assertEqual(history.pin(previous), history.CUSTODY_PIN)
        self.assertEqual(selected.physical.rows[history.CUSTODY][0], actual)
        self.assertEqual(Path(custody.__file__).read_bytes(), actual)

        def unchanged_definitions(raw):
            tree = ast.parse(raw)
            tree.body = [node for node in tree.body
                         if not (isinstance(node, ast.FunctionDef) and node.name == "profile")]
            return ast.dump(tree, include_attributes=False)

        self.assertEqual(unchanged_definitions(actual), unchanged_definitions(previous))
        selected.verify()

    def test_changed_custody_history_or_inverse_engine_cannot_enter_current_capture(self):
        names = (history.CUSTODY, history.CUSTODY_HISTORY, history.CUSTODY_ENGINE)
        actual = {name: (ROOT / name).read_bytes() for name in names}
        for name in (history.CUSTODY_HISTORY, history.CUSTODY_ENGINE):
            changed = dict(actual)
            changed[name] += b"\n"
            with self.subTest(path=name), self.assertRaises(ValueError):
                history.custody_predecessor(actual[history.CUSTODY], changed.__getitem__)
        with self.assertRaisesRegex(ValueError, "custody comparison differs from actual complete source"):
            history.custody_predecessor(actual[history.CUSTODY] + b"\n", actual.__getitem__)

    def test_current_nominal_observation_replays_through_the_complete_original_endpoint(self):
        name = history.OPTIMIZATION_SOURCE
        current = (ROOT / name).read_bytes()
        original, continuation = history.SOURCE_CHAINS[name]
        self.assertIs(original, history.MAINLINE_RELATIONS[name])
        self.assertEqual(continuation["before"], original["after"])
        self.assertEqual(len(continuation["splices"]), 3)
        middle = history._project_row(name, current, continuation, reverse=True)
        self.assertEqual(history.pin(middle), {
            "bytes": 38884,
            "sha256": "c3ce7c9a52dfe07016e6936f7e06035bf9f9f108a0bf275aefefea2f569604ee",
        })
        self.assertEqual(history._project_row(name, middle, continuation, reverse=False), current)
        previous = history._project_row(name, middle, original, reverse=True)
        self.assertEqual(previous, history.predecessor(name, current))
        self.assertEqual(history.forward(name, previous), current)
        self.assertEqual((ROOT / name).read_bytes(), current)

    def test_intermediate_and_mutated_sources_cannot_impersonate_current_inputs(self):
        name = history.OPTIMIZATION_SOURCE
        current = (ROOT / name).read_bytes()
        middle = history._project_row(name, current, history.SOURCE_CHAINS[name][-1], reverse=True)
        for invalid in (middle, current + b"\n", bytes([current[0] ^ 1]) + current[1:],
                        bytearray(current)):
            with self.subTest(kind=type(invalid).__name__, size=len(invalid)), self.assertRaises(ValueError):
                history.predecessor(name, invalid)
        with self.assertRaises(ValueError):
            history.predecessor("hepta/hia_guarded_optimization.py", current)

    def test_changed_continuation_or_original_relationship_is_refused(self):
        name = history.OPTIMIZATION_SOURCE
        current = (ROOT / name).read_bytes()
        for index in (0, 1):
            changed = deepcopy(history.SOURCE_CHAINS[name])
            changed[index]["splices"][0][0] += 1
            with self.subTest(step=index), patch.dict(history.SOURCE_CHAINS, {name: changed}):
                with self.assertRaisesRegex(ValueError, "registered whole-source relationships changed"):
                    history.predecessor(name, current)

    def test_observation_names_the_new_source_step_without_transferring_qualification(self):
        selected = history.MainlineHistory(ROOT)
        record = selected.observation()
        self.assertEqual(set(record["source_continuations"]), {history.OPTIMIZATION_SOURCE})
        row = record["source_continuations"][history.OPTIMIZATION_SOURCE]
        self.assertEqual(row["schema"], history.OPTIMIZATION_OBSERVATION_SCHEMA)
        self.assertEqual(row["source_base"], "d7f819fc5346cf10731dcc29acad085e85259ad3")
        self.assertEqual(row["before"], history.MAINLINE_RELATIONS[history.OPTIMIZATION_SOURCE]["after"])
        self.assertEqual(row["after"], history.pin(selected.current_files[history.OPTIMIZATION_SOURCE]))
        self.assertTrue(row["complete_inverse_and_forward_verified"])
        self.assertFalse(record["historical_qualification_transferred"])
        self.assertFalse(record["native_execution_claimed"])
        self.assertFalse(record["whole_native_delivery_qualified"])
        selected.verify()


if __name__ == "__main__":
    unittest.main()
