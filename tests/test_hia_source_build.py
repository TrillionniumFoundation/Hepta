"""Independent HIA VM controls and real standalone source-bundle rebuilding."""
from __future__ import annotations

from contextlib import ExitStack, contextmanager, redirect_stderr, redirect_stdout
from hashlib import sha256
import io
import json
import os
from pathlib import Path
import re
import selectors
import shutil
import signal
import struct
import subprocess
import tempfile
import time
import unittest
from types import SimpleNamespace
from unittest.mock import patch

from hepta.hia_agent_assembly import assemble_program, render_assembly
from hepta.hia_program import execute_program
from tools.generate_hia_artifact_publication import document
from tools.generate_hia_source_build import (
    BUNDLE_MAGIC, PACK_MAGIC, IMAGE_AT, IMAGE_LIMIT, WIRE_LIMIT,
    POLICY_WORK_BYTES, COMPILER_WORK_BYTES, ROLE_NAMES, LAYOUT,
    policy_source, packer_source, template,
)
from tools.hia_selfhost_bulk import Body

ROOT = Path(__file__).resolve().parents[1]
POLICY = ROOT / 'examples/hia_bootstrap/source_build_policy.hepta'
PACKER = ROOT / 'examples/hia_bootstrap/source_build_packer.hepta'
PINNED_FILES = ('examples/hia_bootstrap/selfhost.hepta',
                'examples/hia_bootstrap/source_build_policy.hepta',
                'examples/hia_bootstrap/source_build_packer.hepta',
                'tools/generate_hia_source_build.py', 'tools/hia_source_build_syscalls.S')
SMALL = b'''hia-asm.v1 hepta.hia.program.v8 source_build_constant
fn f0(v0:readbuf,v1:mutbuf,v2:mutbuf) -> (u32) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf,v2:mutbuf)
  v3:u32 = const() {"value":7}
  ret(v3)
end
'''


def bundle(files):
    result = bytearray(struct.pack('<3Q', BUNDLE_MAGIC, len(files), 0))
    for name, mode, data in files:
        name = name.encode('ascii') if isinstance(name, str) else name
        result += struct.pack('<3Q', len(name), mode, len(data)) + name + data
    return bytes(result)


def unpack(raw):
    """An independent HIAREL01 output oracle, never part of the native runtime."""
    import io
    stream = io.BytesIO(raw)
    header = stream.read(24)
    if len(raw) > WIRE_LIMIT or len(header) != 24:
        raise ValueError('wire extent')
    magic, count, reserved = struct.unpack('<3Q', header)
    if magic != BUNDLE_MAGIC or reserved or not 1 <= count <= 256:
        raise ValueError('header')
    result = {}
    for _ in range(count):
        fields = stream.read(24)
        if len(fields) != 24:
            raise ValueError('entry header')
        n, mode, size = struct.unpack('<3Q', fields)
        if not 1 <= n <= 127 or mode != 0o400 or not 1 <= size <= IMAGE_LIMIT:
            raise ValueError('entry limits')
        name = stream.read(n)
        if len(name) != n or re.fullmatch(rb'[A-Za-z0-9][A-Za-z0-9._-]*', name) is None or name in result:
            raise ValueError('name')
        data = stream.read(size)
        if len(data) != size:
            raise ValueError('payload')
        result[name] = data
    if stream.read():
        raise ValueError('trailing bytes')
    return result


def expected_elf(images):
    prefix, holes = template()
    policy, compiler, packer = images
    result = bytearray(prefix + policy + compiler + packer)
    struct.pack_into('<Q', result, 96, len(result))
    struct.pack_into('<Q', result, 104, len(result))
    for name, at in holes.items():
        offset = len(prefix)
        if name in ('compiler_hole', 'packer_hole'):
            offset += len(policy)
        if name == 'packer_hole':
            offset += len(compiler)
        struct.pack_into('<i', result, at, offset - at - 4)
    return bytes(result)


def workspace(**words):
    raw = bytearray(IMAGE_AT + 1)
    for name, value in words.items():
        struct.pack_into('<Q', raw, int(name[1:]), value)
    return raw


def observe_policy(wire, work, *, output=b'', output_size=64, offsets=(), work_offsets=()):
    body, owners, views = Body(0), [], []
    for data, extent in ((wire, len(wire)), (output, output_size), (work, POLICY_WORK_BYTES)):
        owner = body.value('buffer', 'buffer.new', [body.const('usize', extent)])
        owners.append(owner)
        view = body.value('mutbuf', 'borrow.mut', [owner])
        for at, value in enumerate(data):
            if value:
                body.effect('buffer.store', [view, body.const('usize', at), body.const('u8', value)])
        if not views:
            body.effect('loan.end', [view])
            view = body.value('readbuf', 'borrow.read', [owner])
        views.append(view)
    status = body.value('u32', 'call', views, {'function': 'f0'})
    values = [body.value('u8', 'buffer.load', [views[1], body.const('usize', at)]) for at in offsets]
    values += [body.value('u8', 'buffer.load', [views[2], body.const('usize', at)]) for at in work_offsets]
    for view in views:
        body.effect('loan.end', [view])
    for owner in owners:
        body.effect('owner.drop', [owner])
    wrapper = ('hia-asm.v1 hepta.hia.program.v8 source_build_reference\n'
               'fn observe() -> (' + ','.join(['u32'] + ['u8'] * len(values)) +
               ') effects(alloc,read,write,trap) entry(b0)\nblock b0()\n' + body.text() +
               '  ret(' + ','.join([status, *values]) + ')\nend\n' + POLICY.read_text().split('\n', 1)[1])
    actual = execute_program(assemble_program(wrapper), 'observe', [], max_steps=4000000)
    assert actual['status'] == 'returned', actual
    return actual['values'][0], bytes(actual['values'][1:])


def vm_packer():
    images = (b'\xc3', b'\x90\xc3', b'\x90\x90\xc3')
    wire = struct.pack('<4Q', PACK_MAGIC, *map(len, images)) + b''.join(images)
    expected = expected_elf(images)
    b, owners, views = Body(0), [], []
    for data, extent in ((wire, len(wire)), (b'', len(expected)), (b'', 1), (expected, len(expected))):
        owner = b.value('buffer', 'buffer.new', [b.const('usize', extent)])
        owners.append(owner)
        view = b.value('mutbuf', 'borrow.mut', [owner])
        for at, value in enumerate(data):
            if value:
                b.effect('buffer.store', [view, b.const('usize', at), b.const('u8', value)])
        if len(views) in (0, 3):
            b.effect('loan.end', [view])
            view = b.value('readbuf', 'borrow.read', [owner])
        views.append(view)
    size = b.value('u32', 'call', views[:3], {'function': 'f0'})
    difference = b.value('u8', 'call', [views[1], views[3]], {'function': 'compare_all'})
    for view in views:
        b.effect('loan.end', [view])
    for owner in owners:
        b.effect('owner.drop', [owner])
    compare = '''def compare(o:mutbuf, s:readbuf) -> u8:
    i = 0
    difference = 0
    while i < length(s):
        difference = difference | (byte(o, i) ^ byte(s, i))
        i = i + 1
    return difference
'''
    compare = render_assembly(document(compare, 'comparison')).split('\n', 1)[1].replace('fn f0(', 'fn compare_all(')
    source = ('hia-asm.v1 hepta.hia.program.v8 source_packer_reference\n'
              'fn observe() -> (u32,u8) effects(alloc,read,write,trap) entry(b0)\nblock b0()\n' +
              b.text() + '  ret(' + size + ',' + difference + ')\nend\n' + compare + PACKER.read_text().split('\n', 1)[1])
    actual = execute_program(assemble_program(source), 'observe', [], max_steps=4000000)
    assert actual['status'] == 'returned' and actual['values'] == [len(expected), 0], actual

