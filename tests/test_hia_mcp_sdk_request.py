"""Finite SDK type projection versus its unchanged recursive source oracle.

These controls execute the original canonical lexical/number helpers and both
SDK bodies with bounded buffers and wrapping integer operations. They compare
returns, mutable-memory operations, complete output/workspace bytes and traps.
They do not stand in for the independent native compiler/installed MCP gates.
"""
import ast
import copy
import hashlib
import json
import operator
from pathlib import Path
import unittest
from unittest.mock import patch

from hepta.hia_agent_assembly import render_assembly
from tools import generate_hia_mcp_sdk_request as sdk
from tools.generate_hia_worker_config_json import document


MASK = (1 << 64) - 1


class AccessTrap(Exception):
    pass


class WordModel(ast.NodeTransformer):
    """Use the author's u64 wrapping arithmetic and checked shifts explicitly."""
    width = 64

    def visit_BinOp(self, node):
        return ast.copy_location(ast.Call(func=ast.Name(id='_binary', ctx=ast.Load()),
            args=[ast.Constant(value=type(node.op).__name__),
                  self.visit(node.left), self.visit(node.right)], keywords=[]), node)

    def visit_FunctionDef(self, node):
        old = self.width
        self.width = 32 if node.returns.id == 'u32' else 64
        self.generic_visit(node)
        self.width = old
        return node

    def visit_Return(self, node):
        value = self.visit(node.value)
        node.value = ast.Call(func=ast.Name(id='_return_word', ctx=ast.Load()),
                              args=[value, ast.Constant(value=self.width)], keywords=[])
        return node


def model_code(source):
    return compile(ast.fix_missing_locations(WordModel().visit(ast.parse(source))),
                   '<sdk-finite-type-control>', 'exec')


def exposed_sdk_model(standalone, sdk_source):
    """Keep public helper roots which the real request entry need not call.

    Native standalone emission correctly prunes unused functions. Direct helper
    controls additionally exercise sdk_valid/sdk_reference, including the highest
    type level. Keep their complete original/projected definitions instead of
    mapping them to a lower level that happens to survive native pruning.
    The actual standalone canonical helpers and entry guards remain untouched.
    """
    functions = {fn.name: fn for fn in ast.parse(standalone).body}
    for fn in ast.parse(sdk_source).body:
        if fn.name in functions:
            if ast.dump(functions[fn.name]) != ast.dump(fn):
                raise AssertionError('shared SDK model body differs: ' + fn.name)
        else:
            functions[fn.name] = fn
    return ast.unparse(ast.Module(body=list(functions.values()), type_ignores=[]))


def sdk_tokens():
    public_tools = (*sdk.legacy_tool_names(), 'request_history', 'request_archive',
                    'usage_stats', 'hia_slot_status')
    tokens = tuple(dict.fromkeys((*sdk.KEYS, *sdk.METHODS, *sdk.STANDARD,
        *public_tools, *sdk.VERSIONS, '2.0', 'light', 'dark',
        'ref/resource', 'ref/prompt')))
    return {name: index + 1 for index, name in enumerate(tokens)}


def original_schema_tables():
    """The original nested early-return table generator, kept as an oracle."""
    token = sdk_tokens()
    tables = []
    info = ['def sdk_schema_info(schema:u64) -> u64:']
    fields = ['def sdk_field_spec(schema:u64, field:u64) -> u64:']
    seq = ['def sdk_sequence_spec(schema:u64, index:u64) -> u64:']
    for schema, items in sdk.SCHEMAS.items():
        required = sum(1 << i for i, (_, shape) in enumerate(items) if shape < 1000)
        info.extend((f'    if schema == {schema}:', f'        return {len(items) | (required << 8)}'))
        if not items:
            continue
        for lines in (fields, seq): lines.append(f'    if schema == {schema}:')
        for i, (key, shape) in enumerate(items):
            spec = ((i + 1) << 32) | shape
            fields.extend((f'        if field == {token[key]}:', f'            return {spec}'))
            seq.extend((f'        if index == {i}:', f'            return {spec}'))
    for lines in (info, fields, seq):
        lines.append('    return 0'); tables.append('\n'.join(lines))
    return '\n\n'.join(tables)


