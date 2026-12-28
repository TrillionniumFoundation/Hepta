"""Independent checks for the lane arithmetic, complete graph controls and observation order."""
import argparse
from collections import Counter
from pathlib import Path
import runpy
import sys
import unittest


HERE = Path(__file__).resolve().parent
audit = runpy.run_path(str(HERE / "analyze.py"))
app = audit["APP"]
MASK = (1 << 64) - 1
FOLDER = HERE.parent / "hia_partition_compare"


def rank(bit):
    return ((bit & -bit) * 0x0020406080A0C0E0 & MASK) >> 61


def locate(data, value):
    x = int.from_bytes(data, "little") ^ (0x0101010101010101 * value)
    hits = (x - 0x0101010101010101) & (x ^ 0x8080808080808080) & 0x8080808080808080
    return rank(hits >> 7) if hits else -1


class LaneTests(unittest.TestCase):
    def test_every_byte_in_every_lane(self):
        for needle in (10, 61):
            for lane in range(8):
                for x in range(256):
                    data = bytearray(b"abcdefgh")
                    data[lane] = x
                    self.assertEqual(locate(data, needle), data.find(bytes([needle])))

    def test_borrow_and_high_bit_bytes(self):
        for needle in (10, 61):
            for pair in range(65536):
                data = b"xyz" + pair.to_bytes(2, "little") + b"123"
                self.assertEqual(locate(data, needle), data.find(bytes([needle])))
            for lane in range(8):
                data = b"z" * lane + bytes([needle]) + bytes([needle ^ 1]) * (7 - lane)
                self.assertEqual(locate(data, needle), lane)

    def test_every_binary_matrix_word(self):
        for graph in range(256):
            word = sum(((graph >> i) & 1) << (8 * i) for i in range(8))
            positions = []
            while word:
                positions.append(rank(word))
                word &= word - 1
            self.assertEqual(positions, [i for i in range(8) if graph & (1 << i)])


class EvidenceTests(unittest.TestCase):
    def test_extra_frames(self):
        ref = app["load_base"](FOLDER)["REF"]
        counts = Counter()
        for key, frame, expected in app["extra_controls"](ref):
            counts[key] += 1
            if key == "invalid_entry_call":
                self.assertIsNone(expected)
                with self.assertRaises(ValueError):
                    ref["oracle"](frame)
            else:
                self.assertTrue(expected)
        self.assertEqual(counts, {"alignment": 128, "invalid_entry_call": 128, "dense_row": 14, "long_line": 2})

    def test_timing_tamper_rejected(self):
        rows = (HERE / "samples.csv").read_bytes().splitlines(keepends=True)
        columns = app["load_base"](FOLDER)["COLUMNS"]
        for changed in (rows[:-1], rows + [rows[-1]], rows[:1] + [rows[2], rows[1]] + rows[3:]):
            with self.assertRaises(ValueError):
                audit["read_samples"](b"".join(changed), columns)

    def test_24_orders_per_source(self):
        orders = {i: set() for i in range(62)}
        for _, rank_id, order in app["schedule"]():
            orders[rank_id].add(order)
        for group in orders.values():
            self.assertEqual(group, set(app["ORDERS"]))
            self.assertEqual(len(group), 24)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--comparison", type=Path, default=FOLDER)
    FOLDER = parser.parse_args().comparison
    unittest.main(argv=[sys.argv[0]])
