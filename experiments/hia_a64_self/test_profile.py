"""Historical export checks for the independent Core admission and successor oracle."""
from pathlib import Path
import sys
import unittest

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parents[1])]

from packet import admit
import author
from oracle import reference
from hepta.hia_agent_assembly import assemble_program, HIAAssemblyRejected
from device import Case, observe
from struct import pack


class Profile(unittest.TestCase):
    def test_unsupported_core_operations(self):
        raw = author.source(text="""
def f(s:readbuf, o:mutbuf, w:mutbuf) -> u32:
    return length(s) + length(o)
""")
        changed = raw.replace(b"int.add.wrap", b"int.add.checked")
        self.assertNotEqual(raw, changed)
        assemble_program(changed)
        with self.assertRaises(ValueError):
            admit(changed)

    def test_semantic_gate(self):
        raw = (HERE/"compiler.hepta").read_bytes()
        forged = raw.replace(b"buffer.len(v0)", b"buffer.len(v999)", 1)
        self.assertNotEqual(raw, forged)
        with self.assertRaises(HIAAssemblyRejected):
            admit(forged)

    def test_distinct_images(self):
        images = set()
        for changed in (False, True):
            unit = admit(author.source(edited=changed))
            for producer in (False, True):
                images.add(reference(unit, edited=producer))
        self.assertEqual(len(images), 4)

    def test_public_signature(self):
        candidate = (HERE/"compiler.hepta").read_bytes().replace(b"v0:readbuf", b"v0:mutbuf")
        with self.assertRaises(ValueError):
            admit(candidate)

    def test_stream_cannot_repair_different_bytes(self):
        test = Case("whole", b"src", b"abc")
        data = b"code"+pack("<QQQ", 3, 100, 0)+b"abc"+b"code"
        self.assertEqual(observe([test], b"code", data, 0)[1]["whole"], b"abc")
        for changed in (data[:-1], data.replace(b"abc", b"abd"), b"x"+data, data+b"code"):
            with self.assertRaises(ValueError):
                observe([test], b"code", changed, 0)


if __name__ == "__main__":
    unittest.main()
