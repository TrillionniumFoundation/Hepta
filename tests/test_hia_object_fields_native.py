"""Independent field bytes, raw-frame refusal, and actual selected ELF calls."""
from __future__ import annotations

import ast
import ctypes
from hashlib import sha256
import json
import os
from pathlib import Path
import platform
import shutil
import struct
import tempfile
import threading
import unittest
from unittest.mock import patch

from hepta import hia_object_fields_native as fields

ROOT = Path(__file__).resolve().parents[1]
IDENT = b'\x7fELF\x02\x01\x01\0' + b'\0' * 8
MAX64 = (1 << 64) - 1
CASES = (
    ('<IBBHQQ', (0, 0, 0, 0, 0, 0)),
    ('<IBBHQQ', (0xffffffff, 255, 255, 65535, MAX64, 1 << 63)),
    ('<IBBHQQ', (19, 18, 2, 1, 4096, 17)),
    ('<QQq', (0, 0, -4)),
    ('<QQq', (MAX64, 1 << 63, -(1 << 63))),
    ('<QQq', (1 << 63, MAX64, (1 << 63) - 1)),
    ('<IIQQQQIIQQ', (0, 0, 0, 0, 0, 0, 0, 0, 0, 0)),
    ('<IIQQQQIIQQ', (0xffffffff, 0xffffffff, MAX64, 1 << 63, MAX64, 1 << 63,
                     0xffffffff, 0xffffffff, MAX64, 1 << 63)),
    ('<16sHHIQQQIHHHHHH', (IDENT, 1, 62, 1, 0, 0, 384, 0, 64, 0, 0, 64, 7, 5)),
    ('<16sHHIQQQIHHHHHH', (bytes(range(16)), 65535, 65535, 0xffffffff, MAX64,
        1 << 63, MAX64, 0xffffffff, 65535, 65535, 65535, 65535, 65535, 65535)),
)


def raw_observation(entry, wire, output_size=64, workspace_size=8):
    source = ctypes.create_string_buffer(wire, max(1, len(wire)))
    output = ctypes.create_string_buffer(b'\xa5' * (output_size + 32), output_size + 32)
    workspace = ctypes.create_string_buffer(b'\x5a' * (workspace_size + 32), workspace_size + 32)
    before = (source.raw, output.raw, workspace.raw)
    status = entry(source, len(wire), ctypes.byref(output, 16), output_size,
                   ctypes.byref(workspace, 16), workspace_size)
    return status, before, (source.raw, output.raw, workspace.raw)


def refused_frames():
    original = fields.frame('<IBBHQQ', (0, 3, 0, 1, 0, 0))
    rows = [b'', original[:-1], original + b'\0']
    for offset, value in ((0, 0), (8, 0), (8, 5), (16, 5), (24, 16),
                          (32, 1), (40, 1), (48, 1 << 32), (56, 256),
                          (64, 256), (72, 65536), (96, 1), (152, 1)):
        row = bytearray(original)
        row[offset:offset + 8] = value.to_bytes(8, 'little')
        rows.append(bytes(row))
    header = bytearray(fields.frame(*CASES[-2]))
    header[24:32] = (15).to_bytes(8, 'little')
    rows.append(bytes(header))
    return rows


