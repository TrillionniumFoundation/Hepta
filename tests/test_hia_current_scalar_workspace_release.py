"""Current scalar workspace source, DAG and actual Core VM controls.

Opaque image fixtures exercise the packer's bytes, not compiler or native
execution qualification. No generated ELF is executed by these controls.
"""
import ast
from collections import Counter
import contextlib
from hashlib import sha256
import io
import json
import os
from pathlib import Path
import shutil
import struct
import tempfile
import unittest
from unittest import mock

from hepta.hia_agent_assembly import assemble_program, render_assembly
from hepta.hia_program_runtime import _Machine, _Owner, _View
from tools import generate_hia_current_scalar_workspace_release as g
from tools import generate_hia_scalar_workspace_pipeline as p
from tools.hia_release_prelude_recipe import decode_prelude


class CurrentScalarWorkspaceControls(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.generated = render_assembly(p.document()).encode()
        cls.program = assemble_program(cls.generated)
        cls.prefix, cls.holes = p.template(root=g.ROOT)
        cls.recipe = g.build_recipe(g.ROOT)
        cls.raw = cls.recipe.binary()
        cls.decoded = decode_prelude(cls.raw)
        cls.parts = tuple(bytes([37 + i]) * (17 + i * 3) for i in range(5))

    def frame(self, parts=None):
        parts = self.parts if parts is None else parts
        return struct.pack('<8Q', p.MAGIC, 5, *(len(part) for part in parts), 0) + b''.join(parts)

    def expected(self, parts=None):
        parts = self.parts if parts is None else parts
        result = bytearray(self.prefix + b''.join(parts))
        struct.pack_into('<Q', result, 96, len(result))
        struct.pack_into('<Q', result, 104, len(result))
        offset = len(self.prefix)
        for role, part in zip(p.ROLES, parts):
            at = self.holes[role]
            struct.pack_into('<i', result, at, offset - at - 4)
            offset += len(part)
        return bytes(result)

    def vm_pack(self, raw, size=None):
        output_size = len(self.expected()) + 16 if size is None else size
        machine = _Machine(self.program, 50000000, 64 << 20, None, 256)
        source = _Owner(-1, bytearray(raw))
        output = _Owner(-2, bytearray([205]) * output_size)
        work = _Owner(-3, bytearray())
        function = self.program.as_dict()['functions'][0]
        code = machine.invoke(function, [_View(source, False), _View(output, True), _View(work, True)])[0]
        return code, bytes(output.data), machine

    def fixture_root(self):
        temporary = tempfile.TemporaryDirectory(prefix='current-scalar-source-')
        self.addCleanup(temporary.cleanup)
        root = Path(temporary.name)
        for name in g.SOURCES:
            target = root / name
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(g.ROOT / name, target)
        return root

    def test_only_pipeline_constant_import_changes_historical_author(self):
        current = Path(p.__file__).read_text()
        after = ('# Retained projector ABI, explicit rather than importing its historical author.\n'
                 'CONFIG = WORKSPACE_BYTES\nSTATE_BYTES = WORKSPACE_BYTES + 4096\n')
        before = 'from tools.generate_hia_scalar_workspace_projector import CONFIG, STATE_BYTES\n'
        self.assertEqual(current.count(after), 1)
        original = current.replace(after, before).encode()
        self.assertEqual(sha256(original).hexdigest(), '16058ac01a421ffe71e0c6abc9fd45af9a908dff7ab6f64594bd187b226a582a')
        self.assertEqual((p.CONFIG, p.STATE_BYTES), (p.WORKSPACE_BYTES, p.WORKSPACE_BYTES + 4096))

    def test_actual_current_author_reproduces_complete_retained_packer(self):
        self.assertEqual(self.generated, (g.ROOT / p.PACKER).read_bytes())
        self.assertEqual(sha256(self.generated).hexdigest(), '62601eb87f9bd00a53c79dc4922b200d2a2a235e228cd062809af69253a46bee')

    def test_restored_adapter_and_projector_are_complete_immutable_sources(self):
        expected = {
            p.ADAPTER: 'b1a9ab71894b3b6ce3a37b3a7c3571a9e350fa06dd577029e9acfa850457c6f4',
            g.PROGRAMS + 'scalar_workspace_projector.hepta': 'd9a5e68ab9602b88ac16db4471d3536c6f9aa591a0ef813a109eb4a0ee87974b',
        }
        for name, digest in expected.items():
            self.assertEqual(sha256((g.ROOT / name).read_bytes()).hexdigest(), digest)
        checked = assemble_program((g.ROOT / (g.PROGRAMS + 'scalar_workspace_projector.hepta')).read_bytes())
        self.assertEqual(checked.as_dict()['module'], 'scalar_workspace_projector')

    def test_original_role_order_and_limits_are_preserved(self):
        self.assertEqual(p.ROLES, ('workspace', 'admission', 'projector', 'module', 'linker'))
        self.assertEqual((p.IMAGE_LIMIT, p.BUNDLE_LIMIT, p.WIRE_LIMIT), (1 << 20, 5 * (1 << 20) + 4096, 8 << 20))
        self.assertEqual(set(self.holes), set(p.ROLES))
        for at in self.holes.values():
            self.assertEqual(self.prefix[at - 1:at + 4], b'\xe8' + bytes(4))

    def test_wide_source_matches_complete_explicit_current_author(self):
        self.assertEqual((g.ROOT / g.WIDE_FILTER_SOURCE).read_bytes(), g.current_wide_filter_source())
        checked = assemble_program(g.current_wide_filter_source())
        self.assertEqual(checked.as_dict()['module'], 'native_filter_wide_packer')

    def test_complete_dag_import_output_and_budgets(self):
        self.assertEqual(self.decoded['imports'], ('selfhost.image.bin',))
        self.assertEqual(self.decoded['outputs'], ('hia-workspace-scalar-link',))
        self.assertLessEqual(len(self.decoded['nodes']), 8192)
        self.assertLessEqual(self.decoded['handles'], 2048)
        self.assertLessEqual(len(self.raw), 1 << 20)

    def test_full_sources_double_compile_and_fresh_recapture(self):
        counts = Counter(name for _, name in self.decoded['captures'])
        self.assertEqual(set(counts), set(g.SOURCES))
        self.assertTrue(all(counts[name] >= 2 for name in g.SOURCES))
        self.assertTrue(all(counts[name] >= 3 for name in g.COMPILED))
        self.assertEqual(set(self.recipe._verified_compilations), set(g.COMPILED))
        self.assertGreaterEqual(sum(op == 2 for op, _, _, _ in self.decoded['nodes']), 2)
        self.assertGreaterEqual(sum(op == 8 for op, _, _, _ in self.decoded['nodes']), 2 * len(g.COMPILED))
        for name, reference in self.recipe.source_captures.items():
            raw = (g.ROOT / name).read_bytes()
            self.assertEqual(reference, {'bytes': len(raw), 'sha256': sha256(raw).hexdigest()})

    def test_actual_core_vm_complete_elf_and_output_canary(self):
        expected = self.expected()
        code, output, _ = self.vm_pack(self.frame())
        self.assertEqual(code, len(expected))
        self.assertEqual(output[:code], expected)
        self.assertEqual(output[code:], bytes([205]) * 16)

    def test_actual_core_vm_rejects_header_count_reserved_and_eof(self):
        original = self.frame()
        cases = [b'', original + b'x', original[:-1]]
        for at, value in ((0, 0), (8, 4), (56, 1)):
            changed = bytearray(original)
            struct.pack_into('<Q', changed, at, value)
            cases.append(bytes(changed))
        for raw in cases:
            with self.subTest(raw=raw[:64]):
                code, output, _ = self.vm_pack(raw)
                self.assertEqual(code, 0xffffffff)
                self.assertEqual(output, bytes([205]) * len(output))

    def test_actual_core_vm_rejects_zero_and_oversize_images(self):
        for size in (0, (1 << 20) + 1, (1 << 64) - 1):
            changed = bytearray(self.frame())
            struct.pack_into('<Q', changed, 16, size)
            code, output, _ = self.vm_pack(bytes(changed))
            self.assertEqual(code, 0xffffffff)
            self.assertEqual(output, bytes([205]) * len(output))

    def test_actual_core_vm_rejects_short_output_before_encoding(self):
        code, output, _ = self.vm_pack(self.frame(), len(self.expected()) - 1)
        self.assertEqual(code, 0xfffffffe)
        self.assertEqual(output, bytes([205]) * len(output))

    def test_host_source_mutation_during_real_encoding_is_rejected(self):
        root = self.fixture_root()
        original_template = g.template
        def changed(*, root):
            answer = original_template(root=root)
            target = root / p.ADAPTER
            target.write_bytes(target.read_bytes() + b'\n')
            return answer
        with mock.patch.object(g, 'template', changed), self.assertRaisesRegex(ValueError, 'source or identity changed'):
            g.build_recipe(root)

    def test_same_bytes_replaced_source_identity_is_rejected(self):
        root = self.fixture_root()
        original_template = g.template
        def changed(*, root):
            answer = original_template(root=root)
            target = root / p.ADAPTER
            replacement = root / 'replacement'
            replacement.write_bytes(target.read_bytes())
            replacement.replace(target)
            return answer
        with mock.patch.object(g, 'template', changed), self.assertRaisesRegex(ValueError, 'source or identity changed'):
            g.build_recipe(root)

    def test_missing_or_linked_source_rejected(self):
        root = self.fixture_root();target = root / p.ADAPTER
        target.unlink()
        with self.assertRaises(OSError):g.build_recipe(root)
        target.symlink_to(g.ROOT / p.ADAPTER)
        with self.assertRaises((OSError, ValueError)):g.build_recipe(root)

    def test_actual_cli_external_create_only_complete_output(self):
        with tempfile.TemporaryDirectory(prefix='current-scalar-output-') as directory:
            target = Path(directory) / Path(g.RECIPE).name
            stream = io.StringIO()
            with contextlib.redirect_stdout(stream):
                g.main(['--core-root', str(g.ROOT), '--output', str(target)])
            value = json.loads(stream.getvalue())
            self.assertEqual(target.read_bytes(), self.raw)
            self.assertEqual(value['native_product_calls'], 0)
            self.assertIs(value['release_qualified'], False)
            self.assertEqual(value['output']['sha256'], sha256(self.raw).hexdigest())
            with self.assertRaises((OSError, ValueError)):
                g.main(['--core-root', str(g.ROOT), '--output', str(target)])

    def test_cli_cannot_write_core_or_unknown_output(self):
        for target in (g.ROOT / Path(g.RECIPE).name, Path('/tmp/wrong-scalar-name')):
            with self.subTest(target=target), self.assertRaises(ValueError):
                g.main(['--core-root', str(g.ROOT), '--output', str(target)])


if __name__ == '__main__':
    unittest.main()
