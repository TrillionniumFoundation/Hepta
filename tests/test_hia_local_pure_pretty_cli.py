"""Source identity and pure host graph/scope refusal checks for local pretty."""
import unittest
from unittest.mock import patch
from hepta.hia_json_pretty_native import SOURCE
from hepta.hia_local_pure_pretty_cli import run_local_pure_pretty_cli,_compact_graph_wire
from hepta import hia_native_helpers as h
from tools.generate_hia_json_pretty_transport import generate_source

class LocalPrettySourceTests(unittest.TestCase):
    def test_exact_native_pretty_source(self):
        self.assertEqual(generate_source(),SOURCE.read_bytes())

    def test_host_graph_bridge_is_compact_and_closed(self):
        self.assertEqual(_compact_graph_wire({"z":[1,True,None],"a":"😀"}),'{"z":[1,true,null],"a":"😀"}'.encode())
        bad=[1.5,{"x":float("nan")},{1:"x"},object()]
        cycle=[];cycle.append(cycle);bad.append(cycle)
        for value in bad:
            with self.assertRaises((ValueError,OverflowError)):
                _compact_graph_wire(value)

    def test_local_scope_refuses_before_mapping(self):
        kwargs=dict(cli_manifest="none",cli_sha256="0"*64,helper_bundle="none",helper_sha256="0"*64,
                    core_manifest="none",core_sha256="0"*64,parser_manifest="none",parser_sha256="0"*64,
                    identity_manifest="none",identity_sha256="0"*64,diagnostic_manifest="none",diagnostic_sha256="0"*64,
                    pretty_manifest="none",pretty_sha256="0"*64,canonical_manifest="none",canonical_sha256="0"*64)
        with patch("hepta.hia_local_pure_pretty_cli.LocalPurePrettyBinding",
                   side_effect=AssertionError("must refuse before mapping")):
            for argv in (["run","x"],["render-assembly","x","--output","y"],["verify","--help"]):
                with self.subTest(argv=argv),self.assertRaises(ValueError):
                    run_local_pure_pretty_cli(argv,**kwargs)
            with self.assertRaises(ValueError):
                run_local_pure_pretty_cli(["verify","x"],profile="anything",**kwargs)
            with h.native_helpers_scope(),self.assertRaises(ValueError):
                run_local_pure_pretty_cli(["verify","x"],**kwargs)