@contextmanager
def v2_capture_fixture():
    """Custody/selection model only: no assembler, project renderer or native code runs."""
    from tools import generate_hia_source_build as author
    from tools import capture_hia_agent_journal_generation as custody

    with tempfile.TemporaryDirectory(prefix='hia-source-build-v2-custody-') as directory:
        base = Path(directory)
        root, tools = base / 'checkout', base / 'executables'
        root.mkdir()
        tools.mkdir()
        required = {
            author.V2_SELF, author.V2_SYSCALLS, author.V2_CUSTODY, author.V2_WORKFLOW,
            'hepta/hia_agent_assembly.py', 'tools/generate_hia_artifact_publication.py',
            *author.V2_DEFAULT_SOURCE_PATHS,
        }
        raws = {name: ('# observed source ' + name + '\n').encode('ascii') for name in required}
        raws[author.V2_DEFAULT_SOURCE_PATHS[0]] = b'default policy\n'
        raws[author.V2_DEFAULT_SOURCE_PATHS[1]] = b'default packer\n'
        for name, raw in raws.items():
            path = root / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(raw)
        support = {
            'schema': 'hepta.hia.selfhost-core-support.v1', 'profile': custody.PROFILE,
            'source_identity': {'files': {name: sha256(raw).hexdigest() for name, raw in raws.items()}},
        }
        (root / 'docs').mkdir()
        (root / custody.SUPPORT).write_bytes(custody.encoded(support))
        executable_paths = {}
        for name in (*author.V2_TOOL_NAMES, 'python'):
            path = tools / name
            path.write_bytes(('not executed: ' + name + '\n').encode('ascii'))
            executable_paths[name] = str(path)

        def model_template(*, native_v2=False, observation=None):
            assert type(native_v2) is bool and observation is not None
            source = observation.assembly_source()
            observation.run(['as', '--64', 'model.S', '-o', 'model.o'],
                            check=True, capture_output=True)
            observation.run(['objcopy', '-O', 'binary', '-j', '.text', 'model.o', 'model.bin'],
                            check=True, capture_output=True)
            observation.check_output(['nm', '-n', 'model.o'], text=True)
            observation.check_output(['objdump', '-r', 'model.o'], text=True)
            prefix = bytes([0x90 if not native_v2 else 0xcc]) * 256
            holes = {'policy_initial_hole': 176, 'policy_hole': 180,
                     'compiler_hole': 188, 'packer_hole': 192}
            if native_v2:
                holes['assembly_hole'] = 184
            observation.template_complete(native_v2, source, prefix, holes)
            return prefix, holes

        def default_policy(*, observation=None):
            model_template(observation=observation)
            return 'default policy\n'

        def default_packer(*, observation=None):
            model_template(observation=observation)
            return 'default packer\n'

        with ExitStack() as stack:
            stack.enter_context(patch.object(author, 'ROOT', root))
            stack.enter_context(patch('shutil.which', side_effect=executable_paths.get))
            stack.enter_context(patch('sys.executable', executable_paths['python']))
            stack.enter_context(patch.object(author, 'template', side_effect=model_template))
            stack.enter_context(patch.object(author, 'policy_source', side_effect=default_policy))
            stack.enter_context(patch.object(author, 'packer_source', side_effect=default_packer))
            stack.enter_context(patch.object(author, 'document', side_effect=lambda text, name: text))
            stack.enter_context(patch.object(author, 'render_assembly', side_effect=lambda text: text))
            run = stack.enter_context(patch.object(
                author.subprocess, 'run',
                side_effect=lambda argv, **kwargs: subprocess.CompletedProcess(argv, 0, b'', b'')))
            child_output = stack.enter_context(patch.object(author.subprocess, 'check_output', return_value=''))
            stack.enter_context(redirect_stdout(io.StringIO()))
            yield SimpleNamespace(author=author, custody=custody, root=root, base=base,
                                  output=base / 'capture', run=run, check_output=child_output,
                                  executable_paths=executable_paths, raw_inputs=raws,
                                  model_template=model_template)


def generated_v2_model_sources():
    """Validate new author text through the real Core path with a fixed prefix."""
    from tools import generate_hia_source_build as author

    prefix = bytes([0x90]) * 256
    holes = {'policy_initial_hole': 176, 'policy_hole': 180, 'assembly_hole': 184,
             'compiler_hole': 188, 'packer_hole': 192}
    with patch.object(author, 'template', return_value=(prefix, holes)):
        policy = render_assembly(document(author.policy_source_v2(), 'source_build_v2_policy'))
        packer = render_assembly(document(author.packer_source_v2(), 'source_build_v2_packer'))
    return policy, packer, prefix, holes


def vm_v2_packer_result(packer_text, wire, expected, *, initial=None):
    """Independent complete-byte VM oracle; this does not execute a native image."""
    b, owners, views = Body(0), [], []
    for data, extent in ((wire, len(wire)), (b'' if initial is None else initial, len(expected)),
                         (b'', 1), (expected, len(expected))):
        owner = b.value('buffer', 'buffer.new', [b.const('usize', extent)])
        owners.append(owner)
        view = b.value('mutbuf', 'borrow.mut', [owner])
        for at, value in enumerate(data):
            if value:
                b.effect('buffer.store', [view, b.const('usize', at), b.const('u8', value)])
        if len(views) in (0, 3):
            b.effect('loan.end', [view])
            view = b.value('readbuf', 'borrow.read', [owner])
        views.append(view)
    size = b.value('u32', 'call', views[:3], {'function': 'f0'})
    difference = b.value('u8', 'call', [views[1], views[3]], {'function': 'compare_all'})
    for view in views:
        b.effect('loan.end', [view])
    for owner in owners:
        b.effect('owner.drop', [owner])
    compare = '''def compare(o:mutbuf, s:readbuf) -> u8:
    i = 0
    difference = 0
    while i < length(s):
        difference = difference | (byte(o, i) ^ byte(s, i))
        i = i + 1
    return difference
'''
    compare = render_assembly(document(compare, 'comparison')).split('\n', 1)[1].replace('fn f0(', 'fn compare_all(')
    source = ('hia-asm.v1 hepta.hia.program.v8 source_v2_packer_reference\n'
              'fn observe() -> (u32,u8) effects(alloc,read,write,trap) entry(b0)\nblock b0()\n' +
              b.text() + '  ret(' + size + ',' + difference + ')\nend\n' +
              compare + packer_text.split('\n', 1)[1])
    actual = execute_program(assemble_program(source), 'observe', [], max_steps=4000000)
    assert actual['status'] == 'returned', actual
    return actual['values']




