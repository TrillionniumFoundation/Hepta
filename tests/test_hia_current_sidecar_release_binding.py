"""Five current sidecar endpoints keep actual custody and complete history."""
from copy import deepcopy
from pathlib import Path
import unittest
from unittest.mock import patch

from tools import hia_native_final_proof_consumer_prepare as current

ROOT = Path(__file__).resolve().parents[1]


class CurrentSidecarReleaseBindingTests(unittest.TestCase):
    def test_five_complete_predecessors_keep_actual_physical_rows(self):
        selected = current.CurrentSidecarInputs(ROOT)
        previous = current.SIDECAR.predecessors(selected.read, root=ROOT)
        self.assertEqual(selected.previous, previous)
        self.assertEqual(set(selected.current), set(current.SIDECAR_PATHS))
        self.assertEqual(len(selected.current), 5)
        for name in current.SIDECAR_PATHS:
            self.assertEqual(selected.current[name], (ROOT / name).read_bytes())
            self.assertEqual(selected.physical.rows[name][0], selected.current[name])
            self.assertNotEqual(selected.previous[name], selected.current[name])
        graph = current.depots.GRAPH
        depot_previous, _ = current.depots.predecessors(selected.read)
        self.assertEqual(current.SIDECAR.pin(depot_previous[graph]),
                         selected.stage24[graph]["historical"])
        self.assertEqual(current.SIDECAR.pin((ROOT / graph).read_bytes()),
                         selected.stage24[graph]["physical_current"])
        record = selected.record()
        self.assertTrue(record["complete_inverse_and_forward_verified"])
        for name in ("physical_capture_rewritten", "historical_source_published",
                     "historical_qualification_transferred", "native_execution_claimed",
                     "whole_cold_qualified", "whole_native_delivery_qualified"):
            self.assertIs(record[name], False)
        selected.verify()

    def test_complete_original_graph_is_required_for_current_forward(self):
        selected = current.CurrentSidecarInputs(ROOT)
        before = current.HISTORY._namespace(current.SIDECAR)
        recipe = current.SIDECAR.RECIPE
        self.assertEqual(selected.graph_forward(selected.previous[recipe]),
                         selected.current[recipe])
        for raw in (selected.current[recipe], selected.previous[recipe][:-1],
                    selected.previous[recipe] + b"\n"):
            with self.subTest(size=len(raw)), self.assertRaisesRegex(
                    ValueError, "complete previous sidecar graph"):
                selected.graph_forward(raw)
        current.HISTORY._verify_namespace(current.SIDECAR, before)
        selected.verify()

    def test_historical_or_incomplete_callback_cannot_replace_current_bytes(self):
        selected = current.CurrentSidecarInputs(ROOT)
        alternatives = dict(selected.previous)
        recipe = current.SIDECAR.RECIPE
        alternatives[recipe] = selected.current[recipe][:-1]
        for name, raw in alternatives.items():
            with self.subTest(path=name), self.assertRaisesRegex(
                    ValueError, "callback differs from actual physical bytes"):
                current.CurrentSidecarInputs(ROOT, lambda item:
                    raw if item == name else (ROOT / item).read_bytes())
        with self.assertRaisesRegex(ValueError, "callback differs from actual physical bytes"):
            current.CurrentSidecarInputs(ROOT, lambda item:
                selected.previous[recipe] if item == recipe else (ROOT / item).read_bytes())
        selected.verify()

    def test_terminal_callback_and_complete_history_drift_are_rejected(self):
        changes = {}
        selected = current.CurrentSidecarInputs(ROOT, lambda name:
            changes.get(name, (ROOT / name).read_bytes()))
        recipe = current.SIDECAR.RECIPE
        changes[recipe] = selected.previous[recipe]
        with self.assertRaisesRegex(ValueError, "terminal sidecar callback differs"):
            selected.verify()
        changes.clear()
        before = selected.previous[recipe]
        selected.previous[recipe] += b"\n"
        with self.assertRaisesRegex(ValueError, "source selection or constants changed"):
            selected.verify()
        selected.previous[recipe] = before
        stage24 = selected.stage24
        selected.stage24 = deepcopy(stage24)
        selected.stage24[current.depots.GRAPH]["historical"]["sha256"] = "0" * 64
        with self.assertRaisesRegex(ValueError, "source selection or constants changed"):
            selected.verify()
        selected.stage24 = stage24
        selected.verify()

    def test_loaded_author_and_codec_replacement_are_rejected(self):
        for module, name in ((current.SIDECAR, "context"),
                             (current.SIDECAR, "_endpoints"),
                             (current.SIDECAR.admission, "source_predecessor")):
            with self.subTest(module=module.__name__, function=name):
                with patch.object(module, name, lambda *args, **kwargs: {}):
                    with self.assertRaises(ValueError):
                        current.CurrentSidecarInputs(ROOT)
        with patch.object(current.SIDECAR, "parse_graph", lambda *args: None):
            with self.assertRaisesRegex(ValueError, "codec source binding differs"):
                current.CurrentSidecarInputs(ROOT)

    def test_current_bridge_selection_preserves_the_original_two_graph_rows(self):
        import json
        bridge = current.previous.previous.BRIDGE
        old = bridge.checked_profile(json.loads((ROOT / bridge.PROFILE).read_bytes()))
        depot = current._current_depot_bridge_profile(old, current.depots.load_profile())
        selected = current._current_sidecar_bridge_profile(depot)
        self.assertEqual(set(old["graphs"]), {"background_core", "generation_root"})
        self.assertEqual(selected["graphs"], depot["graphs"])
        relation = current.SIDECAR.checked_relations(ROOT)[current.SIDECAR.RECIPE]
        self.assertEqual(selected["sidecar_graph_selection"], {
            "stage": current.SIDECAR_STAGE, "path": current.SIDECAR.RECIPE,
            "previous": relation["before"], "current": relation["after"]})
        self.assertEqual(current._retained_sidecar_bridge_profile(selected), depot)
        altered = deepcopy(selected)
        altered["sidecar_graph_selection"]["current"]["bytes"] += 1
        with self.assertRaisesRegex(ValueError, "complete current sidecar bridge selection differs"):
            current._retained_sidecar_bridge_profile(altered)



if __name__ == "__main__":
    unittest.main()
