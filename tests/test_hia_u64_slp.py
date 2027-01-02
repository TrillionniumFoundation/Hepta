"""Ordinary SIMD dataflow against the independent VM and native memory effects."""
from copy import deepcopy
import ast
import ctypes
import inspect
import json
from pathlib import Path
import mmap
import platform
import random
import shutil
import subprocess
import sys
import tempfile
import textwrap
import unittest
from unittest.mock import patch

from hepta.hia_program import execute_program, verify_program
from hepta.hia_program_native import compile_program_machine, emit_program_machine
from hepta.hia_program_runtime import _Machine, _Owner, _View
from hepta.hia_u64_slp import Group, MAX_BLOCK_OPERATIONS, MAX_PAIR_NODES, plan_block
from tools.qualify_hia_program import block, branch, constant, function, jump, operation, ret


def chain(prefix, value, count='count', inverse='inverse'):
    def op(action, args, name):
        return operation(action, args, [(prefix + name, 'u64')])
    return [op('bit.xor', [value, 'key'], 'a'),
            op('int.add.wrap', [prefix + 'a', 'bias'], 'b'),
            op('int.shl.checked', [prefix + 'b', count], 'c'),
            op('int.shr.checked', [prefix + 'b', inverse], 'd'),
            op('bit.or', [prefix + 'c', prefix + 'd'], 'e'),
            op('int.sub.wrap', [prefix + 'e', 'key'], 'f'),
            op('bit.not', [prefix + 'f'], 'g'),
            op('bit.and', [prefix + 'g', 'mask'], 'h')]


def constants(count):
    return [constant('count', 'u64', count), constant('inverse', 'u64', 63 - count)]


def scalar_document(counts=(0, 1, 7, 31, 32, 63)):
    functions = []
    params = [(name, 'u64') for name in ('left', 'right', 'key', 'bias', 'mask')]
    for count in counts:
        ops = constants(count) + chain('left_', 'left')
        # This scalar use occurs between the lanes and must be materialized
        # from the first vector lane, then scheduled after its actual producer.
        ops += [operation('int.mul.wrap', ['left_b', 'key'], [('extra', 'u64')])]
        ops += chain('right_', 'right')
        ops += [operation('bit.xor', ['left_h', 'right_h'], [('both', 'u64')]),
                operation('int.add.wrap', ['both', 'extra'], [('result', 'u64')])]
        functions.append(function('arithmetic_' + str(count), params, ['u64'], ['trap'],
                                  [block('entry', params, ops, ret('result'))]))
    return {'schema': 'hepta.hia.program.v9', 'module': 'ordinary_arithmetic', 'functions': functions}


def memory_document(*, write_between=False, fail_between=False, write_before=False):
    params = [('bytes', 'mutbuf'), ('key', 'u64'), ('bias', 'u64'), ('mask', 'u64')]
    ops = constants(7) + [constant('at', 'usize', 0), constant('bad', 'usize', 8),
        operation('buffer.load.u64.le', ['bytes', 'at'], [('left', 'u64')])]
    if write_before:
        ops.insert(4, operation('buffer.store.u64.le', ['bytes', 'at', 'bias']))
    ops += chain('left_', 'left')
    if write_between:
        ops += [operation('buffer.store.u64.le', ['bytes', 'at', 'bias'])]
    ops += [operation('buffer.load.u64.le', ['bytes', 'bad' if fail_between else 'at'], [('right', 'u64')])]
    ops += chain('right_', 'right')
    ops += [operation('bit.xor', ['left_h', 'right_h'], [('both', 'u64')]),
            operation('buffer.store.u64.le', ['bytes', 'at', 'both']),
            operation('int.cast', ['both'], [('result', 'u32')], mode='wrap')]
    return {'schema': 'hepta.hia.program.v9', 'module': 'ordinary_memory', 'functions': [
        function('memory', params, ['u32'], ['read', 'write', 'trap'],
                 [block('entry', params, ops, ret('result'))])]}


