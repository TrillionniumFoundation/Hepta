"""Complete source/data controls; these never load or execute a native image."""
from __future__ import annotations
import copy
import json
from pathlib import Path
import struct
import unittest
from hepta import hia_generic_budgeted_core_contract as contract
from hepta import hia_admitted_core_projection as projection
from tools import generate_hia_generic_budgeted_capacity_witness as author

ROOT = Path(__file__).resolve().parents[1]
MASK = (1 << 64) - 1


def affine_output(document):
    """Independent affine interpretation of every actual witness instruction."""
    functions = {f['name']: f for f in document['functions']}
    affine, calls = {}, []
    for name, fn in functions.items():
        if name == 'f0':
            continue
        assert len(fn['blocks']) == 1 and len(fn['params']) == 1
        values = {fn['params'][0]['name']: (1, 0)}
        for op in fn['blocks'][0]['ops']:
            if op['op'] == 'const':
                result = (0, op['attrs']['value'])
            else:
                assert op['op'] == 'int.add.wrap' and op['attrs'] == {}
                a, b = [values[n] for n in op['args']]
                result = ((a[0] + b[0]) & MASK, (a[1] + b[1]) & MASK)
            values[op['out'][0]['name']] = result
        term = fn['blocks'][0]['term']
        assert term['op'] == 'ret' and len(term['values']) == 1
        affine[name] = values[term['values'][0]]
    root = functions['f0']
    assert len(root['blocks']) == 1
    values = {}
    writes = []
    for op in root['blocks'][0]['ops']:
        kind = op['op']
        if kind == 'const':
            result = (0, op['attrs']['value'])
        elif kind == 'int.cast':
            result = values[op['args'][0]]
            assert result[0] == 0 and 0 <= result[1] < (1 << 32)
        elif kind == 'buffer.load.u64.le':
            assert op['args'][0] == root['params'][0]['name']
            assert values[op['args'][1]] == (0, 0)
            result = (1, 0)
        elif kind == 'call':
            target = op['attrs']['function']
            assert len(op['args']) == 1
            coefficient, delta = affine[target]
            a, b = values[op['args'][0]]
            result = ((coefficient * a) & MASK, (coefficient * b + delta) & MASK)
            calls.append(target)
        elif kind == 'buffer.store.u64.le':
            assert op['args'][0] == root['params'][1]['name']
            assert values[op['args'][1]] == (0, 0) and op['out'] == []
            writes.append(values[op['args'][2]])
            continue
        else:
            raise AssertionError('unexamined witness operation: ' + kind)
        values[op['out'][0]['name']] = result
    assert root['blocks'][0]['term'] == {'op': 'ret', 'values': ['v71']}
    assert values['v71'] == (0, 8) and len(writes) == 1
    return affine, calls, writes[0]


