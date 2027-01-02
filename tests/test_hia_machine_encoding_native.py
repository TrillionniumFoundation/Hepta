"""Independent instruction observations and explicit native Code selection."""
from __future__ import annotations
import ast
from collections import Counter
from contextlib import ExitStack
import ctypes
from hashlib import sha256
import inspect
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from hepta import hia_machine_x64 as reference
from hepta.hia_machine_encoding_native import (
    SOURCE, SCHEMA, SELECTOR, COMMANDS, NativeMachineEncoding,
    installed_machine_encoding, selected_code_class)
from hepta.hia_agent_assembly import assemble_program, render_assembly
from hepta.hia_program_runtime import _Machine, _Owner, _View

DEVELOPMENT = 'HEPTA_HIA_MACHINE_ENCODING_DEVELOPMENT_MANIFEST'
COLD = 'HEPTA_HIA_MACHINE_ENCODING_COLD_REPORT'
EVIDENCE = 'HEPTA_HIA_MACHINE_ENCODING_FIXTURE_EVIDENCE'

# Byte-identical e09 source; parse both sides in the current interpreter.
# ast.dump intentionally changed empty-field presentation in CPython 3.13+.
RETAINED_SOURCE_SHA256 = '8795fb4e5034673401f5f6a5a60e57872c48a3982dbdcb4d3b8198ee7b3f41a9'

def cases():
    rows = []
    def add(name, operations, **options):
        rows.append({'id': name, 'operations': operations, 'options': options})
    instructions = [
        ('align', [32]), ('mov_rr', ['r15', 'r12']),
        ('load', ['r15', 'rsp', -(1 << 31)]), ('store', ['r12', (1 << 31) - 1, 'r9']),
        ('lea', ['r10', 'r12', -17]), ('load_u8', ['r9', 'rsp', 0]),
        ('store_u8', ['r12', 17, 'rsi']),
        *[(op, ['r9', 'r15']) for op in ('add', 'sub', 'and_', 'or_', 'xor', 'cmp', 'test', 'imul', 'imul_rr')],
        *[(op, ['r15']) for op in ('mul', 'imul_full', 'div', 'idiv', 'neg', 'bitnot', 'push', 'pop')],
        *[(op, []) for op in ('cqo', 'ret', 'leave', 'ud2')],
        ('setcc', ['ne', 'r11']), ('cmov', ['e', 'r10', 'r9']),
        ('shift_imm', ['sar', 'r9', 63]), ('shift_cl', ['shr', 'r10']),
        ('shl', ['r10', 0]), ('shr', ['r11', 17]), ('sar', ['r12', 'cl']),
    ]
    for swapped in (False, True):
        options = {'scratch_registers': {'r10': 'r11', 'r11': 'r10'}} if swapped else {}
        for index, instruction in enumerate(instructions):
            add(f'public-{int(swapped)}-{index}', [instruction], **options)
    for compact in (False, True):
        options = {'move_immediate': 'mov32_if_exact' if compact else 'movabs',
                   'alu_immediate': 'imm8_if_exact' if compact else 'imm32'}
        for index, value in enumerate((-(1 << 63), -1, 0, (1 << 32) - 1, 1 << 32, (1 << 64) - 1)):
            add(f'move-{int(compact)}-{index}', [('mov_imm', ['r9', value])], **options)
        for op in ('add', 'or', 'and', 'sub', 'xor', 'cmp'):
            for value in (-129, -128, 127, 128):
                add(f'alu-{int(compact)}-{op}-{value}', [('alu_imm', [op, 'r11', value])], **options)
    for condition in ('o', 'no', 'c', 'nc', 'z', 'nz', 'na', 'nbe', 's', 'ns', 'pe', 'po', 'nge', 'nl', 'ng', 'nle'):
        add('condition-' + condition, [('setcc', [condition, 'r15']), ('cmov', [condition, 'r8', 'r9'])])
    add('labels-calls-rel32', [('label', ['start']), ('jmp', ['end']), ('call', ['calloc']),
        ('jcc', ['ne', 'start']), ('label', ['end']), ('ret', [])])
    bad = [
        ('mov_rr', ['rax', 'eax']), ('mov_imm', ['rax', True]),
        ('mov_imm', ['rax', 1 << 64]), ('load', ['rax', 'r12', 1 << 31]),
        ('shift', ['shl', 'rax', 64]), ('alu_imm', ['bad', 'unknown', True]),
        ('jcc', ['unsupported', 'x']), ('cmov', ['e', 'rax', '[rcx]']),
        ('call', ['puts;system']), ('jmp', ['']), ('align', [True]),
    ]
    for index, operation in enumerate(bad):
        add('refusal-' + str(index), [operation])
    add('unresolved-label', [('jmp', ['missing'])])
    return rows

