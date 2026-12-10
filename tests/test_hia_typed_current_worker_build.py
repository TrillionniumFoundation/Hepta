"""Custody metadata/refusal controls; all fixture code is inert data.

No fixture cold record is admitted and no fixture ELF/image is executed. The
production entry's real cold rejection is tested before it can create output.
"""
from __future__ import annotations

from hashlib import sha256
import json
from pathlib import Path
import struct
import tempfile
import unittest

from hepta import hia_native_helpers as authority
from hepta.hia_nominal_program_native import SEMANTIC_SOURCES, LEGACY_SELECTORS
from tools import build_hia_typed_current_worker as builder
from tests.test_hia_typed_current_worker_bundle import current_fixture, rewrite
from tests.test_hia_typed_workspace_worker_bundle import put, wire


def nominal_data(data, *, cold='d' * 64, duplicate=False):
    root = data.root / 'program'
    parts = []
    for label in SEMANTIC_SOURCES:
        raw = (data.root / 'images' / (label + '.flat')).read_bytes()
        put(root / (label + '.image.bin'), raw)
        parts.append(raw)
    payload = b''.join(parts) + (parts[0] if duplicate else b'')
    size = 232 + len(payload)
    rw = (size + 4095) // 4096 * 4096
    raw = bytearray(rw)
    raw[:16] = b'\x7fELF\x02\x01\x01' + bytes(9)
    struct.pack_into('<HHIQQQIHHHHHH', raw, 16, 2, 62, 1, 0x4000e8, 64, 0, 0, 64, 56, 3, 0, 0, 0)
    struct.pack_into('<II6Q', raw, 64, 1, 5, 0, 0x400000, 0x400000, size, size, 4096)
    struct.pack_into('<II6Q', raw, 120, 1, 6, rw, 0x400000 + rw, 0x400000 + rw, 0, 0, 4096)
    struct.pack_into('<II6Q', raw, 176, 0x6474e551, 6, 0, 0, 0, 0, 0, 16)
    raw[232:size] = payload
    data.program.update(executable_bytes=len(raw), cold_report_sha256=cold,
                        executable_sha256=put(root / 'hia-nominal-constructor', bytes(raw)))
    put(root / 'manifest.json', wire(data.program))
    return root / 'manifest.json'


