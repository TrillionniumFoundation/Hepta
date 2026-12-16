"""Actual-source loop/interface controls; no VM, native code or target execution."""
import ast
import copy
import json
from pathlib import Path
import re
import unittest

from hepta import hia_current_budgeted_loop_contract as contract
from hepta import hia_current_budgeted_cfg_contract as retained_contract
from tools import hia_current_budgeted_loop_author as author
from tools import generate_hia_current_budgeted_loop_object as object_author
from tools import generate_hia_current_budgeted_cfg_object as retained_object
from tools import generate_hia_selfhost as current
from tools import hia_scalar_module_support as limits

ROOT = Path(__file__).resolve().parents[1]


class CurrentBudgetedLoopTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.actual = (ROOT / contract.CURRENT_SOURCE['path']).read_bytes()
        cls.projection = contract.project_current_compiler_loop_slice(cls.actual)
        cls.complete = json.loads(cls.projection.canonical_core)
        cls.functions = {f['name']: f for f in cls.complete['functions']}
        cls.requests_raw = contract.prepare_current_loop_object_requests(
            cls.actual, cls.projection.projection_bytes)
        cls.requests = json.loads(cls.requests_raw)
        cls.signatures = cls.requests['actual_signatures']

    def test_full_admission_and_real_two_function_loop_closure(self):
        self.assertEqual(len(self.complete['functions']), 127)
        rows = self.requests['module_requests']
        self.assertEqual([r['source_function_indices'] for r in rows], [[112], [39]])
        bodies = [r['json_input']['core']['functions'][0] for r in rows]
        self.assertEqual(bodies, [self.functions[n] for n in ('f112', 'f39')])
        self.assertEqual([len(f['blocks']) for f in bodies], [8, 1])
        self.assertEqual([sum(len(b['ops']) for b in f['blocks']) for f in bodies], [28, 27])
        relation = self.requests['loop_relations']['f112']
        self.assertEqual(len(relation['back_edges']), 1)
        edge = relation['back_edges'][0]
        self.assertEqual((edge['from'], edge['to']), ('b7', 'b3'))
        self.assertEqual(edge['arguments'], ['v64', 'v65', 'v67', 'v68', 'v69', 'v73'])
        self.assertTrue(all(e['resource_origins'] == [0, 1] and e['parallel_copy_required']
                            for e in relation['edges']))
        self.assertFalse(relation['loop_iteration_fuel_provided'])

    def test_complete_actual_import_and_mixed_public_signature(self):
        rows = self.requests['module_requests']
        self.assertEqual([r['public_roots'] for r in rows], [['f112'], []])
        self.assertEqual([r['output_profile'] for r in rows], ['elf', 'flat'])
        self.assertEqual(self.signatures['f112']['params'], ['readbuf', 'mutbuf', 'u64'])
        self.assertEqual([r['symbol'] for r in rows[0]['json_input']['imports']], ['f39'])
        for row in rows:
            self.assertEqual(row['json_input_pin'], contract._pin(contract._wire(row['json_input'])))
            for declaration in row['actual_import_interfaces']:
                target = self.functions[declaration['target']]
                self.assertEqual(declaration['signature'], contract._signature(target))
                self.assertEqual(declaration['signature']['param_names'],
                                 [p['name'] for p in target['params']])
        boundary = self.requests['call_contract']
        for flag in ('symbolic_origins_establish_physical_disjointness',
                     'storage_ownership_established', 'general_recursive_modules_supported',
                     'loop_iteration_fuel_provided', 'local_edge_budget_reinitialization'):
            self.assertFalse(boundary[flag])
        for flag in ('object_emitted', 'linked', 'target_executed', 'native_abi_qualified',
                     'old_profile_qualification_inherited'):
            self.assertFalse(self.requests[flag])

    def test_source_and_projection_rebinding_are_rejected(self):
        with self.assertRaises(contract.CurrentBudgetedLoopRejected):
            contract.project_current_compiler_loop_slice(self.actual + b'\n')
        plan = json.loads(self.projection.projection_bytes)
        body = plan['modules'][0]['projected_core']['functions'][0]
        body['blocks'][-1]['term']['args'][-1] = 'v70'
        with self.assertRaises(contract.CurrentBudgetedLoopRejected):
            contract.prepare_current_loop_object_requests(self.actual, contract._wire(plan))
        with self.assertRaises(retained_contract.CurrentBudgetedCfgRejected):
            retained_contract.check_current_cfg_projection(self.actual, self.projection.projection_bytes)
        changed = copy.deepcopy(self.requests)
        changed['call_contract']['local_edge_budget_reinitialization'] = True
        with self.assertRaises(contract.CurrentBudgetedLoopRejected):
            contract.check_current_loop_object_requests(
                self.actual, self.projection.projection_bytes, contract._wire(changed))

    def test_read_only_buffer_cannot_be_used_by_byte_store(self):
        function = copy.deepcopy(self.functions['f112'])
        block = next(b for b in function['blocks'] if b['id'] == 'b4')
        block['ops'].append({'op': 'buffer.store', 'args': ['v34', 'v49', 'v50'],
                             'out': [], 'attrs': {}})
        with self.assertRaisesRegex(contract.CurrentBudgetedLoopRejected, 'byte store'):
            contract._loop_function(function, self.signatures)

    def test_backedge_cannot_change_resource_order_or_leave_function(self):
        for change in ('swap', 'missing-target', 'resource-as-scalar'):
            function = copy.deepcopy(self.functions['f112'])
            edge = function['blocks'][-1]['term']
            if change == 'swap':
                edge['args'][:2] = reversed(edge['args'][:2])
            elif change == 'missing-target':
                edge['target'] = 'absent'
            else:
                edge['args'][-1] = edge['args'][0]
            with self.subTest(change=change), self.assertRaises(contract.CurrentBudgetedLoopRejected):
                contract._loop_function(function, self.signatures)

    def test_read_borrow_is_not_promoted_to_mutable_call_parameter(self):
        function = copy.deepcopy(self.functions['f112'])
        block = next(b for b in function['blocks'] if b['id'] == 'b2')
        call = next(o for o in block['ops'] if o['op'] == 'call')
        call['args'][0] = 'v17'
        with self.assertRaisesRegex(contract.CurrentBudgetedLoopRejected, 'call signature'):
            contract._loop_function(function, self.signatures)
        signature = copy.deepcopy(self.signatures['f112'])
        signature['params'][1] = 'readbuf'
        with self.assertRaises(contract.CurrentBudgetedLoopRejected):
            contract._resource_count(signature)

    def test_original_budget_and_global_representation_limits_retained(self):
        support = object_author.support_definitions()
        for name in ('function_start', 'frame', 'copy_argument'):
            self.assertEqual(support[name], author.definition(current.SOURCE, name))
            self.assertEqual(support[name], retained_object.support_definitions()[name])
        self.assertEqual(object_author.FIX_ALL, retained_object.FIX_ALL)
        self.assertEqual(contract.MAX_CALL_DEPTH, 256)
        self.assertEqual(contract.MAX_CALL_STACK_BYTES, 6 << 20)
        self.assertEqual(contract.CALL_BUDGET, 3221225728)
        self.assertEqual(limits.CONSTANTS['MAX_INSTRUCTIONS'], 8192)
        self.assertEqual((contract.MAX_PROFILE_BLOCKS, retained_contract.MAX_PROFILE_BLOCKS), (8, 5))
        template = object_author.owner_template()
        self.assertIn('f >= 128', template)
        self.assertIn('first + blocks > 1536', template)
        instruction = author.definition(template, 'module_instruction')
        self.assertIn('if t == 6 or t == 7:\n', instruction)
        old = author.definition(retained_object.owner_template(), 'module_value_operation')
        new = author.definition(template, 'module_value_operation')
        begin = '    if op == @int.shl.checked@ or op == @int.shr.checked@:'
        end = '    if at != t or bt != t'
        self.assertEqual(old[old.index(begin):old.index(end)], new[new.index(begin):new.index(end)])

    def test_backedge_uses_full_parallel_copy_without_budget_initialization(self):
        template = object_author.owner_template()
        edge = author.definition(template, 'cfg_edge')
        self.assertLess(edge.index('copy_argument(o, w, v, i, variable(w, v))'),
                        edge.index('store_var(o, w, v, 0)'))
        self.assertIn('if t == 6 or t == 7:\n', edge)
        self.assertIn('store_var(o, w, v, 1)', edge)
        self.assertIn('get(w, bb + 16) != get(w, 72)', edge)
        self.assertIn('cfg_resource_origin(w, v) != i', edge)
        self.assertNotIn('b < get(w, 96)', edge)
        self.assertNotIn('CALL_BUDGET', edge)
        self.assertNotIn('function_start', edge)
        self.assertIn('relocation(o, w, 2, bid)', edge)
        symbolic = re.sub(r'@([^@]+)@', lambda m: 'TOK_' + m[1].encode().hex(), template)
        budget_uses = [n.name for n in ast.parse(symbolic).body for x in ast.walk(n)
                       if isinstance(x, ast.Name) and x.id == 'CALL_BUDGET']
        self.assertEqual(budget_uses, ['export_wrapper'])
        call = author.definition(template, 'module_instruction')
        self.assertLess(call.index('copy_argument(o, w, av, i, at)'),
                        call.index('mem(o, w, 139, 2, 5, 18446744073709551600)'))
        for field in ('MAGIC', 'LINK_MAGIC', 'ABI_MAGIC', 'ELF_FLAGS',
                      'NAMESPACE_PREFIX', 'PUBLIC_PREFIX'):
            self.assertNotEqual(getattr(contract, field), getattr(retained_contract, field))


if __name__ == '__main__':
    unittest.main()
