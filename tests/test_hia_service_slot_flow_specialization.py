"""Check the retained carrier migration and its ordered effect-call relation."""
from __future__ import annotations
import copy
from hashlib import sha256
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import z3
from hepta.hia_agent_assembly import assemble_program
from tools import hia_service_slot_flow_specialization as migration

def satisfiable(condition):
    solver = z3.Solver()
    solver.set(timeout=5000)
    solver.add(condition)
    answer = solver.check()
    if answer == z3.unknown:
        raise AssertionError('effect-call relation was not decided: ' + solver.reason_unknown())
    return answer == z3.sat

def traces(function, arguments, *, block_id=None):
    """Symbolically follow this finite scalar CFG, keeping all calls opaque.

    Every call can observe or change memory and can trap. Its exact arguments
    and position remain in the trace, including calls whose result is unused.
    Equal complete traces therefore also have equal trapping prefixes. No heap
    simplification, no borrowed-buffer disjointness and no call purity is used.
    """
    blocks = {block['id']: block for block in function['blocks']}
    first = blocks[function['entry'] if block_id is None else block_id]
    pending = [(first['id'], tuple(arguments), z3.BoolVal(True), (), 0)]
    result = []
    while pending:
        identifier, inputs, condition, calls, steps = pending.pop()
        if steps >= 32:
            raise AssertionError('selected finite CFG exceeded its unchanged traversal bound')
        block = blocks[identifier]
        if len(inputs) != len(block['params']):
            raise AssertionError('source CFG argument count differs')
        values = {param['name']: value for param, value in zip(block['params'], inputs)}
        for operation in block['ops']:
            args = tuple(values[name] for name in operation['args'])
            opcode, outputs = operation['op'], operation['out']
            if len(outputs) != 1:
                raise AssertionError('selected scalar operation result shape differs')
            if opcode == 'const':
                if outputs[0]['type'] != 'u64' or type(operation['attrs']['value']) is not int:
                    raise AssertionError('selected literal type differs')
                value = z3.BitVecVal(operation['attrs']['value'], 64)
            elif opcode == 'compare.eq':
                value = args[0] == args[1]
            elif opcode == 'compare.ge':
                value = z3.UGE(*args)
            elif opcode == 'compare.le':
                value = z3.ULE(*args)
            elif opcode == 'call':
                calls = (*calls, (operation['attrs']['function'], args))
                value = z3.BitVec('opaque_call_result_' + str(len(calls) - 1), 64)
            else:
                raise AssertionError('unmodeled operation in the fixed specialization: ' + opcode)
            values[outputs[0]['name']] = value
        term = block['term']
        if term['op'] == 'ret':
            result.append((condition, calls, tuple(values[name] for name in term['values'])))
            continue
        if term['op'] == 'jump':
            edges = ((term, condition),)
        elif term['op'] == 'branch':
            test = values[term['cond']]
            edges = ((term['then'], z3.And(condition, test)),
                     (term['else'], z3.And(condition, z3.Not(test))))
        else:
            raise AssertionError('unmodeled terminal in the fixed specialization')
        for edge, path in edges:
            if satisfiable(path):
                pending.append((edge['target'], tuple(values[name] for name in edge['args']),
                                path, calls, steps + 1))
    if not result or satisfiable(z3.Not(z3.Or(*(path for path, _, _ in result)))):
        raise AssertionError('finite specialization did not cover all scalar inputs')
    return result

def different(left, right):
    if isinstance(left, str) or isinstance(right, str):
        return z3.BoolVal(left != right)
    return left != right

def equivalent(left, right):
    checked = 0
    for lpath, lcalls, lresult in left:
        for rpath, rcalls, rresult in right:
            path = z3.And(lpath, rpath)
            if not satisfiable(path):
                continue
            checked += 1
            if len(lcalls) != len(rcalls) or len(lresult) != len(rresult):
                return False
            inequalities = []
            for (lname, largs), (rname, rargs) in zip(lcalls, rcalls):
                if lname != rname or len(largs) != len(rargs):
                    return False
                inequalities.extend(different(a, b) for a, b in zip(largs, rargs))
            inequalities.extend(different(a, b) for a, b in zip(lresult, rresult))
            if satisfiable(z3.And(path, z3.Or(*inequalities))):
                return False
    return checked > 0

