"""Pure source and fixed-profile refusal controls for distinct paired v2 route."""
import unittest
from unittest.mock import patch
from hepta.hia_assembly_eof_diagnostic_v2 import SOURCE
from hepta.hia_local_pure_parser_ssa_v2 import run_local_pure_parser_ssa_cli
from hepta import hia_native_helpers as helpers
from tools.generate_hia_assembly_eof_diagnostic_v2 import generate_source

class LocalPairedSourceTests(unittest.TestCase):
    def test_exact_original_and_v2_author_source(self):
        self.assertEqual(generate_source(),SOURCE.read_bytes())

    def test_local_action_and_profile_refuses_before_mapping(self):
        kwargs=dict(cli_manifest="none",cli_sha256="0"*64,helper_bundle="none",
                    helper_sha256="0"*64,core_manifest="none",core_sha256="0"*64,
                    parser_manifest="none",parser_sha256="0"*64)
        with patch("hepta.hia_local_pure_parser_ssa_v2.LocalPureParserSsaBinding",
                   side_effect=AssertionError("must refuse before mapping")):
            for argv in (["run","x"],["render-assembly","x","--output","y"],["verify","--help"]):
                with self.subTest(argv=argv),self.assertRaises(ValueError):
                    run_local_pure_parser_ssa_cli(argv,**kwargs)
            with self.assertRaises(ValueError):
                run_local_pure_parser_ssa_cli(["verify","x"],profile="arbitrary",**kwargs)
            with helpers.native_helpers_scope(),self.assertRaises(ValueError):
                run_local_pure_parser_ssa_cli(["verify","x"],**kwargs)
