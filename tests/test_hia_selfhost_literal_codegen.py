"""Real scalar code generation with independent Core execution and trap order.

Scalar optimizations retain every observable value, effect and checked trap.
These tests cover signed widths, bool/unit values, function/block parameter
separation, borrowed buffers and repeated use of caller-owned scratch.
"""
from __future__ import annotations

import ctypes
from hashlib import sha256
import os
from pathlib import Path
import platform
import shutil
import signal
import struct
import tempfile
import unittest

from hepta.hia_agent_assembly import assemble_program
from hepta.hia_program import HIAProgramRejected
from hepta.hia_program_runtime import HIAProgramTrap, _Machine, _Owner, _View
from tools.hia_selfhost_bulk import Body
from tools.hia_selfhost_cases import HEADER


CAPACITY = 1 << 20
WORD_HEADER = HEADER.replace('hepta.hia.program.v8', 'hepta.hia.program.v9')


def scalar_source():
    body, expected = Body(), bytearray()
    widths = {'u8': 8, 'u16': 16, 'u32': 32, 'u64': 64, 'usize': 64,
              'i8': 8, 'i16': 16, 'i32': 32, 'i64': 64, 'isize': 64}
    for typ, width in widths.items():
        signed = typ.startswith('i')
        low = -(1 << (width - 1)) if signed else 0
        high = (1 << (width - 1)) - 1 if signed else (1 << width) - 1
        for value in sorted({low, high, 0, 1, -1 if signed else high - 1}):
            literal = body.const(typ, value)
            bits = body.value('u64', 'int.cast', [literal], {'mode': 'wrap'})
            body.effect('buffer.store.u64.le', ['v1', body.const('usize', len(expected)), bits])
            expected += (value % (1 << 64)).to_bytes(8, 'little')
    for value in (False, True):
        literal = body.const('bool', value)
        bits = body.value('u64', 'select', [literal, body.const('u64', 1), body.const('u64', 0)])
        body.effect('buffer.store.u64.le', ['v1', body.const('usize', len(expected)), bits])
        expected += int(value).to_bytes(8, 'little')
    first, second = body.const('unit', None), body.const('unit', None)
    body.value('unit', 'select', [body.const('bool', True), first, second])
    bits = body.const('u64', 73)
    body.effect('buffer.store.u64.le', ['v1', body.const('usize', len(expected)), bits])
    expected += (73).to_bytes(8, 'little')
    result = body.const('u32', len(expected))
    return (WORD_HEADER + body.text() + f'  ret({result})\nend\n').encode(), bytes(expected)


def call_source():
    body = Body()
    actuals = [body.const('u64', 0x100000000 + index) for index in range(16)]
    result = body.value('u64', 'call', actuals, {'function': 'f2'})
    body.effect('buffer.store.u64.le', ['v1', body.const('usize', 0), result])
    done = body.const('u32', 8)
    source = WORD_HEADER + body.text() + f'  ret({done})\nend\n'
    params = ','.join(f'v{index}:u64' for index in range(16))
    add = Body(16)
    total = 'v0'
    for index in range(1, 16):
        total = add.value('u64', 'int.add.wrap', [total, f'v{index}'])
    source += (f'fn f1({params}) -> (u64) effects() entry(b0)\nblock b0({params})\n'
               + add.text() + f'  ret({total})\nend\n')
    source += (f'fn f2({params}) -> (u64) effects() entry(b0)\nblock b0({params})\n'
               + '  result:u64 = call(' + ','.join(f'v{i}' for i in range(16))
               + ') {"function":"f1"}\n  ret(result)\nend\n')
    return source.encode(), struct.pack('<Q', sum(0x100000000 + index for index in range(16)))


