"""Default-route controls; numeric/JSON fixtures are not native qualification."""
from contextlib import ExitStack
from copy import deepcopy
from fractions import Fraction
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from hepta import hia_agent_macro_policy as policy
from hepta import hia_ndu_evaluator_native as native
from hepta.hia_ndu_optimizer import OptimizationRejected
from tests.hia_ndu_scalar_fixture import fixture_rank
from tests.test_hia_agent_macro_policy import state


class MacroDefaultNativeRouteTests(unittest.TestCase):
    def setUp(self):
        self.closing = ExitStack()
        self.addCleanup(self.closing.close)
        # These controls isolate dispatch from the separately qualified native
        # JSON and numeric roles. The unchanged original suite and an actual
        # installed native run cover those owners with their real products.
        self.closing.enter_context(patch.object(policy, "preflight_hia_json"))
        self.numeric = self.closing.enter_context(patch.object(
            policy, "ns_to_ms_q32", side_effect=lambda n: round(Fraction(n << 32, 1_000_000))))

    def test_omitted_bridge_selects_current_package_and_calls_native_once(self):
        selected = {"binary": "current-package-image", "build_receipt": "current-package-receipt"}
        with patch.object(native, "default_ndu_bridge", return_value=selected) as choose, \
             patch.object(policy, "_native_rank", side_effect=fixture_rank) as rank:
            result = policy.advise_macro(policy.wire(state()))
        choose.assert_called_once_with()
        rank.assert_called_once()
        self.assertIs(rank.call_args.args[0], selected)
        self.assertTrue(result["native_ndu_evaluated"])
        self.assertEqual(result["selected_id"], "measure")
        self.assertFalse(result["execution_authorized"])

    def test_explicit_bridge_is_preserved_without_default_selection(self):
        explicit = {"binary": "explicit-image", "build_receipt": "explicit-receipt"}
        with patch.object(native, "default_ndu_bridge", side_effect=AssertionError("unused default")) as choose, \
             patch.object(policy, "_native_rank", side_effect=fixture_rank) as rank:
            result = policy.advise_macro(policy.wire(state()), bridge=explicit)
        choose.assert_not_called()
        self.assertIs(rank.call_args.args[0], explicit)
        self.assertTrue(result["native_ndu_evaluated"])

    def test_missing_default_preserves_blocked_costed_result(self):
        data = state()
        before = deepcopy(data)
        with patch.object(native, "default_ndu_bridge", return_value=None) as choose, \
             patch.object(policy, "_native_rank") as rank:
            result = policy.advise_macro(policy.wire(data))
        choose.assert_called_once_with()
        rank.assert_not_called()
        self.numeric.assert_not_called()
        self.assertEqual((result["status"], result["reason"]), ("BLOCKED", "native_bridge_unavailable"))
        self.assertFalse(result["native_ndu_evaluated"])
        self.assertGreater(result["ledger_entry"]["wall_ns"], 0)
        self.assertEqual(data, before)

    def test_incomplete_default_is_retained_as_costed_rejection(self):
        for failure in (OptimizationRejected("partial native package"), OSError("package unavailable")):
            with self.subTest(error=type(failure).__name__), \
                 patch.object(native, "default_ndu_bridge", side_effect=failure), \
                 patch.object(policy, "_native_rank") as rank:
                result = policy.advise_macro(policy.wire(state()))
            rank.assert_not_called()
            self.assertEqual((result["status"], result["reason"]), ("BLOCKED", "native_evaluator_rejected"))
            self.assertEqual(result["native_error"], str(failure))
            self.assertEqual(result["ledger_entry"]["status"], "rejected")
            self.assertGreater(result["controller_wall_ns"], 0)
            self.assertFalse(result["native_ndu_evaluated"])
        self.numeric.assert_not_called()

    def test_unknown_costs_never_select_an_unused_default(self):
        for field in ("wall_ns", "model_tokens", "receipt_sha256"):
            data = state()
            data["ledger"][0][field] = None
            with self.subTest(field=field), \
                 patch.object(native, "default_ndu_bridge", side_effect=AssertionError("unused default")) as choose, \
                 patch.object(policy, "_native_rank") as rank:
                result = policy.advise_macro(policy.wire(data))
            choose.assert_not_called()
            rank.assert_not_called()
            self.assertEqual(result["reason"], "unknown_observed_costs")

    def test_exhausted_budgets_never_select_an_unused_default(self):
        for field, amount in (("wall_ns", 1), ("model_tokens", 0)):
            data = state()
            data["budget"][field] = amount
            with self.subTest(field=field), \
                 patch.object(native, "default_ndu_bridge", side_effect=AssertionError("unused default")) as choose, \
                 patch.object(policy, "_native_rank") as rank:
                result = policy.advise_macro(policy.wire(data))
            choose.assert_not_called()
            rank.assert_not_called()
            self.assertEqual(result["reason"], "lifecycle_budget_exhausted")

    def test_original_input_rejections_precede_default_selection(self):
        for raw in (state(), b'{"schema":1,"schema":2}'):
            with self.subTest(type=type(raw).__name__), \
                 patch.object(native, "default_ndu_bridge", side_effect=AssertionError("unused default")) as choose:
                with self.assertRaises(policy.MacroPolicyRejected):
                    policy.advise_macro(raw)
            choose.assert_not_called()

    def test_ledger_collision_precedes_default_selection(self):
        data = state()
        data["ledger"][0]["id"] = "controller.1"
        with patch.object(native, "default_ndu_bridge", side_effect=AssertionError("unused default")) as choose:
            with self.assertRaisesRegex(policy.MacroPolicyRejected, "id collision"):
                policy.advise_macro(policy.wire(data))
        choose.assert_not_called()

    def test_stop_guard_selects_paths_without_admitting_unused_image(self):
        data = state()
        data["plans"] = []
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            image, receipt = root / native.BINARY_RESOURCE, root / native.RECEIPT_RESOURCE
            image.write_bytes(b"deliberately invalid unused image")
            receipt.write_bytes(b"deliberately invalid unused receipt")
            before = image.read_bytes(), receipt.read_bytes()
            with patch.object(native, "__file__", str(root / "selected_adapter.py")), \
                 patch.object(native, "admit_ndu_bridge", side_effect=AssertionError("unused image admission")) as admit, \
                 patch.object(policy, "_native_rank", side_effect=AssertionError("unused native process")) as rank:
                result = policy.advise_macro(policy.wire(data), skip_dominated_native=True)
            admit.assert_not_called()
            rank.assert_not_called()
            self.assertEqual((image.read_bytes(), receipt.read_bytes()), before)
        self.assertEqual(result["reason"], "caller_no_feasible_strict_improvement")
        self.assertFalse(result["native_dispatch_guard"]["native_identity_validated_here"])
        self.assertFalse(result["native_ndu_evaluated"])

    def test_stop_guard_cannot_erase_a_missing_default(self):
        data = state()
        data["plans"] = []
        with tempfile.TemporaryDirectory() as directory, \
             patch.object(native, "__file__", str(Path(directory) / "selected_adapter.py")), \
             patch.object(policy, "_native_rank") as rank:
            result = policy.advise_macro(policy.wire(data), skip_dominated_native=True)
        rank.assert_not_called()
        self.numeric.assert_not_called()
        self.assertEqual((result["status"], result["reason"]), ("BLOCKED", "native_bridge_unavailable"))
        self.assertNotIn("native_dispatch_guard", result)

    def test_partial_unused_default_never_escapes_as_new_exception(self):
        data = state()
        data["plans"] = []
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / native.BINARY_RESOURCE).write_bytes(b"incomplete package")
            with patch.object(native, "__file__", str(root / "selected_adapter.py")), \
                 patch.object(policy, "_native_rank") as rank:
                result = policy.advise_macro(policy.wire(data), skip_dominated_native=True)
        rank.assert_not_called()
        self.numeric.assert_not_called()
        self.assertEqual((result["status"], result["reason"]), ("BLOCKED", "native_evaluator_rejected"))
        self.assertIn("both be present", result["native_error"])
        self.assertFalse(result["native_ndu_evaluated"])

    def test_competitive_default_plan_keeps_the_original_native_call(self):
        data = state()
        data["plans"][0].update(remaining_cost_ns=0, uncertainty_ns=0)
        selected = {"binary": "current-image", "build_receipt": "current-receipt"}
        with patch.object(native, "default_ndu_bridge", return_value=selected), \
             patch.object(policy, "_native_rank", side_effect=fixture_rank) as rank:
            result = policy.advise_macro(policy.wire(data), skip_dominated_native=True)
        rank.assert_called_once()
        self.assertIs(rank.call_args.args[0], selected)
        self.assertEqual(result["native_dispatch_guard"]["competitive_plan_ids"], ["measure"])
        self.assertFalse(result["native_dispatch_guard"]["skip_native"])
        self.assertTrue(result["native_ndu_evaluated"])

    def test_selected_default_native_failure_remains_costed(self):
        with patch.object(native, "default_ndu_bridge", return_value={"binary": "current"}), \
             patch.object(policy, "_native_rank", side_effect=OptimizationRejected("physical image changed")):
            result = policy.advise_macro(policy.wire(state()))
        self.assertEqual(result["reason"], "native_evaluator_rejected")
        self.assertEqual(result["native_error"], "physical image changed")
        self.assertGreater(result["observed_costs"]["failed_attempt_wall_ns"], 0)
        self.assertFalse(result["native_ndu_evaluated"])

    def test_guidance_names_current_hia_owner_and_separate_reference(self):
        from hepta.hia_agent_macro_discovery import macro_policy_guidance
        profile = macro_policy_guidance(state()["installation"])["native_profile"]
        self.assertEqual(profile["adapter"], "examples/hia_bootstrap/ndu_evaluator.hepta")
        self.assertEqual(profile["implementation"], "HIA")
        self.assertEqual(profile["entry_point"], native.ENTRY_POINT)
        self.assertEqual(profile["reference_entry_point"], native.REFERENCE_ENTRY_POINT)
        self.assertEqual(profile["compatibility_upstream_commit"], native.UPSTREAM)
        self.assertFalse(profile["optional_stopping_guard"]["unused_native_image_validated"])


if __name__ == "__main__":
    unittest.main()
