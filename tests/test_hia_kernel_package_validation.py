"""Pure projections and one ordinary-data admission failure; no native run."""
from copy import deepcopy
from hashlib import sha256
import json
import os
from pathlib import Path
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import benchmark_hia_kernel_package as adapter
import hia_kernel_package_profile as profile
import validate_hia_kernel_package as validator


def ordinary_request(base=Path("/ordinary")):
    return {"schema": validator.REQUEST_SCHEMA, "request_id": "ordinary-validation-control",
        "package_path": str(base / "not-a-package"), "depot_path": str(base / "depot"),
        "output_dir": str(base / "output"), "cpu": min(os.sched_getaffinity(0)),
        "tools": {key: {"path": "/ordinary/tools/" + key, "sha256": "1" * 64}
                  for key in ("cc", "cxx", "rustc", "objdump")},
        "environment": {"PATH": "/usr/bin", "LC_ALL": "C", "LANG": "C", "TZ": "UTC"},
        "adapter_sha256": validator.ADAPTER_PIN["sha256"],
        "validator_sha256": sha256(Path(validator.__file__).read_bytes()).hexdigest(),
        "operator_window": {"identity": "ordinary-data-control-no-execution",
            "scope": "operator-coordinated native validation window; no host exclusivity proof"}}


def scalar_data(cpu=2):
    values, current = [], adapter.SEED
    for index in range(257):
        current = (current * 0x9E3779B97F4A7C15 + index) & adapter.MASK
        values.append(current)
    return {"schema": "hepta.hia.scalar-untimed-preflight.v1", "cpu": cpu, "calls": 257,
            "timed_samples": 0, "seed": adapter.SEED, "multiplier": 0x9E3779B97F4A7C15,
            "values": values}


def span_data(row, cpu=2):
    arena, lower = 1048576, 1048576 + 4096
    upper = lower + row["gap"]
    src, dst = (upper, lower) if row["address_order"] == "src-high" else (lower, upper)
    layout = {"record": "layout", "schema": "hia.kernel-layout.phase0.v1", "mode": row["mode"],
        "length": row["length"], "cpu": cpu, "arena_base": arena, "arena_bytes": 262144,
        "page_bytes": 4096, "lower_base": lower, "upper_base": upper,
        "source_base": src, "destination_base": dst, "source_mod64": src % 64,
        "destination_mod64": dst % 64, "source_mod4096": src % 4096,
        "destination_mod4096": dst % 4096, "gap": row["gap"],
        "destination_minus_source": dst - src, "address_order": row["address_order"],
        "relative_offsets": [1, 16], "arena_allocated_before_dlopen": True, "validation_only": True}
    validation = {"record": "validation", "ok": True, "timed_samples": 0, "length": row["length"],
        "offsets_checked": 16, "checksum": adapter.expected_checksum(row["mode"], row["length"], row["calls_per_batch"])}
    return layout, validation


class FixedInventoryControls(unittest.TestCase):
    def test_fixed_77_subset_preserves_2489_measurement_inventory(self):
        before = profile.initial_report()
        rows = validator.validation_inventory()
        self.assertEqual(len(rows), 77)
        original = {tuple(row["key"]) for row in profile.inventory()}
        self.assertTrue(all(tuple(row["original_case_key"]) in original for row in rows))
        self.assertEqual(sum(row["mode"] == "scalar" for row in rows), 5)
        self.assertEqual(sum(row["mode"] == "copy" for row in rows), 48)
        self.assertEqual(sum(row["mode"] == "sum" for row in rows), 12)
        self.assertEqual(sum(row["mode"] == "zero" for row in rows), 12)
        self.assertEqual({row["length"] for row in rows if row["mode"] != "scalar"}, {0, 257, 65536})
        self.assertTrue(all(row["timed_samples"] == 0 and row["status"] == "NOT_ATTEMPTED" for row in rows))
        self.assertEqual(profile.initial_report(), before)
        self.assertEqual(before["denominator"], 2489)
        self.assertFalse(before["complete"])

    def test_copy_subset_includes_both_original_orders_and_both_gaps(self):
        rows = validator.validation_inventory()
        for arm in validator.VALIDATION_ARMS:
            for length in validator.VALIDATION_LENGTHS:
                self.assertEqual({(r["gap"], r["address_order"]) for r in rows
                    if r["mode"] == "copy" and r["arm"] == arm and r["length"] == length},
                    {(g, o) for g in (131072, 131136) for o in ("src-low", "src-high")})

    def test_no_json_can_construct_validation_campaign(self):
        with self.assertRaises(adapter.CampaignError):
            validator._ValidationCampaign({}, b"{}\n", Path("/ordinary"), {"complete": True},
                profile._Physical(), None, b"ordinary", [0])

    def test_native_builds_are_fixed_original_scalar_and_sse2_only(self):
        self.assertEqual(validator.NATIVE_BUILDS, (
            ("scalar", "scalar-direct"), ("scalar", "scalar-verified"),
            ("sum", "verified-sse2-64"), ("zero", "verified-sse2-64"),
            ("copy", "verified-sse2-64")))
        for mode, arm in validator.NATIVE_BUILDS:
            self.assertTrue(profile.native_route(mode, arm)["available_in_source"])


