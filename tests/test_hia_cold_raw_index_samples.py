"""Pure-data checks; these do not execute HIA or qualify cold performance."""
import ast
import hashlib
import random
import struct
import unittest

from tools.generate_hia_cold_qualification_driver import policy_source
from tools.hia_cold_raw_index_samples import AFTER, BEFORE, HELPER, ORIGINAL_SOURCE_SHA256, original_source, sample_raw_index

MASK = (1 << 64) - 1
RAW = 700000
NEW_MAGIC = int.from_bytes(b'HIAQAZ02', 'little')
BACKREF_MAGIC = int.from_bytes(b'HIAQAZ03', 'little')


class WrapWords(ast.NodeTransformer):
    def visit_BinOp(self, node):
        self.generic_visit(node)
        return ast.copy_location(ast.BinOp(left=node, op=ast.BitAnd(), right=ast.Constant(MASK)), node)

    def visit_FunctionDef(self, node):
        node.returns = None
        for arg in node.args.args:
            arg.annotation = None
        return self.generic_visit(node)


class ScalarDataModel:
    """Actual scalar author, u64 arithmetic, immutable byte-array I/O boundary."""
    def __init__(self, source):
        self.word_reads = []
        self.events = []
        self.digest = None
        self.file = b''
        self.output = None
        tree = WrapWords().visit(ast.parse(source))
        self.env = {'__builtins__': {}, 'length': len, 'byte': self.byte, 'store': self.store,
                    'word_load': self.load, 'word_store': self.save, 'move_within': self.move,
                    'fill_range': self.fill, 'choose': lambda condition, yes, no: yes if condition else no}
        exec(compile(ast.fix_missing_locations(tree), '<actual-cold-scalar-author>', 'exec'), self.env)
        for name in ('unpack_chunk', 'chunk_equal'):
            actual = self.env[name]
            def observe(*args, _name=name, _actual=actual):
                result = _actual(*args)
                self.events.append((_name, result))
                return result
            self.env[name] = observe
        self.env.update({'reading': self.reading, 'sha': self.sha, 'archive_ready': self.ready, 'finish': self.finish})

    @staticmethod
    def bounds(buffer, at, size):
        if not (0 <= at <= len(buffer) and 0 <= size <= len(buffer) - at):
            raise AssertionError(('model buffer range', at, size, len(buffer)))

    def byte(self, buffer, at):
        self.bounds(buffer, at, 1)
        return buffer[at]

    def store(self, buffer, at, value):
        self.bounds(buffer, at, 1)
        buffer[at] = value & 255
        return 0

    def load(self, buffer, at):
        self.bounds(buffer, at, 8)
        self.word_reads.append(at)
        return int.from_bytes(buffer[at:at+8], 'little')

    def save(self, buffer, at, value):
        self.bounds(buffer, at, 8)
        buffer[at:at+8] = (value & MASK).to_bytes(8, 'little')
        return 0

    def move(self, buffer, target, source, count):
        self.bounds(buffer, target, count)
        self.bounds(buffer, source, count)
        buffer[target:target+count] = buffer[source:source+count]
        return 0

    def fill(self, buffer, target, count, value):
        self.bounds(buffer, target, count)
        buffer[target:target+count] = bytes([value & 255]) * count
        return 0

    def reading(self, output, workspace, fd, target, count, offset, after):
        if fd != 99:
            raise AssertionError(('unexpected data-only descriptor', fd))
        self.bounds(self.file, offset, count)
        self.bounds(workspace, target, count)
        workspace[target:target+count] = self.file[offset:offset+count]
        self.events.append(('physical_read', offset, count))
        self.save(workspace, 0, after)
        self.save(workspace, 8, 0)
        return 4

    def sha(self, output, workspace, after, operation, count):
        self.events.append(('sha', operation, count))
        result = 0
        if operation == 0:
            self.digest = hashlib.sha256()
        elif operation == 1:
            if self.digest is None:
                raise AssertionError('digest update without initialization')
            self.bounds(workspace, 65537, count - 1)
            self.digest.update(workspace[65537:65537+count-1])
        elif operation == 2:
            if self.digest is None:
                raise AssertionError('digest finalization without initialization')
            workspace[4096:4128] = self.digest.digest()
            result = 32
        else:
            raise AssertionError(('unexpected digest operation', operation))
        self.save(workspace, 0, after)
        self.save(workspace, 8, result)
        return 4

    def ready(self, output, workspace):
        amount = self.load(workspace, 1500296)
        self.output = bytes(workspace[800000:800000+amount])
        return 100

    def finish(self, output, workspace, code):
        raise AssertionError(('unexpected product failure in valid data case', code))

    def run_candidate(self, raw, prior, *, insert=True):
        workspace, output, request = bytearray(4194304), bytearray(128), bytearray(128)
        workspace[RAW:RAW+len(raw)] = raw
        self.save(workspace, 1500288, len(raw))
        self.save(request, 56, 99)
        encoded = struct.pack('<4Q', NEW_MAGIC, len(prior), len(prior), 0) + prior
        offset = 512
        self.file = bytes(offset) + encoded
        self.save(workspace, 1500128, len(self.file))
        if insert:
            workspace[RAW:RAW+len(prior)] = prior
            if 'raw_index_fingerprint' in self.env:
                fingerprint = self.env['raw_index_fingerprint'](workspace, len(prior))
            else:
                fingerprint = self.env['chunk_fingerprint'](workspace, RAW, len(prior))
            workspace[RAW:RAW+len(raw)] = raw
            slot = 3932160 + (fingerprint & 4095) * 64
            for at, value in [(slot, fingerprint), (slot+8, offset+1), (slot+16, len(prior)), (slot+24, len(encoded))]:
                self.save(workspace, at, value)
            digest = hashlib.sha256(encoded).digest()
            workspace[slot+32:slot+64] = digest
            workspace[3866624:3866624+len(encoded)] = encoded
            fp = self.env['chunk_fingerprint'](workspace, 3866624, len(encoded))
            row = self.env['chunk_cache_slot'](fp)
            for at, value in [(row, fp), (row+8, offset+1), (row+16, len(encoded))]:
                self.save(workspace, at, value)
            workspace[row+24:row+56] = digest
        self.word_reads, self.events = [], []
        self.save(workspace, 0, 1101)
        self.save(workspace, 8, 0)
        for _ in range(40):
            phase, result = self.load(workspace, 0), self.load(workspace, 8)
            self.events.append(('phase', phase))
            status = self.env['archive_step'](request, output, workspace, phase, result)
            if status == 100:
                return self.output, list(self.events), workspace
            if status != 4:
                raise AssertionError(('unexpected model status', status))
        raise AssertionError('data-only model transition bound exceeded')


