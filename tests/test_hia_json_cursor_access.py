"""Finite append-byte alias, trap-order and complete-source controls."""
import ast
import struct
import unittest

from tools import hia_json_cursor_access as candidate

MASK = (1 << 64) - 1


class Word(int):
    def __add__(self, other):
        return Word((int(self) + int(other)) & MASK)


class JsonCursorAccessTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.code = {guarded: compile(ast.parse(candidate.helper_source(guarded=guarded)),
                                    'actual-append-byte-author', 'exec')
                    for guarded in (False, True)}

    def invoke(self, guarded, *, workspace_length, output_length, index, value,
               alias=False, output_offset=0):
        backing = bytearray((i * 37 + 11) & 255 for i in range(96))
        struct.pack_into('<Q', backing, 56, index)
        output_backing = backing if alias else bytearray(b'output-boundary-sentinel-0123456789')
        workspace = memoryview(backing)[:workspace_length]
        output = memoryview(output_backing)[output_offset:output_offset + output_length]
        calls = []

        def get(buffer, at):
            calls.append('get')
            result = 0
            for i in range(8):
                if not 0 <= at + i < len(buffer):
                    raise IndexError('byte read')
                result |= buffer[at + i] << (i * 8)
            return Word(result)

        def put(buffer, at, value):
            calls.append('put')
            for i in range(8):
                if not 0 <= at + i < len(buffer):
                    raise IndexError('byte write')
                buffer[at + i] = (int(value) >> (i * 8)) & 255
            return Word(value)

        def store(buffer, at, value):
            calls.append('byte-store')
            if not 0 <= at < len(buffer):
                raise IndexError('byte write')
            buffer[at] = int(value) & 255

        def wide_load(buffer, at):
            calls.append('word-load')
            if not 0 <= at <= len(buffer) - 8:
                raise IndexError('word read')
            return Word(struct.unpack_from('<Q', buffer, at)[0])

        def wide_store(buffer, at, value):
            calls.append('word-store')
            if not 0 <= at <= len(buffer) - 8:
                raise IndexError('word write')
            struct.pack_into('<Q', buffer, at, int(value))

        env = {'mutbuf': memoryview, 'u64': Word, 'length': len,
               'get': get, 'put': put, 'store': store,
               'wide_load': wide_load, 'wide_store': wide_store}
        exec(self.code[guarded], env)
        try:
            result = ('return', int(env['append_byte'](output, workspace, Word(value))))
        except IndexError as error:
            result = ('trap', str(error))
        return result, bytes(backing), bytes(output_backing), calls

    def test_lengths_cursor_bounds_and_full_backing_state(self):
        count = 0
        for workspace_length in (0, 1, 55, 56, 57, 62, 63, 64, 65, 72):
            for output_length in (0, 1, 2, 8, 9):
                for index in (0, 1, 7, 8, MASK):
                    for value in (0, 255, 256, MASK):
                        args = dict(workspace_length=workspace_length, output_length=output_length,
                                    index=index, value=value)
                        old = self.invoke(False, **args)
                        new = self.invoke(True, **args)
                        self.assertEqual(old[:3], new[:3], args)
                        if workspace_length < 64:
                            self.assertEqual(old[3], new[3])
                        if new[0][0] == 'return':
                            self.assertEqual(new[3], ['word-load', 'byte-store', 'word-store'])
                            self.assertEqual(struct.unpack_from('<Q', new[1], 56)[0], index + 1)
                        count += 1
        self.assertEqual(count, 1000)

    def test_overlapping_output_preserves_counter_write_order(self):
        count = 0
        for workspace_length in (64, 65, 72):
            for output_offset in (0, 48, 55, 56, 57, 60, 63, 64, 71):
                for output_length in (0, 1, 2, 8):
                    for index in (0, 1, 7, 8):
                        for value in (0, 255, 256, MASK):
                            args = dict(workspace_length=workspace_length, output_length=output_length,
                                        index=index, value=value, alias=True, output_offset=output_offset)
                            old = self.invoke(False, **args)
                            new = self.invoke(True, **args)
                            self.assertEqual(old[:3], new[:3], args)
                            if new[0][0] == 'return':
                                self.assertEqual(struct.unpack_from('<Q', new[1], 56)[0], index + 1)
                            count += 1
        self.assertEqual(count, 1728)

    def test_complete_parent_inverse_and_one_function_only(self):
        parent = candidate.parent_document()
        current = candidate.compose()
        changed = [a['name'] for a, b in zip(parent['functions'], current['functions']) if a != b]
        self.assertEqual(changed, [candidate.TARGET])
        self.assertEqual(candidate.restore(current), parent)
        self.assertEqual(len(current['functions']), 22)


if __name__ == '__main__':
    unittest.main()
