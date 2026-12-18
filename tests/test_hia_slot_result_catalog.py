# Copyright 2026 TrillionniumFoundation; SPDX-License-Identifier: Apache-2.0
"""Current catalog authoring controls; these do not execute an HIA image."""
from __future__ import annotations

import ast
from contextlib import contextmanager
from hashlib import sha256
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from tools import generate_hia_slot_result as author
from tools import generate_hia_agent_journal as journal


class SlotResultCatalogSourceTests(unittest.TestCase):
    @contextmanager
    def catalog(self, raw):
        with tempfile.TemporaryDirectory() as name:
            root = Path(name)
            path = root / author.CATALOG_PATH
            path.parent.mkdir(parents=True)
            path.write_bytes(raw)
            with patch.object(author, 'ROOT', root):
                yield root, path

    def nodes(self, source):
        return {node.name: node for node in ast.parse(source).body}

    def matcher(self, source):
        node = self.nodes(source)['catalog_code']
        namespace = {'mutbuf': bytes, 'u64': int,
                     'word_at': lambda value, start, size: int.from_bytes(value[start:start + size], 'little')}
        exec(compile(ast.Module(body=[node], type_ignores=[]), '<catalog source control>', 'exec'), namespace)
        return namespace['catalog_code']

    def test_current_complete_catalog_is_the_only_generated_digest(self):
        raw = (author.ROOT / author.CATALOG_PATH).read_bytes()
        match = self.matcher(author.source_program())
        digest = sha256(raw).hexdigest().encode()
        self.assertEqual(match(digest, 0, len(digest)), 1)
        for other in (b'', b'0' * 64, b'f' * 64, sha256(raw + b'\n').hexdigest().encode()):
            if other != digest:
                self.assertEqual(match(other, 0, len(other)), 0)

    def test_catalog_refresh_changes_only_the_catalog_matcher(self):
        programs = []
        for raw in (b'{"catalog":"first"}\n', b'{ "catalog": "first" }\n'):
            with self.catalog(raw):
                program = author.source_program()
            digest = sha256(raw).hexdigest().encode()
            self.assertEqual(self.matcher(program)(digest, 0, len(digest)), 1)
            programs.append(self.nodes(program))
        self.assertEqual(programs[0].keys(), programs[1].keys())
        changed = [name for name in programs[0]
                   if ast.dump(programs[0][name]) != ast.dump(programs[1][name])]
        self.assertEqual(changed, ['catalog_code'])

    def test_one_process_observes_a_new_catalog_without_module_reload(self):
        first, second = b'{"revision":1}\n', b'{"revision":2}\n'
        with self.catalog(first) as (_, path):
            before = author.source_program()
            path.write_bytes(second)
            after = author.source_program()
        first_digest, second_digest = (sha256(value).hexdigest().encode() for value in (first, second))
        self.assertEqual(self.matcher(before)(first_digest, 0, 64), 1)
        self.assertEqual(self.matcher(after)(second_digest, 0, 64), 1)
        self.assertEqual(self.matcher(after)(first_digest, 0, 64), 0)

    def test_missing_catalog_has_no_literal_fallback(self):
        with self.catalog(b'{}') as (_, path):
            path.unlink()
            with self.assertRaises(FileNotFoundError):
                author.source_program()

    def test_symlink_and_shared_inode_are_not_generation_inputs(self):
        for kind in ('symlink', 'hardlink'):
            with self.subTest(kind=kind), self.catalog(b'{}') as (_, path):
                original = path.with_name('original.json')
                path.rename(original)
                if kind == 'symlink':
                    path.symlink_to(original)
                else:
                    os.link(original, path)
                with self.assertRaises((OSError, ValueError)):
                    author.source_program()

    def test_catalog_changes_during_source_generation_are_refused(self):
        for same_bytes in (False, True):
            with self.subTest(same_bytes=same_bytes), self.catalog(b'{"revision":1}') as (_, path):
                matcher = journal.matcher
                def changed(name, values):
                    value = matcher(name, values)
                    if name == 'catalog_code':
                        replacement = path.with_name('replacement.json')
                        replacement.write_bytes(path.read_bytes() if same_bytes else b'{"revision":2}')
                        replacement.replace(path)
                    return value
                with patch.object(journal, 'matcher', changed):
                    with self.assertRaisesRegex(ValueError, 'catalog changed during source generation'):
                        author.source_program()

    def test_late_document_generation_change_is_refused(self):
        from tools import generate_hia_selfhost as compiler
        with self.catalog(b'{}') as (_, path):
            compact = compiler.compact_authoring_cfg
            def changed(document):
                result = compact(document)
                path.write_bytes(b'{"changed":true}')
                return result
            with patch.object(compiler, 'compact_authoring_cfg', changed):
                with self.assertRaisesRegex(ValueError, 'catalog changed during document generation'):
                    author.document()

    def test_late_assembly_change_cannot_overwrite_the_generated_source(self):
        from hepta import hia_agent_assembly as assembly
        with self.catalog(b'{}') as (root, path):
            output = root / 'examples/hia_bootstrap/slot_status_result.hepta'
            output.parent.mkdir(parents=True)
            retained = b'original source remains until the complete input is verified\n'
            output.write_bytes(retained)
            render = assembly.render_assembly
            def changed(document):
                result = render(document)
                path.write_bytes(b'{"changed":true}')
                return result
            with patch.object(assembly, 'render_assembly', changed):
                with self.assertRaisesRegex(ValueError, 'catalog changed before source publication'):
                    author.main()
            self.assertEqual(output.read_bytes(), retained)

    def test_catalog_replacement_during_source_write_cannot_report_success(self):
        with self.catalog(b'{}') as (root, path):
            output = root / 'examples/hia_bootstrap/slot_status_result.hepta'
            output.parent.mkdir(parents=True)
            write = Path.write_bytes
            def changed(target, raw):
                result = write(target, raw)
                if target == output:
                    replacement = path.with_name('replacement.json')
                    write(replacement, b'{"changed":true}')
                    replacement.replace(path)
                return result
            with patch.object(Path, 'write_bytes', changed):
                with self.assertRaisesRegex(ValueError, 'changed during source publication'):
                    author.main()

    def test_changed_published_source_cannot_report_success(self):
        with self.catalog(b'{}') as (root, _):
            output = root / 'examples/hia_bootstrap/slot_status_result.hepta'
            output.parent.mkdir(parents=True)
            write = Path.write_bytes
            def changed(target, raw):
                result = write(target, raw)
                if target == output:
                    write(target, b'changed publication bytes\n')
                return result
            with patch.object(Path, 'write_bytes', changed):
                with self.assertRaisesRegex(ValueError, 'changed during source publication'):
                    author.main()


if __name__ == '__main__':
    unittest.main()
