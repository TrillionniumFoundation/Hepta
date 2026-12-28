"""Exercise HCL1 manifest rendering and paired selection without a fixture fallback."""
import json
import unittest

from hepta.hia_agent_assembly import assemble_program
from hepta.hia_program_runtime import _Machine, _Owner, _View
from tools.build_hia_core_loan_module_linker import build as linker
from tools.build_hia_core_loan_module_object import build as producer
from tools.generate_hia_core_loan_module_build import OUTPUT, generate
from tools.hia_core_loan_module_native_build import ROLES
from tools.qualify_hia_core_loan_modules import qualify


class CoreLoanBuildTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.program = assemble_program(OUTPUT.read_bytes())

    def invoke(self, request, expected=None, *, capacity=2048, code=0xffffffff):
        untouched = b'\xa5' * capacity
        owners = [_Owner(-1, bytearray(request)), _Owner(-2, bytearray(untouched)),
                  _Owner(-3, bytearray(b'\xa5' * 8))]
        vm = _Machine(self.program, 4_000_000, 64 << 20, None, 128)
        count, = vm.invoke(self.program.as_dict()['functions'][0],
                           [_View(owner, i != 0) for i, owner in enumerate(owners)])
        self.assertEqual(owners[0].data, request)
        self.assertEqual(count, code if expected is None else len(expected))
        value = expected or b''
        self.assertEqual(owners[1].data, value + untouched[len(value):])

    def test_render_full_historical_schemas(self):
        self.assertEqual(generate(), OUTPUT.read_bytes())
        for name, (tag, _) in ROLES.items():
            keys = bytes(range(96))
            value = {'compiler_sha256': keys[:32].hex(), 'image_sha256': keys[32:64].hex(),
                     'image_path': name + '.image.bin', 'schema': 'hepta.hia.' + name + '-native.v1',
                     'source_sha256': keys[64:].hex()}
            expected = (json.dumps(value, sort_keys=True, indent=2) + '\n').encode()
            self.invoke(tag + keys, expected)
            self.invoke(tag + keys, expected, capacity=len(expected))
            self.invoke(tag + keys, capacity=len(expected)-1, code=0xfffffffe)

    def test_discriminator_and_length_refusals_are_atomic(self):
        self.invoke(b'')
        for tag, _ in ROLES.values():
            for size in (0, 1, 32, 64, 95, 97, 128, 1023):
                self.invoke(tag + bytes(size))
        for value in (0, 1, 65, 129, 144, 147, 255):
            self.invoke(bytes([value]) + bytes(96))

    def test_partial_selection_fails_before_opening_any_path(self):
        for entry in (qualify, linker, producer):
            for option in ('source_builder_manifest', 'source_builder_manifest_sha256'):
                with self.assertRaisesRegex(ValueError, 'manifest and SHA256 together'):
                    entry(None, None, None, **{option: 'missing'})
