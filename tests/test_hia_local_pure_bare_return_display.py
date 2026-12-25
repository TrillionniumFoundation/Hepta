"""Direct bare-return resource and explicit selected display/graph guards."""
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch
from hepta.hia_agent_assembly import render_assembly
from hepta.hia_bare_return_reason_explicit import SOURCE,SOURCE_SHA256,ExplicitBareReturnReason
from hepta.hia_local_pure_display_cli import LocalPureDisplayBinding,run_local_pure_mapped_display_cli,run_local_pure_pretty_display_cli
from hepta.hia_local_pure_graph_display_cli import run_local_pure_graph_display_cli
from tools.generate_hia_display_bare_return_reason import document

class LocalBareReturnSourceTests(TestCase):
    def test_exact_direct_native_resource_and_reproduction(self):
        self.assertEqual(sha256(SOURCE.read_bytes()).hexdigest(),SOURCE_SHA256)
        self.assertEqual(render_assembly(document()).encode(),SOURCE.read_bytes())

    def test_explicit_grammar_pair_refuses_before_any_native_mapping(self):
        with patch('hepta.hia_local_pure_display_cli.ExplicitSourceLineSpan',side_effect=AssertionError('must refuse before mapping')):
            for kwargs in ({'grammar_manifest':'none'},{'grammar_sha256':'0'*64}):
                with self.assertRaises(ValueError):
                    LocalPureDisplayBinding('none','0'*64,'none','0'*64,'assembly-only',**kwargs)

    def test_prior_display_binding_has_no_grammar_default(self):
        with patch('hepta.hia_local_pure_display_cli.ExplicitSourceLineSpan'),patch('hepta.hia_local_pure_display_cli.ExplicitPreflightReason'),patch('hepta.hia_bare_return_reason_explicit.ExplicitBareReturnReason',side_effect=AssertionError('must not select default grammar')):
            binding=LocalPureDisplayBinding('none','0'*64,'none','0'*64,'assembly-only')
            self.assertIsNone(binding.grammar)
            binding.close()

    def test_wrong_grammar_manifest_digest_before_mapping(self):
        with TemporaryDirectory() as tmp:
            p=Path(tmp)/'m.json';p.write_text('{}')
            with patch('hepta.hia_json_preflight_native.NativeHiaJsonImage',side_effect=AssertionError('must refuse before mapping')):
                with self.assertRaises(ValueError):ExplicitBareReturnReason(str(p),'0'*64)

    def test_bad_readonly_routes_refuse_before_mapping_even_grammar_selected(self):
        common=dict(cli_manifest='none',cli_sha256='0'*64,helper_bundle='none',helper_sha256='0'*64,
           core_manifest='none',core_sha256='0'*64,parser_manifest='none',parser_sha256='0'*64,
           identity_manifest='none',identity_sha256='0'*64,diagnostic_manifest='none',diagnostic_sha256='0'*64,
           line_manifest='none',line_sha256='0'*64,reason_manifest='none',reason_sha256='0'*64,
           grammar_manifest='none',grammar_sha256='0'*64)
        pretty=dict(common,pretty_manifest='none',pretty_sha256='0'*64,canonical_manifest='none',canonical_sha256='0'*64)
        graph=dict(pretty,graph_manifest='none',graph_sha256='0'*64)
        with patch('hepta.hia_local_pure_display_cli.LocalPureDisplayBinding',side_effect=AssertionError('must refuse before mapping')):
            for fn,k in ((run_local_pure_mapped_display_cli,common),(run_local_pure_pretty_display_cli,pretty),(run_local_pure_graph_display_cli,graph)):
                for argv in (['build','x'],['run','x'],['verify','--help'],['render-assembly','x','--output','y']):
                    with self.assertRaises(ValueError):fn(argv,**k)
