"""Offline controls for the fixed link and results. Does not load or execute native code."""
import ast
import json
from pathlib import Path
import runpy
import struct
import unittest

HERE = Path(__file__).resolve().parent
SIX = HERE.parent / "six-targets"
if not SIX.is_dir():
    SIX = HERE.parent / "release-evidence" / "six-targets"
api = runpy.run_path(str(HERE / "replay_linux.py"))
compare = runpy.run_path(str(HERE / "compare.py"))
check = compare["check"]


def changed(data, at):
    return data[:at]+bytes([data[at]^1])+data[at+1:]


class TestFleet(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.bundle = (SIX / "weighted-five.zip").read_bytes()
        cls.obj = api["subject"](cls.bundle)
        cls.image = api["fixed_link"](cls.obj)
        cls.mac = (HERE.parent / "weighted-macos" / "observed.json").read_bytes()
        cls.linux = (HERE / "receipts" / "linux-1.json").read_bytes()

    def test_syntax(self):
        for name in ("replay_linux.py", "compare.py"):
            ast.parse((HERE / name).read_text(), feature_version=9)

    def test_independent_rows(self):
        six = json.loads((SIX / "six.json").read_bytes())
        actual = []
        def oracle(x,g,b,c):
            r = (x*g+b-c) & (2**64-1)
            actual.append(dict(arguments=[x,g,b,c], result=r))
            return r
        self.assertEqual(api["trials"](oracle)["packed_sha256"], api["PACKED"])
        self.assertEqual(actual[:43], six["five_target_emulation"]["matched_cases"])
        self.assertEqual(len(actual), 4141)
        self.assertEqual(six["targets"][api["TARGET"]]["sha256"], api["OBJECT"])
        with self.assertRaisesRegex(ValueError, "result mismatch"):
            api["trials"](lambda x,g,b,c: (x*g+c-b) % 2**64)

    def test_reject_unreviewed_bytes(self):
        for bad in (self.bundle+b"\n", self.bundle[:-1], self.obj):
            with self.assertRaisesRegex(ValueError, "fixed ZIP"):
                api["subject"](bad)
        for at in (64, 0x158, 0x170, 0x188, 0x200):
            with self.assertRaisesRegex(ValueError, "object identity"):
                api["fixed_link"](changed(self.obj, at))
        for at in (0, 0x260, 4096, 4128, 0x2ff8):
            with self.assertRaisesRegex(ValueError, "only the reviewed link"):
                api["execute"](changed(self.image, at))

    def test_relocations_and_permissions(self):
        a = self.image
        body = bytearray(a[4128:4405])
        for at, target in ((184,0x1010), (264,0x1020)):
            self.assertEqual(body[at-1], 232)
            self.assertEqual(4128+at+4+struct.unpack_from("<i",body,at)[0], target)
            body[at:at+4] = bytes(4)
        self.assertEqual(body, self.obj[64:341])
        self.assertEqual(struct.unpack_from("<QQq",a,0x260), (0x2ff8,0x100000007,0))
        ph = [struct.unpack_from("<II6Q",a,64+i*56) for i in range(7)]
        self.assertEqual([(p[0],p[1]) for p in ph],
                         [(1,4),(1,5),(1,4),(1,6),(2,6),(0x6474e551,6),(0x6474e552,4)])
        self.assertEqual(ph[1][2:7], (4096,4096,4096,309,309))
        self.assertEqual(ph[3][2:7],ph[-1][2:7])  # all writable bytes covered by RELRO

    def test_both_targets_required(self):
        for raw in (self.mac, self.linux):
            with self.assertRaises(ValueError):
                check([raw,raw])
        pair = check([self.linux,self.mac])
        self.assertEqual(pair["packed_sha256"], api["PACKED"])
        self.assertFalse(pair["distinct_devices_verified"])
        self.assertFalse(pair["network_test"])

    def test_observed(self):
        r = compare["observed"]()
        self.assertEqual(r, json.loads((HERE / "observed.json").read_bytes()))
        self.assertEqual(r["receipts_by_target"], {"arm64-apple-macos13": 2, api["TARGET"]: 5})
        self.assertEqual((r["matched_across_receipts"], r["extra_control_calls"]), (28973,14))
        self.assertEqual((r["configured_slots"], r["distinct_receipt_contents"]), (7,3))
        self.assertTrue(r["includes_prior_mac_receipt_once"])

    def test_mismatch(self):
        for name, val in (("verified_zip_sha256", "0"*64), ("native_execution", False),
                          ("ok", 1), ("additional", 1)):
            doc = json.loads(self.mac)
            doc[name] = val
            with self.assertRaises(ValueError):
                check([json.dumps(doc), self.linux])
        for name, val in (("packed_sha256", "0"*64), ("matched", 4138), ("sealed", False),
                          ("resolved_import", "unknown"), ("extra_controls", [35,49])):
            doc = json.loads(self.linux)
            doc["execution"][name] = val
            with self.assertRaises(ValueError):
                check([self.mac, json.dumps(doc)])
        with self.assertRaises(ValueError):
            check([self.mac, b'{"ok":true,'+self.linux[1:]])


if __name__ == "__main__":
    unittest.main()
