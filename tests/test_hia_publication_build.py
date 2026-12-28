"""Check native publisher framing and its pre-publication refusal boundaries."""
import struct
import unittest

from hepta.hia_agent_assembly import assemble_program
from hepta.hia_program_runtime import _Machine, _Owner, _View
from tools.build_hia_artifact_publication import build
from tools.generate_hia_publication_build import OUTPUT, generate
from tools.hia_publication_native_build import check_frame


def record(data):
    return struct.pack('<Q', len(data)) + data


class PublicationBuildTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.program = assemble_program(OUTPUT.read_bytes())

    def invoke(self, data, expected=None, capacity=512, status=0xffffffff):
        before = b'\xa5' * capacity
        owners = [_Owner(-1, bytearray(data)), _Owner(-2, bytearray(before)), _Owner(-3, bytearray(8))]
        machine = _Machine(self.program, 2_000_000, 64 << 20, None, 128)
        count, = machine.invoke(self.program.as_dict()['functions'][0],
                                [_View(item, i != 0) for i, item in enumerate(owners)])
        self.assertEqual(owners[0].data, data)
        self.assertEqual(count, status if expected is None else len(expected))
        value = expected or b''
        self.assertEqual(owners[1].data, value + before[len(value):])

    def test_generator_and_profile_only_change_the_original_module(self):
        self.assertEqual(generate(), OUTPUT.read_bytes())
        header = b'hia-asm.v1 hepta.hia.program.v8 artifact_publication_packer\n'
        body = b'fn test\n\0\xff'
        profile = b'hia-asm.v1 hepta.hia.program.v8 selfhost_exec\n' + body
        self.invoke(b'P' + header + body, profile, capacity=len(profile))
        self.invoke(b'P' + header + body, capacity=len(profile)-1, status=0xfffffffe)
        for bad in (b'', b'P', b'P' + header, b'P' + header.replace(b'v8', b'v9') + body,
                    b'P' + header.replace(b'packer', b'policy') + body, b'X' + header + body):
            self.invoke(bad)

    def test_frame_two_bounded_records_and_echo_checks(self):
        policy, sha = b'policy\xff', b'\x00stream'
        request = b'F' + record(policy) + record(sha)
        original = struct.pack('<8s2Q', b'HIAPUB01', len(policy), len(sha)) + policy + sha
        self.invoke(request, original, capacity=len(original))
        self.invoke(request, capacity=len(original)-1, status=0xfffffffe)
        check_frame(original, policy, sha)
        for at in (0, 8, 16, 24, len(original)-1):
            changed = bytearray(original)
            changed[at] ^= 1
            with self.assertRaises(ValueError):
                check_frame(bytes(changed), policy, sha)
        for bad in (b'F', b'F' + record(policy), request[:-1], request + b'!',
                    b'F' + b'\xff' * 8 + record(sha), b'F' + record(policy) + b'\xff' * 8 + b'x',
                    b'F' + record(b'') + record(sha), b'F' + record(policy) + record(b'')):
            self.invoke(bad)

    def test_pins_are_paired_before_any_io(self):
        for options in ({'source_builder_manifest': 'builder'}, {'source_builder_manifest_sha256': 'a' * 64}):
            with self.assertRaisesRegex(ValueError, 'selected together'):
                build(None, None, None, **options)
