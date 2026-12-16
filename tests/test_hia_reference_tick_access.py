"""Step accounting and complete-source controls for the tick-access candidate."""
import ast
import struct
import unittest

from tools import hia_reference_tick_access as candidate

MASK = (1 << 64) - 1


class Word(int):
    def __add__(self, other):
        return Word((int(self) + int(other)) & MASK)


class ReferenceTickAccessTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.code = {guarded: compile(ast.parse(candidate.helper_source(guarded=guarded)),
                                    'actual-reference-tick-source', 'exec')
                    for guarded in (False, True)}

    def invoke(self, guarded, source, workspace):
        source = bytes(source)
        workspace = bytearray(workspace)
        calls = []

        def byte_read(buffer, offset):
            if not 0 <= offset < len(buffer):
                raise IndexError('buffer read')
            return buffer[offset]

        def uint(buffer, offset, width):
            calls.append('uint')
            value = 0
            for i in range(width):
                value |= byte_read(buffer, offset + i) << (i * 8)
            return Word(value)

        def get(buffer, offset):
            calls.append('get')
            return uint(buffer, offset, 8)

        def put(buffer, offset, value):
            calls.append('put')
            for i in range(8):
                if not 0 <= offset + i < len(buffer):
                    raise IndexError('buffer write')
                buffer[offset + i] = (int(value) >> (i * 8)) & 255
            return Word(0)

        def wide_read(buffer, offset):
            calls.append('wide_read')
            if not 0 <= offset <= len(buffer) - 8:
                raise IndexError('buffer word read')
            return Word(struct.unpack_from('<Q', buffer, offset)[0])

        def wide_store(buffer, offset, value):
            calls.append('wide_store')
            if not 0 <= offset <= len(buffer) - 8:
                raise IndexError('buffer word write')
            struct.pack_into('<Q', buffer, offset, int(value))
            return Word(0)

        env = {'u64': Word, 'readbuf': bytes, 'mutbuf': bytearray, 'length': len,
               'get': get, 'put': put, 'uint': uint, 'wide_mut': wide_read,
               'wide_read': wide_read, 'wide_store': wide_store}
        exec(self.code[guarded], env)
        try:
            result = ('return', int(env['tick'](source, workspace)))
        except IndexError as error:
            result = ('trap', str(error))
        return result, bytes(workspace), calls

    def test_exact_counter_budget_wrap_and_untouched_tail(self):
        for counter in (0, 1, 9999999, 10000000, 29999999, 30000000, MASK):
            for limit in (0, 1, 10000000, 30000000, MASK):
                source = bytes(8) + struct.pack('<Q', limit) + b'input-tail'
                work = struct.pack('<Q', counter) + b'workspace-tail'
                old = self.invoke(False, source, work)
                new = self.invoke(True, source, work)
                self.assertEqual(new[:2], old[:2])
                self.assertEqual(new[0], ('return', int(((counter + 1) & MASK) <= limit)))
                self.assertEqual(new[1], struct.pack('<Q', (counter + 1) & MASK) + b'workspace-tail')
                self.assertEqual(new[2], ['wide_read', 'wide_store', 'wide_read'])

    def test_short_buffers_preserve_original_failure_and_counter_write(self):
        for source_length in range(18):
            for workspace_length in range(10):
                source = (bytes(8) + struct.pack('<Q', 10000000) + bytes(2))[:source_length]
                work = (struct.pack('<Q', 7) + b'XY')[:workspace_length]
                old = self.invoke(False, source, work)
                new = self.invoke(True, source, work)
                self.assertEqual(new[:2], old[:2], (source_length, workspace_length))
                if source_length < 16 or workspace_length < 8:
                    self.assertEqual(new[2], old[2])

    def test_complete_parent_inverse_and_only_one_function_changed(self):
        for profile in candidate.PROFILES:
            parent = candidate.parent_document(profile)
            current = candidate.compose(profile)
            changed = [a['name'] for a, b in zip(parent['functions'], current['functions']) if a != b]
            self.assertEqual(changed, [candidate.TARGET])
            self.assertEqual(candidate.restore(current, profile), parent)
            self.assertEqual(len(current['functions']), 86)


if __name__ == '__main__':
    unittest.main()
