"""Bounded source refinement and generated identity for the private SHA window.

This independent u64 expression interpreter accepts only the fixed constructs
used by compress. All 148 initial state words are symbolic. It checks every
address and shift count, executes only concrete bounded loops, and compares
exact expression DAGs and the complete ordered schedule-write trace. It does
not claim to validate the native compiler or the full cold chain.
"""
import ast
from hashlib import sha256
import operator
from pathlib import Path
import unittest

from hepta.hia_agent_assembly import render_assembly
from tools.generate_hia_cold_sha_alias import (
    document, proof_nonalias_source, rolling_nonalias_source, scheduled_nonalias_source,
)
from tools.hia_cold_sha_rolling_schedule import source_program

ROOT = Path(__file__).resolve().parents[1]
MASK = (1 << 64) - 1

class Term:

    def __init__(self, index):
        self.index = index

    def __eq__(self, other):
        return isinstance(other, Term) and self.index == other.index

    def __hash__(self):
        return self.index

class DAG:

    def __init__(self):
        self.keys = {}
        self.nodes = []

    def term(self, key):
        if key not in self.keys:
            self.keys[key] = len(self.nodes)
            self.nodes.append(key)
        return Term(self.keys[key])

    def code(self, value):
        return ('node', value.index) if isinstance(value, Term) else ('u64', value)

    def op(self, kind, left, right=None):
        if kind == 'Sub':
            # Only concrete bounded address subtraction is admitted here.
            assert type(left) is int and type(right) is int
            assert 0 <= right <= left <= MASK
            return left - right
        if right is None:
            if isinstance(left, int):
                return int.from_bytes(left.to_bytes(8, 'little'), 'big')
            return self.term((kind, self.code(left)))
        if isinstance(left, int) and isinstance(right, int):
            if kind in ('LShift', 'RShift'):
                assert 0 <= right < 64
            f = {'Add': operator.add, 'Mult': operator.mul, 'LShift': operator.lshift, 'RShift': operator.rshift, 'BitAnd': operator.and_, 'BitOr': operator.or_, 'BitXor': operator.xor}[kind]
            return f(left, right) & MASK
        if kind in ('LShift', 'RShift'):
            assert isinstance(right, int) and 0 <= right < 64
        return self.term((kind, self.code(left), self.code(right)))

class Return(Exception):

    def __init__(self, value):
        self.value = value

class Machine:

    def __init__(self, module, dag):
        self.functions = {n.name: n for n in module.body}
        self.dag = dag
        self.state = [dag.term(('initial-u64', i)) for i in range(148)]
        self.writes = []
        self.loads = []
        self.loops = []
        self.calls = []

    def address(self, address):
        assert isinstance(address, int) and address % 8 == 0 and (0 <= address <= 1184 - 8), address
        return address // 8

    def expr(self, n, env):
        if isinstance(n, ast.Constant):
            assert type(n.value) is int and 0 <= n.value <= MASK
            return n.value
        if isinstance(n, ast.Name):
            return env[n.id]
        if isinstance(n, ast.BinOp):
            return self.dag.op(type(n.op).__name__, self.expr(n.left, env), self.expr(n.right, env))
        if isinstance(n, ast.Compare):
            assert len(n.ops) == len(n.comparators) == 1 and isinstance(n.ops[0], ast.Lt)
            a = self.expr(n.left, env)
            b = self.expr(n.comparators[0], env)
            assert isinstance(a, int) and isinstance(b, int)
            return a < b
        if isinstance(n, ast.Call):
            assert isinstance(n.func, ast.Name)
            name = n.func.id
            args = [self.expr(x, env) for x in n.args]
            assert not n.keywords
            if name in ('word_load', 'word_load_be', 'word_store'):
                assert args[0] == 'state'
                index = self.address(args[1])
                if name == 'word_store':
                    assert len(args) == 3
                    self.state[index] = args[2]
                    self.writes.append((args[1], self.dag.code(args[2])))
                    return 0
                assert len(args) == 2
                self.loads.append((args[1], name))
                value = self.state[index]
                return self.dag.op('bswap64', value) if name == 'word_load_be' else value
            return self.call(name, args)
        raise AssertionError(type(n).__name__)

    def statement(self, n, env):
        if isinstance(n, ast.Assign):
            assert len(n.targets) == 1 and isinstance(n.targets[0], ast.Name)
            env[n.targets[0].id] = self.expr(n.value, env)
            return
        if isinstance(n, ast.Expr):
            self.expr(n.value, env)
            return
        if isinstance(n, ast.Return):
            raise Return(self.expr(n.value, env))
        if isinstance(n, ast.While):
            assert not n.orelse
            visits = []
            while self.expr(n.test, env):
                assert len(visits) < 128
                visits.append(env.get('i'))
                for child in n.body:
                    self.statement(child, env)
            self.loops.append(dict(condition=ast.unparse(n.test), counter_values=visits))
            return
        raise AssertionError(type(n).__name__)

    def call(self, name, args):
        fn = self.functions[name]
        assert len(args) == len(fn.args.args)
        self.calls.append(name)
        env = {p.arg: v for p, v in zip(fn.args.args, args, strict=True)}
        try:
            for n in fn.body:
                self.statement(n, env)
        except Return as returned:
            return returned.value
        raise AssertionError('missing return')

def observe(module, dag):
    m = Machine(module, dag)
    result = m.call('compress', ['state'])
    assert result == 0
    schedule = [x for x in m.writes if 512 <= x[0] < 1024]
    assert [x[0] for x in schedule] == list(range(512, 1024, 8)), [x[0] for x in schedule]
    return (m, dict(final_state=[dag.code(v) for v in m.state], schedule_writes=schedule, result=result))

class ColdShaRollingScheduleTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.old_source = scheduled_nonalias_source()
        cls.new_source = rolling_nonalias_source()
        cls.old = ast.parse(cls.old_source)
        cls.new = ast.parse(cls.new_source)

    def test_generated_source_is_the_qualified_component(self):
        self.assertEqual(sha256(self.old_source.encode()).hexdigest(),
                         '0423b6505fe15715732e09522a287aa14d3b89295d27db9325fabbb4fb66be5e')
        self.assertEqual(sha256(self.new_source.encode()).hexdigest(),
                         '57bafe88525892a875e2fd088062cf746dd8dd9b0fbc5ed95e758263ba69f1dd')
        raw = render_assembly(document(self.new_source, 'cold_sha256_nonalias_rolling',
                                       literal_operands=True)).encode()
        self.assertEqual(sha256(raw).hexdigest(),
                         '4f357a9d36c14aad381b9b35440fae48f7f656251954d576ad4487660f0fa6a0')
        self.assertEqual(raw, (ROOT/'examples/hia_bootstrap/cold_sha256_nonalias_rolling.hepta').read_bytes())

    def test_complete_full_u64_state_and_schedule_trace_are_equal(self):
        dag = DAG()
        old, expected = observe(self.old, dag)
        new, actual = observe(self.new, dag)
        self.assertEqual(actual, expected)
        self.assertEqual(len(actual['final_state']), 148)
        self.assertEqual(len(actual['schedule_writes']), 64)
        for index in list(range(64)) + list(range(136, 148)):
            self.assertEqual(actual['final_state'][index],
                             dag.code(dag.term(('initial-u64', index))))
        self.assertEqual((len(old.loads), len(old.writes)), (176, 96))
        self.assertEqual((len(new.loads), len(new.writes)), (170, 72))
        self.assertEqual(new.calls, ['compress'])
        self.assertEqual(new.loops[-1]['counter_values'], list(range(16, 64, 4)))

    def test_stream_and_other_functions_keep_their_original_ast(self):
        old = {node.name: node for node in self.old.body}
        new = {node.name: node for node in self.new.body}
        self.assertEqual(set(old) - set(new),
                         {'cold_rounds_16', 'cold_rounds_32', 'cold_rounds_48'})
        self.assertFalse(set(new) - set(old))
        for name in new:
            if name != 'compress':
                self.assertEqual(ast.dump(new[name]), ast.dump(old[name]), name)

    def test_wrong_recurrence_constant_rotation_full_width_and_write_are_rejected(self):
        controls = {
            'recurrence': ('cold_prior + sx + word_load(w, schedule_at - 56) + sy',
                           'cold_prior + sx + word_load(w, schedule_at - 64) + sy'),
            'round-constant': ('word_load(w, round_at + 0)',
                               'word_load(w, round_at + 8)'),
            'rotation': ('cold_carry_0 = x', 'cold_carry_0 = cold_carry_1'),
            'full-u64-chain': ('a = word_load(w, 1024)',
                               'a = word_load(w, 1024) & 4294967295'),
            'schedule-write': ('word_store(w, schedule_at + 0, cold_schedule_0)', '0'),
        }
        for name, (before, after) in controls.items():
            with self.subTest(name=name):
                self.assertIn(before, self.new_source)
                changed = ast.parse(self.new_source.replace(before, after, 1))
                dag = DAG()
                _, expected = observe(self.old, dag)
                try:
                    _, actual = observe(changed, dag)
                except AssertionError:
                    continue
                self.assertNotEqual(actual, expected)

    def test_proof_profile_keeps_the_original_source_and_assembly(self):
        source = proof_nonalias_source()
        self.assertEqual(sha256(source.encode()).hexdigest(),
                         '1d681d9790960ed11820af77fde9a1ddb945db74bab249a751eed9a442b41131')
        raw = render_assembly(document(source, 'cold_sha256_nonalias')).encode()
        self.assertEqual((len(raw), sha256(raw).hexdigest()),
                         (54403, '3c46f59b647de5998f71e995c0496b110bf9138a50f6ade926f445a1345d4ce0'))
        self.assertEqual(raw, (ROOT/'examples/hia_bootstrap/cold_sha256_nonalias.hepta').read_bytes())

    def test_both_profiles_fit_the_existing_source_compiler_argument_limit(self):
        for source, name, literals in ((proof_nonalias_source(), 'cold_sha256_nonalias', False),
                                       (self.new_source, 'cold_sha256_nonalias_rolling', True)):
            doc = document(source, name, literal_operands=literals)
            for function in doc['functions']:
                self.assertLessEqual(len(function['params']), 16)
                for block in function['blocks']:
                    self.assertLessEqual(len(block['params']), 16)
                    term = block['term']
                    edges = [term] if term['op'] == 'jump' else [term['then'], term['else']] if term['op'] == 'branch' else []
                    for edge in edges:
                        self.assertLessEqual(len(edge['args']), 16)
                    for operation in block['ops']:
                        if operation['op'] == 'call':
                            self.assertLessEqual(len(operation['args']), 16)

    def test_address_subtraction_rejects_symbolic_or_underflowing_operands(self):
        dag = DAG()
        self.assertEqual(dag.op('Sub', 1184, 56), 1128)
        for left, right in ((0, 1), (1 << 64, 1), (5, -1), (dag.term(('input', 0)), 1), (4, dag.term(('input', 1)))):
            with self.subTest(left=left, right=right), self.assertRaises(AssertionError):
                dag.op('Sub', left, right)

    def test_changed_source_parent_is_refused(self):
        with self.assertRaisesRegex(ValueError, 'fixed scheduled SHA parent'):
            source_program(self.old_source + '\n')


if __name__ == '__main__':
    unittest.main()