class SourceBuilderSourceTests(unittest.TestCase):
    def test_complete_generated_sources_and_disjoint_fixed_layout(self):
        from tools.qualify_hia_selfhost import CAPACITY
        self.assertEqual(POLICY.read_text(), render_assembly(document(policy_source(), 'source_build_policy')))
        self.assertEqual(PACKER.read_text(), render_assembly(document(packer_source(), 'source_build_packer')))
        self.assertEqual(IMAGE_LIMIT, CAPACITY)
        self.assertEqual(COMPILER_WORK_BYTES, CAPACITY)
        regions = [(LAYOUT['ARGS'], 4096), (LAYOUT['WORK'], POLICY_WORK_BYTES),
                   (LAYOUT['COMPWORK'], COMPILER_WORK_BYTES), (LAYOUT['FRAME'], LAYOUT['FRAME_CAP']),
                   (LAYOUT['OUT'], WIRE_LIMIT), (LAYOUT['WIRE'], LAYOUT['WIRE_CAP'])]
        for (start, size), (following, _) in zip(regions, regions[1:]):
            self.assertEqual(start + size, following)
            self.assertEqual(start % 4096, 0)
        self.assertEqual(regions[-1][0] + regions[-1][1], LAYOUT['MAPSIZE'])

    def test_independent_vm_arguments_and_permanent_protocol_poison(self):
        args = struct.pack('<2Q', 1, 5) + b'build'
        self.assertEqual(observe_policy(args, workspace(), work_offsets=(8, 16)), (0, b'\x01\x01'))
        for changed in (args[:-1], struct.pack('<2Q', 2, 5) + b'build', struct.pack('<2Q', 1, 3) + b'bad'):
            self.assertEqual(observe_policy(changed, workspace(), work_offsets=(16,)), (16, b'\xff'))
        self.assertEqual(observe_policy(args, workspace(p16=255), work_offsets=(16,)), (16, b'\xff'))
        self.assertEqual(observe_policy(b'', workspace(p0=3, p16=0), work_offsets=(16,)), (16, b'\xff'))

    def test_independent_vm_admission_preflight_and_no_partial_capacity_write(self):
        wire = bundle([('a.hepta', 0o400, b'x')])
        initial = bytes([0xa5]) * 64
        self.assertEqual(observe_policy(wire, workspace(p0=1, p8=1, p16=1), work_offsets=(16, 24)), (0, b'\x02\x01'))
        for malformed in (wire + b'x', wire[:-1], bundle([('../x.hepta', 0o400, b'x')]),
                          bundle([('a.hepta', 0o400, b'x'), ('a.hepta', 0o400, b'y')])):
            code, output = observe_policy(malformed, workspace(p0=1, p8=1, p16=1), output=initial, offsets=range(64))
            self.assertEqual((code, output), (16, initial))
        w = workspace(p0=3, p8=1, p16=3, p24=1, p40=len(wire), p48=24, p72=1,
                      p4096=48, p4104=7, p4112=55, p4120=1)
        w[IMAGE_AT] = 195
        code, output = observe_policy(wire, w, output=initial, offsets=range(64))
        self.assertEqual((code, output), (17, initial))
        self.assertEqual(observe_policy(b'', workspace(p0=3, p16=3, p72=0xffffffff))[0], 18)

    def test_independent_vm_elf_complete_byte_oracle(self):
        vm_packer()

    def test_strict_receipt_identity_and_integer_size_fields(self):
        from tools.build_hia_source_build import _check_compile_receipt
        compiler, source, produced = b'compiler', b'source', b'image'
        good = {'status': 'returned', 'abi_status': 0, 'core_u32': len(produced),
                'artifact_sha256': sha256(compiler).hexdigest(), 'image_sha256': sha256(compiler).hexdigest(),
                'input_sha256': sha256(source).hexdigest(), 'source_sha256': sha256(source).hexdigest(),
                'input_bytes': len(source), 'source_unchanged': True, 'forbidden_compiler_modules_loaded': [],
                'produced_bytes': len(produced), 'produced_sha256': sha256(produced).hexdigest()}
        _check_compile_receipt(good, compiler=compiler, source=source, produced=produced)
        for field, wrong in [('artifact_sha256', '0' * 64), ('image_sha256', '0' * 64),
                             ('abi_status', False), ('core_u32', True), ('input_bytes', True), ('produced_bytes', True),
                             ('input_sha256', '0' * 64), ('source_sha256', '0' * 64),
                             ('source_unchanged', False), ('forbidden_compiler_modules_loaded', None),
                             ('produced_sha256', '0' * 64), ('status', 'failed')]:
            with self.subTest(field=field), self.assertRaises(ValueError):
                _check_compile_receipt({**good, field: wrong}, compiler=compiler, source=source, produced=produced)

    def test_cold_admission_precedes_output_and_never_falls_back_to_development(self):
        from tools.build_hia_source_build import build
        with tempfile.TemporaryDirectory(prefix='hia-source-build-refusal-') as directory:
            base = Path(directory)
            (base / 'compiler').write_bytes(b'not executed')
            (base / 'cold.json').write_text('{}')
            with self.assertRaisesRegex(ValueError, 'cold qualification'):
                build(base / 'absent', base / 'compiler', base / 'cold.json')
            self.assertFalse((base / 'absent').exists())

    def test_explicit_v2_profile_preserves_legacy_roles_and_both_original_capacity_layers(self):
        from tools import generate_hia_source_build as author
        from tools.qualify_hia_selfhost import CAPACITY

        self.assertEqual(author.ROLE_NAMES,
                         ('source_build_policy.hepta', 'selfhost.hepta', 'source_build_packer.hepta'))
        self.assertEqual(author.PACK_MAGIC, int.from_bytes(b'HIASBL01', 'little'))
        self.assertEqual(author.V2_ROLE_NAMES, (
            'source_build_v2_policy.hepta', 'assembly_v2_frontend.hepta',
            'selfhost.hepta', 'source_build_v2_packer.hepta'))
        self.assertEqual(author.V2_PACK_MAGIC, int.from_bytes(b'HIASBL02', 'little'))
        self.assertEqual(CAPACITY, IMAGE_LIMIT)
        self.assertEqual(LAYOUT['FRAME_CAP'], 3 * IMAGE_LIMIT + 4096)
        self.assertEqual(LAYOUT['MAPSIZE'], 139538432)
        self.assertEqual(LAYOUT['FRAME'] % 4096, 0)
        self.assertLess(640, LAYOUT['WORK'])

    def test_explicit_v2_policy_real_core_vm_requires_four_or_eight_exact_roles(self):
        from tools import generate_hia_source_build as author
        policy, _, _, _ = generated_v2_model_sources()
        images = [(name + '.bin', 0o400, b'\xc3') for name in author.V2_ROLE_NAMES]
        sources = [(name, 0o400, b'raw source') for name in author.V2_ROLE_NAMES]
        with patch(__name__ + '.POLICY', SimpleNamespace(read_text=lambda: policy)):
            for entries in (images, sources + images):
                wire = bundle(entries)
                self.assertEqual(
                    observe_policy(wire, workspace(p0=1, p8=2, p16=1), work_offsets=(16, 24)),
                    (0, bytes((5, len(entries)))))
            for entries in (images[:-1], sources + images[:-1], images + [images[0]],
                            [(name + '.bin', 0o400, b'\xc3') for name in ROLE_NAMES],
                            [*images[:-1], ('other.bin', 0o400, b'\xc3')]):
                self.assertEqual(
                    observe_policy(bundle(entries), workspace(p0=1, p8=2, p16=1))[0], 16)

    def test_explicit_v2_policy_frame_preserves_complete_aggregate_bound_before_write(self):
        policy, _, _, _ = generated_v2_model_sources()
        initial = bytes([0xa5]) * 64
        w = workspace(p0=4, p8=2, p16=6, p40=4,
                      p320=0, p328=1, p336=1, p344=1,
                      p352=2, p360=1, p368=3, p376=1)
        from tools import generate_hia_source_build as author
        expected = struct.pack('<5Q', author.V2_PACK_MAGIC, 1, 1, 1, 1) + b'abcd'
        with patch(__name__ + '.POLICY', SimpleNamespace(read_text=lambda: policy)):
            code, output = observe_policy(b'abcd', w, output=initial, offsets=range(44))
            self.assertEqual((code, output), (0, expected))
            too_large = workspace(p0=4, p8=2, p16=6, p40=0,
                                  p328=IMAGE_LIMIT, p344=IMAGE_LIMIT,
                                  p360=IMAGE_LIMIT, p376=IMAGE_LIMIT)
            self.assertEqual(observe_policy(
                b'', too_large, output=initial, output_size=64, offsets=range(64)),
                (17, initial))

        # Isolate the aggregate frame bound: both models have 64 output bytes,
        # while the complete four-image frame is exactly 44 bytes.
        original_cap = author.LAYOUT['FRAME_CAP']
        for cap, expected_code in ((43, 17), (44, 0)):
            with self.subTest(frame_cap=cap), patch.dict(author.LAYOUT, {'FRAME_CAP': cap}):
                isolated_policy, _, _, _ = generated_v2_model_sources()
                with patch(__name__ + '.POLICY', SimpleNamespace(read_text=lambda: isolated_policy)):
                    code, output = observe_policy(
                        b'abcd', w, output=initial, output_size=64, offsets=range(64))
                wanted = expected + initial[len(expected):] if expected_code == 0 else initial
                self.assertEqual((code, output), (expected_code, wanted))
        self.assertEqual(author.LAYOUT['FRAME_CAP'], original_cap)

    def test_explicit_v2_packer_real_core_vm_matches_every_byte_and_all_five_holes(self):
        from tools import generate_hia_source_build as author
        _, packer, prefix, holes = generated_v2_model_sources()
        images = (b'\xc3', b'\x90\xc3', b'\x91\x90\xc3', b'\x92\x91\x90\xc3')
        wire = struct.pack('<5Q', author.V2_PACK_MAGIC, *map(len, images)) + b''.join(images)
        expected = bytearray(prefix + b''.join(images))
        struct.pack_into('<Q', expected, 96, len(expected))
        struct.pack_into('<Q', expected, 104, len(expected))
        offsets = {
            'policy_initial_hole': len(prefix), 'policy_hole': len(prefix),
            'assembly_hole': len(prefix) + len(images[0]),
            'compiler_hole': len(prefix) + len(images[0]) + len(images[1]),
            'packer_hole': len(prefix) + sum(map(len, images[:3])),
        }
        for name, position in holes.items():
            struct.pack_into('<i', expected, position, offsets[name] - position - 4)
        self.assertEqual(vm_v2_packer_result(packer, wire, bytes(expected)), [len(expected), 0])
        initial = bytes([0xa5]) * (len(expected) - 1)
        self.assertEqual(vm_v2_packer_result(packer, wire, initial, initial=initial),
                         [0xfffffffe, 0])
        invalid = (wire[:-1], struct.pack('<5Q', author.V2_PACK_MAGIC, 0, 2, 3, 4) + b'x' * 9,
                   struct.pack('<4Q', PACK_MAGIC, 1, 2, 3) + b'x' * 6)
        for value in invalid:
            with self.subTest(wire=value[:40]):
                self.assertEqual(vm_v2_packer_result(packer, value, initial, initial=initial),
                                 [0xffffffff, 0])

    def test_default_main_does_not_consume_process_argv_or_select_v2(self):
        from tools import generate_hia_source_build as author
        with tempfile.TemporaryDirectory(prefix='hia-source-build-default-entry-') as directory:
            root = Path(directory)
            (root / 'examples/hia_bootstrap').mkdir(parents=True)
            with patch.object(author, 'ROOT', root), \
                    patch.object(author, 'policy_source', return_value='old policy') as p, \
                    patch.object(author, 'packer_source', return_value='old packer') as k, \
                    patch.object(author, 'document', side_effect=lambda source, name: source), \
                    patch.object(author, 'render_assembly', side_effect=lambda source: source), \
                    patch.object(author, 'capture_v2_sources') as capture, \
                    patch('sys.argv', ['unittest', '--unrelated-existing-test-argument']), \
                    redirect_stdout(io.StringIO()):
                author.main()
            p.assert_called_once_with(observation=None)
            k.assert_called_once_with(observation=None)
            capture.assert_not_called()
            self.assertEqual((root / 'examples/hia_bootstrap/source_build_policy.hepta').read_text(), 'old policy')
            self.assertEqual((root / 'examples/hia_bootstrap/source_build_packer.hepta').read_text(), 'old packer')

    def test_v2_cli_is_explicit_and_keeps_default_author_invocation(self):
        from tools import generate_hia_source_build as author
        with patch.object(author, 'main') as default, patch.object(author, 'capture_v2_sources') as capture:
            author.cli([])
            default.assert_called_once_with()
            capture.assert_not_called()
        completed = {
            'generated': {name + '.hepta': {'bytes': 1, 'sha256': 'a' * 64}
                          for name in author.V2_SOURCE_NAMES},
            'input_manifest': {'bytes': 2, 'sha256': 'b' * 64},
            'ci_environment_observation': {},
        }
        with patch.object(author, 'main') as default, \
                patch.object(author, 'capture_v2_sources', return_value=completed) as capture, \
                redirect_stdout(io.StringIO()):
            author.cli(['--capture-v2-sources', '/explicit/evidence'])
            capture.assert_called_once_with(Path('/explicit/evidence'))
            default.assert_not_called()
        with patch.object(author, 'main') as default, patch.object(author, 'capture_v2_sources') as capture, \
                redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
            author.cli(['--unknown-profile'])
        default.assert_not_called()
        capture.assert_not_called()

    def test_v2_custody_model_retains_all_four_members_and_actual_tool_call_bindings(self):
        with v2_capture_fixture() as fixture:
            author, custody = fixture.author, fixture.custody
            result = author.capture_v2_sources(fixture.output, context={'GITHUB_SHA': 'a' * 40})
            names = {name + '.hepta' for name in author.V2_SOURCE_NAMES}
            names |= {author.V2_INPUT_NAME, author.V2_SUCCESS_NAME}
            self.assertEqual({p.name for p in fixture.output.iterdir()}, names)
            self.assertTrue(result['diagnostic_ready'])
            self.assertFalse(result['qualification_granted'])
            self.assertTrue(result['future_runtime_admission_required'])
            self.assertFalse(result['scope']['native_sourcekit_executed'])
            manifest = json.loads((fixture.output / author.V2_INPUT_NAME).read_bytes())
            self.assertIn(author.V2_SYSCALLS, manifest['files'])
            self.assertEqual(manifest['files'][author.V2_SYSCALLS]['sha256'],
                             sha256(fixture.raw_inputs[author.V2_SYSCALLS]).hexdigest())
            self.assertEqual([row['tool'] for row in manifest['tool_calls']],
                             list(author.V2_TOOL_NAMES) * 4)
            self.assertEqual([row['profile'] for row in manifest['templates']],
                             ['default-v1', 'default-v1', 'explicit-native-v2', 'explicit-native-v2'])
            for row in manifest['tool_calls']:
                self.assertEqual(row['argv'][0], fixture.executable_paths[row['tool']])
                self.assertTrue(row['completed'])
            self.assertEqual(fixture.run.call_count, 8)
            self.assertEqual(fixture.check_output.call_count, 8)
            for name, row in manifest['default_outputs'].items():
                self.assertEqual(row['before'], row['after'])
                self.assertTrue(row['complete_bytes_equal'])
                self.assertEqual((fixture.root / name).read_bytes(), fixture.raw_inputs[name])
            for path in fixture.output.iterdir():
                self.assertEqual(path.stat().st_mode & 0o777, 0o400)
                self.assertLessEqual(path.stat().st_size, custody.MEMBER_LIMIT)
            self.assertLessEqual(sum(p.stat().st_size for p in fixture.output.iterdir())
                                 + author.V2_FAILURE_RESERVE, custody.RETAINED_TOTAL_LIMIT)
            self.assertTrue(all(not (fixture.root / 'examples/hia_bootstrap' / name).exists()
                                for name in (n + '.hepta' for n in author.V2_SOURCE_NAMES)))

    def test_v2_joint_evidence_admission_rejects_missing_member_and_exact_limit_plus_one(self):
        from tools import generate_hia_source_build as author
        from tools import capture_hia_agent_journal_generation as custody
        names = [*(name + '.hepta' for name in author.V2_SOURCE_NAMES),
                 author.V2_INPUT_NAME, author.V2_SUCCESS_NAME]
        group = {name: b'x' * 4 for name in names}
        tiny = SimpleNamespace(require=custody.require, MEMBER_LIMIT=8,
                               RETAINED_TOTAL_LIMIT=author.V2_FAILURE_RESERVE + 16)
        author._admit_v2_evidence_group(tiny, group)
        with self.assertRaises(ValueError):
            author._admit_v2_evidence_group(tiny, {**group, names[0]: b'x' * 5})
        for value in ({name: raw for name, raw in group.items() if name != names[0]},
                      {**group, 'unexpected': b'x'}, {**group, names[0]: b''},
                      {**group, names[0]: bytearray(b'xxxx')},
                      {**group, names[0]: b'x' * 9}):
            with self.subTest(keys=list(value)), self.assertRaises(ValueError):
                author._admit_v2_evidence_group(tiny, value)

    def test_v2_input_mismatch_or_alias_refuses_before_any_bootstrap_tool(self):
        for kind in ('bytes', 'symlink', 'hardlink', 'missing'):
            with self.subTest(kind=kind), v2_capture_fixture() as fixture:
                path = fixture.root / fixture.author.V2_SYSCALLS
                if kind == 'bytes':
                    path.write_bytes(b'changed syscall input')
                elif kind == 'missing':
                    path.unlink()
                else:
                    external = fixture.base / 'aliased.S'
                    external.write_bytes(path.read_bytes())
                    path.unlink()
                    if kind == 'symlink':
                        path.symlink_to(external)
                    else:
                        os.link(external, path)
                with self.assertRaises((ValueError, FileNotFoundError)):
                    fixture.author.capture_v2_sources(fixture.output, context={})
                fixture.run.assert_not_called()
                fixture.check_output.assert_not_called()
                failure = json.loads((fixture.output / fixture.author.V2_FAILURE_NAME).read_bytes())
                self.assertEqual(failure['status'], 'FAILED')
                self.assertFalse((fixture.output / fixture.author.V2_SUCCESS_NAME).exists())

    def test_v2_missing_tool_and_complete_input_budget_refuse_before_author(self):
        for kind in ('missing-tool', 'input-budget'):
            with self.subTest(kind=kind), v2_capture_fixture() as fixture:
                with ExitStack() as stack:
                    if kind == 'missing-tool':
                        stack.enter_context(patch('shutil.which', return_value=None))
                    else:
                        stack.enter_context(patch.object(fixture.custody, 'INPUT_TOTAL_LIMIT', 1))
                    with self.assertRaises(ValueError):
                        fixture.author.capture_v2_sources(fixture.output, context={})
                fixture.run.assert_not_called()
                self.assertEqual({p.name for p in fixture.output.iterdir()},
                                 {fixture.author.V2_FAILURE_NAME})

    def test_v2_observed_tool_mutation_fails_in_same_original_invocation(self):
        with v2_capture_fixture() as fixture:
            def changed(argv, **kwargs):
                Path(argv[0]).write_bytes(b'changed bootstrap executable')
                return subprocess.CompletedProcess(argv, 0, b'', b'')
            fixture.run.side_effect = changed
            with self.assertRaises(ValueError):
                fixture.author.capture_v2_sources(fixture.output, context={})
            self.assertEqual(fixture.run.call_count, 1)
            self.assertFalse((fixture.output / fixture.author.V2_SUCCESS_NAME).exists())
            self.assertTrue((fixture.output / fixture.author.V2_FAILURE_NAME).is_file())

    def test_v2_original_tool_failure_propagates_with_failure_receipt(self):
        with v2_capture_fixture() as fixture:
            fixture.run.side_effect = subprocess.CalledProcessError(9, ['as'], output=b'original failure')
            with self.assertRaises(subprocess.CalledProcessError) as raised:
                fixture.author.capture_v2_sources(fixture.output, context={})
            self.assertEqual(raised.exception.returncode, 9)
            self.assertEqual(fixture.run.call_count, 1)
            failure = json.loads((fixture.output / fixture.author.V2_FAILURE_NAME).read_bytes())
            self.assertEqual(failure['stage'], 'original-default-author')
            self.assertEqual(failure['error_type'], 'CalledProcessError')
            self.assertFalse(failure['diagnostic_ready'])

    def test_v2_default_output_drift_and_renderer_failure_never_publish_ready(self):
        for kind in ('default-output', 'v2-renderer'):
            with self.subTest(kind=kind), v2_capture_fixture() as fixture:
                def document_control(text, name):
                    if kind == 'default-output' and name == 'source_build_policy':
                        return text + 'drift'
                    if kind == 'v2-renderer' and name == fixture.author.V2_SOURCE_NAMES[1]:
                        raise RuntimeError('original renderer failed')
                    return text
                with patch.object(fixture.author, 'document', side_effect=document_control):
                    with self.assertRaises((ValueError, RuntimeError)):
                        fixture.author.capture_v2_sources(fixture.output, context={})
                self.assertFalse((fixture.output / fixture.author.V2_SUCCESS_NAME).exists())
                self.assertEqual({p.name for p in fixture.output.iterdir()},
                                 {fixture.author.V2_FAILURE_NAME})

    def test_v2_mutated_python_input_is_rejected_before_retaining_any_original(self):
        with v2_capture_fixture() as fixture:
            original = fixture.author.policy_source_v2
            def changed(*, observation=None):
                result = original(observation=observation)
                (fixture.root / fixture.author.V2_CUSTODY).write_bytes(b'changed Python input')
                return result
            with patch.object(fixture.author, 'policy_source_v2', side_effect=changed), \
                    self.assertRaises(ValueError):
                fixture.author.capture_v2_sources(fixture.output, context={})
            self.assertEqual({p.name for p in fixture.output.iterdir()},
                             {fixture.author.V2_FAILURE_NAME})

    def test_v2_complete_group_oversize_keeps_only_failure_and_never_selects_a_subset(self):
        with v2_capture_fixture() as fixture:
            original_write = fixture.custody.write_new
            writes = []
            def observed_write(path, raw):
                writes.append(path.name)
                return original_write(path, raw)
            with patch.object(fixture.custody, 'RETAINED_TOTAL_LIMIT',
                              fixture.author.V2_FAILURE_RESERVE + 8), \
                    patch.object(fixture.custody, 'write_new', side_effect=observed_write), \
                    self.assertRaises(ValueError):
                fixture.author.capture_v2_sources(fixture.output, context={})
            self.assertEqual(writes, [fixture.author.V2_FAILURE_NAME])
            self.assertEqual({p.name for p in fixture.output.iterdir()},
                             {fixture.author.V2_FAILURE_NAME})

    def test_v2_partial_retention_write_failure_keeps_original_prefix_and_failure(self):
        with v2_capture_fixture() as fixture:
            original_write = fixture.custody.write_new
            refused = fixture.author.V2_SOURCE_NAMES[1] + '.hepta'
            def refused_write(path, raw):
                if path.name == refused:
                    raise OSError('injected second retained member failure')
                return original_write(path, raw)
            with patch.object(fixture.custody, 'write_new', side_effect=refused_write), \
                    self.assertRaises(OSError):
                fixture.author.capture_v2_sources(fixture.output, context={})
            self.assertEqual({p.name for p in fixture.output.iterdir()}, {
                fixture.author.V2_SOURCE_NAMES[0] + '.hepta', fixture.author.V2_FAILURE_NAME})
            failure = json.loads((fixture.output / fixture.author.V2_FAILURE_NAME).read_bytes())
            self.assertFalse(failure['diagnostic_ready'])
            self.assertEqual(set(failure['retained']), {fixture.author.V2_SOURCE_NAMES[0] + '.hepta'})

    def test_v2_mutation_after_ready_keeps_failure_dominant_and_total_within_original_bound(self):
        with v2_capture_fixture() as fixture:
            original_write = fixture.custody.write_new
            def changed_after_ready(path, raw):
                result = original_write(path, raw)
                if path.name == fixture.author.V2_SUCCESS_NAME:
                    (fixture.root / fixture.author.V2_SYSCALLS).write_bytes(b'late source change')
                return result
            with patch.object(fixture.custody, 'write_new', side_effect=changed_after_ready), \
                    self.assertRaises(ValueError):
                fixture.author.capture_v2_sources(fixture.output, context={})
            self.assertTrue((fixture.output / fixture.author.V2_SUCCESS_NAME).is_file())
            failure = json.loads((fixture.output / fixture.author.V2_FAILURE_NAME).read_bytes())
            self.assertEqual(failure['status'], 'FAILED')
            self.assertFalse(failure['diagnostic_ready'])
            self.assertLessEqual(sum(p.stat().st_size for p in fixture.output.iterdir()),
                                 fixture.custody.RETAINED_TOTAL_LIMIT)

    def test_v2_replaced_retained_original_prevents_ready(self):
        with v2_capture_fixture() as fixture:
            original_write = fixture.custody.write_new
            first = fixture.author.V2_SOURCE_NAMES[0] + '.hepta'
            def replace_original(path, raw):
                result = original_write(path, raw)
                if path.name == fixture.author.V2_INPUT_NAME:
                    original = fixture.output / first
                    original.unlink()
                    original.write_bytes(b'not the retained generated original')
                    original.chmod(0o400)
                return result
            with patch.object(fixture.custody, 'write_new', side_effect=replace_original), \
                    self.assertRaises(ValueError):
                fixture.author.capture_v2_sources(fixture.output, context={})
            self.assertFalse((fixture.output / fixture.author.V2_SUCCESS_NAME).exists())
            self.assertTrue((fixture.output / fixture.author.V2_FAILURE_NAME).is_file())

    def test_v2_existing_or_in_checkout_output_is_never_reused(self):
        with v2_capture_fixture() as fixture:
            fixture.output.mkdir()
            sentinel = fixture.output / 'existing'
            sentinel.write_bytes(b'preserve')
            with self.assertRaises(FileExistsError):
                fixture.author.capture_v2_sources(fixture.output, context={})
            self.assertEqual(sentinel.read_bytes(), b'preserve')
            with self.assertRaises(ValueError):
                fixture.author.capture_v2_sources(fixture.root / 'evidence', context={})
            fixture.run.assert_not_called()
            self.assertFalse((fixture.root / 'evidence').exists())

    def test_v2_template_sequence_and_required_assembly_hole_cannot_be_omitted(self):
        for kind in ('wrong-profile', 'missing-hole'):
            with self.subTest(kind=kind), v2_capture_fixture() as fixture:
                original = fixture.model_template
                def wrong_template(*, native_v2=False, observation=None):
                    if kind == 'wrong-profile':
                        return original(native_v2=False, observation=observation)
                    if not native_v2:
                        return original(native_v2=native_v2, observation=observation)
                    complete = observation.template_complete
                    def omit_assembly(profile, source, prefix, holes):
                        wrong = dict(holes)
                        wrong.pop('assembly_hole')
                        return complete(profile, source, prefix, wrong)
                    with patch.object(observation, 'template_complete', side_effect=omit_assembly):
                        return original(native_v2=native_v2, observation=observation)
                with patch.object(fixture.author, 'template', side_effect=wrong_template), \
                        self.assertRaises(ValueError):
                    fixture.author.capture_v2_sources(fixture.output, context={})
                self.assertFalse((fixture.output / fixture.author.V2_SUCCESS_NAME).exists())
                self.assertTrue((fixture.output / fixture.author.V2_FAILURE_NAME).is_file())

    def test_v2_normal_binutils_symlink_resolves_to_the_observed_executable(self):
        with v2_capture_fixture() as fixture:
            link = fixture.base / 'as-link'
            link.symlink_to(fixture.executable_paths['as'])
            def which(name):
                return str(link) if name == 'as' else fixture.executable_paths.get(name)
            with patch('shutil.which', side_effect=which):
                fixture.author.capture_v2_sources(fixture.output, context={})
            manifest = json.loads((fixture.output / fixture.author.V2_INPUT_NAME).read_bytes())
            self.assertEqual(manifest['toolchain']['as']['lookup_path'], str(link))
            self.assertEqual(manifest['toolchain']['as']['path'], fixture.executable_paths['as'])
            self.assertTrue(all(row['argv'][0] == fixture.executable_paths['as']
                                for row in manifest['tool_calls'] if row['tool'] == 'as'))

    def test_v2_cli_normal_return_emits_one_ready_binding_all_four_complete_members(self):
        with v2_capture_fixture() as fixture:
            captured = io.StringIO()
            with redirect_stdout(captured):
                fixture.author.cli(['--capture-v2-sources', str(fixture.output)])
            messages = [json.loads(line) for line in captured.getvalue().splitlines()
                        if line.startswith('{')]
            self.assertEqual(len(messages), 1)
            ready = messages[0]
            self.assertEqual(ready['schema'], fixture.author.V2_READY_SCHEMA)
            self.assertEqual(ready['status'], 'READY')
            self.assertTrue(ready['complete_capture_returned'])
            self.assertFalse(ready['qualification_granted'])
            self.assertEqual(set(ready['members']), {p.name for p in fixture.output.iterdir()})
            for name, expected in ready['members'].items():
                self.assertEqual(expected, fixture.custody.pin((fixture.output / name).read_bytes()))
            report = json.loads((fixture.output / fixture.author.V2_SUCCESS_NAME).read_bytes())
            self.assertTrue(report['original_cli_ready_required'])
            self.assertEqual(ready['ci_environment_observation'], report['ci_environment_observation'])

    def test_v2_cli_late_recheck_failure_never_prints_ready(self):
        with v2_capture_fixture() as fixture:
            original_write = fixture.custody.write_new
            def changed_after_success(path, raw):
                result = original_write(path, raw)
                if path.name == fixture.author.V2_SUCCESS_NAME:
                    (fixture.root / fixture.author.V2_SYSCALLS).write_bytes(b'late syscall change')
                return result
            captured = io.StringIO()
            with patch.object(fixture.custody, 'write_new', side_effect=changed_after_success), \
                    redirect_stdout(captured), self.assertRaises(ValueError):
                fixture.author.cli(['--capture-v2-sources', str(fixture.output)])
            self.assertNotIn(fixture.author.V2_READY_SCHEMA, captured.getvalue())
            self.assertFalse(any(line.startswith('{') for line in captured.getvalue().splitlines()))
            self.assertTrue((fixture.output / fixture.author.V2_SUCCESS_NAME).is_file())
            self.assertTrue((fixture.output / fixture.author.V2_FAILURE_NAME).is_file())


class SourceBuilderNativeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from tools.qualify_hia_selfhost import build_seed, compile_stage, invoke
        cls.temporary = None
        out = os.environ.get('HEPTA_HIA_SOURCE_BUILD_OBSERVATIONS')
        if out:
            cls.folder = Path(out)
            cls.folder.mkdir(mode=0o700)
        else:
            cls.temporary = tempfile.TemporaryDirectory(prefix='hia-source-build-native-')
            cls.folder = Path(cls.temporary.name)
        cls.observations = []
        cls.serial = 0
        cls.sources = [(name, 0o400, (ROOT / 'examples/hia_bootstrap' / name).read_bytes()) for name in ROLE_NAMES]
        cls.input_bundle = bundle(cls.sources)
        cold = os.environ.get('HEPTA_HIA_SOURCE_BUILD_COLD_REPORT')
        development = os.environ.get('HEPTA_HIA_SOURCE_BUILD_DEVELOPMENT_MANIFEST')
        cls.generations = []
        if cold:
            from tools.build_hia_source_build import build
            outer = json.loads(Path(cold).read_bytes())
            nested = json.loads(Path(outer['nested_report']).read_bytes())
            cls.compiler = Path(nested['generations'][-1]['produced_image'])
            cls.app = build(cls.folder / 'cold-build', cls.compiler, Path(cold))
            cls.policy_image = (cls.app.parent / 'policy.image.bin').read_bytes()
            cls.packer_image = (cls.app.parent / 'packer.image.bin').read_bytes()
            cls.generations = list(outer['generation_sha256'])
            cls.evidence_scope = 'current complete cold contract through the actual strict builder'
        elif development:
            record = json.loads(Path(development).read_bytes())
            expected_sources = {name: sha256((ROOT / name).read_bytes()).hexdigest() for name in PINNED_FILES}
            if record.get('development_only') is not True or record.get('sources') != expected_sources:
                raise ValueError('development source identity differs from the current checked sources')
            cls.compiler = Path(record['compiler'])
            cls.app = Path(record['app'])
            cls.policy_image = Path(record['images']['source_build_policy']).read_bytes()
            cls.packer_image = Path(record['images']['source_build_packer']).read_bytes()
            if sha256(cls.app.read_bytes()).hexdigest() != record['app_sha256']:
                raise ValueError('development executable image drift')
            cls.evidence_scope = 'explicit development artifact; no cold qualification claim'
        else:
            # This independent VM witness runs before the Python seed boundary.
            vm_packer()
            seed, _ = build_seed(cls.folder)
            source = cls.sources[1][2]
            first, _ = compile_stage(cls.folder, 'B1', seed, source, image_format='seed-shared')
            second, _ = compile_stage(cls.folder, 'B2', first, source)
            cls.compiler, _ = compile_stage(cls.folder, 'B3', second, source)
            cls.generations = [sha256(p.read_bytes()).hexdigest() for p in (first, second, cls.compiler)]
            if len(set(cls.generations)) != 1:
                raise AssertionError('B1/B2/B3 do not have identical bytes')
            policy, _ = compile_stage(cls.folder, 'policy', cls.compiler, POLICY.read_bytes())
            packer, _ = compile_stage(cls.folder, 'packer', cls.compiler, PACKER.read_bytes())
            cls.policy_image, cls.packer_image = policy.read_bytes(), packer.read_bytes()
            compiler_image = cls.compiler.read_bytes()
            wire = struct.pack('<4Q', PACK_MAGIC, len(cls.policy_image), len(compiler_image), len(cls.packer_image))
            wire += cls.policy_image + compiler_image + cls.packer_image
            receipt, raw = invoke(cls.folder, 'bootstrap-pack', packer, wire)
            if receipt.get('status') != 'returned' or not 0 < receipt['core_u32'] <= len(raw):
                raise AssertionError(receipt)
            cls.app = cls.folder / 'hia-source-build'
            cls.app.write_bytes(raw[:receipt['core_u32']])
            cls.app.chmod(0o500)
            cls.evidence_scope = 'fresh independent VM and B0/B1/B2/B3 development evidence'
        cls.compiler_image = cls.compiler.read_bytes()
        if cls.app.read_bytes() != expected_elf((cls.policy_image, cls.compiler_image, cls.packer_image)):
            raise ValueError('standalone ELF does not contain the exact selected images and transport')
        cls.original_app = cls.app.read_bytes()

    @classmethod
    def tearDownClass(cls):
        report = {'schema': 'hepta.hia.source-build-observations.v1', 'scope': cls.evidence_scope,
                  'cold_report': os.environ.get('HEPTA_HIA_SOURCE_BUILD_COLD_REPORT'),
                  'generations': cls.generations, 'executable_sha256': sha256(cls.original_app).hexdigest(),
                  'compiler_sha256': sha256(cls.compiler_image).hexdigest(),
                  'sources': {name: sha256((ROOT / name).read_bytes()).hexdigest() for name in PINNED_FILES},
                  'observations': cls.observations, 'memory_layout': LAYOUT,
                  'whole_native_delivery_qualified': False}
        (cls.folder / 'observations.json').write_text(json.dumps(report, indent=2, sort_keys=True) + '\n')
        if cls.temporary is not None:
            cls.temporary.cleanup()

    def setUp(self):
        type(self).serial += 1
        self.case = self.folder / ('case-' + str(self.serial))
        self.case.mkdir(mode=0o700)

    def run_app(self, wire, operation='build', *, code=0, app=None, args=None, timeout=120):
        target = Path(app or self.app)
        before = target.read_bytes()
        result = subprocess.run([str(target), *(args if args is not None else [operation])], input=wire,
                                capture_output=True, env={'PATH': ''}, cwd=self.case, timeout=timeout)
        self.observations.append({'case': self.id(), 'operation': operation,
                                  'input_sha256': sha256(wire).hexdigest(), 'input_bytes': len(wire),
                                  'executable_sha256': sha256(before).hexdigest(),
                                  'returncode': result.returncode, 'output_bytes': len(result.stdout),
                                  'output_sha256': sha256(result.stdout).hexdigest(),
                                  'stderr_sha256': sha256(result.stderr).hexdigest()})
        self.assertEqual(target.read_bytes(), before)
        self.assertEqual(result.returncode, code, result.stderr)
        self.assertEqual(result.stderr, b'')
        if code:
            self.assertEqual(result.stdout, b'')
        return result.stdout

    def test_actual_native_compilation_and_modified_source_effect(self):
        from tools.qualify_hia_selfhost import invoke
        changed = SMALL.replace(b'"value":7', b'"value":19')
        built = unpack(self.run_app(bundle([('first.hepta', 0o400, SMALL), ('second.hepta', 0o400, changed)])))
        self.assertEqual(built[b'first.hepta'], SMALL)
        self.assertEqual(built[b'second.hepta'], changed)
        self.assertNotEqual(built[b'first.hepta.bin'], built[b'second.hepta.bin'])
        for name, value in (('first', 7), ('second', 19)):
            image = self.case / (name + '.image.bin')
            image.write_bytes(built[(name + '.hepta.bin').encode()])
            receipt, _ = invoke(self.case, name, image, b'', capacity=0, workspace_size=0)
            self.assertEqual((receipt['status'], receipt['core_u32']), ('returned', value))

    def test_complete_sourcekit_and_two_native_self_rebuilds(self):
        previous = self.original_app
        app = self.app
        for generation in (1, 2):
            kit = self.run_app(self.input_bundle, app=app)
            parsed = unpack(kit)
            self.assertEqual(set(parsed), {n.encode() for n in (*ROLE_NAMES, *(s + '.bin' for s in ROLE_NAMES))})
            for name, _, source in self.sources:
                self.assertEqual(parsed[name.encode()], source)
            for name, image in zip(ROLE_NAMES, (self.policy_image, self.compiler_image, self.packer_image)):
                self.assertEqual(parsed[(name + '.bin').encode()], image)
            rebuilt = self.run_app(kit, 'pack', app=app)
            self.assertEqual(rebuilt, previous)
            app = self.case / ('generation-' + str(generation))
            app.write_bytes(rebuilt)
            app.chmod(0o500)
            previous = rebuilt

    def test_actual_compiler_swap_restored_before_receipt_check_is_rejected(self):
        from tools.build_hia_source_build import _check_compile_receipt
        from tools.qualify_hia_selfhost import compile_stage, mutate_compiler
        changed = mutate_compiler(self.sources[1][2])
        actual = unpack(self.run_app(bundle([('selfhost.hepta', 0o400, changed)])))[b'selfhost.hepta.bin']
        self.assertNotEqual(actual, self.compiler_image)
        path = self.case / 'temporarily-replaced-compiler.image.bin'
        path.write_bytes(actual)
        try:
            produced, receipt = compile_stage(self.case, 'actual-temporary-compiler', path, SMALL)
        finally:
            path.write_bytes(self.compiler_image)
        self.assertEqual(path.read_bytes(), self.compiler_image)
        self.assertEqual(receipt['artifact_sha256'], sha256(actual).hexdigest())
        with self.assertRaisesRegex(ValueError, 'actual native call identity'):
            _check_compile_receipt(receipt, compiler=self.compiler_image, source=SMALL, produced=produced.read_bytes())
        self.observations.append({'actual_temporary_compiler_swap_refused': True,
                                  'expected_compiler_sha256': sha256(self.compiler_image).hexdigest(),
                                  'actual_compile_receipt': receipt})

    def test_actual_sealed_bootstrap_descriptor_build_and_pack(self):
        from tools.build_hia_source_build import _run_captured
        built = _run_captured(self.original_app, 'build', self.input_bundle, self.case)
        self.assertEqual((built.returncode, built.stderr), (0, b''))
        self.assertEqual(len(unpack(built.stdout)), 6)
        packed = _run_captured(self.original_app, 'pack', built.stdout, self.case)
        self.assertEqual((packed.returncode, packed.stderr, packed.stdout), (0, b'', self.original_app))

    def test_final_publication_uses_anonymous_descriptor_under_real_path_replacement(self):
        from tools.build_hia_source_build import _publish_captured
        from unittest.mock import patch
        decoy = self.case / 'bootstrap-private'
        decoy.write_bytes(self.original_app)
        original_link = os.link
        entered = []
        def replace_old_path_then_link(source, target, **kwargs):
            decoy.replace(self.case / 'retained-original-decoy')
            decoy.write_bytes(b'wrong image substituted at the publication syscall')
            self.assertTrue(source.startswith('/proc/self/fd/'))
            fd = int(source.rsplit('/', 1)[1])
            self.assertEqual(os.fstat(fd).st_nlink, 0)
            self.assertEqual(os.pread(fd, len(self.original_app) + 1, 0), self.original_app)
            self.assertIs(kwargs['follow_symlinks'], True)
            self.assertIsInstance(kwargs['dst_dir_fd'], int)
            entered.append((os.fstat(fd).st_dev, os.fstat(fd).st_ino))
            return original_link(source, target, **kwargs)
        with patch('tools.build_hia_source_build.os.link', side_effect=replace_old_path_then_link):
            binding = _publish_captured(self.case, self.original_app, {'status': 'test publication'})
        actual = self.case / 'hia-source-build'
        self.assertEqual(actual.read_bytes(), self.original_app)
        self.assertNotEqual(actual.read_bytes(), decoy.read_bytes())
        self.assertEqual(entered, [(actual.stat().st_dev, actual.stat().st_ino)])
        self.assertEqual(json.loads((self.case / 'build.json').read_bytes())['publication'], binding)
        self.assertEqual(binding['sha256'], sha256(actual.read_bytes()).hexdigest())
        self.assertEqual(binding['inode'], actual.stat().st_ino)
        self.observations.append({'actual_path_replacement_cannot_change_published_inode': True,
                                  'publication': binding})

    def test_final_publication_never_replaces_and_rolls_back_on_receipt_conflict(self):
        from tools.build_hia_source_build import _publish_captured
        for existing in ('hia-source-build', 'build.json'):
            directory = self.case / existing.replace('.', '-')
            directory.mkdir()
            prior = directory / existing
            prior.write_bytes(b'preexisting bytes must survive')
            with self.assertRaises(FileExistsError):
                _publish_captured(directory, self.original_app, {'status': 'test publication'})
            self.assertEqual(prior.read_bytes(), b'preexisting bytes must survive')
            self.assertEqual({p.name for p in directory.iterdir()}, {existing})

    def test_normal_sourcekit_and_executable_publication_bind_actual_files(self):
        from tools.build_hia_source_build import _publish_captured
        import stat
        sourcekit = self.run_app(self.input_bundle)
        binding = _publish_captured(self.case, self.original_app,
                                    {'status': 'test publication'}, sourcekit=sourcekit)
        report = json.loads((self.case / 'build.json').read_bytes())
        self.assertEqual(report['publication'], binding)
        self.assertEqual(report['sourcekit_path'], 'sourcekit.bin')
        for name, key, data, mode in (('hia-source-build', 'publication', self.original_app, 0o500),
                                      ('sourcekit.bin', 'sourcekit_publication', sourcekit, 0o400)):
            path = self.case / name
            info = path.stat()
            actual = report[key]
            self.assertEqual(path.read_bytes(), data)
            self.assertEqual((actual['device'], actual['inode']), (info.st_dev, info.st_ino))
            self.assertEqual((actual['size'], actual['mode']), (len(data), mode))
            self.assertEqual(stat.S_IMODE(info.st_mode), mode)
            self.assertEqual(actual['sha256'], sha256(data).hexdigest())
            self.assertEqual(actual['source'], 'O_TMPFILE retained descriptor')
            self.assertIs(actual['no_replace'], True)
        self.assertEqual(report['sourcekit_sha256'], sha256(sourcekit).hexdigest())
        self.assertEqual(self.run_app((self.case / 'sourcekit.bin').read_bytes(), 'pack',
                                      app=self.case / 'hia-source-build'), self.original_app)
        self.observations.append({'normal_captured_output_publications': {
            name: report[name] for name in ('publication', 'sourcekit_publication')},
            'actual_published_sourcekit_native_repack_equal': True})

    def test_modified_compiler_M1_differs_M2_equals_M3(self):
        from tools.qualify_hia_selfhost import mutate_compiler
        # The existing qualified mutation changes emitted wrapper stack space
        # from 64 to 80 bytes, retaining its alignment and language profile.
        modified = [(name, mode, mutate_compiler(source) if name == 'selfhost.hepta' else source)
                    for name, mode, source in self.sources]
        assemble_program(modified[1][2])
        wire = bundle(modified)
        compilers, executables = [], []
        app = self.app
        for generation in (1, 2, 3):
            kit = self.run_app(wire, app=app)
            compilers.append(unpack(kit)[b'selfhost.hepta.bin'])
            executable = self.run_app(kit, 'pack', app=app)
            executables.append(executable)
            app = self.case / ('M' + str(generation))
            app.write_bytes(executable)
            app.chmod(0o500)
        self.assertNotEqual(compilers[0], compilers[1])
        self.assertEqual(compilers[1], compilers[2])
        self.assertEqual(executables[1], executables[2])
        self.assertNotEqual(compilers[2], self.compiler_image)
        self.assertEqual(compilers[0][:8], bytes.fromhex('554889e54883ec40'))
        self.assertEqual(compilers[2][:8], bytes.fromhex('554889e54883ec50'))
        self.observations.append({'causality': 'changed compiler source',
                                  **{'M' + str(i): sha256(raw).hexdigest()
                                     for i, raw in enumerate(compilers, 1)}})

    def test_exact_pack_roles_and_source_image_identity_without_input_execution(self):
        # UD2 inputs remain opaque bytes: packing them must not execute them.
        images = [(name + '.bin', 0o400, b'\x0f\x0b') for name in ROLE_NAMES]
        self.assertEqual(self.run_app(bundle(images[::-1]), 'pack'), expected_elf((b'\x0f\x0b',) * 3))
        kit = unpack(self.run_app(self.input_bundle))
        correct = [(name.decode(), 0o400, data) for name, data in kit.items()]
        for index in (1, 3, 5):
            bad = list(correct)
            name, mode, raw = bad[index]
            bad[index] = name, mode, raw[:-1] + bytes([raw[-1] ^ 1])
            self.run_app(bundle(bad), 'pack', code=19)
        self.run_app(bundle(images + [('extra.hepta', 0o400, SMALL)]), 'pack', code=16)
        self.run_app(bundle([('wrong.bin', 0o400, b'\x0f\x0b'), *images[1:]]), 'pack', code=16)

    def test_complete_input_preflight_and_late_compile_failure_publish_nothing(self):
        good = bundle([('a.hepta', 0o400, SMALL)])
        malformed = [good[:-1], good + b'x', b'', good[:23],
                     bytes([good[0] ^ 1]) + good[1:], good[:16] + struct.pack('<Q', 1) + good[24:]]
        for name in ('../a.hepta', '.a.hepta', 'a/b.hepta', 'a.hia', 'a.HEPTA', '', 'a' * 118 + '.hepta'):
            malformed.append(bundle([(name, 0o400, SMALL)]))
        malformed += [bundle([(b'\xff.hepta', 0o400, SMALL)]), bundle([('a.hepta', 0o500, SMALL)]),
                      bundle([('a.hepta', 0o400, b'')]),
                      bundle([('a.hepta', 0o400, SMALL), ('a.hepta', 0o400, SMALL)])]
        for wire in malformed:
            self.run_app(wire, code=16)
        self.run_app(bundle([('first.hepta', 0o400, SMALL), ('later.hepta', 0o400, b'not HIA assembly')]), code=18)
        self.assertEqual(list(self.case.iterdir()), [])
        for args in ([], ['bad'], ['build', 'extra'], ['build\n'], ['b' * 17]):
            self.run_app(good, code=16, args=args)

    def test_real_valid_JSON_hepta_stays_outside_retained_assembly_profile(self):
        from hepta.hia_program import verify_program
        raw = (ROOT / 'tests/fixtures/hia_artifact_session/byte_sum.core.hepta').read_bytes()
        verify_program(raw)
        wire = bundle([('first.hepta', 0o400, SMALL), ('byte_sum.core.hepta', 0o400, raw)])
        self.run_app(wire, code=18)
        self.assertEqual(list(self.case.iterdir()), [])

    def test_exact_name_source_and_member_limits(self):
        name = 'a' * 117 + '.hepta'
        parsed = unpack(self.run_app(bundle([(name, 0o400, SMALL)])))
        self.assertEqual(parsed[name.encode()], SMALL)
        self.assertEqual(len((name + '.bin').encode()), 127)
        # Blank-line padding is intentionally outside the retained compiler's
        # canonical assembly syntax. Exactly 1 MiB must reach that compiler
        # refusal (18); one extra byte must fail bundle admission instead (16).
        source = SMALL + b'\n' * (IMAGE_LIMIT - len(SMALL))
        self.run_app(bundle([(name, 0o400, source)]), code=18)
        self.run_app(bundle([(name, 0o400, source + b'\n')]), code=16)
        many = [(f'f{i}.hepta', 0o400, SMALL) for i in range(128)]
        self.assertEqual(len(unpack(self.run_app(bundle(many)))), 256)
        self.run_app(bundle(many + [('overflow.hepta', 0o400, SMALL)]), code=16)

    def test_large_pack_and_real_final_output_capacity_refusal(self):
        opaque = bytes([0x5a]) * IMAGE_LIMIT
        files = [(n + '.bin', 0o400, opaque) for n in ROLE_NAMES]
        packed = self.run_app(bundle(files), 'pack')
        self.assertEqual(packed, expected_elf((opaque,) * 3))
        # Every source is valid and really compiled. Failure occurs only when
        # the next successful image would exceed the 64 MiB result budget.
        compiler_source = self.sources[1][2]
        count = WIRE_LIMIT // (len(compiler_source) + len(self.compiler_image) + 52 + 2 * len('unit000.hepta')) + 1
        self.assertLessEqual(count, 128)
        wire = bundle([(f'unit{i:03}.hepta', 0o400, compiler_source) for i in range(count)])
        self.assertLessEqual(len(wire), WIRE_LIMIT)
        self.run_app(wire, code=17, timeout=180)
        self.assertEqual(list(self.case.iterdir()), [])

    def test_wire_limit_and_kernel_io_failures(self):
        self.run_app(bytes(WIRE_LIMIT), code=16)
        self.run_app(bytes(WIRE_LIMIT + 1), code=17)
        fd = os.open(self.case, os.O_RDONLY | os.O_DIRECTORY)
        try:
            process = subprocess.run([str(self.app), 'build'], stdin=fd, capture_output=True,
                                     env={'PATH': ''}, cwd=self.case, timeout=120)
        finally:
            os.close(fd)
        self.assertEqual((process.returncode, process.stdout, process.stderr), (15, b'', b''))
        wire = bundle([('a.hepta', 0o400, SMALL)])
        with open('/dev/full', 'wb') as full:
            process = subprocess.run([str(self.app), 'build'], input=wire, stdout=full,
                                     stderr=subprocess.PIPE, env={'PATH': ''}, cwd=self.case, timeout=120)
        self.assertEqual((process.returncode, process.stderr), (15, b''))

    def test_real_EPIPE_after_a_written_prefix_exits_with_io_status(self):
        strace = shutil.which('strace')
        self.assertIsNotNone(strace)
        opaque = bytes([0x5a]) * IMAGE_LIMIT
        wire = bundle([(name + '.bin', 0o400, opaque) for name in ROLE_NAMES])
        input_path, log = self.case / 'input.bin', self.case / 'write-syscalls.log'
        input_path.write_bytes(wire)
        with input_path.open('rb') as source:
            process = subprocess.Popen([strace, '-o', str(log), '-e', 'trace=write', str(self.app), 'pack'],
                                       stdin=source, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                                       env={'PATH': ''}, cwd=self.case, start_new_session=True)
            completed = False
            deadline = time.monotonic() + 30
            try:
                prefix = bytearray()
                descriptor = process.stdout.fileno()
                os.set_blocking(descriptor, False)
                with selectors.DefaultSelector() as selector:
                    selector.register(descriptor, selectors.EVENT_READ)
                    while len(prefix) < 4096:
                        remaining = deadline - time.monotonic()
                        if remaining <= 0 or not selector.select(remaining):
                            raise TimeoutError('native EPIPE control did not publish a prefix before its deadline')
                        try:
                            chunk = os.read(descriptor, 4096 - len(prefix))
                        except BlockingIOError:
                            continue
                        if not chunk:
                            break
                        prefix += chunk
                self.assertEqual(len(prefix), 4096)
                process.stdout.close()
                process.stdout = None
                _, error = process.communicate(timeout=max(0.001, deadline - time.monotonic()))
                code = process.returncode
                completed = True
            finally:
                try:
                    if not completed:
                        # Popen created this invocation's own session/group.
                        # Kill both tracer and tracee before reaping the leader.
                        try:
                            os.killpg(process.pid, signal.SIGKILL)
                        except ProcessLookupError:
                            pass
                        process.wait(timeout=10)
                finally:
                    if process.stdout is not None:
                        process.stdout.close()
                    process.stderr.close()
        self.assertEqual((code, error), (15, b''))
        self.assertEqual(prefix, expected_elf((opaque,) * 3)[:4096])
        trace = log.read_text()
        self.assertIn('EPIPE', trace)
        self.assertRegex(trace, r'write\(1,.*\)\s+= [1-9][0-9]*')
        self.observations.append({'kernel_write_failure': 'EPIPE', 'prefix_bytes': len(prefix),
                                  'returncode': code, 'syscall_trace_sha256': sha256(log.read_bytes()).hexdigest()})

    def test_copied_executable_empty_PATH_and_no_external_runtime(self):
        copied = self.case / 'arbitrary-name'
        copied.write_bytes(self.original_app)
        copied.chmod(0o500)
        wire = bundle([('a.hepta', 0o400, SMALL)])
        expected = self.run_app(wire, app=copied)
        strace = shutil.which('strace')
        self.assertIsNotNone(strace, 'the existing native qualification prerequisite strace is required')
        log = self.case / 'syscalls.log'
        process = subprocess.run([strace, '-f', '-o', str(log), '-e', 'trace=process,file,memory',
                                  str(copied), 'build'], input=wire, capture_output=True,
                                 env={'PATH': ''}, cwd=self.case, timeout=120)
        self.assertEqual((process.returncode, process.stdout, process.stderr), (0, expected, b''))
        trace = log.read_text()
        self.assertEqual(len(re.findall(r'\bexecve\(', trace)), 1, trace)
        self.assertNotRegex(trace, r'\b(?:execveat|clone|clone3|fork|vfork|open|openat|openat2|creat)\(')
        self.assertNotIn('PROT_WRITE|PROT_EXEC', trace)
        self.assertIn(str(LAYOUT['MAPSIZE']), trace)


if __name__ == '__main__':
    unittest.main()
