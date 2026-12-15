"""Ordinary-author selection and complete historical source preservation."""
import ast
from hashlib import sha256
from pathlib import Path
import unittest

from tools import generate_hia_cold_qualification_driver as driver
from tools.hia_cold_small_record_coalescing import original_source


class ColdSmallRecordAuthorTests(unittest.TestCase):
    def test_default_author_selects_exact_reviewed_hia_and_complete_inverse(self):
        current = driver.policy_source()
        original = driver.policy_source(small_records=False)
        self.assertEqual(original_source(current), original)
        self.assertEqual(sha256(original.encode()).hexdigest(),
                         '4eb9f00861ee686976fbf2d675e1734d8e994a0e2f874b26789076c7cb78abda')
        old = {n.name: ast.get_source_segment(original, n) for n in ast.parse(original).body}
        new = {n.name: ast.get_source_segment(current, n) for n in ast.parse(current).body}
        self.assertEqual(old.keys(), new.keys())
        self.assertEqual([name for name in old if old[name] != new[name]], ['journal'])
        raw = driver.render_assembly(driver.document(current, 'cold_qualification_driver')).encode()
        self.assertEqual((len(raw), sha256(raw).hexdigest()),
                         (376461, 'cf190d253431fac254f92354d4f3389edd0a93bab93b2bf7d6105c86b7f9b40c'))
        self.assertEqual(raw, (driver.ROOT / 'examples/hia_bootstrap/cold_qualification_driver.hepta').read_bytes())
        original_hia = driver.render_assembly(driver.document(original, 'cold_qualification_driver')).encode()
        self.assertEqual((len(original_hia), sha256(original_hia).hexdigest()),
                         (375043, 'd15aa49f56370ca3504f09ee880807856564853f193cb5a87d1d557a90df42fe'))

    def test_earlier_author_profiles_are_retained_without_coalescing(self):
        for option in ('word', 'digest_memo', 'raw_index_bypass',
                       'codec_word_reductions', 'codec_lz_dictionary'):
            with self.subTest(disabled=option):
                profile = {option: False}
                self.assertEqual(driver.policy_source(**profile),
                                 driver.policy_source(**profile, small_records=False))
                with self.assertRaises(ValueError):
                    driver.policy_source(**profile, small_records=True)

    def test_new_option_is_boolean_and_explicit_true_matches_default(self):
        self.assertEqual(driver.policy_source(small_records=True), driver.policy_source())
        for value in (0, 1, '', 'true', [], {}):
            with self.subTest(value=value), self.assertRaises(ValueError):
                driver.policy_source(small_records=value)


    @staticmethod
    def _journal_observation(source, arguments, payload, *, failed=False):
        import struct
        journal = next(node for node in ast.parse(source).body
                       if isinstance(node, ast.FunctionDef) and node.name == 'journal')
        body = b''.join(struct.pack('<Q', value) for value in arguments) + payload
        workspace = bytearray(2097152 + max(2048, len(body)))
        for at, value in ((144, 9), (152, 73), (1500008, 11), (1500016, 7),
                          (1500024, 3), (1500032, len(arguments)),
                          (1500040, len(payload)), (1500064, 5), (1500072, 8)):
            struct.pack_into('<Q', workspace, at, value)
        workspace[2097152:2097152 + len(body)] = body
        calls = []
        copies = []

        def load(buffer, offset):
            return struct.unpack_from('<Q', buffer, offset)[0]

        def put(buffer, offset, value):
            struct.pack_into('<Q', buffer, offset, value)

        def copy(buffer, destination, source_offset, length):
            copies.append((destination, source_offset, length))
            buffer[destination:destination + length] = buffer[source_offset:source_offset + length]

        def archive(s, o, buffer, offset, length, continuation):
            calls.append((offset, length, continuation, bytes(buffer[offset:offset + length])))
            return continuation

        namespace = {'readbuf': bytes, 'mutbuf': bytearray, 'u64': int, 'u32': int,
                     'failed': lambda value: value == 99, 'finish': lambda o, w, code: ('finish', code),
                     'word_load': load, 'put': put, 'copyw': copy, 'archive_memory': archive}
        exec(compile(ast.Module(body=[journal], type_ignores=[]), '<actual-journal>', 'exec'), namespace)
        continuation = namespace['journal'](b'', bytearray(), workspace, 1000, 99 if failed else 0)
        if continuation == 1001:
            continuation = namespace['journal'](b'', bytearray(), workspace, 1001, 0)
        return {'calls': calls, 'copies': copies, 'continuation': continuation,
                'logical_record': b''.join(row[3] for row in calls), 'workspace': workspace}

    def test_short_argument_records_keep_complete_bytes_and_next_state(self):
        current = driver.policy_source()
        original = driver.policy_source(small_records=False)
        for count in (1, 2, 3, 4):
            arguments = tuple(0x102030405060708 + number for number in range(count))
            with self.subTest(argument_count=count):
                old = self._journal_observation(original, arguments, b'')
                new = self._journal_observation(current, arguments, b'')
                self.assertEqual(new['logical_record'], old['logical_record'])
                self.assertEqual(new['continuation'], old['continuation'])
                self.assertEqual(new['continuation'], 1002)
                self.assertEqual([(a, n, state) for a, n, state, raw in old['calls']],
                                 [(62000, 64, 1001), (2097152, count * 8, 1002)])
                self.assertEqual([(a, n, state) for a, n, state, raw in new['calls']],
                                 [(62000, 64 + count * 8, 1002)])
                self.assertEqual(new['copies'], [(62064, 2097152, count * 8)])
                self.assertEqual(new['workspace'][:62064], old['workspace'][:62064])
                self.assertEqual(new['workspace'][62064 + count * 8:],
                                 old['workspace'][62064 + count * 8:])
                self.assertEqual(new['workspace'][62064:62064 + count * 8],
                                 old['workspace'][2097152:2097152 + count * 8])
        old = self._journal_observation(original, (1, 2, 3, 4), b'', failed=True)
        new = self._journal_observation(current, (1, 2, 3, 4), b'', failed=True)
        self.assertEqual(new, old)
        self.assertEqual(new['continuation'], ('finish', 74))
        self.assertEqual(new['calls'], [])
        self.assertEqual(new['copies'], [])

    def test_payload_word_and_empty_records_retain_original_codec_boundaries(self):
        current = driver.policy_source()
        original = driver.policy_source(small_records=False)
        cases = (((), b''), ((1, 2, 3, 4, 5), b''), ((1, 2, 3, 4, 5, 6), b''),
                 ((), b'literal'), ((1,), b'x'), ((), bytes(range(32))),
                 ((1, 2, 3, 4), b'x'), (tuple(range(128)), b''))
        for arguments, payload in cases:
            with self.subTest(argument_count=len(arguments), payload_bytes=len(payload)):
                old = self._journal_observation(original, arguments, payload)
                new = self._journal_observation(current, arguments, payload)
                self.assertEqual(new, old)
                self.assertEqual(new['copies'], [])
                self.assertEqual([(a, n, state) for a, n, state, raw in new['calls']],
                                 [(62000, 64, 1001),
                                  (2097152, len(arguments) * 8 + len(payload), 1002)])



if __name__ == '__main__':
    unittest.main()