class ServiceFlowSpecialization(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.source = (ROOT / migration.RELATIVE_SOURCE).read_bytes()
        cls.original = migration.original_source(cls.source)
        cls.fixed = migration.specialize(cls.source)
        cls.old_core = assemble_program(cls.original).as_dict()
        cls.new_core = assemble_program(cls.fixed).as_dict()
        cls.old_functions = {row['name']: row for row in cls.old_core['functions']}
        cls.new_functions = {row['name']: row for row in cls.new_core['functions']}
        cls.reference = traces(cls.old_functions['f53'], ('output', 'state', z3.BitVecVal(30, 64)))
        cls.replacement = traces(cls.new_functions['f116'], ('output', 'state'), block_id='b3')

    def test_complete_original_and_reversible_migration(self):
        self.assertEqual(len(self.original), migration.ORIGINAL_BYTES)
        self.assertEqual(sha256(self.original).hexdigest(), migration.ORIGINAL_SHA256)
        self.assertEqual(migration.original_source(self.fixed), self.original)
        self.assertEqual(migration.specialize(self.fixed), self.fixed)
        self.assertEqual(self.source, self.fixed)

    def test_core_schema_effects_resources_and_other_functions_preserved(self):
        self.assertEqual(self.old_core['schema'], self.new_core['schema'])
        self.assertEqual(self.old_core['schema'], 'hepta.hia.program.v8')
        for name, before in self.old_functions.items():
            after = self.new_functions[name]
            if name != 'f116':
                self.assertEqual(before, after)
            else:
                self.assertEqual({k: v for k, v in before.items() if k != 'blocks'},
                                 {k: v for k, v in after.items() if k != 'blocks'})
                self.assertEqual([b for b in before['blocks'] if b['id'] != 'b3'],
                                 [b for b in after['blocks'] if b['id'] != 'b3'])

    def test_original_cycle_and_entire_new_acyclic_call_graph(self):
        graph = migration.call_graph(self.original)
        cycle = ('f39', 'f5', 'f17', 'f116', 'f53', 'f39')
        self.assertTrue(all(b in graph[a] for a, b in zip(cycle, cycle[1:])))
        with self.assertRaisesRegex(ValueError, 'static call cycle'):
            migration.acyclic_order(self.original)
        self.assertEqual(set(migration.acyclic_order(self.fixed)), set(graph))

    def test_all_u64_port_results_preserve_ordered_calls_and_return(self):
        self.assertEqual(len(self.reference), 2)
        self.assertEqual(len(self.replacement), 1)
        self.assertTrue(equivalent(self.reference, self.replacement))
        for _, calls, _ in self.replacement:
            self.assertEqual([name for name, _ in calls], ['f91', 'f83', 'f83', 'f61'])

    def test_each_possible_trapping_call_has_identical_prior_effects(self):
        for prefix in range(1, 5):
            before = [(p, calls[:prefix], ()) for p, calls, _ in self.reference]
            after = [(p, calls[:prefix], ()) for p, calls, _ in self.replacement]
            self.assertTrue(equivalent(before, after))

    def test_effectful_read_and_write_mutations_are_rejected(self):
        function = self.new_functions['f116']
        block = next(b for b in function['blocks'] if b['id'] == 'b3')
        for index in (1, 3, 5, 6, 8, 9):
            mutant = copy.deepcopy(function)
            selected = next(b for b in mutant['blocks'] if b['id'] == 'b3')
            operation = selected['ops'][index]
            if operation['op'] != 'const':
                continue
            operation['attrs']['value'] += 1
            self.assertFalse(equivalent(self.reference,
                traces(mutant, ('output', 'state'), block_id='b3')))
        mutant = copy.deepcopy(function)
        selected = next(b for b in mutant['blocks'] if b['id'] == 'b3')
        selected['ops'] = [op for op in selected['ops'] if not
            (op['op'] == 'call' and op['attrs']['function'] == 'f91')]
        self.assertFalse(equivalent(self.reference,
            traces(mutant, ('output', 'state'), block_id='b3')))

    def test_changed_selector_or_unrelated_source_is_refused(self):
        for changed in (self.fixed.replace(b'"value":30}', b'"value":31}', 1),
                        self.fixed.replace(b'service_slot_lease_flow\n', b'other_service_flow\n', 1),
                        self.fixed + b'\n'):
            with self.assertRaises(ValueError):
                migration.specialize(changed)

if __name__ == '__main__':
    unittest.main(verbosity=2)
