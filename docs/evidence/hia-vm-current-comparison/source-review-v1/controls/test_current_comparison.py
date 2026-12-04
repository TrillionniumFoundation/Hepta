"""Current b03 VM controls against the complete independently pinned 639e VM.

This observer is outside the product tree. Historical membership tests keep
their own 639e->76 relation; these controls read the actual current source and
execute the actual current Machine. No native image is built or launched here.
"""
from __future__ import annotations

import ast
import copy
from hashlib import sha256
from pathlib import Path
import sys
from types import CodeType, FunctionType
import unittest

from hepta import hia_program_runtime as runtime
from hepta import hia_program_runtime_prepared as metadata
from hepta import hia_reference_runtime_sources as history
from hepta.hia_program import verify_program
from tests import test_hia_program_runtime_prepared as original
from tests import test_hia_program_runtime_arithmetic as arithmetic_original
from tests.test_hia_program import b, f, i, m, ret

CURRENT = 'b03a46457d90500075b917eb63f809a0dec0c926226b0cd7c6af7f62c0f10097'
PREVIOUS = '639eb998926598a5af1268098667c419591c3b5da983f008d30e6f9c01f226ca'
ORIGINAL_TEST = 'ce78a3faac842b6447c390fa2da9ebbceb635a1b60f54decc97d89eb9bb2110b'
ARITHMETIC_TEST = 'c7ce91bf59f06a13c60994ca0957719adf3efa8623113b70535fbe7e9319c113'
COMPARISONS = ('eq', 'ne', 'lt', 'le', 'gt', 'ge')
INTEGER_TYPES = ('i8', 'u8', 'i16', 'u16', 'i32', 'u32', 'i64', 'u64', 'isize', 'usize')


def predecessor(raw):
    if type(raw) is not bytes or sha256(raw).hexdigest() != CURRENT:
        raise ValueError('actual current comparison source differs')
    previous, inverse = history._PACKAGE_PREDECESSORS[CURRENT]
    if previous != PREVIOUS or len(inverse) != 1:
        raise ValueError('current comparison source relation differs')
    lines = raw.splitlines(keepends=True)
    for start, stop, replacement in reversed(inverse):
        lines[start:stop] = [replacement]
    result = b''.join(lines)
    if sha256(result).hexdigest() != PREVIOUS:
        raise ValueError('complete 639e comparison predecessor differs')
    return result


def find_code(compiled, name):
    pending, found = [compiled], []
    while pending:
        code = pending.pop()
        if code.co_qualname == name:
            found.append(code)
        pending.extend(value for value in code.co_consts if type(value) is CodeType)
    if len(found) != 1:
        raise ValueError('source method code is not unique')
    return found[0]


def previous_machine():
    raw = predecessor(Path(runtime.__file__).read_bytes())
    compiled = compile(raw, '<whole-639e-comparison-predecessor>', 'exec',
                       dont_inherit=True, optimize=sys.flags.optimize)
    operation = FunctionType(find_code(compiled, '_Machine.operation'), vars(runtime), 'operation')
    class PreviousMachine(runtime._Machine):
        pass
    PreviousMachine.operation = operation
    return PreviousMachine


def clone(function, namespace):
    result = FunctionType(function.__code__, namespace, function.__name__,
                          function.__defaults__, function.__closure__)
    result.__kwdefaults__ = function.__kwdefaults__
    return result


def document(opcode, typ='i32'):
    parameters = [('a', typ), ('b', typ)]
    return m(f('compare', parameters, ['bool'], [], [
        b('entry', parameters, [i(opcode, ['a', 'b'], [('value', 'bool')])], ret('value'))]))


