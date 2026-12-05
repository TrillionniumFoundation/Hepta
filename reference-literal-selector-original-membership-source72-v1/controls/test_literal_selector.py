"""Independent literal-selector semantics, complete inverse, and failure-prefix controls."""
from __future__ import annotations

import ast
import base64
import copy
import dis
from hashlib import sha256
from pathlib import Path
import sys
from types import CodeType, FunctionType
import unittest
from unittest.mock import patch

from hepta import hia_program_runtime as runtime
from hepta import hia_program_runtime_dispatch as dispatch
from hepta import hia_reference_runtime_sources as history
from hepta.hia_program import verify_program
from tests.hia_independent_vm import IndependentMachine
from tests import hia_independent_vm as independent
from tests import test_hia_program_runtime_prepared as original
from tests import test_hia_program_runtime_arithmetic as original_arithmetic

BEFORE_SHA256 = 'b03a46457d90500075b917eb63f809a0dec0c926226b0cd7c6af7f62c0f10097'
AFTER_SHA256 = '9744ecdc7169a3a0fdcb53164124e5adb10b050d55bb1831686064149b39189c'
ARITHMETIC = ('int.add.checked', 'int.add.wrap', 'int.sub.checked',
              'int.sub.wrap', 'int.mul.checked', 'int.mul.wrap')
DIAGNOSTICS = {'schema': 'hepta.literal-selector.source-controls.v1',
               'original49_qualified': False, 'native_execution': False}


def dump(node):
    return ast.dump(node, include_attributes=False)


def restore_source(raw):
    if type(raw) is not bytes or sha256(raw).hexdigest() != AFTER_SHA256:
        raise ValueError('unlisted complete constant-membership source')
    previous, inverse = history._PACKAGE_PREDECESSORS[AFTER_SHA256]
    if previous != BEFORE_SHA256:
        raise ValueError('constant-membership predecessor changed')
    lines = raw.splitlines(keepends=True)
    for start, stop, replacement in reversed(inverse):
        lines[start:stop] = [replacement]
    restored = b''.join(lines)
    if sha256(restored).hexdigest() != BEFORE_SHA256:
        raise ValueError('complete preceding interpreter changed')
    return restored


def operation_code(raw):
    pending = [compile(raw, str(Path(runtime.__file__).resolve()), 'exec', dont_inherit=True)]
    matches = []
    while pending:
        value = pending.pop()
        if value.co_qualname == '_Machine.operation':
            matches.append(value)
        pending.extend(item for item in value.co_consts if type(item) is CodeType)
    if len(matches) != 1:
        raise ValueError('original operation code is not unique')
    return matches[0]


def string_constants(code):
    pending, result = list(code.co_consts), []
    while pending:
        value = pending.pop()
        if type(value) is str:
            result.append(value)
        elif type(value) in (tuple, frozenset):
            pending.extend(value)
    return result


