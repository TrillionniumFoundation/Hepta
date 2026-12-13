"""Current pure-HIA helper workspace, complete retained packets and ABI controls."""
from __future__ import annotations
import argparse
import ast
import copy
from hashlib import sha256
import json
from pathlib import Path
import re
import struct
import subprocess
import sys
from types import SimpleNamespace
import unittest
from tools.qualify_hia_borrowed_native import NativeBuild, Custody, completed, execute, ENV, pin, canonical
from tools import generate_hia_scalar_helper_release as release
from tools import generate_hia_scalar_workspace_pipeline as carrier
from tools import hia_scalar_helper_cases as cases
from tools.hia_native_cold_preseed import ROOT_NAMES
from tools.hia_borrowed_history import read_history as borrowed_history
from tools.generate_hia_scalar_helper_history import FIXTURE

ROOT = Path(__file__).resolve().parents[1]
BUFFER_OBSERVER = 'tests/hia_scalar_helper_buffer_observer.py'
SCALAR_TEST = 'tests/test_hia_scalar_workspace_pipeline.py'
INVALID, NO_SPACE = 0xffffffff, 0xfffffffe


def definitions(raw, names, namespace):
    selected = [node for node in ast.parse(raw).body if isinstance(node, ast.FunctionDef) and node.name in names]
    if {node.name for node in selected} != set(names) or len(selected) != len(names):
        raise ValueError('complete retained helper definition inventory differs')
    exec(compile(ast.fix_missing_locations(ast.Module(body=selected, type_ignores=[])),
                 '<complete-retained-helper-definitions>', 'exec'), namespace)
    return namespace


def literal(raw, name):
    rows = [node.value for node in ast.parse(raw).body if isinstance(node, ast.Assign)
            and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name)
            and node.targets[0].id == name]
    if len(rows) != 1 or type(ast.literal_eval(rows[0])) is not str:
        raise ValueError('complete original helper observer literal differs')
    return ast.literal_eval(rows[0]).encode()


def retained_method(raw, class_name, name, scope):
    classes = [node for node in ast.parse(raw).body if isinstance(node, ast.ClassDef)
               and node.name == class_name]
    if len(classes) != 1:
        raise ValueError('complete retained helper class differs')
    methods = [node for node in classes[0].body if isinstance(node, ast.FunctionDef) and node.name == name]
    if len(methods) != 1:
        raise ValueError('complete retained helper method differs')
    method = methods[0]
    exec(compile(ast.fix_missing_locations(ast.Module(body=[method], type_ignores=[])),
                 '<complete-original-helper-method>', 'exec'), scope)
    return scope[name], {'source_git_commit': cases.COMMIT,
        'source': pin(raw), 'class': class_name, 'method': name,
        'complete_ast_sha256': sha256(ast.dump(method, include_attributes=False).encode()).hexdigest(),
        'original_body_unchanged': True, 'whole_original_suite_qualified': False}


