"""Explicit mapped local source scope: source custody and fail-closed selection."""
import hashlib
import unittest
from unittest.mock import patch
from hepta import hia_source_map as sm, hia_native_helpers as helpers
from hepta.hia_local_pure_mapped_cli import run_local_pure_mapped_cli
from hepta.hia_producer_scope_state import LOCAL_PURE_MAPPED_SOURCE_V1
from hepta.hia_source_map_identity_native import SOURCE as IDENTITY_SOURCE
from hepta.hia_source_diagnostic_selection_native import SOURCE as DIAGNOSTIC_SOURCE

class LocalMappedSourceTests(unittest.TestCase):
    def test_exact_existing_native_sources(self):
        self.assertEqual(hashlib.sha256(IDENTITY_SOURCE.read_bytes()).hexdigest(),
                         "23e71febf00925d1fc0ecc1452c56194734a4abbded4b3573982a4c86757f203")
        self.assertEqual(hashlib.sha256(DIAGNOSTIC_SOURCE.read_bytes()).hexdigest(),
                         "26ef73df7e39102035367085bfb49e26880037824ced9f334c58e1a9c0c68d40")
        self.assertEqual(sm._source_name("name"),"name")

    def test_local_readonly_scope_refuses_before_mapping(self):
        kwargs=dict(cli_manifest="none",cli_sha256="0"*64,helper_bundle="none",helper_sha256="0"*64,
                    core_manifest="none",core_sha256="0"*64,parser_manifest="none",parser_sha256="0"*64,
                    identity_manifest="none",identity_sha256="0"*64,
                    diagnostic_manifest="none",diagnostic_sha256="0"*64)
        with patch("hepta.hia_local_pure_mapped_cli.LocalPureMappedSourceBinding",
                   side_effect=AssertionError("must refuse before mapping")):
            for argv in (["run","x"],["render-assembly","x","--output","y"],["verify","--help"]):
                with self.subTest(argv=argv),self.assertRaises(ValueError):
                    run_local_pure_mapped_cli(argv,**kwargs)
            with self.assertRaises(ValueError):
                run_local_pure_mapped_cli(["verify","x"],profile="anything",**kwargs)
            with helpers.native_helpers_scope(),self.assertRaises(ValueError):
                run_local_pure_mapped_cli(["verify","x"],**kwargs)
        token=LOCAL_PURE_MAPPED_SOURCE_V1.set(object())
        try:
            with self.assertRaises(ValueError):sm._source_name("name")
        finally:LOCAL_PURE_MAPPED_SOURCE_V1.reset(token)
