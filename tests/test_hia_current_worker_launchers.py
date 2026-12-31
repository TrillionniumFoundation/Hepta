"""Source, original Core VM layout and refusal controls; no ELF is executed."""
from collections import Counter
import contextlib
from hashlib import sha256
import io
import json
from pathlib import Path
import shutil
import struct
import tempfile
import unittest
from unittest import mock

from hepta.hia_agent_assembly import assemble_program
from tools import generate_hia_current_worker_launchers as g
from tools import hia_current_worker_launcher_layout as layout
from tools.hia_release_prelude_recipe import decode_prelude


class CurrentWorkerLauncherControls(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.captured = {name: (g.ROOT / name).read_bytes() for name in g.SOURCES}
        cls.model = layout.admit_model(cls.captured)
        cls.templates = layout.templates(cls.captured, cls.model)
        cls.recipe = g.build_recipe(g.ROOT)
        cls.raw = cls.recipe.binary()
        cls.decoded = decode_prelude(cls.raw)

    def fixture_root(self):
        holder = tempfile.TemporaryDirectory(prefix='current-launcher-source-')
        self.addCleanup(holder.cleanup)
        root = Path(holder.name)
        for name, raw in self.captured.items():
            path = root / name;path.parent.mkdir(parents=True, exist_ok=True);path.write_bytes(raw)
        return root

    def frame(self, kind, parts=None):
        if kind in ('read', 'readonly'):
            parts = (b'authority\x00\xffopaque',) if parts is None else parts
            return self.model['read_platforms'][kind]['magic'].encode() + parts[0], parts
        parts = (b'policy\x00opaque', b'authority\xffopaque') if parts is None else parts
        return struct.pack('<3Q', layout.FLOW_MAGIC, *(len(part) for part in parts)) + b''.join(parts), parts

    def expected(self, kind, parts):
        prefix, offsets = self.templates[kind]
        result = bytearray(prefix + b''.join(parts));struct.pack_into('<2Q', result, 96, len(result), len(result))
        cursor = len(prefix)
        for name, part in zip(('policy', 'authority'), parts, strict=True) if offsets else ():
            at = offsets[name];struct.pack_into('<i', result, at, cursor - at - 4);cursor += len(part)
        return bytes(result)

    def invoke(self, kind, raw, capacity):
        return layout.vm_pack(self.captured[self.model['kinds'][kind]['packer']], raw, capacity)

    def test_exact_six_closed_products_and_no_capsule_cycle(self):
        self.assertEqual(tuple(self.model['kinds']), tuple(sorted(layout.KINDS)))
        self.assertEqual(self.decoded['outputs'], g.OUTPUTS)
        self.assertEqual(self.decoded['imports'], ('selfhost.image.bin',))
        self.assertFalse(set(self.decoded['imports']) & set(g.OUTPUTS))
        self.assertEqual(len(set(g.OUTPUTS)), 6)

    def test_full_current_ordered_roles_match_bound_six_authorities(self):
        self.assertEqual([self.model['kinds'][k]['role_count'] for k in layout.KINDS], [19, 31, 143, 147, 152, 172])
        for kind in layout.KINDS:
            roles = layout.roles.checked_roles(kind)
            actual = sha256(json.dumps(list(roles), ensure_ascii=True, separators=(',', ':')).encode()).hexdigest()
            self.assertEqual(actual, self.model['kinds'][kind]['ordered_roles_sha256'])
        self.assertEqual(len(layout.roles.BOOTSTRAP_FILES), 11)

    def test_full_retained_sources_parse_and_original_entry_shape(self):
        for name in layout.source_names():
            raw = self.captured[name]
            self.assertEqual(sha256(raw).hexdigest(), self.model['sources'][name]['sha256'])
            if name.endswith('.hepta'):
                body = assemble_program(raw).as_dict()
                self.assertEqual(body['module'], Path(name).stem)
                self.assertEqual([p['type'] for p in body['functions'][0]['params']], ['readbuf', 'mutbuf', 'mutbuf'])
                self.assertLessEqual(len(body['functions']), 128)
                self.assertLessEqual(sum(len(f['blocks']) for f in body['functions']), 1536)

    def test_actual_core_vm_all_six_complete_elf_and_canary(self):
        for kind in layout.KINDS:
            with self.subTest(kind=kind):
                frame, parts = self.frame(kind);expected = self.expected(kind, parts)
                code, output = self.invoke(kind, frame, len(expected) + 16)
                self.assertEqual(code, len(expected));self.assertEqual(output[:code], expected)
                self.assertEqual(output[code:], bytes([205]) * 16)

    def test_read_platform_full_original_digests(self):
        for kind in ('read', 'readonly'):
            prefix, offsets = self.templates[kind]
            self.assertEqual(offsets, {})
            self.assertEqual(prefix[:176], layout.elf_header())
            self.assertEqual(sha256(prefix[176:]).hexdigest(), self.model['read_platforms'][kind]['sha256'])

    def test_flow_source_and_complete_adapter_binding(self):
        source = layout.adapter_source(self.captured)
        source_sha, stub_sha, size, holes = layout.adapter_binding(self.captured[layout.FLOW_PACKER], source)
        self.assertEqual(source_sha.hex(), '6635380ff3f389e94add91beb2d94c8aa43d3507eff1547e9f57b7987110fbbc')
        self.assertEqual((size, holes), (7195, (669, 4825)))
        prefix, offsets = self.templates['native']
        self.assertEqual(sha256(prefix[176:]).digest(), stub_sha)
        self.assertEqual(offsets, {'policy': 845, 'authority': 5001})
        for at in offsets.values():self.assertEqual(prefix[at - 1:at + 4], b'\xe8' + bytes(4))

    def test_original_bounds_and_full_dag_not_configuration_only(self):
        self.assertLessEqual(len(self.raw), 1 << 20)
        self.assertLessEqual(len(self.decoded['nodes']), 8192)
        self.assertLessEqual(self.decoded['handles'], 2048)
        self.assertEqual(len(g.COMPILED), 16)
        counts = Counter(name for _, name in self.decoded['captures'])
        self.assertEqual(set(counts), set(g.SOURCES))
        self.assertTrue(all(counts[name] >= 2 for name in g.SOURCES))
        self.assertTrue(all(counts[name] >= 3 for name in g.COMPILED))
        self.assertEqual(self.recipe._verified_compilations, set(g.COMPILED))
        self.assertGreaterEqual(sum(op == 8 for op, _, _, _ in self.decoded['nodes']), 2 * len(g.COMPILED) + 6)
        self.assertGreaterEqual(sum(op == 9 for op, _, _, _ in self.decoded['nodes']), len(g.SOURCES))

    def test_recapture_and_all_comparisons_precede_publication(self):
        nodes = self.decoded['nodes'];first = next(i for i, n in enumerate(nodes) if n[0] == 7)
        self.assertEqual([n[0] for n in nodes[first:]], [7] * 6)
        self.assertEqual(nodes[first - 1][0], 8)
        for name, ref in self.recipe.source_captures.items():
            self.assertEqual(ref, {'bytes': len(self.captured[name]), 'sha256': sha256(self.captured[name]).hexdigest()})

    def test_actual_read_packers_reject_magic_and_empty_authority(self):
        for kind in ('read', 'readonly'):
            for raw in (b'', self.model['read_platforms'][kind]['magic'].encode(), b'WRONG001a'):
                with self.subTest(kind=kind, raw=raw):
                    code, output = self.invoke(kind, raw, 128)
                    self.assertEqual(code, 0xffffffff);self.assertEqual(output, bytes([205]) * 128)

    def test_actual_read_packers_reject_oversize_before_encoding(self):
        for kind in ('read', 'readonly'):
            source = assemble_program(self.captured[self.model['kinds'][kind]['packer']]).as_dict()
            constants = {op.get('attrs', {}).get('value') for fn in source['functions'] for block in fn['blocks']
                         for op in block['ops'] if op['op'] == 'const'}
            self.assertIn((1 << 20) + 8, constants)
            program = assemble_program(self.captured[self.model['kinds'][kind]['packer']])
            raw = self.model['read_platforms'][kind]['magic'].encode() + bytes((1 << 20) + 1)
            source_owner = layout._Owner(-1, bytearray(raw))
            output_owner = layout._Owner(-2, bytearray([205]) * 128)
            workspace_owner = layout._Owner(-3, bytearray())
            machine = layout._Machine(program, 50_000_000, 64 << 20, None, 256)
            code = machine.invoke(program.as_dict()['functions'][0], [
                layout._View(source_owner, False), layout._View(output_owner, True),
                layout._View(workspace_owner, True)])[0]
            self.assertEqual(code, 0xffffffff)
            self.assertEqual(bytes(output_owner.data), bytes([205]) * 128)
            self.assertEqual(bytes(source_owner.data), raw)
            with self.assertRaisesRegex(ValueError, 'extent'):
                self.invoke(kind, raw, 128)

    def test_actual_flow_packer_rejects_magic_lengths_and_eof(self):
        frame, parts = self.frame('native')
        cases = [b'', frame[:25], frame + b'x', frame[:-1]]
        for at, value in ((0, 0), (8, 0), (16, 0), (8, (1 << 64) - 1), (16, (1 << 64) - 1)):
            changed = bytearray(frame);struct.pack_into('<Q', changed, at, value);cases.append(bytes(changed))
        for raw in cases:
            with self.subTest(raw=raw[:24]):
                code, output = self.invoke('native', raw, 128)
                self.assertEqual(code, 0xffffffff);self.assertEqual(output, bytes([205]) * 128)

    def test_actual_three_packers_reject_short_output_without_writes(self):
        for kind in ('read', 'readonly', 'native'):
            frame, parts = self.frame(kind);size = len(self.expected(kind, parts)) - 1
            code, output = self.invoke(kind, frame, size)
            self.assertEqual(code, 0xfffffffe);self.assertEqual(output, bytes([205]) * size)

    def test_actual_flow_handles_distinct_binary_image_extents(self):
        for parts in ((b'a', b'b'), (bytes(range(32)), b'\x00\xff'), (b'\x90' * 47, bytes(range(79)))):
            frame, _ = self.frame('native', parts);expected = self.expected('native', parts)
            code, output = self.invoke('native', frame, len(expected) + 8)
            self.assertEqual(code, len(expected));self.assertEqual(output[:code], expected)
            self.assertEqual(output[code:], bytes([205]) * 8)

    def test_binding_refuses_same_shape_adapter_source_change(self):
        source = layout.adapter_source(self.captured)
        with self.assertRaisesRegex(ValueError, 'adapter source'):
            layout.adapter_binding(self.captured[layout.FLOW_PACKER], source + b'\n')

    def test_binding_refuses_missing_and_modified_declaration(self):
        raw = self.captured[layout.FLOW_PACKER]
        missing = raw[:raw.index(b'fn adapter_binding()')]
        for candidate in (missing, raw.replace(b'word8:u64 = const() {"value":7195}', b'word8:u64 = const() {"value":0}')):
            with self.assertRaises(ValueError):layout.adapter_binding(candidate, layout.adapter_source(self.captured))

    def test_authority_model_requires_complete_exact_bytes(self):
        for name in (layout.MODEL, layout.FLOW_PACKER, self.model['kinds']['evaluate-full']['authority']):
            changed = dict(self.captured);changed[name] += b'\n'
            with self.subTest(name=name), self.assertRaises(ValueError):layout.admit_model(changed)

    def test_profile_and_outcome_source_cannot_cross_kind(self):
        changed = dict(self.captured)
        changed[self.model['kinds']['native']['authority']] = self.captured[self.model['kinds']['evaluate-full']['authority']]
        with self.assertRaisesRegex(ValueError, 'source differs'):layout.admit_model(changed)

    def test_current_role_reordering_and_missing_role_refused(self):
        for update in (tuple(reversed(layout.roles.CAPSULE_ROLES['native'])), layout.roles.CAPSULE_ROLES['native'][:-1]):
            changed = dict(layout.roles.CAPSULE_ROLES);changed['native'] = update
            with mock.patch.object(layout.roles, 'CAPSULE_ROLES', changed), self.assertRaisesRegex(ValueError, 'ordered launcher roles'):
                layout.admit_model(self.captured)

    def test_missing_source_and_model_refused(self):
        for name in (layout.MODEL, layout.PORTS, self.model['kinds']['read']['authority']):
            changed = dict(self.captured);del changed[name]
            with self.assertRaisesRegex(ValueError, 'complete launcher source'):layout.admit_model(changed)

    def test_source_mutation_during_real_layout_is_rejected(self):
        root = self.fixture_root();original = layout.templates
        def changed(captured, model):
            answer = original(captured, model);path = root / layout.PORTS
            path.write_bytes(path.read_bytes() + b'\n');return answer
        with mock.patch.object(layout, 'templates', changed), self.assertRaisesRegex(ValueError, 'source or physical identity changed'):
            g.build_recipe(root)

    def test_same_bytes_replaced_source_identity_is_rejected(self):
        root = self.fixture_root();original = layout.templates
        def changed(captured, model):
            answer = original(captured, model);path = root / layout.PORTS;replacement = root / 'replacement'
            replacement.write_bytes(path.read_bytes());replacement.replace(path);return answer
        with mock.patch.object(layout, 'templates', changed), self.assertRaisesRegex(ValueError, 'source or physical identity changed'):
            g.build_recipe(root)

    def test_linked_missing_and_cross_root_role_source_rejected(self):
        root = self.fixture_root();path = root / layout.ROLE_SOURCE;path.unlink()
        with self.assertRaises(OSError):g.build_recipe(root)
        path.symlink_to(g.ROOT / layout.ROLE_SOURCE)
        with self.assertRaises((OSError, ValueError)):g.build_recipe(root)
        path.unlink();path.write_bytes(self.captured[layout.ROLE_SOURCE] + b'\n')
        with self.assertRaisesRegex(ValueError, 'role declaration source'):g.build_recipe(root)

    def test_actual_cli_external_create_only_exact_output(self):
        with tempfile.TemporaryDirectory(prefix='current-six-launcher-output-') as directory:
            path = Path(directory) / Path(g.RECIPE).name;stream = io.StringIO()
            with contextlib.redirect_stdout(stream):g.main(['--core-root', str(g.ROOT), '--output', str(path)])
            report = json.loads(stream.getvalue())
            self.assertEqual(path.read_bytes(), self.raw);self.assertEqual(report['publications'], list(g.OUTPUTS))
            self.assertEqual(report['native_product_calls'], 0);self.assertIs(report['release_qualified'], False)
            with self.assertRaises((OSError, ValueError)):g.main(['--core-root', str(g.ROOT), '--output', str(path)])

    def test_cli_refuses_core_unknown_output_and_changed_root(self):
        cases = [('--output', str(g.ROOT / Path(g.RECIPE).name)),
                 ('--output', '/tmp/wrong-launcher-name'),
                 ('--core-root', '/tmp', '--output', '/tmp/' + Path(g.RECIPE).name)]
        for args in cases:
            with self.subTest(args=args), self.assertRaises(ValueError):g.main(list(args))


if __name__ == '__main__':
    unittest.main()
