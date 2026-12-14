"""Exercise the real one-shot carrier boundary used by the private installer."""
from __future__ import annotations
from pathlib import Path
import struct
from types import SimpleNamespace
import unittest
from hepta.hia_agent_assembly import assemble_program
from tests.test_hia_worker_compiler_install_config import run_policy
from tools import generate_hia_worker_compiler_install_carrier as carrier
from tools import generate_hia_worker_compiler_install_config as config
from tools.generate_hia_worker_install_recipes import WorkerRecipe

ROOT = Path(__file__).resolve().parents[1]

class Values:
    def literal(self, value): return value
    def concat(self, *parts): return b''.join(parts)
    def length(self, value): return struct.pack('<Q', len(value))
    def q(self, *values): return struct.pack('<' + 'Q' * len(values), *values)
    def node(self, op, args):
        if op == 15:
            value, start, size = args
            return value[start:start + size]
        if op == 8:
            if args[0] != args[1]:
                raise AssertionError('complete carrier extent differs')
            return 0
        raise AssertionError('unexpected byte reconstruction operation')

class WorkerCompilerInstallCarrierTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.program = assemble_program((ROOT / carrier.SOURCE).read_bytes())

    def invoke(self, wire, capacity=1 << 20):
        return run_policy(self.program, wire, capacity, 16, fill=0xa5)

    def test_retained_packer_matches_author_and_preserves_application_bounds(self):
        self.assertEqual((ROOT / carrier.SOURCE).read_text(), carrier.render())
        self.assertEqual((carrier.WIRE_BYTES, carrier.OUTPUT_BYTES, carrier.WORKSPACE_BYTES),
                         (262176, 262144, 131072))
        self.assertEqual(carrier.OUTPUT_BYTES, config.OUTPUT_BYTES)
        self.assertEqual(carrier.WORKSPACE_BYTES, config.WORKSPACE_BYTES)

    def test_hia_packer_and_independent_full_elf_bytes_agree(self):
        prefix, calls = carrier.application_template()
        for image in (b'\xc3', b'\xb8\x01\x00\x00\x00\xc3', bytes(range(256))):
            with self.subTest(size=len(image)):
                wire = struct.pack('<8sQ', carrier.MAGIC, len(image)) + image
                count, actual = self.invoke(wire)
                expected = carrier.expected_filter_elf(Values(), prefix, calls, image)
                independent = bytearray(prefix + image)
                struct.pack_into('<2Q', independent, 96, len(independent), len(independent))
                at, = calls
                struct.pack_into('<i', independent, at, len(prefix) - at - 4)
                self.assertEqual((count, actual), (len(independent), bytes(independent)))
                self.assertEqual(actual, expected)

    def test_malformed_packer_frames_and_capacity_are_refused(self):
        image = b'\xc3'
        valid = struct.pack('<8sQ', carrier.MAGIC, len(image)) + image
        for wire in (b'', carrier.MAGIC, b'WRONG001' + valid[8:],
                     struct.pack('<8sQ', carrier.MAGIC, 0),
                     struct.pack('<8sQ', carrier.MAGIC, 2) + image,
                     valid + b'x', valid + bytes(1 << 20)):
            with self.subTest(size=len(wire)):
                self.assertEqual(self.invoke(wire)[0], 0xffffffff)
        size = len(carrier.application_template()[0]) + len(image)
        self.assertEqual(self.invoke(valid, size - 1)[0], 0xfffffffe)

    def test_pure_config_is_never_substituted_for_the_stateful_policy(self):
        recipe = WorkerRecipe('03')
        carrier.build_carrier(recipe)
        policies = []
        for op, _, args, raw in recipe.nodes:
            if op != 1 or args != (int.from_bytes(b'HIAKOBJ1', 'little'),):
                continue
            count, = struct.unpack_from('<Q', raw)
            at = 8
            named = {}
            for _ in range(count):
                key_size, path_size = struct.unpack_from('<2Q', raw, at)
                at += 16
                key = raw[at:at + key_size].decode()
                at += key_size
                named[key] = raw[at:at + path_size].decode()
                at += path_size
            self.assertEqual(at, len(raw))
            policies.append(named['source_build_policy.hepta'])
        self.assertEqual(policies, ['examples/hia_bootstrap/source_native_filter_pack.hepta'])
        self.assertNotIn(config.SOURCE, policies)
        self.assertIn(config.SOURCE, recipe.compiled)
        self.assertIn(carrier.SOURCE, recipe.compiled)
        self.assertEqual([args[1] for op, _, args, _ in recipe.nodes if op == 6], [3, 0])

    def test_retired_protocol_and_bad_template_cannot_construct_carriers(self):
        with self.assertRaisesRegex(ValueError, 'protocol 03'):
            carrier.build_carrier(SimpleNamespace(protocol=SimpleNamespace(number='02')))
        prefix, calls = carrier.application_template()
        changed = bytearray(prefix)
        changed[calls[0] - 1] = 0x90
        with self.assertRaisesRegex(ValueError, 'call site'):
            carrier.expected_filter_elf(Values(), bytes(changed), calls, b'\xc3')

if __name__ == '__main__':
    unittest.main()
