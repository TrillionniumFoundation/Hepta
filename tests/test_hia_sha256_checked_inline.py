"""Finite independent-VM controls for the explicit Worker SHA call expansion.

The unchanged byte and checked-word defaults remain separate historical source
profiles.  These source/VM controls do not grant native or installation scope.
"""
from __future__ import annotations

import ast
from hashlib import sha256
from pathlib import Path
import struct
import unittest

from hepta.hia_agent_assembly import assemble_program, render_assembly
from tools.generate_hia_cli_discovery_json import document
from tools.generate_hia_sha256 import _inline_word_sha256, source_program
from tests.test_hia_sha256_stream_transition_equivalence import vm_frame

ROOT = Path(__file__).resolve().parents[1]


class GenericCheckedWordSourceTests(unittest.TestCase):
    def test_partial_discovery_names_keep_the_supplied_word_semantics(self):
        # A user-defined record helper is ordinary source; its name alone must
        # not opt this module into discovery table address calculations.
        source = '''
def transform(s:readbuf, o:mutbuf, w:mutbuf) -> u32:
    if length(s) < 8 or length(o) < 8:
        return 4294967293
    value = record(word_load(s, 0))
    word_store(o, 0, value)
    return 8
def record(value:u64) -> u64:
    return value + 9
'''
        program = assemble_program(render_assembly(document(
            source, module='generic_word_transform', word_memory=True)))
        for value in (0, 17, (1 << 64) - 1):
            payload = value.to_bytes(8, 'little')
            output = b'\xa5' * 16
            expected = ((value + 9) % (1 << 64)).to_bytes(8, 'little') + output[8:]
            self.assertEqual(vm_frame(program, payload, output, b''),
                             (8, payload, expected, b''))
        for payload, output in ((b'\x01' * 7, b'\xa5' * 16),
                                (b'\x01' * 8, b'\xa5' * 7)):
            self.assertEqual(vm_frame(program, payload, output, b''),
                             (0xfffffffd, payload, output, b''))

    def test_complete_discovery_family_still_refuses_a_changed_helper(self):
        from tools import generate_hia_cli_discovery_json as generator
        source, _ = generator.source_program()
        nodes = ast.parse(source)
        record = next(node for node in nodes.body if node.name == 'record')
        record.body[0].value = ast.Constant(0)
        with self.assertRaisesRegex(ValueError, 'linear helper body changed: record'):
            document(ast.unparse(ast.fix_missing_locations(nodes)), word_memory=True)


class CheckedInlineShaSourceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.original = assemble_program(render_assembly(document(
            source_program(word_memory=True), module='sha_word_original', word_memory=True)))
        cls.current = assemble_program(render_assembly(document(
            source_program(word_memory=True, inline_helpers=True), module='sha_word_inline', word_memory=True)))

    def test_both_existing_default_sources_remain_complete_original_bytes(self):
        self.assertEqual(sha256(source_program().encode()).hexdigest(),
                         '91617984b3cf9a95719ced24ebdfe3b2bc8db852ddc739319849c3e1512b8b3b')
        self.assertEqual(sha256(source_program(word_memory=True).encode()).hexdigest(),
                         'b8a83c547dbb24067db79e721f86f60cb255c18417ac8e6186667e1ca5aadf66')

    def test_full_buffer_VM_equivalence_at_padding_boundaries(self):
        for size in (0, 1, 55, 56, 63, 64, 65, 119, 120, 128):
            with self.subTest(size=size):
                payload = bytes((i*137+129) & 255 for i in range(size))
                output, workspace = b'\xa5'*40, b'\x5a'*1096
                original = vm_frame(self.original, payload, output, workspace)
                current = vm_frame(self.current, payload, output, workspace)
                self.assertEqual(current, original)
                self.assertEqual(current[:3], (32, payload, sha256(payload).digest()+b'\xa5'*8))
                self.assertEqual(current[3][1088:], b'\x5a'*8)

    def test_FIPS_vectors_in_independent_VM(self):
        vectors = (
            (b'', 'e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855'),
            (b'abc', 'ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad'),
            (b'abcdbcdecdefdefgefghfghighijhijkijkljklmklmnlmnomnopnopq',
             '248d6a61d20638b8e5c026930c3e6039a33ce45964ff2167f6ecedd419db06c1'))
        for payload, expected in vectors:
            result = vm_frame(self.current, payload, bytes(32), bytes(1088))
            self.assertEqual(result[:3], (32, payload, bytes.fromhex(expected)))

    def test_same_refusal_and_no_write_for_short_output_workspace_or_long_input(self):
        cases = ((b'abc', b'\xa5'*31, b'\x5a'*1088),
                 (b'abc', b'\xa5'*32, b'\x5a'*1087),
                 (bytes((8 << 20)+1), b'\xa5'*32, b'\x5a'*1088))
        for payload, output, workspace in cases:
            for program in (self.original, self.current):
                self.assertEqual(vm_frame(program, payload, output, workspace),
                                 (0xfffffffd, payload, output, workspace))

    def test_checked_word_profile_required_for_explicit_expansion(self):
        for options in ({'inline_helpers': True}, {'inline_helpers': 1, 'word_memory': True},
                        {'inline_helpers': 'yes', 'word_memory': True}):
            with self.subTest(options=options), self.assertRaises(ValueError):
                source_program(**options)

    def test_authoring_refuses_observable_store_result_or_effectful_rotation(self):
        bodies = (
            '    return put(w,0,1)',
            '    return rotate(get(w,0),7)',
            '    return rotate(x,0)',
            '    return rotate(x,32)',
            '    return get(o,0)',
            '    put(o,0,1)\n    return 0',
        )
        for body in bodies:
            text = 'def sha256(s:readbuf,o:mutbuf,w:mutbuf) -> u32:\n'+body+'\n'
            with self.subTest(body=body), self.assertRaises(ValueError):
                _inline_word_sha256(text)

    def test_other_helpers_and_initial_domain_guard_remain_identical(self):
        old = ast.parse(source_program(word_memory=True))
        new = ast.parse(source_program(word_memory=True, inline_helpers=True))
        self.assertEqual([ast.dump(x) for x in old.body[1:]], [ast.dump(x) for x in new.body[1:]])
        self.assertEqual(ast.dump(old.body[0].body[0]), ast.dump(new.body[0].body[0]))

    def test_full_worker_keeps_role_digest_machine_and_extent_refusals(self):
        from tools.generate_hia_readonly_worker_capsule import FULL_SOURCE, source_program as capsule_source
        path = ROOT/FULL_SOURCE
        generated = render_assembly(document(capsule_source(artifact=True, evaluate_full=True),
                                             module=path.stem, word_memory=True)).encode()
        self.assertEqual(path.read_bytes(), generated)
        program = assemble_program(generated)
        payload = bytearray(range(128)); payload[:6] = b'\x7fELF\x02\x01'; payload[18:20] = b'\x3e\0'
        original = bytes(payload)
        wanted = sha256(original).digest()
        good = bytes(32)+wanted+struct.pack('<3Q', 2, 1, len(original))
        result = vm_frame(program, original, good, bytes(1088))
        self.assertEqual(result[:3], (1, original, wanted+good[32:]))
        payload[-1] ^= 128
        changed = bytes(payload)
        result = vm_frame(program, changed, good, bytes(1088))
        self.assertEqual(result[:3], (0, changed, sha256(changed).digest()+good[32:]))
        bad_machine = bytearray(original); bad_machine[18] = 183
        for wire, record in ((bytes(bad_machine), good),
                             (original, bytes(32)+wanted+struct.pack('<3Q', 2, 0, len(original))),
                             (original, bytes(32)+wanted+struct.pack('<3Q', 2, 1, len(original)-1))):
            self.assertEqual(vm_frame(program, wire, record, bytes(1088)),
                             (0, wire, record, bytes(1088)))


if __name__ == '__main__':
    unittest.main()
