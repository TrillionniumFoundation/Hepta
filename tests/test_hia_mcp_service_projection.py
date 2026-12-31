"""Synchronous projection tail-loop controls, without a Worker or MCP process.

The comparison executes the unchanged author bodies and the lowered bodies on
the same bounded memory. JSON callbacks are explicit test boundaries; these
controls do not qualify the native JSON decoder or an installed controller.
"""
import ast
import hashlib
import json
import unittest

from tools import generate_hia_mcp_service_projection as projection
from tools import generate_hia_mcp_service_owner_common as common


MASK = (1 << 64) - 1


class Word(int):
    def __new__(cls, value):
        return super().__new__(cls, int(value) & MASK)

    def __add__(self, other): return Word(int(self) + int(other))
    def __radd__(self, other): return Word(int(other) + int(self))
    def __sub__(self, other): return Word(int(self) - int(other))
    def __rsub__(self, other): return Word(int(other) - int(self))
    def __mul__(self, other): return Word(int(self) * int(other))
    def __rmul__(self, other): return Word(int(other) * int(self))
    def __and__(self, other): return Word(int(self) & int(other))
    def __rand__(self, other): return Word(int(other) & int(self))
    def __or__(self, other): return Word(int(self) | int(other))
    def __ror__(self, other): return Word(int(other) | int(self))
    def __xor__(self, other): return Word(int(self) ^ int(other))
    def __rxor__(self, other): return Word(int(other) ^ int(self))
    def __lshift__(self, other): return Word(int(self) << int(other))
    def __rlshift__(self, other): return Word(int(other) << int(self))
    def __rshift__(self, other): return Word(int(self) >> int(other))
    def __rrshift__(self, other): return Word(int(other) >> int(self))


class AccessTrap(Exception):
    pass


