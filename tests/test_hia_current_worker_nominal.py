"""Real transport refusal and complete-source controls for nominal construction.

The three tiny native subjects test only the disposable loader. They are not
compiler outputs, constructed nominal products, or installed Worker subjects.
"""
from hashlib import sha256
from pathlib import Path
import json
import os
import struct
import sys
import tempfile
import unittest
from unittest.mock import patch

from tools import hia_current_worker_nominal as nominal
from tools import hia_current_worker_native_build as construction
from tools import hia_current_worker_product_child as child
from tools import hia_current_worker_controller_products as controller
from tools import hia_selfhost_process_owner as owner
from tools import hia_current_worker_producer_prelude as c
from hepta.hia_agent_assembly import assemble_program

ROOT = Path(__file__).resolve().parents[1]

def write(path, raw):
    with path.open('xb') as stream:
        stream.write(raw)
        os.fchmod(stream.fileno(), 0o400)

def run_fixture(root, name, native):
    folder = root / name; folder.mkdir(mode=0o700)
    image = root / (name + '.image.bin'); write(image, native)
    wire = bytes(8); write(folder / 'input.bin', wire)
    request = {'schema': child.SCHEMA, 'view': 'nominal-object', 'image': str(image),
      'image_sha256': sha256(native).hexdigest(), 'input': str(folder / 'input.bin'),
      'input_sha256': sha256(wire).hexdigest(), 'output_directory': str(folder)}
    write(folder / 'request.json', c.encoded(request))
    result = owner.run_owned([sys.executable, '-I', '-S', '-B', str(ROOT / construction.CHILD),
        str(folder / 'request.json')], cwd=folder, env=construction.ENV,
        stdout_path=folder / 'stdout.bin', stderr_path=folder / 'stderr.bin',
        receipt_path=folder / 'owner.json', qualification_seconds=20, cleanup_seconds=3)
    write(folder / 'OWNER_RETURN.json', c.encoded(result))
    return folder, image, wire, result

class NativeConstructionTransportTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temporary = tempfile.TemporaryDirectory(prefix='hia-current-native-transport-')
        cls.root = Path(cls.temporary.name).resolve()
        # Fixed x86-64 ABI fixtures. None is a HIA application or product.
        cls.good = run_fixture(cls.root, 'good', bytes.fromhex('b803000000c3'))
        cls.changed_source = run_fixture(cls.root, 'changed-source', bytes.fromhex('c60741b801000000c3'))
        cls.changed_canary = run_fixture(cls.root, 'changed-canary', bytes.fromhex('c642ff00b801000000c3'))
    @classmethod
    def tearDownClass(cls):
        cls.temporary.cleanup()
    def test_exact_original_closed_views(self):
        self.assertEqual(child.VIEWS['nominal-object'], (8, 65608, 0))
        self.assertEqual(child.VIEWS['nominal-embed'], (1 << 20, 1 << 20, 0))
        self.assertEqual(child.VIEWS['nominal-link'], (64 << 20, 8 << 20, 16 << 20))
        self.assertEqual(child.VIEWS['safe-seven-pack'], ((8 << 20) + 64, 8 << 20, 0))
        self.assertEqual(set(child.VIEWS), {'nominal-object', 'nominal-embed', 'nominal-link',
                                         'safe-seven-pack', 'typed-coordinator', 'typed-manifest'})
    def test_actual_subject_owner_and_full_buffers(self):
        folder, image, wire, result = self.good
        self.assertEqual(result['status'], 'OWNED_PROCESS_COMPLETED')
        self.assertEqual(result['supervisor_returncode'], 0)
        self.assertEqual(result['returncode'], 0)
        self.assertTrue(result['cleanup']['observed_echild'])
        receipt = json.loads((folder / 'CALL.json').read_bytes())
        self.assertEqual(receipt['result_u64'], 3)
        self.assertEqual((folder / 'output.bin').read_bytes(), bytes(65608))
        self.assertEqual((folder / 'source-after.bin').read_bytes(), wire)
        self.assertEqual((folder / 'workspace.bin').read_bytes(), b'')
        self.assertEqual(receipt['limits']['cpu_seconds'], 10)
        self.assertEqual(receipt['limits']['address_bytes'], 256 << 20)
        capture = controller.Capture()
        product, evidence = construction.read_call(capture, folder, 'nominal-object', image,
            image.read_bytes(), wire, (ROOT / construction.OWNER).read_bytes())
        self.assertEqual(product, bytes(3))
        self.assertEqual(evidence['view'], 'nominal-object')
        capture.close()
    def test_actual_source_write_is_refused_with_cleanup(self):
        folder, _, _, result = self.changed_source
        self.assertEqual(result['status'], 'QUALIFICATION_FAILED')
        self.assertEqual(result['supervisor_returncode'], 1)
        self.assertTrue(result['cleanup']['observed_echild'])
        self.assertIn(b'immutable input, canary or output tail', (folder / 'stderr.bin').read_bytes())
        self.assertFalse((folder / 'CALL.json').exists())
    def test_actual_canary_write_is_refused_with_cleanup(self):
        folder, _, _, result = self.changed_canary
        self.assertEqual(result['status'], 'QUALIFICATION_FAILED')
        self.assertEqual(result['supervisor_returncode'], 1)
        self.assertTrue(result['cleanup']['observed_echild'])
        self.assertIn(b'immutable input, canary or output tail', (folder / 'stderr.bin').read_bytes())
        self.assertFalse((folder / 'CALL.json').exists())
    def test_original_owner_raw_and_return_relation(self):
        folder, _, _, result = self.good
        request = json.loads((folder / 'owner.json.request.json').read_bytes())
        capture = controller.Capture()
        relation = construction.checked_owner(capture, folder, request['command'], result,
                                              (ROOT / construction.OWNER).read_bytes())
        self.assertEqual(relation['returned'], result)
        capture.close()
    def test_false_success_and_supervisor_mismatch_are_refused(self):
        folder, _, _, result = self.good
        request = json.loads((folder / 'owner.json.request.json').read_bytes())
        for key, value in (('supervisor_returncode', 1), ('returncode', False),
                           ('status', 'OWNER_EXIT_MISMATCH_HOLD'), ('receipt_sha256', '0' * 64)):
            with self.subTest(key=key), self.assertRaises(ValueError):
                construction.checked_owner(controller.Capture(), folder, request['command'],
                    {**result, key: value}, (ROOT / construction.OWNER).read_bytes())
    def test_original_owner_budget_is_not_copied_or_extended(self):
        source = (ROOT / construction.DRIVER).read_text()
        self.assertIn('qualification_seconds=20, cleanup_seconds=3', source)
        self.assertNotIn('QUALIFICATION_SECONDS =', source)
        self.assertNotIn('setrlimit', source)
    def test_closed_private_names(self):
        for name in ('../x', '/x', '', '.', '..', 'with space', False, 'x' * 128):
            with self.subTest(name=name), self.assertRaises(ValueError): construction.fixed_name(name)

