"""Explicit source-display resources, mechanical decode and fail-closed scope."""
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch
from hepta import hia_diagnostics as diag,hia_native_helpers as h
from hepta.hia_source_line_span_explicit import SOURCE as LINE, SOURCE_SHA256 as LINE_SHA, RESULT as LINE_RESULT,_span,ExplicitSourceLineSpan
from hepta.hia_display_preflight_reason_explicit import SOURCE as REASON,SOURCE_SHA256 as REASON_SHA,RESULT as REASON_RESULT,_decode,ExplicitPreflightReason
from hepta.hia_local_pure_display_cli import run_local_pure_mapped_display_cli,run_local_pure_pretty_display_cli
from tools.generate_hia_source_line_span import document as line_document
from tools.generate_hia_display_preflight_reason import document as reason_document
from hepta.hia_agent_assembly import render_assembly

class LocalDisplaySourceTests(TestCase):
    def test_exact_direct_non_agent_source_resources_and_regeneration(self):
        for source,expected,author in ((LINE,LINE_SHA,line_document),(REASON,REASON_SHA,reason_document)):
            self.assertEqual(sha256(source.read_bytes()).hexdigest(),expected)
            self.assertEqual(render_assembly(author()).encode(),source.read_bytes())

    def test_closed_native_result_mechanical_fields(self):
        self.assertIsNone(_span(LINE_RESULT.pack(0,0,0,0,0),3,1))
        result=_span(LINE_RESULT.pack(1,1,0,3,4),3,1)
        self.assertEqual(result,{'kind':'source_line','line':1,'column':1,'end_line':1,'end_column':4,'byte_start':0,'byte_end':3})
        self.assertEqual(_decode(REASON_RESULT.pack(4,1,0,3,4),3),(4,1,result))
        self.assertEqual(_decode(REASON_RESULT.pack(2,0,0,0,0),3),(2,None,None))
        for wire in (b'',LINE_RESULT.pack(0,1,0,0,0),LINE_RESULT.pack(2,1,0,3,4),LINE_RESULT.pack(1,2,0,3,4),LINE_RESULT.pack(1,1,3,0,1),LINE_RESULT.pack(1,1,0,4,5),LINE_RESULT.pack(1,1,0,3,5)):
            with self.assertRaises(ValueError):_span(wire,3,1)
        for wire in (b'',REASON_RESULT.pack(6,0,0,0,0),REASON_RESULT.pack(1,1,0,0,0),REASON_RESULT.pack(4,0,0,3,4),REASON_RESULT.pack(5,1,3,0,1)):
            with self.assertRaises(ValueError):_decode(wire,3)

    def test_ordinary_line_and_unselected_display_unchanged(self):
        self.assertEqual(diag._local_display_owner(),(None,None))
        self.assertEqual(diag._line_span(b'\xff\nA\r\n',2),
            {'kind':'source_line','line':2,'column':1,'end_line':2,'end_column':2,'byte_start':2,'byte_end':3})

    def test_invalid_readonly_routes_refuse_before_mapping(self):
        base=dict(cli_manifest='none',cli_sha256='0'*64,helper_bundle='none',helper_sha256='0'*64,
                  core_manifest='none',core_sha256='0'*64,parser_manifest='none',parser_sha256='0'*64,
                  identity_manifest='none',identity_sha256='0'*64,diagnostic_manifest='none',diagnostic_sha256='0'*64,
                  line_manifest='none',line_sha256='0'*64,reason_manifest='none',reason_sha256='0'*64)
        pretty=dict(base,pretty_manifest='none',pretty_sha256='0'*64,canonical_manifest='none',canonical_sha256='0'*64)
        with patch('hepta.hia_local_pure_display_cli.LocalPureDisplayBinding',side_effect=AssertionError('must refuse before mapping')):
            for fn,kw in ((run_local_pure_mapped_display_cli,base),(run_local_pure_pretty_display_cli,pretty)):
                for argv in (['build','x'],['run','x'],['verify','--help'],['render-assembly','x','--output','y']):
                    with self.assertRaises(ValueError):fn(argv,**kw)
                with self.assertRaises(ValueError):fn(['verify','x'],**kw,profile='unknown')

    def test_wrong_digest_refuses_before_native_mapping(self):
        with TemporaryDirectory() as tmp:
            p=Path(tmp)/'manifest.json';p.write_text('{}')
            with patch('hepta.hia_json_preflight_native.NativeHiaJsonImage',side_effect=AssertionError('must refuse before mapping')):
                for cls in (ExplicitSourceLineSpan,ExplicitPreflightReason):
                    with self.assertRaises(ValueError):cls(str(p),'0'*64)
