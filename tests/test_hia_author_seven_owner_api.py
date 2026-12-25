"""Ordinary author default and explicit seven-owner selection boundary."""
from inspect import signature, Parameter
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch
from tools import generate_hia_selfhost as gen

ROLES=('totality','memo','expression','join','liveness','forward','fold')


class SevenOwnerAuthorAPITests(TestCase):
    def test_exact_closed_keyword_manifest_signature(self):
        expected=tuple(name+suffix for name in ROLES for suffix in ('_manifest','_manifest_sha256'))
        params=signature(gen.document_native_seven_owner).parameters
        self.assertEqual(tuple(params),expected)
        self.assertTrue(all(p.kind is Parameter.KEYWORD_ONLY and p.default is Parameter.empty
            for p in params.values()))
        with self.assertRaises(TypeError):
            gen.document_native_seven_owner()

    def test_missing_first_selection_refuses_before_authoring(self):
        with TemporaryDirectory() as t, patch.object(gen,'source_program',side_effect=AssertionError('bad selection reached authoring')):
            missing=Path(t)/'missing.json'
            args={name+suffix:missing if suffix=='_manifest' else '0'*64
                for name in ROLES for suffix in ('_manifest','_manifest_sha256')}
            with self.assertRaises((ValueError,OSError,TypeError)):
                gen.document_native_seven_owner(**args)

    def test_ordinary_author_does_not_select_new_composition(self):
        with patch.object(gen,'document_native_seven_owner',side_effect=AssertionError('ordinary route selected seven-owner API')):
            raw,names=gen.document(compact=False)
        self.assertEqual(len(raw['functions']),len(names))
        self.assertEqual(len(raw['functions']),126)