class CompleteNominalSourceTests(unittest.TestCase):
    def test_original_full_components_and_image_order(self):
        self.assertEqual(len(nominal.COMPONENTS), 22)
        self.assertEqual(len(nominal.IMAGE_LABELS), 21)
        self.assertEqual(list(nominal.IMAGE_LABELS)[:3], ['owner', 'render', 'nominal-json'])
        self.assertEqual(set(nominal.IMAGE_LABELS), set(nominal.COMPONENTS) - {'linker'})
        self.assertEqual(len(nominal.TEMPLATES), 3)
        self.assertEqual(len(nominal.ADAPTERS), 3)
    def test_all_actual_hia_source_inputs_parse(self):
        paths = (*nominal.COMPONENTS.values(), *nominal.TEMPLATES.values(), nominal.EMBED_SOURCE)
        self.assertEqual(len(paths), 26)
        for path in paths:
            with self.subTest(path=path):
                self.assertTrue(assemble_program((ROOT / path).read_bytes()).as_dict()['functions'])
    def test_every_declared_source_has_current_complete_bytes(self):
        self.assertEqual(len(nominal.SOURCE_INPUTS), len(set(nominal.SOURCE_INPUTS)))
        for path in nominal.SOURCE_INPUTS:
            with self.subTest(path=path): self.assertGreater((ROOT / path).stat().st_size, 0)
    def test_complete_static_object_binding(self):
        source = b'actual bounded adapter source'; obj = b'\x7fELF\x02\x01\x01' + bytes(57)
        record = struct.pack('<32s32sQ', sha256(source).digest(), sha256(obj).digest(), len(obj)) + obj
        self.assertEqual(nominal.static_object(record, source), obj)
        for at in (0, 32, 64, len(record) - 1):
            changed = bytearray(record); changed[at] ^= 1
            with self.subTest(at=at), self.assertRaises(ValueError): nominal.static_object(bytes(changed), source)
    def test_static_object_source_and_extent_refusals(self):
        for raw in (b'', bytes(72), bytes(72 + 65537)):
            with self.assertRaises(ValueError): nominal.static_object(raw, b's')
        with self.assertRaises(ValueError): nominal.static_object(bytes(73), b'different source')
    def test_embed_original_frame_and_closed_label(self):
        raw = b'opaque native image'; label = 'core_nominal_owner'
        self.assertEqual(nominal.embed_wire(label, raw), struct.pack('<8s3Q', b'HIAEMB01', len(label), len(raw), 0) + label.encode() + raw)
        for bad in ('other', '../owner', '', False):
            with self.assertRaises(ValueError): nominal.embed_wire(bad, raw)
        with self.assertRaises(ValueError): nominal.embed_wire(label, b'x' * (1 << 20))
    def test_link_requires_all_twenty_four_objects(self):
        objects = [bytes([i + 1]) for i in range(24)]
        wire = nominal.link_wire(objects)
        self.assertEqual(wire[:38], struct.pack('<8s3Q', b'HIALNK01', 24, 6, 0) + b'_start')
        self.assertEqual(wire[38:], b''.join(struct.pack('<Q', 1) + x for x in objects))
        for bad in (objects[:-1], objects + [b'other'], [b''] * 24):
            with self.assertRaises(ValueError): nominal.link_wire(bad)
    def test_read_admission_cannot_dispatch_a_product(self):
        with patch.object(nominal, 'Session', side_effect=ValueError('admit current source first')) as selected:
            with self.assertRaisesRegex(ValueError, 'admit current source first'):
                nominal.admit('/unused', {}, {}, {})
        self.assertFalse(selected.call_args.kwargs['execute'])
    def test_source_contract_keeps_worker_product_separate(self):
        source = (ROOT / nominal.DRIVER).read_text()
        self.assertIn("'hosted_backend_registered': False", source)
        self.assertNotIn('hia_nominal_selection', source)
        self.assertNotEqual(nominal.PREPARED_PATH, nominal.RECIPE_PATH)

if __name__ == '__main__':
    unittest.main()