class TypedCurrentWorkerBuildControls(unittest.TestCase):
    def test_same_package_nominal_binding_publishes_all_actual_image_pins(self):
        with current_fixture() as data:
            original = nominal_data(data)
            images = {label: (original.parent / (label + '.image.bin')).read_bytes()
                      for label in SEMANTIC_SOURCES}
            output = data.root / 'new-nominal'
            output.mkdir()
            path = builder.publish_nominal_program(output,
                (original.parent / 'hia-nominal-constructor').read_bytes(), images,
                compiler_sha256='c' * 64, cold_report_sha256='d' * 64,
                source_sha256=data.program['source_sha256'])
            value = json.loads(path.read_bytes())
            self.assertEqual(value['semantic_image_sha256'], data.program['semantic_image_sha256'])
            self.assertEqual(value['cold_report_sha256'], 'd' * 64)
            groups = builder.nominal_groups(path, compiler_sha256='c' * 64, cold_report_sha256='d' * 64)
            self.assertEqual([item['selector'] for item in groups], list(LEGACY_SELECTORS))

    def test_missing_or_unrelated_nominal_image_refuses_before_publication(self):
        with current_fixture() as data:
            original = nominal_data(data)
            images = {label: (original.parent / (label + '.image.bin')).read_bytes()
                      for label in SEMANTIC_SOURCES}
            output = data.root / 'new-nominal'
            output.mkdir()
            cases = [dict(images, owner=b'not embedded'),
                     {key: raw for key, raw in images.items() if key != 'owner'}]
            for changed in cases:
                with self.assertRaises(ValueError):
                    builder.publish_nominal_program(output,
                        (original.parent / 'hia-nominal-constructor').read_bytes(), changed,
                        compiler_sha256='c' * 64, cold_report_sha256='d' * 64,
                        source_sha256=data.program['source_sha256'])
                self.assertEqual(list(output.iterdir()), [])

    def test_actual_metadata_groups_enter_original_current_constructor(self):
        with current_fixture() as data:
            manifest = nominal_data(data)
            groups = builder.nominal_groups(manifest, compiler_sha256='c' * 64, cold_report_sha256='d' * 64)
            self.assertEqual([row['selector'] for row in groups], list(LEGACY_SELECTORS))
            self.assertEqual(len(groups), 5)
            data.profile['nominal_manifest_sha256'] = sha256(manifest.read_bytes()).hexdigest()
            data.profile['nominal_groups'] = [dict(row, manifest_path='program/' + row['manifest_path'])
                                              for row in groups]
            release = data.root / 'release'
            release.chmod(0o700)
            data.worker['json_admission_sha256'] = put(release / 'hia-nominal-constructor',
                (manifest.parent / 'hia-nominal-constructor').read_bytes())
            release.chmod(0o500)
            with authority.native_helpers_scope(str(data.root / 'typed-worker.json'), rewrite(data)) as active:
                self.assertEqual(set(active.nominal_program().value['semantic_image_sha256']), set(SEMANTIC_SOURCES))
                active.check()

    def test_component_without_cold_identity_is_not_group_authority(self):
        with current_fixture() as data:
            manifest = nominal_data(data, cold=None)
            with self.assertRaisesRegex(ValueError, 'same cold and all eleven'):
                builder.nominal_groups(manifest, compiler_sha256='c' * 64, cold_report_sha256='d' * 64)
            self.assertFalse((manifest.parent / 'nominal-outer.json').exists())

    def test_missing_semantic_pin_refuses_before_group_publication(self):
        with current_fixture() as data:
            manifest = nominal_data(data)
            data.program['semantic_image_sha256'].pop('types')
            put(manifest, wire(data.program))
            with self.assertRaises(ValueError):
                builder.nominal_groups(manifest, compiler_sha256='c' * 64, cold_report_sha256='d' * 64)
            self.assertFalse((manifest.parent / 'nominal-outer.json').exists())

    def test_changed_actual_image_refuses_before_group_publication(self):
        with current_fixture() as data:
            manifest = nominal_data(data)
            put(manifest.parent / 'types.image.bin', b'changed image bytes')
            with self.assertRaisesRegex(ValueError, 'semantic image differs'):
                builder.nominal_groups(manifest, compiler_sha256='c' * 64, cold_report_sha256='d' * 64)
            self.assertFalse((manifest.parent / 'nominal-outer.json').exists())

    def test_same_image_pin_without_unique_embedded_body_refuses(self):
        with current_fixture() as data:
            manifest = nominal_data(data, duplicate=True)
            with self.assertRaisesRegex(ValueError, 'exactly its admitted HIA image'):
                builder.nominal_groups(manifest, compiler_sha256='c' * 64, cold_report_sha256='d' * 64)

    def test_metadata_publication_never_replaces_an_existing_group(self):
        with current_fixture() as data:
            manifest = nominal_data(data)
            path = manifest.parent / 'nominal-types.json'
            put(path, b'keep original group')
            with self.assertRaisesRegex(ValueError, 'must be new'):
                builder.nominal_groups(manifest, compiler_sha256='c' * 64, cold_report_sha256='d' * 64)
            self.assertEqual(path.read_bytes(), b'keep original group')

    def test_cloned_chain_retains_every_original_role_and_adds_all_six(self):
        with current_fixture() as data:
            additions = {name: data.root / (name + '.json') for name in builder.TYPED_HELPERS}
            # The ordinary current Worker lacks only the newly selected typed roles.
            retained = [row for row in data.entries if row['selector'] not in builder.TYPED_HELPERS]
            data.helpers['helpers'] = retained
            data.worker['base_bundle_sha256'] = put(data.root / 'helpers.json', wire(data.helpers))
            old_pin = put(data.root / 'worker.json', wire(data.worker))
            original_worker = (data.root / 'worker.json').read_bytes()
            original_helpers = (data.root / 'helpers.json').read_bytes()
            profile, pin = builder.extend_current_chain(data.root / 'worker.json', old_pin, additions)
            self.assertEqual((data.root / 'worker.json').read_bytes(), original_worker)
            self.assertEqual((data.root / 'helpers.json').read_bytes(), original_helpers)
            clone = json.loads(profile.read_bytes())
            for key, value in data.worker.items():
                if key not in ('base_bundle', 'base_bundle_sha256'):
                    self.assertEqual(clone[key], value)
            leaf = json.loads((data.root / clone['base_bundle']).read_bytes())
            self.assertEqual(leaf['helpers'][:len(retained)], retained)
            self.assertEqual({row['selector'] for row in leaf['helpers']},
                             {row['selector'] for row in retained} | set(builder.TYPED_HELPERS))
            data.profile.update(worker_bundle=profile.name, worker_bundle_sha256=pin)
            selected_pin = put(data.root / 'typed-worker.json', wire(data.profile))
            with authority.native_helpers_scope(str(data.root / 'typed-worker.json'), selected_pin) as active:
                active.check()

    def test_existing_helper_cannot_be_silently_replaced(self):
        with current_fixture() as data:
            additions = {name: data.root / (name + '.json') for name in builder.TYPED_HELPERS}
            selector = builder.TYPED_HELPERS[0]
            value = json.loads(additions[selector].read_bytes())
            value['compiler_sha256'] = 'f' * 64
            separate = data.root / 'different-typed-helper.json'
            put(separate, wire(value))
            additions[selector] = separate
            pin = sha256((data.root / 'worker.json').read_bytes()).hexdigest()
            with self.assertRaisesRegex(ValueError, 'replace an existing helper identity'):
                builder.extend_current_chain(data.root / 'worker.json', pin, additions)
            self.assertFalse((data.root / 'helpers-typed-current.json').exists())

    def test_incomplete_six_role_build_never_creates_a_new_base(self):
        with current_fixture() as data:
            with self.assertRaisesRegex(ValueError, 'exactly its six'):
                builder.extend_current_chain(data.root / 'worker.json', 'a' * 64, {})
            self.assertFalse((data.root / 'helpers-typed-current.json').exists())

    def test_real_cold_gate_refuses_inert_inputs_before_first_output(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            compiler, cold, package = (root / name for name in ('compiler', 'cold.json', 'package'))
            put(compiler, b'inert fixture compiler')
            put(cold, b'{}\n')
            package_pin = put(package, b'inert fixture package')
            output = root / 'worker'
            with self.assertRaises(ValueError):
                builder.build(output, compiler, cold, package, package_pin)
            self.assertFalse(output.exists())


if __name__ == '__main__':
    unittest.main()
