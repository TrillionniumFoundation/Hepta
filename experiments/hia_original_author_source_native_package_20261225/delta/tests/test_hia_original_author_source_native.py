"""Pure package resource and closed-selection guard controls; full native proof in tools."""
import hashlib
import unittest
from pathlib import Path
from hepta.hia_original_author_pins import PINS
from hepta.hia_original_author_source_native import _admit, SOURCE_SHA256

class OriginalAuthorSelectionTests(unittest.TestCase):
    def test_exact_direct_source_pins(self):
        pkg=Path(__import__('hepta').__file__).parent
        self.assertEqual(len(PINS),5)
        for source,ss,cs,image,ims in PINS.values():
            self.assertEqual(hashlib.sha256((pkg/source).read_bytes()).hexdigest(),ss)
            self.assertEqual(len(cs),64);self.assertEqual(len(ims),64)
            self.assertTrue(image.endswith('.image.bin'))
        self.assertEqual(len(SOURCE_SHA256),64)

    def test_missing_and_malformed_manifest_digest_refuse(self):
        for key in PINS:
            for digest in ('',None,'X'*64,'0'*63):
                with self.assertRaisesRegex(ValueError,'manifest SHA256'):
                    _admit(key,'missing',digest)