class ObjectFieldSourceTests(unittest.TestCase):
    def test_exact_four_original_formats_and_original_eighteen_operations(self):
        tree = ast.parse((ROOT / 'tools/hia_machine_object_policy.py').read_bytes())
        formats = {node.args[0].value for node in ast.walk(tree)
                   if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute)
                   and isinstance(node.func.value, ast.Name) and node.func.value.id == 'struct'
                   and node.func.attr == 'pack' and node.args
                   and isinstance(node.args[0], ast.Constant)}
        self.assertEqual(formats, set(fields.FORMATS))
        ir = ast.parse((ROOT / 'tools/hia_core_lowering_ir.py').read_bytes())
        operations = next(ast.literal_eval(node.value) for node in ir.body
                          if isinstance(node, ast.Assign) and any(
                              isinstance(target, ast.Name) and target.id == 'OPS'
                              for target in node.targets))
        self.assertEqual(operations, dict(zip(('GLOBAL', 'ATTR', 'SET_ATTR', 'ITEM', 'SET_ITEM',
            'CALL', 'PACK', 'ITER', 'NEXT', 'TRUTH', 'BINARY', 'UNARY', 'COMPARE', 'UNPACK',
            'SLICE', 'APPEND', 'IMPORT', 'RAISE'), range(1, 19))))

    def test_generated_source_roundtrips_under_original_compiler_caps(self):
        from tools.generate_hia_object_fields import document
        from hepta.hia_agent_assembly import assemble_program, render_assembly
        raw = (ROOT / fields.SOURCE_NAME).read_bytes()
        self.assertEqual(raw, render_assembly(document()).encode())
        parsed = assemble_program(raw).as_dict()
        self.assertEqual(render_assembly(parsed).encode(), raw)
        blocks = [block for function in parsed['functions'] for block in function['blocks']]
        self.assertLessEqual(len(raw), 1 << 20)
        self.assertLessEqual(len(raw.splitlines()), 16384)
        self.assertLessEqual(len(parsed['functions']), 128)
        self.assertLessEqual(len(blocks), 1536)
        self.assertLessEqual(sum(len(block['ops']) + 1 for block in blocks), 8192)
        self.assertTrue(all(len(function['params']) <= 16 and len(function['blocks']) <= 256
                            for function in parsed['functions']))

    def test_unqualified_cold_refuses_before_creating_output(self):
        from tools.build_hia_object_fields import build
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            compiler, cold = root / 'compiler', root / 'cold'
            compiler.write_bytes(b'not a qualified HIA compiler')
            cold.write_text('{"status":"DEVELOPMENT_ONLY"}')
            with self.assertRaisesRegex(ValueError, 'completed matching-source cold'):
                build(root / 'must-not-create' / 'image', compiler, cold)
            self.assertFalse((root / 'must-not-create').exists())

    def test_exact_type_boxing_does_not_invoke_foreign_integer_protocols(self):
        events = []
        class Foreign:
            def __index__(self):
                events.append('index')
                raise AssertionError('foreign index entered')
        for value in (Foreign(), True, 1.0, -1, 1 << 32):
            with self.assertRaises(ValueError):
                fields.frame('<IBBHQQ', (value, 3, 0, 1, 0, 0))
        for fmt, values in (('<Q', (1,)), ('<QQq', (0, 0, -(1 << 63) - 1)),
                            ('<QQq', (0, 0, 1 << 63)),
                            ('<16sHHIQQQIHHHHHH', (b'x', *CASES[-2][1][1:]))):
            with self.assertRaises(ValueError):
                fields.frame(fmt, values)
        self.assertEqual(events, [])


class ObjectFieldVMTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from hepta.hia_agent_assembly import assemble_program
        from hepta.hia_program_runtime import _Machine, _Owner, _View
        cls.program = assemble_program((ROOT / fields.SOURCE_NAME).read_bytes())
        cls.observations = []
        def entry(source, size, output, output_size, workspace, workspace_size):
            owners = [_Owner(-1, bytearray(ctypes.string_at(source, size))),
                      _Owner(-2, bytearray(ctypes.string_at(output, output_size))),
                      _Owner(-3, bytearray(ctypes.string_at(workspace, workspace_size)))]
            machine = _Machine(cls.program, 4_000_000, 16 << 20, None, 128)
            returned = machine.invoke(next(iter(machine.functions.values())),
                [_View(owners[0], False), _View(owners[1], True), _View(owners[2], True)])[0]
            if bytes(owners[0].data) != ctypes.string_at(source, size):
                raise AssertionError('read-only field frame changed')
            for pointer, owner in ((output, owners[1]), (workspace, owners[2])):
                ctypes.memmove(pointer, bytes(owner.data), len(owner.data))
            cls.observations.append(machine.resources())
            return returned
        cls.entry = staticmethod(entry)

    def test_independent_VM_all_formats_full_width_and_unchanged_tails(self):
        for fmt, arguments in CASES:
            expected = struct.pack(fmt, *arguments)
            status, before, after = raw_observation(self.entry, fields.frame(fmt, arguments))
            self.assertEqual(status, len(expected))
            self.assertEqual(after[0], before[0])
            self.assertEqual(after[2], before[2])
            self.assertEqual(after[1], before[1][:16] + expected + before[1][16 + len(expected):])
        self.assertTrue(all(row['live_owners'] == row['live_local_loans'] == 0
                            for row in self.observations))

    def test_independent_VM_all_refusals_precede_output_effects(self):
        for wire in refused_frames():
            status, before, after = raw_observation(self.entry, wire)
            self.assertEqual(status, fields.ABI_REFUSAL)
            self.assertEqual(after, before)
        for output_size, workspace_size in ((23, 8), (64, 7), (0, 0)):
            status, before, after = raw_observation(self.entry, fields.frame(*CASES[0]),
                                                  output_size, workspace_size)
            self.assertEqual(status, fields.CAPACITY_REFUSAL)
            self.assertEqual(after, before)


