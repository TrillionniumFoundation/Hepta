"""Execute the complete native owner; no cold/default-install claim is issued.

HIA_PUBLIC_OWNER_BINARY, HIA_PUBLIC_OWNER_COMPONENT and
HIA_PUBLIC_OWNER_EVIDENCE select actual immutable products and a new evidence
directory. Every request goes directly to the ELF; Python only makes fixtures
and checks the returned finite packet. The API class has separate selectors.
"""
from __future__ import annotations

from contextlib import ExitStack
import copy
import ctypes
from hashlib import sha256
import json
import os
from pathlib import Path
import struct
import subprocess
import unittest
from unittest.mock import patch

from hepta.hia_public_selfhost_native import decode_complete_packet
from hepta.hia_program import HIAProgramRejected
from tests.test_hia_primitive_program_selfhost import document, function, const, wire


class CompletePublicOwnerNativeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.binary = Path(os.environ['HIA_PUBLIC_OWNER_BINARY']).resolve(strict=True)
        cls.component = Path(os.environ['HIA_PUBLIC_OWNER_COMPONENT']).resolve(strict=True)
        cls.output = Path(os.environ['HIA_PUBLIC_OWNER_EVIDENCE']).absolute()
        cls.output.mkdir(mode=0o700)
        cls.binary_bytes = cls.binary.read_bytes()
        cls.public = Path(os.environ['HIA_PUBLIC_OWNER_LOW_D']).resolve(strict=True)
        cls.nominal = Path(os.environ['HIA_PUBLIC_OWNER_E']).resolve(strict=True)
        cls.captured = {path: path.read_bytes() for path in (cls.binary, cls.public, cls.nominal,
            cls.component / 'owner.image.bin', cls.component / 'packer.image.bin')}
        cls.records, cls.serial = [], 0
        if not 176 < len(cls.binary_bytes) <= 8 << 20:
            raise ValueError('actual complete owner exceeds the original sealed product ceiling')
        from hepta.hia_json_preflight_native import NativeHiaJsonImage
        raw = cls.captured[cls.component / 'owner.image.bin']
        cls.policy = NativeHiaJsonImage(raw, sha256(raw).hexdigest())
        cls.bindings = cls.binary_bytes[-128:]

    @classmethod
    def tearDownClass(cls):
        unchanged = all(path.read_bytes() == raw for path, raw in cls.captured.items())
        report = {'schema': 'hepta.hia.public-complete-owner-native-controls.v1',
            'component_only': True, 'matching_source_cold_qualified': False,
            'installed_default_public_owner_qualified': False,
            'executable_bytes': len(cls.binary_bytes), 'executable_sha256': sha256(cls.binary_bytes).hexdigest(),
            'products_unchanged': unchanged, 'controls': cls.records}
        (cls.output / 'observations.json').write_text(json.dumps(report, sort_keys=True, indent=2) + '\n')
        if not unchanged:
            raise AssertionError('native public component changed during actual requests')

    def invoke(self, raw, label, *, binary=None, alias=None, trace=False):
        type(self).serial += 1
        stem = self.output / (str(self.serial).zfill(3) + '-' + label)
        binary = self.binary if binary is None else binary
        command = [str(binary)]
        if trace:
            command = ['/usr/bin/strace', '-f', '-o', str(stem.with_suffix('.trace')),
                '-e', 'trace=execve,execveat', *command]
        result = subprocess.run(command if alias is None else [alias],
            executable=str(binary) if alias is not None else None, input=raw,
            capture_output=True, cwd=self.output, env={'PATH': '', 'LANG': 'C'}, timeout=33)
        for name, value in (('input', raw), ('stdout', result.stdout), ('stderr', result.stderr)):
            stem.with_suffix('.' + name).write_bytes(value)
        self.records.append({'name': label, 'executable_sha256': sha256(self.captured[binary]).hexdigest(),
            'input_bytes': len(raw), 'input_sha256': sha256(raw).hexdigest(), 'returncode': result.returncode,
            'stdout_bytes': len(result.stdout), 'stdout_sha256': sha256(result.stdout).hexdigest(),
            'stderr_bytes': len(result.stderr), 'stderr_sha256': sha256(result.stderr).hexdigest(),
            'trace': str(stem.with_suffix('.trace')) if trace else None})
        return result

    def accepted(self, raw, label, *, trace=False):
        result = self.invoke(raw, label, trace=trace)
        self.assertEqual((result.returncode, result.stderr), (0, b''))
        packet = decode_complete_packet(result.stdout, {'returncode': result.returncode})
        self.assertEqual(packet['action'], 0)
        self.assertEqual(packet['native_owner']['raw_sha256'], sha256(raw).hexdigest())
        self.assertEqual(packet['native_owner']['raw_bytes'], len(raw))
        self.assertEqual(packet['native_owner']['compiler_sha256'], self.bindings[:32].hex())
        self.assertEqual(packet['native_owner']['contract_sha256'], self.bindings[32:64].hex())
        return result.stdout, packet

    def policy_call(self, raw, state):
        source = ctypes.create_string_buffer(raw, max(1, len(raw)))
        output = ctypes.create_string_buffer(18 << 20)
        result = self.policy._entry(source, len(raw), output, len(output), state, len(state))
        self.assertEqual(bytes(source.raw[:len(raw)]), raw)
        n = struct.unpack_from('<Q', state, 131088)[0]
        self.assertLessEqual(n, len(output))
        return result, bytes(output.raw[:n])

    def state(self, raw):
        state = ctypes.create_string_buffer(32 << 20)
        ctypes.memmove(ctypes.addressof(state) + 131200, self.bindings, 128)
        result, output = self.policy_call(raw, state)
        self.assertEqual((result, output), (1, raw))
        return state

    def test_all_original_primitive_versions_finish_in_native_owner(self):
        for version in range(1, 10):
            raw = json.dumps(document(version), indent=2).encode().replace(b'"schema"', b'"\\u0073chema"')
            completed, packet = self.accepted(raw, 'primitive-v' + str(version))
            low = self.invoke(raw, 'low-primitive-v' + str(version), binary=self.public)
            self.assertEqual((low.returncode, low.stderr, low.stdout), (0, b'', completed[:-224]))
            self.assertEqual(packet['profile'], version)
            self.assertEqual(packet['native_owner']['origin_profile'], 0)

    def test_nominal_v1_v4_continue_and_reverify_exact_core(self):
        from tests.test_hia_program_composite import scalar_task_program
        from tests.test_hia_partial_record import roundtrip_program
        from tests.test_hia_composite_returned_loans import pair_program
        sources = [scalar_task_program(), scalar_task_program(), roundtrip_program(), pair_program('read')]
        sources[1]['schema'] = 'hepta.hia.composite.v2'
        for index, source in enumerate(sources, 1):
            raw = wire(source)
            completed, packet = self.accepted(raw, 'nominal-v' + str(index), trace=index == 4)
            admitted = self.invoke(raw, 'E-nominal-v' + str(index), binary=self.nominal, alias='hia-admit-agent-json')
            self.assertEqual((admitted.returncode, admitted.stderr), (0, b''))
            magic, action, error, profile, original, core, a, b = struct.unpack_from('<8s7Q', admitted.stdout)
            self.assertEqual((magic, action, error, profile, a, b), (b'HIAVCF01', 0, 0, index, 0, 0))
            canonical = admitted.stdout[64:64 + original]
            lowered = admitted.stdout[64 + original:]
            self.assertEqual(len(lowered), core)
            low = self.invoke(lowered, 'D-Core-v' + str(index), binary=self.public)
            self.assertEqual((low.returncode, low.stderr, low.stdout), (0, b'', completed[:-224]))
            self.assertEqual(packet['canonical'], lowered)
            self.assertEqual(packet['native_owner']['original_sha256'], sha256(canonical).hexdigest())
            self.assertEqual(packet['native_owner']['source_sha256'], sha256(canonical).hexdigest())
            self.assertEqual(packet['native_owner']['nominal_profile'], index)
            if index == 4:
                trace = Path(self.records[-3]['trace']).read_text()
                self.assertEqual(trace.count('execve('), 1)
                self.assertEqual(trace.count('execveat('), 3)
                self.assertEqual(trace.count('AT_EMPTY_PATH'), 3)

    def test_explicit_hia_source_bytes_lf_crlf_and_u64_max(self):
        from hepta.hia_agent_assembly import render_assembly
        sources = [document(version) for version in range(6, 10)]
        sources.append(document(9, [function(returns=('u64',), operations=[const('answer', 'u64', (1 << 64) - 1)])]))
        for index, source in enumerate(sources):
            assembly = render_assembly(source).encode()
            if index % 2:
                assembly = b'\r\n \t' + assembly.replace(b'\n', b'\r\n')
            _complete, packet = self.accepted(assembly, 'assembly-' + str(index))
            low = self.invoke(wire(source), 'assembly-json-neighbor-' + str(index), binary=self.public)
            from hepta.hia_public_program_selfhost import decode_packet
            neighbor = decode_packet(low.stdout, {'returncode': low.returncode})
            self.assertEqual(packet['object'], neighbor['object'])
            self.assertEqual(packet['native_owner']['origin_profile'], 5)
            self.assertEqual(packet['native_owner']['nominal_profile'], 0)
            self.assertEqual(packet['native_owner']['original_sha256'], sha256(assembly).hexdigest())
            self.assertEqual(packet['native_owner']['source_sha256'], sha256(packet['canonical']).hexdigest())

    def test_original_D_refusal_packets_are_preserved_byte_for_byte(self):
        bad = document(1)
        bad['functions'][0]['blocks'][0]['term']['values'] = ['missing']
        for index, raw in enumerate((b'', b'{}', b'{', wire(bad), b'{"schema":"hepta.hia.program.v10"}')):
            low = self.invoke(raw, 'D-refusal-' + str(index), binary=self.public)
            self.assertEqual(low.returncode, 2)
            complete = self.invoke(raw, 'complete-D-refusal-' + str(index))
            self.assertEqual((complete.returncode, complete.stdout, complete.stderr), (low.returncode, low.stdout, low.stderr))

    def test_source_diagnostics_preserve_native_syntax_and_limit_codes(self):
        from hepta.hia_agent_assembly import render_assembly
        assembly = render_assembly(document(9)).encode()
        bads = (assembly.replace(b'hia-asm.v1', b'hia-asm.v99', 1),
            assembly + b'\nnot an instruction\n', assembly + b'\0', b'hia-asm.v1\n' + bytes(1 << 20))
        for index, raw in enumerate(bads):
            result = self.invoke(raw, 'assembly-refusal-' + str(index))
            self.assertEqual((result.returncode, result.stderr), (2, b''))
            with self.assertRaises(HIAProgramRejected) as caught:
                decode_complete_packet(result.stdout, {'returncode': result.returncode})
            expected = 'E_HIA_ASSEMBLY_LIMIT' if index == 3 else 'E_HIA_ASSEMBLY'
            self.assertEqual(caught.exception.code, expected)
            direct = self.invoke(raw, 'E-syntax-diagnostic-' + str(index), binary=self.nominal, alias='hia-verify-core-json')
            diagnostic = json.loads(direct.stdout)['diagnostics'][0]
            self.assertEqual(caught.exception.code, diagnostic['code'])
            self.assertEqual(str(caught.exception), expected + ': ' + diagnostic['message'])

    def test_nominal_semantic_diagnostic_is_owned_by_HIA(self):
        from tests.test_hia_program_composite import scalar_task_program
        source = scalar_task_program()
        source['functions'][0]['blocks'][0]['term']['values'] = ['missing']
        raw = wire(source)
        direct = self.invoke(raw, 'E-semantic-diagnostic', binary=self.nominal, alias='hia-verify-core-json')
        self.assertEqual(direct.returncode, 2)
        diagnostic = json.loads(direct.stdout)['diagnostics'][0]
        self.assertEqual((diagnostic['code'], diagnostic['phase']), ('E_DRIVER', 'driver'))
        result = self.invoke(raw, 'complete-nominal-semantic-refusal')
        self.assertEqual((result.returncode, result.stderr), (2, b''))
        with self.assertRaises(HIAProgramRejected) as caught:
            decode_complete_packet(result.stdout, {'returncode': 2})
        self.assertEqual(str(caught.exception), diagnostic['message'])

    def test_native_policy_refuses_changed_compiler_and_contract(self):
        raw = wire(document(1))
        for at in (131200, 131232, 131264, 131296):
            state = ctypes.create_string_buffer(32 << 20)
            changed = bytearray(self.bindings)
            changed[at - 131200] ^= 1
            ctypes.memmove(ctypes.addressof(state) + 131200, bytes(changed), 128)
            status, _ = self.policy_call(raw, state)
            self.assertEqual(status, 0xfffffffd)
            self.records.append({'native_policy_control': 'binding-byte-' + str(at), 'status': status})

    def test_native_policy_refuses_incomplete_or_forged_D_frames(self):
        raw = wire(document(1))
        low = self.invoke(raw, 'policy-primitive-reference', binary=self.public)
        variants = [low.stdout[:95], low.stdout + b'\0']
        for at, value in ((16, 1), (24, 10), (32, (8 << 20) + 1), (48, (1 << 20) + 1), (72, 1)):
            altered = bytearray(low.stdout)
            struct.pack_into('<Q', altered, at, value)
            variants.append(bytes(altered))
        for index, altered in enumerate(variants):
            state = self.state(raw)
            status, _ = self.policy_call(altered, state)
            self.assertEqual(status, 0xfffffffd)
            self.records.append({'native_policy_control': 'D-frame-' + str(index), 'status': status})

    def test_native_policy_refuses_nominal_original_and_final_core_changes(self):
        from tests.test_hia_program_composite import scalar_task_program
        raw = wire(scalar_task_program())
        low = self.invoke(raw, 'policy-D-nominal-reference', binary=self.public)
        original = low.stdout[96:]
        admitted = self.invoke(original, 'policy-E-reference', binary=self.nominal, alias='hia-admit-agent-json')
        state = self.state(raw)
        status, continuation = self.policy_call(low.stdout, state)
        self.assertEqual((status, continuation), (2, original))
        altered = bytearray(admitted.stdout)
        altered[64] ^= 1
        status, _ = self.policy_call(bytes(altered), state)
        self.assertEqual(status, 0xfffffffd)
        status, core = self.policy_call(admitted.stdout, state)
        self.assertEqual(status, 1)
        final = self.invoke(core, 'policy-D-core-reference', binary=self.public)
        changed = bytearray(final.stdout)
        changed[96] ^= 1
        status, _ = self.policy_call(bytes(changed), state)
        self.assertEqual(status, 0xfffffffd)
        status, completed = self.policy_call(final.stdout, state)
        self.assertEqual(status, 4)
        self.assertEqual(completed[:-224], final.stdout)
        self.records.append({'native_policy_control': 'original-and-Core-byte-equality', 'status': 'PASS'})


if __name__ == '__main__':
    unittest.main()
