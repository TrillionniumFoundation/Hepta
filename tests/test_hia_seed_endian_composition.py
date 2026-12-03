"""Whole-composition checks, including mutations discarded by naive inverses."""
import ast
import copy
from hashlib import sha256
from pathlib import Path
import tempfile
import unittest

from hepta.hia_agent_assembly import render_assembly
from tools.generate_hia_worker_config_json import document
from tools import generate_hia_seed_cold_endian_shift_backend as author
from tools.hia_seed_direct_edges import direct_edge_program
from tools.hia_seed_private_literals import private_literal_program
from tools.hia_seed_endian_composition import (
    DIRECT_HELPERS, PRIVATE_HELPERS, PARENT_SHA256,
    composition_program, inverse_outputs,
)
from tools.hia_seed_endian_test_bridge import (
    ENTRY, SOURCE, ORIGINALS, binding_source, _actual, _ProjectedPath,
)

ROOT = Path(__file__).resolve().parents[1]


def text(tree):
    return ast.unparse(ast.fix_missing_locations(tree)) + '\n'


class EndianCompositionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.parent = author.word_read_program()
        cls.current = author.program()
        cls.tree = ast.parse(cls.current)
        cls.artifact = render_assembly(document(cls.current, ENTRY)).encode()

    def test_three_complete_originals_and_actual_checked_in_product(self):
        self.assertEqual(sha256(self.parent.encode()).hexdigest(), PARENT_SHA256)
        projections = inverse_outputs(self.parent, self.current)
        self.assertEqual(projections, {
            'parent': self.parent,
            'direct-edge': direct_edge_program(self.parent, profile='endian-shift'),
            'private-literal': private_literal_program(self.parent),
        })
        self.assertEqual(self.current, composition_program(self.parent))
        self.assertEqual(_actual(ROOT, self.artifact), self.artifact)
        self.assertEqual([node.name for node in self.tree.body[-5:]],
                         list(DIRECT_HELPERS + PRIVATE_HELPERS))

    def test_inverse_refuses_changed_targets_helpers_and_retained_functions(self):
        # Replacing modified target functions or deleting helpers during an
        # inverse must not conceal a defect in any of these complete bodies.
        names = ('edge', 'generate', 'instruction', 'word', 'get', 'put') + (
            DIRECT_HELPERS + PRIVATE_HELPERS)
        for name in names:
            with self.subTest(function=name):
                changed = copy.deepcopy(self.tree)
                function = next(node for node in changed.body if node.name == name)
                function.body.append(ast.parse('return 1').body[0])
                with self.assertRaises(ValueError):
                    inverse_outputs(self.parent, text(changed))

    def test_inverse_refuses_missing_extra_duplicate_reordered_or_noncanonical_source(self):
        changed = []
        missing = copy.deepcopy(self.tree)
        missing.body.pop()
        changed.append(text(missing))
        duplicate = copy.deepcopy(self.tree)
        duplicate.body.append(copy.deepcopy(duplicate.body[0]))
        changed.append(text(duplicate))
        extra = copy.deepcopy(self.tree)
        extra.body.extend(ast.parse('def undeclared(s:readbuf)->u64:\n    return 0').body)
        changed.append(text(extra))
        reordered = copy.deepcopy(self.tree)
        reordered.body[-2:] = reversed(reordered.body[-2:])
        changed.append(text(reordered))
        nonfunction = copy.deepcopy(self.tree)
        nonfunction.body.append(ast.parse('unexpected = 1').body[0])
        changed.append(text(nonfunction))
        changed.extend((self.current + '\n', self.parent,
                        direct_edge_program(self.parent, profile='endian-shift'),
                        private_literal_program(self.parent)))
        for source in changed:
            with self.subTest(sha256=sha256(source.encode()).hexdigest()):
                with self.assertRaises(ValueError):
                    inverse_outputs(self.parent, source)

    def test_original_author_pins_and_reapplication_refusals_remain(self):
        for source in (self.parent + '\n', self.current,
                       self.parent.replace('def edge(', 'def unknown_edge(')):
            with self.subTest(sha256=sha256(source.encode()).hexdigest()):
                for transform in (
                    lambda raw: direct_edge_program(raw, profile='endian-shift'),
                    private_literal_program, composition_program,
                ):
                    with self.assertRaises(ValueError):
                        transform(source)

    def test_full_historical_files_preserved_except_declared_binding(self):
        for profile, (case, method, filename, file_pin, method_pin) in ORIGINALS.items():
            source = (ROOT / 'tests' / filename).read_text()
            binding = binding_source(case, profile)
            self.assertEqual(source.count(binding), 1)
            original = source.replace(binding, '', 1)
            self.assertEqual(sha256(original.encode()).hexdigest(), file_pin)
            cls = next(node for node in ast.parse(original).body
                       if isinstance(node, ast.ClassDef) and node.name == case)
            old = next(node for node in cls.body
                       if isinstance(node, ast.FunctionDef) and node.name == method)
            self.assertEqual(sha256(ast.get_source_segment(original, old).encode()).hexdigest(),
                             method_pin)

    def test_projection_authenticates_actual_file_and_cannot_escape_scope(self):
        projection = b'complete authenticated historical source'
        with tempfile.TemporaryDirectory(prefix='hia-endian-composition-') as task:
            root = Path(task)
            actual_path = root / str(SOURCE)
            actual_path.parent.mkdir(parents=True)
            actual_path.write_bytes(self.artifact)
            other = root / 'other.hepta'
            other.write_bytes(b'unprojected')
            view = _ProjectedPath(root, self.artifact, projection)
            self.assertEqual((view / str(SOURCE)).read_bytes(), projection)
            self.assertEqual((view / 'other.hepta').read_bytes(), b'unprojected')
            for path in ('../escape', '/absolute'):
                with self.assertRaises(ValueError):
                    view / path
            actual_path.write_bytes(self.artifact[:-1] + b'!')
            with self.assertRaises(ValueError):
                (view / str(SOURCE)).read_bytes()
            actual_path.unlink()
            actual_path.symlink_to(other)
            with self.assertRaises(ValueError):
                (view / str(SOURCE)).read_bytes()


if __name__ == '__main__':
    unittest.main()
