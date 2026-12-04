"""Independent byte/state oracle for the explicit digest-memo author layer.

These are source-level controls. The original native frame and full cold gates
remain separate and must execute on the generated current source.
"""
import ast
import hashlib
import random
import struct
import unittest

from tools.generate_hia_cold_qualification_driver import SOURCE
from tools.hia_cold_chunk_digest_memo import (
    CHANGES, CURRENT_SOURCE_SHA256, HELPERS, ORIGINAL_SOURCE_SHA256,
    add_digest_memo, original_source,
)


MASK = (1 << 64) - 1
SOURCE_AT = 800000


class DigestMemoAuthorTests(unittest.TestCase):
    def test_complete_source_and_exact_inverse(self):
        self.assertEqual(hashlib.sha256(SOURCE.encode()).hexdigest(), ORIGINAL_SOURCE_SHA256)
        current = add_digest_memo(SOURCE)
        self.assertEqual(hashlib.sha256(current.encode()).hexdigest(), CURRENT_SOURCE_SHA256)
        self.assertEqual(original_source(current), SOURCE)

    def test_changed_missing_repeated_and_reapplied_layers_refuse(self):
        current = add_digest_memo(SOURCE)
        originals = [SOURCE + '\n', SOURCE.replace('def raw_cache_store(', 'def changed_cache_store(', 1), current]
        replacements = [current + '\n', SOURCE, current.replace(HELPERS, HELPERS + HELPERS, 1)]
        for before, after in CHANGES:
            originals.append(SOURCE.replace(before, before + '        pass\n', 1))
            replacements.append(current.replace(after, before, 1))
        replacements.append(current.replace('index > 1024', 'index > 1025', 1))
        for value in originals:
            with self.subTest(side='original', sha256=hashlib.sha256(value.encode()).hexdigest()):
                with self.assertRaises(ValueError):
                    add_digest_memo(value)
        for value in replacements:
            with self.subTest(side='current', sha256=hashlib.sha256(value.encode()).hexdigest()):
                with self.assertRaises(ValueError):
                    original_source(value)
        for value in (None, 1, SOURCE.encode()):
            with self.subTest(type=type(value).__name__):
                with self.assertRaises(ValueError):
                    add_digest_memo(value)


