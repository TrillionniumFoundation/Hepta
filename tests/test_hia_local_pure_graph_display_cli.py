"""Closed additive graph/display composition and exact companion identity."""
import unittest
from unittest.mock import patch
from hepta.hia_local_pure_graph_display_cli import run_local_pure_graph_display_cli
from hepta.hia_local_pure_graph_cli import LocalPureGraphBinding,_LOCAL_PURE_GRAPH_V1
from hepta.hia_local_pure_pretty_cli import LocalPurePrettyBinding
from hepta.hia_local_pure_mapped_cli import LocalPureMappedSourceBinding
from hepta.hia_local_pure_display_cli import LocalPureDisplayBinding
from hepta.hia_producer_scope_state import LOCAL_PURE_PRETTY_JSON_V1,LOCAL_PURE_MAPPED_SOURCE_V1

class LocalGraphDisplaySourceTests(unittest.TestCase):
    @staticmethod
    def kwargs():
        return {k:'invalid' for k in ('cli_manifest','cli_sha256','helper_bundle','helper_sha256','core_manifest','core_sha256',
            'parser_manifest','parser_sha256','identity_manifest','identity_sha256','diagnostic_manifest','diagnostic_sha256',
            'pretty_manifest','pretty_sha256','canonical_manifest','canonical_sha256','graph_manifest','graph_sha256',
            'line_manifest','line_sha256','reason_manifest','reason_sha256')}

    def test_closed_profile_before_binding(self):
        with patch('hepta.hia_local_pure_graph_display_cli._binding',side_effect=AssertionError('must refuse before mapping')):
            for argv in (['run','x'],['verify','--help'],['render-assembly','x','--output','y']):
                with self.assertRaises(ValueError):run_local_pure_graph_display_cli(argv,**self.kwargs())
            with self.assertRaises(ValueError):run_local_pure_graph_display_cli(['verify','x'],profile='unknown',**self.kwargs())

    def test_same_mapped_display_identity_required(self):
        g=object.__new__(LocalPureGraphBinding)
        p=object.__new__(LocalPurePrettyBinding)
        m=object.__new__(LocalPureMappedSourceBinding)
        display=object.__new__(LocalPureDisplayBinding)
        g.profile=p.profile='assembly-only';g.pretty=None;g.display_companion=display
        m.display_companion=object()
        graph_token=_LOCAL_PURE_GRAPH_V1.set(g);pretty_token=LOCAL_PURE_PRETTY_JSON_V1.set(p)
        mapped_token=LOCAL_PURE_MAPPED_SOURCE_V1.set(m)
        try:
            with patch.object(LocalPureGraphBinding,'check_files'),patch.object(LocalPurePrettyBinding,'check'),patch.object(LocalPureDisplayBinding,'check') as check:
                with self.assertRaises(ValueError):g.check(p)
                check.assert_not_called()
                m.display_companion=display
                g.check(p);check.assert_called_once_with(m)
        finally:
            LOCAL_PURE_MAPPED_SOURCE_V1.reset(mapped_token);LOCAL_PURE_PRETTY_JSON_V1.reset(pretty_token);_LOCAL_PURE_GRAPH_V1.reset(graph_token)

    def test_single_delegation_and_finally_close(self):
        manifest=self.kwargs()
        with patch('hepta.hia_local_pure_graph_display_cli._validate_graph_invocation') as validate,patch('hepta.hia_local_pure_graph_display_cli._binding') as binding,patch('hepta.hia_local_pure_graph_display_cli.run_local_pure_graph_cli',side_effect=ValueError('selected refusal')) as graph:
            with self.assertRaisesRegex(ValueError,'selected refusal'):
                run_local_pure_graph_display_cli(['verify','x'],**manifest)
            validate.assert_called_once_with(['verify','x'],'assembly-only','invalid','invalid')
            binding.assert_called_once_with(['verify','x'],'assembly-only','invalid','invalid','invalid','invalid')
            graph.assert_called_once()
            self.assertIs(graph.call_args.kwargs['_display_companion'],binding.return_value)
            binding.return_value.close.assert_called_once_with()