def loop_document():
    params = [(name, 'u64') for name in ('a', 'b', 'seed', 'bump', 'keep', 'rounds')]
    loop_params = [(name, 'u64') for name in ('lx', 'ly', 'lkey', 'lbias', 'lmask', 'lcount')]
    body_params = [(name, 'u64') for name in ('left', 'right', 'key', 'bias', 'mask', 'left_count')]
    body_ops = constants(31) + chain('left_', 'left') + chain('right_', 'right') + [
        constant('one', 'u64', 1),
        operation('int.sub.wrap', ['left_count', 'one'], [('next', 'u64')]),
        operation('compare.lt', ['left_h', 'right_h'], [('swap', 'bool')])]
    return {'schema': 'hepta.hia.program.v9', 'module': 'ordinary_loop', 'functions': [
        function('permute', params, ['u64'], ['trap'], [
            block('entry', params, [], jump('loop', 'a', 'b', 'seed', 'bump', 'keep', 'rounds')),
            block('loop', loop_params, [constant('zero', 'u64', 0),
                operation('compare.ne', ['lcount', 'zero'], [('more', 'bool')])],
                branch('more', 'body', [p[0] for p in loop_params], 'done', ['lx', 'ly'])),
            block('body', body_params, body_ops,
                branch('swap', 'loop', ['right_h', 'left_h', 'key', 'bias', 'mask', 'next'],
                       'loop', ['left_h', 'right_h', 'key', 'bias', 'mask', 'next'])),
            block('done', [('dx', 'u64'), ('dy', 'u64')], [
                operation('int.sub.wrap', ['dx', 'dy'], [('answer', 'u64')])], ret('answer'))]) ]}


def varied_dags():
    rng = random.Random(90241)
    functions = []
    params = [(name, 'u64') for name in ('left', 'right', 'key', 'bias', 'mask')]
    for shape in range(12):
        specs = []
        ops = []
        for index in range(18):
            action = rng.choice(('bit.and', 'bit.or', 'bit.xor', 'bit.not', 'int.add.wrap',
                                 'int.sub.wrap', 'int.shl.checked', 'int.shr.checked'))
            left = index - 1 if index else -1
            right = rng.choice([-2, -3, -4, *range(index)])
            specs.append((action, left, right))
            if action in {'int.shl.checked', 'int.shr.checked'}:
                ops.append(constant('shift_' + str(index), 'u64', rng.randrange(64)))
        for prefix, base in (('l', 'left'), ('r', 'right')):
            values = {-1: base, -2: 'key', -3: 'bias', -4: 'mask'}
            for index, (action, left, right) in enumerate(specs):
                args = [values[left]]
                if action in {'int.shl.checked', 'int.shr.checked'}:
                    args.append('shift_' + str(index))
                elif action != 'bit.not':
                    args.append(values[right])
                values[index] = prefix + str(index)
                ops.append(operation(action, args, [(values[index], 'u64')]))
        ops += [operation('bit.xor', ['l17', 'r17'], [('both', 'u64')]),
                operation('int.add.wrap', ['both', 'l3'], [('answer', 'u64')])]
        functions.append(function('dag_' + str(shape), params, ['u64'], ['trap'],
                                  [block('entry', params, ops, ret('answer'))]))
    return {'schema': 'hepta.hia.program.v9', 'module': 'varied_ssa_graphs', 'functions': functions}


def schedules(document):
    result = []
    for fn in document['functions']:
        types = {value['name']: value['type'] for body in fn['blocks']
                 for value in body['params'] + [v for op in body['ops'] for v in op['out']]}
        result.extend(plan_block(body, types) for body in fn['blocks'])
    return result


