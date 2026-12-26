"""Malformed and incomplete observation controls for the offline timing gate."""
from __future__ import annotations

from copy import deepcopy
import hashlib
from pathlib import Path
import unittest

from tools.hia_release_parity_assessment import assess, specification


def observations(spec):
    rows = []
    for phase in ("training", "holdout"):
        for backend in spec["backends"]:
            for size in spec[phase + "_sizes"]:
                for seed in spec[phase + "_seeds"]:
                    row = {"phase": phase, "backend": backend, "n": size,
                           "seed": seed, "times_ns": [100] * spec["samples"]}
                    if "schema" in spec:
                        row.update(calls=spec["batch_calls"], samples=spec["samples"])
                    rows.append(row)
    return rows


def miniature():
    return {"backends": ["c", "cpp", "rust", "hia"],
            "training_sizes": [64], "holdout_sizes": [257],
            "training_seeds": [11], "holdout_seeds": [13], "samples": 20,
            "performance_gate": {"hia_median_ratio_maximum": 1.1,
                                 "hia_tail_ratio_maximum": 1.2,
                                 "all_baselines_and_sizes_required": True}}


class ReleaseParityAssessmentTests(unittest.TestCase):
    def test_current_registration_requires_all_132_requests_and_keeps_all_samples(self):
        spec = specification("verified-initialized-reduction-rust-pgo-release-v1")
        rows = observations(spec)
        self.assertEqual(len(rows), 132)
        result = assess(rows, spec)
        self.assertTrue(result["performance_gate_passed"])
        self.assertTrue(result["native_batch_work_identity_checked"])
        self.assertIs(result["broad_rust_performance_parity_established"], False)
        self.assertEqual(len(result["comparisons"]), 33)
        for cohort in result["cohorts"].values():
            for size in cohort.values():
                for backend in size.values():
                    self.assertEqual(backend["count"], 63)
                    self.assertEqual(backend["excluded"], 0)
        for field, value in (("calls", 1), ("calls", True), ("samples", 21.0)):
            invalid = deepcopy(rows)
            invalid[0][field] = value
            with self.subTest(field=field, value=value), self.assertRaisesRegex(ValueError, "E_RELEASE_COHORT"):
                assess(invalid, spec)

    def test_empty_duplicate_and_overlapping_registration_axes_are_refused(self):
        spec = miniature()
        for axis in ("training_sizes", "holdout_sizes", "training_seeds", "holdout_seeds"):
            for values in ([], spec[axis] * 2, [True], [1.0]):
                invalid = deepcopy(spec)
                invalid[axis] = values
                with self.subTest(axis=axis, values=values), self.assertRaisesRegex(ValueError, "E_RELEASE_COHORT"):
                    assess(observations(spec), invalid)
        for axis in ("sizes", "seeds"):
            invalid = deepcopy(spec)
            invalid["holdout_" + axis] = invalid["training_" + axis]
            with self.subTest(axis=axis), self.assertRaisesRegex(ValueError, "E_RELEASE_COHORT"):
                assess(observations(spec), invalid)

    def test_weaker_nonfinite_or_incomplete_thresholds_are_refused(self):
        spec = miniature()
        for field, limit in (("hia_median_ratio_maximum", 1.1), ("hia_tail_ratio_maximum", 1.2)):
            for value in (limit + 0.01, float("nan"), float("inf"), 0, -1, True, "1.0"):
                invalid = deepcopy(spec)
                invalid["performance_gate"][field] = value
                with self.subTest(field=field, value=value), self.assertRaisesRegex(ValueError, "E_RELEASE_COHORT"):
                    assess(observations(spec), invalid)
        for gate in ({}, {**spec["performance_gate"], "all_baselines_and_sizes_required": False},
                     {**spec["performance_gate"], "ignore_tail": True}):
            invalid = deepcopy(spec)
            invalid["performance_gate"] = gate
            with self.subTest(gate=gate), self.assertRaisesRegex(ValueError, "E_RELEASE_COHORT"):
                assess(observations(spec), invalid)

    def test_stricter_local_threshold_changes_the_decision(self):
        spec = miniature()
        rows = observations(spec)
        for row in rows:
            if row["backend"] == "hia":
                row["times_ns"] = [105] * spec["samples"]
        self.assertTrue(assess(rows, spec)["performance_gate_passed"])
        spec["performance_gate"]["hia_median_ratio_maximum"] = 1.01
        self.assertFalse(assess(rows, spec)["performance_gate_passed"])

    def test_native_request_and_timing_types_cannot_use_numeric_equality(self):
        spec = miniature()
        rows = observations(spec)
        for field, value in (("n", 64.0), ("n", True), ("seed", 11.0),
                             ("phase", 1), ("backend", None), ("times_ns", (100,) * 20)):
            invalid = deepcopy(rows)
            invalid[0][field] = value
            with self.subTest(field=field, value=value), self.assertRaisesRegex(ValueError, "E_RELEASE_COHORT"):
                assess(invalid, spec)
        for sample in (True, 100.0, 0, -1, 1 << 63, "100"):
            invalid = deepcopy(rows)
            invalid[0]["times_ns"][0] = sample
            with self.subTest(sample=sample), self.assertRaisesRegex(ValueError, "E_RELEASE_COHORT"):
                assess(invalid, spec)

    def test_registered_work_profiles_and_training_metadata_are_source_bound(self):
        spec = specification("verified-initialized-reduction-rust-pgo-release-v1")
        rows = observations(spec)
        mutations = [
            ("samples", 20), ("batch_calls", 1), ("warmup_calls", 0),
            ("holdout_sizes", [5]), ("holdout_seeds", [999]),
            ("timing_cohort", {**spec["timing_cohort"], "runs_on_final_frozen_source": 2}),
            ("initialization_coverage", {**spec["initialization_coverage"], "expected_local_allocations": 1}),
            ("rust_pgo", {**spec["rust_pgo"], "holdout_inputs_used": 1}),
        ]
        for field, value in mutations:
            invalid = deepcopy(spec)
            invalid[field] = value
            with self.subTest(field=field), self.assertRaisesRegex(ValueError, "E_RELEASE_COHORT"):
                assess(rows, invalid)

    def test_incomplete_or_padded_batches_are_refused(self):
        spec = miniature()
        rows = observations(spec)
        for count in (0, 19, 21):
            invalid = deepcopy(rows)
            invalid[0]["times_ns"] = [100] * count
            with self.subTest(count=count), self.assertRaisesRegex(ValueError, "E_RELEASE_COHORT"):
                assess(invalid, spec)

    def test_registered_rust_comparison_source_preserves_the_original_blob(self):
        spec = specification("verified-initialized-reduction-rust-pgo-release-v1")
        root = Path(__file__).resolve().parents[1]
        raw = (root / spec["rust_pgo"]["rust_source"]).read_bytes()
        blob = hashlib.sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest()
        self.assertEqual(blob, "8de8547ac37eb2a5ccb043022f428ce88ea4b3bb")


if __name__ == "__main__":
    unittest.main()
