"""U21 journal-index composition; sampled words never prove equality.

The original optional-index controls are retained from #1149.  The frozen
baseline here is U21, which also includes the separately pinned digest memo
and decoder author layers; D14 component results do not qualify this source.
"""
import ast
from hashlib import sha256
import random
import struct
import unittest

from hepta.hia_agent_assembly import render_assembly
from hepta.hia_program import verify_program
from hepta.hia_program_runtime import _Machine, _Owner, _View
from tools import generate_hia_cold_qualification_driver as driver

WORK = 4194304
ENTRY = '''def probe(s:readbuf, o:mutbuf, w:mutbuf) -> u32:
    if length(s) != 8 or length(o) != 8:
        return 4294967295
    if raw_index_enabled(w, word_load(s, 0)) == 0:
        return 0
    return 1
'''


def functions(source):
    return {n.name: n for n in ast.parse(source).body}


def samples(size):
    return [0] + [((size - 8) * i) >> 3 for i in range(1, 7)] + [size - 8]


def call(program, raw, size, *, workspace=WORK, source_size=8, output_size=8):
    checked = verify_program(program)
    machine = _Machine(checked, 2000000, 16 << 20, None, 256)
    source = struct.pack('<Q', size)[:source_size]
    output = b'preserve'[:output_size]
    state = bytearray(b'\x6d' * workspace)
    if workspace >= 700000 + len(raw):
        state[700000:700000 + len(raw)] = raw
    before = bytes(state)
    owners = [_Owner(-1, bytearray(source)), _Owner(-2, bytearray(output)),
              _Owner(-3, state)]
    args = [_View(owners[0], False), _View(owners[1], True), _View(owners[2], True)]
    entry = next(n for n in checked.as_dict()['functions'] if n['name'] == 'f0')
    result = tuple(machine.execute(entry, args))
    assert bytes(owners[0].data) == source
    assert bytes(owners[1].data) == output
    assert bytes(owners[2].data) == before
    return result


class ColdJournalRawBypassTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.old = driver.policy_source(raw_index_bypass=False, codec_word_reductions=False)
        cls.new = driver.policy_source(codec_word_reductions=False)
        cls.probe = driver.document(ENTRY + driver.RAW_INDEX_ENABLED, 'raw_index_bypass_probe')

    def test_frozen_u21_and_current_normal_authors_and_packer_are_exact(self):
        old = render_assembly(driver.document(self.old, 'cold_qualification_driver')).encode()
        self.assertEqual(len(old), 374906)
        self.assertEqual(sha256(old).hexdigest(),
                         '8410d2f9e2876e3cc4d841280f4b3340602a415a0c4f43f822abeaa7fc40e969')
        new = render_assembly(driver.document(driver.policy_source(), 'cold_qualification_driver')).encode()
        self.assertEqual(new, (driver.ROOT / 'examples/hia_bootstrap/cold_qualification_driver.hepta').read_bytes())
        packer = render_assembly(driver.document(driver.packer_source(),
                                 'cold_qualification_driver_packer')).encode()
        self.assertEqual(len(packer), 21675)
        self.assertEqual(sha256(packer).hexdigest(),
                         'ef03ea3c8ba5d4f2beb9140f5363b8d2f2afe94f0d943ba4eab527c4a33e741a')

    def test_only_optional_lookup_and_private_publication_change(self):
        old, new = functions(self.old), functions(self.new)
        self.assertEqual(new.keys() - old.keys(), {'raw_index_enabled'})
        self.assertFalse(old.keys() - new.keys())
        changed = {name for name in old if ast.dump(old[name]) != ast.dump(new[name])}
        self.assertEqual(changed, {'archive_step', 'raw_cache_store'})
        a = {ast.unparse(n.test): n for n in old['archive_step'].body if isinstance(n, ast.If)}
        b = {ast.unparse(n.test): n for n in new['archive_step'].body if isinstance(n, ast.If)}
        self.assertEqual(a.keys(), b.keys())
        for condition in a.keys() - {'phase == 1101'}:
            self.assertEqual(ast.dump(a[condition]), ast.dump(b[condition]), condition)
        # Full raw FNV and both encoded FNV sites remain the same calls.
        def calls(tree, name):
            return sorted(ast.unparse(n) for n in ast.walk(tree) if isinstance(n, ast.Call)
                          and isinstance(n.func, ast.Name) and n.func.id == name)
        self.assertEqual(calls(old['archive_step'], 'chunk_fingerprint'),
                         calls(new['archive_step'], 'chunk_fingerprint'))
        self.assertEqual(calls(new['archive_step'], 'chunk_fingerprint'),
                         ['chunk_fingerprint(w, 3866624, amount)',
                          'chunk_fingerprint(w, 700000, count)',
                          'chunk_fingerprint(w, 800000, amount)'])
        self.assertEqual(ast.dump(old['archive_hash']), ast.dump(new['archive_hash']))
        self.assertEqual(ast.dump(old['unpack_chunk']), ast.dump(new['unpack_chunk']))
        self.assertEqual(ast.dump(old['chunk_equal']), ast.dump(new['chunk_equal']))

    def test_both_digest_profiles_retain_every_unrelated_function(self):
        from tools.hia_cold_chunk_digest_memo import add_digest_memo, original_source
        self.assertEqual(original_source(add_digest_memo(driver.SOURCE)), driver.SOURCE)
        for memo in (False, True):
            with self.subTest(digest_memo=memo):
                old = functions(driver.policy_source(digest_memo=memo, raw_index_bypass=False))
                new = functions(driver.policy_source(digest_memo=memo, raw_index_bypass=True, small_records=False))
                self.assertEqual(new.keys() - old.keys(), {'raw_index_enabled'})
                self.assertFalse(old.keys() - new.keys())
                self.assertEqual({name for name in old if ast.dump(old[name]) != ast.dump(new[name])},
                                 {'archive_step', 'raw_cache_store'})
                for name in ('chunk_digest_reset', 'chunk_digest_lookup', 'chunk_digest_store'):
                    self.assertEqual(name in new, memo)
                    if memo:
                        self.assertEqual(ast.dump(old[name]), ast.dump(new[name]))
        for value in (0, 1, 'false'):
            with self.subTest(value=value), self.assertRaises(ValueError):
                driver.policy_source(raw_index_bypass=value)

    def test_existing_historical_author_call_keeps_its_complete_source(self):
        historical = driver.policy_source(digest_memo=False)
        self.assertEqual(historical,
                         driver.policy_source(digest_memo=False, raw_index_bypass=False))
        raw = render_assembly(driver.document(historical, 'cold_qualification_driver')).encode()
        self.assertEqual(sha256(raw).hexdigest(),
                         '122ed45fbb8a7d8c369c9a133c7ebaf67d1ff4666d4ea363d185311cd466de25')

    def test_author_refuses_changed_private_domain_or_reapplication(self):
        raw = driver.SOURCE
        cases = [
            raw.replace('length(w) != 4194304', 'length(w) != 4194303', 1),
            raw.replace('count = minimum(16384, remaining)', 'count = minimum(16385, remaining)', 1),
            raw.replace('if phase == 1101:', 'if phase == 1102:', 1),
            raw.replace('if get(w, 1500288) < 64 or amount < 64:',
                        'if get(w, 1500288) < 63 or amount < 64:', 1),
            raw + '\ndef occupied(w:mutbuf) -> u64:\n    return get(w, 1501288)\n',
            raw + driver.RAW_INDEX_ENABLED,
            driver.with_raw_index_bypass(raw),
        ]
        for candidate in cases:
            with self.assertRaises(ValueError):
                driver.with_raw_index_bypass(candidate)

    def test_vm_uniform_and_actual_different_samples_have_exact_scope(self):
        rng = random.Random(0x5214B0)
        for size in (64, 65, 127, 128, 255, 256, 4095, 4096, 16383, 16384):
            for word in (bytes(8), b'\xff' * 8, b'abcdefgh'):
                # Unaligned sample starts mean only byte-uniform words are
                # necessarily equal; use the actual independent byte slices.
                raw = (word * ((size + 7) // 8))[:size]
                expected = 0 if len({raw[a:a + 8] for a in samples(size)}) == 1 else 1
                self.assertEqual(call(self.probe, raw, size), (expected,))
            raw = rng.randbytes(size)
            self.assertEqual(call(self.probe, raw, size), (1,))
            for point in samples(size):
                altered = bytearray(size)
                altered[point] = 1
                self.assertEqual(call(self.probe, altered, size), (1,))

    def test_unsampled_difference_never_means_content_equality(self):
        for size in (128, 1024, 16384):
            observed = {i for at in samples(size) for i in range(at, at + 8)}
            hidden = next(i for i in range(size) if i not in observed)
            raw = bytearray(size)
            raw[hidden] = 1
            self.assertNotEqual(raw, bytes(size))
            self.assertEqual(call(self.probe, raw, size), (0,))
        tree = functions(driver.with_raw_index_bypass(driver.SOURCE))
        phase = next(n for n in tree['archive_step'].body
                     if isinstance(n, ast.If) and ast.unparse(n.test) == 'phase == 1101')
        branch = next(n for n in ast.walk(phase) if isinstance(n, ast.If)
                      and ast.unparse(n.test) == 'raw_index_enabled(w, count) == 0')
        self.assertEqual(ast.unparse(branch.body[0]), 'return resume(s, o, w, 1140)')
        # The entire original 1140 pack/decode/exact-byte check is unchanged.
        old = functions(driver.SOURCE)['archive_step']
        expected = next(n for n in old.body if isinstance(n, ast.If)
                        and ast.unparse(n.test) == 'phase == 1140')
        actual = next(n for n in tree['archive_step'].body if isinstance(n, ast.If)
                      and ast.unparse(n.test) == 'phase == 1140')
        self.assertEqual(ast.dump(actual), ast.dump(expected))

    def test_private_flag_resets_before_predicate_and_gates_every_store(self):
        functions_new = functions(driver.with_raw_index_bypass(driver.SOURCE))
        phase = next(n for n in functions_new['archive_step'].body if isinstance(n, ast.If)
                     and ast.unparse(n.test) == 'phase == 1101')
        self.assertEqual(ast.unparse(phase.body[1]), 'put(w, 1501288, 0)')
        eligible = phase.body[2]
        self.assertEqual(ast.unparse(eligible.test), 'count >= 64')
        self.assertEqual(ast.unparse(eligible.body[1]), 'put(w, 1501288, 1)')
        cache = functions_new['raw_cache_store']
        self.assertEqual(ast.unparse(cache.body[0].test),
                         'get(w, 1500288) < 64 or amount < 64 or get(w, 1501288) == 0')
        sites = [n for n in ast.walk(functions_new['archive_step']) if isinstance(n, ast.Call)
                 and isinstance(n.func, ast.Name) and n.func.id == 'raw_cache_store']
        self.assertEqual(len(sites), 2)

    def test_vm_outside_private_domain_is_conservative_and_read_only(self):
        for size in (0, 1, 7, 8, 63, 16385, (1 << 64) - 1):
            self.assertEqual(call(self.probe, b'', size), (1,))
        for workspace in (0, 700007, WORK - 1, WORK + 1):
            self.assertEqual(call(self.probe, b'', 64, workspace=workspace), (1,))
        for source_size, output_size in ((0, 8), (7, 8), (8, 0), (8, 7)):
            self.assertEqual(call(self.probe, b'', 64, source_size=source_size,
                                  output_size=output_size), (0xffffffff,))


if __name__ == '__main__':
    unittest.main()