class DigestMemoByteStateTests(unittest.TestCase):
    def setUp(self):
        self.memory = bytearray(4194304)
        self.writes = []

        def bound(w, at, amount):
            self.assertIs(w, self.memory)
            self.assertIs(type(at), int)
            self.assertIs(type(amount), int)
            self.assertGreaterEqual(at, 0)
            self.assertLessEqual(at, len(w))
            self.assertGreaterEqual(amount, 0)
            self.assertLessEqual(amount, len(w) - at)

        def get(w, at):
            bound(w, at, 8)
            return struct.unpack_from('<Q', w, at)[0]

        def put(w, at, value):
            bound(w, at, 8)
            self.assertGreaterEqual(value, 0)
            self.assertLessEqual(value, MASK)
            struct.pack_into('<Q', w, at, value)
            self.writes.append((at, 8))

        def copyw(w, dst, src, amount):
            bound(w, dst, amount)
            bound(w, src, amount)
            w[dst:dst+amount] = w[src:src+amount]
            self.writes.append((dst, amount))
            return 0

        def same(w, left, right, amount):
            bound(w, left, amount)
            bound(w, right, amount)
            return int(w[left:left+amount] == w[right:right+amount])

        def fill_range(w, at, amount, value):
            bound(w, at, amount)
            w[at:at+amount] = bytes([value]) * amount
            self.writes.append((at, amount))
            return 0

        self.scope = {
            'mutbuf': bytearray, 'readbuf': bytes, 'u64': int, 'u32': int,
            'get': get, 'put': put, 'copyw': copyw, 'same': same,
            'fill_range': fill_range, 'chunk_cache_slot': lambda fp: 3342336 + (fp & 8191) * 64,
        }
        exec(compile(HELPERS, '<complete-current-digest-memo-source>', 'exec'), self.scope)
        self.scope['chunk_digest_reset'](self.memory)

    def lookup(self, raw, fingerprint):
        self.memory[SOURCE_AT:SOURCE_AT+len(raw)] = raw
        result = self.scope['chunk_digest_lookup'](self.memory, SOURCE_AT, len(raw), fingerprint)
        self.assertIn(result, (0, 1))
        if result:
            self.assertEqual(bytes(self.memory[4096:4128]), hashlib.sha256(raw).digest())
        return result

    def insert(self, raw, fingerprint):
        self.memory[SOURCE_AT:SOURCE_AT+len(raw)] = raw
        self.memory[4096:4128] = hashlib.sha256(raw).digest()
        self.scope['chunk_digest_store'](self.memory, SOURCE_AT, len(raw), fingerprint)
        self.assertEqual(self.lookup(raw, fingerprint), 1)

    def check_private_writes(self):
        for at, amount in self.writes:
            valid = (4096 <= at and at + amount <= 4128)
            valid |= (1501408 <= at and at + amount <= 1501472)
            valid |= (1507328 <= at and at + amount <= 2097152)
            valid |= (3342336 <= at < 3866624 and (at - 3342336) % 64 == 56 and amount == 8)
            self.assertTrue(valid, (at, amount))

    def test_unsupported_lengths_do_not_read_or_change_private_cache(self):
        for amount in (0, 1, 63, 65537, MASK):
            before = bytes(self.memory)
            self.assertEqual(self.scope['chunk_digest_lookup'](self.memory, SOURCE_AT, amount, 0), 0)
            self.assertEqual(self.scope['chunk_digest_store'](self.memory, SOURCE_AT, amount, 0), 0)
            self.assertEqual(bytes(self.memory), before)

    def test_full_fingerprint_and_every_payload_byte_are_required(self):
        for amount in (64, 65, 71, 72, 511, 512, 513, 32768, 65535, 65536):
            raw = bytes((i * 37 + amount) & 255 for i in range(amount))
            fp = (amount << 13) | 9
            self.insert(raw, fp)
            for position in (0, amount // 2, amount - 1):
                changed = bytearray(raw)
                changed[position] ^= 1
                self.assertEqual(self.lookup(changed, fp), 0)
            self.assertEqual(self.lookup(raw, fp ^ (1 << 40)), 0)
        self.check_private_writes()

    def test_metadata_reuse_refuses_stale_selector(self):
        first, fp = b'A' * 64, 1
        self.insert(first, fp)
        old_selector = self.scope['get'](self.memory, self.scope['chunk_cache_slot'](fp) + 56)
        for i in range(1, 1025):
            self.insert(i.to_bytes(8, 'little') * 8, i + 1)
        self.assertEqual(self.scope['get'](self.memory, self.scope['chunk_cache_slot'](fp) + 56), old_selector)
        self.assertEqual(self.lookup(first, fp), 0)
        self.check_private_writes()

    def test_payload_wrap_gap_and_eviction_refuse_old_bytes(self):
        old = b'B' * 65536
        self.insert(old, 8190)
        for i in range(1, 10):
            self.insert(bytes([i]) * 65535, 8190 + (i << 13))
        self.assertEqual(self.lookup(old, 8190), 0)
        self.check_private_writes()

    def test_u64_cursor_boundary_resets_before_overflow(self):
        self.insert(b'C' * 65536, 123)
        self.scope['put'](self.memory, 1501408, 18446744073708961793)
        self.insert(b'D' * 65536, 456)
        self.assertEqual(self.scope['get'](self.memory, 1501408), 65536)
        self.assertEqual(self.scope['get'](self.memory, 1501424), 1)
        self.assertEqual(self.lookup(b'C' * 65536, 123), 0)
        self.scope['chunk_digest_reset'](self.memory)
        self.scope['put'](self.memory, 1501408, 18446744073708961792)
        self.insert(b'E' * 65536, 789)
        self.assertEqual(self.scope['get'](self.memory, 1501408), 18446744073709027328)
        self.insert(b'F' * 65536, 790)
        self.assertEqual(self.scope['get'](self.memory, 1501408), 65536)
        self.assertEqual(self.scope['get'](self.memory, 1501424), 1)
        self.check_private_writes()

    def test_repeated_fifo_collisions_match_independent_complete_sha(self):
        rng = random.Random(0xD1F477)
        saved = []
        for i in range(3000):
            amount = rng.choice((64, 65, 71, 72, 128, 255, 512, 1024, 4096, 8192, 16384, 32767, 65535, 65536))
            tag = hashlib.sha256(i.to_bytes(8, 'little')).digest()
            raw = (tag * ((amount + 31) // 32))[:amount]
            fp = (rng.getrandbits(51) << 13) | rng.randrange(16)
            self.insert(raw, fp)
            saved.append((raw, fp))
            if i % 3 == 0:
                old, old_fp = saved[rng.randrange(len(saved))]
                self.lookup(old, old_fp)
                self.assertEqual(self.lookup(old[:-1] + bytes([old[-1] ^ 128]), old_fp), 0)
            if i % 257 == 0:
                self.scope['chunk_digest_reset'](self.memory)
        self.check_private_writes()

    def test_stream_state_and_all_six_original_failure_guards(self):
        tree = ast.parse(add_digest_memo(SOURCE))
        names = {'archive_ready', 'archive_hash', 'archive_step'}
        body = [n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name in names]
        self.assertEqual({n.name for n in body}, names)
        initial = bytes((i * 11 + 1) & 255 for i in range(1184))
        prior = bytes((i * 17 + 2) & 255 for i in range(1184))
        calls = []

        def sha(output, work, phase, operation, size):
            if operation == 0:
                work[4160:5344] = initial
            calls.append((phase, operation, size, bytes(work[4160:5344])))
            return 99

        self.scope.update(sha=sha, failed=lambda r: r > MASK - 4096, finish=lambda output, work, result: result)
        exec(compile(ast.Module(body=body, type_ignores=[]), '<actual-current-archive-state>', 'exec'), self.scope)
        w = self.memory
        w[1008000:1009184] = prior
        w[4160:5344] = b'X' * 1184
        self.scope['put'](w, 1500248, 1)
        self.scope['put'](w, 1500296, 64)
        self.scope['archive_ready'](bytearray(), w)
        self.assertEqual(calls[-1], (1103, 1, 65, prior))
        self.scope['put'](w, 1500248, 0)
        w[1008000:1009184] = b'Y' * 1184
        self.scope['archive_ready'](bytearray(), w)
        self.assertEqual(calls[-1][:2], (1110, 0))
        self.scope['archive_step'](b'', bytearray(), w, 1110, 0)
        self.assertEqual(bytes(w[1008000:1009184]), initial)
        self.assertEqual(calls[-1], (1103, 1, 65, initial))
        for phase in (1120, 1121, 1122, 1131, 1132, 1133):
            before = len(calls)
            self.assertEqual(self.scope['archive_step'](b'', bytearray(), w, phase, 7), 74)
            self.assertEqual(len(calls), before)


if __name__ == '__main__':
    unittest.main()
