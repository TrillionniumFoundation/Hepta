"""Independent assembler byte witnesses for ordinary integer SIMD operands."""
from pathlib import Path
from collections import Counter
import ctypes
import shutil
import struct
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from hepta.hia_machine_x64 import Code, MachineEncodingError
from hepta.hia_simd_x64 import SSE2


def exercise_simd(simd, registers=range(16), counts=(0, 1, 7, 31, 32, 63)):
    assembly = ['.intel_syntax noprefix', '.text']
    gprs = ('rax', 'rcx', 'rdx', 'rbx', 'rsp', 'rbp', 'rsi', 'rdi',
            'r8', 'r9', 'r10', 'r11', 'r12', 'r13', 'r14', 'r15')
    for left in registers:
        simd.ones(left)
        assembly.append(f'pcmpeqd xmm{left}, xmm{left}')
        simd.high_to_low(left)
        assembly.append(f'psrldq xmm{left}, 8')
        for count in counts:
            for action, mnemonic in (('shr', 'psrlq'), ('shl', 'psllq')):
                simd.shift(action, left, count)
                assembly.append(f'{mnemonic} xmm{left}, {count}')
        for right in registers:
            simd.from_gpr(left, gprs[right])
            assembly.append(f'movq xmm{left}, {gprs[right]}')
            simd.to_gpr(gprs[right], left)
            assembly.append(f'movq {gprs[right]}, xmm{left}')
            simd.move(left, right)
            assembly.append(f'movdqa xmm{left}, xmm{right}')
            simd.pack_low(left, right)
            assembly.append(f'punpcklqdq xmm{left}, xmm{right}')
            for action, mnemonic in (('add', 'paddq'), ('sub', 'psubq'),
                                     ('and', 'pand'), ('or', 'por'), ('xor', 'pxor')):
                simd.binary(action, left, right)
                assembly.append(f'{mnemonic} xmm{left}, xmm{right}')
    return assembly


def refused_packets():
    from hepta.hia_machine_encoding_native import MAGIC, COMMAND_IDS
    for command, fields in (
            ('simd_rr', {'r': 16}), ('simd_rr', {'m': 16}),
            ('simd_rr', {'value': 1}), ('simd_rr', {'auxiliary': 10}),
            ('simd_rr', {'mode': 1}), ('simd_rr', {'offset': 1}),
            ('simd_rr', {'auxiliary': 9, 'm': 1}),
            ('simd_shift', {'r': 16}), ('simd_shift', {'m': 1}),
            ('simd_shift', {'value': 64}), ('simd_shift', {'value': (1 << 64) - 1}),
            ('simd_shift', {'auxiliary': 3}), ('simd_shift', {'mode': 1}),
            ('simd_shift', {'offset': 1}), ('simd_shift', {'auxiliary': 2, 'value': 7})):
        values = dict(r=0, m=0, value=0, auxiliary=0, mode=0, offset=0)
        values.update(fields)
        yield struct.pack('<8Q', MAGIC, COMMAND_IDS[command], *values.values())
    yield struct.pack('<8Q', MAGIC, 40, 0, 0, 0, 0, 0, 0)


def check_refused(test, owner):
    for packet in refused_packets():
        source = ctypes.create_string_buffer(packet, 64)
        output = ctypes.create_string_buffer(b'\xa5' * 80, 80)
        workspace = ctypes.create_string_buffer(b'\x5a' * 8, 8)
        status = owner._entry(source, 64, output, 80, workspace, 8)
        test.assertEqual(status, 0xfffffffd)
        test.assertEqual(source.raw, packet)
        test.assertEqual(output.raw, b'\xa5' * 80)
        test.assertEqual(workspace.raw, b'\x5a' * 8)


