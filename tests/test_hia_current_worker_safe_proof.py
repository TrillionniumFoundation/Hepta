"""Source, ELF boundary and fixed native-transport controls for Safe construction.

The fixed child fixtures are not compiled Safe Core products or proof results.
"""
from hashlib import sha256
import json
import os
from pathlib import Path
import struct
import sys
import tempfile
import unittest
from unittest.mock import patch

from hepta.hia_agent_assembly import assemble_program
from tools import hia_current_worker_safe_proof as safe
from tools import hia_current_worker_native_build as construction
from tools import hia_current_worker_product_child as child
from tools import hia_current_worker_controller_products as controller
from tools import hia_current_worker_producer_prelude as c
from tools import hia_selfhost_process_owner as owner
from tools.hia_native_adapter_binding import elf_header, read_adapter_binding

ROOT = Path(__file__).resolve().parents[1]

def fixture():
    stub = bytearray(128)
    for hole in (4, 16): stub[hole - 1] = 0xe8
    binding = (sha256(stub).digest(), len(stub), (4, 16, 32))
    images = [bytes([index + 1]) * (9 + index) for index in range(7)]
    body, starts = bytearray(), []
    for raw in images:
        body.extend(bytes(-(len(stub) + len(body)) % 8))
        starts.append(len(body)); body.extend(raw)
    header = bytearray(elf_header()); total = len(header) + len(stub) + len(body)
    for at in (96, 104): struct.pack_into('<Q', header, at, total)
    for hole, at in zip((4, 16), starts[:2], strict=True):
        struct.pack_into('<i', stub, hole, len(stub) + at - hole - 4)
    for index, (at, raw) in enumerate(zip(starts[2:], images[2:], strict=True)):
        struct.pack_into('<2Q', stub, 32 + 16 * index, len(stub) + at - 32, len(raw))
    return bytes(header + stub + body), binding, images, starts

class SafeSourceAndELFTests(unittest.TestCase):
    def test_complete_declared_sources_and_actual_hia_parse(self):
        self.assertEqual(len(safe.SOURCE_INPUTS), len(set(safe.SOURCE_INPUTS)))
        names = [name for name in safe.SOURCE_INPUTS if name.endswith('.hepta')]
        self.assertEqual(len(names), 18)
        for name in safe.SOURCE_INPUTS:
            with self.subTest(path=name):
                raw = (ROOT / name).read_bytes(); self.assertTrue(raw)
                if name.endswith('.hepta'): self.assertTrue(assemble_program(raw).as_dict()['functions'])
    def test_current_kernel_is_not_an_old_proof_subject_switch(self):
        self.assertEqual(safe.SUBJECT[0], 'examples/hia_bootstrap/core_admission.hepta')
        source = (ROOT / safe.DRIVER).read_text()
        self.assertNotIn('proof_subject=True', source)
        self.assertNotIn('build_hia_core_admission_cli', source)
        self.assertIn("'core_cli_options_modified': False", source)
    def test_original_stage_bindings_include_proof_prefix(self):
        raw = (ROOT / safe.STAGE_ADAPTER).read_bytes()
        regular = read_adapter_binding((ROOT / safe.STAGE_PACKER).read_bytes(), raw, calls=3)
        proof = read_adapter_binding((ROOT / safe.OBLIGATION_PACKER).read_bytes(),
                                     safe.stage_adapter(raw, proof=True), calls=3)
        self.assertEqual(len(regular[2]), 3); self.assertEqual(len(proof[2]), 3)
        with self.assertRaises(ValueError):
            read_adapter_binding((ROOT / safe.OBLIGATION_PACKER).read_bytes(), raw, calls=3)
    def test_original_outer_binding_has_two_calls_and_full_role_table(self):
        binding = read_adapter_binding((ROOT / safe.PACKER).read_bytes(),
                                        (ROOT / safe.ADAPTER).read_bytes(), calls=3)
        self.assertEqual(len(binding[2]), 3)
        self.assertEqual(binding[2][2] % 8, 0)
        self.assertLessEqual(binding[2][2] + 80, binding[1])
    def test_proof_subject_exact_original_frame(self):
        self.assertEqual(safe.subject_wire(b'kernel', b'formatter'),
          struct.pack('<8s2Q', b'HIACPS01', 6, 9) + b'kernelformatter')
    def test_proof_subject_rejects_empty_oversize_and_wrong_types(self):
        for a, b in ((b'', b'x'), (False, b'x'), (b'x', bytearray(b'y')),
                     (b'x' * (1 << 20), b'y')):
            with self.subTest(a_type=type(a)), self.assertRaises(ValueError): safe.subject_wire(a, b)
    def test_three_stage_exact_original_frame(self):
        self.assertEqual(safe.stage_wire((b'a', b'bc', b'def')),
          struct.pack('<8s3Q', b'HIAEBPK1', 1, 2, 3) + b'abcdef')
        self.assertEqual(tuple(safe.STAGES), ('binder', 'machine', 'observations', 'obligation'))
    def test_three_stage_rejects_missing_extra_and_capacity(self):
        for images in ((b'x',) * 2, (b'x',) * 4, (b'', b'x', b'x'),
                       (b'x' * (1 << 20), b'y', b'z'), {0: b'x'}):
            with self.subTest(kind=type(images)), self.assertRaises(ValueError): safe.stage_wire(images)
    def test_seven_frame_keeps_all_sizes_and_order(self):
        images = [bytes([i]) * (i + 1) for i in range(7)]
        self.assertEqual(safe.outer_wire(images), struct.pack('<8Q', safe.MAGIC, *map(len, images)) + b''.join(images))
        self.assertEqual(safe.MAGIC.to_bytes(8, 'little'), b'HIAPKP01')
    def test_seven_frame_refuses_nonexact_domain(self):
        for images in ([b'x'] * 6, [b'x'] * 8, [b'x'] * 6 + [b''],
                       [b'x'] * 6 + [b'x' * ((1 << 20) + 1)], [b'x'] * 6 + [False]):
            with self.subTest(count=len(images)), self.assertRaises(ValueError): safe.outer_wire(images)
    def test_full_seven_component_elf_placement(self):
        binary, binding, images, _ = fixture()
        safe.check_placement(binary, binding, images)
    def test_elf_component_table_call_and_opaque_byte_tampering_refused(self):
        binary, binding, images, starts = fixture()
        for at in [176 + 4, 176 + 32, 176 + 48, 176 + 96,
                   *(176 + 128 + start for start in starts)]:
            changed = bytearray(binary); changed[at] ^= 1
            with self.subTest(offset=at), self.assertRaises(ValueError):
                safe.check_placement(bytes(changed), binding, images)
    def test_role_table_cannot_leave_original_stub(self):
        binary, binding, images, _ = fixture()
        for table in (-8, 33, 56, 1 << 20):
            with self.subTest(table=table), self.assertRaises(ValueError):
                safe.check_placement(binary, (binding[0], binding[1], (4, 16, table)), images)
    def test_proof_variant_is_exact_bool(self):
        raw = (ROOT / safe.STAGE_ADAPTER).read_bytes()
        self.assertEqual(safe.stage_adapter(raw), raw)
        self.assertEqual(safe.stage_adapter(raw, proof=True), b'.set proof_transport, 1\n' + raw)
        for flag in (1, 0, 'yes', None):
            with self.assertRaises(ValueError): safe.stage_adapter(raw, proof=flag)
    def test_read_admission_cannot_dispatch_native_products(self):
        with patch.object(safe, 'Session', side_effect=ValueError('current source admission first')) as selected:
            with self.assertRaisesRegex(ValueError, 'current source admission first'):
                safe.admit('/unused', {}, {}, {})
        self.assertFalse(selected.call_args.kwargs['execute'])
    def test_closed_original_views_and_separate_prepared_stages(self):
        self.assertEqual(child.VIEWS['safe-seven-pack'], ((8 << 20) + 64, 8 << 20, 0))
        self.assertEqual(safe.ROLE_TABLE, 80)
        self.assertNotEqual(safe.PREPARED_PATH, safe.RECIPE_PATH)
        self.assertEqual(safe.PRODUCT, 'hia-safe-core-prove')

