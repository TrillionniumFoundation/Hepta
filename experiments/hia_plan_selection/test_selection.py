"""Fast source and evidence controls. No executable images required."""
from copy import deepcopy
import json
import unittest

from experiments.hia_plan_selection import replay as r


class SelectionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.program = r.assemble_program((r.HERE / "choose.hepta").read_bytes())
        cls.first = r.read_record(r.FIRST)
        cls.second = r.read_record(r.SECOND)

    def check(self, args, expected):
        self.assertEqual(r.oracle(args), expected)
        vm = r.execute_program(self.program, "choose", list(args))
        self.assertEqual((vm["status"], vm["values"]), ("returned", [expected]))

    def test_strict_gain_and_unique_choice(self):
        self.check((100, 99, 101, 0, 0, 1), 1)
        self.check((100, 99, 101, 0, 0, 2), 0)
        self.check((100, 99, 97, 0, 1, 2), 2)
        self.check((100, 80, 81, 1, 0, 1), 0)
        self.check((100, 100, 101, 0, 0, 1), 0)
        self.check((100, 101, 102, 0, 0, 1), 0)

    def test_no_guessed_cost_and_no_wrap_winner(self):
        m = r.UNKNOWN
        self.check((0, 1, 2, 0, 0, 1), 0)
        self.check((m, 1, 2, 0, 0, 1), 0)
        self.check((100, 0, 3, 0, 0, 1), 2)
        self.check((100, 1, 3, m, m, 1), 0)
        self.check((100, m - 3, 80, 6, 0, 1), 2)
        self.check((100, 80, m - 3, 0, 6, 1), 1)
        self.check((100, 1, 2, 0, 0, 101), 0)
        self.check((100, 1, 2, 0, 0, 0), 0)
        self.check((m - 1, m - 3, m - 2, 0, 0, 2), 1)

    def test_host_does_not_coerce_invalid_words(self):
        for word in (-1, 2**64, None, True, 0.25):
            with self.assertRaises(ValueError):
                r.oracle((100, 1, 2, 0, 0, word))

    def test_all_oracle_controls(self):
        actions = set()
        for args in r.controls():
            action = r.oracle(args)
            actions.add(action)
            self.check(args, action)
        self.assertEqual(actions, {0, 1, 2})

    def test_fixed_records_and_counterfactual_eligibility(self):
        for name, row in self.first["cases"].items():
            d, p, l, pc, lc, gap = r.costs(row["samples"])
            self.check((d, p, l, pc, lc, gap), 2)
            self.check((d, p, 0, pc, r.UNKNOWN, gap), 0 if name == "offset" else 1)
            self.check((d, p, l, r.UNKNOWN, r.UNKNOWN, gap), 0)

    def test_fixed_digest_and_positive_measured_costs(self):
        with self.assertRaisesRegex(ValueError, "digest"):
            r.read_record((r.FIRST[0], "0" * 64, *r.FIRST[2:]))
        samples = deepcopy(self.first["cases"]["mix"]["samples"])
        samples[0]["ns"]["leaf_v2"] = 0
        with self.assertRaisesRegex(ValueError, "positive"):
            r.costs(samples)

    def test_holdout_rejects_changed_identity_and_repeated_pass(self):
        frozen = r.wire({name: {"warm_selection": "direct", "selected_image_sha256":
                                row["images"]["direct"]["image_sha256"]}
                         for name, row in self.first["cases"].items()})
        with self.assertRaisesRegex(ValueError, "repeats"):
            r.evaluate(self.first, frozen, self.first)
        changed = deepcopy(self.second)
        changed["cases"]["mix"]["images"]["leaf_v2"]["plan"] = {}
        with self.assertRaisesRegex(ValueError, "identity"):
            r.evaluate(self.first, frozen, changed)
        # An intentionally inferior *frozen* choice must survive evaluation unchanged.
        score = r.evaluate(self.first, frozen, self.second)
        self.assertEqual(score["selected_total_ns"], score["total_ns"]["direct"])
        self.assertGreater(score["selected_minus_fixed_ns"], 0)
        self.assertEqual(json.loads(frozen)["mix"]["warm_selection"], "direct")
