"""Actual three-role primitive compilation and native shared-link execution.

Select an already built, current component manifest and the retained compiler:
HEPTA_HIA_PRIMITIVE_COMPONENT_MANIFEST and HEPTA_HIA_PRIMITIVE_COMPONENT_COMPILER.
HIA_PRIMITIVE_COMPONENT_EVIDENCE retains the actual inputs, native objects,
shared images, captures and refusal frames. These are component observations.
"""
from __future__ import annotations

from contextlib import ExitStack
import copy
import ctypes
from hashlib import sha256
import importlib
import json
import os
from pathlib import Path
import shutil
import struct
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from hepta import hia_primitive_program_selfhost as native
from hepta.hia_json_preflight_native import NativeHiaJsonImage
from hepta.hia_program_selfhost import SelfhostBuildRejected, _sealed_executable
from hepta.object_symbols import inspect_object_symbols

ROOT = Path(__file__).resolve().parents[1]


def value(name, typ):
    return {'name': name, 'type': typ}


def op(name, args=(), out=(), **attrs):
    return {'op': name, 'args': list(args), 'out': [value(*item) for item in out], 'attrs': attrs}


def const(name, typ, number):
    return op('const', out=((name, typ),), value=number)


def function(name='main', *, params=(), returns=('u32',), effects=(), operations=None, result='answer'):
    params = [value(*item) for item in params]
    return {'name': name, 'params': params, 'returns': list(returns), 'effects': list(effects),
        'entry': 'entry', 'blocks': [{'id': 'entry', 'params': copy.deepcopy(params),
            'ops': [const('answer', 'u32', 42)] if operations is None else operations,
            'term': {'op': 'ret', 'values': [] if result is None else [result]}}]}


def document(version=1, functions=None):
    return {'schema': 'hepta.hia.program.v' + str(version), 'module': 'primitive_component',
        'functions': [function()] if functions is None else functions}


def wire(doc):
    return json.dumps(doc, sort_keys=True, separators=(',', ':'), ensure_ascii=False).encode()


def resource_witness(version):
    """Independent data fixtures; each version's new operation changes a result."""
    effects = ('alloc', 'read', 'write', 'trap')
    operations = [const('size', 'usize', 8), const('zero', 'usize', 0), const('one', 'usize', 1),
        const('byte', 'u8', 42), op('buffer.new', ['size'], [('owner', 'buffer')]),
        op('borrow.mut', ['owner'], [('writer', 'mutbuf')])]
    others = []
    expected = 42
    answer_type = 'u8'
    if version == 1:
        operations += [op('buffer.store', ['writer', 'zero', 'byte'])]
    elif version == 2:
        operations += [op('buffer.fill', ['writer', 'byte'])]
    elif version == 3:
        operations += [op('buffer.store', ['writer', 'zero', 'byte']),
            op('buffer.move_within', ['writer', 'one', 'zero', 'one'])]
    elif version == 4:
        operations += [op('buffer.store', ['writer', 'one', 'byte']),
            op('buffer.swap', ['writer', 'zero', 'one'])]
    elif version == 5:
        operations += [op('buffer.new', ['size'], [('source', 'buffer')]),
            op('borrow.mut', ['source'], [('source_writer', 'mutbuf')]),
            op('buffer.store', ['source_writer', 'one', 'byte']), op('loan.end', ['source_writer']),
            op('borrow.read', ['source'], [('reader', 'readbuf')]),
            op('buffer.copy_range', ['writer', 'reader', 'zero', 'one', 'one']),
            op('loan.end', ['reader']), op('owner.drop', ['source'])]
    elif version == 6:
        operations += [op('buffer.fill_range', ['writer', 'zero', 'one', 'byte'])]
    elif version == 7:
        operations += [op('chain.empty', out=[('chain', 'chain')]),
            op('chain.is_empty', ['chain'], [('empty', 'bool')]), op('owner.drop', ['chain']),
            const('wrong', 'u8', 0), op('select', ['empty', 'byte', 'wrong'], [('chosen', 'u8')]),
            op('buffer.store', ['writer', 'zero', 'chosen'])]
    elif version == 8:
        helper = function('return_view', params=(('view', 'mutbuf'),), returns=('mutbuf',),
            operations=[], result='view')
        helper['return_loans'] = ['view']
        others.append(helper)
        operations += [op('call', ['writer'], [('returned', 'mutbuf')], function='return_view'),
            op('buffer.store', ['returned', 'zero', 'byte']), op('loan.end', ['returned'])]
    elif version == 9:
        expected = 0xfedcba9876543210
        answer_type = 'u64'
        operations += [const('word', 'u64', expected), op('buffer.store.u64.le', ['writer', 'zero', 'word'])]
    opcode = 'buffer.load.u64.le' if version == 9 else 'buffer.load'
    operations += [op(opcode, ['writer', 'one' if version == 3 else 'zero'], [('answer', answer_type)]),
        op('loan.end', ['writer']), op('owner.drop', ['owner'])]
    main = function(returns=(answer_type,), effects=effects, operations=operations)
    return document(version, [main, *others]), expected, answer_type


