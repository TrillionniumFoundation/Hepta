"""Finite controls for the current native path authority and Typed intake."""
from hashlib import sha256
import json
import os
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from tools import generate_hia_current_native_source_authority as author
from tools import hia_current_worker_typed as typed
from tools import hia_current_worker_controller_products as controller
from tools import hia_current_worker_manifest as manifest
from tools import hia_native_worker_source_authority as reader
from tools import hia_selfhost_contract as contract

ROOT = contract.ROOT


def current_names():
    return tuple(sorted(set(contract._source_paths(ROOT)) |
                        {author.SOURCE_PATH, author.CONTRACT_PATH}))


def encoded(paths, **extra):
    return (json.dumps({'schema': reader.SCHEMA, 'paths': list(paths), **extra},
                       sort_keys=True, indent=2) + '\n').encode()


def put(path, raw):
    with path.open('xb') as stream:
        stream.write(raw)
        os.fchmod(stream.fileno(), 0o400)
    return {'path': str(path), 'bytes': len(raw), 'sha256': sha256(raw).hexdigest()}


class CurrentNativeAuthorityControls(unittest.TestCase):
    def test_actual_registry_projection_keeps_original_native_suffix_domain(self):
        names = current_names()
        paths = author.native_paths(names)
        expected = tuple(name for name in names if name == 'Makefile'
                         or Path(name).suffix in reader.SOURCE_SUFFIXES | reader.DATA_SUFFIXES)
        self.assertEqual(paths, expected)
        self.assertEqual(reader.parse_native_source_authority(author.document(names)), expected)

    def test_document_is_idempotent_and_contains_its_path_without_a_digest(self):
        names = current_names()
        first = author.document(names)
        self.assertEqual(first, author.document(names))
        value = json.loads(first)
        self.assertEqual(set(value), {'schema', 'paths'})
        self.assertIn(author.SOURCE_PATH, value['paths'])
        self.assertIn(author.CONTRACT_PATH, value['paths'])
        self.assertNotIn('sha256', value)
        self.assertEqual(author.admit(first, names, tuple(value['paths'])), tuple(value['paths']))

    def test_host_language_files_are_outside_the_native_authority(self):
        names = current_names()
        paths = author.native_paths(names)
        self.assertIn('tools/hia_current_worker_typed.py', names)
        self.assertNotIn('tools/hia_current_worker_typed.py', paths)
        self.assertFalse(any(Path(name).suffix in ('.py', '.rs', '.lock') for name in paths))

    def test_self_and_support_must_both_be_registered(self):
        names = current_names()
        for omitted in (author.SOURCE_PATH, author.CONTRACT_PATH):
            with self.subTest(omitted=omitted), self.assertRaises(ValueError):
                author.document(tuple(name for name in names if name != omitted))

    def test_noncanonical_or_ambiguous_full_source_names_are_rejected(self):
        names = current_names()
        for bad in (list(reversed(names)), names + (names[-1],), True, names[0],
                    tuple(sorted((*names, '../outside.py'))),
                    tuple(sorted((*names, 'a/./b.py'))),
                    tuple(sorted((*names, '.git/config'))),
                    tuple(sorted((*names, 'a\\b.py')))):
            with self.subTest(value=repr(bad)[:80]), self.assertRaises(ValueError):
                author.document(bad)

    def test_missing_actual_path_is_rejected_before_typed_construction(self):
        names = current_names()
        paths = author.native_paths(names)
        removed = next(name for name in paths if name.endswith('.hepta'))
        changed = tuple(name for name in paths if name != removed)
        with self.assertRaisesRegex(ValueError, 'domains differ'):
            author.admit(encoded(changed), names, paths)

    def test_extra_native_path_is_rejected(self):
        names = current_names()
        paths = author.native_paths(names)
        changed = tuple(sorted((*paths, 'examples/hia_bootstrap/unregistered_extra.hepta')))
        with self.assertRaisesRegex(ValueError, 'domains differ'):
            author.admit(encoded(changed), names, paths)

    def test_stale_path_cannot_replace_a_current_declared_source(self):
        names = current_names()
        paths = author.native_paths(names)
        removed = next(name for name in paths if name.endswith('.hepta'))
        changed = tuple(sorted((*[name for name in paths if name != removed],
                                'examples/hia_bootstrap/obsolete_generation.hepta')))
        with self.assertRaisesRegex(ValueError, 'domains differ'):
            author.admit(encoded(changed), names, paths)

    def test_document_cold_and_context_must_share_the_complete_set(self):
        names = current_names()
        paths = author.native_paths(names)
        removed = next(name for name in paths if name.endswith('.hepta'))
        old_names = tuple(name for name in names if name != removed)
        old_paths = author.native_paths(old_names)
        cases = ((author.document(names), names, old_paths),
                 (author.document(old_names), names, paths),
                 (author.document(names), old_names, paths))
        for values in cases:
            with self.subTest(count=len(values[1])), self.assertRaisesRegex(ValueError, 'domains differ'):
                author.admit(*values)

    def test_duplicate_schema_unknown_fields_and_reordered_paths_are_rejected(self):
        names = current_names()
        paths = author.native_paths(names)
        valid = author.document(names)
        cases = (valid.replace(b'"schema": ', b'"schema": "duplicate", "schema": ', 1),
                 encoded(paths, qualifier=True), encoded(tuple(reversed(paths))),
                 valid.replace(reader.SCHEMA.encode(), b'hepta.hia.native-source-authority.v0', 1))
        for raw in cases:
            with self.subTest(bytes=len(raw)), self.assertRaises(ValueError):
                author.admit(raw, names, paths)

    def test_noncanonical_json_cannot_change_manifest_authority_bytes(self):
        names = current_names()
        paths = author.native_paths(names)
        raw = json.dumps({'schema': reader.SCHEMA, 'paths': list(paths)}).encode()
        self.assertEqual(reader.parse_native_source_authority(raw), paths)
        with self.assertRaisesRegex(ValueError, 'domains differ'):
            author.admit(raw, names, paths)

    def test_original_path_count_and_inventory_capacity_remain_bounded(self):
        base = {author.SOURCE_PATH, author.CONTRACT_PATH}
        for size, length in ((4097, 8), (300, 3900)):
            names = tuple(sorted(base | {('x' * length) + str(i) + '.hepta' for i in range(size)}))
            with self.subTest(size=size, length=length), self.assertRaises(ValueError):
                author.document(names)

    def test_typed_intake_reads_the_actual_context_file_and_preserves_full_hash(self):
        names = current_names()
        raw = author.document(names)
        paths = author.native_paths(names)
        with tempfile.TemporaryDirectory(prefix='hia-authority-intake-') as temporary:
            root = Path(temporary).resolve()
            native = {'schema': manifest.AUTHORITY_SCHEMA,
                      'source_inputs': {name: {'actual': 'previously captured by current_context'} for name in paths}}
            reference = put(root / 'native.json', (json.dumps(native, sort_keys=True) + '\n').encode())
            capture = controller.Capture()
            try:
                session = SimpleNamespace(capture=capture, context={'native_sources': reference},
                                          sources={name: '0' * 64 for name in names})
                result = typed.admit_source_authority(session, {typed.AUTHORITY: raw})
                self.assertEqual(result['sha256'], sha256(raw).hexdigest())
                self.assertEqual(result['bytes'], len(raw))
                self.assertEqual(result['native_source_count'], len(paths))
                self.assertTrue(result['complete_cold_and_context_domains_equal'])
                self.assertIs(result['qualification_granted'], False)
            finally:
                capture.close()

    def test_typed_intake_refuses_mismatched_or_wrong_context_schema(self):
        names = current_names()
        raw = author.document(names)
        paths = author.native_paths(names)
        with tempfile.TemporaryDirectory(prefix='hia-authority-refusals-') as temporary:
            root = Path(temporary).resolve()
            for index, native in enumerate((
                {'schema': manifest.AUTHORITY_SCHEMA, 'source_inputs': {name: {} for name in paths[:-1]}},
                {'schema': reader.SCHEMA, 'source_inputs': {name: {} for name in paths}},
                {'schema': manifest.AUTHORITY_SCHEMA, 'source_inputs': {name: {} for name in paths}, 'extra': 1},
            )):
                reference = put(root / ('native-' + str(index) + '.json'),
                                (json.dumps(native, sort_keys=True) + '\n').encode())
                capture = controller.Capture()
                try:
                    session = SimpleNamespace(capture=capture, context={'native_sources': reference},
                                              sources={name: '0' * 64 for name in names})
                    with self.subTest(case=index), self.assertRaises(ValueError):
                        typed.admit_source_authority(session, {typed.AUTHORITY: raw})
                finally:
                    capture.close()

    def test_generation_requires_registry_registration_and_reobserves_membership(self):
        names = list(current_names())
        names.remove(author.CONTRACT_PATH)
        expected = author.document(tuple(sorted((*names, author.CONTRACT_PATH))))
        with patch.object(contract, '_source_paths', side_effect=[names, names]):
            raw, record = author.generated(ROOT)
            self.assertEqual(raw, expected)
            self.assertEqual(record['sha256'], sha256(raw).hexdigest())
            self.assertIs(record['qualification_granted'], False)
        with patch.object(contract, '_source_paths', return_value=[
                name for name in names if name != author.SOURCE_PATH]):
            with self.assertRaises(ValueError):
                author.generated(ROOT)
        with patch.object(contract, '_source_paths', side_effect=[names, names[:-1]]):
            with self.assertRaisesRegex(ValueError, 'membership changed'):
                author.generated(ROOT)

    def test_create_only_publication_and_actual_tamper_readback(self):
        raw = author.document(current_names())
        with tempfile.TemporaryDirectory(prefix='hia-authority-publish-') as temporary:
            path = Path(temporary).resolve() / 'authority.json'
            author.publish(path, raw)
            self.assertEqual(author.captured_document(path), raw)
            with self.assertRaises(FileExistsError):
                author.publish(path, raw)
            changed = json.loads(raw)
            changed['schema'] = 'not-authority'
            path.write_text(json.dumps(changed))
            with self.assertRaises(ValueError):
                author.captured_document(path)

    def test_actual_symlink_and_hardlink_documents_are_rejected(self):
        raw = author.document(current_names())
        with tempfile.TemporaryDirectory(prefix='hia-authority-file-') as temporary:
            root = Path(temporary).resolve()
            target = root / 'target.json'
            author.publish(target, raw)
            alias = root / 'alias.json'
            alias.symlink_to(target)
            with self.assertRaises(ValueError):
                author.captured_document(alias)
            hard = root / 'hard.json'
            os.link(target, hard)
            with self.assertRaises(ValueError):
                author.captured_document(target)

    def test_typed_sources_include_both_author_and_original_reader(self):
        self.assertIn(author.AUTHOR_PATH, typed.SOURCE_INPUTS)
        self.assertIn(author.READER_PATH, typed.SOURCE_INPUTS)
        self.assertIn(author.SOURCE_PATH, typed.SOURCE_INPUTS)
        self.assertEqual(typed.MANIFEST_MAGIC, b'HIACTM01')
        self.assertEqual(typed.SOURCE_DIGESTS_AT + 32 * len(typed.PRODUCT_SOURCES), typed.FRAME_BYTES)


if __name__ == '__main__':
    unittest.main()