def observe(factory, row):
    value = factory(**row['options'])
    result = {'exception': None}
    try:
        for name, arguments in row['operations']:
            getattr(value, name)(*arguments)
        raw, relocations = value.finalize()
        result['final'] = {'bytes': raw.hex(), 'relocations': relocations}
        if value.finalize() != (raw, relocations):
            raise AssertionError('repeated finalize differs')
    except Exception as exc:
        result['exception'] = {'type': type(exc).__name__, 'message': str(exc)}
    result.update(data=value.data.hex(), labels=dict(value.labels), fixups=list(value.fixups),
                  relocations=[dict(item) for item in value.relocations])
    return result


def observe_foreign_alu(factory, values, immediate, rebind):
    code = factory()
    events = []
    class Truth:
        def __init__(self):
            self.count = 0
        def __bool__(self):
            self.count += 1
            answer = values[min(self.count - 1, len(values) - 1)]
            events.append(['truth', self.count, answer])
            if rebind and self.count == 3:
                def replacement(value):
                    events.append(['replacement_emit', value.hex()])
                code.emit = replacement
                events.append(['emit_rebound'])
            return answer
    truth = Truth()
    class Option:
        def __eq__(self, other):
            events.append(['option_equality', other])
            return truth
    code.alu_immediate = Option()
    error = None
    try:
        code.alu_imm('add', 'r10', immediate)
    except BaseException as exc:
        error = {'type': type(exc).__name__, 'message': str(exc)}
    return {'data_hex': code.data.hex(), 'events': events, 'exception': error,
            'labels': code.labels, 'fixups': code.fixups, 'relocations': code.relocations}