class ProjectionMachine:
    """Sparse bounded bytes plus a complete ordered observable-operation log."""
    def __init__(self, source, raw, *, fault=None, limit=None, alias=False):
        self.trace = []
        self.memory = {}
        self.fault = fault
        self.limit = common.STATE_BYTES if limit is None else limit
        self.raw = raw
        self.pending = None
        self.w = self.memory
        self.o = self.w if alias else {}
        self.constants = {**common.C, **projection.EXTRA}
        self.poke(self.constants['CONFIG_RAW'], raw)
        self.word(320, len(raw))
        self.poke(self.constants['PROJECT'] - 8, b'CANARY_L')
        self.poke(self.constants['PROJECT_END'], b'CANARY_R')
        self.initial = dict(self.memory)
        self.namespace = {**self.constants, 'mutbuf': object, 'u32': int, 'u64': int,
            'choose': lambda condition, yes, no: yes if condition else no,
            'byte': self.byte, 'get': self.get, 'getn': self.getn,
            'put': self.put, 'store': self.store, 'copy_state': self.copy,
            'equal': self.equal, 'decode': self.decode, 'number': self.number,
            'hex_digit_value': lambda value: Word(int(chr(value), 16))
                if chr(value) in '0123456789abcdefABCDEF' else Word(MASK)}
        exec(compile(source, '<projection-author-control>', 'exec'), self.namespace)

    def poke(self, at, raw):
        self.memory.update((int(at) + index, value) for index, value in enumerate(raw))

    def word(self, at, value):
        self.poke(at, (int(value) & MASK).to_bytes(8, 'little'))

    def peek(self, at, size):
        return bytes(self.memory.get(int(at) + index, 0) for index in range(int(size)))

    def event(self, operation, at, size, value=None):
        item = (operation, int(at), int(size), value)
        self.trace.append(item)
        if (self.fault == len(self.trace) or at < 0 or size < 0
                or at > self.limit or size > self.limit - at):
            raise AccessTrap(item)

    def byte(self, memory, at):
        value = self.peek(at, 1)[0]
        self.event('byte', at, 1, value)
        return Word(value)

    def getn(self, memory, at, size):
        value = int.from_bytes(self.peek(at, size), 'little')
        self.event('getn', at, size, value)
        return Word(value)

    def get(self, memory, at):
        value = int.from_bytes(self.peek(at, 8), 'little')
        self.event('get', at, 8, value)
        return Word(value)

    def put(self, memory, at, value):
        self.event('put', at, 8, int(value) & MASK)
        self.word(at, value)
        return Word(0)

    def store(self, memory, at, value):
        self.event('store', at, 1, int(value) & 255)
        self.poke(at, bytes([int(value) & 255]))
        return Word(0)

    def copy(self, memory, start, out, size):
        self.event('copy', start, size, int(out))
        if out > self.limit or size > self.limit - out:
            raise AccessTrap(('copy-output', int(out), int(size)))
        self.poke(out, self.peek(start, size))
        return Word(out + size)

    def equal(self, memory, left, right, size):
        self.event('equal', left, size, int(right))
        if right > self.limit or size > self.limit - right:
            raise AccessTrap(('equal-right', int(right), int(size)))
        return self.peek(left, size) == self.peek(right, size)

    def number(self, memory, node):
        self.event('number', node, 72)
        raw = self.peek(self.constants['ARENA'] + int.from_bytes(self.peek(node + 24, 8), 'little'),
                        int.from_bytes(self.peek(node + 32, 8), 'little'))
        try:
            value = int(raw)
            return Word(value) if 0 <= value <= MASK else Word(MASK)
        except ValueError:
            return Word(MASK)

    def decode(self, output, memory, phase, at, size):
        self.event('decode', at, size, int(phase))
        self.pending = (int(phase), self.peek(at, size))
        return 0x10000000 + int(phase)

    def json_callback(self, raw):
        """Test-side typed nodes at an already-observed decoder yield."""
        try:
            value = json.loads(raw.decode('utf-8'))
            nodes = []
            strings = bytearray()

            def build(value, field=None):
                index = len(nodes)
                node = [0, 0, MASK, MASK, 0, 0, 0, 0, 0]
                nodes.append(node)
                if field is not None:
                    text = field.encode('utf-8')
                    node[5], node[6] = 65536 + len(strings), len(text)
                    strings.extend(text)
                if value is None: node[0] = 0
                elif type(value) is bool: node[0] = 2 if value else 1
                elif type(value) is int:
                    text = str(value).encode('ascii')
                    node[0], node[3], node[4] = 3, 65536 + len(strings), len(text)
                    strings.extend(text)
                elif type(value) is str:
                    text = value.encode('utf-8')
                    node[0], node[3], node[4] = 4, 65536 + len(strings), len(text)
                    strings.extend(text)
                elif type(value) in (list, dict):
                    node[0] = 5 if type(value) is list else 6
                    children = [build(v, k) for k, v in value.items()] if type(value) is dict else [build(v) for v in value]
                    node[3], node[4] = (children[0] if children else MASK), len(children)
                    for left, right in zip(children, children[1:]): nodes[left][2] = right
                else: raise ValueError('control callback excludes floating point')
                return index

            build(value)
            arena = self.constants['ARENA']
            for index, row in enumerate(nodes):
                for position, number in enumerate(row): self.word(arena + 64 + index * 72 + position * 8, number)
            self.poke(arena + 65536, strings)
            return 1
        except (ValueError, UnicodeError):
            return 0xffffffff

    def run(self, entry='project_start', args=()):
        try:
            result = self.namespace[entry](self.o, self.w, *args)
            count = 0
            while self.pending is not None:
                phase, raw = self.pending
                self.pending = None
                if phase == 1:
                    return ('complete', raw), self.trace, self.memory
                count += 1
                if count > 256: raise AssertionError('control callback bound')
                reply = self.json_callback(raw)
                result = self.namespace['project_key_ready' if phase == 100 else 'project_leaf_ready'](self.o, self.w, Word(reply))
            return ('return', int(result)), self.trace, self.memory
        except AccessTrap as error:
            return ('trap', error.args), self.trace, self.memory


class ProjectionTailLoopTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.original = projection._projection_source()
        cls.current = projection.helpers()

    def compare(self, raw, expected=None, **options):
        raw = raw.encode() if isinstance(raw, str) else raw
        original = ProjectionMachine(self.original, raw, **options)
        current = ProjectionMachine(self.current, raw, **options)
        before, after = original.run(), current.run()
        self.assertEqual(before, after)
        if expected is not None: self.assertEqual(after[0][0] == 'complete', expected)
        return after

    def direct(self, entry, raw=b'', args=(), state=None, expected=0, **options):
        machines = [ProjectionMachine(source, raw, **options) for source in (self.original, self.current)]
        for machine in machines:
            for at, value in (state or {}).items(): machine.word(at, value)
        values = [machine.run(entry, args) for machine in machines]
        self.assertEqual(*values)
        self.assertEqual(values[1][0], ('return', expected))
        return values[1]

    def test_original_body_and_constants_are_preserved(self):
        self.assertEqual(hashlib.sha256(projection.SOURCE.encode()).hexdigest(),
                         '910c8d407459c4a45d35ff5e1cea32d9fd33165823f5b51bc4ee1af23a0df028')
        before = {node.name: ast.dump(node) for node in ast.parse(self.original).body}
        after = {node.name: ast.dump(node) for node in ast.parse(self.current).body}
        self.assertEqual(set(after), set(before) | {'project_dispatch'})
        for name, body in before.items():
            if name not in projection._TAIL_PARAMETERS: self.assertEqual(body, after[name])
        self.assertEqual(projection.CONSTANTS['PROJECT_FRAMES'], 45056)
        self.assertEqual(common.STATE_BYTES, 384 << 20)

    def test_original_cycle_and_current_acyclic_graph(self):
        def unresolved(source):
            graph = {node.name: {call.func.id for call in ast.walk(node)
                if isinstance(call, ast.Call) and isinstance(call.func, ast.Name)}
                for node in ast.parse(source).body}
            done = set()
            for _ in graph: done |= {name for name, edges in graph.items() if edges & graph.keys() <= done}
            return set(graph) - done
        self.assertTrue(set(projection._TAIL_PARAMETERS) <= unresolved(self.original))
        self.assertEqual(unresolved(self.current), set())

    def test_empty_object_and_struct_array(self):
        for raw in ('{}', '[]', ' { } \r\n', '["/state",[],{}]'):
            with self.subTest(raw=raw): self.compare(raw, True)

    def test_simple_typed_fields(self):
        for raw in ('{"state_dir":"/state"}', '{"controller_workspace_roots":["/a","/b"]}',
                    '{"hia_worker":null}', '{"weight_workers":{},"rea_static_profiles":{}}'):
            with self.subTest(raw=raw): self.compare(raw, True)

    def test_nested_host_and_privileged_action_maps(self):
        document = {'hosts': {'local': {'ssh_target': 'local', 'remote_state_dir': '/state',
            'privileged_actions': {'copy': {'executable': '/bin/cp', 'fixed_args': ['--'],
                'allow_extra_args': True, 'extra_arg_patterns': [], 'timeout_seconds': 120}}}}}
        self.compare(json.dumps(document), True)

    def test_all_five_nested_native_role_pins(self):
        roles = {name: {'executable': '/native/' + name, 'sha256': '0' * 64}
                 for name in ('entry', 'submit', 'observation', 'cancel', 'launcher')}
        self.compare(json.dumps({'hosts': {'local': {'ssh_target': 'local',
            'remote_state_dir': '/state', 'native_jobs': roles}}}), True)

    def test_host_struct_array(self):
        self.compare('{"hosts":{"local":[null,null,null,"isolated","local","linux","/state"]}}', True)

    def test_unknown_fields_and_deep_ignored_containers(self):
        for value in ('[1,true,null,{"x":[1]}]', '[' * 64 + '0' + ']' * 64, '"\\uD800"'):
            with self.subTest(value=value): self.compare('{"unknown":' + value + ',"state_dir":"/s"}', True)

    def test_map_duplicates_use_last_decoded_key(self):
        raw = '{"hosts":{"x":{"ssh_target":"a","remote_state_dir":"/a"},"\\u0078":{"ssh_target":"b","remote_state_dir":"/b"}}}'
        answer = self.compare(raw, True)
        self.assertEqual(json.loads(answer[0][1])['hosts']['x']['ssh_target'], 'b')

    def test_replaced_map_value_is_validated_first(self):
        self.compare('{"hosts":{"x":{"ssh_target":"a"},"x":{"ssh_target":"b","remote_state_dir":"/b"}}}', False)

    def test_duplicate_struct_fields_refused(self):
        for raw in ('{"state_dir":"a","state_dir":"b"}',
                    '{"hosts":{"x":{"ssh_target":"a","ssh_target":"b","remote_state_dir":"/b"}}}'):
            with self.subTest(raw=raw): self.compare(raw, False)

    def test_strict_struct_unknown_field_refused(self):
        self.compare('{"hia_worker":{"unexpected":0}}', False)

    def test_missing_required_host_and_role_fields_refused(self):
        for raw in ('{"hosts":{"x":{}}}', '{"hosts":{"x":{"ssh_target":"x"}}}',
                    '{"hosts":{"x":{"ssh_target":"x","remote_state_dir":"/x","native_jobs":{"entry":{}}}}}'):
            with self.subTest(raw=raw): self.compare(raw, False)

    def test_wrong_types_and_map_arrays_refused(self):
        for raw in ('{"hosts":[]}', '{"state_dir":3}', '{"controller_workspace_roots":[1]}',
                    '{"hosts":{"x":{"ssh_target":"x","remote_state_dir":"/x","allow_execute":0}}}'):
            with self.subTest(raw=raw): self.compare(raw, False)

    def test_invalid_and_trailing_wire_refused(self):
        for raw in ('', '1', 'null', '{}x', '{', '{"state_dir" "x"}', '{"state_dir":"x",}',
                    '{"unknown":[1,]}', '{"unknown":01}', '{"unknown":"\\q"}'):
            with self.subTest(raw=raw): self.compare(raw, False)

    def test_struct_array_excess_fields_refused(self):
        self.compare('["/state",[],{},{},{},null,0]', False)

    def test_depth_boundary_refuses_before_new_frame(self):
        start = common.C['CONFIG_RAW']
        self.direct('project_open', b'{}', (0,), {1720: start, 1824: start + 2,
            1744: 8, 1736: projection.CONSTANTS['PROJECT']})

    def test_output_boundary_preserves_prior_effect_order(self):
        start = common.C['CONFIG_RAW']
        self.direct('project_open', b'{}', (0,), {1720: start, 1824: start + 2,
            1744: 0, 1736: projection.CONSTANTS['PROJECT_END']})

    def test_record_capacity_refuses_before_publication(self):
        frame = projection.CONSTANTS['PROJECT_FRAMES']
        self.direct('project_next', b'', (), {1744: 1, frame: 1, frame + 48: 4096,
            1808: projection.CONSTANTS['PROJECT_RECORD_CAP']})

    def test_eof_transition_refusal(self):
        start = common.C['CONFIG_RAW']
        for entry, args in (('project_open', (0,)), ('project_value', (start, 1)), ('project_next', ())):
            with self.subTest(entry=entry): self.direct(entry, b'', args,
                {1720: start, 1824: start, 1744: 1, projection.CONSTANTS['PROJECT_FRAMES']: 0})

    def test_first_access_traps_are_identical(self):
        raw = '{"hosts":{"x":{"ssh_target":"x","remote_state_dir":"/x"}},"state_dir":"/s"}'
        complete = self.compare(raw, True)
        points = sorted({1, 2, 7, 17, 33, len(complete[1]),
            *range(1, len(complete[1]) + 1, max(1, len(complete[1]) // 24))})
        for point in points:
            with self.subTest(point=point):
                answer = self.compare(raw, fault=point)
                self.assertEqual(answer[0][0], 'trap')

    def test_bounded_memory_and_buffer_alias(self):
        answer = self.compare('{}', limit=common.C['CONFIG_RAW'])
        self.assertEqual(answer[0][0], 'trap')
        self.compare('{"state_dir":"/s"}', True, alias=True)

    def test_non_tail_or_effectful_tail_arguments_refused(self):
        for old, new in (
                ('return project_close(o, w)', 'return project_close(o, w) + 1'),
                ('return project_close(o, w)', 'return project_close(w, o)'),
                ('return project_close(o, w)', 'return project_close(o, w, 0)'),
                ('if sequence:', 'if project_next(o, w):')):
            with self.subTest(new=new), self.assertRaises(ValueError):
                projection._iterative_projection(self.original.replace(old, new, 1))

    def test_closed_signatures_namespace_and_transition_count(self):
        for changed in (
                self.original.replace('kind:u64) -> u32:', 'kind:u32) -> u32:', 1),
                self.original + '\ndef project_dispatch() -> u32:\n    return 0\n',
                self.original + '\ndef _projection_reserved() -> u32:\n    return 0\n',
                self.original.replace('return project_close(o, w)', 'return 0', 1),
                self.original + '\ndef project_close(o:mutbuf, w:mutbuf) -> u32:\n    return 0\n'):
            with self.subTest(size=len(changed)), self.assertRaises(ValueError):
                projection._iterative_projection(changed)


if __name__ == '__main__':
    unittest.main()