AVAILABLE = platform.system() == 'Linux' and platform.machine() == 'x86_64' and shutil.which('ld')


@unittest.skipUnless(AVAILABLE, 'Linux x86-64 and GNU ld required for the original native family')
class ObjectFieldNativeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from tools.build_hia_machine_object import build as build_object
        from tools.build_hia_object_fields import build as build_fields
        cold_name = os.environ.get('HEPTA_HIA_SOURCE_BUILD_COLD_REPORT')
        if not cold_name:
            raise AssertionError('matching HEPTA_HIA_SOURCE_BUILD_COLD_REPORT required')
        evidence = os.environ.get('HEPTA_HIA_OBJECT_FIELDS_FIXTURE_EVIDENCE')
        if evidence:
            cls.root = Path(evidence)
            cls.root.mkdir(mode=0o700, parents=True, exist_ok=False)
        else:
            temporary = tempfile.TemporaryDirectory(prefix='hia-native-object-fields-')
            cls.addClassCleanup(temporary.cleanup)
            cls.root = Path(temporary.name)
        cold = Path(cold_name)
        outer = json.loads(cold.read_bytes())
        nested = json.loads(Path(outer['nested_report']).read_bytes())
        compiler = Path(nested['generations'][-1]['produced_image'])
        cls.object_manifest = build_object(cls.root / 'object', compiler, cold)
        cls.fields_manifest = build_fields(cls.root / 'fields', compiler, cold)
        cls.fields_pin = sha256(cls.fields_manifest.read_bytes()).hexdigest()
        from hepta import hia_machine_elf as elf
        from hepta.hia_machine_object_selection import installed_machine_object
        cls.base_owner = installed_machine_object(cls.object_manifest, vars(elf))
        cls.image = fields.installed_object_fields(cls.fields_manifest, cls.fields_pin)

    def setUp(self):
        self.image = fields.installed_object_fields(self.fields_manifest, self.fields_pin)

    def test_admitted_mapping_survives_shared_cache_eviction(self):
        from hepta import hia_machine_elf as elf
        from hepta.hia_json_preflight_native import _load_manifest
        with fields.native_object_fields_scope(self.object_manifest, self.fields_manifest,
                self.fields_pin, vars(elf)) as owner:
            before = owner._native_object_fields_identity()
            selected = owner._fields_image
            _load_manifest.cache_clear()
            self.assertIs(owner._fields_image, selected)
            self.assertEqual(owner._native_object_fields_identity(), before)
            self.assertEqual(owner._fields_transport.pack(CASES[0][0], *CASES[0][1]),
                             struct.pack(CASES[0][0], *CASES[0][1]))

    def test_actual_native_full_width_records_match_independent_struct(self):
        for fmt, arguments in CASES:
            with self.subTest(format=fmt, arguments=arguments):
                self.assertEqual(self.image.pack(fmt, *arguments), struct.pack(fmt, *arguments))

    def test_actual_native_refusal_and_buffer_canaries(self):
        for wire in refused_frames():
            status, before, after = raw_observation(self.image._entry, wire)
            self.assertEqual(status, fields.ABI_REFUSAL)
            self.assertEqual(after, before)
        for output_size, workspace_size in ((23, 8), (64, 7), (0, 0)):
            status, before, after = raw_observation(self.image._entry, fields.frame(*CASES[0]),
                                                  output_size, workspace_size)
            self.assertEqual(status, fields.CAPACITY_REFUSAL)
            self.assertEqual(after, before)
        for fmt, arguments in CASES:
            expected = struct.pack(fmt, *arguments)
            status, before, after = raw_observation(self.image._entry, fields.frame(fmt, arguments))
            self.assertEqual(status, len(expected))
            self.assertEqual(after[0], before[0])
            self.assertEqual(after[2], before[2])
            self.assertEqual(after[1], before[1][:16] + expected + before[1][16 + len(expected):])

    def test_ordinary_ELF_entry_forbids_retained_writer_and_host_pack(self):
        from hepta import hia_machine_elf as elf
        from hepta.hia_core_lowering_native import LoweringSession
        from hepta.hia_machine_object_native import _call_arguments
        from hepta.hia_machine_object_selection import native_implementation_identity
        from tests.test_hia_machine_object_native import selected_guard
        code = b'\xe8\0\0\0\0\xc3\xc3'
        symbols = [dict(name='entry', offset=0, size=6, **{'global': True}),
                   dict(name='local_helper', offset=6, size=1, **{'global': False})]
        relocations = [dict(offset=1, symbol='external', type=4, addend=-4)]
        expected = elf._reference_write_elf_object(code, symbols, relocations)
        formats, observed = [], []
        original_entry = self.image._entry
        original_primitive = LoweringSession._primitive
        def entry(source, size, *arguments):
            wire = ctypes.string_at(source, size)
            formats.append(int.from_bytes(wire[8:16], 'little'))
            return original_entry(source, size, *arguments)
        def primitive(session, opcode, args, vector):
            if opcode == 6:
                target = session.value(args[0])
                if target is struct.pack:
                    raise AssertionError('host struct.pack called by the HIA object owner')
                if target is _call_arguments and session.value(args[2]) is struct.pack:
                    raise AssertionError('host struct.pack called through the long-call bridge')
            observed.append(opcode)
            return original_primitive(session, opcode, args, vector)
        with selected_guard(self.object_manifest):
            original_identity = native_implementation_identity(vars(elf))
        with fields.native_object_fields_scope(self.object_manifest, self.fields_manifest,
                self.fields_pin, vars(elf)):
            with selected_guard(self.object_manifest), patch.object(self.image, '_entry', entry), \
                    patch.object(LoweringSession, '_primitive', primitive):
                actual = elf.write_elf_object(code, symbols, relocations)
                current_identity = native_implementation_identity(vars(elf))
        self.assertEqual(actual, expected)
        self.assertEqual(set(formats), {1, 2, 3, 4})
        self.assertTrue(observed)
        self.assertNotEqual(original_identity, current_identity)
        self.assertIn(b'native-object-fields-v1'.hex().encode(), current_identity)
        (self.root / 'native-field-invocations.original.json').write_text(json.dumps({
            'actual_format_sequence': formats, 'actual_object_primitive_sequence': observed,
            'complete_elf_sha256': sha256(actual).hexdigest(),
            'retained_ELF_functions_forbidden': True, 'host_struct_pack_target_forbidden': True,
            'eighteen_primitive_bridge_still_hosted': True}, indent=2) + '\n')

    def test_bad_pin_and_unregistered_worker_refuse_before_mapping(self):
        from hepta import hia_machine_elf as elf, hia_native_helpers as helpers
        with patch.object(fields, '_installed_json_image', side_effect=AssertionError('image mapped')):
            with self.assertRaises(ValueError):
                fields.installed_object_fields(self.fields_manifest, '0' * 64)
        with patch.object(helpers, '_SCOPE_OWNER', (os.getpid(), threading.get_ident())), \
                patch.object(helpers, '_ACTIVE', None), \
                patch.object(fields, '_installed_json_image', side_effect=AssertionError('image mapped')):
            with self.assertRaisesRegex(ValueError, 'outside the pinned worker bundle'):
                with fields.native_object_fields_scope(self.object_manifest, self.fields_manifest,
                        self.fields_pin, vars(elf)):
                    self.fail('unregistered Worker field scope entered')

    def test_foreign_struct_namespace_refuses_without_changing_old_owner(self):
        from hepta import hia_machine_elf as elf
        from hepta.hia_machine_object_selection import installed_machine_object
        namespace = dict(vars(elf))
        namespace['struct'] = object()
        old = installed_machine_object(self.object_manifest, namespace)
        self.assertIs(old.global_value('struct'), namespace['struct'])
        with self.assertRaisesRegex(ValueError, 'original struct namespace'):
            with fields.native_object_fields_scope(self.object_manifest, self.fields_manifest,
                    self.fields_pin, namespace):
                self.fail('foreign struct scope entered')

    def test_warm_source_change_cannot_replace_qualified_mapping(self):
        with tempfile.TemporaryDirectory() as temporary:
            source = Path(temporary) / 'object_fields.hepta'
            raw = fields.SOURCE.read_bytes()
            source.write_bytes(raw)
            with patch.object(fields, 'SOURCE', source):
                before = fields.installed_object_fields(self.fields_manifest, self.fields_pin)
                self.assertIs(before, self.image)
                source.write_bytes(raw + b'\n')
                with self.assertRaisesRegex(ValueError, 'source identity mismatch'):
                    fields.installed_object_fields(self.fields_manifest, self.fields_pin)
                source.write_bytes(raw)
                self.assertIs(fields.installed_object_fields(self.fields_manifest, self.fields_pin), before)

    def test_sdist_wheel_installed_fields_and_ELF_execute_without_checkout(self):
        import subprocess
        import sys
        from hepta import hia_machine_elf as elf
        from tools.hia_selfhost_contract import CONTRACT_PATH, file_digests

        case = self.root / 'installed-fields'
        case.mkdir()
        source = case / 'source'
        source.mkdir()
        for name in {*file_digests(), CONTRACT_PATH, 'setup.py', 'pyproject.toml', 'MANIFEST.in'}:
            target = source / name
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes((ROOT / name).read_bytes())

        processes = []
        def run(label, arguments, cwd, env=None):
            result = subprocess.run(arguments, cwd=cwd, env=env, capture_output=True, timeout=60)
            (case / (label + '.stdout')).write_bytes(result.stdout)
            (case / (label + '.stderr')).write_bytes(result.stderr)
            processes.append({'label': label, 'argv': arguments, 'cwd': str(cwd),
                'returncode': result.returncode, 'stdout_sha256': sha256(result.stdout).hexdigest(),
                'stderr_sha256': sha256(result.stderr).hexdigest()})
            (case / 'processes.original.json').write_text(json.dumps(processes, indent=2) + '\n')
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            return result

        run('sdist', [sys.executable, '-B', 'setup.py', 'sdist', '--dist-dir', str(case / 'sdist')], source)
        archive, = (case / 'sdist').glob('*.tar.gz')
        run('wheel', [sys.executable, '-B', '-m', 'pip', 'wheel', '--no-cache-dir', '--no-deps',
            '--no-index', '--no-build-isolation', '--wheel-dir', str(case / 'wheels'), str(archive)], case)
        wheel, = (case / 'wheels').glob('*.whl')
        installed = case / 'installed'
        run('install', [sys.executable, '-B', '-m', 'pip', 'install', '--no-cache-dir', '--no-deps',
            '--no-index', '--target', str(installed), str(wheel)], case)

        code = b'\xe8\0\0\0\0\xc3\xc3'
        symbols = [dict(name='entry', offset=0, size=6, **{'global': True}),
                   dict(name='local_helper', offset=6, size=1, **{'global': False})]
        relocations = [dict(offset=1, symbol='external', type=4, addend=-4)]
        expected = {
            'python': {p.relative_to(ROOT).as_posix(): sha256(p.read_bytes()).hexdigest()
                       for p in sorted((ROOT / 'hepta').rglob('*.py')) if '_data' not in p.parts},
            'field_source_sha256': sha256(fields.SOURCE.read_bytes()).hexdigest(),
            'field_image_sha256': self.image.image_sha256,
            'records': [{'format': fmt,
                         'values': [{'bytes_hex': value.hex()} if type(value) is bytes else value
                                    for value in values],
                         'expected_hex': struct.pack(fmt, *values).hex()} for fmt, values in CASES],
            'code_hex': code.hex(), 'symbols': symbols, 'relocations': relocations,
            'elf_hex': elf._reference_write_elf_object(code, symbols, relocations).hex(),
        }
        request = case / 'expected.json'
        request.write_text(json.dumps(expected, sort_keys=True))
        script = case / 'installed-child.py'
        script.write_text(INSTALLED_FIELDS_CHILD)
        env = {key: value for key, value in os.environ.items()
               if not key.startswith('HEPTA_HIA_') and key != 'PYTHONPATH'}
        env['PATH'] = ''
        result = run('installed-execution', [sys.executable, '-I', '-S', '-B', str(script),
            str(installed), str(self.object_manifest), str(self.fields_manifest), self.fields_pin,
            str(request)], case, env)
        observed = json.loads(result.stdout)
        self.assertEqual(observed['status'], 'INSTALLED_NATIVE_OBJECT_FIELDS_PASS')
        self.assertEqual(observed['record_cases'], len(CASES))
        self.assertEqual(set(observed['actual_format_sequence']), {1, 2, 3, 4})
        self.assertGreater(len(observed['actual_format_sequence']), len(CASES))
        self.assertEqual(observed['elf_sha256'], sha256(bytes.fromhex(expected['elf_hex'])).hexdigest())
        self.assertEqual(observed['field_image_sha256'], self.image.image_sha256)
        self.assertEqual(observed['refused'], ['bad-pin', 'changed-installed-source', 'missing-installed-source'])
        self.assertTrue(observed['authoring_and_subprocess_forbidden'])
        self.assertTrue(observed['retained_ELF_and_host_pack_forbidden'])
        self.assertTrue(observed['installed_modules_only'])
        self.assertTrue(observed['isolated_without_site_and_empty_PATH'])
        self.assertTrue(observed['eighteen_primitive_bridge_still_hosted'])
        (case / 'report.original.json').write_text(json.dumps(observed, indent=2, sort_keys=True) + '\n')