class PrimitiveSelfhostSourceTests(unittest.TestCase):
    def test_generated_native_sources_and_fixed_transport_match(self):
        from hepta.hia_agent_assembly import render_assembly
        from tools.generate_hia_primitive_selfhost_frontend import document as frontend
        from tools.generate_hia_primitive_selfhost_cli import document as packer, template, SOURCE, METADATA
        self.assertEqual(render_assembly(frontend()).encode(),
            (ROOT / 'examples/hia_bootstrap/core_primitive_json_frontend.hepta').read_bytes())
        self.assertEqual(render_assembly(packer()).encode(), (ROOT / SOURCE).read_bytes())
        metadata = json.loads((ROOT / METADATA).read_bytes())
        prefix, holes = template()
        self.assertEqual(metadata['prefix_hex'], prefix.hex())
        self.assertEqual(metadata['holes'], holes)
        self.assertEqual(metadata['native_pack_window_limit'], 1 << 20)
        self.assertEqual(metadata['compiler_workspace'], 1 << 20)
        self.assertFalse(metadata['whole_cold_qualified'])


class PrimitiveSelfhostNativeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        selected = os.environ.get('HEPTA_HIA_PRIMITIVE_COMPONENT_MANIFEST')
        compiler = os.environ.get('HEPTA_HIA_PRIMITIVE_COMPONENT_COMPILER')
        if not selected or not compiler:
            raise ValueError('explicit current component manifest and retained native compiler required')
        cls.manifest = Path(selected).absolute()
        cls.pin = sha256(cls.manifest.read_bytes()).hexdigest()
        cls.selected = native.NativePrimitiveCompiler(cls.manifest, cls.pin)
        evidence = os.environ.get('HIA_PRIMITIVE_COMPONENT_EVIDENCE')
        cls.temporary = tempfile.TemporaryDirectory(prefix='hia-primitive-component-') if not evidence else None
        cls.folder = Path(evidence) if evidence else Path(cls.temporary.name)
        if evidence:
            cls.folder.mkdir(mode=0o700, exist_ok=False)
        cls.records, cls.serial = [], 0
        from tools.qualify_hia_selfhost import compile_stage
        cls.linker_path, cls.linker_receipt = compile_stage(cls.folder, 'native-shared-linker', Path(compiler),
            (ROOT / 'examples/hia_bootstrap/elf_shared_linker.hepta').read_bytes())
        cls.linker_bytes = cls.linker_path.read_bytes()
        cls.linker = NativeHiaJsonImage(cls.linker_bytes, sha256(cls.linker_bytes).hexdigest())

    @classmethod
    def tearDownClass(cls):
        cls.selected.check()
        (cls.folder / 'observations.json').write_text(json.dumps({'scope': 'COMPONENT_ONLY',
            'manifest_sha256': cls.pin, 'observations': cls.records,
            'native_shared_linker_receipt': cls.linker_receipt,
            'whole_native_delivery_qualified': False, 'matching_cold_qualified': False},
            sort_keys=True, indent=2) + '\n')
        if cls.temporary is not None:
            cls.temporary.cleanup()

    def save(self, label, raw):
        type(self).serial += 1
        path = self.folder / (str(self.serial).zfill(3) + '-' + label)
        path.write_bytes(raw)
        return path

    def compile(self, doc, label):
        raw = doc if type(doc) is bytes else wire(doc)
        input_path = self.save(label + '.json', raw)
        target = input_path.with_suffix('.o')
        report = native.build_primitive_program_selfhost(raw, target,
            manifest=self.manifest, manifest_sha256=self.pin)
        result = target.read_bytes()
        self.assertEqual(report['artifact_sha256'], sha256(result).hexdigest())
        self.assertTrue(report['claims']['original_version_native_admission'])
        self.assertFalse(report['claims']['host_payload_parser_used'])
        self.assertFalse(report['claims']['matching_cold_qualified'])
        self.records.append({'name': label, 'input': str(input_path), 'report': report})
        return result

    def linked(self, raw, name='main', arguments=(), types=(), result_type=ctypes.c_uint32):
        inp = ctypes.create_string_buffer(raw, len(raw))
        out = ctypes.create_string_buffer(b'\xa5' * (1 << 20), 1 << 20)
        state = ctypes.create_string_buffer(1 << 20)
        size = self.linker._entry(inp, len(raw), out, len(out), state, len(state))
        self.assertTrue(64 < size <= len(out), size)
        self.assertEqual(inp.raw, raw)
        binary = out.raw[:size]
        self.assertEqual(out.raw[size:], b'\xa5' * (len(out) - size))
        path = self.save('linked.so', binary)
        path.chmod(0o500)
        dll = ctypes.CDLL(str(path), mode=os.RTLD_LOCAL | os.RTLD_NOW)
        entry = getattr(dll, name)
        entry.argtypes, entry.restype = list(types), result_type
        observed = entry(*arguments)
        self.records.append({'native_link_and_execution': str(path), 'object_sha256': sha256(raw).hexdigest(),
            'shared_sha256': sha256(binary).hexdigest(), 'entry': name, 'arguments': list(arguments),
            'observed': observed, 'native_linker_sha256': sha256(self.linker_bytes).hexdigest(),
            'host_compiler_or_linker_used': False})
        return observed

    def refused(self, doc, label, *, phase=1):
        raw = doc if type(doc) is bytes else wire(doc)
        path = self.save(label + '.json', raw)
        with self.assertRaises(SelfhostBuildRejected):
            native.build_primitive_program_selfhost(raw, path.with_suffix('.o'),
                manifest=self.manifest, manifest_sha256=self.pin)
        self.assertFalse(path.with_suffix('.o').exists())
        self.selected.check()
        fd, _ = _sealed_executable(self.selected._executable)
        try:
            observed = subprocess.run(['/proc/self/fd/' + str(fd)], input=raw,
                capture_output=True, env={'PATH': ''}, pass_fds=(fd,), timeout=20)
        finally:
            os.close(fd)
            self.selected.check()
        self.assertEqual((observed.returncode, observed.stdout), (2, b''))
        self.assertEqual(len(observed.stderr), 24)
        magic, stage, status = struct.unpack('<8s2Q', observed.stderr)
        self.assertEqual((magic, stage), (b'HIAPERR1', phase))
        self.save(label + '.stderr', observed.stderr)
        self.records.append({'name': label, 'input': str(path), 'rejected_before_publication': True,
            'native_stage': stage, 'native_status': status})

    def test_nine_versions_return_42_through_native_linker(self):
        for version in range(1, 10):
            with self.subTest(version=version):
                obj = self.compile(document(version), 'constant-v' + str(version))
                self.assertEqual(self.linked(obj), 42)

    def test_actual_resource_feature_execution_and_original_version_rejection(self):
        for version in range(1, 10):
            doc, expected, typ = resource_witness(version)
            with self.subTest(version=version):
                obj = self.compile(doc, 'resource-v' + str(version))
                self.assertEqual(self.linked(obj, result_type=ctypes.c_uint64 if typ == 'u64' else ctypes.c_uint8), expected)
                if version > 1:
                    doc['schema'] = 'hepta.hia.program.v' + str(version - 1)
                    self.refused(doc, 'future-opcode-in-v' + str(version - 1))

    def test_native_exports_sort_actual_string_values_and_preserve_explicit_subset(self):
        names = ['zeta', 'a9', 'aa', 'A', '_entry', 'a']
        fns = [function(name, operations=[const('answer', 'u32', index + 11)]) for index, name in enumerate(names)]
        doc = document(1, fns)
        obj = self.compile(doc, 'sorted-exports')
        symbols = inspect_object_symbols(obj, 'ELF64', 62)
        self.assertEqual(symbols['defined'], frozenset(names))
        for index, name in enumerate(names):
            self.assertEqual(self.linked(obj, name), index + 11)
        doc['exports'] = ['zeta', 'a']
        obj = self.compile(doc, 'explicit-subset')
        self.assertEqual(inspect_object_symbols(obj, 'ELF64', 62)['defined'], frozenset({'zeta', 'a'}))
        self.assertEqual(self.linked(obj, 'a'), 16)

    def test_public_scalar_calls_and_full_u32_boundary(self):
        from tests.test_hia_agent_entry import fixture
        doc = fixture()
        doc['schema'] = 'hepta.hia.program.v1'
        obj = self.compile(doc, 'scalar-calls')
        for name in ('calculate', 'caller'):
            for argument in (0, 1, 0xffffffff):
                self.assertEqual(self.linked(obj, name, (argument,), (ctypes.c_uint32,)), (argument + 1) & 0xffffffff)

    def test_host_program_parser_verifier_emitter_and_vm_are_forbidden(self):
        raw = wire(document(1))
        loads = json.loads
        def metadata_only(value, *args, **kwargs):
            if value == raw or value == raw.decode():
                raise AssertionError('host decoded submitted program')
            return loads(value, *args, **kwargs)
        names = ('hepta.hia_program.verify_program', 'hepta.hia_program._decode',
            'hepta.hia_agent_assembly.assemble_program', 'hepta.hia_program_composite.elaborate_program',
            'hepta.hia_program_native.emit_program_machine', 'hepta.hia_machine_elf.write_elf_object',
            'hepta.hia_program_runtime.execute_program')
        # Import before replacing functions: another module's import-time alias
        # must not retain a mock after this control has restored the originals.
        for name in names:
            importlib.import_module(name.rpartition('.')[0])
        with ExitStack() as stack:
            for name in names:
                stack.enter_context(patch(name, side_effect=AssertionError('forbidden host semantics: ' + name)))
            stack.enter_context(patch.object(json, 'loads', side_effect=metadata_only))
            obj = self.compile(raw, 'host-semantics-forbidden')
        self.assertEqual(self.linked(obj), 42)

    def test_escaped_json_schema_and_noncanonical_spacing_are_native_inputs(self):
        raw = json.dumps(document(1), indent=2).encode().replace(b'"schema"', b'"\\u0073chema"')
        self.assertEqual(self.linked(self.compile(raw, 'escaped-schema')), 42)

    def test_duplicate_keys_malformed_json_and_future_namespace_refuse(self):
        raw = wire(document(1))
        self.refused(raw[:-1] + b',"schema":"hepta.hia.program.v1"}', 'duplicate-root-key')
        self.refused(raw[:-1], 'truncated-json')
        doc = document(1)
        doc['schema'] = 'hepta.hia.program.v10'
        self.refused(doc, 'future-schema')
        doc = document(2)
        doc['types'] = []
        self.refused(doc, 'legacy-nominal-collision')

    def test_ssa_effect_and_resource_refusals_cannot_reach_emission(self):
        doc = document(1)
        doc['functions'][0]['blocks'][0]['term']['values'] = ['missing']
        self.refused(doc, 'undefined-value')
        doc, _, _ = resource_witness(1)
        doc['functions'][0]['effects'] = []
        self.refused(doc, 'undeclared-effects')
        doc, _, _ = resource_witness(1)
        doc['functions'][0]['blocks'][0]['ops'] = [row for row in doc['functions'][0]['blocks'][0]['ops'] if row['op'] != 'loan.end']
        self.refused(doc, 'drop-with-active-loan')

    def test_scalar_export_arity_and_function_capacity_remain_bounded(self):
        doc = document(1, [function('entry_' + str(i)) for i in range(128)])
        obj = self.compile(doc, '128-exports')
        self.assertEqual(len(inspect_object_symbols(obj, 'ELF64', 62)['defined']), 128)
        self.assertEqual(self.linked(obj, 'entry_127'), 42)
        doc['functions'].append(function('too_many'))
        self.refused(doc, '129-functions', phase=2)
        unit = function(params=(('input', 'unit'),))
        self.refused(document(1, [unit]), 'unit-public-parameter', phase=3)

    def test_operator_pin_complete_prefix_and_embedded_image_are_checked(self):
        with self.assertRaises(SelfhostBuildRejected):
            native.NativePrimitiveCompiler(self.manifest, '0' * 64)
        original = json.loads(self.manifest.read_bytes())
        raw = (self.manifest.parent / original['executable_path']).read_bytes()
        for label, offset in (('transport', 180), ('image', len(raw) - 1)):
            directory = self.folder / ('changed-' + label)
            directory.mkdir(mode=0o700)
            modified = bytearray(raw)
            modified[offset] ^= 1
            (directory / original['executable_path']).write_bytes(modified)
            value = copy.deepcopy(original)
            value['executable_sha256'] = sha256(modified).hexdigest()
            manifest = directory / 'manifest.json'
            manifest.write_text(json.dumps(value))
            with self.assertRaises(SelfhostBuildRejected):
                native.NativePrimitiveCompiler(manifest, sha256(manifest.read_bytes()).hexdigest())
        old = self.folder / 'old-default-manifest.json'
        value = copy.deepcopy(original)
        value['profile'] = 'hepta.hia.program.selfhost-elf-linux-x86_64.v1'
        old.write_text(json.dumps(value))
        with self.assertRaises(SelfhostBuildRejected):
            native.NativePrimitiveCompiler(old, sha256(old.read_bytes()).hexdigest())

    def test_input_budget_and_existing_output_have_no_fallback(self):
        for invalid in ({}, bytearray(b'{}'), b'', b' ' * ((8 << 20) + 1)):
            with self.assertRaises(SelfhostBuildRejected):
                self.selected.compile(invalid)
        path = self.save('existing.o', b'owned-by-another-publisher')
        before = path.stat()
        with self.assertRaises(SelfhostBuildRejected):
            native.build_primitive_program_selfhost(wire(document(1)), path,
                manifest=self.manifest, manifest_sha256=self.pin)
        self.assertEqual(path.read_bytes(), b'owned-by-another-publisher')
        self.assertEqual((path.stat().st_dev, path.stat().st_ino), (before.st_dev, before.st_ino))

    def test_actual_sealed_process_trace_contains_no_hosted_runtime(self):
        external = os.environ.get('HIA_PRIMITIVE_COMPONENT_TRACE_RECEIPT')
        if external:
            receipt = json.loads(Path(external).read_bytes())
            original = Path(receipt['original_report']['path']).read_bytes()
            self.assertEqual({'bytes': len(original), 'sha256': sha256(original).hexdigest()},
                {key: receipt['original_report'][key] for key in ('bytes', 'sha256')})
            report = json.loads(original)
            self.assertTrue(report['passed'])
            self.assertFalse(report['matching_cold_qualified'])
            self.assertFalse(report['whole_native_delivery_qualified'])
            for key, observed in report['capture'].items():
                self.assertEqual(receipt[key], observed)
            self.assertEqual(receipt['executable_sha256'], report['executable_sha256'])
            self.assertEqual(receipt['input_sha256'], report['input_sha256'])
            self.assertEqual(receipt['executable_sha256'], self.selected.value['executable_sha256'])
            self.assertEqual(receipt['input_sha256'], sha256(wire(document(1))).hexdigest())
            self.assertEqual(receipt['returncode'], 0)
            self.assertEqual(receipt['stderr'], {'bytes': 0, 'sha256': sha256(b'').hexdigest()})
            self.assertEqual(receipt['execve'], 1)
            self.assertEqual(receipt['execveat'], 0)
            self.assertTrue(receipt['process_group_terminal'])
            raw = Path(receipt['retained_local_trace']).read_bytes()
            self.assertEqual({'bytes': len(raw), 'sha256': sha256(raw).hexdigest()}, receipt['trace'])
            self.assertEqual(raw.count(b'execve('), 1)
            self.assertEqual(raw.count(b'execveat('), 0)
            self.assertNotIn(b'python', raw)
            # The original remote trace is separate evidence, not an emulated
            # local ptrace pass. Recompile and bind its exact object locally.
            result, capture = self.selected.compile(wire(document(1)))
            self.assertEqual({'bytes': len(result), 'sha256': sha256(result).hexdigest()}, receipt['stdout'])
            self.records.append({'external_native_trace': receipt, 'local_same_object_capture': capture})
            self.assertEqual(self.linked(result), 42)
            return
        fd, _ = _sealed_executable(self.selected._executable)
        trace = self.folder / 'native-program.exec.trace'
        try:
            run = subprocess.run(['/usr/bin/strace', '-f', '-qq', '-s', '512',
                '-e', 'trace=execve,execveat', '-o', str(trace), '--', '/proc/self/fd/' + str(fd)],
                input=wire(document(1)), capture_output=True, env={'PATH': ''}, pass_fds=(fd,), timeout=20)
        finally:
            os.close(fd)
        self.assertEqual((run.returncode, run.stderr), (0, b''))
        text = trace.read_text()
        self.assertEqual(text.count('execve('), 1)
        self.assertEqual(text.count('execveat('), 0)
        self.assertNotIn('python', text)
        self.assertEqual(self.linked(run.stdout), 42)


if __name__ == '__main__':
    unittest.main()
