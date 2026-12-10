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
from contextlib import redirect_stderr, redirect_stdout
from hashlib import sha256
import io
import json
import os
from pathlib import Path
import struct
import subprocess
import time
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


class CompletePublicOwnerAPITests(unittest.TestCase):
    """Execute an explicitly selected complete product and the default selector.

    A patched package selector is labelled as such: it proves routing and byte
    transport, without granting an installed matching-source qualification.
    """
    @classmethod
    def setUpClass(cls):
        from hepta.hia_public_selfhost_native import NativePublicOwner
        # Import fixture authors before semantic-entry guards are installed.
        # Otherwise a lazy module-level `from ... import verify_program` can
        # retain the temporary mock after the guarded native call has ended.
        import hepta.hia_agent_assembly
        import hepta.hia_program_native
        cls.manifest = Path(os.environ['HIA_PUBLIC_OWNER_MANIFEST']).absolute()
        cls.pin = sha256(cls.manifest.read_bytes()).hexdigest()
        cls.selected = NativePublicOwner(cls.manifest, cls.pin)
        cls.output = Path(os.environ['HIA_PUBLIC_OWNER_API_EVIDENCE']).absolute()
        cls.output.mkdir(mode=0o700)
        cls.records, cls.serial = [], 0

    @classmethod
    def tearDownClass(cls):
        cls.selected.check()
        (cls.output / 'observations.json').write_text(json.dumps({
            'schema': 'hepta.hia.complete-public-api-controls.v1',
            'component_only': True, 'matching_source_cold_qualified': False,
            'installed_default_public_owner_qualified': False,
            'manifest_sha256': cls.pin, 'controls': cls.records,
        }, sort_keys=True, indent=2) + '\n')

    def path(self, name):
        type(self).serial += 1
        return self.output / (str(self.serial).zfill(3) + '-' + name)

    def guards(self):
        stack = ExitStack()
        for name in ('hepta.hia_program.verify_program', 'hepta.hia_program._decode',
                'hepta.hia_agent_assembly.assemble_program',
                'hepta.hia_nominal_program_native.lower_nominal',
                'hepta.hia_nominal_program_native.admit_source',
                'hepta.hia_program_native.build_program_machine'):
            stack.enter_context(patch(name, side_effect=AssertionError('host semantics entered: ' + name)))
        return stack

    def build(self, raw, name, *, selected=True):
        from hepta.hia_program_selfhost import build_program_selfhost
        target = self.path(name + '.o')
        options = {'manifest': self.manifest, 'manifest_sha256': self.pin} if selected else {}
        with self.guards():
            report = build_program_selfhost(raw, target, **options)
        self.assertEqual(report['profile'], self.selected.value['profile'])
        self.assertEqual(report['native_owner']['raw_sha256'], sha256(raw).hexdigest())
        self.assertEqual(report['artifact_sha256'], sha256(target.read_bytes()).hexdigest())
        closure = report['capture']['process_owner']
        self.assertTrue(closure['complete'] and closure['observed_echild'] and closure['settings_restored'])
        self.assertFalse(closure['live_children_killed'] or closure['errors'])
        self.assertTrue(report['claims']['complete_native_continuation_owner'])
        self.assertFalse(report['claims']['whole_native_delivery_qualified'])
        self.records.append({'name': name, 'report': report})
        return report, target

    def test_primitive_nominal_and_assembly_use_one_native_process_owner(self):
        from tests.test_hia_program_composite import scalar_task_program
        from hepta.hia_agent_assembly import render_assembly
        sources = (wire(document(9)), wire(scalar_task_program()),
            b'\r\n \t' + render_assembly(document(6)).encode().replace(b'\n', b'\r\n'))
        for index, raw in enumerate(sources):
            report, _ = self.build(raw, 'complete-api-' + str(index))
            self.assertEqual(report['native_owner']['origin_profile'], (0, 1, 5)[index])

    def test_verified_program_requires_exact_nominal_core_pair(self):
        from hepta.hia_program import VerifiedProgram
        from hepta.hia_program_selfhost import build_program_selfhost
        from tests.test_hia_program_composite import scalar_task_program
        source = wire(scalar_task_program())
        packet = self.selected.packet(source)
        verified = VerifiedProgram(packet['canonical'], source)
        target = self.path('verified-pair.o')
        with self.guards():
            report = build_program_selfhost(verified, target, manifest=self.manifest, manifest_sha256=self.pin)
        self.assertEqual(report['input_sha256'], sha256(source).hexdigest())
        bad = VerifiedProgram(packet['canonical'] + b' ', source)
        rejected = self.path('changed-pair.o')
        with self.guards(), self.assertRaises(HIAProgramRejected) as caught:
            build_program_selfhost(bad, rejected, manifest=self.manifest, manifest_sha256=self.pin)
        self.assertEqual(caught.exception.code, 'E_HIA_CORE')
        self.assertFalse(rejected.exists())
        self.records.append({'name': 'exact-VerifiedProgram-pair', 'accepted': report,
            'changed_core_code': caught.exception.code, 'changed_core_not_published': True})

    def test_native_diagnostics_publish_no_object(self):
        from hepta.hia_program_selfhost import build_program_selfhost
        from tests.test_hia_program_composite import scalar_task_program
        bad = scalar_task_program()
        bad['functions'][0]['blocks'][0]['term']['values'] = ['missing']
        for index, raw in enumerate((b'{', wire(bad), b'hia-asm.v99\n')):
            target = self.path('diagnostic-' + str(index) + '.o')
            with self.guards(), self.assertRaises(HIAProgramRejected) as caught:
                build_program_selfhost(raw, target, manifest=self.manifest, manifest_sha256=self.pin)
            self.assertFalse(target.exists())
            self.assertTrue(caught.exception.capture['process_owner']['observed_echild'])
            self.records.append({'name': 'diagnostic-' + str(index), 'code': caught.exception.code,
                'message': str(caught.exception), 'capture': caught.exception.capture,
                'output_absent': True})

    def test_default_selector_uses_complete_product_and_missing_selection_fails_closed(self):
        from hepta.hia_public_selfhost_native import NativePublicOwner
        from hepta.hia_program_selfhost import SelfhostBuildRejected, build_program_selfhost
        with patch.object(NativePublicOwner, 'package', return_value=self.selected) as select:
            self.build(wire(document(1)), 'default-package-selector', selected=False)
            select.assert_called_once_with()
        target = self.path('missing-package.o')
        error = SelfhostBuildRejected('E_HIA_SELFHOST_NATIVE_OWNER', 'selected complete product is absent')
        with patch.object(NativePublicOwner, 'package', side_effect=error), self.guards(), \
                self.assertRaises(SelfhostBuildRejected) as caught:
            build_program_selfhost(wire(document(1)), target)
        self.assertIs(caught.exception, error)
        self.assertFalse(target.exists())
        self.records.append({'name': 'default-selection-no-fallback',
            'package_factory_control': True, 'installed_package_qualification': False,
            'error_code': caught.exception.code, 'output_absent': True})

    def test_explicit_and_default_hosted_native_cli_keep_raw_bytes(self):
        from hepta import cli
        from hepta.hia_public_selfhost_native import NativePublicOwner
        from hepta.hia_agent_assembly import render_assembly
        raw = b'\r\n\t' + render_assembly(document(9)).encode().replace(b'\n', b'\r\n')
        source = self.path('cli.hepta')
        source.write_bytes(raw)
        for native in (False, True):
            for explicit in (False, True):
                target = self.path('cli.o')
                args = ['build', str(source), '-o', str(target)]
                if explicit:
                    args += ['--backend', 'selfhost', '--selfhost-manifest', str(self.manifest),
                        '--selfhost-manifest-sha256', self.pin]
                env = {name: value for name, value in os.environ.items() if name != 'HEPTA_HIA_CLI_MANIFEST'}
                if native:
                    env['HEPTA_HIA_CLI_MANIFEST'] = os.environ['HIA_PUBLIC_OWNER_CLI_MANIFEST']
                output, errors = io.StringIO(), io.StringIO()
                with patch.dict(os.environ, env, clear=True), self.guards(), \
                        patch.object(NativePublicOwner, 'package', return_value=self.selected) as select, \
                        redirect_stdout(output), redirect_stderr(errors):
                    status = cli.hia_main(args)
                self.assertEqual((status, errors.getvalue()), (0, ''))
                report = json.loads(output.getvalue())
                self.assertEqual(report['native_owner']['raw_sha256'], sha256(raw).hexdigest())
                self.assertEqual(report['profile'], self.selected.value['profile'])
                self.assertEqual(select.call_count, 0 if explicit else 1)
                self.records.append({'name': 'CLI-raw-default-and-explicit', 'native_control_selected': native,
                    'explicit_product': explicit, 'package_factory_control': not explicit,
                    'standalone_native_dispatcher_qualified': False, 'report': report})

    def test_deadline_failure_closes_actual_child_tree(self):
        from hepta.hia_public_selfhost_native import _run_complete
        from hepta.hia_program_selfhost import SelfhostBuildRejected
        before = time.monotonic()
        with self.assertRaises(SelfhostBuildRejected) as caught:
            _run_complete(self.selected, wire(document(9)), before + 0.001)
        self.assertEqual(caught.exception.code, 'E_HIA_SELFHOST_TIMEOUT')
        closure = caught.exception.capture['process_owner']
        self.assertTrue(closure['complete'] and closure['observed_echild'] and closure['settings_restored'])
        self.assertFalse(closure['remaining_direct_children'] or closure['errors'])
        self.assertLess(time.monotonic() - before, 3.5)
        self.records.append({'name': 'actual-deadline-child-custody', 'capture': caught.exception.capture})

    def test_output_and_selection_guards_cannot_publish(self):
        from hepta.hia_program_selfhost import SelfhostBuildRejected, build_program_selfhost
        occupied = self.path('occupied.o')
        occupied.write_bytes(b'keep original bytes')
        with self.assertRaises(SelfhostBuildRejected) as caught:
            build_program_selfhost(wire(document()), occupied, manifest=self.manifest, manifest_sha256=self.pin)
        self.assertEqual(caught.exception.code, 'E_HIA_SELFHOST_OUTPUT')
        self.assertEqual(occupied.read_bytes(), b'keep original bytes')
        for index, options in enumerate(({'manifest': self.manifest},
                {'manifest': self.manifest, 'manifest_sha256': '0' * 64},
                {'manifest': self.manifest, 'manifest_sha256': self.pin, 'timeout_seconds': 0})):
            target = self.path('bad-selection-' + str(index) + '.o')
            with self.assertRaises(SelfhostBuildRejected):
                build_program_selfhost(wire(document()), target, **options)
            self.assertFalse(target.exists())
        self.records.append({'name': 'output-and-selection-guards', 'existing_bytes_preserved': True,
            'refusals': 4, 'new_outputs_absent': True})

    def test_wheel_product_constructor_executes_HIA_and_reproduces_complete_bytes(self):
        from hepta import hia_public_selfhost_native as owner
        from hepta.hia_json_preflight_native import _source_resource_path
        from tools.generate_hia_public_selfhost_owner_release import construct_product
        source_bytes = {name: _source_resource_path(name).read_bytes() for name in owner.SOURCE_FILES}
        _digest, adapter_bytes, _holes = owner._binding(source_bytes[owner.PACKER], source_bytes[owner.ADAPTER])
        at, parts = 176 + adapter_bytes, {}
        for name in ('owner', 'public', 'nominal'):
            n = self.selected.value['components'][name]['bytes']
            parts[name] = self.selected.executable[at:at + n]
            at += n
        images = {owner.OWNER: parts['owner']}
        public = json.loads(source_bytes[owner.PUBLIC_METADATA])
        at = len(bytes.fromhex(public['prefix_hex']))
        for name, path in zip(('admission', 'frontend', 'compiler'),
                ('examples/hia_bootstrap/core_admission.hepta',
                 'examples/hia_bootstrap/core_public_json_frontend.hepta',
                 'examples/hia_bootstrap/selfhost.hepta'), strict=True):
            n = self.selected.value['public_components'][name]['bytes']
            images[path] = parts['public'][at:at + n]
            at += n
        component = Path(os.environ['HIA_PUBLIC_OWNER_PACKAGE_COMPONENT'])
        for role, path in (('packer', owner.PACKER), ('low-D-packer', owner.PUBLIC_PACKER)):
            raw = (component / (role + '.image.bin')).read_bytes()
            receipt = json.loads((component / 'RESULT.json').read_bytes())['receipts'][role]
            self.assertEqual(sha256(raw).hexdigest(), receipt['produced_sha256'])
            self.assertEqual(sha256(source_bytes[path]).hexdigest(), receipt['source_sha256'])
            images[path] = raw
        compiler = images['examples/hia_bootstrap/selfhost.hepta']
        executable, manifest, placement = construct_product(
            images, source_bytes, parts['nominal'], compiler, None)
        self.assertEqual(executable, self.selected.executable)
        self.assertEqual(manifest, self.manifest.read_bytes())
        self.assertTrue(placement['compiler_contract_equal'])
        with self.assertRaises(ValueError):
            construct_product(images, source_bytes, parts['nominal'], compiler + b'\0', None)
        with self.assertRaises(ValueError):
            construct_product(images, {name: raw for name, raw in source_bytes.items() if name != owner.PUBLIC_PACKER},
                parts['nominal'], compiler, None)
        self.records.append({'name': 'compatibility-wheel-native-product-construction',
            'native_elf_sha256': sha256(executable).hexdigest(),
            'native_manifest_sha256': sha256(manifest).hexdigest(),
            'reproduced_complete_bytes': True, 'cold_report_sha256': None,
            'matching_source_cold_qualified': False, 'installed_qualified': False})


if __name__ == '__main__':
    unittest.main()
