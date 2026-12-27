"""Controls for the reviewed device package. Altered code is never linked or simulated."""
from io import BytesIO
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
from zipfile import ZipFile

sys.path.insert(0,str(Path(__file__).resolve().parent))
import ios_weighted as m


def changed(raw, at, mask=1):
    return raw[:at]+bytes([raw[at]^mask])+raw[at+1:]


class Controls(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.obj, cls.rows = m.inputs()
        cls.lib = m.archive(cls.obj)
        cls.probe, _ = m.caller.emit()
        cls.image = m.link(cls.lib,cls.probe)
        cls.rx = m.inspect_link(cls.image,cls.obj)

    def test_identity(self):
        rep = json.loads((m.HERE/"observed.json").read_bytes())
        self.assertEqual(rep["archive_sha256"],m.digest(self.lib))
        self.assertEqual(m.check_archive(self.lib),self.obj)
        self.assertEqual(self.rx[32:],m.subject(self.obj,"ios"))
        self.assertEqual(rep["unsigned_link_sha256"],m.digest(self.image))
        self.assertEqual(rep["emulation"]["packed_sha256"],m.ROWS)
        self.assertEqual(rep["emulation"]["matched"],len(self.rows))
        self.assertFalse(rep["device_execution"] or rep["simulator_execution"])
        other = json.loads((m.HERE/"with-simulator.json").read_bytes())
        sim = other.pop("separate_simulator_input")
        self.assertEqual(sim["platform_id"],7)
        self.assertEqual(sim["object_sha256"],m.TARGETS["ios-simulator"][2])
        self.assertEqual(sim["archive_sha256"],m.SIM_ARCHIVE)
        self.assertTrue(sim["link_equals_mixed_input_control"])
        self.assertIsNone(rep.pop("separate_simulator_input"))
        self.assertEqual(other,rep)

    def test_same_code_wrong_platform(self):
        with ZipFile(BytesIO((m.SIX/"weighted-five.zip").read_bytes())) as z:
            mac = z.read("arm64-apple-macos13.o")
        self.assertEqual(m.subject(mac,"macos"),m.subject(self.obj,"ios"))
        with self.assertRaisesRegex(ValueError,"platform"):
            m.archive(mac)
        with self.assertRaisesRegex(ValueError,"platform"):
            m.check_archive(self.lib,"ios-simulator")
        with self.assertRaisesRegex(ValueError,"platform"):
            m.target(self.image,6,"ios-simulator")
        with self.assertRaisesRegex(ValueError,"platform"):
            m.subject(changed(self.obj,194),"ios")

    def test_index_and_member(self):
        for i in (8+60,8+72+8,8+72+16):
            with self.assertRaisesRegex(ValueError,"index"):
                m.check_archive(changed(self.lib,i))
        with self.assertRaisesRegex(ValueError,"archive size"):
            m.check_archive(self.lib[:-1])
        with self.assertRaisesRegex(ValueError,"section"):
            m.subject(changed(self.obj,504+1),"ios")
        with self.assertRaisesRegex(ValueError,"object"):
            m.subject(changed(self.obj,320),"ios")

    def test_c_header_abi(self):
        self.assertTrue(m.caller.syntax(m.caller.DEVICE))
        for bad in (m.caller.SIM,"arm64-apple-macos13","arm64-apple-ios15.0.0"):
            self.assertFalse(m.caller.syntax(bad))
        with TemporaryDirectory() as temp:
            work = Path(temp)
            (work/"Probe.c").write_bytes((m.HERE/"Probe.c").read_bytes())
            (work/"HIAWeighted.h").write_text((m.HERE/"HIAWeighted.h").read_text().replace(
                "HIAUInt64 charge","unsigned int charge"))
            self.assertFalse(m.caller.syntax(m.caller.DEVICE,work))

    def test_caller_relocation(self):
        for off in (312+8,336,340):
            with patch("ios_weighted.subprocess.run",side_effect=AssertionError("linker reached")):
                with self.assertRaisesRegex(ValueError,"BRANCH26"):
                    m.link(self.lib,changed(self.probe,off))

    def test_rx_and_signature(self):
        with self.assertRaisesRegex(ValueError,"permissions"):
            m.inspect_link(changed(self.image,32+60,2),self.obj)
        for i in (16384+8,16384+20,16384+32):
            with self.assertRaisesRegex(ValueError,"linked call"):
                m.inspect_link(changed(self.image,i),self.obj)
        at = dict(m.commands(self.image,6))[0x1b]
        with self.assertRaisesRegex(ValueError,"signature"):
            m.inspect_link(changed(self.image,at,0x1b^0x1d),self.obj)


if __name__ == "__main__":
    unittest.main()
