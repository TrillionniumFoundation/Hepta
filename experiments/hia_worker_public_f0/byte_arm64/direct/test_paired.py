# Copyright 2026 TrillionniumFoundation. SPDX-License-Identifier: Apache-2.0
"""Cross-artifact consistency, without native process or ADB calls."""
from copy import deepcopy
import json
from pathlib import Path
import sys
import unittest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import paired
import check_device as d
from mirror import cross_check


def read(name):
    return json.loads((HERE/(name+".json")).read_bytes())


class TestPaired(unittest.TestCase):
    def test_device(self):
        d.verify_record(read("device"), read("rebuild")["cases"])

    def test_reject_device_edits(self):
        target = read("device")
        refs = read("rebuild")["cases"]
        changes = {k:None for k in target}
        for k, v in {**changes, "cleanup":1, "release_authority":0, "exit_zero":124.0}.items():
            with self.subTest(k=k), self.assertRaises(ValueError):
                d.verify_record({**target, k:v},refs)
        for k in refs:
            for i in range(2):
                wrong = deepcopy(target)
                wrong["cases"][k]["outputs"][i] = "f"*64
                with self.assertRaises(ValueError):
                    d.verify_record(wrong,refs)
        wrong = deepcopy(refs)
        wrong["max_rows"]["image"] = target["cases"]["max_rows"]["image"] = "0"*64
        with self.assertRaises(ValueError):
            d.verify_record(target, wrong)

    def test_paired(self):
        cases = read("rebuild")["cases"]
        proof, front, p = read("a64proof"), read("front"), read("paired")
        for report in (p, proof, front):
            self.assertEqual(report["cases"].keys(),cases.keys())
        for key, case in cases.items():
            row = p["cases"][key]
            self.assertEqual(row["outputs"], case["outputs"])
            self.assertEqual(row["a64_image"], case["image"])
            self.assertEqual(row["a64_bytes"], case["bytes"])
            self.assertEqual(proof["cases"][key]["elf"],case["image"])
            self.assertEqual(front["cases"][key]["domain"],case["outputs"])
            for field in ("core","source"):
                self.assertEqual(row[field],case[field])
                self.assertEqual(front["cases"][key][field],case[field])
            self.assertLessEqual(row["x86"]["maxima"]["stack"],row["x86_stack_bound"])
        for family in ("a64","x86"):
            self.assertEqual(sum(r[family+"_bytes"] for r in p["cases"].values()),p[family+"_image_bytes"])
        self.assertEqual(p["x86_native_runs"],124)
        self.assertEqual(p["x86_refusals"],124)
        self.assertEqual(p["program_inputs"],15872)

    def test_frame_bound(self):
        for invalid in (0,-1, True, 1.5, 4*(4096+16)+1):
            with self.assertRaisesRegex(ValueError, "invalid stack bound"):
                cross_check(b"",stack_bound=invalid)
        maximum = read("paired")["cases"]["max_rows"]
        self.assertEqual(maximum["x86_stack_bound"],4992)
        self.assertEqual(maximum["x86"]["maxima"]["stack"],4992)
        self.assertEqual(maximum["x86"]["maxima"]["calls"],40)
        self.assertEqual(maximum["x86"]["maxima"]["depth"],4)


if __name__ == "__main__":
    unittest.main()
