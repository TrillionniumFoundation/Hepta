"""Public checks for independent expected bytes and for the timing evidence."""
import json
from pathlib import Path
import runpy
import unittest
from struct import unpack_from


HERE = Path(__file__).resolve().parent
analysis = runpy.run_path(str(HERE / "analyze.py"))
ref = analysis["REF"]
reader = analysis["read_samples"]


class GraphTests(unittest.TestCase):
    def test_cycle_repeated_call_and_disconnected_function(self):
        frame = ref["fixture"]([[2, 2], [2], [1], []], [2, 1, 1, 5], 3)
        data, stats = ref["oracle"](frame)
        self.assertEqual(unpack_from("<3Q", data), (4, 3, 3))
        self.assertEqual((stats["calls"], stats["edges"], stats["operations"]), (4, 3, 9))
        for i, (weight, group) in enumerate(((2, 2), (1, 0), (1, 0), (5, 1))):
            ops, lo, hi, scc, part = unpack_from("<5Q", data, 24 + 40 * i)
            self.assertEqual((ops, scc, part), (weight, group, group))
            self.assertTrue(frame[lo+1:hi+1].startswith(f"fn f{i}(".encode()))
            self.assertTrue(frame[lo+1:hi+1].endswith(b"end\n"))
        self.assertEqual(data[184:], bytes([0, 0, 1, 0, 0, 0, 1, 0, 0, 1, 0, 0, 0, 0, 0, 0]))

    def test_weight_changes_boundary_without_changing_graph(self):
        owners = []
        for weights in ([0, 20, 1, 1, 1], [0, 1, 1, 20, 1]):
            data, _ = ref["oracle"](ref["fixture"]([[]] * 5, weights, 2))
            owners.append([unpack_from("<5Q", data, 24 + 40 * i)[4] for i in range(5)])
        self.assertEqual(owners, [[1, 0, 1, 1, 1], [1, 0, 0, 0, 1]])

    def test_insufficient_components_and_wrong_target(self):
        self.assertEqual(ref["oracle"](ref["fixture"]([[], [2], [1]], [0, 1, 1], 3)), (None, None))
        for target in (0, 2, 256):
            with self.assertRaises(ValueError):
                ref["oracle"](ref["fixture"]([[target], []], [1, 0], 2))

    def test_largest_matrix(self):
        frame = ref["fixture"]([list(range(1, 256))] + [[]] * 255, [255] + [0] * 255, 64)
        data, stats = ref["oracle"](frame)
        self.assertEqual(stats["components"], 256)
        self.assertEqual(len(data), 24 + 256 * 40 + 65536)
        self.assertEqual(data[-65536:][:256], bytes([0] + [1] * 255))


class EvidenceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows = (HERE / "samples.csv").read_bytes().splitlines(keepends=True)

    def test_truncation_duplication_reordering(self):
        for rows in (self.rows[:-1], self.rows + [self.rows[-1]],
                     self.rows[:1] + self.rows[2:3] + self.rows[1:2] + self.rows[3:]):
            with self.assertRaises(ValueError):
                reader(b"".join(rows), 62)

    def test_missing_time_and_forged_position(self):
        for index, value in ((5, b"0"), (6, b"-1"), (3, b"1"), (0, b"2")):
            rows = self.rows.copy()
            fields = rows[1].split(b",")
            fields[index] = value
            rows[1] = b",".join(fields)
            with self.assertRaises(ValueError):
                reader(b"".join(rows), 62)

    def test_binary_and_coverage_requirements(self):
        data = json.loads((HERE / "receipt.json").read_bytes())
        meta = data["inventory"]
        for key, value in (("rounds_per_block", 1), ("controls_per_binary", {}), ("input_order", [])):
            with self.assertRaises(ValueError):
                analysis["check_inputs"]({**data, key: value}, meta, data["input_order"])
        data["binaries"]["hia"]["bytes"] -= 1
        with self.assertRaises(ValueError):
            analysis["check_inputs"](data, meta, data["input_order"])


if __name__ == "__main__":
    unittest.main()
