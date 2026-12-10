"""Actual original public API controls for the independent D compiler.

Explicit current D/nominal manifests, B3, an actual built package and a new
evidence path are required.
No fixture issues a cold, default native wheel or whole delivery receipt.
"""
from __future__ import annotations

from contextlib import ExitStack, redirect_stderr, redirect_stdout
import copy
import ctypes
from hashlib import sha256
import importlib
import io
import json
import os
from pathlib import Path
import shutil
import struct
import subprocess
import sys
import time
import unittest
from unittest.mock import patch

from hepta import hia_program_selfhost as api
from hepta import hia_public_program_selfhost as public
from hepta.hia_json_preflight_native import NativeHiaJsonImage
from hepta.hia_program import VerifiedProgram, HIAProgramRejected, verify_program
from tests.test_hia_primitive_program_selfhost import (
    const, document, function, op, resource_witness, value, wire,
)

ROOT = Path(__file__).resolve().parents[1]


class PublicSelfhostSourceTests(unittest.TestCase):
    def test_sources_and_original_compiler_limits_are_exact(self):
        from hepta.hia_agent_assembly import render_assembly
        from tools.generate_hia_public_selfhost_frontend import document as frontend
        from tools.generate_hia_public_selfhost_cli import document as packer, template, SOURCE, METADATA
        self.assertEqual(render_assembly(frontend()).encode(),
            (ROOT / 'examples/hia_bootstrap/core_public_json_frontend.hepta').read_bytes())
        self.assertEqual(render_assembly(packer()).encode(), (ROOT / SOURCE).read_bytes())
        metadata = json.loads((ROOT / METADATA).read_bytes())
        prefix, calls = template()
        self.assertEqual((prefix.hex(), calls), (metadata['prefix_hex'], metadata['calls']))
        self.assertEqual([row['role'] for row in calls], ['frontend', 'admission', 'frontend', 'compiler'])
        self.assertEqual((metadata['compiler_function_limit'], metadata['compiler_block_limit'],
                          metadata['compiler_operation_limit']), (128, 1536, 8192))
        self.assertEqual(metadata['native_pack_window_limit'], 1 << 20)
        self.assertEqual(metadata['compiler_workspace'], 1 << 20)
        self.assertFalse(metadata['whole_cold_qualified'])


class PublicSelfhostNativeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        required = ('HIA_PUBLIC_COMPONENT_MANIFEST', 'HIA_PUBLIC_COMPONENT_COMPILER',
                    'HIA_PUBLIC_COMPONENT_NOMINAL', 'HIA_PUBLIC_COMPONENT_EVIDENCE',
                    'HIA_PUBLIC_COMPONENT_INSTALLED')
        if any(not os.environ.get(name) for name in required):
            raise ValueError('five explicit current component selections/evidence/package paths required')
        cls.manifest = Path(os.environ[required[0]]).absolute()
        cls.pin = sha256(cls.manifest.read_bytes()).hexdigest()
        cls.compiler = Path(os.environ[required[1]]).absolute()
        cls.nominal = Path(os.environ[required[2]]).absolute()
        cls.nominal_pin = sha256(cls.nominal.read_bytes()).hexdigest()
        cls.folder = Path(os.environ[required[3]]).absolute()
        cls.installed = Path(os.environ[required[4]]).absolute()
        if not (cls.installed / 'hepta/hia_public_program_selfhost.py').is_file():
            raise ValueError('actual built public selfhost package required')
        cls.folder.mkdir(mode=0o700)
        cls.selected = public.NativePublicCompiler(cls.manifest, cls.pin)
        cls.records, cls.serial = [], 0
        from tools.qualify_hia_selfhost import compile_stage, invoke
        cls.linker_path, cls.linker_receipt = compile_stage(cls.folder, 'native-shared-linker', cls.compiler,
            (ROOT / 'examples/hia_bootstrap/elf_shared_linker.hepta').read_bytes())
        cls.linker_raw = cls.linker_path.read_bytes()
        cls.linker = NativeHiaJsonImage(cls.linker_raw, sha256(cls.linker_raw).hexdigest())
        cls.legacy = cls.folder / 'legacy'
        cls.legacy.mkdir()
        front, front_receipt = compile_stage(cls.legacy, 'frontend', cls.compiler,
            (ROOT / 'examples/hia_bootstrap/core_json_frontend.hepta').read_bytes())
        packer, pack_receipt = compile_stage(cls.legacy, 'packer', cls.compiler,
            (ROOT / 'examples/hia_bootstrap/core_json_cli_packer.hepta').read_bytes())
        from tools.generate_hia_core_json_cli import MAGIC
        frame = struct.pack('<4Q', MAGIC, front.stat().st_size, cls.compiler.stat().st_size, 1)
        frame += front.read_bytes() + cls.compiler.read_bytes()
        receipt, output = invoke(cls.legacy, 'container', packer, frame)
        if receipt['status'] != 'returned' or receipt['abi_status'] != 0:
            raise AssertionError(receipt)
        executable = cls.legacy / 'hia-core-json'
        executable.write_bytes(output[:receipt['core_u32']])
        executable.chmod(0o500)
        manifest = api.manifest_value(executable, compiler_sha256=sha256(cls.compiler.read_bytes()).hexdigest(),
            frontend_sha256=sha256(front.read_bytes()).hexdigest(),
            packer_sha256=sha256(packer.read_bytes()).hexdigest(),
            source_sha256={name: sha256((ROOT / name).read_bytes()).hexdigest() for name in api.SOURCE_FILES},
            cold_report_sha256=None)
        cls.legacy_manifest = cls.legacy / 'manifest.json'
        cls.legacy_manifest.write_text(json.dumps(manifest, indent=2, sort_keys=True) + '\n')
        cls.legacy_pin = sha256(cls.legacy_manifest.read_bytes()).hexdigest()
        cls.legacy_receipts = [front_receipt, pack_receipt, receipt]
        from tools.build_hia_cli_native import build_development
        cls.cli_manifest = build_development(cls.folder / 'native-cli', cls.compiler)
        from hepta.hia_nominal_program_native import PIN_SELECTOR, SELECTOR
        from tests.hia_nominal_program_fixture import LEGACY_SELECTORS
        cls.nominal_env = {**dict.fromkeys(LEGACY_SELECTORS, ''),
                           SELECTOR: str(cls.nominal), PIN_SELECTOR: cls.nominal_pin}

    @classmethod
    def tearDownClass(cls):
        cls.selected.check()
        (cls.folder / 'observations.json').write_text(json.dumps({
            'scope': 'ORIGINAL_PUBLIC_API_EXPLICIT_D_COMPONENT_ONLY',
            'manifest_sha256': cls.pin, 'nominal_manifest_sha256': cls.nominal_pin,
            'observations': cls.records, 'native_shared_linker_receipt': cls.linker_receipt,
            'legacy_native_build_receipts': cls.legacy_receipts,
            'matching_cold_qualified': False, 'native_wheel_qualified': False,
            'whole_native_delivery_qualified': False}, indent=2, sort_keys=True) + '\n')

    def path(self, name):
        type(self).serial += 1
        return self.folder / (str(self.serial).zfill(3) + '-' + name)

    def build(self, payload, label, *, legacy=False, **kwargs):
        target = self.path(label + '.o')
        report = api.build_program_selfhost(payload, target,
            manifest=self.legacy_manifest if legacy else self.manifest,
            manifest_sha256=self.legacy_pin if legacy else self.pin, **kwargs)
        raw = target.read_bytes()
        self.assertEqual(report['artifact_sha256'], sha256(raw).hexdigest())
        self.assertFalse(report['claims']['whole_native_delivery_qualified'])
        self.assertFalse(report['claims']['production_activated'])
        self.assertEqual(report['schema'], 'hepta.hia.program.selfhost-native.v1')
        target.with_suffix('.report.json').write_text(json.dumps(report, sort_keys=True, indent=2) + '\n')
        self.records.append({'name': label, 'report': report})
        return raw, report

    def execute(self, raw, name='main', arguments=(), types=(), result_type=ctypes.c_uint32):
        source = ctypes.create_string_buffer(raw, len(raw))
        output = ctypes.create_string_buffer(b'\xa5' * (1 << 20), 1 << 20)
        scratch = ctypes.create_string_buffer(1 << 20)
        size = self.linker._entry(source, len(raw), output, len(output), scratch, len(scratch))
        self.assertTrue(64 < size <= len(output), size)
        self.assertEqual(source.raw, raw)
        self.assertEqual(output.raw[size:], b'\xa5' * (len(output) - size))
        binary = output.raw[:size]
        path = self.path('linked.so')
        path.write_bytes(binary)
        path.chmod(0o500)
        loaded = ctypes.CDLL(str(path), mode=os.RTLD_LOCAL | os.RTLD_NOW)
        entry = getattr(loaded, name)
        entry.argtypes, entry.restype = list(types), result_type
        observed = entry(*arguments)
        self.records.append({'native_link_execution': str(path), 'function': name,
            'arguments': list(arguments), 'observed': observed,
            'object_sha256': sha256(raw).hexdigest(), 'shared_sha256': sha256(binary).hexdigest(),
            'host_compiler_or_linker_used': False})
        return observed

    def refused(self, payload, label, expected_type, expected_code, *, message=None):
        target = self.path(label + '.o')
        with self.assertRaises(expected_type) as caught:
            api.build_program_selfhost(payload, target, manifest=self.manifest, manifest_sha256=self.pin)
        self.assertEqual(caught.exception.code, expected_code)
        if message is not None:
            self.assertEqual(str(caught.exception), message)
        self.assertFalse(target.exists())
        self.records.append({'name': label, 'refused': type(caught.exception).__name__,
            'message': str(caught.exception), 'capture': getattr(caught.exception, 'capture', None),
            'output_absent': True})

    def test_original_api_v1_v9_canonical_hashes_and_execution(self):
        for version in range(1, 10):
            source = document(version)
            submitted = json.dumps(source, indent=2).encode().replace(b'"schema"', b'"\\u0073chema"')
            raw, report = self.build(submitted, 'raw-v' + str(version))
            self.assertEqual(self.execute(raw), 42)
            self.assertEqual(report['input_sha256'], sha256(wire(source)).hexdigest())
            self.assertEqual(report['core_sha256'], report['input_sha256'])
            self.assertEqual(report['compiler_wire_sha256'], sha256(wire({**source, 'exports': ['main']})).hexdigest())
            if version >= 6:
                old, old_report = self.build(source, 'legacy-v' + str(version), legacy=True)
                self.assertEqual(raw, old)
                for key in ('input_sha256', 'core_sha256', 'compiler_wire_sha256', 'exports', 'binary_inventory'):
                    self.assertEqual(report[key], old_report[key])

    def test_caller_owned_dict_string_and_verified_containers(self):
        source = document(1)
        variants = [source, wire(source).decode(), wire(source), VerifiedProgram(wire(source)),
                    VerifiedProgram(json.dumps(source, indent=2).encode())]
        expected = None
        for index, item in enumerate(variants):
            raw, report = self.build(item, 'input-form-' + str(index))
            if expected is None:
                expected = raw
            self.assertEqual(raw, expected)
            self.assertEqual(report['input_sha256'], sha256(wire(source)).hexdigest())
        self.assertEqual(source, document(1))
        self.refused(VerifiedProgram(wire(source), wire(source)), 'forged-structured-primitive',
                     HIAProgramRejected, 'E_HIA_CORE')

    def test_actual_resources_and_original_version_admission(self):
        for version in range(1, 10):
            source, expected, typ = resource_witness(version)
            raw, _ = self.build(wire(source), 'resource-v' + str(version))
            self.assertEqual(self.execute(raw, result_type=ctypes.c_uint64 if typ == 'u64' else ctypes.c_uint8), expected)
            if version > 1:
                source['schema'] = 'hepta.hia.program.v' + str(version - 1)
                with self.assertRaises(HIAProgramRejected) as expected_error:
                    verify_program(source)
                self.refused(wire(source), 'future-op-in-v' + str(version - 1), HIAProgramRejected,
                    expected_error.exception.code, message=str(expected_error.exception))

    def test_exact_sorted_exports_explicit_subset_and_scalar_boundary(self):
        names = ['zeta', 'a9', 'aa', 'A', '_entry', 'a']
        fns = [function(name, operations=[const('answer', 'u32', index + 11)]) for index, name in enumerate(names)]
        source = document(1, fns)
        raw, report = self.build(source, 'inferred-sorted')
        self.assertEqual(report['exports'], sorted(names))
        for index, name in enumerate(names):
            self.assertEqual(self.execute(raw, name), index + 11)
        source['exports'] = ['zeta', 'a']
        raw, report = self.build(source, 'subset-sorted')
        self.assertEqual(report['exports'], ['a', 'zeta'])
        self.assertEqual(report['input_sha256'], sha256(wire(source)).hexdigest())
        self.assertEqual(report['compiler_wire_sha256'], sha256(wire({**source, 'exports': ['a', 'zeta']})).hexdigest())
        for bad in [document(1, [function(params=(('nothing', 'unit'),))]),
                    {**document(1), 'exports': []}]:
            self.refused(bad, 'public-signature', api.SelfhostBuildRejected, 'E_HIA_SELFHOST_PROFILE')
        for reserved in ('selfhost_exec', 'selfhost_flat_u64'):
            self.refused({**document(1), 'module': reserved}, reserved,
                         api.SelfhostBuildRejected, 'E_HIA_SELFHOST_COMPILE')

    def test_original_diagnostics_are_native_bytes(self):
        bads = [wire(document(1))[:-1], b'', b'{"schema":null}',
                wire(document(1))[:-1] + b',"module":"duplicate"}',
                wire({**document(1), 'schema': 'hepta.hia.program.v10'}),
                wire({**document(2), 'types': []})]
        wrong = document(1)
        wrong['functions'][0]['blocks'][0]['term']['values'] = ['absent']
        bads.append(wire(wrong))
        wrong = resource_witness(1)[0]
        wrong['functions'][0]['effects'] = []
        bads.append(wire(wrong))
        for index, payload in enumerate(bads):
            with self.assertRaises(HIAProgramRejected) as expected:
                verify_program(payload)
            self.refused(payload, 'diagnostic-' + str(index), HIAProgramRejected,
                         expected.exception.code, message=str(expected.exception))

    def test_host_program_parser_verifier_emitter_and_vm_are_never_called(self):
        payload = wire(document(1))
        forbidden = ('hepta.hia_program.verify_program', 'hepta.hia_program._decode',
            'hepta.hia_program.decode_internal_canonical', 'hepta.hia_program._primitive_structure',
            'hepta.hia_program._verify_function', 'hepta.hia_agent_assembly.assemble_program',
            'hepta.hia_program_composite.elaborate_program',
            'hepta.hia_program_native.emit_program_machine', 'hepta.hia_machine_elf.write_elf_object',
            'hepta.hia_program_runtime.execute_program')
        for name in forbidden:
            importlib.import_module(name.rpartition('.')[0])
        loads = json.loads
        blocked = (payload, payload.decode(), wire({**document(1), 'exports': ['main']}))
        def metadata_only(value, *args, **kwargs):
            if value in blocked:
                raise AssertionError('host program JSON parser entered')
            return loads(value, *args, **kwargs)
        with ExitStack() as stack:
            for name in forbidden:
                stack.enter_context(patch(name, side_effect=AssertionError('host semantics: ' + name)))
            stack.enter_context(patch.object(json, 'loads', side_effect=metadata_only))
            raw, _ = self.build(payload, 'host-semantics-forbidden')
        self.assertEqual(self.execute(raw), 42)

    def test_nominal_v1_v4_use_complete_owner_and_original_api(self):
        from tests.test_hia_program_composite import scalar_task_program
        from tests.test_hia_partial_record import roundtrip_program
        from tests.test_hia_composite_returned_loans import pair_program
        sources = [scalar_task_program(), scalar_task_program(), roundtrip_program(), pair_program('read')]
        sources[1]['schema'] = 'hepta.hia.composite.v2'
        for index, source in enumerate(sources, 1):
            with patch.dict(os.environ, self.nominal_env):
                old, old_report = self.build(source, 'nominal-legacy-' + str(index), legacy=True)
                with patch('hepta.hia_program._decode', side_effect=AssertionError('host program decode')):
                    raw, report = self.build(wire(source), 'nominal-D-' + str(index))
            self.assertEqual(raw, old)
            for key in ('input_sha256', 'core_sha256', 'compiler_wire_sha256', 'exports', 'binary_inventory', 'nominal_lowering'):
                self.assertEqual(report[key], old_report[key])
            self.assertEqual(report['nominal_lowering']['semantic_owners'], 'selected-complete-HIA')
            self.assertIn('native_input_capture', report)

    def test_forged_nominal_verified_program_is_rechecked(self):
        from tests.test_hia_program_composite import scalar_task_program
        from hepta.hia_nominal_program_native import lower_nominal
        source = wire(scalar_task_program())
        with patch.dict(os.environ, self.nominal_env):
            original, core, _profile, _receipt = lower_nominal(source)
            raw, report = self.build(VerifiedProgram(core, original), 'native-verified-nominal')
            self.assertEqual(report['input_sha256'], sha256(original).hexdigest())
            self.refused(VerifiedProgram(wire(document(6)), original), 'forged-nominal-core', HIAProgramRejected, 'E_HIA_CORE')
            self.refused(VerifiedProgram(core, original + b' '), 'noncanonical-nominal-original', HIAProgramRejected, 'E_HIA_CORE')

    def test_original_argument_guards_and_existing_output_are_unchanged(self):
        for options in ({'kind': 'shared'}, {'machine_plan': {}}, {'foreign_buffer_exports': [('main', 1)]},
                        {'timeout_seconds': True}, {'timeout_seconds': float('nan')}, {'timeout_seconds': 0}):
            with patch('subprocess.Popen', side_effect=AssertionError('child before guard')):
                with self.assertRaises(api.SelfhostBuildRejected):
                    api.build_program_selfhost(document(1), self.path('guard.o'), manifest=self.manifest,
                        manifest_sha256=self.pin, **options)
        target = self.path('existing.o')
        target.write_bytes(b'existing bytes')
        before = target.stat()
        with self.assertRaises(api.SelfhostBuildRejected):
            api.build_program_selfhost(document(1), target, manifest=self.manifest, manifest_sha256=self.pin)
        self.assertEqual(target.read_bytes(), b'existing bytes')
        self.assertEqual((target.stat().st_dev, target.stat().st_ino), (before.st_dev, before.st_ino))
        cyclic = {}
        cyclic['self'] = cyclic
        self.refused(cyclic, 'cyclic-caller', HIAProgramRejected, 'E_HIA_FORMAT')
        self.refused(bytearray(wire(document(1))), 'mutable-wire', HIAProgramRejected, 'E_HIA_FORMAT')

    def test_original_profile_still_refuses_v1_v5_without_promotion(self):
        for version in range(1, 6):
            verify_program(document(version))
            with patch('subprocess.Popen', side_effect=AssertionError('old profile executed')):
                with self.assertRaises(api.SelfhostBuildRejected) as caught:
                    self.build(document(version), 'legacy-refusal', legacy=True)
            self.assertEqual(caught.exception.code, 'E_HIA_SELFHOST_PROFILE')

    def test_one_original_deadline_covers_native_calls_and_publication(self):
        with self.assertRaises(api.SelfhostBuildRejected) as caught:
            self.build(document(1), 'expired-native', timeout_seconds=0.001)
        self.assertEqual(caught.exception.code, 'E_HIA_SELFHOST_TIMEOUT')
        if caught.exception.capture is not None:
            self.assertTrue(caught.exception.capture['leader_reaped'])
        original_publish, original_clock = public.publish_verified, time.monotonic
        expired = [False]
        def expire_after_publication(*args, **kwargs):
            result = original_publish(*args, **kwargs)
            expired[0] = True
            return result
        def clock():
            return 1e30 if expired[0] else original_clock()
        target = self.path('expired-publication.o')
        with patch.object(public, 'publish_verified', expire_after_publication), \
                patch.object(public.time, 'monotonic', clock):
            with self.assertRaises(api.SelfhostBuildRejected) as caught:
                api.build_program_selfhost(document(1), target, manifest=self.manifest, manifest_sha256=self.pin)
        self.assertEqual(caught.exception.code, 'E_HIA_SELFHOST_TIMEOUT')
        self.assertFalse(target.exists())

    def test_hosted_and_native_cli_use_original_raw_selfhost_boundary(self):
        from hepta import cli
        source = self.path('cli-program.json')
        source.write_bytes(wire(document(1)))
        for selected in (False, True):
            target = self.path('native-cli.o' if selected else 'hosted-cli.o')
            args = ['build', str(source), '-o', str(target), '--backend', 'selfhost',
                    '--selfhost-manifest', str(self.manifest), '--selfhost-manifest-sha256', self.pin]
            output, errors = io.StringIO(), io.StringIO()
            env = {key: val for key, val in os.environ.items() if key != 'HEPTA_HIA_CLI_MANIFEST'}
            if selected:
                env['HEPTA_HIA_CLI_MANIFEST'] = str(self.cli_manifest)
            with patch.dict(os.environ, env, clear=True), redirect_stdout(output), redirect_stderr(errors), \
                    patch('hepta.hia_program._decode', side_effect=AssertionError('CLI host program decode')), \
                    patch('hepta.hia_program.verify_program', side_effect=AssertionError('CLI eager verifier')):
                result = cli.hia_main(args)
            self.assertEqual((result, errors.getvalue()), (0, ''))
            report = json.loads(output.getvalue())
            self.assertEqual(report['profile'], public.PROFILE)
            self.assertEqual(self.execute(target.read_bytes()), 42)
            self.records.append({'cli_native_selected': selected, 'report': report})

    def test_actual_installed_package_has_no_checkout_or_authoring_dependency(self):
        """Execute the public API from build_py's package in an isolated process."""
        from hepta.hia_agent_assembly import render_assembly
        from tests.test_hia_program_composite import scalar_task_program
        inputs = (document(1), resource_witness(9)[0], scalar_task_program(),
                  render_assembly(document(6)).encode())
        probe = r'''
import ctypes, importlib.util, json, os, sys
from hashlib import sha256
from pathlib import Path
from unittest.mock import patch
package, manifest, pin, source, output, linker_path, record = sys.argv[1:]
sys.path.insert(0, package)
assert importlib.util.find_spec('tools') is None
from hepta import hia_program, hia_program_selfhost, hia_public_program_selfhost
from hepta.hia_json_preflight_native import NativeHiaJsonImage
assert Path(hia_public_program_selfhost.__file__).resolve().is_relative_to(Path(package).resolve())
payload = Path(source).read_bytes()
with patch.object(hia_program, '_decode', side_effect=AssertionError('installed host payload parser')), \
     patch.object(hia_program, 'verify_program', side_effect=AssertionError('installed host verifier')):
    result = hia_program_selfhost.build_program_selfhost(payload, output,
        manifest=manifest, manifest_sha256=pin)
assert result['profile'] == hia_public_program_selfhost.PROFILE
assert result['claims']['fallback_used'] is False
assert result['claims']['whole_native_delivery_qualified'] is False
assert result['claims']['production_activated'] is False
raw = Path(output).read_bytes()
image = Path(linker_path).read_bytes()
linker = NativeHiaJsonImage(image, sha256(image).hexdigest())
inp = ctypes.create_string_buffer(raw, len(raw))
buf = ctypes.create_string_buffer(b'\xa5' * (1 << 20), 1 << 20)
scratch = ctypes.create_string_buffer(1 << 20)
size = linker._entry(inp, len(raw), buf, len(buf), scratch, len(scratch))
assert 64 < size <= len(buf)
assert inp.raw == raw and buf.raw[size:] == b'\xa5' * (len(buf) - size)
linked = Path(output).with_suffix('.so')
linked.write_bytes(buf.raw[:size]); linked.chmod(0o500)
loaded = ctypes.CDLL(str(linked), mode=os.RTLD_NOW | os.RTLD_LOCAL)
nominal = source.endswith('nominal.json')
entry = getattr(loaded, 'scalar_task' if nominal else 'main')
entry.argtypes = []
entry.restype = ctypes.c_uint64 if source.endswith('resource.json') else ctypes.c_uint8 if nominal else ctypes.c_uint32
observed = entry()
assert observed == (0xfedcba9876543210 if source.endswith('resource.json') else 3 if nominal else 42), observed
assert importlib.util.find_spec('tools') is None
assert not any(name == 'tools' or name.startswith('tools.') for name in sys.modules)
assert 'hepta.hia_agent_assembly' not in sys.modules
Path(record).write_text(json.dumps({'report': result, 'actual_result': observed,
    'module_path': hia_public_program_selfhost.__file__, 'tools_available': False,
    'working_directory': os.getcwd(), 'sys_path': sys.path}, indent=2, sort_keys=True) + '\n')
print('ACTUAL_INSTALLED_PUBLIC_SELFHOST_PASS')
'''
        for index, source in enumerate(inputs):
            folder = self.path('installed-' + str(index))
            folder.mkdir(mode=0o700)
            input_path = folder / ('resource.json' if index == 1 else 'nominal.json' if index == 2
                                   else 'program.hepta' if index == 3 else 'program.json')
            input_path.write_bytes(source if type(source) is bytes else wire(source))
            output_path, record_path = folder / 'program.o', folder / 'record.json'
            completed = subprocess.run([sys.executable, '-I', '-B', '-S', '-c', probe,
                str(self.installed), str(self.manifest), self.pin, str(input_path),
                str(output_path), str(self.linker_path), str(record_path)],
                cwd=folder, env={'PATH': '', **self.nominal_env}, stdin=subprocess.DEVNULL,
                capture_output=True, timeout=60)
            (folder / 'stdout').write_bytes(completed.stdout)
            (folder / 'stderr').write_bytes(completed.stderr)
            self.assertEqual(completed.returncode, 0, completed.stderr.decode(errors='replace'))
            self.assertEqual(completed.stdout, b'ACTUAL_INSTALLED_PUBLIC_SELFHOST_PASS\n')
            self.assertEqual(completed.stderr, b'')
            self.records.append({'actual_installed_package': json.loads(record_path.read_bytes())})

    def test_explicit_source_raw_bytes_reach_complete_native_owner(self):
        from hepta.hia_agent_assembly import render_assembly
        source = document(6)
        assembly = render_assembly(source).encode()
        expected, _ = self.build(wire(source), 'explicit-source-json-neighbor')
        variants = (assembly, b'\r\n \t\r\n' + assembly.replace(b'\n', b'\r\n'))
        for index, submitted in enumerate(variants):
            packet = self.selected.packet(submitted)
            self.assertEqual((packet['action'], packet['profile'], packet['canonical']),
                             (1, 5, submitted))
            with patch.dict(os.environ, self.nominal_env), \
                    patch('hepta.hia_agent_assembly.assemble_program', side_effect=AssertionError('host source parser')), \
                    patch('hepta.hia_program._decode', side_effect=AssertionError('host program parser')), \
                    patch('hepta.hia_program.verify_program', side_effect=AssertionError('host program verifier')):
                raw, report = self.build(submitted, 'explicit-source-' + str(index))
            self.assertEqual(raw, expected)
            self.assertEqual(self.execute(raw), 42)
            admission = report['source_admission']
            self.assertEqual(admission['format'], 'explicit-hia-asm')
            self.assertEqual(admission['input_sha256'], sha256(submitted).hexdigest())
            self.assertEqual(admission['canonical_source_sha256'], sha256(wire(source)).hexdigest())
            self.assertEqual(admission['native_profile'], 0)
            self.assertFalse(admission['host_semantic_fallback'])
            self.assertEqual(admission['capture']['compiler_sha256'],
                             self.selected.value['compiler']['sha256'])
            self.assertNotIn('nominal_lowering', report)

    def test_explicit_source_full_u64_and_native_syntax_refusals(self):
        from hepta.hia_agent_assembly import render_assembly
        source = document(9, [function(returns=('u64',),
            operations=[const('answer', 'u64', (1 << 64) - 1)])])
        assembly = render_assembly(source).encode()
        expected, _ = self.build(wire(source), 'explicit-source-u64-json-neighbor')
        bads = (assembly.replace(b'hia-asm.v1', b'hia-asm.v99', 1),
                assembly + b'\nnot an instruction\n', assembly + b'\x00',
                b'hia-asm.v1\n' + bytes(1 << 20))
        with patch.dict(os.environ, self.nominal_env), \
                patch('hepta.hia_agent_assembly.assemble_program', side_effect=AssertionError('host source parser')), \
                patch('hepta.hia_program._decode', side_effect=AssertionError('host program parser')), \
                patch('hepta.hia_program.verify_program', side_effect=AssertionError('host program verifier')):
            raw, report = self.build(assembly, 'explicit-source-u64')
            for index, submitted in enumerate(bads):
                target = self.path('explicit-source-refusal-' + str(index) + '.o')
                with self.assertRaises(HIAProgramRejected) as caught:
                    api.build_program_selfhost(submitted, target,
                        manifest=self.manifest, manifest_sha256=self.pin)
                code, status = ('E_HIA_ASSEMBLY_LIMIT', 3) if index == 3 else ('E_HIA_ASSEMBLY', 2)
                self.assertEqual(caught.exception.code, code)
                self.assertEqual(caught.exception.capture['admission']['returncode'], status)
                self.assertEqual(caught.exception.capture['diagnostic']['returncode'], status)
                self.assertFalse(target.exists())
                self.records.append({'explicit_source_refusal': code,
                    'capture': caught.exception.capture, 'output_absent': True})
        self.assertEqual(raw, expected)
        self.assertEqual(self.execute(raw, result_type=ctypes.c_uint64), (1 << 64) - 1)
        self.assertFalse(report['source_admission']['host_semantic_fallback'])

    def test_explicit_source_hosted_and_native_cli_keep_raw_boundary(self):
        from hepta import cli
        from hepta.hia_agent_assembly import render_assembly
        assembly = b'\r\n \t' + render_assembly(document(6)).encode().replace(b'\n', b'\r\n')
        source = self.path('explicit-cli-program.hepta')
        source.write_bytes(assembly)
        for selected in (False, True):
            target = self.path('explicit-native-cli.o' if selected else 'explicit-hosted-cli.o')
            args = ['build', str(source), '-o', str(target), '--backend', 'selfhost',
                    '--selfhost-manifest', str(self.manifest), '--selfhost-manifest-sha256', self.pin]
            output, errors = io.StringIO(), io.StringIO()
            env = {key: val for key, val in os.environ.items() if key != 'HEPTA_HIA_CLI_MANIFEST'}
            env.update(self.nominal_env)
            if selected:
                env['HEPTA_HIA_CLI_MANIFEST'] = str(self.cli_manifest)
            with patch.dict(os.environ, env, clear=True), redirect_stdout(output), redirect_stderr(errors), \
                    patch('hepta.hia_agent_assembly.assemble_program', side_effect=AssertionError('CLI host source parser')), \
                    patch('hepta.hia_program._decode', side_effect=AssertionError('CLI host program parser')), \
                    patch('hepta.hia_program.verify_program', side_effect=AssertionError('CLI eager verifier')):
                result = cli.hia_main(args)
            self.assertEqual((result, errors.getvalue()), (0, ''))
            report = json.loads(output.getvalue())
            self.assertEqual(report['profile'], public.PROFILE)
            self.assertEqual(report['source_admission']['input_sha256'], sha256(assembly).hexdigest())
            self.assertFalse(report['source_admission']['host_semantic_fallback'])
            self.assertEqual(self.execute(target.read_bytes()), 42)
            self.records.append({'explicit_cli_native_selected': selected, 'report': report})


if __name__ == '__main__':
    unittest.main()
