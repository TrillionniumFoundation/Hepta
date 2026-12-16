"""Actual-source and author-contract controls; never run native code or a VM."""
import ast
import copy
import json
from pathlib import Path
import re
import unittest
from hepta import hia_current_budgeted_cfg_contract as contract
from hepta import hia_current_budgeted_word_contract as retained_contract
from tools import hia_current_budgeted_cfg_author as author
from tools import generate_hia_current_budgeted_cfg_object as object_author
from tools import generate_hia_current_budgeted_cfg_frontend as frontend_author
from tools import generate_hia_current_budgeted_cfg_linker as linker_author
from tools import generate_hia_current_budgeted_word_frontend as retained_frontend
from tools import generate_hia_current_budgeted_word_linker as retained_linker
from tools import generate_hia_borrowed_write_module_object as retained_write
from tools import generate_hia_borrowed_cfg_module_object as retained_cfg
from tools import generate_hia_selfhost as current
from tools.hia_scalar_module_support import EXTENDED_SUPPORT

ROOT = Path(__file__).resolve().parents[1]

def definitions(raw):
    nodes = ast.parse(raw).body
    assert all(isinstance(n, ast.FunctionDef) for n in nodes)
    assert len({n.name for n in nodes}) == len(nodes)
    return {n.name: ast.dump(n, include_attributes=False) for n in nodes}

class CurrentBudgetedCfgTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.actual = (ROOT / contract.CURRENT_SOURCE['path']).read_bytes()
        cls.projection = contract.project_current_compiler_cfg_slice(cls.actual)
        cls.requests_raw = contract.prepare_current_cfg_object_requests(cls.actual, cls.projection.projection_bytes)
        cls.requests = json.loads(cls.requests_raw)
        cls.complete = json.loads(cls.projection.canonical_core)
        cls.functions = {f['name']: f for f in cls.complete['functions']}
        cls.signatures = cls.requests['actual_signatures']

    def test_real_f25_f38_f39_bodies_and_complete_interfaces(self):
        self.assertEqual(len(self.complete['functions']), 127)
        rows = self.requests['module_requests']
        self.assertEqual([r['source_function_indices'] for r in rows], [[25], [38], [39]])
        self.assertEqual([r['public_roots'] for r in rows], [['f25'], [], []])
        self.assertEqual([r['output_profile'] for r in rows], ['elf', 'flat', 'flat'])
        bodies = [r['json_input']['core']['functions'][0] for r in rows]
        self.assertEqual(bodies, [self.functions[n] for n in ('f25', 'f38', 'f39')])
        self.assertEqual([len(f['blocks']) for f in bodies], [5, 1, 1])
        self.assertEqual([sum(len(b['ops']) for b in f['blocks']) for f in bodies], [17, 25, 27])
        for row in rows:
            self.assertEqual(row['json_input_pin'], contract._pin(contract._wire(row['json_input'])))
            for declaration in row['actual_import_interfaces']:
                target = self.functions[declaration['target']]
                self.assertEqual(declaration['signature'], contract._signature(target))
                self.assertEqual(declaration['signature']['param_names'], [p['name'] for p in target['params']])
        self.assertEqual(self.signatures['f25']['params'], ['mutbuf','mutbuf','u64'])
        self.assertEqual([r['symbol'] for r in rows[0]['json_input']['imports']], ['f38','f39'])

    def test_actual_edges_keep_order_and_calls_use_second_origin(self):
        f = self.functions['f25']
        finite = contract._finite_cfg_function(f, self.signatures)
        self.assertEqual([b['id'] for b in f['blocks']], ['b0','b1','b3','b5','b6'])
        self.assertEqual(len(finite['edges']), 6)
        self.assertTrue(all(e['resource_origins'] == [0, 1] and e['parallel_copy_required'] for e in finite['edges']))
        calls = [o for b in f['blocks'] for o in b['ops'] if o['op'] == 'call']
        self.assertEqual([(o['attrs']['function'], o['args'][0]) for o in calls], [('f39','v10'),('f38','v34')])
        for flag in ('symbolic_origins_establish_physical_disjointness','storage_ownership_established',
                     'general_recursive_modules_supported'):
            self.assertFalse(self.requests['call_contract'][flag])
        for flag in ('object_emitted','linked','target_executed','native_abi_qualified','old_profile_qualification_inherited'):
            self.assertFalse(self.requests[flag])

    def test_backedge_missing_and_reordered_resource_edges_reject(self):
        original = self.functions['f25']
        for change in ('backedge','missing','duplicate','swap'):
            f = copy.deepcopy(original)
            edge = f['blocks'][0]['term']['then']
            if change == 'backedge':
                edge['target'] = 'b0'
            elif change == 'missing':
                edge['args'].pop(1)
            elif change == 'duplicate':
                edge['args'][1] = edge['args'][0]
            else:
                edge['args'][:2] = reversed(edge['args'][:2])
            with self.subTest(change=change), self.assertRaises(contract.CurrentBudgetedCfgRejected):
                contract._finite_cfg_function(f, self.signatures)

    def test_complete_source_projection_and_requests_are_bound(self):
        with self.assertRaises(contract.CurrentBudgetedCfgRejected):
            contract.project_current_compiler_cfg_slice(self.actual + b' ')
        plan = json.loads(self.projection.projection_bytes)
        plan['modules'][0]['projected_core']['functions'][0]['effects'] = ['read','trap']
        with self.assertRaises(contract.CurrentBudgetedCfgRejected):
            contract.prepare_current_cfg_object_requests(self.actual, contract._wire(plan))
        requests = copy.deepcopy(self.requests)
        requests['call_contract']['internal_call_budget_source'] = 'refill at every call'
        with self.assertRaises(contract.CurrentBudgetedCfgRejected):
            contract.check_current_cfg_object_requests(self.actual, self.projection.projection_bytes, contract._wire(requests))

    def test_changed_types_effects_loan_origins_and_block_domain_reject(self):
        for change in ('type','effects','return-loans','unknown-value','sixth-block'):
            f = copy.deepcopy(self.functions['f25'])
            if change == 'type':
                f['blocks'][1]['params'][1]['type'] = 'u64'
            elif change == 'effects':
                f['effects'] = ['read','trap']
            elif change == 'return-loans':
                f['return_loans'] = []
            elif change == 'unknown-value':
                f['blocks'][0]['ops'][1]['args'][0] = 'absent'
            else:
                extra = copy.deepcopy(f['blocks'][-1]); extra['id'] = 'extra'; f['blocks'].append(extra)
            with self.subTest(change=change), self.assertRaises(contract.CurrentBudgetedCfgRejected):
                contract._finite_cfg_function(f, self.signatures)
        with self.assertRaises(retained_contract.CurrentBudgetedWordRejected):
            retained_contract._finite_function(self.functions['f25'])

    def test_original_prologue_and_internal_budget_are_preserved(self):
        support = object_author.support_definitions()
        for name in ('function_start','frame','copy_argument'):
            self.assertEqual(support[name], author.definition(current.SOURCE, name))
        for name in ('load_var','store_var','check_calls','read_block_name','discover_blocks','instruction_ahead'):
            self.assertEqual(support[name], author.definition(EXTENDED_SUPPORT, name))
        template = object_author.owner_template()
        symbolic = re.sub(r'@([^@]+)@', lambda m: 'TOK_' + m[1].encode().hex(), template)
        nodes = ast.parse(symbolic).body
        budget_uses = [n.name for n in nodes for x in ast.walk(n) if isinstance(x, ast.Name) and x.id == 'CALL_BUDGET']
        self.assertEqual(budget_uses, ['export_wrapper'])
        call = author.definition(template, 'module_instruction')
        self.assertLess(call.index('copy_argument(o, w, av, i, at)'), call.index('mem(o, w, 139, 2, 5, 18446744073709551600)'))
        self.assertIn('mem(o, w, 139, 2, 5, 18446744073709551600)\n                emit(o, w, 232)', call)
        self.assertEqual(object_author.FIX_ALL, retained_cfg.CFG_FIXUPS)
        parent = contract.enter_budget(contract.CALL_BUDGET, contract.frame_bytes(47))
        self.assertLess(contract.enter_budget(parent, contract.frame_bytes(30)), parent)

    def test_parallel_copy_precedes_all_destination_slot_writes(self):
        template = object_author.owner_template()
        edge = author.definition(template, 'cfg_edge')
        stage = edge.index('copy_argument(o, w, v, i, variable(w, v))')
        first_write = edge.index('store_var(o, w, v, 0)')
        self.assertLess(stage, first_write)
        self.assertIn('mem(o, w, 139, 0, 5, 0 - frame(w) + i * 16 + 8)\n                store_var(o, w, v, 1)', edge)
        self.assertIn('cfg_resource_origin(w, v) != i', edge)
        self.assertIn('b < get(w, 96)', edge)
        self.assertIn('get(w, bb + 16) != get(w, 72)', edge)
        self.assertIn('relocation(o, w, 2, bid)', edge)
        args = author.definition(template, 'module_arguments')
        self.assertIn('if t == 7 and v == get(w, ARGS + j * 8)', args)

    def test_checked_shift_and_individual_byte_store_guards_preserved(self):
        template = object_author.owner_template()
        old = author.definition(retained_write.SOURCE, 'module_value_operation')
        new = author.definition(template, 'module_value_operation')
        begin = '    if op == @int.shl.checked@ or op == @int.shr.checked@:'
        end = '    if at != t or bt != t'
        self.assertEqual(old[old.index(begin):old.index(end)], new[new.index(begin):new.index(end)])
        store = author.definition(template, 'borrowed_store_instruction')
        markers = ['require_effects(w, 12)', 'load_var(o, w, 2, a, 1)',
                   'emit_bytes(o, w, 3112727934482760, 7)', 'load_var(o, w, 0, a, 0)',
                   'emit_bytes(o, w, 13107528, 3)', 'emit_bytes(o, w, 4232, 2)']
        self.assertEqual([store.index(x) for x in markers], sorted(store.index(x) for x in markers))
        self.assertIn('cfg_resource_origin(w, a) >= 2', store)
        shifts = [o for b in self.functions['f38']['blocks'] for o in b['ops'] if o['op'] == 'int.shr.checked']
        stores = [o for b in self.functions['f38']['blocks'] for o in b['ops'] if o['op'] == 'buffer.store']
        self.assertEqual((len(shifts), len(stores)), (3, 4))

    def test_packet_and_linker_keep_closed_profile_boundaries(self):
        previous = definitions(retained_frontend.source_program())
        actual = definitions(frontend_author.source_program())
        self.assertEqual(set(previous), set(actual))
        self.assertEqual({n for n in previous if previous[n] != actual[n]}, {'pack_module','mp_prefix','mp_metadata'})
        previous = definitions(retained_linker.source_program())
        actual = definitions(linker_author.source_program())
        self.assertEqual(set(previous), set(actual))
        self.assertEqual({n for n in previous if previous[n] != actual[n]},
                         {'link','objects','headers','borrowed_entry_name','borrowed_descriptor'})
        self.assertEqual(previous['read_symbol'], actual['read_symbol'])
        self.assertNotEqual(contract.ELF_FLAGS, retained_contract.ELF_FLAGS)
        self.assertNotEqual(contract.NAMESPACE_PREFIX, retained_contract.NAMESPACE_PREFIX)
        source = linker_author.source_program()
        self.assertIn('if argc < 2 or argc > 16:', source)
        self.assertIn('if i < 2:\n                code = 7', source)
        self.assertIn('get(w, 104) != 18', source)

    def test_native_interface_is_source_only_two_resource_descriptor(self):
        source = (ROOT / 'hepta/hia_current_budgeted_cfg_native.py').read_text()
        ast.parse(source)
        self.assertIn('codes = (7, 7) + (1,) * (argument_count - 2)', source)
        self.assertEqual(source.count('not 2 <= argument_count <= 16'), 3)
        self.assertIn("'parameters': ['mutbuf', 'mutbuf'] + ['u64'] * (argc - 2)", source)
        self.assertIn("'symbolic_origins_establish_physical_disjointness': False", source)
        self.assertNotIn('def execute', source)

if __name__ == '__main__':
    unittest.main()