class GenericBudgetedCompleteCoreControls(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        stem = ROOT / 'examples/hia_capacity/generic_budgeted_8262'
        cls.hia = stem.with_suffix('.hepta').read_bytes()
        cls.core_raw = stem.with_suffix('.core.json').read_bytes()
        cls.partition_raw = stem.with_suffix('.partition.json').read_bytes()
        cls.core = json.loads(cls.core_raw)
        cls.partition = json.loads(cls.partition_raw)
        cls.projected = contract.project_generic_budgeted_core(
            cls.hia, cls.partition_raw, 'f0', input_kind='hia-source')
        cls.plan = json.loads(cls.projected.projection_bytes)
        cls.requests_raw = contract.prepare_generic_budgeted_core_requests(
            cls.hia, cls.partition_raw, 'f0', cls.projected.projection_bytes, input_kind='hia-source')
        cls.requests = json.loads(cls.requests_raw)

    def project(self, core=None, partition=None, entry='f0'):
        return contract.project_generic_budgeted_core(
            projection._wire(self.core if core is None else core),
            projection._wire(self.partition if partition is None else partition),
            entry, input_kind='linked-core')

    def prepare(self, core=None, partition=None, entry='f0'):
        raw = projection._wire(self.core if core is None else core)
        part = projection._wire(self.partition if partition is None else partition)
        projected = contract.project_generic_budgeted_core(raw, part, entry, input_kind='linked-core')
        return contract.prepare_generic_budgeted_core_requests(
            raw, part, entry, projected.projection_bytes, input_kind='linked-core')

    def test_complete_hia_and_linked_core_produce_identical_module_inputs(self):
        projected = self.project()
        request = json.loads(self.prepare())
        self.assertEqual(projected.canonical_core, self.core_raw)
        self.assertEqual(self.projected.canonical_core, self.core_raw)
        self.assertEqual(request['module_requests'], self.requests['module_requests'])
        self.assertEqual(request['actual_signatures'], self.requests['actual_signatures'])
        self.assertEqual(request['core_relations'], self.requests['core_relations'])
        self.assertNotEqual(request['input'], self.requests['input'])

    def test_total_exceeds_8192_but_each_module_keeps_its_original_capacity(self):
        self.assertEqual(len(self.core['functions']), 65)
        self.assertEqual(sum(len(b['ops']) for f in self.core['functions'] for b in f['blocks']), 8262)
        self.assertEqual([m['operations'] for m in self.plan['modules']], [4166, 4096])
        self.assertEqual([m['blocks'] for m in self.plan['modules']], [33, 32])
        self.assertEqual([m['function_records_including_imports'] for m in self.plan['modules']], [65, 32])
        self.assertEqual([len(m['imports']) for m in self.plan['modules']], [32, 0])
        self.assertEqual([m['module_index'] for m in self.requests['module_requests']], [0, 1])
        self.assertEqual(self.requests['limits']['module_ordinary_operations'], 8192)
        self.assertEqual(self.requests['limits']['module_blocks'], 1536)
        self.assertEqual(self.requests['limits']['module_functions_and_imports'], 128)

    def test_all_64_helpers_really_feed_complete_numeric_output(self):
        affine, calls, (a, b) = affine_output(self.core)
        self.assertEqual(calls, ['f' + str(i) for i in range(1, 65)])
        self.assertEqual(affine, {'f'+str(i):(1,127*i) for i in range(1,65)})
        self.assertEqual((a,b), (1,264160))
        for seed in (0,1,0x0123456789abcdef,1<<63,MASK-264160,MASK-264159,MASK):
            actual = struct.pack('<Q', (a*seed+b)&MASK)
            expected = ((seed + 127*sum(range(1,65))) & MASK).to_bytes(8,'little')
            self.assertEqual(actual, expected)
            self.assertEqual(author.expected_output(seed), expected)

    def test_actual_calls_imports_and_public_root_are_source_bound(self):
        bindings = self.plan['call_bindings']
        self.assertEqual(len(bindings), 64)
        self.assertEqual([r['target_index'] for r in bindings], list(range(1,65)))
        self.assertEqual(sum(r['target_module'] != 0 for r in bindings),32)
        self.assertEqual(self.requests['module_requests'][0]['public_roots'],['f0'])
        self.assertEqual(self.requests['module_requests'][1]['public_roots'],[])
        self.assertIn({'local':'f0','symbol':'f0'}, self.requests['module_requests'][0]['json_input']['exports'])
        self.assertEqual(self.requests['module_requests'][0]['json_input']['core']['exports'],['f0'])
        for module in self.requests['module_requests']:
            self.assertEqual(module['json_input_pin'],projection._pin(projection._wire(module['json_input'])))
            for item in module['actual_import_interfaces']:
                self.assertEqual(item['signature'],self.requests['actual_signatures'][item['target']])
        self.assertTrue(self.requests['all_source_functions_projected_once'])
        self.assertEqual(self.plan['omitted_function_indices'],[])

    def test_single_module_still_rejects_8262_operations(self):
        partition=copy.deepcopy(self.partition)
        partition['modules']=[{'name':'one','functions':['f'+str(i) for i in range(65)]}]
        with self.assertRaisesRegex(projection.CoreProjectionRejected,'unchanged block/instruction capacity'):
            self.project(partition=partition)

    def test_missing_or_duplicate_original_body_is_rejected(self):
        missing=copy.deepcopy(self.partition);missing['modules'][1]['functions'].pop()
        with self.assertRaisesRegex(projection.CoreProjectionRejected,'exact selected dependency domain'):
            self.project(partition=missing)
        duplicate=copy.deepcopy(self.partition);duplicate['modules'][1]['functions'].append('f1')
        with self.assertRaisesRegex(projection.CoreProjectionRejected,'assigned more than once'):
            self.project(partition=duplicate)

    def test_dependency_slice_is_not_accepted_as_complete_program(self):
        partition=copy.deepcopy(self.partition)
        partition.update({'scope':'dependency-closure','root':'f0'})
        with self.assertRaisesRegex(contract.GenericBudgetedCoreRejected,'whole-program coverage'):
            self.project(partition=partition)

    def test_forged_projection_or_request_is_rejected(self):
        plan=copy.deepcopy(self.plan);plan['modules'][0]['operations']-=1
        with self.assertRaisesRegex(contract.GenericBudgetedCoreRejected,'projection differs'):
            contract.check_generic_budgeted_projection(self.hia,self.partition_raw,'f0',
                projection._wire(plan),input_kind='hia-source')
        request=copy.deepcopy(self.requests)
        request['module_requests'][0]['actual_import_interfaces'][0]['signature']['param_names']=['changed']
        with self.assertRaisesRegex(contract.GenericBudgetedCoreRejected,'requests differ'):
            contract.check_generic_budgeted_core_requests(self.hia,self.partition_raw,'f0',
                self.projected.projection_bytes,projection._wire(request),input_kind='hia-source')

    def test_complete_type_and_resource_rules_run_before_projection(self):
        wrong_type=copy.deepcopy(self.core)
        wrong_type['functions'][0]['blocks'][0]['ops'][3]['args']=['v4']
        with self.assertRaisesRegex(ValueError,'call argument type mismatch'):
            self.project(core=wrong_type)
        readonly=copy.deepcopy(self.core)
        write=next(o for o in readonly['functions'][0]['blocks'][0]['ops'] if o['op']=='buffer.store.u64.le')
        write['args'][0]='v0'
        with self.assertRaises(ValueError):
            self.project(core=readonly)

    def test_wrong_root_interface_and_existing_public_exports_are_not_relabelled(self):
        with self.assertRaisesRegex(contract.GenericBudgetedCoreRejected,'readbuf/mutbuf/mutbuf to u32'):
            self.prepare(entry='f1')
        document=copy.deepcopy(self.core);document['exports']=['f1']
        with self.assertRaisesRegex(contract.GenericBudgetedCoreRejected,'declared scalar public exports'):
            self.project(core=document)

    def test_acyclic_functions_cannot_create_unsupported_module_cycle(self):
        document=copy.deepcopy(self.core)
        block=document['functions'][33]['blocks'][0]
        previous=block['term']['values'][0]
        block['ops'].append(author.op('v129','u64','call',[previous],{'function':'f1'}))
        block['term']['values']=['v129']
        with self.assertRaisesRegex(contract.GenericBudgetedCoreRejected,'mutually recursive domain'):
            self.prepare(core=document)

    def test_per_function_allocated_value_bound_is_not_raised(self):
        document=copy.deepcopy(self.core);block=document['functions'][1]['blocks'][0]
        previous=block['term']['values'][0]
        for i in range(129,2049):
            target='v'+str(i)
            block['ops'].append(author.op(target,'u64','int.add.wrap',[previous,'v1']))
            previous=target
        block['term']['values']=[previous]
        with self.assertRaisesRegex(contract.GenericBudgetedCoreRejected,'2048 allocated-value'):
            self.prepare(core=document)

    def test_old_profiles_and_no_execution_claims_remain_distinct(self):
        from hepta import hia_current_budgeted_core_contract as old
        from hepta import hia_private_header_core_contract as private
        with self.assertRaises(ValueError):old.project_current_compiler_core(self.hia)
        with self.assertRaises(ValueError):private.project_private_header_compiler_core(self.hia,self.hia)
        for key in ('object_emitted','linked','target_executed','native_abi_qualified','old_profile_qualification_inherited'):
            self.assertIs(self.requests[key],False)
        self.assertEqual(self.requests['call_contract']['root_initial_budget'],old.CALL_BUDGET)
        self.assertIs(self.requests['call_contract']['loop_iteration_fuel_provided'],False)


if __name__=='__main__':
    unittest.main()