class SIMDEncodingTests(unittest.TestCase):
    def test_complete_register_banks_and_shift_boundaries_match_assembler(self):
        code = Code()
        assembly = exercise_simd(SSE2(code))
        self.assertEqual(len(assembly) - 2, 2528)
        self.assertIsNotNone(shutil.which('as'))
        self.assertIsNotNone(shutil.which('objcopy'))
        with tempfile.TemporaryDirectory(prefix='hia-sse2-encoding-') as tmp:
            root = Path(tmp)
            (root / 'source.s').write_text('\n'.join(assembly)+'\n')
            subprocess.run(['as', '--64', str(root / 'source.s'), '-o', str(root / 'witness.o')],
                           check=True, capture_output=True, timeout=30)
            subprocess.run(['objcopy', '-O', 'binary', '--only-section=.text',
                            str(root / 'witness.o'), str(root / 'witness.bin')],
                           check=True, capture_output=True, timeout=30)
            self.assertEqual(bytes(code.data), (root / 'witness.bin').read_bytes())

    def test_invalid_operands_cannot_publish_a_partial_instruction(self):
        code = Code()
        simd = SSE2(code)
        calls = [lambda value=value: simd.move(value, 0) for value in (None, False, -1, 16, 'xmm0', [])]
        calls += [lambda value=value: simd.shift('shr', 0, value) for value in (-1, 64, True, 1.0)]
        calls += [lambda: simd.from_gpr(0, 'xmm1'), lambda: simd.to_gpr('unknown', 0),
                  lambda: simd.binary([], 0, 1), lambda: simd.shift('sar', 0, 1)]
        for call in calls:
            with self.assertRaises(MachineEncodingError):
                call()
            self.assertEqual(code.data, b'')

    def test_an_unreviewed_byte_owner_cannot_inherit_hosted_simd_encoding(self):
        class OtherOwner(Code):
            pass
        code = OtherOwner()
        with self.assertRaisesRegex(MachineEncodingError, 'ordinary byte owner'):
            SSE2(code)
        self.assertEqual(code.data, b'')

    def test_appended_packets_match_independent_Core_and_refuse_before_mutation(self):
        from hepta.hia_agent_assembly import assemble_program
        from hepta.hia_machine_encoding_native import SOURCE, NativeMachineEncoding, selected_code_class, SIMD_COMMANDS
        from hepta.hia_program_runtime import _Machine, _Owner, _View
        program = assemble_program(SOURCE.read_bytes())
        function = program.as_dict()['functions'][0]
        def entry(source, size, output, output_size, workspace, workspace_size):
            owners = [_Owner(-1, bytearray(ctypes.string_at(source, size))),
                      _Owner(-2, bytearray(ctypes.string_at(output, output_size))),
                      _Owner(-3, bytearray(ctypes.string_at(workspace, workspace_size)))]
            machine = _Machine(program, 4_000_000, 1 << 20, None, 128)
            result = machine.invoke(function, [_View(owners[0], False), _View(owners[1], True),
                                               _View(owners[2], True)])[0]
            self.assertEqual(bytes(owners[0].data), ctypes.string_at(source, size))
            ctypes.memmove(output, bytes(owners[1].data), output_size)
            ctypes.memmove(workspace, bytes(owners[2].data), workspace_size)
            return result
        owner = NativeMachineEncoding.__new__(NativeMachineEncoding)
        owner._entry, owner.calls = entry, Counter()
        code, wanted = selected_code_class(owner)(), Code()
        exercise_simd(SSE2(wanted), (0, 7, 8, 15), (0, 63))
        with patch.object(SSE2, '_hosted_rr', side_effect=AssertionError('hosted SIMD bytes')), \
                patch.object(SSE2, '_hosted_shift', side_effect=AssertionError('hosted SIMD bytes')):
            exercise_simd(SSE2(code), (0, 7, 8, 15), (0, 63))
        self.assertEqual(code.data, wanted.data)
        self.assertEqual(set(owner.calls), set(SIMD_COMMANDS))
        check_refused(self, owner)
        # A factory cache eviction must neither lose the admitted exact class
        # nor turn a foreign subclass into a selected owner.
        for index in range(4):
            selected_code_class(object())
        self.assertIs(SSE2(code).native, owner)
        class OtherOwner(type(code)):
            pass
        with self.assertRaises(MachineEncodingError):
            SSE2(OtherOwner())