class MachineEncodingSourceTests(unittest.TestCase):
    def test_explicit_build_rejects_invalid_selections_before_core_or_manifest_reads(self):
        from hepta.hia_core_api import build_core
        pin = dict(encoding_manifest='/encoder.json', encoding_manifest_sha256='a' * 64)
        for changes in (
                {'encoding_manifest': None}, {'encoding_manifest_sha256': None},
                {'encoding_manifest': 'relative.json'}, {'encoding_manifest_sha256': 'A' * 64},
                {'encoding_manifest': '/a/../encoder.json'}, {'encoding_manifest_sha256': 0},
                {'kind': 'shared'}, {'target': 'aarch64-unknown-linux-gnu'}, {'linker': 'ld'},
                {'machine_plan': {}}, {'foreign_buffer_exports': ['x']}, {'scan_simd': 'avx2'},
                {'manifest': '/selfhost.json', 'manifest_sha256': 'a' * 64},
                {'backend': 'aarch64-direct'}, {'backend': 'complete-pipeline-source-object'},
                {'backend': 'selfhost', 'manifest': '/selfhost.json', 'manifest_sha256': 'b' * 64}):
            with self.subTest(changes=changes), patch.dict(os.environ, {}, clear=True), \
                    patch('hepta.hia_core_api.verify_core', side_effect=AssertionError('Core read')), \
                    patch('hepta.hia_native_helpers._read', side_effect=AssertionError('manifest read')), \
                    self.assertRaises(ValueError):
                build_core(None, None, **{**pin, **changes})
        for key in (SELECTOR, 'HEPTA_HIA_MACHINE_INSTRUCTIONS_MANIFEST',
                    'HEPTA_HIA_MACHINE_STATE_MANIFEST', 'HEPTA_HIA_MACHINE_PLAN_MANIFEST'):
            with self.subTest(key=key), patch.dict(os.environ, {key: '/ambient'}, clear=True), \
                    self.assertRaisesRegex(ValueError, 'otherwise unselected'):
                build_core(None, None, **pin)
        from hepta.hia_scalar_call_execution_scope import scalar_call_execution_scope, PROFILE
        with patch.dict(os.environ, {}, clear=True), scalar_call_execution_scope(PROFILE), \
                self.assertRaisesRegex(ValueError, 'otherwise unselected'):
            build_core(None, None, **pin)

    def test_retained_reference_methods_are_unchanged(self):
        frozen = (Path(__file__).with_name('fixtures') / 'hia_machine_x64_e09.py.txt').read_bytes()
        self.assertEqual(sha256(frozen).hexdigest(), RETAINED_SOURCE_SHA256)
        def code_class(source):
            return next(node for node in ast.parse(source).body
                        if isinstance(node, ast.ClassDef) and node.name == 'Code')
        expected = code_class(frozen)
        actual = code_class(inspect.getsource(reference))
        additions = [node for node in actual.body
                     if isinstance(node, ast.FunctionDef) and node.name == '__new__']
        self.assertEqual(len(additions), 1)
        self.assertFalse(any(isinstance(node, ast.FunctionDef) and node.name == '__new__'
                             for node in expected.body))
        actual.body = [node for node in actual.body if node not in additions]
        self.assertEqual(ast.dump(actual, include_attributes=False),
                         ast.dump(expected, include_attributes=False))

    def test_generated_HIA_and_independent_Core_observations(self):
        from tools.generate_hia_machine_encoding import document
        self.assertEqual(render_assembly(document()).encode(), SOURCE.read_bytes())
        program = assemble_program(SOURCE.read_bytes())
        function = program.as_dict()['functions'][0]
        resources = []
        def entry(source, size, output, output_size, workspace, workspace_size):
            packet = ctypes.string_at(source, size)
            owners = [_Owner(-1, bytearray(packet)),
                _Owner(-2, bytearray(ctypes.string_at(output, output_size))),
                _Owner(-3, bytearray(ctypes.string_at(workspace, workspace_size)))]
            machine = _Machine(program, 4_000_000, 16 << 20, None, 128)
            result = machine.invoke(function, [_View(owners[0], False),
                _View(owners[1], True), _View(owners[2], True)])[0]
            self.assertEqual(bytes(owners[0].data), packet)
            for destination, owner in ((output, owners[1]), (workspace, owners[2])):
                ctypes.memmove(destination, bytes(owner.data), len(owner.data))
            resources.append(machine.resources())
            return result
        owner = NativeMachineEncoding.__new__(NativeMachineEncoding)
        owner._entry, owner.calls = entry, Counter()
        selected = selected_code_class(owner)
        with patch.dict(os.environ, {SELECTOR: ''}):
            for row in cases():
                with self.subTest(case=row['id']):
                    self.assertEqual(observe(selected, row), observe(reference.Code, row))
        self.assertEqual(set(owner.calls), set(COMMANDS))
        self.assertEqual(len(cases()), 159)
        self.assertTrue(all(row['live_owners'] == row['live_local_loans'] == 0 for row in resources))

    def test_encoder_source_batch_exact_source_and_extent(self):
        from tools.build_hia_machine_encoding import _bundle, _result
        import struct
        source, name = SOURCE.read_bytes(), b'machine_encoding.hepta'
        def row(label, payload):
            return struct.pack('<3Q', len(label), 0o400, len(payload)) + label + payload
        wire = b'HIAREL01' + struct.pack('<2Q', 1, 0) + row(name, source)
        self.assertEqual(_bundle(source), wire)
        prefix = b'HIAREL01' + struct.pack('<2Q', 2, 0) + row(name, source)
        pair = prefix + row(name + b'.bin', b'image')
        self.assertEqual(_result(pair, source), b'image')
        for value in (b'', bytearray(source), bytes((1 << 20) + 1)):
            with self.assertRaises(ValueError):
                _bundle(value)
        for value in (wire, pair + b'x', pair[:-1], pair[1:], bytearray(pair),
                      pair.replace(source, b'!' + source[1:]), pair.replace(b'.bin', b'.bad'),
                      prefix + row(name + b'.bin', b''), prefix + row(name + b'.bin', bytes((1 << 20) + 1)),
                      prefix + row(name + b'.bin', b'image').replace(struct.pack('<Q', 0o400), bytes(8)),
                      pair.replace(struct.pack('<2Q', 2, 0), struct.pack('<2Q', 2, 1), 1)):
            with self.assertRaises(ValueError):
                _result(value, source)

    def test_selected_encoder_fails_closed_and_retains_child_failure(self):
        from tools.build_hia_machine_encoding import _compile, build
        with tempfile.TemporaryDirectory() as tmp:
            directory = Path(tmp)
            dest = directory / 'new-bundle'
            for kwargs in ({'source_builder_manifest': 'builder.json'},
                           {'source_builder_manifest_sha256': 'a' * 64}):
                with self.assertRaisesRegex(ValueError, 'selected together'):
                    build(dest, None, None, **kwargs)
            self.assertFalse(dest.exists())
            failures = (subprocess.CompletedProcess(['sealed', 'build'], 27, b'partial', b'failure'),
                        subprocess.CompletedProcess(['sealed', 'build'], 0, b'partial', b''),
                        subprocess.TimeoutExpired(['sealed', 'build'], 20, b'partial', b'timed-out'))
            for i, outcome in enumerate(failures):
                output = directory / str(i)
                output.mkdir()
                selection = {'manifest': b'manifest', 'image': b'never executed'}
                options = {'side_effect': outcome} if isinstance(outcome, BaseException) else {'return_value': outcome}
                with patch('subprocess.run', **options) as run, \
                        patch('hepta.hia_program_selfhost._sealed_executable',
                              side_effect=lambda _: (os.open(os.devnull, os.O_RDONLY), 15)), \
                        patch('tools.qualify_hia_selfhost.compile_stage', side_effect=AssertionError('fallback')), \
                        self.assertRaises((ValueError, subprocess.TimeoutExpired)):
                    _compile(output, selection, SOURCE.read_bytes(), 'a' * 64)
                self.assertEqual(run.call_count, 1)
                self.assertEqual(run.call_args.args[0][1:], ['build'])
                self.assertEqual(run.call_args.kwargs['timeout'], 20)
                self.assertEqual(run.call_args.kwargs['env'], {'PATH': ''})
                proof = output / 'native-source-builder'
                self.assertEqual((proof / 'stdout.hiapack').read_bytes(), b'partial')
                self.assertEqual((proof / 'stderr.bin').read_bytes(), outcome.stderr)
                self.assertEqual(json.loads((proof / 'receipt.json').read_bytes())['status'], 'FAILED')
                self.assertEqual(list(output.iterdir()), [proof])

    def test_encoder_manifest_published_last_and_withdrawn_on_input_drift(self):
        from tools.build_hia_machine_encoding import _publish, IMAGE
        files = {IMAGE: b'example', 'build.json': b'build', 'manifest.json': b'manifest'}
        with tempfile.TemporaryDirectory() as tmp, patch.dict(os.environ, {}, clear=True):
            output = Path(tmp)
            calls = []
            def check():
                calls.append(tuple(x for x in files if (output / x).exists()))
                if len(calls) == 2:
                    dest = output / 'build.json'
                    dest.unlink()
                    dest.write_bytes(b'other')
                    raise ValueError('input drift')
            with self.assertRaisesRegex(ValueError, 'input drift'):
                _publish(output, files, check)
            self.assertEqual(calls, [(), tuple(files)])
            self.assertEqual(list(output.iterdir()), [output / 'build.json'])
            self.assertEqual((output / 'build.json').read_bytes(), b'other')
            with self.assertRaises(ValueError):
                _publish(output, files, lambda: None)
            self.assertEqual(list(output.iterdir()), [output / 'build.json'])

    def test_cold_admission_precedes_build_output(self):
        from tools.build_hia_machine_encoding import build
        with tempfile.TemporaryDirectory() as temporary:
            directory = Path(temporary)
            compiler, cold = directory / 'compiler', directory / 'cold'
            compiler.write_bytes(b'explicitly-unqualified')
            cold.write_text('{"status":"DEVELOPMENT_ONLY"}')
            with self.assertRaisesRegex(ValueError, 'completed matching native cold'):
                build(directory / 'new-parent' / 'image', compiler, cold)
            with self.assertRaisesRegex(ValueError, 'completed matching native cold'):
                build(directory / 'new-parent' / 'image', compiler, cold,
                      source_builder_manifest=directory / 'builder.json',
                      source_builder_manifest_sha256='a' * 64)
            self.assertFalse((directory / 'new-parent').exists())

    def test_unselected_identity_and_subclasses_remain_original(self):
        with patch.dict(os.environ, {SELECTOR: ''}):
            self.assertIs(type(reference.Code()), reference.Code)
        class ForeignCode(reference.Code):
            def ret(self):
                self.emit(b'foreign')
        with patch.dict(os.environ, {SELECTOR: '/missing/explicit-native-manifest'}):
            code = ForeignCode()
            code.ret()
            self.assertEqual(code.data, b'foreign')
            with self.assertRaises(FileNotFoundError):
                reference.Code()


class MachineEncodingNativeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        development, cold = os.environ.get(DEVELOPMENT), os.environ.get(COLD)
        if development and cold:
            raise AssertionError('development image cannot override a requested cold report')
        evidence = os.environ.get(EVIDENCE)
        if evidence:
            cls.folder = Path(evidence).resolve()
            cls.folder.mkdir(parents=True, exist_ok=False)
        else:
            cls.temporary = tempfile.TemporaryDirectory(prefix='hia-machine-encoding-native-')
            cls.addClassCleanup(cls.temporary.cleanup)
            cls.folder = Path(cls.temporary.name)
        if cold:
            from tools.build_hia_machine_encoding import build
            report = json.loads(Path(cold).read_bytes())
            nested = json.loads(Path(report['nested_report']).read_bytes())
            compiler = Path(nested['generations'][-1]['produced_image'])
            cls.manifest = build(cls.folder / 'qualified', compiler, Path(cold))
            cls.scope = 'MATCHING_SOURCE_COLD_BUILD'
        elif development:
            cls.manifest = Path(development).resolve(strict=True)
            cls.scope = 'EXPLICIT_DEVELOPMENT_ONLY'
        else:
            raise unittest.SkipTest('requires explicit current cold report or development manifest')
        cls.native = installed_machine_encoding(str(cls.manifest))

    def selected(self, forbid_reference=True):
        stack = ExitStack()
        stack.enter_context(patch.dict(os.environ, {SELECTOR: str(self.manifest)}))
        if forbid_reference:
            for name, member in reference.Code.__dict__.items():
                if inspect.isfunction(member) and name not in {'__new__', '__init__', '_reg', 'emit', 'label'}:
                    stack.enter_context(patch.object(reference.Code, name,
                        side_effect=AssertionError('retained instruction encoder entered: ' + name)))
        return stack

    def test_ordinary_Code_constructor_enters_all_commands_without_retained_encoding(self):
        with patch.dict(os.environ, {SELECTOR: ''}):
            wanted = [observe(reference.Code, row) for row in cases()]
        self.native.calls.clear()
        with self.selected():
            for row, expected in zip(cases(), wanted):
                with self.subTest(case=row['id']):
                    self.assertEqual(observe(reference.Code, row), expected)
        self.assertEqual(set(self.native.calls), set(COMMANDS))

    def test_simd_packets_and_ordinary_ssa_forbid_hosted_simd_bytes(self):
        import random
        from hepta.hia_machine_encoding_native import SIMD_COMMANDS
        from hepta.hia_program import verify_program, execute_program
        from hepta.hia_program_native import emit_program_machine, compile_program_machine
        from hepta.hia_simd_x64 import SSE2
        from tests.test_hia_simd_x64 import exercise_simd, check_refused
        from tests.test_hia_u64_slp import scalar_document

        program = verify_program(scalar_document((7,)))
        with patch.dict(os.environ, {SELECTOR: ''}):
            wanted = reference.Code()
            assembly = exercise_simd(SSE2(wanted))
            scalar_owner_image = emit_program_machine(program, u64_slp='sse2')
        self.native.calls.clear()
        path = self.folder / 'ordinary-simd.so'
        with self.selected(), \
                patch.object(SSE2, '_hosted_rr', side_effect=AssertionError('hosted SIMD bytes')), \
                patch.object(SSE2, '_hosted_shift', side_effect=AssertionError('hosted SIMD bytes')):
            actual = reference.Code()
            exercise_simd(SSE2(actual))
            self.assertEqual(actual.data, wanted.data)
            self.assertEqual(set(self.native.calls), set(SIMD_COMMANDS))
            check_refused(self, self.native)
            image = emit_program_machine(program, u64_slp='sse2')
            self.assertEqual(image.text_bytes, scalar_owner_image.text_bytes)
            compile_program_machine(image, program=program, output=path, linker='ld',
                                    u64_slp='sse2')
        entry = ctypes.CDLL(str(path)).arithmetic_7
        entry.argtypes, entry.restype = [ctypes.c_uint64] * 5, ctypes.c_uint64
        rng = random.Random(1934)
        observations = []
        for arguments in [[rng.getrandbits(64) for _ in range(5)] for _ in range(64)]:
            expected = execute_program(program, 'arithmetic_7', arguments)['result']
            returned = entry(*arguments)
            self.assertEqual(returned, expected)
            observations.append({'arguments': arguments, 'expected': expected, 'returned': returned})
        (self.folder / 'ordinary-simd-observations.json').write_text(json.dumps({
            'instruction_comparisons': len(assembly) - 2, 'core_sha256': program.sha256,
            'native_command_entries': dict(self.native.calls),
            'simd_packing_host_fallback_forbidden': True,
            'image_sha256': sha256(path.read_bytes()).hexdigest(), 'cases': observations,
        }, sort_keys=True, indent=2) + '\n')

    def test_explicit_object_pin_no_fallback_and_clean_next_build(self):
        from hepta.hia_core_api import build_core
        from tests.test_hia_machine_plan import call_document
        document = call_document()
        digest = sha256(self.manifest.read_bytes()).hexdigest()
        options = dict(encoding_manifest=str(self.manifest), encoding_manifest_sha256=digest)
        with tempfile.TemporaryDirectory() as tmp, patch.dict(os.environ, {}, clear=True):
            folder = Path(tmp)
            old = build_core(document, folder / 'old.o')
            dest = folder / 'selected.o'
            with ExitStack() as stack:
                for name, member in reference.Code.__dict__.items():
                    if inspect.isfunction(member) and name not in {'__new__', '__init__', '_reg', 'emit', 'label'}:
                        stack.enter_context(patch.object(reference.Code, name,
                            side_effect=AssertionError('retained encoder entered: ' + name)))
                actual = build_core(document, dest, **options)
            self.assertEqual(actual['output'], str(dest))
            self.assertEqual(actual['artifact_sha256'], sha256(dest.read_bytes()).hexdigest())
            self.assertEqual(actual['machine_encoding'], {
                'manifest_sha256': digest, **{k: v for k, v in json.loads(
                    self.manifest.read_bytes()).items() if k != 'image_path'}})
            self.assertGreater(sum(actual['encoding_calls'].values()), 0)
            self.assertFalse(actual['claims']['fallback_used'])
            self.assertFalse(actual['claims']['native_execution_qualified'])
            self.assertFalse(actual['claims']['external_linker_used'])
            self.assertNotEqual(old['implementation_sha256'], actual['implementation_sha256'])
            self.assertEqual((folder / 'old.o').read_bytes(), dest.read_bytes())
            with self.assertRaisesRegex(ValueError, 'new output path'):
                build_core(document, dest, **options)
            with self.assertRaisesRegex(ValueError, 'manifest identity mismatch'):
                build_core(document, folder / 'bad.o', **{**options, 'encoding_manifest_sha256': '0' * 64})
            with reference.native_encoding_scope(), self.assertRaisesRegex(ValueError, 'active emission'):
                build_core(document, folder / 'bad.o', **options)
            self.assertFalse((folder / 'bad.o').exists())
            self.assertEqual((folder / 'old.o').read_bytes(), dest.read_bytes())
            ordinary = build_core(document, folder / 'again.o')
            self.assertEqual(old['implementation_sha256'], ordinary['implementation_sha256'])
            self.assertNotIn('machine_encoding', ordinary)
            self.assertIsNone(reference._selected_owner())

    def test_explicit_object_pin_rechecks_after_link_and_preserves_another_writer(self):
        from hepta.artifact_publication import publish_verified
        from hepta.hia_core_api import build_core
        from tests.test_hia_machine_plan import call_document
        for replaced in (False, True):
            with self.subTest(replaced=replaced), tempfile.TemporaryDirectory() as tmp, \
                    patch.dict(os.environ, {}, clear=True):
                folder = Path(tmp)
                dest, manifest = folder / 'program.o', folder / 'encoder.json'
                value = json.loads(self.manifest.read_bytes())
                value['image_path'] = str(self.manifest.parent / value['image_path'])
                manifest.write_text(json.dumps(value))
                digest = sha256(manifest.read_bytes()).hexdigest()

                def publish_then_change(stage, output, data):
                    result = publish_verified(stage, output, data)
                    self.assertEqual(output, dest)
                    manifest.write_bytes(manifest.read_bytes().replace(b'{', b'[', 1))
                    if replaced:
                        dest.unlink()
                        dest.write_bytes(b'other')
                    return result

                with patch('hepta.artifact_publication.publish_verified', publish_then_change), \
                        self.assertRaisesRegex(ValueError, 'encoding input changed'):
                    build_core(call_document(), dest, encoding_manifest=str(manifest),
                               encoding_manifest_sha256=digest)
                if replaced:
                    self.assertEqual(dest.read_bytes(), b'other')
                else:
                    self.assertFalse(dest.exists())
                self.assertIsNone(reference._selected_owner())

    def test_backend_identity_binds_actual_pinned_selection(self):
        from hepta import hia_program_native as backend
        from hepta.hia_program import verify_program
        from tests.test_hia_machine_plan import call_document
        checked = verify_program(call_document())
        with patch.dict(os.environ, {SELECTOR: ''}):
            old = backend.emit_program_machine(checked)
        with self.selected():
            actual = backend.emit_program_machine(checked)
            self.assertEqual(actual.implementation_sha256, backend._implementation_hash())
        self.assertEqual(actual.object_bytes, old.object_bytes)
        self.assertNotEqual(actual.implementation_sha256, old.implementation_sha256)
        original_render = backend._Emitter.render
        def foreign_render(emitter):
            os.environ[SELECTOR] = '/missing/changed-after-capture'
            return original_render(emitter)
        with self.selected(), patch.object(backend._Emitter, 'render', foreign_render):
            frozen = backend.emit_program_machine(checked)
        self.assertEqual(frozen.object_bytes, actual.object_bytes)
        self.assertEqual(frozen.implementation_sha256, actual.implementation_sha256)

    def test_cached_image_rebinds_package_source_and_rejects_forged_source(self):
        from hepta import hia_machine_encoding_native as bridge
        with tempfile.TemporaryDirectory() as temporary:
            directory = Path(temporary)
            source = directory / 'machine_encoding.hepta'
            source.write_bytes(SOURCE.read_bytes())
            with patch.object(bridge, 'SOURCE', source):
                self.assertIs(installed_machine_encoding(str(self.manifest)), self.native)
                source.write_bytes(source.read_bytes() + b'\n')
                with self.assertRaisesRegex(ValueError, 'source identity mismatch'):
                    installed_machine_encoding(str(self.manifest))
                source.unlink()
                with self.assertRaises(FileNotFoundError):
                    installed_machine_encoding(str(self.manifest))
            forged = json.loads(self.manifest.read_bytes())
            forged['source_sha256'] = '0' * 64
            path = directory / 'forged.json'
            path.write_text(json.dumps(forged))
            with self.assertRaisesRegex(ValueError, 'source identity mismatch'):
                installed_machine_encoding(str(path))


    def test_foreign_ALU_truth_error_and_emit_binding_order(self):
        rows = [
            ([False, False, False], 7, False),
            ([False, True, False], 7, False),
            ([False, False, True], 7, False),
            ([False, True, False], 128, False),
            ([False, False, False], 7, True),
        ]
        with patch.dict(os.environ, {SELECTOR: ''}):
            expected = [observe_foreign_alu(reference.Code, *row) for row in rows]
        with self.selected():
            for row, wanted in zip(rows, expected):
                with self.subTest(values=row):
                    self.assertEqual(observe_foreign_alu(reference.Code, *row), wanted)

    def test_actual_installed_wheel_without_authoring_or_source_fallback(self):
        from hepta.hia_agent_contract import DISCOVERY_FILES, NATIVE_SOURCE_FILES, PUBLICATION_BUILD_FILES, SOURCE_BUILD_FILES, COMPILER_BUILD_FILES, SCALAR_LEAF_BUILD_FILES, BACKEND_BUILD_FILES, EMITTER_BUILD_FILES, BYTE_WRAPPER_BUILD_FILES, MACHINE_OBJECT_BUILD_FILES, EXECUTION_OBSERVATION_BUILD_FILES, CONTINUATION_BUILD_FILES, OBJECT_VALIDATION_FILES
        from tests.test_hia_machine_plan import call_document
        root = Path(__file__).resolve().parents[1]
        case = self.folder / 'installed-control'
        case.mkdir()
        source = case / 'source'
        source.mkdir()
        shutil.copytree(root / 'hepta', source / 'hepta', ignore=shutil.ignore_patterns('__pycache__'))
        resources = (tuple('docs/' + name for name in DISCOVERY_FILES) + NATIVE_SOURCE_FILES + PUBLICATION_BUILD_FILES + SOURCE_BUILD_FILES + COMPILER_BUILD_FILES + SCALAR_LEAF_BUILD_FILES) + BACKEND_BUILD_FILES + EMITTER_BUILD_FILES + BYTE_WRAPPER_BUILD_FILES + MACHINE_OBJECT_BUILD_FILES + EXECUTION_OBSERVATION_BUILD_FILES + CONTINUATION_BUILD_FILES + OBJECT_VALIDATION_FILES
        for name in (*resources, 'setup.py', 'pyproject.toml', 'MANIFEST.in'):
            target = source / name
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(root / name, target)
        packaging_python = os.environ.get('HEPTA_HIA_TEST_PACKAGING_PYTHON', sys.executable)
        wheels, installed = case / 'wheels', case / 'installed'
        records = []
        def command(arguments, label, *, env=None):
            result = subprocess.run(arguments, cwd=case, env=env, capture_output=True, timeout=120)
            (case / (label + '.stdout')).write_bytes(result.stdout)
            (case / (label + '.stderr')).write_bytes(result.stderr)
            records.append({'argv': arguments, 'returncode': result.returncode,
                'stdout_sha256': sha256(result.stdout).hexdigest(),
                'stderr_sha256': sha256(result.stderr).hexdigest()})
            (case / 'processes.json').write_text(json.dumps(records, indent=2, sort_keys=True) + '\n')
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            return result
        command([packaging_python, '-B', '-m', 'pip', 'wheel', '--no-cache-dir', '--no-deps',
            '--no-index', '--no-build-isolation', '--wheel-dir', str(wheels), str(source)], 'wheel-build')
        wheel, = wheels.glob('*.whl')
        command([packaging_python, '-B', '-m', 'pip', 'install', '--no-cache-dir', '--no-deps',
            '--no-index', '--target', str(installed), str(wheel)], 'wheel-install')
        inputs = case / 'core.json'
        inputs.write_text(json.dumps(call_document()))
        child = """import importlib.abc,inspect,json,os,sys
from hashlib import sha256
from pathlib import Path
sys.path.insert(0,sys.argv[1])
class NoTools(importlib.abc.MetaPathFinder):
    def find_spec(self,fullname,path=None,target=None):
        if fullname=='tools' or fullname.startswith('tools.'):
            raise AssertionError('installed encoding imported authoring tools')
sys.meta_path.insert(0,NoTools())
from hepta import hia_machine_x64 as reference
from hepta.hia_machine_encoding_native import SOURCE,SELECTOR,installed_machine_encoding
from hepta.hia_program import verify_program
from hepta.hia_program_native import emit_program_machine
assert Path(sys.argv[1]) in SOURCE.parents
def forbidden(*args,**kwargs):
    raise AssertionError('retained instruction encoder entered installed execution')
for name,member in tuple(reference.Code.__dict__.items()):
    if inspect.isfunction(member) and name not in {'__new__','__init__','_reg','emit','label'}:
        setattr(reference.Code,name,forbidden)
os.environ[SELECTOR]=sys.argv[2]
code=reference.Code()
code.mov_imm('rax',42)
code.ret()
assert code.finalize()[0]==bytes.fromhex('48b82a00000000000000c3')
machine=emit_program_machine(verify_program(json.loads(Path(sys.argv[3]).read_bytes())))
assert machine.object_bytes[:4]==b'\\x7fELF'
native=installed_machine_encoding(sys.argv[2])
assert native.calls['mov_imm']>0 and native.calls['rel32']>0
original=SOURCE.read_bytes()
SOURCE.write_bytes(original+b'\\n')
try:installed_machine_encoding(sys.argv[2])
except ValueError:pass
else:raise AssertionError('warm image hid changed installed source')
SOURCE.write_bytes(original)
SOURCE.unlink()
try:installed_machine_encoding(sys.argv[2])
except FileNotFoundError:pass
else:raise AssertionError('missing installed source used checkout fallback')
SOURCE.write_bytes(original)
print(json.dumps({'status':'INSTALLED_NATIVE_MACHINE_ENCODING_PASS',
 'image_sha256':native.image_sha256,'source_sha256':sha256(original).hexdigest(),
 'object_sha256':sha256(machine.object_bytes).hexdigest(),
 'isolated_without_site':bool(sys.flags.isolated and sys.flags.no_site),
 'empty_PATH':os.environ['PATH']=='','authoring_forbidden':True,
 'retained_encoding_forbidden':True,'native_calls':dict(native.calls)}))
"""
        script = case / 'installed-control.py'
        script.write_text(child)
        env = {key: value for key, value in os.environ.items() if not key.startswith('HEPTA_HIA_')}
        env.update(PATH='', PYTHONPATH='')
        result = command([sys.executable, '-I', '-S', '-B', str(script), str(installed),
                          str(self.manifest), str(inputs)], 'installed-execution', env=env)
        observed_result = json.loads(result.stdout)
        self.assertEqual(observed_result['status'], 'INSTALLED_NATIVE_MACHINE_ENCODING_PASS')
        self.assertTrue(observed_result['isolated_without_site'])


if __name__ == '__main__':
    unittest.main()
