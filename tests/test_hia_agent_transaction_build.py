"""Check the original Store transaction packet grammar and explicit selection."""
import struct
import unittest

from hepta.hia_agent_assembly import assemble_program
from hepta.hia_program_runtime import _Machine, _Owner, _View
from tools.build_hia_agent_batch_commit import VARIANTS, build
from tools.generate_hia_agent_transaction_build import OUTPUT, ROLES, generate
from tools.hia_agent_transaction_native_build import PROFILES, check_wire
from tools.qualify_hia_native_store import qualify


class AgentTransactionBuildTests(unittest.TestCase):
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

    def test_wire_and_component_count_are_fixed(self):
        self.assertEqual(generate(), OUTPUT.read_bytes())
        self.assertEqual(set(PROFILES), set(VARIANTS))
        self.assertEqual(set(ROLES), {profile[0].decode() for profile in PROFILES.values()})
        for kind, (mode, order, _, _) in PROFILES.items():
            tag, extents = ROLES[mode.decode()]
            self.assertEqual(tag, VARIANTS[kind][1])
            self.assertEqual(order, tuple(VARIANTS[kind][4]))
            self.assertEqual(len(order), len(extents))
            parts = [bytes([1 + i]) * n for i, n in enumerate(extents)]
            wire = tag + struct.pack('<' + 'Q' * len(parts), *extents) + b''.join(parts)
            check_wire(wire, tag, parts)
            for bad in (wire[:7], wire + b'x', wire[:-1] + b'x', b'x' + wire[1:],
                        wire[:8] + b'\0' * 8 + wire[16:]):
                with self.assertRaises(ValueError):
                    check_wire(bad, tag, parts)

    def test_hia_rejects_partial_or_crossed_records_without_writing(self):
        for mode, (_, extents) in ROLES.items():
            parts = [bytes([1 + i]) * n for i, n in enumerate(extents)]
            records = b''.join(struct.pack('<Q', len(raw)) + raw for raw in parts)
            request = b'F' + mode.encode() + records
            for bad in (request[:-1], request+b'x', b'F?'+records, b'X'+request[1:]):
                self.invoke(bad)
            for other in set(ROLES) - {mode}:
                self.invoke(b'F' + other.encode() + records)
            pos = 2
            for size in extents:
                damaged = bytearray(request)
                damaged[pos] ^= 1
                self.invoke(damaged)
                pos += size + 8
            self.invoke(request, capacity=8+len(records)-1, code=0xfffffffe)

    def test_unpaired_selection_is_refused_before_io(self):
        for kind in VARIANTS:
            for key in ('source_builder_manifest', 'source_builder_manifest_sha256'):
                with self.assertRaisesRegex(ValueError, 'manifest and its SHA256'):
                    build(None, None, None, kind=kind, **{key: 'missing'})
        for key in ('transaction_source_builder_manifest', 'transaction_source_builder_manifest_sha256'):
            with self.assertRaisesRegex(ValueError, 'manifest and its SHA256'):
                qualify(None, None, None, **{key: 'missing'})