def with_original_schema_tables(source):
    parsed = ast.parse(source)
    original = {fn.name: fn for fn in ast.parse(original_schema_tables()).body}
    present = {fn.name for fn in parsed.body}
    if not original.keys() <= present:
        raise AssertionError('SDK schema lookup missing from semantic model')
    parsed.body = [original.get(fn.name, fn) for fn in parsed.body]
    return ast.unparse(parsed)


class SdkMachine:
    def __init__(self, code, raw, *, output_size=160, workspace_size=32768, fault=None):
        self.raw = raw.encode('utf-8') if isinstance(raw, str) else bytes(raw)
        self.o = bytearray([0xa7]) * output_size
        self.w = bytearray([0x5d]) * workspace_size
        self.trace = []
        self.fault = fault
        self.namespace = {'readbuf': object, 'mutbuf': object, 'u32': int, 'u64': int,
            'length': len, 'choose': lambda yes, a, b: a if yes else b,
            'byte': self.byte, 'store': self.store,
            'load_word': self.load_word, 'word_load': self.load_word,
            'store_word': self.store_word, 'word_store': self.store_word,
            'fill_range': self.fill_range, '_binary': self.binary,
            '_return_word': lambda value, width: int(value) & ((1 << width) - 1)}
        exec(code, self.namespace)

    def binary(self, name, left, right):
        if name in ('LShift', 'RShift') and not 0 <= right < 64:
            raise AccessTrap(('checked-shift', name, int(right)))
        operation = {'Add': operator.add, 'Sub': operator.sub, 'Mult': operator.mul,
                     'BitAnd': operator.and_, 'BitOr': operator.or_, 'BitXor': operator.xor,
                     'LShift': operator.lshift, 'RShift': operator.rshift}[name]
        return operation(left, right) & MASK

    def checked(self, memory, at, size):
        if at < 0 or size < 0 or at > len(memory) or size > len(memory) - at:
            role = 's' if memory is self.raw else 'o' if memory is self.o else 'w'
            raise AccessTrap(('buffer', role, int(at), int(size), len(memory)))

    def event(self, operation, memory, at, size, value):
        role = 'o' if memory is self.o else 'w'
        item = (operation, role, int(at), int(size), int(value))
        self.trace.append(item)
        if len(self.trace) == self.fault:
            raise AccessTrap(('injected', item))

    def byte(self, memory, at):
        self.checked(memory, at, 1)
        value = memory[at]
        if memory is not self.raw:
            self.event('read', memory, at, 1, value)
        return value

    def store(self, memory, at, value):
        self.checked(memory, at, 1)
        if memory is self.raw:
            raise AssertionError('immutable source write')
        self.event('write', memory, at, 1, value & 255)
        memory[at] = value & 255
        return 0

    def load_word(self, memory, at):
        self.checked(memory, at, 8)
        value = int.from_bytes(memory[at:at + 8], 'little')
        if memory is not self.raw:
            self.event('read', memory, at, 8, value)
        return value

    def store_word(self, memory, at, value):
        self.checked(memory, at, 8)
        if memory is self.raw:
            raise AssertionError('immutable source write')
        self.event('write', memory, at, 8, value & MASK)
        memory[at:at + 8] = (value & MASK).to_bytes(8, 'little')
        return 0

    def fill_range(self, memory, start, size, value):
        self.checked(memory, start, size)
        for index in range(start, start + size):
            self.store(memory, index, value)
        return 0

    def run(self, entry, args=()):
        span = (len(self.raw) << 24) | 1
        try:
            if entry == 'sdk_request':
                value = self.namespace[entry](self.raw, self.o, self.w)
            elif entry == 'sdk_skip':
                value = self.namespace[entry](self.raw, *args)
            else:
                value = self.namespace[entry](self.raw, self.w, span, *args)
            result = ('return', value)
        except AccessTrap as error:
            result = ('trap', error.args)
        return result, self.trace, bytes(self.o), bytes(self.w)


class SdkFiniteTypeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.lowered_source = sdk._acyclic_sdk_source()
        cls.current_source = sdk.standalone_program()
        cls.current_model_source = exposed_sdk_model(cls.current_source, sdk.program())
        with patch.object(sdk, '_acyclic_sdk_source', return_value=sdk.SOURCE):
            original = sdk.standalone_program()
            cls.original_model_source = with_original_schema_tables(
                exposed_sdk_model(original, sdk.program()))
            cls.original_source = with_original_schema_tables(original)
        cls.original = model_code(cls.original_model_source)
        cls.current = model_code(cls.current_model_source)

    def compare(self, raw, entry='sdk_struct', args=(3, 0), expected=None, **options):
        results = [SdkMachine(code, raw, **options).run(entry, args)
                   for code in (self.original, self.current)]
        self.assertEqual(results[0], results[1])
        if expected is not None:
            self.assertEqual(results[1][0], ('return', expected))
        return results[1]

    def sample(self, shape, *, optional=True):
        if shape >= 1000:
            shape -= 1000
        if shape == 1: return {'untyped': [True, None, {'x': 3}]}
        if shape == 2: return 'sample'
        if shape == 3: return True
        if shape == 4: return {'untyped': [None, 3]}
        if shape == 5: return {'a': {'value': 1}, 'b': {}}
        if shape == 6: return ['16x16', '32x32']
        if shape == 7: return [self.sample(114)]
        if shape == 8: return 'light'
        if shape == 9: return -9223372036854775808
        if shape == 10: return -2147483648
        if shape == 11: return {'a': 'b'}
        if shape == 12: return {'type': 'ref/resource', 'uri': 'resource://x'}
        if shape == 13: return 'ref/resource'
        if shape >= 100:
            return {key: self.sample(child, optional=optional)
                    for key, child in sdk.SCHEMAS.get(shape - 100, ())
                    if optional or child < 1000}
        return [self.sample(114)]

    def test_oracle_source_and_unrelated_functions_are_unchanged(self):
        self.assertEqual(hashlib.sha256(sdk.SOURCE.encode()).hexdigest(),
                         '6a815ea457ef7897ba4fe5dbf0a15667d413a1ae25f0bfa5fd125cb18fc31c2e')
        before = {f.name: ast.dump(f) for f in ast.parse(sdk.SOURCE).body}
        after = {f.name: ast.dump(f) for f in ast.parse(self.lowered_source).body}
        for name in before.keys() - {'sdk_skip', 'sdk_valid', 'sdk_struct', 'sdk_reference'}:
            self.assertEqual(before[name], after[name])

    def test_model_serialization_has_stable_empty_fields(self):
        fn = ast.parse('def f(x:u64) -> u64:\n    return x\n').body[0]
        before = sdk._sdk_model_bytes(fn)
        if hasattr(fn, 'type_params'):
            del fn.type_params
        self.assertEqual(before, sdk._sdk_model_bytes(fn))
        self.assertIn(b'"decorator_list",[]', before)
        self.assertIn(b'"defaults",[]', before)

    def test_scalar_schema_tables_match_original_dispatch(self):
        names = {'sdk_schema_info', 'sdk_field_spec', 'sdk_sequence_spec'}
        functions = [fn for fn in ast.parse(sdk.program()).body if fn.name in names]
        self.assertEqual({fn.name for fn in functions}, names)
        # Every eagerly evaluated expression is total and has no memory effect.
        for fn in functions:
            for node in ast.walk(fn):
                self.assertNotIsInstance(node, (ast.If, ast.For, ast.While,
                                               ast.Subscript, ast.BinOp))
                if isinstance(node, ast.Call):
                    self.assertIsInstance(node.func, ast.Name)
                    self.assertEqual(node.func.id, 'choose')
        current = ast.unparse(ast.Module(body=functions, type_ignores=[]))
        machines = [SdkMachine(model_code(source), b'')
                    for source in (original_schema_tables(), current)]
        tokens = sdk_tokens()
        unknown = (0, 22, 99, 100, (1 << 32) - 1, 1 << 32, 1 << 63, MASK)
        schemas = sorted(set(sdk.SCHEMAS) | set(unknown))
        fields = sorted(set(range(len(tokens) + 2)) | set(unknown))
        indices = sorted(set(range(max(map(len, sdk.SCHEMAS.values())) + 2))
                         | set(unknown))
        for schema in schemas:
            items = sdk.SCHEMAS.get(schema, ())
            required = sum(1 << i for i, (_, shape) in enumerate(items) if shape < 1000)
            expected = len(items) | (required << 8)
            self.assertEqual([m.namespace['sdk_schema_info'](schema) for m in machines],
                             [expected, expected])
            by_field = {tokens[key]: ((i + 1) << 32) | shape
                        for i, (key, shape) in enumerate(items)}
            by_index = {i: ((i + 1) << 32) | shape
                        for i, (_, shape) in enumerate(items)}
            for name, values, lookup in (('sdk_field_spec', fields, by_field),
                                         ('sdk_sequence_spec', indices, by_index)):
                for value in values:
                    with self.subTest(table=name, schema=schema, value=value):
                        expected = lookup.get(value, 0)
                        self.assertEqual([m.namespace[name](schema, value) for m in machines],
                                         [expected, expected])
        for machine in machines:
            self.assertEqual(machine.trace, [])
            self.assertEqual(machine.o, bytearray([0xa7]) * 160)
            self.assertEqual(machine.w, bytearray([0x5d]) * 32768)

    def test_deterministic_projection_and_acyclic_call_graph(self):
        self.assertEqual(sdk._acyclic_sdk_source(), self.lowered_source)
        for source, cyclic in ((self.original_model_source, True), (self.current_model_source, False)):
            functions = {f.name: f for f in ast.parse(source).body}
            graph = {name: {n.func.id for n in ast.walk(fn)
                if isinstance(n, ast.Call) and isinstance(n.func, ast.Name)
                and n.func.id in functions} for name, fn in functions.items()}
            done = set()
            for _ in graph:
                done |= {name for name, edges in graph.items() if edges <= done}
            self.assertEqual(bool(graph.keys() - done), cyclic)

    def test_type_levels_cover_current_schema_and_unknown_fallbacks(self):
        levels = sdk._sdk_validation_levels(sdk.SCHEMAS)
        self.assertEqual((levels['valid'], levels['struct'], levels['reference']), (5, 4, 1))
        self.assertEqual(levels['shapes'][0], levels['shapes'][7])
        for number in sdk.SCHEMAS:
            self.assertIn(number + 100, levels['shapes'])

    def test_cyclic_or_unencodable_type_tables_are_rejected(self):
        cyclic = copy.deepcopy(sdk.SCHEMAS)
        cyclic[14] = (*cyclic[14], ('icons', 1007))
        for schemas in (cyclic, {900: ()}, {1: (('x', -1),)},
                        {1: (('x', 1 << 32),)}, {1: (('x', 2), ('x', 3))},
                        {1: tuple(('x' + str(i), 2) for i in range(57))}):
            with self.subTest(schemas=schemas), self.assertRaises(ValueError):
                sdk._acyclic_sdk_source(schemas=schemas)

    def test_new_acyclic_schema_increases_levels_deterministically(self):
        schemas = copy.deepcopy(sdk.SCHEMAS)
        schemas[22] = (('value', 103),)
        self.assertEqual(sdk._sdk_validation_levels(schemas)['valid'], 6)
        self.assertEqual(sdk._acyclic_sdk_source(schemas=schemas),
                         sdk._acyclic_sdk_source(schemas=schemas))

    def test_oracle_signature_and_dispatch_changes_require_review(self):
        for changed in (
            sdk.SOURCE.replace('19 + variant', '18 + variant', 1),
            sdk.SOURCE.replace('shape - 1000', 'shape - 999', 1),
            sdk.SOURCE.replace('choose(shape == 5, 4,', 'choose(shape == 5, 3,', 1),
            sdk.SOURCE.replace('schema:u64', 'schema:u32', 1),
            sdk.SOURCE + '\ndef sdk_projection_collision() -> u64:\n    return 0\n',
            sdk.SOURCE + '\ndef sdk_skip(s:readbuf, at:u64) -> u64:\n    return at\n'):
            with self.subTest(size=len(changed)), self.assertRaises(ValueError):
                sdk._acyclic_sdk_source(changed)

    def test_all_full_structs_and_sequences(self):
        for number in sdk.SCHEMAS:
            value = self.sample(100 + number)
            for normalized in (0, 1):
                with self.subTest(schema=number, normalized=normalized):
                    self.compare(json.dumps(value), args=(number, normalized), expected=1)
                    self.compare(json.dumps(list(value.values())), args=(number, normalized),
                                 expected=int(number > 6))

    def test_all_minimal_structs_and_missing_required_fields(self):
        for number, fields in sdk.SCHEMAS.items():
            value = self.sample(100 + number, optional=False)
            self.compare(json.dumps(value), args=(number, 0), expected=1)
            for key, shape in fields:
                if shape < 1000:
                    missing = {k: v for k, v in value.items() if k != key}
                    with self.subTest(schema=number, missing=key):
                        self.compare(json.dumps(missing), args=(number, 0), expected=0)

    def test_nullable_options_and_one_prefix_normalization(self):
        for shape in (1001, 1002, 1003, 1004, 1005, 1006, 1007, 1008, 1009,
                      1010, 1011, 1012, 1013, 1103, 1114, 2103, MASK):
            with self.subTest(shape=shape):
                self.compare('null', 'sdk_valid', (shape, 0), expected=1)
        self.compare('{}', 'sdk_valid', (2103, 0), expected=1)
        self.compare('{}', 'sdk_valid', (1103, 0), expected=0)

    def test_all_public_type_dispatches(self):
        for shape in (*range(1, 14), 0, 99, 100, 999, 1000, 2103, MASK,
                      *(100 + key for key in sdk.SCHEMAS)):
            raw = json.dumps(self.sample(shape))
            for normalized in (0, 1, 2):
                with self.subTest(shape=shape, normalized=normalized):
                    self.compare(raw, 'sdk_valid', (shape, normalized))

    def test_invalid_atoms_and_container_elements(self):
        for shape, raw in ((2, '1'), (3, '0'), (4, '[]'), (8, '"bright"'),
                           (9, 'true'), (10, '2147483648'), (13, '"bad"'),
                           (5, '{"x":1}'), (6, '[1]'), (7, '[{}]'),
                           (11, '{"x":false}'), (12, '{"type":"bad"}')):
            self.compare(raw, 'sdk_valid', (shape, 0), expected=0)

    def test_duplicate_struct_fields_preserve_normalization(self):
        for raw in ('{"name":1,"name":"ok"}',
                    '{"name":1,"\\u006eame":"ok"}'):
            self.compare(raw, args=(1, 0), expected=0)
            self.compare(raw, args=(1, 1), expected=1)
            self.compare(raw, args=(1, 2), expected=0)
        self.compare('{"name":"ok","name":1}', args=(1, 1), expected=0)

    def test_map_duplicate_failure_and_last_key_rules(self):
        for shape, raw in ((5, '{"x":1,"x":{}}'),
                           (11, '{"x":1,"\\u0078":"ok"}')):
            self.compare(raw, 'sdk_valid', (shape, 0), expected=0)
            self.compare(raw, 'sdk_valid', (shape, 1), expected=1)
            self.compare(raw, 'sdk_valid', (shape, 2), expected=1)
        self.compare('{"x":{},"x":1}', 'sdk_valid', (5, 1), expected=0)

    def test_reference_object_and_exact_tagged_sequence_forms(self):
        for raw in ('{"type":"ref/resource","uri":"x"}',
                    '{"type":"ref/prompt","name":"x"}',
                    '[0,"x"]', '[1,"x",null]'):
            for normalized in (0, 1):
                self.compare(raw, 'sdk_valid', (12, normalized), expected=1)
        for raw in ('[0]', '[0,"x",null]', '[1,"x"]',
                    '{"type":"ref/resource","name":"x"}',
                    '{"type":"ref/resource","type":"ref/resource","uri":"x"}'):
            for normalized in (0, 1):
                self.compare(raw, 'sdk_valid', (12, normalized), expected=0)

    def test_deepest_capabilities_and_icon_shapes(self):
        value = self.sample(103)
        self.compare(json.dumps(value), args=(3, 0), expected=1)
        value['clientInfo']['icons'][0]['sizes'] = [17]
        self.compare(json.dumps(value), args=(3, 0), expected=0)
        value = self.sample(103)
        value['capabilities']['elicitation']['form']['schemaValidation'] = 'bad'
        self.compare(json.dumps(value), args=(3, 0), expected=0)

    def test_signed_id_and_i32_boundaries_with_original_decimal_helpers(self):
        for raw in ('-9223372036854775808', '9223372036854775807',
                    '9223372036854775808', '18446744073709551615',
                    '-2147483649', '-2147483648', '2147483647', '2147483648',
                    '-0', '0.0', '1e0', '1.5', '9007199254740992.0', '"id"'):
            for shape in (9, 10):
                with self.subTest(raw=raw, shape=shape):
                    self.compare(raw, 'sdk_valid', (shape, 0))

    def test_first_failure_keeps_workspace_effect_order(self):
        raw = '{"code":-17,"message":false,"data":{"ignored":1}}'
        result = self.compare(raw, args=(15, 0), expected=0)
        self.assertEqual(int.from_bytes(result[3][20144:20152], 'little'), MASK - 16)
        points = sorted({1, len(result[1]), *range(1, len(result[1]) + 1,
                         max(1, len(result[1]) // 20))})
        for point in points:
            with self.subTest(point=point):
                self.assertEqual(self.compare(raw, args=(15, 0), fault=point)[0][0], 'trap')

    def test_skip_quotes_escapes_and_untyped_deep_json(self):
        for raw in ('"a\\\"b\\\\c"', '[{"a":["} ] \\\"",{}]},true]',
                    '[' * 1024 + '"x"' + ']' * 1024, '0', 'true'):
            self.compare(raw, 'sdk_skip', (0,), expected=len(raw.encode()))

    def test_unknown_structs_ignore_untyped_nested_values(self):
        raw = '{"unknown":' + '[' * 256 + '0' + ']' * 256 + '}'
        for schema in (0, 22, 899, MASK):
            self.compare(raw, args=(schema, 0), expected=1)
        self.compare('[]', args=(899, 0), expected=1)
        self.compare('[0]', args=(899, 0), expected=0)

    def test_actual_sdk_request_envelopes(self):
        requests = [
            {'jsonrpc': '2.0', 'id': 1, 'method': 'initialize', 'params': self.sample(103)},
            {'jsonrpc': '2.0', 'id': 'abc', 'method': 'tools/call',
             'params': {'name': 'hia_slot_status', 'arguments': {}}},
            {'jsonrpc': '2.0', 'method': 'notifications/cancelled',
             'params': {'requestId': -17, 'reason': 'stop'}},
            {'jsonrpc': '2.0', 'id': 3, 'method': 'completion/complete', 'params': self.sample(117)},
            {'jsonrpc': '2.0', 'id': None, 'error': {'code': -1, 'message': 'error'}},
            {'jsonrpc': '2.0', 'id': 4, 'result': {'unknown': [None, True]}},
        ]
        for request in requests:
            with self.subTest(request=request):
                self.compare(json.dumps(request), 'sdk_request', (), expected=160)
        for raw in ('{}', '[]', 'null', '{', '{"jsonrpc":"2.0","method":3}',
                    '{"jsonrpc":"2.0","id":1,"method":"ping","params":[]}'):
            self.compare(raw, 'sdk_request', ())

    def test_request_id_text_and_original_entry_buffer_guards(self):
        for raw in ('-9223372036854775808', '1e0', '"line\\n\\u2603"', '1.5'):
            self.compare(raw, 'sdk_request', (), output_size=8389120)
        for options in ({'output_size': 159}, {'workspace_size': 32767},
                        {'workspace_size': 32769}):
            self.compare('{}', 'sdk_request', (), expected=4294967293, **options)

    def test_native_instruction_capacity_and_committed_render(self):
        program = document(self.current_source, 'mcp_sdk_request')
        operations = sum(len(block['ops']) for function in program['functions']
                         for block in function['blocks'])
        self.assertLessEqual(operations, 8192)
        self.assertLessEqual(sum(len(function['blocks']) for function in program['functions']),
                             1536)
        for function in program['functions']:
            self.assertLessEqual(len(function['blocks']), 256)
        path = Path(__file__).resolve().parents[1] / 'examples/hia_bootstrap/mcp_sdk_request.hepta'
        self.assertEqual(render_assembly(program), path.read_text(encoding='utf-8'))


if __name__ == '__main__':
    unittest.main()