class SchedulingTests(unittest.TestCase):
    def test_control_scaffold_is_the_original_render_with_only_block_scheduling(self):
        from hepta import hia_program_native as native
        from hepta.hia_u64_slp import _function_class
        expected = ast.parse(textwrap.dedent(inspect.getsource(native._Function.render))).body[0]
        actual = ast.parse(textwrap.dedent(inspect.getsource(_function_class(native._Function).render))).body[0]
        self.assertIsInstance(actual.body[0], ast.ImportFrom)
        actual.body = actual.body[1:]
        original_loop = ast.parse('for ins in block["ops"]:\n    self.operation(ins)').body[0]
        class ReplaceOperations(ast.NodeTransformer):
            count = 0
            def visit_For(self, node):
                if ast.dump(node) == ast.dump(original_loop):
                    self.count += 1
                    return ast.parse('_emit_block(self, block)').body[0]
                return self.generic_visit(node)
        replacement = ReplaceOperations()
        expected = replacement.visit(expected)
        self.assertEqual(replacement.count, 1)
        self.assertEqual(ast.dump(actual), ast.dump(expected))

    def test_source_map_observes_the_same_object_and_all_fused_members(self):
        from hepta.hia_agent_assembly import assemble_program, render_assembly
        from hepta.hia_program_native import emit_assembly_machine_with_map, locate_assembly_object_instruction
        from hepta.hia_source_map import _checked_shared_emissions, MachineSourceMapRejected
        source = render_assembly(scalar_document((7,)))
        program = assemble_program(source)
        image, mapping = emit_assembly_machine_with_map(source, u64_slp="sse2")
        self.assertEqual(image, emit_program_machine(program, u64_slp="sse2"))
        rows = {row['path']: row for row in mapping['nodes']}
        self.assertEqual(len(rows), sum(len(b['ops']) for f in program.as_dict()['functions'] for b in f['blocks']))
        self.assertTrue(mapping['operation_inventory_complete'])
        self.assertTrue(mapping['shared_emission_groups'])
        members = []
        for group in mapping['shared_emission_groups']:
            members.extend(group['members'])
            owner = rows[group['range_owner']]
            self.assertEqual(owner['status'], 'mapped')
            self.assertEqual(len(owner['locations']), 1)
            span = owner['locations'][0]
            self.assertGreater(span['section_offset_end'], span['section_offset_start'])
            for path in group['members']:
                self.assertEqual(rows[path]['shared_emission'], group)
                if path != group['range_owner']:
                    self.assertEqual((rows[path]['status'], rows[path]['locations']), ('no_code', []))
        self.assertEqual(len(members), len(set(members)))
        group = mapping['shared_emission_groups'][0]
        location = locate_assembly_object_instruction(source, image.object_bytes, group['members'][1], u64_slp="sse2")
        self.assertEqual(location['node']['path'], group['members'][1])
        self.assertEqual(location['shared_range_owner'], rows[group['range_owner']])
        mutations = [
            lambda m: m['shared_emission_groups'][0]['members'].append(group['members'][0]),
            lambda m: m['shared_emission_groups'][0].update(range_owner='/foreign'),
            lambda m: m['shared_emission_groups'].append(deepcopy(m['shared_emission_groups'][0])),
            lambda m: m.update(shared_emission_groups=[]),
            lambda m: next(r for r in m['nodes'] if r['path'] == group['members'][1]).pop('shared_emission'),
            lambda m: next(r for r in m['nodes'] if r['path'] == group['range_owner']).update(status='no_code'),
            lambda m: m['nodes'].append(deepcopy(m['nodes'][0])),
        ]
        for mutate in mutations:
            changed = deepcopy(mapping)
            mutate(changed)
            with self.assertRaises(MachineSourceMapRejected):
                _checked_shared_emissions(changed)
        with tempfile.TemporaryDirectory(prefix='hia-slp-mapped-') as temp:
            path = Path(temp) / 'mapped.o'
            compile_program_machine(image, u64_slp="sse2", program=program, output=path, kind='object')
            self.assertEqual(path.read_bytes(), image.object_bytes)

    def test_names_and_literals_do_not_select_a_function_template(self):
        document = scalar_document((7,))
        original = schedules(verify_program(document).as_dict())
        self.assertTrue(any(isinstance(item, Group) for item in original[0]))
        replacement = json.loads(json.dumps(document).replace('arithmetic_7', 'unrelated')
                                 .replace('ordinary_arithmetic', 'another_module')
                                 .replace('left_', 'renamed_'))
        self.assertEqual(sum(isinstance(item, Group) for item in original[0]),
                         sum(isinstance(item, Group) for item in schedules(verify_program(replacement).as_dict())[0]))
        self.assertEqual(emit_program_machine(verify_program(document), u64_slp="sse2").text_bytes,
                         emit_program_machine(verify_program(replacement), u64_slp="sse2").text_bytes)

    def test_effect_barrier_and_observed_trapping_operand_keep_scalar_order(self):
        document = memory_document(write_between=True)
        self.assertEqual(schedules(verify_program(document).as_dict()), [None])
        document = scalar_document((7,))
        ops = document['functions'][0]['blocks'][0]['ops']
        ops.insert(10, operation('int.div.checked', ['left_h', 'bias'], [('observed', 'u64')]))
        self.assertEqual(schedules(verify_program(document).as_dict()), [None])

    def test_invalid_or_dynamic_shift_counts_remain_scalar_traps(self):
        for count in (64, (1 << 64) - 1):
            document = scalar_document((7,))
            ops = document['functions'][0]['blocks'][0]['ops']
            ops[0]['attrs']['value'] = count
            schedule = schedules(verify_program(document).as_dict())[0]
            # Earlier total subgraphs may still pair; the invalid shift itself
            # must remain a scalar instruction at its original trap boundary.
            if schedule is not None:
                omitted = set().union(*(item.omitted for item in schedule if isinstance(item, Group)))
                self.assertTrue(all(index not in omitted for index, op in enumerate(ops)
                                    if op['op'] == 'int.shl.checked'))
        document = scalar_document((7,))
        ops = document['functions'][0]['blocks'][0]['ops']
        for ins in ops:
            if ins['op'] == 'int.shl.checked':
                ins['args'][1] = 'key'
        schedule = schedules(verify_program(document).as_dict())[0]
        if schedule is not None:
            omitted = set().union(*(item.omitted for item in schedule if isinstance(item, Group)))
            self.assertTrue(all(index not in omitted for index, op in enumerate(ops)
                                if op['op'] == 'int.shl.checked'))

    def test_bounded_analysis_does_not_reject_a_larger_valid_scalar_block(self):
        document = scalar_document((7,))
        ops = document['functions'][0]['blocks'][0]['ops']
        ops.extend(constant('unused_' + str(i), 'u64', i) for i in range(MAX_BLOCK_OPERATIONS))
        self.assertEqual(schedules(verify_program(document).as_dict()), [None])
        self.assertTrue(emit_program_machine(verify_program(document), u64_slp="sse2").object_bytes.startswith(b'\x7fELF'))

    def test_deep_valid_dags_hit_the_pair_budget_before_host_recursion(self):
        params = [('a', 'u64'), ('b', 'u64')]
        ops = [constant('one', 'u64', 1)]
        for prefix, start in (('l', 'a'), ('r', 'b')):
            previous = start
            for index in range(220):
                name = prefix + str(index)
                ops.append(operation('int.add.wrap', [previous, 'one'], [(name, 'u64')]))
                previous = name
        ops.append(operation('bit.xor', ['l219', 'r219'], [('result', 'u64')]))
        doc = {'schema': 'hepta.hia.program.v9', 'module': 'deep_ordinary_dag', 'functions': [
            function('deep', params, ['u64'], [], [block('entry', params, ops, ret('result'))])]}
        program = verify_program(doc)
        for schedule in schedules(program.as_dict()):
            if schedule:
                self.assertTrue(all(len(item.nodes) <= MAX_PAIR_NODES for item in schedule if isinstance(item, Group)))
        self.assertTrue(emit_program_machine(program, u64_slp="sse2").object_bytes.startswith(b'\x7fELF'))