class LiteralSelectorControls(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.after = Path(runtime.__file__).read_bytes()
        cls.before = restore_source(cls.after)
        cls.previous_code = operation_code(cls.before)
        previous_operation = FunctionType(cls.previous_code, vars(runtime), 'operation')
        class PreviousMachine(IndependentMachine):
            pass
        PreviousMachine.operation = previous_operation
        cls.previous = PreviousMachine
        cls.constant_pool = string_constants(cls.previous_code) + string_constants(runtime._Machine.operation.__code__)

    def setUp(self):
        self.assertEqual(Path(runtime.__file__).read_bytes(), self.after)
        self.assertEqual(sha256(Path(original.__file__).read_bytes()).hexdigest(),
                         'ce78a3faac842b6447c390fa2da9ebbceb635a1b60f54decc97d89eb9bb2110b')
        self.assertEqual(sha256(Path(original_arithmetic.__file__).read_bytes()).hexdigest(),
                         'c7ce91bf59f06a13c60994ca0957719adf3efa8623113b70535fbe7e9319c113')
        self.assertEqual(sha256(Path(independent.__file__).read_bytes()).hexdigest(),
                         'c32c0ada051583acfd82673739c5cb379569ca4eb620b263dab99a343ea98aee')
        self.package = self.enterContext(patch(
            'hepta.hia_default_native.default_integer_image',
            side_effect=AssertionError('membership control consulted a package native image')))
        self.native = self.enterContext(patch(
            'hepta.hia_slot_operations_native.NativeSlotOperations.__init__',
            side_effect=AssertionError('membership control mapped a native controller')))

    def tearDown(self):
        self.package.assert_not_called()
        self.native.assert_not_called()

    def test_complete_source_inverse_and_all_string_partition_relation(self):
        self.assertEqual(sha256(self.before).hexdigest(), BEFORE_SHA256)
        self.assertEqual(sha256(self.after).hexdigest(), AFTER_SHA256)
        previous, current = ast.parse(self.before), ast.parse(self.after)
        old_class = next(node for node in previous.body if isinstance(node, ast.ClassDef) and node.name == '_Machine')
        new_class = next(node for node in current.body if isinstance(node, ast.ClassDef) and node.name == '_Machine')
        old_function = next(node for node in old_class.body if isinstance(node, ast.FunctionDef) and node.name == 'operation')
        new_function = next(node for node in new_class.body if isinstance(node, ast.FunctionDef) and node.name == 'operation')
        restored = dispatch._linear_operation_tree(new_function)
        self.assertEqual(dump(restored), dump(old_function))
        new_class.body[new_class.body.index(new_function)] = restored
        self.assertEqual(dump(current), dump(previous))
        self.assertEqual(history.word_runtime_source(self.after), history.word_runtime_source(self.before))
        self.assertEqual(history.PACKAGE_SCALAR_SHA256, AFTER_SHA256)
        self.assertIn(AFTER_SHA256, history.RESOURCE_RUNTIME_SHA256S)
        self.assertEqual(dispatch._RUNTIME_SHA256, AFTER_SHA256)
        self.assertEqual(dispatch._RUNTIME_BYTES, self.after)
        self.assertIsNotNone(dispatch._TREES)
        self.assertEqual(dump(dispatch._operation_parts()[0]), dump(old_function))
        DIAGNOSTICS['whole_runtime_AST_inverse_equal'] = True
        DIAGNOSTICS['explicit_dispatch_original_directory_restored'] = True

    def test_unknown_mixed_source_and_wrong_predecessor_are_rejected(self):
        for changed in (self.after + b'\n', bytearray(self.after), self.after.decode(),
                        self.after.replace(b'().__class__.__class__(op)', b'().__class__.__class__(ox)', 1),
                        self.after.replace(b'int.add.wrap', b'int.add.wrAp', 1),
                        self.after.replace(b'op in {', b'ox in {', 1)):
            with self.subTest(type=type(changed).__name__):
                with self.assertRaises(ValueError):
                    restore_source(changed)
                with self.assertRaises(ValueError):
                    history.word_runtime_source(changed)
        before = history._PACKAGE_PREDECESSORS[AFTER_SHA256]
        try:
            history._PACKAGE_PREDECESSORS[AFTER_SHA256] = (history.WORD_RUNTIME_SHA256, before[1])
            with self.assertRaises(ValueError):
                restore_source(self.after)
            with self.assertRaises(ValueError):
                history.word_runtime_source(self.after)
        finally:
            history._PACKAGE_PREDECESSORS[AFTER_SHA256] = before

    def test_all_180_full_width_arithmetic_reports_and_state_match(self):
        count = 0
        for typ in ('i8', 'u8', 'i16', 'u16', 'i32', 'u32', 'i64', 'u64', 'isize', 'usize'):
            lo, hi = original.program_module.integer_range(typ)
            for opcode in ARITHMETIC:
                checked = verify_program(original.arithmetic(opcode, typ))
                for arguments in ((lo, 1), (hi, 1), (hi, 2)):
                    with self.subTest(type=typ, opcode=opcode, arguments=arguments):
                        before = original_arithmetic._observe(self.previous, checked, 'calculate', arguments)
                        after = original_arithmetic._observe(IndependentMachine, checked, 'calculate', arguments)
                        self.assertEqual(after, before)
                        count += 1
        self.assertEqual(count, 180)
        DIAGNOSTICS['complete_arithmetic_observations_compared'] = count

    def observe_private(self, factory, checked, opcode, fault, fail_at=None, binding=None, private=True):
        machine = factory(checked, *original._LIMITS)
        function = machine.functions['calculate']
        values = dict(function['blocks'][0]['ops'][0])
        events = []
        pool = self.constant_pool
        def record(*entry):
            events.append(entry)
            if len(events) == fail_at:
                raise fault
        class Opcode(str):
            def __hash__(self):
                record('hash', str(self))
                return str.__hash__(self)
            def __eq__(self, other):
                record('equal', other, any(other is value for value in pool))
                return str.__eq__(self, other)
            def split(self, *args, **kwargs):
                record('split', args, tuple(kwargs.items()))
                return str.split(self, *args, **kwargs)
            def endswith(self, *args, **kwargs):
                record('endswith', args, tuple(kwargs.items()))
                return str.endswith(self, *args, **kwargs)
            def startswith(self, *args, **kwargs):
                record('startswith', args, tuple(kwargs.items()))
                return str.startswith(self, *args, **kwargs)
        values['op'] = Opcode(opcode) if private else opcode
        if opcode == 'int.cast':
            values['attrs'] = dict(values['attrs'], mode='wrap')
        def shadow(*args, **kwargs):
            record('shadow-name-call', binding, len(args), tuple(kwargs))
            raise fault
        prior = vars(runtime).get(binding, original._MISSING) if binding is not None else None
        class Instruction:
            def __getitem__(self, key):
                record('item', key)
                if key == 'op' and binding is not None:
                    setattr(runtime, binding, shadow)
                return values[key]
        environment = {param['name']: value for param, value in zip(function['params'], (2, 3))}
        try:
            try:
                value = machine.operation(Instruction(), environment, 0)
            except BaseException as error:
                outcome = ('error', type(error).__module__, type(error).__qualname__, error.args, error is fault)
            else:
                outcome = ('return', value)
        finally:
            if binding is not None:
                if prior is original._MISSING:
                    delattr(runtime, binding)
                else:
                    setattr(runtime, binding, prior)
        return {'events': events, 'outcome': outcome, 'environment': environment,
                'machine': original._machine_state(machine)}

    def test_foreign_membership_trace_each_hash_fault_and_exception_identity(self):
        checked = verify_program(original.arithmetic())
        captures = []
        for opcode in ARITHMETIC + ('private.unsupported',):
            fault = MemoryError('original membership event fault')
            baseline = self.observe_private(self.previous, checked, opcode, fault)
            actual = self.observe_private(IndependentMachine, checked, opcode, fault)
            self.assertEqual(actual, baseline)
            # Include every observed hash, including the hash after the const
            # comparison at the changed membership expression. No guessed count.
            points = [index for index, event in enumerate(baseline['events'], 1) if event[0] == 'hash']
            self.assertGreaterEqual(len(points), 2)
            records = [{'fail_at': None, 'observation': actual}]
            for fail_at in points:
                with self.subTest(opcode=opcode, fail_at=fail_at):
                    expected = self.observe_private(self.previous, checked, opcode, fault, fail_at)
                    observed = self.observe_private(IndependentMachine, checked, opcode, fault, fail_at)
                    self.assertEqual(observed, expected)
                    self.assertEqual(observed['outcome'][-1], True)
                    records.append({'fail_at': fail_at, 'observation': observed})
            captures.append({'opcode': opcode, 'records': records})
        DIAGNOSTICS['foreign_membership'] = captures

    def test_private_instruction_name_rebinding_keeps_original_effect_order(self):
        checked = verify_program(original.arithmetic())
        captures = []
        for binding in ('type', 'str', 'set', 'frozenset'):
            for opcode in ('int.add.checked', 'int.cast', 'compare.eq', 'compare.unlisted',
                           'buffer.len', 'buffer.load.u64.le', 'call', 'private.unsupported'):
                for private in (False, True):
                    fault = RuntimeError('shadow builtin name')
                    expected = self.observe_private(self.previous, checked, opcode, fault,
                                                    binding=binding, private=private)
                    actual = self.observe_private(IndependentMachine, checked, opcode, fault,
                                                  binding=binding, private=private)
                    self.assertEqual(actual, expected)
                    self.assertFalse(any(event[0] == 'shadow-name-call' for event in actual['events']))
                    captures.append({'binding': binding, 'opcode': opcode,
                                     'private': private, 'observation': actual})
        DIAGNOSTICS['private_instruction_name_rebinding'] = captures

    def test_actual_python314_literal_selector_bytecode_has_no_table_or_set_build(self):
        self.assertEqual(sys.implementation.name, 'cpython')
        self.assertEqual(sys.version_info[:2], (3, 14))
        tree = ast.parse(self.after)
        cls = next(node for node in tree.body if isinstance(node, ast.ClassDef) and node.name == '_Machine')
        function = next(node for node in cls.body if isinstance(node, ast.FunctionDef) and node.name == 'operation')
        ordinary = function.body[11].orelse[0].orelse[0].orelse[0]
        original_tree = dispatch._linear_operation_tree(function)
        node, originals = original_tree.body[11].orelse[0].orelse[0].orelse[0], []
        while ast.unparse(node.test) != 'op in WORD_LOADS or op in WORD_STORES':
            originals.append(node.body)
            node = node.orelse[0]
        originals.append([node])
        leaf_bytes = {dispatch._ast_bytes(body) for body in originals}
        selectors = []
        def visit(statements):
            if dispatch._ast_bytes(statements) in leaf_bytes:
                return
            self.assertEqual(len(statements), 1)
            branch = statements[0]
            self.assertIsInstance(branch, ast.If)
            if isinstance(branch.test, ast.Compare):
                self.assertIsInstance(branch.test.comparators[0], ast.Set)
                selectors.append((branch.test.lineno, frozenset(ast.literal_eval(branch.test.comparators[0]))))
            else:
                self.assertEqual(ast.unparse(branch.test), "op.startswith('compare.')")
            visit(branch.body)
            visit(branch.orelse)
        visit(ordinary.body)
        instructions = list(dis.get_instructions(runtime._Machine.operation, adaptive=False))
        positions = []
        for line, names in selectors:
            matches = [index for index, item in enumerate(instructions)
                       if item.opname == 'LOAD_CONST' and item.positions.lineno == line
                       and type(item.argval) is frozenset and item.argval == names]
            self.assertEqual(len(matches), 1)
            index = matches[0]
            self.assertEqual(instructions[index + 1].opname, 'CONTAINS_OP')
            self.assertNotEqual(instructions[index - 1].opname, 'BUILD_SET')
            positions.append({'line': line, 'literal_names': sorted(names),
                              'offset': instructions[index].offset,
                              'before': instructions[index - 1].opname,
                              'after': instructions[index + 1].opname})
        self.assertEqual(len(selectors), 23)
        captures = {}
        for name, code in (('previous', self.previous_code), ('candidate', runtime._Machine.operation.__code__)):
            captures[name] = {'co_code_base64': base64.b64encode(code.co_code).decode(),
                              'co_code_sha256': sha256(code.co_code).hexdigest(),
                              'co_exceptiontable_base64': base64.b64encode(code.co_exceptiontable).decode(),
                              'full_disassembly': dis.Bytecode(code, adaptive=False).dis()}
        DIAGNOSTICS['bytecode'] = {'python': sys.version, 'executable': sys.executable,
                                   'selector_nodes': positions,
                                   'before_source_sha256': BEFORE_SHA256,
                                   'candidate_source_sha256': AFTER_SHA256,
                                   'actual_complete_operation_code': captures}


    def test_selector_inverse_rejects_changed_guards_choices_bodies_and_tail(self):
        function = ast.parse(dispatch._TREES['operation']).body[0]
        original_guard = function.body[11].orelse[0].orelse[0].orelse[0]
        linear = dispatch._linear_operation_tree(function)
        old = linear.body[11].orelse[0].orelse[0].orelse[0]
        leaf_bodies = []
        while ast.unparse(old.test) != 'op in WORD_LOADS or op in WORD_STORES':
            leaf_bodies.append(dispatch._ast_bytes(old.body))
            old = old.orelse[0]
        leaf_bodies.append(dispatch._ast_bytes([old]))
        def selector_branches(body):
            if dispatch._ast_bytes(body) in leaf_bodies:
                return []
            branch = body[0]
            return [branch] + selector_branches(branch.body) + selector_branches(branch.orelse)
        controls = []
        for label in ('type-global', 'extra-prefix', 'dynamic-set', 'changed-literal',
                      'swapped-choice', 'changed-body', 'changed-unknown-prefix', 'changed-word-map'):
            changed = copy.deepcopy(function)
            guard = changed.body[11].orelse[0].orelse[0].orelse[0]
            choices = selector_branches(guard.body)
            if label == 'type-global':
                guard.test = ast.parse('type(op) is str', mode='eval').body
            elif label == 'extra-prefix':
                guard.body.insert(0, ast.parse('self.steps += 1').body[0])
            elif label == 'dynamic-set':
                choices[0].test.comparators[0] = ast.parse('mutable_table', mode='eval').body
            elif label == 'changed-literal':
                choices[0].test.comparators[0].elts[0] = ast.Constant(value='not.admitted.opcode')
            elif label == 'swapped-choice':
                choices[0].body, choices[0].orelse = choices[0].orelse, choices[0].body
            elif label == 'changed-body':
                target = next(node for node in ast.walk(guard.body[0]) if isinstance(node, ast.Assign)
                              and any(isinstance(t, ast.Name) and t.id == 'result' for t in node.targets))
                target.value = ast.List(elts=[ast.Constant(value=917)], ctx=ast.Load())
            elif label == 'changed-unknown-prefix':
                target = next(node for node in choices if ast.unparse(node.test) == "op.startswith('compare.')")
                target.test.args[0] = ast.Constant(value='compare.x')
            else:
                target = next(node for node in ast.walk(guard.body[0]) if isinstance(node, ast.If)
                              and ast.unparse(node.test) == 'op in WORD_LOADS or op in WORD_STORES')
                target.test = ast.parse('op in cached_loads or op in WORD_STORES', mode='eval').body
            with self.subTest(control=label):
                with self.assertRaises(ValueError):
                    dispatch._linear_operation_tree(changed)
            controls.append(label)
        self.assertEqual(dump(dispatch._linear_operation_tree(function)), dump(linear))
        DIAGNOSTICS['negative_selector_inverses'] = controls

    def test_complete_original_default_reports_and_stopped_state_match_previous_operation(self):
        real_observe, real_borrowed = original._observe, original._observe_borrowed
        captures = []
        for factory in (self.previous, IndependentMachine):
            observed = []
            def capture(*args, **kwargs):
                result = real_observe(*args, **kwargs)
                observed.append({'kind': 'complete-original', 'result': result})
                return result
            def borrowed(*args, **kwargs):
                result = real_borrowed(*args, **kwargs)
                observed.append({'kind': 'complete-original-borrowed', 'result': result})
                return result
            case = original.PreparedRuntimeSourceTests('test_default_execution_reports_and_stopped_storage_match')
            with patch.object(original, '_Machine', factory), patch.object(original, '_observe', capture), patch.object(original, '_observe_borrowed', borrowed):
                case.setUp()
                try:
                    case.test_default_execution_reports_and_stopped_storage_match()
                finally:
                    case.tearDown()
            captures.append(observed)
        self.assertEqual(captures[1], captures[0])
        self.assertGreater(len(captures[0]), 90)
        def encode(value):
            if type(value) is bytes:
                return {'type': 'bytes', 'base64': base64.b64encode(value).decode()}
            if type(value) is dict:
                return {key: encode(item) for key, item in value.items()}
            if type(value) in (tuple, list):
                return [encode(item) for item in value]
            return value
        DIAGNOSTICS['complete_original_default_report_control'] = encode(captures[1])

    def test_foreign_full_selector_traces_every_observed_fault_prefix(self):
        checked = verify_program(original.arithmetic())
        captures = []
        opcodes = ('int.div.checked', 'int.shl.checked', 'int.neg.checked', 'bit.or', 'bit.not',
                   'compare.eq', 'compare.unlisted', 'bool.not', 'bool.and', 'bool.or',
                   'int.cast', 'select', 'buffer.new', 'buffer.len', 'chain.empty',
                   'chain.try_push', 'chain.pop', 'chain.is_empty', 'chain.head_read',
                   'borrow.read', 'loan.end', 'owner.move', 'owner.drop',
                   'buffer.load.u64.le', 'buffer.load', 'buffer.store', 'call', 'unknown.λ')
        for opcode in opcodes:
            fault = LookupError('complete original foreign selector event fault')
            expected = self.observe_private(self.previous, checked, opcode, fault)
            actual = self.observe_private(IndependentMachine, checked, opcode, fault)
            self.assertEqual(actual, expected)
            failures = []
            for position in range(1, len(expected['events']) + 1):
                before = self.observe_private(self.previous, checked, opcode, fault, position)
                after = self.observe_private(IndependentMachine, checked, opcode, fault, position)
                self.assertEqual(after, before)
                self.assertIs(after['outcome'][-1], True)
                failures.append({'fail_at': position, 'observation': after})
            captures.append({'opcode': opcode, 'baseline': actual, 'faults': failures})
        DIAGNOSTICS['foreign_complete_selector'] = captures

    def test_live_word_maps_unknown_strings_and_each_fault_prefix_are_preserved(self):
        checked = verify_program(original.arithmetic())
        def observe(factory, opcode, shadowed, fault, fail_at=None):
            machine = factory(checked, *original._LIMITS)
            owner = runtime._Owner(-1, bytearray(range(16)))
            view = runtime._View(owner, True)
            events = []
            def event(*item):
                events.append(item)
                if len(events) == fail_at:
                    raise fault
            class WordMap:
                def __init__(self, label, values):
                    self.label, self.values = label, values
                def __contains__(self, key):
                    event('contains', self.label, key)
                    return key in self.values
                def __getitem__(self, key):
                    event('getitem', self.label, key)
                    return self.values[key]
            loads = WordMap('loads', {name: 'big' for name in shadowed})
            stores = WordMap('stores', {})
            scalar = opcode.startswith('compare.') or opcode == 'int.cast'
            args = [2, 3] if scalar else [view, 0]
            if opcode == 'buffer.len':
                args = [view]
            names = ['a' + str(index) for index in range(len(args))]
            env = dict(zip(names, args))
            ins = {'op': opcode, 'attrs': {'mode': 'wrap', 'function': 'not-a-real-function'},
                   'args': names, 'out': [{'name': 'out', 'type': 'bool' if opcode.startswith('compare.') else 'u64'}]}
            with patch.object(runtime, 'WORD_LOADS', loads), patch.object(runtime, 'WORD_STORES', stores):
                try:
                    result = machine.operation(ins, env, 0)
                except BaseException as error:
                    outcome = ('error', type(error).__module__, type(error).__qualname__, error.args, error is fault)
                else:
                    outcome = ('return', result)
            def value(v):
                if type(v) is runtime._View:
                    return ('view', v.mutable, v.active, v.parent.ident, v.parent.active, bytes(v.parent.data).hex())
                return v
            return {'events': events, 'outcome': outcome,
                    'environment': {key: value(v) for key, v in env.items()},
                    'external_bytes': bytes(owner.data).hex(), 'owner_active': owner.active,
                    'view_active': view.active, 'machine': original._machine_state(machine)}
        captures = []
        for opcode, shadowed in (('int.cast', ('int.cast',)), ('buffer.len', ('buffer.len',)),
                                 ('compare.eq', ('compare.eq',)), ('compare.unlisted', ('compare.unlisted',)),
                                 ('buffer.load.u64.le', ('buffer.load.u64.le',)),
                                 ('call', ('call',)), ('private.unknown', ())):
            fault = MemoryError('live original word map event')
            before = observe(self.previous, opcode, shadowed, fault)
            after = observe(IndependentMachine, opcode, shadowed, fault)
            self.assertEqual(after, before)
            if opcode in ('int.cast', 'buffer.len', 'compare.eq', 'compare.unlisted'):
                self.assertEqual(after['events'], [])
            faults = []
            for position in range(1, len(before['events']) + 1):
                expected = observe(self.previous, opcode, shadowed, fault, position)
                actual = observe(IndependentMachine, opcode, shadowed, fault, position)
                self.assertEqual(actual, expected)
                self.assertIs(actual['outcome'][-1], True)
                faults.append({'fail_at': position, 'observation': actual})
            captures.append({'opcode': opcode, 'shadowed': shadowed, 'baseline': after, 'faults': faults})
        DIAGNOSTICS['live_word_maps_and_unknown_strings'] = captures


if __name__ == '__main__':
    unittest.main(verbosity=2)
