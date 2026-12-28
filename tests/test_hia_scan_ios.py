"""The iOS device ABI is a distinct, explicit selection."""
from dataclasses import replace
import json
from pathlib import Path
from struct import unpack_from
import tempfile
import unittest
from unittest.mock import patch

from hepta.hia_scan_ios import emit_ios_object, publish_ios_object, IOS
from hepta.hia_scan_aarch64 import ANDROID, MACOS, emit_scan_object
from tests.test_hia_scan_aarch64 import source, EXPORTS


class IOSObjectTests(unittest.TestCase):
    def test_code_and_platform(self):
        p = source()
        ios = emit_ios_object(p, foreign_buffer_exports=EXPORTS)
        receipt = json.loads(ios.manifest)
        self.assertEqual(receipt["target"], IOS)
        self.assertFalse(receipt["simulator"] or receipt["native_execution_qualified"])
        self.assertEqual(unpack_from("<6I", ios.data, 184), (50, 24, 2, 16 << 16, 0, 0))
        for machine in (ANDROID, MACOS):
            other = emit_scan_object(p, target=machine, foreign_buffer_exports=EXPORTS)
            self.assertEqual(other.functions, ios.functions)
            self.assertNotEqual(other.data, ios.data)

    def test_publication(self):
        p = source()
        opts = dict(foreign_buffer_exports=EXPORTS)
        img = emit_ios_object(p, **opts)
        with tempfile.TemporaryDirectory() as d:
            path = Path(d).resolve() / "probe.o"
            for changed in (replace(img, data=img.data[:-1]), replace(img, manifest=b"{}"),
                            replace(img, functions=img.functions[:1]),
                            emit_scan_object(p, target=MACOS, **opts)):
                with self.assertRaises(ValueError):
                    publish_ios_object(changed, program=p, output=path, **opts)
                self.assertFalse(path.exists())
            self.assertEqual(publish_ios_object(img, program=p, output=path, **opts), json.loads(img.manifest))
            with self.assertRaises((ValueError, OSError)):
                publish_ios_object(img, program=p, output=path, **opts)
            self.assertEqual(path.read_bytes(), img.data)

    def test_wrong_platform_and_source_drift(self):
        p = source()
        with patch("hepta.hia_scan_ios.write_macho_object", return_value=b"bad"):
            with self.assertRaises(ValueError):
                emit_ios_object(p, foreign_buffer_exports=EXPORTS)
        with patch("hepta.hia_scan_ios.identity", side_effect=["1", "2"]):
            with self.assertRaises(ValueError):
                emit_ios_object(p, foreign_buffer_exports=EXPORTS)
        with self.assertRaises(ValueError):
            emit_ios_object(p, foreign_buffer_exports=EXPORTS[:1])


if __name__ == "__main__":
    unittest.main()
