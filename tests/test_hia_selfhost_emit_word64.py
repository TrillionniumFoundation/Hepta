"""Byte ABI checks for the fixed-width selfhost emitter fast path."""
import ast
import struct
import unittest

from tools.generate_hia_selfhost import source_program


class EmitWord64Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        module = ast.parse(source_program())
        functions = [node for node in module.body
                     if isinstance(node, ast.FunctionDef)
                     and node.name in {'emit', 'emit_bytes', 'emit4', 'emit8'}]
        cls.code = compile(ast.Module(body=functions, type_ignores=[]),
                           'actual-selfhost-emitter-functions', 'exec')

    def invoke(self, phase, position, capacity, value, width):
        output = bytearray([0xa5] * capacity)
        state = bytearray(256)
        struct.pack_into('<I', state, 48, phase)
        struct.pack_into('<I', state, 56, position)
        writes = []

        def store(buffer, index, byte):
            if not 0 <= index < len(buffer):
                raise IndexError('buffer byte store')
            buffer[index] = byte & 255
            writes.append(('byte', index))

        def word_store(buffer, index, word):
            if not 0 <= index <= len(buffer) - 8:
                raise IndexError('buffer word store')
            struct.pack_into('<Q', buffer, index, word)
            writes.append(('word', index))

        env = {'u64': int, 'mutbuf': bytearray, 'length': len,
               'store': store, 'word_store': word_store,
               'byte': lambda b, at: b[at],
               'state_get32': lambda b, at: struct.unpack_from('<I', b, at)[0],
               'state_put32': lambda b, at, x: struct.pack_into('<I', b, at, x),
               'get': lambda b, at: struct.unpack_from('<Q', b, at)[0],
               'put': lambda b, at, x: struct.pack_into('<Q', b, at, x)}
        exec(self.code, env)
        trapped = False
        try:
            env['emit_bytes'](output, state, value, width)
        except IndexError:
            trapped = True
        return output, struct.unpack_from('<I', state, 56)[0], writes, trapped

    def test_full_range_little_endian_bytes_and_adjacent_bytes(self):
        values = (0, 1, 255, 256, 0x0123456789abcdef,
                  0x8000000000000000, 0xffffffffffffffff)
        for position in range(16):
            for value in values:
                for width in (0, 1, 4, 7, 8, 9):
                    with self.subTest(position=position, value=value, width=width):
                        output, end, writes, trapped = self.invoke(2, position, 40, value, width)
                        expected = bytearray([0xa5] * 40)
                        expected[position:position + width] = value.to_bytes(8, 'little')[:width].ljust(width, b'\0')
                        self.assertFalse(trapped)
                        self.assertEqual(output, expected)
                        self.assertEqual(end, position + width)
                        if width == 8:
                            self.assertEqual(writes, [('word', position)])

    def test_scan_and_layout_phases_do_not_write_output(self):
        for phase in (0, 1):
            for capacity in (0, 3, 16):
                for position in (0, 3, 16):
                    output, end, writes, trapped = self.invoke(phase, position, capacity, 0x0123456789abcdef, 8)
                    self.assertFalse(trapped)
                    self.assertEqual(output, bytes([0xa5]) * capacity)
                    self.assertEqual(writes, [])
                    self.assertEqual(end, position if phase == 0 else position + 8)

    def test_short_capacity_preserves_prefix_and_counter_before_trap(self):
        value = 0x0123456789abcdef
        for position in range(4):
            for available in range(8):
                output, end, writes, trapped = self.invoke(2, position, position + available, value, 8)
                self.assertTrue(trapped)
                self.assertEqual(output, bytes([0xa5]) * position + value.to_bytes(8, 'little')[:available])
                self.assertEqual(end, position + available)
                self.assertEqual(writes, [('byte', position + i) for i in range(available)])


if __name__ == '__main__':
    unittest.main()
