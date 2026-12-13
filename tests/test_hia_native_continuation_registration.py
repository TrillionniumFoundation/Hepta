"""Run all six original controls with the explicit 1908 expected-count input.

The complete original file remains byte-identical. Its original 1890 physical
domain is retained separately; this current selection has one disclosed literal
input change, an exact whole-module AST inverse, and every original test ID.
"""
import ast
from copy import deepcopy
from hashlib import sha256
from pathlib import Path
from types import ModuleType
import unittest

from tools import hia_native_continuation_source as source

ROOT = Path(__file__).resolve().parents[1]
SELF = 'tests/test_hia_native_continuation_registration.py'
ORIGINAL = 'tests/test_hia_current_caller_registration.py'
PIN = (3843, '2b2217dfd0da3a8f3deb877c8e35190536edeb04e1a6b415d467cd2a9dede602')
EXECUTED_SOURCE = Path(__file__).read_bytes()
SELECTION = None


def selected_module(raw):
    source.require((len(raw), sha256(raw).hexdigest()) == PIN,
                   'complete original registration controls differ')
    first = ast.parse(raw)
    before = ast.parse('self.assertEqual(len(domain.native), 1890)').body[0]
    after = ast.parse('self.assertEqual(len(domain.native), 1908)').body[0]
    def replace(tree, old, new):
        class Select(ast.NodeTransformer):
            count = 0
            def visit_Expr(self, node):
                if ast.dump(node, include_attributes=False) == ast.dump(old, include_attributes=False):
                    self.count += 1
                    return deepcopy(new)
                return self.generic_visit(node)
        visit = Select()
        result = visit.visit(deepcopy(tree))
        source.require(visit.count == 1, 'exactly one original count-input expression required')
        return result
    chosen = replace(first, before, after)
    restored = replace(chosen, after, before)
    source.require(ast.dump(restored, include_attributes=False) == ast.dump(first, include_attributes=False),
                   'complete original registration AST inverse differs')
    module = ModuleType(ORIGINAL[:-3].replace('/', '.'))
    module.__dict__.update(__file__=str(ROOT / ORIGINAL), __package__='tests')
    exec(compile(ast.fix_missing_locations(chosen), str(ROOT / ORIGINAL), 'exec'), vars(module))
    ids = [module.__name__ + '.' + node.name + '.' + name
           for node in first.body if isinstance(node, ast.ClassDef)
           for name in sorted(n.name for n in node.body if isinstance(n, ast.FunctionDef) and n.name.startswith('test_'))]
    source.require(len(ids) == len(set(ids)) == 6, 'complete original registration test inventory differs')
    return module, ids


def load_tests(loader, tests, pattern):
    global SELECTION
    held = source.SourceInputs(ROOT)
    source.require(held.current(SELF) == EXECUTED_SOURCE
                   and held.spec['release']['stages'] == 41
                   and len(held.spec['native']['authority_paths']) == 1908,
                   'explicit current registration input belongs to another domain')
    raw = held.current(ORIGINAL)
    selected, expected = selected_module(raw)
    suite = loader.loadTestsFromModule(selected)
    pending, loaded = [suite], []
    while pending:
        test = pending.pop()
        if isinstance(test, unittest.TestSuite):
            pending.extend(reversed(list(test)))
        else:
            loaded.append(test.id())
    source.require(loaded == expected and not loader.errors,
                   'complete current registration controls were omitted')
    SELECTION = {'original_file': ORIGINAL, 'original_source_sha256': PIN[1],
                 'original_expected_native_count': 1890, 'selected_expected_native_count': 1908,
                 'complete_original_ids': expected, 'whole_module_ast_inverse_verified': True,
                 'physical_original_file_rewritten': False, 'historical_qualification_transferred': False}
    class CompleteSourceSuite(unittest.TestSuite):
        def run(self, result, debug=False):
            held.verify()
            try:
                return super().run(result, debug=debug)
            finally:
                source.require(held.current(ORIGINAL) == raw and held.current(SELF) == EXECUTED_SOURCE,
                               'registration source controls changed during execution')
                held.verify()
    return CompleteSourceSuite([suite])