def shift_source():
    body, expected = Body(), bytearray()
    widths = {'u8': 8, 'u16': 16, 'u32': 32, 'u64': 64, 'usize': 64,
              'i8': 8, 'i16': 16, 'i32': 32, 'i64': 64, 'isize': 64}
    for typ, width in widths.items():
        signed = typ.startswith('i')
        high = (1 << (width - 1)) - 1 if signed else (1 << width) - 1
        values = (-1, -(1 << (width - 1)), high) if signed else (0, 1 << (width - 1), high)
        for value in values:
            for count in (0, 1, width - 1):
                for op in ('int.shl.checked', 'int.shr.checked'):
                    shifted = body.value(typ, op, [body.const(typ, value), body.const(typ, count)])
                    bits = body.value('u64', 'int.cast', [shifted], {'mode': 'wrap'})
                    body.effect('buffer.store.u64.le', ['v1', body.const('usize', len(expected)), bits])
                    result = (value << count if op == 'int.shl.checked' else value >> count) % (1 << width)
                    if signed and result >= 1 << (width - 1):
                        result -= 1 << width
                    expected += (result % (1 << 64)).to_bytes(8, 'little')
    done = body.const('u32', len(expected))
    return (WORD_HEADER + body.text() + f'  ret({done})\nend\n').encode(), bytes(expected)


def arithmetic_source():
    body, expected = Body(), bytearray()
    widths = {'u8': 8, 'u16': 16, 'u32': 32, 'u64': 64, 'usize': 64,
              'i8': 8, 'i16': 16, 'i32': 32, 'i64': 64, 'isize': 64}
    for typ, width in widths.items():
        signed = typ.startswith('i')
        low = -(1 << (width - 1)) if signed else 0
        high = (1 << (width - 1)) - 1 if signed else (1 << width) - 1
        for left, right in ((low, high), (high, high), (high, 1), (0, 1), (1, high)):
            lhs, rhs = body.const(typ, left), body.const(typ, right)
            for operation, result in (
                    ('int.add.wrap', left + right), ('int.sub.wrap', left - right),
                    ('int.mul.wrap', left * right), ('bit.and', left & right),
                    ('bit.or', left | right), ('bit.xor', left ^ right)):
                scalar = body.value(typ, operation, [lhs, rhs])
                bits = body.value('u64', 'int.cast', [scalar], {'mode': 'wrap'})
                body.effect('buffer.store.u64.le', ['v1', body.const('usize', len(expected)), bits])
                result %= 1 << width
                if signed and result >= 1 << (width - 1):
                    result -= 1 << width
                expected += (result % (1 << 64)).to_bytes(8, 'little')
    done = body.const('u32', len(expected))
    return (WORD_HEADER + body.text() + f'  ret({done})\nend\n').encode(), bytes(expected)


def branch_source():
    body = Body()
    value = body.value('u8', 'buffer.load', ['v0', body.const('usize', 0)])
    argument = body.value('u64', 'int.cast', [value], {'mode': 'wrap'})
    result = body.value('u64', 'call', [argument], {'function': 'f1'})
    body.effect('buffer.store.u64.le', ['v1', body.const('usize', 0), result])
    done = body.const('u32', 8)
    source = WORD_HEADER + body.text() + f'  ret({done})\nend\n'
    source += '''fn f1(n:u64) -> (u64) effects() entry(start)
block left(a:u64,b:u64)
  difference:u64 = int.sub.wrap(a,b)
  ret(difference)
block right(c:u64,d:u64)
  other:u64 = int.sub.wrap(c,d)
  ret(other)
block start(n:u64)
  zero:u64 = const() {"value":0}
  small:u64 = const() {"value":17}
  large:u64 = const() {"value":8589934592}
  condition:bool = compare.eq(n,zero)
  branch condition left(large,small) right(small,large)
end
'''
    return source.encode()


def trap_sources():
    rows = [('divide', 'u32', 'int.div.checked', 1, 0),
            ('multiply', 'u32', 'int.mul.checked', 0xffffffff, 2)]
    for typ, width in (('u8', 8), ('u16', 16), ('u32', 32), ('u64', 64), ('usize', 64),
                       ('i8', 8), ('i16', 16), ('i32', 32), ('i64', 64), ('isize', 64)):
        for op in ('int.shl.checked', 'int.shr.checked'):
            rows.append((typ + '-' + op, typ, op, 1, width))
            if typ.startswith('i'):
                rows.append((typ + '-negative-' + op, typ, op, 1, -1))
    for name, typ, op, left, right in rows:
        body = Body()
        body.effect('buffer.store', ['v1', body.const('usize', 0), body.const('u8', 7)])
        body.value(typ, op, [body.const(typ, left), body.const(typ, right)])
        result = body.const('u32', 0)
        yield name, (HEADER + body.text() + f'  ret({result})\nend\n').encode()


