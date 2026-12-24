"""Pure explicit local native SSA v2 source identity and scope controls."""
import unittest
from unittest.mock import patch
from hepta.hia_core_ssa_diagnostic_v2 import SOURCE, run_local_pure_cli
from tools.generate_hia_core_ssa_diagnostic_v2 import generate_source
from hepta import hia_native_helpers as h

class LocalSsaSourceTests(unittest.TestCase):
    def test_native_v2_reproduces_while_v1_remains_exact(self):
        self.assertEqual(generate_source(), SOURCE.read_bytes())

    def test_readonly_scope_refuses_before_mapping(self):
        kwargs=dict(cli_manifest="none",cli_sha256="0"*64,helper_bundle="none",
                    helper_sha256="0"*64,core_manifest="none",core_sha256="0"*64)
        with patch("hepta.hia_core_ssa_diagnostic_v2.LocalPureSsaBinding",
                   side_effect=AssertionError("must refuse before mapping")):
            for argv in (["run","x"],["render-assembly","x","--output","y"],["verify","--help"]):
                with self.subTest(argv=argv),self.assertRaises(ValueError):
                    run_local_pure_cli(argv,**kwargs)
            with h.native_helpers_scope(),self.assertRaises(ValueError):
                run_local_pure_cli(["verify","x"],**kwargs)