class Qualification:
    def __init__(self, output):
        self.root = ROOT.resolve(strict=True)
        self.output = Path(output).absolute()
        self.output.mkdir(mode=0o700, parents=True, exist_ok=False)
        self.calls = self.output / 'calls'
        self.calls.mkdir(mode=0o700)
        self.custody = Custody()
        self.report = {'schema': 'hepta.hia.scalar-helper-native-component.v1', 'passed': False,
            'calls': [], 'builds': [], 'workspace_cases': [], 'workspace_refusals': [], 'buffer_cases': [],
            'complete_original_suite_qualified': False, 'historical_qualification_transferred': False,
            'whole_cold_qualified': False, 'installation_qualified': False,
            'whole_native_delivery_qualified': False}
        self.save()

    def save(self):
        (self.output / 'REPORT.json').write_bytes(canonical(self.report))

    def owned(self, label, command, *, cwd=None, raw=None, timeout=30):
        child, owner = execute(command, cwd=cwd or self.output, env=ENV, output=self.calls,
                               label=label, raw=raw, timeout=timeout)
        self.report['calls'].append({'label': label, 'argv': command,
            'input': None if raw is None else pin(raw), 'stdout': pin(child.stdout),
            'stderr': pin(child.stderr), 'returncode': child.returncode, 'process_owner': owner})
        self.save()
        completed(child, owner)
        return child, owner

    def buffer(self, label, image, raw, *, capacity=4096, scratch=1 << 20, words=(), fill=0xa5):
        directory = self.output / ('buffer-' + label)
        directory.mkdir(mode=0o700)
        source = directory / 'input.bin'
        source.write_bytes(raw)
        def binding(path):
            return {'path': str(path), **pin(self.custody.read(path))}
        request = {'image': binding(image), 'input': binding(source), 'capacity': capacity,
                   'scratch': scratch, 'initial_words': list(words), 'fill': fill}
        encoded = canonical(request)
        request_path = directory / 'REQUEST.json'
        request_path.write_bytes(encoded)
        self.custody.read(request_path)
        child, owner = self.owned('buffer-' + label, [sys.executable, '-I', '-S', '-B',
            str(self.root / BUFFER_OBSERVER), str(self.root), str(directory), sha256(encoded).hexdigest()],
            cwd=directory, timeout=30)
        if not owner['preparation_completed'] or child.stderr:
            raise ValueError('actual helper-buffer observation failed: ' + label)
        observed = json.loads(child.stdout)
        output = self.custody.read(directory / 'output.bin')
        if observed['output_bytes'] != len(output) or observed['output_sha256'] != sha256(output).hexdigest():
            raise ValueError('complete native helper output differs')
        self.report['buffer_cases'].append({'label': label, **observed})
        self.save()
        return observed['status_u32'], output

    def build(self):
        for name in (*release.SOURCES, release.RECIPE, FIXTURE, BUFFER_OBSERVER,
                     'tools/qualify_hia_scalar_helper_native.py', SCALAR_TEST):
            self.custody.read(self.root / name)
        if self.custody.read(self.root / release.RECIPE) != release.build_recipe(self.root).binary():
            raise ValueError('complete helper release DAG differs')
        self.retained = cases.history(self.root)
        self.positive = cases.positives(self.root)
        self.negative = cases.refusals(self.root)
        self.prefix, self.holes = carrier.template(root=self.root)
        for module in tuple(sys.modules.values()):
            file = getattr(module, '__file__', None)
            if file is not None:
                path = Path(file).absolute()
                if path.is_relative_to(self.root) and path.suffix == '.py':
                    self.custody.read(path)
        self.head = subprocess.check_output(['git', '--no-replace-objects', '-C', str(self.root),
                                              'rev-parse', 'HEAD'], timeout=30).decode().strip()
        roots = []
        for name in ROOT_NAMES:
            path = self.root / 'native/bootstrap/linux-x86_64/bin' / name
            raw = self.custody.read(path)
            committed = subprocess.check_output(['git', '--no-replace-objects', '-C', str(self.root),
                'cat-file', 'blob', self.head + ':' + path.relative_to(self.root).as_posix()], timeout=30)
            if raw != committed:
                raise ValueError('current committed native root differs')
            roots.append({'name': name, 'path': str(path), **pin(raw)})
        receipt = self.output / 'roots.json'
        receipt.write_bytes(canonical({'bootstrap': roots, 'source_head': self.head}))
        self.custody.read(receipt)
        self.builders, products = [], []
        extra = ('examples/hia_bootstrap/scalar_helper_module_frontend.hepta',
                 'examples/hia_bootstrap/scalar_module_object.hepta')
        for index in range(2):
            b = NativeBuild(self.root, self.output / ('build-' + str(index + 1)), receipt, self.custody)
            parts = [b.flat(Path(path).stem) for path in release.PARTS]
            for path in extra:
                b.flat(Path(path).stem)
            packer = b.flat(Path(carrier.PACKER).stem)
            wide = b.tool('native_controller_filter_packer', 'v1')
            packed = b.invoke('helper-wide-packer', wide, b'HIAFLT01' + struct.pack('<Q', len(packer)) + packer)
            packed_path = b.publish('helper-packer', packed, True)
            wire = struct.pack('<8Q', carrier.MAGIC, 5, *map(len, parts), 0) + b''.join(parts)
            actual = b.invoke('helper-workspace-product', packed_path, wire)
            expected, offset = bytearray(self.prefix), len(self.prefix)
            for role, part in zip(carrier.ROLES, parts, strict=True):
                struct.pack_into('<i', expected, self.holes[role], offset - self.holes[role] - 4)
                offset += len(part)
            struct.pack_into('<2Q', expected, 96, offset, offset)
            expected += b''.join(parts)
            if actual != expected:
                raise ValueError('complete independent helper product bytes differ')
            products.append(b.publish(release.OUTPUTS[0], actual, True))
            self.builders.append(b)
            self.report['builds'].append({'path': str(b.output), 'native_invocations': len(b.record['invocations']),
                'product': pin(actual), 'flats': {name + ':' + profile: pin(raw) for (name, profile), raw in b.flats.items()}})
            self.save()
        if (self.custody.read(products[0]) != self.custody.read(products[1])
                or self.builders[0].flats != self.builders[1].flats):
            raise ValueError('two independent complete helper constructions differ')
        self.product = products[0]

    def image(self, stem):
        b = self.builders[0]
        candidates = [(profile, raw) for (name, profile), raw in b.flats.items() if name == stem]
        if len(candidates) != 1:
            raise ValueError('one actual helper image required')
        profile, raw = candidates[0]
        path = b.products_dir / (stem + '-' + profile + '.flat')
        if self.custody.read(path) != raw:
            raise ValueError('actual retained flat image differs')
        return path

    def workspaces(self):
        original = self.custody.read(self.root / SCALAR_TEST)
        trace_source = literal(original, 'COMPONENT_OBSERVER')
        u64_source = literal(original, 'FULL_WIDTH_OBSERVER')
        trace, full = self.output / 'original-trace-observer.py', self.output / 'original-u64-observer.py'
        trace.write_bytes(trace_source)
        full.write_bytes(u64_source)
        self.custody.read(trace)
        self.custody.read(full)
        for label, document, expected in self.positive:
            directory = self.output / label
            directory.mkdir(mode=0o700)
            raw = canonical(document)
            (directory / 'input.bin').write_bytes(raw)
            child, owner = self.owned('compile-' + label, [str(self.product), 'entry'], raw=raw)
            if not owner['preparation_completed'] or child.stderr or len(child.stdout) < 4096:
                raise ValueError('actual helper workspace refused: ' + label)
            result = directory / 'pipeline.elf'
            result.write_bytes(child.stdout)
            self.custody.read(result)
            roles = dict(zip(carrier.ROLES, release.PARTS, strict=True))
            request = {'mode': 'trace', 'entry': 'entry', 'images': {
                role: {'path': str(self.image(Path(path).stem)),
                       'sha256': sha256(self.custody.read(self.image(Path(path).stem))).hexdigest()}
                for role, path in roles.items()}}
            (directory / 'request.json').write_bytes(canonical(request))
            self.custody.read(directory / 'request.json')
            traced, trace_owner = self.owned('trace-' + label,
                [sys.executable, '-I', '-B', str(trace), str(self.root), str(directory)], cwd=directory, timeout=15)
            if not trace_owner['preparation_completed'] or traced.stderr:
                raise ValueError('complete original trace failed: ' + label)
            linked, obj = directory / 'trace-linked.elf', directory / 'module-0.o'
            if self.custody.read(linked) != child.stdout:
                raise ValueError('actual separate native stages disagree with syscall product')
            loader = self.custody.read(self.root / 'hepta/hia_json_preflight_native.py')
            actual, actual_owner = self.owned('u64-' + label, [sys.executable, '-I', '-B', str(full),
                str(self.root), str(linked), str(obj), sha256(self.custody.read(linked)).hexdigest(),
                sha256(self.custody.read(obj)).hexdigest(), sha256(loader).hexdigest(), str(expected)],
                cwd=directory, timeout=2)
            if not actual_owner['preparation_completed'] or actual.stderr:
                raise ValueError('actual complete scalar u64 result failed: ' + label)
            observed = json.loads(actual.stdout)
            if observed['actual_result_u64'] != expected:
                raise ValueError('complete scalar u64 value differs')
            self.report['workspace_cases'].append({'label': label, 'expected_u64': expected,
                'linked': pin(child.stdout), 'trace': json.loads(traced.stdout), 'observation': observed})
            self.save()
        for label, document in self.negative:
            child, owner = self.owned('workspace-refuse-' + label, [str(self.product), 'entry'], raw=canonical(document))
            if child.returncode == 0 or child.stdout:
                raise ValueError('helper workspace accepted undeclared finite input: ' + label)
            self.report['workspace_refusals'].append({'label': label, 'returncode': child.returncode})
            self.save()

    def packets(self):
        from hepta.hia_agent_assembly import _render_assembly_document
        from hepta.hia_json_decode_native import arena_sizes
        from hepta.hia_json_preflight_native import MAX_NODES, MAX_DEPTH
        raw = self.retained['tests/test_hia_scalar_helper_native_packet.py']
        scope = definitions(raw, ('wire', 'envelope', 'scalar_core', 'independent_packet'),
            {'copy': copy, 'json': json, 'struct': struct, 'OUTPUT_LIMIT': 1 << 20,
             'INPUT_SCHEMA': 'hepta.hia.module-json.v1', '_render_assembly_document': _render_assembly_document,
             'TYPE_WORDS': {'u64': 1, 'usize': 2, 'u32': 3, 'u8': 4, 'bool': 5, 'u16': 10}})
        cls = next(node for node in ast.parse(raw).body if isinstance(node, ast.ClassDef)
                   and node.name == 'ScalarHelperPacketNativeTests')
        method = next(node for node in cls.body if isinstance(node, ast.FunctionDef)
                      and node.name == 'test_native_original_type_effect_words_names_and_limits')
        exec(compile(ast.fix_missing_locations(ast.Module(body=[method], type_ignores=[])),
                     '<complete-original-helper-packet-method>', 'exec'), scope)
        current = self
        class CurrentBuffers(unittest.TestCase):
            def packet_case(self, label, payload, *, expected=None, exception=None, **options):
                nodes, depth = options.get('max_nodes', MAX_NODES), options.get('max_depth', MAX_DEPTH)
                arena, keys = arena_sizes(len(payload), nodes, depth)
                status, output = current.buffer('packet-' + label,
                    current.image('scalar_helper_module_frontend'), payload,
                    capacity=max(1 << 20, keys), scratch=arena, fill=0,
                    words=((40, 0), (48, nodes), (56, depth)))
                if exception is None:
                    self.assertEqual(status, len(expected))
                    self.assertEqual(output[:status], expected)
                    return output[:status]
                statuses = {OverflowError: (0xfffffffe, 0xfffffffa),
                            ValueError: (0xffffffff, 0xfffffffc, 0xfffffffb)}
                self.assertIn(status, statuses[exception])
                return None
        scope[method.name](CurrentBuffers())
        self.report['complete_retained_packet_method'] = {
            'source_git_commit': cases.COMMIT,
            'source_path': 'tests/test_hia_scalar_helper_native_packet.py',
            'source': pin(raw), 'method': method.name,
            'complete_ast_sha256': sha256(ast.dump(method, include_attributes=False).encode()).hexdigest(),
            'original_body_unchanged': True, 'whole_original_suite_qualified': False}
        self.save()

    def objects(self):
        from hepta.hia_agent_assembly import assemble_program
        from hepta.hia_program_runtime import _Machine, _Owner, _View
        old = self.retained['tests/test_hia_scalar_modules_native.py']
        legacy = definitions(old, ('reference', 'object_tables', 'library_source', 'independent_packet', 'write_json'),
            {'_Machine': _Machine, '_Owner': _Owner, '_View': _View,
             'LIMIT': 1 << 20, 'struct': struct, 'json': json, 'sha256': sha256})
        helper = self.retained['tests/test_hia_scalar_helper_modules_native.py']
        compiler = borrowed_history(self.root)['examples/hia_bootstrap/selfhost.hepta'].decode()
        spans = re.findall(r'^fn f96\(.*?(?=^fn |\Z)', compiler, re.S | re.M)
        if len(spans) != 1:
            raise ValueError('complete original compiler integer function differs')
        def compiler_helper_workspace():
            return None, {'original_functions': {'integer_type': {'source_text': spans[0]}}}
        scope = definitions(helper, ('independent_helper_packet', 'actual_integer_source', 'caller_source'),
            {'struct': struct, 'compiler_helper_workspace': compiler_helper_workspace,
             'INVALID': INVALID, 'NO_SPACE': NO_SPACE, 'sha256': sha256})
        original_reference = legacy['reference']
        checked = assemble_program(self.custody.read(self.root / 'examples/hia_bootstrap/scalar_helper_module_object.hepta'))
        serial = 0
        vm_rows = []
        current = self
        def comparison_reference(program, payload, capacity=4096, workspace=1 << 20):
            nonlocal serial
            serial += 1
            expected = original_reference(program, payload, capacity, workspace)
            actual = current.buffer('object-vm-' + str(serial), current.image('scalar_helper_module_object'),
                                    payload, capacity=capacity, scratch=workspace)
            if actual != expected:
                raise ValueError('complete native object/retained VM buffers differ')
            vm_rows.append({'input': pin(payload), 'capacity': capacity, 'scratch': workspace,
                            'status': expected[0], 'full_output': pin(expected[1]),
                            'original_vm_limits': {'steps': 50000000, 'heap': 64 << 20, 'calls': 256}})
            return expected
        legacy['reference'] = comparison_reference
        scope['legacy'] = SimpleNamespace(**legacy)
        class CurrentObject(unittest.TestCase):
            def raw_call(self, payload, *, capacity=4096, label):
                return current.buffer('object-original-' + label,
                    current.image('scalar_helper_module_object'), payload, capacity=capacity)
        case = CurrentObject()
        case.checked = checked
        methods = []
        for class_name, name in (
            ('ScalarHelperModuleSourceTests', 'test_Core_VM_declared_effect_symbol_and_atomic_refusals'),
            ('ScalarHelperModuleNativeTests', 'test_native_VM_correspondence_full_width_effects_and_atomic_refusal')):
            call, record = retained_method(helper, class_name, name, scope)
            call(case)
            methods.append(record)

        class CurrentEmitter:
            def __init__(self, stem):
                self.stem, self.calls = stem, 0
            def emit_module(self, payload):
                self.calls += 1
                status, output = current.buffer('interface-' + self.stem + '-' + str(self.calls),
                    current.image(self.stem), payload)
                if status in (INVALID, NO_SPACE):
                    if output != b'\xa5' * len(output):
                        raise AssertionError('object refusal wrote supplied output')
                    raise ValueError('invalid helper module declaration')
                if not 64 < status <= len(output) or output[status:] != b'\xa5' * (len(output) - status):
                    raise AssertionError('complete helper object extent differs')
                return output[:status]
        class CurrentLinker:
            def __init__(self):
                self.calls = 0
            def link(self, objects, entry):
                self.calls += 1
                frame = struct.pack('<4Q', int.from_bytes(b'HIALNK01', 'little'), len(objects), len(entry), 0)
                frame += entry + b''.join(struct.pack('<Q', len(obj)) + obj for obj in objects)
                status, output = current.buffer('interface-link-' + str(self.calls),
                    current.image('elf_static_linker'), frame, capacity=65536, scratch=16 << 20)
                if status in (INVALID, NO_SPACE):
                    if output != b'\xa5' * len(output):
                        raise AssertionError('link refusal wrote supplied output')
                    raise ValueError('symbols or relocations')
                if not 64 < status <= len(output) or output[status:] != b'\xa5' * (len(output) - status):
                    raise AssertionError('complete linked helper output differs')
                return output[:status]
        case.folder = self.output
        case.selected = {'object': SimpleNamespace(native=CurrentEmitter('scalar_helper_module_object')),
                         'v1_object': SimpleNamespace(native=CurrentEmitter('scalar_module_object')),
                         'linker': SimpleNamespace(native=CurrentLinker())}
        call, record = retained_method(helper, 'ScalarHelperModuleNativeTests',
            'test_effect_signature_and_v1_namespace_cannot_resolve_each_other', scope)
        call(case)
        methods.append(record)
        for path in (self.output / 'interface-matches').iterdir():
            self.custody.read(path)
        self.report['complete_retained_object_methods'] = methods
        self.report['object_vm_full_buffers'] = vm_rows
        self.report['matching_effect_namespace_only'] = True
        self.report['v1_v2_protocols_disjoint'] = True
        from hepta.hia_agent_assembly import _render_assembly_document
        from hepta.hia_json_decode_native import arena_sizes
        from hepta.hia_json_preflight_native import MAX_NODES, MAX_DEPTH
        packet_raw = self.retained['tests/test_hia_scalar_helper_native_packet.py']
        span = re.findall(rb'(?ms)^fn f47\([^\n]*\n.*?^end\n', compiler.encode())
        if len(span) != 1:
            raise ValueError('complete original f47 source span differs')
        packet_scope = definitions(packet_raw, ('real_f47_dependency_document', 'envelope', 'wire', 'independent_packet'),
            {'COMPILER_SOURCE': SimpleNamespace(read_bytes=lambda: compiler.encode()),
             'COMPILER_SOURCE_SHA256': sha256(compiler.encode()).hexdigest(),
             'F47_SHA256': sha256(span[0]).hexdigest(), 'assemble_program': assemble_program,
             'sha256': sha256, 're': re, 'copy': copy, 'json': json, 'struct': struct,
             'OUTPUT_LIMIT': 1 << 20, 'INPUT_SCHEMA': 'hepta.hia.module-json.v1',
             '_render_assembly_document': _render_assembly_document,
             'TYPE_WORDS': {'u64': 1, 'usize': 2, 'u32': 3, 'u8': 4, 'bool': 5, 'u16': 10}})
        document, evidence = packet_scope['real_f47_dependency_document']()
        envelope = packet_scope['envelope'](document, exports=[{'local': 'f47', 'symbol': 'f47'}])
        payload = packet_scope['wire'](envelope)
        expected = packet_scope['independent_packet'](envelope)
        arena, keys = arena_sizes(len(payload), MAX_NODES, MAX_DEPTH)
        status, output = self.buffer('f47-complete-representation', self.image('scalar_helper_module_frontend'),
            payload, capacity=max(1 << 20, keys), scratch=arena, fill=0,
            words=((40, 0), (48, MAX_NODES), (56, MAX_DEPTH)))
        if status != len(expected) or output[:status] != expected:
            raise ValueError('complete original f47 packet representation differs')
        refused = self.buffer('f47-outside-object-profile', self.image('scalar_helper_module_object'),
                              expected, capacity=1 << 20)
        if refused != (INVALID, b'\xa5' * (1 << 20)):
            raise ValueError('helper object accepted the excluded complete f47 dependency closure')
        self.report['original_f47_boundary'] = {**evidence,
            'complete_functions': len(document['functions']),
            'complete_blocks': sum(len(fn['blocks']) for fn in document['functions']),
            'packet': pin(expected), 'native_object_refused_untouched_output': True}
        self.save()

    def finish(self):
        self.custody.verify()
        if subprocess.check_output(['git', '--no-replace-objects', '-C', str(self.root),
                'rev-parse', 'HEAD'], timeout=30).decode().strip() != self.head:
            raise ValueError('current source HEAD changed during helper qualification')
        self.report.update(passed=True, source_base=self.head, product=pin(self.custody.read(self.product)),
            independent_builds_equal=True, complete_terminal_custody_equal=True,
            native_executable_invocations=sum(r['native_invocations'] for r in self.report['builds']) + len(self.report['calls']),
            custody=self.custody.report())
        self.save()
        return self.report


def qualify(output):
    current = Qualification(output)
    try:
        current.build()
        current.workspaces()
        current.packets()
        current.objects()
        return current.finish()
    except BaseException as error:
        current.report['error'] = {'type': type(error).__name__, 'message': str(error)}
        current.save()
        raise


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    result = qualify(args.output)
    print(json.dumps({name: result[name] for name in ('passed', 'product',
        'native_executable_invocations', 'independent_builds_equal', 'whole_native_delivery_qualified')}, sort_keys=True))