class RequestControls(unittest.TestCase):
    def test_original_request_is_data_without_authority(self):
        value = validator.frozen_request(profile.wire(ordinary_request()))
        self.assertIs(type(value), dict)
        self.assertIsNot(type(value), profile.PackageReadback)
        self.assertIsNot(type(value), adapter.OwnedCommand)

    def test_caller_cannot_add_case_selection_budget_or_retry(self):
        for name, value in (("lengths", [65536]), ("arms", ["cpp"]), ("seconds", 181),
                            ("retry", True), ("model_turns", 1)):
            request = ordinary_request()
            request[name] = value
            with self.assertRaises(adapter.CampaignError):
                validator.frozen_request(profile.wire(request))

    def test_wrong_adapter_or_noncanonical_request_refused(self):
        request = ordinary_request()
        request["adapter_sha256"] = "f" * 64
        with self.assertRaises(adapter.CampaignError):
            validator.frozen_request(profile.wire(request))
        with self.assertRaises(adapter.CampaignError):
            validator.frozen_request(json.dumps(ordinary_request(), indent=2).encode())

    def test_timing_window_or_missing_validator_cannot_be_relabelled(self):
        request = ordinary_request()
        request["operator_window"]["scope"] = "operator-coordinated native timing window; no host exclusivity proof"
        with self.assertRaises(adapter.CampaignError):
            validator.frozen_request(profile.wire(request))
        request = ordinary_request()
        del request["validator_sha256"]
        with self.assertRaises(adapter.CampaignError):
            validator.frozen_request(profile.wire(request))


class ScalarProjectionControls(unittest.TestCase):
    def test_all_original_257_values_are_checked_as_data_only(self):
        record = scalar_data()
        value = validator.scalar_projection(profile.wire(record), 2)
        self.assertEqual(value, record)
        self.assertIs(type(value), dict)
        record["values"][128] ^= 1
        with self.assertRaises(adapter.CampaignError):
            validator.scalar_projection(profile.wire(record), 2)

    def test_missing_value_boolean_cpu_or_timed_sample_refused(self):
        for change in ("missing", "cpu", "timing"):
            record = scalar_data()
            if change == "missing":
                record["values"].pop()
            elif change == "cpu":
                record["cpu"] = True
            else:
                record["timed_samples"] = 21
            with self.assertRaises(adapter.CampaignError):
                validator.scalar_projection(profile.wire(record), 2)


class SpanProjectionControls(unittest.TestCase):
    def row(self):
        return next(r for r in validator.validation_inventory()
                    if r["mode"] == "copy" and r["address_order"] == "src-high" and r["gap"] == 131136)

    def test_complete_original_untimed_data_has_no_execution_capability(self):
        row = self.row()
        layout, validation = span_data(row)
        value = validator.span_projection(profile.wire(layout) + profile.wire(validation), row, 2)
        self.assertEqual(value["validation"]["timed_samples"], 0)
        self.assertIs(type(value), dict)
        self.assertIsNot(type(value), adapter.OwnedCommand)

    def test_timing_output_is_not_accepted_as_untimed_preflight(self):
        row = self.row()
        layout, validation = span_data(row)
        layout["validation_only"] = False
        with self.assertRaises(adapter.CampaignError):
            validator.span_projection(profile.wire(layout) + profile.wire(validation), row, 2)
        layout["validation_only"] = True
        validation["timed_samples"] = 21
        with self.assertRaises(adapter.CampaignError):
            validator.span_projection(profile.wire(layout) + profile.wire(validation), row, 2)

    def test_pointer_checksum_or_missing_offset_is_refused(self):
        row = self.row()
        for field in ("pointer", "checksum", "offset"):
            layout, validation = span_data(row)
            if field == "pointer":
                layout["destination_base"] += 64
            elif field == "checksum":
                validation["checksum"] ^= 1
            else:
                validation["offsets_checked"] = 15
            with self.assertRaises(adapter.CampaignError):
                validator.span_projection(profile.wire(layout) + profile.wire(validation), row, 2)


class OrdinaryPreparationFailureControls(unittest.TestCase):
    def test_original_package_rejection_keeps_actual_prefix_and_refuses_replacement(self):
        # Only a small ordinary-data file is read. The fixed real package hash
        # rejects it before any compiler, owner subprocess or kernel exists.
        with tempfile.TemporaryDirectory(prefix="hia-neutral-validation-") as tmp:
            root = Path(tmp)
            request = ordinary_request(root)
            Path(request["package_path"]).write_bytes(b"ordinary data; not a distribution")
            os.chmod(request["package_path"], 0o400)
            Path(request["depot_path"]).mkdir(mode=0o700)
            request_path = root / "REQUEST.json"
            raw = profile.wire(request)
            request_path.write_bytes(raw)
            os.chmod(request_path, 0o600)
            with self.assertRaises(profile.ProfileError):
                validator.run_validation(request_path, sha256(raw).hexdigest())
            failure_path = Path(request["output_dir"]) / "PREPARATION-FAILURE.json"
            original = failure_path.read_bytes()
            identity = profile._signature(failure_path.stat())
            failure = adapter.strict_json(original)
            self.assertEqual(failure["request_sha256"], sha256(raw).hexdigest())
            self.assertIs(failure["native_execution_started"], False)
            self.assertIs(failure["package_or_process_capability_granted"], False)
            self.assertIsNone(failure["complete_economic_cost"])
            interval = failure["actual_preparation_interval"]
            self.assertGreaterEqual(interval["end_ns"], interval["start_ns"])
            self.assertIn(str(request_path), failure["source_pins_observed"])
            with self.assertRaises(FileExistsError):
                validator.run_validation(request_path, sha256(raw).hexdigest())
            self.assertEqual(failure_path.read_bytes(), original)
            self.assertEqual(profile._signature(failure_path.stat()), identity)


if __name__ == "__main__":
    unittest.main()
