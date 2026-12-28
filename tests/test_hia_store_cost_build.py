"""Exercise cost packets, guarded ABI calls and explicit CLI selection."""
import ctypes
import struct
import unittest

from hepta.hia_agent_assembly import assemble_program
from hepta.hia_program_runtime import _Machine, _Owner, _View
from tools.build_hia_agent_store_cost_sequence import build
from tools.generate_hia_store_cost_build import IMAGE_BYTES, OBJECT_BYTES, OUTPUT, generate
from tools.hia_store_cost_native_build import check_embed, check_link, checked_entry
from tools.qualify_hia_native_store import qualify


class StoreCostBuildTests(unittest.TestCase):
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

    def test_author_and_hia_role_are_exact(self):
        self.assertEqual(generate(), OUTPUT.read_bytes())
        for role in (0, 1):
            request = bytes((65, role))
            self.invoke(request, struct.pack('<Q', role))
            self.invoke(request, capacity=7, code=0xfffffffe)
        for bad in (b'A', b'A02', b'A\x02', b'B\x00', b'A\x80'):
            self.invoke(bad)

    def test_hia_checks_every_length_before_writing(self):
        for tag, lengths, header in ((b'E', (IMAGE_BYTES,), 47), (b'L', OBJECT_BYTES, 38)):
            body = b''.join(struct.pack('<Q', n) + bytes(n) for n in lengths)
            request = tag + body
            for bad in (request[:-1], request + b'X', b'?' + body, b'E' + body if tag == b'L' else b'L' + body):
                self.invoke(bad)
            pos = 1
            for n in lengths:
                bad = bytearray(request)
                bad[pos] ^= 1
                self.invoke(bad)
                pos += 8 + n
            size = header + sum(lengths) + (24 if tag == b'L' else 0)
            self.invoke(request, capacity=size-1, code=0xfffffffe)

    def test_headers_object_lengths_contents_and_order(self):
        raw = b'unit'
        embed = struct.pack('<8s3Q', b'HIAEMB01', 15, len(raw), 0) + b'component_image' + raw
        objects = (b'obj1', b'obj2', b'obj3')
        link = struct.pack('<8s3Q', b'HIALNK01', 3, 6, 0) + b'_start'
        link += b''.join(struct.pack('<Q', len(obj)) + obj for obj in objects)
        for check, packet, parts in ((check_embed, embed, raw), (check_link, link, objects)):
            check(packet, parts)
            for i in range(len(packet)):
                bad = bytearray(packet)
                bad[i] ^= 1
                with self.assertRaises(ValueError):
                    check(bytes(bad), parts)
            for bad in (packet[:-1], packet + b'X'):
                with self.assertRaises(ValueError):
                    check(bad, parts)
        with self.assertRaises(ValueError):
            check_link(link, objects[::-1])

    def test_short_results_modified_buffers_and_guards(self):
        class Image:
            def _entry(self, s, n, o, m, w, size):
                if change is not None:
                    i, offset = change
                    ctypes.c_ubyte.from_address((s, o, w)[i] + offset).value = 0x31
                return count
        image = Image()
        change = None
        for count in (-1, 0, 5, 9):
            with self.assertRaises(ValueError):
                checked_entry(image, b'abcd', 8, 8, 4)
        count = 1
        self.assertEqual(checked_entry(image, b'abcd', 8, 0, 4)[0], b'\x00')
        for change in ((0, 0), (1, 1), (0, -1), (1, -1), (2, -1), (0, 4), (1, 8), (2, 8)):
            with self.assertRaises(ValueError):
                checked_entry(image, b'abcd', 8, 8, 4)

    def test_incomplete_selection_refuses_before_io(self):
        for key in ('source_builder_manifest', 'source_builder_manifest_sha256'):
            with self.assertRaisesRegex(ValueError, 'manifest and its SHA256'):
                build(None, None, None, **{key: 'missing'})
            with self.assertRaisesRegex(ValueError, 'manifest and its SHA256'):
                qualify(None, None, None, **{'cost_' + key: 'missing'})