def register_reuse_source():
    body = Body()
    byte = body.value('u8', 'buffer.load', ['v0', body.const('usize', 0)])
    value = body.value('u64', 'int.cast', [byte], {'mode': 'wrap'})
    first = body.value('u64', 'int.add.wrap', [value, body.const('u64', 9)])
    # A literal emits no machine instruction between this producer and use.
    body.const('u64', 77)
    step = body.value('u64', 'int.mul.wrap', [first, body.const('u64', 3)])
    # A zero-length memory operation still emits clobbering instructions.
    body.effect('buffer.fill_range', ['v1', body.const('usize', 0),
                                     body.const('usize', 0), body.const('u8', 99)])
    after = body.value('u64', 'int.add.wrap', [step, body.const('u64', 13)])
    body.lines.append(f'  _ = call({after}) {{"function":"clobber"}}\n')
    final = body.value('u64', 'int.add.wrap', [after, body.const('u64', 5)])
    body.effect('buffer.store.u64.le', ['v1', body.const('usize', 0), final])
    done = body.const('u32', 8)
    source = WORD_HEADER + body.text() + f'  ret({done})\nend\n'
    source += '''fn clobber(value:u64) -> () effects() entry(entry)
block entry(value:u64)
  mask:u64 = const() {"value":18446744073709551615}
  changed:u64 = bit.xor(value,mask)
  ret()
end
'''
    return source.encode()


def reference(source, payload=b'', capacity=8):
    program = assemble_program(source)
    machine = _Machine(program, 1_000_000, 16 << 20, None, 256)
    roots = [_Owner(-1, bytearray(payload)), _Owner(-2, bytearray(b'\xa5' * capacity)),
             _Owner(-3, bytearray(32))]
    views = [_View(roots[0], False), _View(roots[1], True), _View(roots[2], True)]
    try:
        values = machine.invoke(program.as_dict()['functions'][0], views)
    except HIAProgramTrap as error:
        return error.code, bytes(roots[1].data)
    return values[0], bytes(roots[1].data)


class LiteralCodegenSourceTests(unittest.TestCase):
    def test_independent_Core_references_cover_scalar_widths_calls_and_block_parameters(self):
        for source, expected in (scalar_source(), call_source(), shift_source(), arithmetic_source()):
            self.assertEqual(reference(source, capacity=len(expected)), (len(expected), expected))
        for value in (0, 1, 255):
            answer = 0x200000000 - 17 if value == 0 else (17 - 0x200000000) % (1 << 64)
            self.assertEqual(reference(branch_source(), bytes([value])), (8, struct.pack('<Q', answer)))
        for value in (0, 1, 7, 127, 255):
            self.assertEqual(reference(register_reuse_source(), bytes([value])),
                             (8, struct.pack('<Q', value * 3 + 45)))

    def test_independent_Core_keeps_unused_checked_traps_after_prior_store(self):
        for name, source in trap_sources():
            for capacity in (0, 1, 8):
                with self.subTest(case=name, capacity=capacity):
                    status, output = reference(source, capacity=capacity)
                    self.assertIsInstance(status, str)
                    self.assertEqual(output, (b'\x07' + b'\xa5' * (capacity - 1)) if capacity else b'')
                    if capacity == 0:
                        self.assertEqual(status, 'bounds')


NATIVE = platform.system() == 'Linux' and platform.machine().lower() in ('x86_64', 'amd64') and shutil.which('ld')