def write(path, raw):
    with path.open('xb') as stream:
        stream.write(raw); os.fchmod(stream.fileno(), 0o400)

def run_fixture(root, name, native):
    folder = root / name; folder.mkdir(mode=0o700)
    image = root / (name + '.image.bin'); write(image, native)
    wire = safe.outer_wire([b'opaque'] * 7); write(folder / 'input.bin', wire)
    request = {'schema': child.SCHEMA, 'view': 'safe-seven-pack', 'image': str(image),
      'image_sha256': sha256(native).hexdigest(), 'input': str(folder / 'input.bin'),
      'input_sha256': sha256(wire).hexdigest(), 'output_directory': str(folder)}
    write(folder / 'request.json', c.encoded(request))
    result = owner.run_owned([sys.executable, '-I', '-S', '-B', str(ROOT / construction.CHILD),
        str(folder / 'request.json')], cwd=folder, env=construction.ENV,
        stdout_path=folder / 'stdout.bin', stderr_path=folder / 'stderr.bin',
        receipt_path=folder / 'owner.json', qualification_seconds=20, cleanup_seconds=3)
    write(folder / 'OWNER_RETURN.json', c.encoded(result))
    return folder, image, wire, result

class ActualWideTransportTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temporary = tempfile.TemporaryDirectory(prefix='hia-current-safe-wide-')
        root = Path(cls.temporary.name).resolve()
        cls.good = run_fixture(root, 'good', bytes.fromhex('b803000000c3'))
        cls.zero = run_fixture(root, 'zero', bytes.fromhex('31c0c3'))
    @classmethod
    def tearDownClass(cls): cls.temporary.cleanup()
    def test_actual_full_eight_mib_output_and_owner(self):
        folder, image, wire, result = self.good
        self.assertEqual(result['status'], 'OWNED_PROCESS_COMPLETED')
        self.assertEqual(result['supervisor_returncode'], 0)
        self.assertTrue(result['cleanup']['observed_echild'])
        self.assertEqual((folder / 'output.bin').stat().st_size, 8 << 20)
        capture = controller.Capture()
        product, evidence = construction.read_call(capture, folder, 'safe-seven-pack', image,
            image.read_bytes(), wire, (ROOT / construction.OWNER).read_bytes())
        self.assertEqual(product, bytes(3)); self.assertEqual(evidence['view'], 'safe-seven-pack')
        capture.close()
    def test_actual_zero_result_is_refused_with_complete_cleanup(self):
        folder, _, _, result = self.zero
        self.assertEqual(result['status'], 'QUALIFICATION_FAILED')
        self.assertEqual(result['supervisor_returncode'], 1)
        self.assertTrue(result['cleanup']['observed_echild'])
        self.assertFalse((folder / 'CALL.json').exists())

if __name__ == '__main__': unittest.main()