INSTALLED_FIELDS_CHILD = r'''
import ctypes
from contextlib import ExitStack
from hashlib import sha256
import importlib.abc
import json
import os
from pathlib import Path
import struct
import subprocess
import sys
from unittest.mock import patch

installed, object_manifest, field_manifest, pin, request = sys.argv[1:]
installed = Path(installed).resolve(strict=True)
sys.path.insert(0, str(installed))

class NoCheckout(importlib.abc.MetaPathFinder):
    def find_spec(self, fullname, path=None, target=None):
        if fullname in ('tools', 'tests') or fullname.startswith(('tools.', 'tests.')):
            raise AssertionError('installed field execution imported checkout code: ' + fullname)

sys.meta_path.insert(0, NoCheckout())
expected = json.loads(Path(request).read_bytes())
for name, digest in expected['python'].items():
    assert sha256((installed / name).read_bytes()).hexdigest() == digest
actual_python = {p.relative_to(installed).as_posix()
                 for p in (installed / 'hepta').rglob('*.py') if '_data' not in p.parts}
assert actual_python == set(expected['python'])

from hepta import hia_object_fields_native as fields, hia_machine_elf as elf
from hepta.hia_core_lowering_native import LoweringSession
from hepta.hia_machine_object_native import _call_arguments
from hepta.hia_machine_object_selection import SELECTOR

source = fields.SOURCE.resolve(strict=True)
assert source.is_relative_to(installed / 'hepta' / '_data')
assert sha256(source.read_bytes()).hexdigest() == expected['field_source_sha256']
formats, primitives, refused = [], [], []

def forbidden(*args, **kwargs):
    raise AssertionError('installed field execution borrowed an authoring child or retained ELF owner')

original_primitive = LoweringSession._primitive
def primitive(session, opcode, arguments, vector):
    if opcode == 6:
        target = session.value(arguments[0])
        if target is struct.pack:
            raise AssertionError('installed HIA object owner called host struct.pack')
        if target is _call_arguments and session.value(arguments[2]) is struct.pack:
            raise AssertionError('installed HIA long-call bridge called host struct.pack')
    primitives.append(opcode)
    return original_primitive(session, opcode, arguments, vector)

with patch.object(subprocess, 'Popen', side_effect=forbidden):
    with ExitStack() as guard:
        guard.enter_context(patch.object(LoweringSession, '_primitive', primitive))
        guard.enter_context(patch.dict(os.environ, {SELECTOR: object_manifest}))
        for name in ('_reference_name', '_reference_exact_int', '_reference_write_elf_object'):
            guard.enter_context(patch.object(elf, name, side_effect=forbidden))
        with fields.native_object_fields_scope(object_manifest, field_manifest, pin, vars(elf)) as owner:
            image = owner._fields_image
            assert image.image_sha256 == expected['field_image_sha256']
            original_entry = image._entry
            def entry(source_pointer, length, *arguments):
                wire = ctypes.string_at(source_pointer, length)
                formats.append(int.from_bytes(wire[8:16], 'little'))
                return original_entry(source_pointer, length, *arguments)
            with patch.object(image, '_entry', entry):
                for row in expected['records']:
                    values = tuple(bytes.fromhex(value['bytes_hex']) if type(value) is dict else value
                                   for value in row['values'])
                    assert image.pack(row['format'], *values) == bytes.fromhex(row['expected_hex'])
                actual = elf.write_elf_object(bytes.fromhex(expected['code_hex']),
                                             expected['symbols'], expected['relocations'])
                assert actual == bytes.fromhex(expected['elf_hex'])
    assert primitives and set(formats) == {1, 2, 3, 4}
    assert len(formats) > len(expected['records'])

    try:
        fields.installed_object_fields(field_manifest, '0' * 64)
    except ValueError:
        refused.append('bad-pin')
    else:
        raise AssertionError('incorrect installed manifest pin was accepted')

    original = source.read_bytes()
    try:
        source.write_bytes(original + b'\n')
        try:
            fields.installed_object_fields(field_manifest, pin)
        except ValueError:
            refused.append('changed-installed-source')
        else:
            raise AssertionError('changed installed HIA source was accepted')
        source.write_bytes(original)
        source.unlink()
        try:
            fields.installed_object_fields(field_manifest, pin)
        except FileNotFoundError:
            refused.append('missing-installed-source')
        else:
            raise AssertionError('missing installed source fell back to a checkout')
    finally:
        source.write_bytes(original)
    assert fields.installed_object_fields(field_manifest, pin).image_sha256 == image.image_sha256

for name, module in tuple(sys.modules.items()):
    if name == 'hepta' or name.startswith('hepta.'):
        assert Path(module.__file__).resolve().is_relative_to(installed), (name, module.__file__)
assert not any(name in ('tools', 'tests') or name.startswith(('tools.', 'tests.')) for name in sys.modules)
assert sys.flags.isolated and sys.flags.no_site and os.environ['PATH'] == ''
print(json.dumps({'status': 'INSTALLED_NATIVE_OBJECT_FIELDS_PASS',
    'record_cases': len(expected['records']), 'actual_format_sequence': formats,
    'actual_primitive_sequence': primitives, 'field_image_sha256': image.image_sha256,
    'field_source_sha256': sha256(source.read_bytes()).hexdigest(),
    'elf_sha256': sha256(actual).hexdigest(), 'refused': refused,
    'authoring_and_subprocess_forbidden': True, 'retained_ELF_and_host_pack_forbidden': True,
    'installed_modules_only': True, 'isolated_without_site_and_empty_PATH': True,
    'eighteen_primitive_bridge_still_hosted': True}, sort_keys=True))

'''
