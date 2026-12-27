"""Regression and non-transfer tests for one frozen, read-only evidence set."""
from copy import deepcopy
import json
from pathlib import Path
import sys
import unittest
from zipfile import ZipFile

if __package__ in ("", None):
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import check as c
else:
    from . import check as c


class Evidence(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.report = c.audit()
        cls.links = cls.report["relations"]
        with ZipFile(c.ROOT/"six-qual/weighted-seven.zip") as z:
            cls.obj = z.read(c.W+".obj")
            cls.program = json.loads(z.read("program.core.hepta"))
        a = c.helper("wsp-mobile-model/assets.py")
        _, raw, libs, records = a.read(c.ROOT/"wsp-mobile-kit/HIA-Mobile-Kit.zip")
        loads, entries = a.android(raw, records)
        cls.pc, n, cls.target, k = entries[3]
        delta = loads[1][0]-loads[1][1]
        cls.bridge = raw[delta+cls.pc:delta+cls.pc+n]
        cls.body = raw[delta+cls.target:delta+cls.target+k]
        cls.apple, cls.records = libs, records

    def pair(self, stage, target):
        row, = [r for r in self.links if (r["stage"], r["target"]) == (stage, target)]
        return row["bundle_sha256"], row["member_sha256"]

    def test_fixed_counts(self):
        self.assertEqual(len(self.links), 16)
        self.assertEqual(self.report["total"], 16556)
        self.assertEqual(self.report["linked_image_count"], 9)
        self.assertEqual(self.report["linked_images_run"], 0)
        self.assertFalse(any(self.report[k] for k in
                             ("deployment_authorized", "installation", "network", "target_execution")))
        for result in self.report["return_checks"].values():
            self.assertEqual(result["matched"], 4139)
            self.assertEqual(result["packed_sha256"],
                             "e36f3402a6b7b2c3f5d2f34176f5fcbc427285edfd4180883fb50e8e76ab5ac5")

    def test_exact_membership_only(self):
        for row in self.links:
            stage, target = row["stage"], row["target"]
            bundle, member = self.pair(stage, target)
            args = stage, target, bundle, member
            self.assertEqual(c.find(self.links, *args), row)
            with self.assertRaises(ValueError):
                c.find(self.links+[row], *args)
            with self.assertRaises(ValueError):
                c.find(self.links, stage, target, bundle, "0"*64)

    def test_history_cannot_imply_execution(self):
        for target in (c.X, c.M):
            hot, obj = self.pair("endpoint-review", target)
            old, prior = self.pair("historical-run-input", target)
            self.assertEqual(prior, obj)
            self.assertNotEqual(hot, old)
            for stage in ("historical-run-input", "device-run", "install", "publish"):
                with self.assertRaises(ValueError):
                    c.find(self.links, stage, target, hot, obj)
            with self.assertRaises(ValueError):
                c.find(self.links, "endpoint-review", target, old, prior)

    def test_approval_not_transferable(self):
        for target in (c.D, c.I):
            packet, old = self.pair("upgrade-v1-input", target)
            seven, obj = self.pair("linked-input", target)
            kit, member = self.pair("mobile-model-input", target)
            self.assertEqual(obj, old)
            leaf = self.report["mobile_objects"][target]
            self.assertEqual(len({member, leaf, old}), 3)
            for outer, inner in ((seven, obj), (kit, member), (packet, leaf), (packet, member)):
                with self.assertRaises(ValueError):
                    c.find(self.links, "upgrade-v1-input", target, outer, inner)

    def test_same_arm_body_wrong_platform(self):
        helper = c.helper("wsp-mobile-model/assets.py")
        for target, other, name, wrong in ((c.I,c.S,"ios-arm64",7), (c.S,c.I,"ios-arm64-simulator",2)):
            with self.assertRaises(ValueError):
                c.find(self.links, "mobile-model-input", other, *self.pair("mobile-model-input",target))
            with self.assertRaisesRegex(ValueError, "iOS platform"):
                helper.ios(self.apple[name], wrong, self.records)

    def test_history_cannot_be_spliced(self):
        for t in (c.D, c.I):
            up, floor, tls = [c.observation(n) for n in ("device-upgrade","device-floor","device-tls")]
            self.assertEqual(c.timelines(up, floor, tls, t)["equal_watermarks_by_sequence"],
                             [True, False, False])
            hist = floor["targets"][t]["approved_states"]
            committed = [r for r in tls["records"][t] if r["outcome"]=="committed"]
            for i in (1, 2):
                committed[i]["watermark"] = hist[i]["watermark"]
            with self.assertRaisesRegex(ValueError, "history"):
                c.timelines(up, floor, tls, t)

    def test_semantics_and_wrong_register(self):
        expected = c.model.core(self.program)
        self.assertEqual(expected, ("-",("+",("*",0,1),2),3))
        self.assertEqual(c.model.win64(self.obj), expected)
        self.assertEqual(c.model.arm64(self.body), expected)
        self.assertEqual(c.model.evaluate(expected, [0,0,0,1]), (1<<64)-1)
        bad = bytearray(self.obj)
        bad[62] = 0xd0  # mov rax,rdx
        self.assertNotEqual(c.model.win64(bad), expected)
        bad[60] = 0x90
        with self.assertRaises(ValueError):
            c.model.win64(bad)
        bad = bytearray(self.body)
        bad[2] ^= 1  # multiply x0 by x0
        self.assertNotEqual(c.model.arm64(bad), expected)
        bad[-1] ^= 1
        with self.assertRaises(ValueError):
            c.model.arm64(bad)
        wrong = deepcopy(self.program)
        wrong["functions"][0]["blocks"][0]["ops"][2]["op"] = "int.add.wrap"
        with self.assertRaisesRegex(ValueError, "Core result"):
            c.model.core(wrong)

    def test_bridge_checks(self):
        for offset in (0,10,24,35):
            bad = bytearray(self.bridge)
            bad[offset] ^= 1
            with self.assertRaises(ValueError):
                c.model.bridge(bad, self.pc, self.target)


if __name__ == "__main__":
    unittest.main()