@unittest.skipUnless(NATIVE, 'Linux x86-64 native bootstrap required')
class LiteralCodegenNativeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from tools.qualify_hia_selfhost import build_seed, compile_stage, SOURCE
        # Independent program admission/semantics precede the first seed.
        for source, expected in (scalar_source(), call_source(), shift_source(), arithmetic_source()):
            assert reference(source, capacity=len(expected)) == (len(expected), expected)
        configured = os.environ.get('HEPTA_HIA_LITERAL_CODEGEN_EVIDENCE')
        cls.temporary = None
        if configured is not None:
            cls.directory = Path(configured)
            checkout = Path(__file__).resolve().parents[1]
            if (not cls.directory.is_absolute() or cls.directory.exists()
                    or checkout == cls.directory or checkout in cls.directory.parents
                    or any(path.is_symlink() for path in (cls.directory, *cls.directory.parents))):
                raise ValueError('literal evidence requires a fresh absolute directory outside the checkout')
            cls.directory.mkdir(parents=True, exist_ok=False)
        else:
            cls.temporary = tempfile.TemporaryDirectory(prefix='hia-literal-codegen-')
            cls.directory = Path(cls.temporary.name)
        seed, _ = build_seed(cls.directory)
        compiler = seed
        images = []
        for generation in (1, 2, 3):
            compiler, _ = compile_stage(cls.directory, f'B{generation}', compiler, SOURCE.read_bytes(),
                image_format='seed-shared' if generation == 1 else 'flat-x86-64')
            images.append(compiler.read_bytes())
        assert images[0] == images[1] == images[2]
        cls.compiler = compiler

    @classmethod
    def tearDownClass(cls):
        if cls.temporary is not None:
            cls.temporary.cleanup()

    def test_all_scalar_literal_widths_and_bit_patterns_match_independent_VM(self):
        from tools.qualify_hia_selfhost import compile_stage, invoke
        source, expected = scalar_source()
        image, _ = compile_stage(self.directory, 'scalars', self.compiler, source)
        actual, output = invoke(self.directory, 'scalars-observed', image, b'',
            capacity=len(expected), workspace_size=32)
        self.assertEqual((actual['status'], actual['core_u32'], output), ('returned', len(expected), expected))

    def test_all_sixteen_call_arguments_and_backward_callee_clear_literal_metadata(self):
        from tools.qualify_hia_selfhost import compile_stage, invoke
        source, expected = call_source()
        image, _ = compile_stage(self.directory, 'calls', self.compiler, source)
        actual, output = invoke(self.directory, 'calls-observed', image, b'', capacity=8, workspace_size=32)
        self.assertEqual((actual['status'], actual['core_u32'], output), ('returned', 8, expected))

    def test_valid_immediate_shift_counts_keep_all_signed_and_unsigned_widths(self):
        from tools.qualify_hia_selfhost import compile_stage, invoke
        source, expected = shift_source()
        image, _ = compile_stage(self.directory, 'literal-shifts', self.compiler, source)
        actual, output = invoke(self.directory, 'literal-shifts-observed', image, b'',
            capacity=len(expected), workspace_size=32)
        self.assertEqual((actual['status'], actual['core_u32'], output), ('returned', len(expected), expected))

    def test_wrap_arithmetic_and_logic_preserve_full_width_results_after_cast(self):
        from tools.qualify_hia_selfhost import compile_stage, invoke
        source, expected = arithmetic_source()
        image, _ = compile_stage(self.directory, 'wrap-arithmetic', self.compiler, source)
        actual, output = invoke(self.directory, 'wrap-arithmetic-observed', image, b'',
            capacity=len(expected), workspace_size=32)
        self.assertEqual((actual['status'], actual['core_u32'], output), ('returned', len(expected), expected))

    def test_entry_last_branches_preserve_parallel_edge_arguments(self):
        from tools.qualify_hia_selfhost import compile_stage, invoke
        source = branch_source()
        image, _ = compile_stage(self.directory, 'branches', self.compiler, source)
        for value in (0, 1, 255):
            expected = reference(source, bytes([value]))
            actual, output = invoke(self.directory, 'branch-' + str(value), image, bytes([value]),
                capacity=8, workspace_size=32)
            self.assertEqual(actual['status'], 'returned')
            self.assertEqual((actual['core_u32'], output), expected)

    def test_unused_checked_operations_really_trap_after_prior_writes(self):
        from tools.qualify_hia_selfhost import compile_stage, invoke
        for name, source in trap_sources():
            image, _ = compile_stage(self.directory, name, self.compiler, source)
            for capacity in (0, 1, 8):
                with self.subTest(case=name, capacity=capacity):
                    _, expected = reference(source, capacity=capacity)
                    actual, output = invoke(self.directory, name + '-' + str(capacity), image, b'',
                        capacity=capacity, workspace_size=32, observe_trap_writes=True)
                    self.assertEqual((actual['status'], actual['returncode']), ('child_failed', -signal.SIGILL))
                    self.assertEqual(output, expected)

    def test_register_reuse_keeps_prior_values_across_memory_operations_and_calls(self):
        from tools.qualify_hia_selfhost import compile_stage, invoke
        source = register_reuse_source()
        image, _ = compile_stage(self.directory, 'register-reuse', self.compiler, source)
        for value in (0, 1, 7, 127, 255):
            expected = reference(source, bytes([value]))
            actual, output = invoke(self.directory, 'register-reuse-' + str(value), image,
                bytes([value]), capacity=8, workspace_size=32)
            self.assertEqual(actual['status'], 'returned')
            self.assertEqual((actual['core_u32'], output), expected)

    def test_reused_workspace_is_private_per_function_and_stays_inside_guards(self):
        from hepta.hia_json_preflight_native import NativeHiaJsonImage
        from tools.qualify_hia_selfhost import invoke
        raw = self.compiler.read_bytes()
        compiler = NativeHiaJsonImage(raw, sha256(raw).hexdigest())
        before, after = b'\x93' * 16, b'\x5c' * 16
        workspace = ctypes.create_string_buffer(before + b'\xe7' * CAPACITY + after, CAPACITY + 32)
        for index, (source, expected) in enumerate((scalar_source(), call_source(), scalar_source())):
            output = ctypes.create_string_buffer(before + b'\xa5' * CAPACITY + after, CAPACITY + 32)
            payload = ctypes.create_string_buffer(source)
            size = compiler._entry(payload, len(source), ctypes.addressof(output) + 16, CAPACITY,
                ctypes.addressof(workspace) + 16, CAPACITY)
            self.assertGreater(size, 0)
            self.assertLessEqual(size, CAPACITY)
            self.assertEqual(payload.raw[:len(source)], source)
            self.assertEqual(workspace.raw[:16] + workspace.raw[-16:], before + after)
            self.assertEqual(output.raw[:16] + output.raw[-16:], before + after)
            image = self.directory / f'reused-{index}.image.bin'
            image.write_bytes(output.raw[16:16 + size])
            actual, observed = invoke(self.directory, f'reused-{index}-observed', image, b'',
                capacity=len(expected), workspace_size=32)
            self.assertEqual((actual['status'], actual['core_u32'], observed), ('returned', len(expected), expected))

    def test_short_workspace_and_invalid_literals_never_publish_output(self):
        from tools.qualify_hia_selfhost import INVALID, NO_SPACE, invoke
        source = (HEADER + '  answer:u32 = const() {"value":1}\n  ret(answer)\nend\n').encode()
        for size in (0, 1022128, 1040559, CAPACITY - 1):
            actual, output = invoke(self.directory, f'short-workspace-{size}', self.compiler, source,
                capacity=4096, workspace_size=size, workspace_fill=0xe7)
            self.assertEqual((actual['status'], actual['core_u32']), ('returned', NO_SPACE))
            self.assertEqual(output, b'\xa5' * 4096)
        invalids = (
            source.replace(b'u32 = const() {"value":1}', b'u32 = const() {"value":4294967296}'),
            source.replace(b'u32 = const() {"value":1}', b'u32 = const() {"value":-1}'),
            source.replace(b'ret(answer)', b'ret(v18446744073709551615)'),
            source.replace(b'const()', b'const(v0)'),
        )
        for index, invalid in enumerate(invalids):
            with self.subTest(invalid=index):
                with self.assertRaises((HIAProgramRejected, ValueError)):
                    assemble_program(invalid)
                actual, output = invoke(self.directory, f'invalid-literal-{index}', self.compiler, invalid,
                    capacity=4096, workspace_fill=0xe7)
                self.assertEqual((actual['status'], actual['core_u32']), ('returned', INVALID))
                self.assertEqual(output, b'\xa5' * 4096)


if __name__ == '__main__':
    unittest.main()