def decode_chunk(encoded, prior):
    """Independent byte-array decoder of the output modes used by the model."""
    magic, size, payload, mode = struct.unpack_from('<4Q', encoded)
    if magic == BACKREF_MAGIC:
        assert mode == 3 and payload == 8 and len(encoded) == 40
        assert struct.unpack_from('<Q', encoded, 32)[0] == 512 and size == len(prior)
        return prior
    assert magic == NEW_MAGIC and 0 < size <= 65504 and len(encoded) == 32 + payload and mode <= 2
    if mode == 0:
        assert payload == size
        return encoded[32:]
    result, pos = bytearray(), 32
    while pos < len(encoded):
        if mode == 1:
            token = struct.unpack_from('<Q', encoded, pos)[0]
            pos += 8
            amount = token >> 1
            assert amount > 0
            if token & 1:
                value = encoded[pos:pos+8]
                assert len(value) == 8 and amount * 8 <= size - len(result)
                result.extend(value * amount)
                pos += 8
            else:
                assert amount <= len(encoded) - pos and amount <= size - len(result)
                result.extend(encoded[pos:pos+amount])
                pos += amount
        else:
            token, amount = encoded[pos], int.from_bytes(encoded[pos+1:pos+3], 'little')
            pos += 3
            assert amount > 0 and amount <= size - len(result)
            if token == 0:
                assert amount <= len(encoded) - pos
                result.extend(encoded[pos:pos+amount])
                pos += amount
            else:
                distance = int.from_bytes(encoded[pos:pos+2], 'little')
                pos += 2
                assert token == 1 and amount >= 8 and 0 < distance <= len(result)
                for _ in range(amount):
                    result.append(result[-distance])
    assert pos == len(encoded) and len(result) == size
    return bytes(result)


class RawIndexSamplesTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.old = policy_source(raw_index_samples=False)
        cls.new = policy_source()

    def test_complete_source_inverse(self):
        self.assertEqual(hashlib.sha256(self.old.encode()).hexdigest(), ORIGINAL_SOURCE_SHA256)
        self.assertEqual(original_source(self.new), self.old)
        self.assertEqual(sample_raw_index(self.old), self.new)

    def test_only_candidate_selector_and_helper_change(self):
        old = {f.name: ast.dump(f) for f in ast.parse(self.old).body}
        new = {f.name: ast.dump(f) for f in ast.parse(self.new).body}
        self.assertEqual(set(new)-set(old), {'raw_index_fingerprint'})
        self.assertEqual([n for n in old if old[n] != new[n]], ['archive_step'])
        self.assertEqual(self.new[:-len(HELPER)].replace(AFTER, BEFORE, 1), self.old)

    def test_source_preimage_is_required(self):
        with self.assertRaises(ValueError):
            sample_raw_index(self.old + '\n')
        with self.assertRaises(ValueError):
            sample_raw_index(self.new)
        with self.assertRaises(ValueError):
            original_source(self.new.replace('value = 14695981039346656037 ^ size', 'value = 0'))

    def test_all_admitted_sample_ranges(self):
        for size in range(64, 16385):
            span = size - 8
            offsets = list(range(0, size-7, 8)) if size <= 512 else [0] + [(span*i) >> 5 for i in range(1, 31)] + [span]
            self.assertEqual(len(offsets), size//8 if size <= 512 else 32)
            self.assertTrue(all(0 <= at and at + 8 <= size for at in offsets))
            self.assertLessEqual(RAW + max(offsets) + 8, 4194304)

    def test_actual_helper_fixed_reads_and_u64_result(self):
        model, rng, workspace = ScalarDataModel(self.new), random.Random(42017), bytearray(4194304)
        for size in [64, 65, 127, 128, 129, 511, 512, 513, 1023, 4095, 4096, 16383, 16384]:
            raw = rng.randbytes(size)
            workspace[RAW:RAW+size] = raw
            model.word_reads = []
            got = model.env['raw_index_fingerprint'](workspace, size)
            span = size-8
            offsets = list(range(0, size-7, 8)) if size <= 512 else [0] + [(span*i) >> 5 for i in range(1,31)] + [span]
            expected = 14695981039346656037 if size <= 512 else 14695981039346656037 ^ size
            for offset in offsets:
                expected = ((expected ^ int.from_bytes(raw[offset:offset+8], 'little')) * 1099511628211) & MASK
            if size <= 512:
                for value in raw[(size//8)*8:]:
                    expected = ((expected ^ value)*1099511628211)&MASK
            else:
                expected ^= expected >> 32
            self.assertEqual(got, expected)
            self.assertEqual(model.word_reads, [RAW+i for i in offsets])

    def test_valid_candidates_retain_physical_digest_decode_and_comparison(self):
        rng = random.Random(42018)
        for size in [64, 65, 127, 1024, 16384]:
            raw = rng.randbytes(size)
            for source in [self.old, self.new]:
                wire, events, _ = ScalarDataModel(source).run_candidate(raw, raw)
                self.assertEqual(decode_chunk(wire, raw), raw)
                self.assertEqual(struct.unpack_from('<Q', wire)[0], BACKREF_MAGIC)
                self.assertTrue(any(e[0] == 'physical_read' for e in events))
                self.assertTrue(any(e[:2] == ('sha', 2) for e in events))
                self.assertIn(('unpack_chunk', size), events)
                self.assertIn(('chunk_equal', 1), events)

    def test_short_archive_chunks_keep_the_direct_original_call(self):
        rng = random.Random(42021)
        for size in (64, 65, 511, 512, 513, 1024):
            model = ScalarDataModel(self.new)
            actual = model.env['raw_index_fingerprint']
            def observe(*args, _actual=actual):
                model.events.append(('sample_selector', args[1]))
                return _actual(*args)
            model.env['raw_index_fingerprint'] = observe
            raw = rng.randbytes(size)
            wire, events, _ = model.run_candidate(raw, raw)
            self.assertEqual(decode_chunk(wire, raw), raw)
            self.assertEqual(any(e[0] == 'sample_selector' for e in events), size > 512)

    def test_equal_samples_with_different_bytes_use_original_pack_path(self):
        prior = random.Random(42019).randbytes(1024)
        span = len(prior)-8
        offsets = [0]+[(span*k)>>5 for k in range(1,31)]+[span]
        covered = {j for i in offsets for j in range(i,i+8)}
        changed = next(i for i in range(len(prior)) if i not in covered)
        current = bytearray(prior)
        current[changed] ^= 1
        current = bytes(current)
        wire, events, _ = ScalarDataModel(self.new).run_candidate(current, prior)
        self.assertEqual(decode_chunk(wire, prior), current)
        self.assertNotEqual(current, prior)
        self.assertIn(('chunk_equal', 0), events)
        self.assertIn(('phase', 1140), events)
        self.assertIn(('chunk_equal', 1), events)
        old_wire, _, _ = ScalarDataModel(self.old).run_candidate(current, prior)
        self.assertEqual(old_wire, wire)

    def test_empty_index_preserves_original_encoding(self):
        random_bytes = random.Random(42020).randbytes(4096)
        for raw in [bytes(64), bytes(16384), bytes(range(256))*4, random_bytes]:
            old_wire, _, _ = ScalarDataModel(self.old).run_candidate(raw, raw, insert=False)
            new_wire, _, _ = ScalarDataModel(self.new).run_candidate(raw, raw, insert=False)
            self.assertEqual(old_wire, new_wire)
            self.assertEqual(decode_chunk(new_wire, raw), raw)

    def test_uniform_sample_bypass_remains_active(self):
        for raw in [bytes(64), b'x'*4096]:
            _, old_events, _ = ScalarDataModel(self.old).run_candidate(raw, raw)
            _, new_events, _ = ScalarDataModel(self.new).run_candidate(raw, raw)
            self.assertEqual(old_events, new_events)
            self.assertFalse(any(e[0] == 'physical_read' for e in new_events))

    def test_historical_profile_has_no_sample_helper(self):
        for options in [dict(digest_memo=False), dict(raw_index_bypass=False), dict(codec_word_reductions=False),
                        dict(codec_lz_dictionary=False), dict(small_records=False)]:
            old = policy_source(**options, raw_index_samples=False)
            self.assertEqual(policy_source(**options), old)
            self.assertNotIn('raw_index_fingerprint', old)
            with self.assertRaises(ValueError):
                policy_source(**options, raw_index_samples=True)

    def test_selector_flag_is_explicit_boolean(self):
        for value in [0, 1, 'true', []]:
            with self.assertRaises(ValueError):
                policy_source(raw_index_samples=value)


if __name__ == '__main__':
    unittest.main()