class CurrentComparisonSourceTests(unittest.TestCase):
    def setUp(self):
        self.selector = original.os.environ.pop(original._SELECTOR, original._MISSING)
        self.assertEqual(sha256(Path(original.__file__).read_bytes()).hexdigest(), ORIGINAL_TEST)
        self.assertEqual(sha256(Path(arithmetic_original.__file__).read_bytes()).hexdigest(), ARITHMETIC_TEST)
        self.raw = Path(runtime.__file__).read_bytes()
        self.assertEqual(sha256(self.raw).hexdigest(), CURRENT)
        self.previous = previous_machine()

    def tearDown(self):
        if self.selector is original._MISSING:
            original.os.environ.pop(original._SELECTOR, None)
        else:
            original.os.environ[original._SELECTOR] = self.selector

    def test_actual_current_whole_source_single_expression_and_exact_code(self):
        previous = predecessor(self.raw)
        old, new = ast.parse(previous), ast.parse(self.raw)
        old_method = next(node for node in ast.walk(old)
                          if isinstance(node, ast.FunctionDef) and node.name == 'operation')
        new_method = next(node for node in ast.walk(new)
                          if isinstance(node, ast.FunctionDef) and node.name == 'operation')
        def comparison(method):
            matches = [node for node in ast.walk(method) if isinstance(node, ast.If)
                       and ast.unparse(node.test) == "op.startswith('compare.')"]
            self.assertEqual(len(matches), 1)
            return matches[0]
        before, after = comparison(old_method), comparison(new_method)
        self.assertEqual(len(before.body), 2)
        self.assertEqual(len(after.body), 2)
        selected = after.body[1].value.elts[0]
        self.assertIs(type(selected), ast.IfExp)
        self.assertEqual(ast.dump(selected.orelse, include_attributes=False),
                         ast.dump(before.body[1].value.elts[0], include_attributes=False))
        expected_guard = ast.parse('''(0).__class__.__class__(op) is "".__class__
            and (0).__class__.__class__(a) is (0).__class__
            and (0).__class__.__class__(b) is (0).__class__
            and op in {"compare.eq", "compare.ne", "compare.lt", "compare.le", "compare.gt", "compare.ge"}'''.replace('\n', ' '), mode='eval').body
        self.assertEqual(ast.dump(selected.test, include_attributes=False),
                         ast.dump(expected_guard, include_attributes=False))
        after.body[1].value.elts[0] = copy.deepcopy(selected.orelse)
        self.assertEqual(ast.dump(new, include_attributes=False), ast.dump(old, include_attributes=False))
        compiled = compile(self.raw, runtime._Machine.operation.__code__.co_filename, 'exec',
                           dont_inherit=True, optimize=sys.flags.optimize)
        expected_code = find_code(compiled, '_Machine.operation')
        self.assertTrue(arithmetic_original.arithmetic_module._same_code(
            runtime._Machine.operation.__code__, expected_code))
        self.assertEqual(history.word_runtime_source(self.raw), history.word_runtime_source(previous))

    def test_unknown_complete_source_and_false_guards_are_refused(self):
        for raw in (self.raw+b'\n', bytearray(self.raw), self.raw.decode(),
                    self.raw.replace(b'(0).__class__.__class__(a)', b'a.__class__', 1),
                    self.raw.replace(b'else a > b if op == "compare.gt"', b'else a < b if op == "compare.gt"', 1)):
            with self.subTest(kind=type(raw).__name__):
                with self.assertRaises(ValueError): predecessor(raw)
                with self.assertRaises(ValueError): history.word_runtime_source(raw)

    def original_method(self, name):
        counts = {'previous': 0, 'actual_current': 0}
        def factory(program, *limits):
            current = type(program) is metadata._PreparedRuntimeProgram
            counts['actual_current' if current else 'previous'] += 1
            machine = (runtime._Machine if current else self.previous)(program, *limits)
            if current:
                self.assertIs(type(machine), runtime._Machine)
                self.assertIs(machine.operation.__func__, runtime._Machine.operation)
            return machine
        method = vars(original.PreparedRuntimeSourceTests)[name]
        namespace = dict(method.__globals__)
        namespace['_Machine'] = factory
        namespace['_observe'] = clone(original._observe, namespace)
        namespace['_observe_borrowed'] = clone(original._observe_borrowed, namespace)
        clone(method, namespace)(self)
        self.assertGreater(counts['actual_current'], 0)
        if name != 'test_readonly_snapshot_and_fresh_entry_state':
            self.assertGreater(counts['previous'], 0)
        return counts

    def test_original_49_complete_reports_and_stopped_storage_use_current_machine(self):
        counts = self.original_method('test_default_execution_reports_and_stopped_storage_match')
        self.assertEqual(counts, {'previous': 49, 'actual_current': 49})

    def test_original_fresh_entry_and_readonly_metadata_use_current_machine(self):
        self.original_method('test_readonly_snapshot_and_fresh_entry_state')

    def test_original_dynamic_decoders_bytes_and_custom_providers_use_current_machine(self):
        self.original_method('test_changed_bytes_bindings_selectors_and_custom_providers_use_original')

    def test_original_180_arithmetic_reports_match_complete_639e(self):
        count = 0
        for typ in INTEGER_TYPES:
            lo, hi = original.program_module.integer_range(typ)
            for opcode in ('int.add.checked', 'int.add.wrap', 'int.sub.checked',
                           'int.sub.wrap', 'int.mul.checked', 'int.mul.wrap'):
                for args in ((lo, 1), (hi, 1), (hi, 2)):
                    checked = verify_program(original.arithmetic(opcode, typ))
                    self.assertEqual(arithmetic_original._observe(runtime._Machine, checked, 'calculate', args),
                                     arithmetic_original._observe(self.previous, checked, 'calculate', args))
                    count += 1
        self.assertEqual(count, 180)

    def test_all_180_integer_comparisons_full_reports_and_original_step_limits(self):
        count = 0
        for typ in INTEGER_TYPES:
            lo, hi = original.program_module.integer_range(typ)
            for suffix in COMPARISONS:
                checked = verify_program(document('compare.'+suffix, typ))
                for args in ((lo, hi), (hi, lo), (hi, hi)):
                    self.assertEqual(arithmetic_original._observe(runtime._Machine, checked, 'compare', args),
                                     arithmetic_original._observe(self.previous, checked, 'compare', args))
                    count += 1
                for steps in (1, 2, 3):
                    limits = (steps, *original._LIMITS[1:])
                    self.assertEqual(arithmetic_original._observe(runtime._Machine, checked, 'compare', (lo, hi), limits),
                                     arithmetic_original._observe(self.previous, checked, 'compare', (lo, hi), limits))
        self.assertEqual(count, 180)

    def private_observe(self, factory, instruction_factory, values, fault=None, provider=None):
        checked = verify_program(document('compare.eq'))
        machine = factory(checked, *original._LIMITS)
        # This explicit Python lane has no selected/native provider; separate
        # controls below prove that either original provider still wins.
        machine.scalar_reference = None
        machine.package_scalar_reference = lambda: None
        if provider is not None:
            provider(machine)
        events = []
        instruction = instruction_factory(events)
        env = {'a': values[0], 'b': values[1]}
        try:
            value = machine.operation(instruction, env, 0)
        except BaseException as error:
            outcome = ('error', type(error), error.args, error is fault)
        else:
            outcome = ('returned', value)
        return events, outcome, env, original._machine_state(machine)

    @staticmethod
    def instruction(opcode):
        return {'op': opcode, 'attrs': {}, 'args': ['a','b'], 'out': [{'name': 'value', 'type': 'bool'}]}

    def test_integer_subclass_all_six_effects_and_nonselected_exception_identity(self):
        effects=[]
        fault=LookupError('unselected comparison must still happen')
        class Number(int):
            def __eq__(self, other): effects.append('eq');return True
            def __ne__(self, other): effects.append('ne');return False
            def __lt__(self, other):
                effects.append('lt')
                if fail:raise fault
                return False
            def __le__(self, other): effects.append('le');return True
            def __gt__(self, other): effects.append('gt');return False
            def __ge__(self, other): effects.append('ge');return True
        for suffix in COMPARISONS:
            for fail in (False,True):
                records=[]
                for factory in (self.previous,runtime._Machine):
                    effects.clear()
                    observed=self.private_observe(factory,lambda events:self.instruction('compare.'+suffix),(Number(2),3),fault)
                    records.append((list(effects),observed))
                self.assertEqual(records[0],records[1])
                self.assertEqual(records[0][0],['eq','ne','lt'] if fail else list(COMPARISONS))
                if fail:self.assertTrue(records[0][1][1][-1])

    def test_guard_does_not_read_user_class_property_or_change_none_bool_float_fallback(self):
        effects=[]
        class Value:
            @property
            def __class__(self):
                effects.append('__class__')
                raise AssertionError('type guard observed user __class__')
            def __eq__(self,other):effects.append('eq');return True
            def __ne__(self,other):effects.append('ne');return False
            def __lt__(self,other):effects.append('lt');return False
            def __le__(self,other):effects.append('le');return True
            def __gt__(self,other):effects.append('gt');return False
            def __ge__(self,other):effects.append('ge');return True
        for values in ((Value(),3),(None,None),(True,False),(1.5,2.5)):
            records=[]
            for factory in (self.previous,runtime._Machine):
                effects.clear()
                observed=self.private_observe(factory,lambda events:self.instruction('compare.eq'),values)
                records.append((list(effects),observed))
            self.assertEqual(records[0],records[1])
            self.assertNotIn('__class__',records[1][0])

    def test_unknown_comparison_and_private_opcode_hash_fault_order(self):
        for name in ('compare.eq','compare.unknown'):
            for fail_hash in (False,True):
                fault=MemoryError('private opcode hashing')
                def instruction(events):
                    class Opcode(str):
                        def __hash__(self):
                            events.append(('hash',str(self)))
                            if fail_hash:raise fault
                            return str.__hash__(self)
                        def __eq__(self,other):events.append(('equal',other));return str.__eq__(self,other)
                        def startswith(self,*args):events.append(('startswith',args));return str.startswith(self,*args)
                    return self.instruction(Opcode(name))
                old=self.private_observe(self.previous,instruction,(2,3),fault)
                new=self.private_observe(runtime._Machine,instruction,(2,3),fault)
                self.assertEqual(old,new)
                if fail_hash:self.assertTrue(new[1][-1])
                elif name=='compare.unknown':self.assertEqual(new[1][1:3],(KeyError,('compare.unknown',)))
        # Exact-string unknown opcode takes the original full dictionary too.
        self.assertEqual(self.private_observe(self.previous,lambda events:self.instruction('compare.unknown'),(2,3)),
                         self.private_observe(runtime._Machine,lambda events:self.instruction('compare.unknown'),(2,3)))

    def test_mutable_type_int_str_globals_after_instruction_read_are_not_used_by_guard(self):
        for binding in ('type','int','str'):
            def observe(factory):
                saved=vars(runtime).get(binding,original._MISSING)
                fault=LookupError('shadowed builtin called')
                def instruction(events):
                    values=self.instruction('compare.eq')
                    def shadow(*args):events.append(('shadow',binding));raise fault
                    class Instruction:
                        def __getitem__(self,key):
                            events.append(('item',key))
                            if key=='op':setattr(runtime,binding,shadow)
                            return values[key]
                    return Instruction()
                try:return self.private_observe(factory,instruction,(2,3),fault)
                finally:
                    if saved is original._MISSING:delattr(runtime,binding)
                    else:setattr(runtime,binding,saved)
            self.assertEqual(observe(self.previous),observe(runtime._Machine))

    def test_original_native_and_package_scalar_prefix_still_wins(self):
        for lane in ('native','package'):
            records=[]
            for factory in (self.previous,runtime._Machine):
                calls=[]
                class Scalar:
                    def operation(self,opcode,typ,args):calls.append(('native',opcode,typ,args));return False
                    def package_integer_operation(self,opcode,typ,args):calls.append(('package',opcode,typ,args));return False
                def provider(machine):
                    if lane=='native':machine.scalar_reference=Scalar()
                    else:machine.package_scalar_reference=lambda:Scalar()
                record=self.private_observe(factory,lambda events:self.instruction('compare.lt'),(2,3),provider=provider)
                records.append((calls,record))
            self.assertEqual(records[0],records[1])
            self.assertEqual(records[1][0],[(lane,'compare.lt','bool',[2,3])])
            self.assertIs(records[1][1][2]['value'],False)


if __name__=='__main__':
    unittest.main(verbosity=2)
