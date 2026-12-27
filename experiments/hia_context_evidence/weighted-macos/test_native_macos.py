"""Offline controls. No link, load, network or invocation of native code."""
import ast
import base64
from io import BytesIO
import json
from pathlib import Path
import runpy
import struct
import unittest
from zipfile import ZipFile

HERE = Path(__file__).resolve().parent
SCRIPT = HERE / "native_macos.py"
SIX = HERE.parent / "six-targets"
if not SIX.is_dir():
    SIX = HERE.parent / "release-evidence" / "six-targets"
api = runpy.run_path(str(SCRIPT))


def layout(body):
    """A synthetic partial structure solely for the symbol parser."""
    seg = struct.pack("<II16s4Q4I", 0x19, 152, b"__TEXT", 0x100000000,
                      16384, 0, 512, 5, 5, 1, 0)
    text = struct.pack("<16s16sQQ8I", b"__text", b"__TEXT", 0x100000100,
                       164, 256, 4, 0, 0, 0x80000400, 0, 0, 0)
    load = seg + text + struct.pack("<6I", 0x32, 24, 1, 13 << 16, 0, 0)
    load += struct.pack("<6I", 2, 24, 512, 1, 528, 11)
    hdr = struct.pack("<8I", 0xfeedfacf, 0x100000c, 0, 2, 3, len(load), 0, 0)
    symbol = struct.pack("<IBBHQ", 1, 15, 1, 0, 0x100000100)
    return (hdr + load).ljust(256, b"\0") + body.ljust(256, b"\0") + symbol + b"\0_weighted\0"


class TestMac(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.bundle = (SIX / "weighted-five.zip").read_bytes()
        cls.obj, _ = api["subject"](cls.bundle)
        cls.rows = api["cases"]()
        cls.values = tuple((x*g + b - c) % 2**64 for x, g, b, c in cls.rows)

    def test_python39_syntax(self):
        ast.parse(SCRIPT.read_text(), feature_version=9)

    def test_transport_and_identity(self):
        self.assertEqual(api["subject"](self.bundle), (self.obj, True))
        for data in (self.obj, base64.b64encode(self.obj), base64.b64encode(self.obj)+b"\n"):
            self.assertEqual(api["subject"](data), (self.obj, False))
        with ZipFile(BytesIO(self.bundle)) as z:
            self.assertEqual((SIX / "weighted.hepta").read_bytes(), z.read("source.hepta"))
            ios = z.read("arm64-apple-ios16.o")
            self.assertEqual(ios[320:484], self.obj[320:484])
        for data in (ios, self.bundle+b"\n", self.obj[1:], self.obj[:320]+bytes(195),
                     b"?"*688, base64.b64encode(ios)):
            with self.assertRaises(ValueError):
                api["subject"](data)

    def test_independent_cases(self):
        six = json.loads((SIX / "six.json").read_bytes())
        self.assertEqual(six["targets"][api["TARGET"]]["sha256"], api["OBJ"])
        matched = six["five_target_emulation"]["matched_cases"]
        self.assertEqual([tuple(r["arguments"]) for r in matched], self.rows[:43])
        self.assertEqual(tuple(r["result"] for r in matched), self.values[:43])
        self.assertEqual(api["compare"](self.rows, self.values), api["PACKED"])

    def test_wrong_output_or_order(self):
        for values in (self.values[:-1], (1,)+self.values[1:],
                       self.values[:-2]+(35, 49), self.values[:-2]+(49, 49)):
            with self.assertRaises(ValueError):
                api["compare"](self.rows, values)
        rows = self.rows[:]
        rows[0], rows[1] = rows[1], rows[0]
        with self.assertRaisesRegex(ValueError, "row digest"):
            api["compare"](rows, self.values[1::-1]+self.values[2:])

    def test_saved_native_observation(self):
        self.assertEqual(api["digest"](SCRIPT.read_bytes()),
                         "7892840b3583e27c49017e0f292952a71297a9ba98710a8b85990daaebe1666a")
        r = json.loads((HERE / "observed.json").read_bytes())
        self.assertIs(r["ok"], True)
        self.assertIs(r["native_execution"], True)
        for key, pin in (("source", "SOURCE"), ("core", "CORE"), ("object", "OBJ"),
                         ("verified_zip", "ZIP"), ("text", "TEXT"), ("expected_rows", "PACKED")):
            self.assertEqual(r[key + "_sha256"], api[pin])
        e = r["execution"]
        self.assertIs(e["rx_text_verified"], True)
        self.assertEqual(e["link_args"], api["LINK"])
        self.assertEqual(e["caller_sha256"], api["digest"](api["CALLER"]))
        self.assertEqual(e["live_before_after_sha256"], api["TEXT"])
        self.assertEqual(e["packed_sha256"], api["compare"](self.rows, self.values))
        self.assertEqual((e["matched"], e["distinct"], e["extra_controls"]), (4139, 4128, [49, 35]))

    def test_linked_identity(self):
        image = layout(self.obj[320:484])
        self.assertEqual(api["linked_offset"](image), 256)
        # Wrong CPU, W+X, wrong platform, body, symbol offset and symbol name.
        for offset in (4, 92, 192, 260, 520, 530):
            changed = bytearray(image)
            changed[offset] ^= 2
            with self.assertRaises(ValueError):
                api["linked_offset"](changed)


if __name__ == "__main__":
    unittest.main()