@unittest.skipUnless(platform.system() == 'Linux' and platform.machine() == 'x86_64'
                     and shutil.which('ld'), 'Linux x86-64 and GNU ld required')
class NativeSchedulingTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory(prefix='hia-ordinary-slp-')
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)

    def build(self, document, name, **options):
        program = verify_program(document)
        with patch('subprocess.run', side_effect=AssertionError('external object producer')):
            image = emit_program_machine(program, u64_slp="sse2", **options)
        path = self.root / (name + '.so')
        compile_program_machine(image, u64_slp="sse2", program=program, output=path, linker='ld')
        return program, image, path, ctypes.CDLL(str(path))

    def test_real_arbitrary_u64_dags_match_vm_and_use_vector_instructions(self):
        program, image, path, library = self.build(scalar_document(), 'arithmetic')
        rng = random.Random(7342)
        values = [0, 1, (1 << 32) - 1, 1 << 32, (1 << 63) - 1, 1 << 63, (1 << 64) - 1]
        cases = [[a, b, rng.getrandbits(64), rng.getrandbits(64), rng.getrandbits(64)]
                 for a in values for b in values]
        cases += [[rng.getrandbits(64) for _ in range(5)] for _ in range(128)]
        for fn in program.as_dict()['functions']:
            entry = getattr(library, fn['name'])
            entry.argtypes, entry.restype = [ctypes.c_uint64] * 5, ctypes.c_uint64
            for args in cases:
                self.assertEqual(entry(*args), execute_program(program, fn['name'], args)['result'],
                                 (fn['name'], args))
        witness = subprocess.check_output(['objdump', '-d', str(path)], text=True, timeout=10)
        for instruction in ('paddq', 'psubq', 'pand', 'por', 'pxor', 'psllq', 'psrlq'):
            self.assertIn(instruction, witness)
        with patch('hepta.hia_u64_slp.plan_block', return_value=None):
            scalar = emit_program_machine(program, u64_slp="sse2")
        self.assertNotEqual(image.text_bytes, scalar.text_bytes)
        self.assertLess(len(image.text_bytes), len(scalar.text_bytes))

    def test_varied_reconvergent_dags_and_shared_internal_values_match_vm(self):
        document = varied_dags()
        selected = schedules(verify_program(document).as_dict())
        self.assertGreaterEqual(sum(schedule is not None for schedule in selected), 6)
        _program, _image, _path, library = self.build(document, 'varied')
        rng = random.Random(9082)
        cases = [[rng.getrandbits(64) for _ in range(5)] for _ in range(32)]
        cases += [[value] * 5 for value in (0, 1, 1 << 63, (1 << 64) - 1)]
        for fn in document['functions']:
            oracle = verify_program({**document, 'functions': [fn]})
            entry = getattr(library, fn['name'])
            entry.argtypes, entry.restype = [ctypes.c_uint64] * 5, ctypes.c_uint64
            for arguments in cases:
                self.assertEqual(entry(*arguments), execute_program(oracle, fn['name'], arguments)['result'],
                                 (fn['name'], arguments))

    def test_aliasing_store_then_reload_observes_the_new_value(self):
        document = memory_document(write_between=True)
        fn = document['functions'][0]
        dynamic = [{'name': name, 'type': 'usize'} for name in ('first_index', 'write_index', 'second_index')]
        fn['params'].extend(deepcopy(dynamic))
        fn['blocks'][0]['params'].extend(deepcopy(dynamic))
        for ins in fn['blocks'][0]['ops']:
            if ins['op'] == 'buffer.load.u64.le':
                ins['args'][1] = 'first_index' if ins['out'][0]['name'] == 'left' else 'second_index'
            if ins['op'] == 'buffer.store.u64.le':
                ins['args'][1] = 'write_index' if ins['args'][2] == 'bias' else 'first_index'
        self.assertEqual(schedules(verify_program(document).as_dict()), [None])
        program, _image, _path, library = self.build(document, 'alias',
                                                    foreign_buffer_exports=(('memory', 64),))
        entry = library.memory
        entry.argtypes = [ctypes.c_void_p] + [ctypes.c_uint64] * 7
        entry.restype = ctypes.c_uint64
        rng = random.Random(812)
        function = program.as_dict()['functions'][0]
        for _ in range(128):
            raw = rng.randbytes(32)
            arguments = [rng.getrandbits(64) for _ in range(3)]
            arguments += [rng.choice((0, 1, 7, 8, 16, 24)) for _ in range(3)]
            owner = _Owner(-1, bytearray(raw))
            machine = _Machine(program, 10000, 1 << 20, None, 16)
            wanted = machine.invoke(function, [_View(owner, True), *arguments])[0]
            actual = ctypes.create_string_buffer(raw, len(raw))
            self.assertEqual(entry(actual, len(raw), *arguments), wanted)
            self.assertEqual(actual.raw, bytes(owner.data))

    def test_branch_edges_and_loop_backedge_permutations_keep_live_values(self):
        document = loop_document()
        self.assertTrue(any(schedule and any(isinstance(item, Group) for item in schedule)
                            for schedule in schedules(verify_program(document).as_dict())))
        program, _image, _path, library = self.build(document, 'loop')
        entry = library.permute
        entry.argtypes, entry.restype = [ctypes.c_uint64] * 6, ctypes.c_uint64
        rng = random.Random(381)
        for rounds in (0, 1, 2, 7, 31):
            for _ in range(16):
                arguments = [rng.getrandbits(64) for _ in range(5)] + [rounds]
                self.assertEqual(entry(*arguments), execute_program(program, 'permute', arguments)['result'])

    def test_packed_values_never_widen_a_source_load_across_a_guard_page(self):
        document = memory_document()
        self.assertTrue(any(isinstance(item, Group) for item in schedules(verify_program(document).as_dict())[0]))
        _program, _image, path, _library = self.build(document, 'guard', foreign_buffer_exports=(('memory', 64),))
        script = r'''
import ctypes, mmap, resource, sys
resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
libc = ctypes.CDLL(None)
libc.mmap.argtypes = [ctypes.c_void_p, ctypes.c_size_t, ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_long]
libc.mmap.restype = ctypes.c_void_p
libc.mprotect.argtypes = [ctypes.c_void_p, ctypes.c_size_t, ctypes.c_int]
size = mmap.PAGESIZE
base = libc.mmap(None, size * 2, 3, 0x22, -1, 0)
assert base not in (None, ctypes.c_void_p(-1).value)
assert libc.mprotect(base + size, size, 0) == 0
at = base + size - 8
ctypes.memmove(at, b'12345678', 8)
entry = ctypes.CDLL(sys.argv[1]).memory
entry.argtypes = [ctypes.c_void_p] + [ctypes.c_uint64] * 4
entry.restype = ctypes.c_uint64
assert entry(at, 8, 91, 343, 2**64 - 1) == 0
assert ctypes.string_at(at, 8) == b'\0' * 8
'''
        result = subprocess.run([sys.executable, '-B', '-c', script, str(path)], capture_output=True, timeout=10)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_a_preserved_bounds_trap_occurs_before_any_later_write(self):
        script = r'''
import ctypes, mmap, os, resource, signal, sys
resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
shared = mmap.mmap(-1, 8)
shared[:] = b'12345678'
pointer = ctypes.addressof(ctypes.c_char.from_buffer(shared))
entry = ctypes.CDLL(sys.argv[1]).memory
entry.argtypes = [ctypes.c_void_p] + [ctypes.c_uint64] * 4
entry.restype = ctypes.c_uint64
pid = os.fork()
if pid == 0:
    entry(pointer, 8, 91, 343, 2**64 - 1)
    os._exit(13)
_, status = os.waitpid(pid, 0)
assert os.WIFSIGNALED(status) and os.WTERMSIG(status) == signal.SIGABRT, status
expected = (343).to_bytes(8, 'little') if sys.argv[2] == '1' else b'12345678'
assert shared[:] == expected, shared[:]
'''
        for write_before in (False, True):
            document = memory_document(fail_between=True, write_before=write_before)
            self.assertTrue(any(isinstance(item, Group) for item in schedules(verify_program(document).as_dict())[0]))
            _program, _image, path, _library = self.build(document, 'trap-' + str(write_before),
                                                         foreign_buffer_exports=(('memory', 64),))
            result = subprocess.run([sys.executable, '-B', '-c', script, str(path), str(int(write_before))],
                                    capture_output=True, timeout=10)
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_noncontiguous_lanes_do_not_read_the_guarded_gap(self):
        document = memory_document()
        fn = document['functions'][0]
        ops = fn['blocks'][0]['ops']
        distance = 2 * mmap.PAGESIZE
        ops.insert(0, constant('distant', 'usize', distance))
        for ins in ops:
            if ins['op'] == 'buffer.load.u64.le' and ins['out'][0]['name'] == 'right':
                ins['args'][1] = 'distant'
        self.assertTrue(any(isinstance(item, Group) for item in schedules(verify_program(document).as_dict())[0]))
        program, _image, path, _library = self.build(document, 'gap',
                                                     foreign_buffer_exports=(('memory', 4 * mmap.PAGESIZE),))
        raw = bytearray(distance + 8)
        raw[:8], raw[-8:] = b'12345678', b'abcdefgh'
        owner = _Owner(-1, raw)
        machine = _Machine(program, 10000, 1 << 20, None, 16)
        expected = machine.invoke(fn, [_View(owner, True), 91, 343, (1 << 64) - 1])[0]
        script = r'''
import ctypes, mmap, resource, sys
resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
libc = ctypes.CDLL(None)
libc.mmap.argtypes = [ctypes.c_void_p, ctypes.c_size_t, ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_long]
libc.mmap.restype = ctypes.c_void_p
libc.mprotect.argtypes = [ctypes.c_void_p, ctypes.c_size_t, ctypes.c_int]
size = mmap.PAGESIZE
base = libc.mmap(None, size * 3, 3, 0x22, -1, 0)
assert base not in (None, ctypes.c_void_p(-1).value)
assert libc.mprotect(base + size, size, 0) == 0
at = base + size - 8
ctypes.memmove(at, b'12345678', 8)
ctypes.memmove(at + size * 2, b'abcdefgh', 8)
entry = ctypes.CDLL(sys.argv[1]).memory
entry.argtypes = [ctypes.c_void_p] + [ctypes.c_uint64] * 4
entry.restype = ctypes.c_uint64
assert entry(at, size * 2 + 8, 91, 343, 2**64 - 1) == int(sys.argv[2])
assert ctypes.string_at(at, 8) == bytes.fromhex(sys.argv[3])
'''
        result = subprocess.run([sys.executable, '-B', '-c', script, str(path), str(expected),
                                 bytes(owner.data[:8]).hex()], capture_output=True, timeout=10)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
