"""Source-only closed profile and graph field bridge; actual proof separate."""
import unittest,struct
from pathlib import Path
from hashlib import sha256
from unittest.mock import patch
from hepta.hia_json_graph_native import graph_records,SOURCE,SOURCE_SHA256
from hepta.hia_local_pure_graph_cli import run_local_pure_graph_cli,selected_graph_wire,LocalPureGraphBinding,_LOCAL_PURE_GRAPH_V1
from tools.generate_hia_json_graph_records import document
from hepta.hia_agent_assembly import render_assembly

class LocalGraphTests(unittest.TestCase):
    def test_exact_author(self):
        raw=SOURCE.read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),SOURCE_SHA256)
        self.assertEqual(raw,render_assembly(document()).encode())
    def test_neutral_records(self):
        with patch('json.JSONEncoder.iterencode',side_effect=AssertionError),patch('json.dumps',side_effect=AssertionError):
            self.assertEqual(graph_records({"x":(-256,True,None)}),b'\x07\x08\x01\0\0\0x\x06\x04\x01\x02\0\0\0\x01\0\x03\x01\x09\x0a')
            for x in (0.5,{1:'x'},object(),1<<4096):
                with self.assertRaises((ValueError,OverflowError)):graph_records(x)
    def test_scope_refusal(self):
        self.assertIsNone(selected_graph_wire(None,{}))
        token=_LOCAL_PURE_GRAPH_V1.set(object())
        try:
            with self.assertRaises(ValueError):selected_graph_wire(None,{})
        finally:_LOCAL_PURE_GRAPH_V1.reset(token)
        for args in (['run','x'],['verify','--help'],['render-assembly','x','--output','y']):
            with patch.object(LocalPureGraphBinding,'__init__',side_effect=AssertionError),self.assertRaises(ValueError):
                run_local_pure_graph_cli(args,**{name:'invalid' for name in ('cli_manifest','cli_sha256','helper_bundle','helper_sha256','core_manifest','core_sha256','parser_manifest','parser_sha256','identity_manifest','identity_sha256','diagnostic_manifest','diagnostic_sha256','pretty_manifest','pretty_sha256','canonical_manifest','canonical_sha256','graph_manifest','graph_sha256')})
