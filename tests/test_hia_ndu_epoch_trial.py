import unittest

from tools.hia_ndu_epoch_trial import (ARMS, SIZES, assess, baseline, make_model, schedules)
from tools.qualify_hia_ndu_dynamic import independent_exact_minimum


class EpochTrialTests(unittest.TestCase):
    def test_cold_cache_and_epoch_limits(self):
        traces = schedules()
        self.assertEqual(len(traces), 48)
        self.assertEqual(traces, schedules())
        for trace in traces:
            model = make_model(trace, [[302, 108], [410, 112], [499, 151]], "fixture")
            self.assertLessEqual(independent_exact_minimum(model), sum(model["direct_ns"]))
            for mode in ("lru", "direct"):
                for mask, packed in baseline(model, mode):
                    self.assertLessEqual(sum(s for k, s in enumerate(SIZES) if mask & (1 << k)), trace["quota"])
                    self.assertEqual(packed, mode == "lru")
        model = make_model({"targets": [0, 1, 2, 0], "boundaries": [1, 2, 3], "quota": 81920},
                           [[3, 2]] * 3, "fixture")
        self.assertEqual(baseline(model, "lru"), [[1, True], [2, True], [4, True], [1, True]])

    def test_total_and_interval_required(self):
        rows = [{"arms": {k: {"ns": 3 if k == "beam_ndu" else 4} for k in ARMS}}
                for _ in range(48)]
        self.assertTrue(assess(rows)[2])
        rows[0]["arms"]["beam_ndu"]["ns"] = 500
        self.assertFalse(assess(rows)[2])
        for row in rows:
            row["arms"]["beam_ndu"]["ns"] = 4
        self.assertFalse(assess(rows)[2])
