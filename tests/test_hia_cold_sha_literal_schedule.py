"""The cold SHA schedule preserves typed dataflow and ordered effects/traps."""
import copy
from hashlib import sha256
import json
from pathlib import Path
import unittest

from hepta.hia_agent_assembly import render_assembly
from tools.generate_hia_cold_sha_alias import (
    document, nonalias_source, scheduled_nonalias_source,
)


ROOT = Path(__file__).resolve().parents[1]


def effect_graph(program):
    """Erase SSA names and order of total scalar expressions only.

    Each typed scalar expression is represented by its complete operand DAG.
    Ordered memory operations, calls and checked operations, block parameters,
    CFG edges and terminators are retained. This does not equate different
    arithmetic expressions or relax the order of potentially trapping work.
    """
    pure = {
        'const', 'int.add.wrap', 'int.sub.wrap', 'int.mul.wrap', 'bit.and',
        'bit.or', 'bit.xor', 'bit.not', 'bool.and', 'bool.or', 'bool.not',
        'compare.eq', 'compare.ne', 'compare.lt', 'compare.le', 'compare.gt',
        'compare.ge', 'select', 'int.cast',
    }

    def digest(value):
        raw = json.dumps(value, sort_keys=True, separators=(',', ':')).encode()
        return sha256(raw).hexdigest()

    functions = []
    for function in program['functions']:
        values = {}
        for block_index, block in enumerate(function['blocks']):
            for index, parameter in enumerate(block['params']):
                values[parameter['name']] = digest(
                    ['block-parameter', block_index, index, parameter['type']])
        blocks = []
        for block_index, block in enumerate(function['blocks']):
            effects = []
            for operation in block['ops']:
                arguments = [values[arg] for arg in operation['args']]
                descriptor = [operation['op'], arguments,
                              [out['type'] for out in operation['out']],
                              operation['attrs']]
                is_pure = operation['op'] in pure
                if operation['op'] == 'int.cast':
                    is_pure = operation['attrs'] == {'mode': 'wrap'}
                if not is_pure:
                    effects.append(descriptor)
                for index, output in enumerate(operation['out']):
                    node = (['pure', descriptor, index] if is_pure else
                            ['effect', block_index, len(effects)-1, index, output['type']])
                    values[output['name']] = digest(node)
            term = copy.deepcopy(block['term'])
            for key in ('args', 'values'):
                if key in term:
                    term[key] = [values[arg] for arg in term[key]]
            if 'cond' in term:
                term['cond'] = values[term['cond']]
            for key in ('then', 'else'):
                if key in term:
                    term[key]['args'] = [values[arg] for arg in term[key]['args']]
            blocks.append({'id': block['id'],
                           'parameter_types': [p['type'] for p in block['params']],
                           'effects': effects, 'term': term})
        functions.append({'name': function['name'],
                          'parameter_types': [p['type'] for p in function['params']],
                          'returns': function['returns'], 'effects': function['effects'],
                          'entry': function['entry'], 'blocks': blocks})
    return {'schema': program['schema'], 'module': program['module'], 'functions': functions}


class ColdShaLiteralScheduleTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.original = document(nonalias_source(), 'cold_sha256_nonalias')
        cls.current = document(scheduled_nonalias_source(), 'cold_sha256_nonalias',
                               literal_operands=True)
        cls.original_graph = effect_graph(cls.original)

    def test_original_shared_source_and_builder_stay_byte_exact(self):
        self.assertEqual(sha256(nonalias_source().encode()).hexdigest(),
                         '1367e7318f1dcd13da99b77ff0ce0e70dd6da042a8f015303a13ed9bb7298665')
        self.assertEqual(sha256(render_assembly(self.original).encode()).hexdigest(),
                         '7df73ca22261d1eeca41fe88a9c6eb17820946e6ca2a2f30c4e1ea8dc6fb693e')
        self.assertEqual(sha256((ROOT/'examples/hia_bootstrap/cold_sha256_stream.hepta').read_bytes()).hexdigest(),
                         'd2edf6e888abc06ae9dae60ee36f84772d5f9b49b52a40d0dc510265acbf955f')
        self.assertEqual(sha256((ROOT/'examples/hia_bootstrap/cold_sha256_alias_packer.hepta').read_bytes()).hexdigest(),
                         '71e4d062e30c03d436ed1b7651652331b3dc5030929d02c69caeb485623274f7')

    def test_current_source_matches_qualified_component_and_original_semantics(self):
        actual = render_assembly(self.current).encode()
        self.assertEqual(actual, (ROOT/'examples/hia_bootstrap/cold_sha256_nonalias.hepta').read_bytes())
        self.assertEqual(sha256(actual).hexdigest(),
                         'd76a53cac63d831059c5f489e832f9f9d1430c6836f4aada032638fad231d97c')
        self.assertEqual(effect_graph(self.current), self.original_graph)

    def test_changed_arithmetic_read_and_shift_literal_are_rejected(self):
        for mutation in ('arithmetic', 'read', 'shift-literal'):
            program = copy.deepcopy(self.current)
            function = next(f for f in program['functions'] if f['name'] == 'f4')
            changed = False
            for block in function['blocks']:
                for index, operation in enumerate(block['ops']):
                    if mutation == 'arithmetic' and operation['op'] == 'int.add.wrap':
                        operation['op'] = 'int.sub.wrap'
                        changed = True
                    elif mutation == 'read' and operation['op'] == 'buffer.load.u64.le':
                        operation['op'] = 'buffer.load.u64.be'
                        changed = True
                    elif mutation == 'shift-literal' and operation['op'] == 'int.shr.checked':
                        literal = block['ops'][index-1]
                        self.assertEqual(literal['op'], 'const')
                        self.assertEqual(literal['out'][0]['name'], operation['args'][1])
                        literal['attrs']['value'] ^= 1
                        changed = True
                    if changed:
                        break
                if changed:
                    break
            self.assertTrue(changed, mutation)
            self.assertNotEqual(effect_graph(program), self.original_graph, mutation)


if __name__ == '__main__':
    unittest.main()
