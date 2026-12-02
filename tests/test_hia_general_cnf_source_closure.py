"""Rebuild both CNF authors and check their relocated complete SHA state."""
from __future__ import annotations

import ast
from hashlib import sha256
from pathlib import Path
import random
import unittest

from hepta.hia_agent_assembly import assemble_program, render_assembly
from tests.test_hia_sha256_stream_transition_equivalence import vm_frame, vm_helper
from tools.generate_hia_cold_document import document
from tools.generate_hia_cold_sha_alias import Builder, nonalias_source
from tools.hia_general_cnf_common import CONSTANTS, sha_source

ROOT = Path(__file__).resolve().parents[1]
STATE_BYTES = 1184
SHA_BASE = CONSTANTS['SHA_BASE']


def sha_program(source, *, relocate=False):
    tree = ast.parse(source)
    if relocate:
        class Bind(ast.NodeTransformer):
            def visit_Name(self, node):
                if node.id == 'SHA_BASE':
                    return ast.copy_location(ast.Constant(SHA_BASE), node)
                return node
        tree = ast.fix_missing_locations(Bind().visit(tree))
    names = {node.name: 'f' + str(index) for index, node in enumerate(tree.body)}
    core = document(ast.unparse(tree), 'cnf_sha_state_control', builder_type=Builder)
    return assemble_program(render_assembly(core)), names


class GeneralCnfSourceClosureTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.original, cls.original_names = sha_program(nonalias_source())
        cls.relocated = {profile: sha_program(sha_source(profile), relocate=True)
                         for profile in ('scalar', 'call')}

    def test_both_complete_authors_regenerate_the_checked_in_hia(self):
        from tools.generate_hia_general_cnf import policy_source
        from tools.generate_hia_general_call_cnf import program

        for name, expected_sha, core in (
            ('general_cnf', 'cfa0efc88f6ba4d27fb53786c1b0e7cb372051c85f41e5159af97bd21e66d404',
             document(policy_source(), 'general_cnf', builder_type=Builder)),
            ('general_call_cnf', '75235b250357625c032f21e976b0c71f82da56686a66c30cdb1d6e0cd7c83a6e',
             program()),
        ):
            with self.subTest(role=name):
                generated = render_assembly(core).encode()
                self.assertEqual(generated,
                    (ROOT / 'examples/hia_bootstrap' / (name + '.hepta')).read_bytes())
                self.assertEqual(sha256(generated).hexdigest(), expected_sha)
                # Parse the complete regenerated program, including every call.
                assemble_program(generated)

    def test_initialization_preserves_the_exact_sha_window_and_surrounding_bytes(self):
        state = bytes((index * 131 + 91) & 255 for index in range(STATE_BYTES))
        expected = vm_frame(self.original, b'\0', b'\xa5' * 41, state)
        self.assertEqual(expected[0], 0)
        prefix, suffix = b'\x91' * SHA_BASE, b'\xd3' * 37
        for profile, (program, names) in self.relocated.items():
            with self.subTest(profile=profile):
                outcome, actual = vm_helper(program, names['sha_initialize'], prefix + state + suffix)
                self.assertEqual(outcome, ('returned', (0,)))
                self.assertEqual(actual, prefix + expected[3] + suffix)

    def test_both_original_profiles_preserve_the_complete_relocated_full_width_state(self):
        rng = random.Random(0x434e46534841)
        states = [bytes(STATE_BYTES), b'\xff' * STATE_BYTES]
        states.extend(rng.randbytes(STATE_BYTES) for _ in range(16))
        for index, state in enumerate(states):
            with self.subTest(case=index, state_sha256=sha256(state).hexdigest()):
                outcome, expected = vm_helper(self.original,
                    self.original_names['compress'], state)
                prefix, suffix = rng.randbytes(SHA_BASE), rng.randbytes(37)
                for profile, (program, names) in self.relocated.items():
                    with self.subTest(profile=profile):
                        relocated_outcome, actual = vm_helper(program,
                            names['sha_compress'], prefix + state + suffix)
                        self.assertEqual(relocated_outcome, outcome)
                        self.assertEqual(actual, prefix + expected + suffix)


if __name__ == '__main__':
    unittest.main()
