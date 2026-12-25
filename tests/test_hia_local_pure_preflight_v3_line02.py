"""Exact versioned developer source/owner and malformed protocol checks."""
from hashlib import sha256
from unittest import TestCase
from unittest.mock import patch
from pathlib import Path
from hepta import hia_assembly_preflight_diagnostic_v3 as parser
from hepta import hia_source_line_span_v2_explicit as line
from hepta.hia_local_pure_display_cli import LocalPureDisplayBinding
from hepta.hia_local_pure_parser_ssa_v2 import LocalPureParserSsaBinding
from tools.generate_hia_native_preflight_v3_line02 import derive_line02_source,derive_v3_source

class DiagnosticVersionTests(TestCase):
    def test_sources(self):
        root=Path(__file__).resolve().parents[1]
        for module,derive in ((parser,derive_v3_source),(line,derive_line02_source)):
            self.assertEqual(sha256(module.SOURCE.read_bytes()).hexdigest(),module.SOURCE_SHA256)
            self.assertEqual(derive(root),module.SOURCE.read_bytes())
        self.assertEqual(line.MAX_SOURCE,1<<20)
    def test_protocol(self):
        valid=[(0xffffffff,3,1,4,1,0,10),(0xffffffff,3,2,0,0,0,10),
               (0xffffffff,3,3,0,0,0,10),(0xfffffffe,3,4,0,0,0,10),
               (0xfffffffe,3,5,0,1,0,10),(0xffffffff,3,6,0,2,0,10)]
        for r in valid:self.assertIsNotNone(parser._native_reason(*r))
        for r in [(0xffffffff,2,2,0,0,0,10),(0xffffffff,3,7,0,0,0,10),
                  (0xfffffffe,3,2,0,0,0,10),(0xffffffff,3,4,0,0,0,10),
                  (0xffffffff,3,2,1,0,0,10),(0xffffffff,3,2,0,1,0,10),
                  (0xfffffffe,3,5,0,0,0,10),(0xffffffff,3,6,0,12,0,10),
                  (0xffffffff,3,1,0,1,0,10),(0xffffffff,3,1,4,0,0,10),
                  (0xffffffff,3,6,0,1,1,10),(0xffffffff,3,True,0,0,0,10)]:
            with self.subTest(r=r),self.assertRaises(RuntimeError):parser._native_reason(*r)
    def test_scope_refusal(self):
        with patch('hepta.hia_local_pure_display_cli.ExplicitSourceLineSpan',side_effect=AssertionError('before mapping')),patch('hepta.hia_source_line_span_v2_explicit.ExplicitSourceLineSpanV2',side_effect=AssertionError('before mapping')):
            for version in ('3',True,1,4,None):
                with self.assertRaises(ValueError):LocalPureDisplayBinding('none','0'*64,'none','0'*64,'assembly-only',diagnostic_version=version)
        with patch('hepta.hia_local_pure_parser_ssa_v2.LocalPureSsaBinding',side_effect=AssertionError('before mapping')):
            with self.assertRaises(ValueError):LocalPureParserSsaBinding('none','0'*64,'none','0'*64,'assembly-only',_diagnostic_version=3)
    def test_default_unchanged(self):
        with patch('hepta.hia_local_pure_display_cli.ExplicitSourceLineSpan') as old,patch('hepta.hia_source_line_span_v2_explicit.ExplicitSourceLineSpanV2') as new,patch('hepta.hia_local_pure_display_cli.ExplicitPreflightReason'):
            b=LocalPureDisplayBinding('none','0'*64,'none','0'*64,'assembly-only')
            self.assertEqual(b.diagnostic_version,2);self.assertIs(b.line,old.return_value);self.assertFalse(new.called);b.close()
            b=LocalPureDisplayBinding('none','0'*64,'none','0'*64,'assembly-only',diagnostic_version=3)
            self.assertIs(b.line,new.return_value);b.close()
