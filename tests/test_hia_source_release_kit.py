"""Current primary kit policy: exact transport, object custody, native behavior."""
from __future__ import annotations

from hashlib import sha256
from functools import lru_cache
import itertools
import json
import os
from pathlib import Path
import re
import struct
import subprocess
from types import FunctionType
import unittest

from hepta.hia_agent_assembly import assemble_program, render_assembly
from hepta.hia_program_runtime import _Machine, _Owner, _View
from tools import generate_hia_source_build as seed
from tools.generate_hia_artifact_publication import document
from tests import test_hia_source_build as seed_tests

ROOT = Path(__file__).resolve().parents[1]
POLICY = ROOT / 'examples/hia_bootstrap/source_release_kit.hepta'
NORMALIZED_SHA = '64639aac84d7d32c0389633d63695463450464efa212aec42bf47bd791120cc5'
WORK_BYTES = 4259840
OBJECT_BASE = 1114112
OBJECT_BYTES = 1048576

def fixed_sites(text):
    start, end = text.index('\nfn f3('), text.index('\nfn f4(')
    body = text[start:end]
    const = re.compile(r'^  (v[0-9]+):u64 = const\(\) \{"value":([0-9]+)\}$', re.M)
    comparison = re.compile(
        r'^  (v[0-9]+):u64 = call\(v[0-9]+,(v[0-9]+),(v[0-9]+)\) \{"function":"f11"\}\n'
        r'  (v[0-9]+):u64 = const\(\) \{"value":([0-9]+)\}\n'
        r'  v[0-9]+:bool = compare.ne\(\1,\4\)$', re.M)
    result = []
    for block in re.split(r'(?=^block )', body, flags=re.M):
        at = start + body.index(block)
        constants = {name: int(value) for name, value in const.findall(block)}
        for match in comparison.finditer(block):
            result.append((at + match.start(5), at + match.end(5), constants[match[2]],
                           constants[match[3]], int(match[5])))
    return result

def word(work, at, value):
    struct.pack_into('<Q', work, at, value)

@lru_cache(maxsize=1)
def program_for_bytes(source):
    return assemble_program(source)

def call_vm(name, data=b'', output=b'', work=None):
    program = program_for_bytes(POLICY.read_bytes())
    machine = _Machine(program, 4000000, 64 << 20, None, 256)
    source, target = bytearray(data), bytearray(output)
    state = bytearray(WORK_BYTES) if work is None else bytearray(work)
    source_owner = _Owner(-1, source)
    target_owner = _Owner(-2, target)
    state_owner = _Owner(-3, state)
    functions = program.as_dict()['functions']
    function = next(f for f in functions if f['name'] == name)
    args = ([_View(source_owner, False), _View(target_owner, True), _View(state_owner, True)]
            if name == 'f0' else [_View(target_owner, True), _View(state_owner, True)])
    result = machine.invoke(function, args)[0]
    if bytes(source) != data:
        raise AssertionError('readonly source changed')
    return result, bytes(target), bytes(state)

def request(entries, tag=b'HIAKIT01'):
    raw = bytearray(struct.pack('<8sQ', tag, len(entries)))
    for name, source in entries:
        name = name.encode('ascii') if isinstance(name, str) else name
        raw += struct.pack('<2Q', len(name), len(source)) + name + source
    return bytes(raw)

def frame_state(images, tag=b'HIAKIT01'):
    work = bytearray(WORK_BYTES)
    for index, image in enumerate(images):
        word(work, 272 + index * 32, len(image))
        at = OBJECT_BASE + index * OBJECT_BYTES
        work[at:at + len(image)] = image
    word(work, 224, int.from_bytes(tag, 'little'))
    return work

def attested_objects(frame):
    """Independent decoding of the original HIAKIMG1 object-boundary footer."""
    if len(frame) < 240:
        raise ValueError('truncated kit object view')
    size, policy, compiler, packer, psite, csite, ksite, magic = struct.unpack_from('<7Q8s', frame, len(frame) - 64)
    sizes, sites = (policy, compiler, packer), (psite, csite, ksite)
    prefix = size - sum(sizes)
    if (magic != b'HIAKIMG1' or size != len(frame) - 64 or prefix < 176
            or not frame.startswith(b'\x7fELF\x02\x01\x01') or len(set(sites)) != 3
            or any(not 0 < count <= OBJECT_BYTES for count in sizes)
            or struct.unpack_from('<2Q', frame, 96) != (size, size)):
        raise ValueError('invalid kit object view')
    result, at = {}, prefix
    for role, count, site in zip(seed.ROLE_NAMES, sizes, sites, strict=True):
        if (not 176 < site <= prefix - 4 or frame[site - 1] != 0xe8
                or site + 4 + struct.unpack_from('<i', frame, site)[0] != at):
            raise ValueError('object call target differs')
        result[role] = frame[at:at + count]
        at += count
    return frame[:size], result

class SourceReleaseKitSourceTests(unittest.TestCase):
    def test_complete_primary_body_and_111_current_prefix_comparisons(self):
        text = POLICY.read_text()
        sites = fixed_sites(text)
        self.assertEqual(len(sites), 111)
        normalized = text
        for start, stop, _, _, _ in reversed(sites):
            normalized = normalized[:start] + '0' + normalized[stop:]
        self.assertEqual(sha256(normalized.encode('ascii')).hexdigest(), NORMALIZED_SHA)
        prefix, holes = seed.template()
        self.assertEqual(len(prefix), 905)
        covered = []
        for _, _, at, count, expected in sites:
            self.assertEqual(expected, int.from_bytes(prefix[at:at + count], 'little'))
            covered.extend(range(at, at + count))
        mutable = set(range(96, 112))
        for at in holes.values():
            mutable.update(range(at, at + 4))
        self.assertEqual(len(covered), len(set(covered)))
        self.assertEqual(set(covered), set(range(905)) - mutable)
        self.assertEqual(len(covered), 873)
        assemble_program(text)

    def test_explicit_three_object_layout_keeps_original_compiler_bounds(self):
        self.assertEqual(seed.MIN_POLICY_WORK_BYTES, OBJECT_BASE)
        self.assertEqual(seed.RETAINED_KIT_OBJECTS, 3)
        self.assertEqual(seed.RETAINED_GROUP_OBJECTS, 4)
        self.assertEqual(seed.RETAINED_OBJECTS, 4)
        self.assertEqual(seed.POLICY_WORK_BYTES, OBJECT_BASE + 4 * OBJECT_BYTES)
        self.assertGreaterEqual(seed.POLICY_WORK_BYTES, WORK_BYTES)
        self.assertEqual(OBJECT_BASE + 3 * OBJECT_BYTES, WORK_BYTES)
        self.assertEqual((seed.COMPILER_WORK_BYTES, seed.IMAGE_LIMIT, seed.WIRE_LIMIT),
                         (1048576, 1048576, 67108864))
        self.assertEqual(seed.LAYOUT['FRAME_CAP'], 4 * OBJECT_BYTES + 4096)
        self.assertEqual(seed.LAYOUT['MAPSIZE'], 144781312)

    def test_vm_workspace_first_refusal_preserves_all_bytes(self):
        for extent in (0, OBJECT_BASE, WORK_BYTES - 1):
            state = bytes([41]) * extent
            result, output, actual = call_vm('f0', b'', b'canary', state)
            self.assertEqual((result, output, actual), (17, b'canary', state))

    def test_vm_exact_build_arguments_and_unknown_commands(self):
        for operation in (b'build', b'pack', b'sources', b'compile', b'build\x00', b'BUILD', b''):
            state = bytearray(WORK_BYTES)
            raw = struct.pack('<2Q', 1, len(operation)) + operation
            result, output, actual = call_vm('f0', raw, b'canary', state)
            expected = bytearray(state)
            if operation == b'build':
                word(expected, 16, 1)
            self.assertEqual((result, output, actual),
                             (0 if operation == b'build' else 16, b'canary', bytes(expected)))

    def test_vm_complete_admission_role_locations_and_no_extra_writes(self):
        entries = list(zip(reversed(seed.ROLE_NAMES), (b'a', b'bb', b'ccc'), strict=True))
        for tag in (b'HIAKIT01', b'HIAKOBJ1'):
            raw = request(entries, tag)
            state = bytearray(WORK_BYTES)
            word(state, 0, 1)
            word(state, 16, 1)
            expected = bytearray(state)
            word(expected, 224, int.from_bytes(tag, 'little'))
            at = 16
            for name, source in entries:
                offset = at + 16 + len(name)
                index = seed.ROLE_NAMES.index(name)
                word(expected, 256 + 32 * index, offset)
                word(expected, 264 + 32 * index, len(source))
                at = offset + len(source)
            word(expected, 40, len(raw))
            word(expected, 16, 2)
            self.assertEqual(call_vm('f0', raw, b'canary', state), (0, b'canary', bytes(expected)))

    def test_vm_preflight_refusals_leave_output_untouched(self):
        entries = [(name, b'x') for name in seed.ROLE_NAMES]
        good = request(entries)
        invalid = [b'', good[:15], good[:-1], good + b'x', request(entries[:2]),
                   request(entries, b'HIANAM01'), request(entries, b'HIAREL01'),
                   request([entries[0], entries[0], entries[2]]),
                   request([('unknown.hepta', b'x'), *entries[1:]]),
                   request([(entries[0][0], b''), *entries[1:]])]
        for raw in invalid:
            state = bytearray(WORK_BYTES)
            word(state, 0, 1)
            word(state, 16, 1)
            result, output, _ = call_vm('f0', raw, b'canary', state)
            self.assertEqual((result, output), (16, b'canary'))

    def test_vm_three_object_copy_then_complete_second_compile_comparison(self):
        for index in range(6):
            role = index % 3
            image = bytes(range(1, 33))
            state = bytearray(WORK_BYTES)
            for at, value in ((0, 3), (16, 3), (32, index), (40, 1), (72, len(image))):
                word(state, at, value)
            state[65536:65536 + len(image)] = image
            target = OBJECT_BASE + role * OBJECT_BYTES
            expected = bytearray(state)
            if index < 3:
                word(expected, 272 + role * 32, len(image))
                expected[target:target + len(image)] = image
            else:
                word(state, 272 + role * 32, len(image))
                state[target:target + len(image)] = image
                expected = bytearray(state)
            word(expected, 16, 2)
            word(expected, 32, index + 1)
            self.assertEqual(call_vm('f0', b'x', b'canary', state), (0, b'canary', bytes(expected)))
            if index >= 3:
                state[target + 7] ^= 1
                self.assertEqual(call_vm('f0', b'x', b'canary', state), (19, b'canary', bytes(state)))

    def test_vm_frame_has_exact_original_objects_and_capacity_refusal(self):
        images = (b'first', b'second', b'third')
        state = frame_state(images)
        expected = struct.pack('<4Q', seed.PACK_MAGIC, *map(len, images)) + b''.join(images)
        after = bytearray(state)
        word(after, 80, len(expected))
        word(after, 16, 5)
        self.assertEqual(call_vm('f2', output=bytes(len(expected)), work=state), (0, expected, bytes(after)))
        short = bytes([205]) * (len(expected) - 1)
        self.assertEqual(call_vm('f2', output=short, work=state), (17, short, bytes(state)))

    def test_vm_every_prefix_word_dynamic_site_and_object_byte_is_checked(self):
        images = (b'policy', b'compiler', b'packer')
        output = seed_tests.expected_elf(images)
        state = frame_state(images)
        word(state, 72, len(output))
        expected = bytearray(state)
        word(expected, 88, len(output))
        word(expected, 16, 7)
        self.assertEqual(call_vm('f3', output=output, work=state), (0, output, bytes(expected)))
        sites = {at for _, _, at, _, _ in fixed_sites(POLICY.read_text())}
        sites |= {96, 104, *seed.template()[1].values(), 905, 911, 919}
        for at in sorted(sites):
            changed = bytearray(output)
            changed[at] ^= 1
            self.assertEqual(call_vm('f3', output=changed, work=state), (18, bytes(changed), bytes(state)))

    def test_vm_attested_footer_exact_bytes_and_one_byte_capacity_boundary(self):
        images = (b'policy', b'compiler', b'packer')
        elf = seed_tests.expected_elf(images)
        state = frame_state(images, b'HIAKOBJ1')
        word(state, 72, len(elf))
        short = elf + bytes([205]) * 63
        self.assertEqual(call_vm('f3', output=short, work=state), (17, short, bytes(state)))
        footer = struct.pack('<7Q8s', len(elf), *map(len, images), 358, 586, 708, b'HIAKIMG1')
        expected = bytearray(state)
        word(expected, 88, len(elf) + 64)
        word(expected, 16, 7)
        result = call_vm('f3', output=elf + bytes([205]) * 64, work=state)
        self.assertEqual(result, (0, elf + footer, bytes(expected)))
        self.assertEqual(attested_objects(result[1]), (elf, dict(zip(seed.ROLE_NAMES, images, strict=True))))

class SourceReleaseKitNativeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        previous = os.environ.get('HEPTA_HIA_SOURCE_BUILD_OBSERVATIONS')
        selected = os.environ.get('HEPTA_HIA_SOURCE_RELEASE_KIT_OBSERVATIONS')
        if selected:
            os.environ['HEPTA_HIA_SOURCE_BUILD_OBSERVATIONS'] = selected
        else:
            os.environ.pop('HEPTA_HIA_SOURCE_BUILD_OBSERVATIONS', None)
        try:
            seed_tests.SourceBuilderNativeTests.setUpClass.__func__(cls)
        finally:
            if previous is None:
                os.environ.pop('HEPTA_HIA_SOURCE_BUILD_OBSERVATIONS', None)
            else:
                os.environ['HEPTA_HIA_SOURCE_BUILD_OBSERVATIONS'] = previous
        cls.evidence_scope += '; independent current kit composer component'
        cls.seed_app = cls.app
        cls.case = cls.folder / 'construction'
        cls.case.mkdir(mode=0o700)
        cls.construction_sources = [(seed.ROLE_NAMES[0], POLICY.read_bytes()),
                                    (seed.ROLE_NAMES[1], cls.sources[1][2]),
                                    (seed.ROLE_NAMES[2], cls.sources[2][2])]
        group = cls.native_call(seed_tests.named_bundle(cls.construction_sources),
                                'sources', cls.seed_app, cls.case, 'composer-sources')
        images = seed_tests.unpack(group)
        cls.composer_image = images[b'source_build_policy.hepta.bin']
        executable = cls.native_call(group, 'pack', cls.seed_app, cls.case, 'composer-pack')
        cls.composer = cls.folder / 'hia-source-kit-composer'
        cls.composer.write_bytes(executable)
        cls.composer.chmod(0o500)
        cls.composer_bytes = executable
        cls.composer_sources_sha256 = {name: sha256(raw).hexdigest() for name, raw in cls.construction_sources}

    @classmethod
    def tearDownClass(cls):
        record = {'schema': 'hepta.hia.source-release-kit-observations.v1',
                  'scope': cls.evidence_scope, 'primary_source_sha256': sha256(POLICY.read_bytes()).hexdigest(),
                  'composer_sources': cls.composer_sources_sha256,
                  'composer_sha256': sha256(cls.composer_bytes).hexdigest(),
                  'compiler_sha256': sha256(cls.compiler_image).hexdigest(),
                  'observations': cls.observations, 'memory_layout': seed.LAYOUT,
                  'whole_native_delivery_qualified': False}
        (cls.folder / 'observations.json').write_text(json.dumps(record, sort_keys=True, indent=2) + '\n')
        if cls.temporary is not None:
            cls.temporary.cleanup()

    def setUp(self):
        type(self).serial += 1
        self.case = self.folder / ('case-' + str(self.serial))
        self.case.mkdir(mode=0o700)

    @classmethod
    def native_call(cls, raw, operation, app, folder, label, code=0, args=None):
        before = Path(app).read_bytes()
        result = subprocess.run([str(app), *(args if args is not None else [operation])],
                                input=raw, capture_output=True, cwd=folder, env={'PATH': ''}, timeout=120)
        record = {'case': label, 'argv': [str(app), *(args if args is not None else [operation])],
                  'input_bytes': len(raw), 'input_sha256': sha256(raw).hexdigest(),
                  'executable_sha256': sha256(before).hexdigest(), 'returncode': result.returncode,
                  'output_bytes': len(result.stdout), 'output_sha256': sha256(result.stdout).hexdigest(),
                  'stderr_sha256': sha256(result.stderr).hexdigest()}
        for suffix, data in (('input.bin', raw), ('stdout.bin', result.stdout), ('stderr.bin', result.stderr)):
            path = folder / (label + '.' + suffix)
            with path.open('xb') as stream:
                stream.write(data)
            record[suffix] = str(path)
        cls.observations.append(record)
        if Path(app).read_bytes() != before or result.returncode != code or result.stderr or code and result.stdout:
            raise AssertionError(record)
        return result.stdout

    def run_composer(self, raw, label, code=0, args=None, app=None):
        return self.native_call(raw, 'build', app or self.composer, self.case, label, code, args)

    def test_actual_build_is_exact_independent_seed_elf(self):
        raw = request([(name, source) for name, _, source in self.sources])
        self.assertEqual(self.run_composer(raw, 'complete-build'), self.original_app)

    def test_actual_attested_objects_match_all_independent_native_images(self):
        raw = request([(name, source) for name, _, source in self.sources], b'HIAKOBJ1')
        frame = self.run_composer(raw, 'complete-objects')
        elf, objects = attested_objects(frame)
        expected = (self.policy_image, self.compiler_image, self.packer_image)
        self.assertEqual(elf, self.original_app)
        self.assertEqual(objects, dict(zip(seed.ROLE_NAMES, expected, strict=True)))
        self.assertEqual(frame[-64:], struct.pack('<7Q8s', len(elf), *map(len, expected), 358, 586, 708, b'HIAKIMG1'))

    def test_actual_all_role_permutations_produce_identical_complete_elf(self):
        entries = [(name, source) for name, _, source in self.sources]
        for index, values in enumerate(itertools.permutations(entries)):
            self.assertEqual(self.run_composer(request(values), 'permutation-' + str(index)), self.original_app)

    def test_actual_wrong_domain_names_extents_and_commands_publish_nothing(self):
        entries = [(name, b'x') for name in seed.ROLE_NAMES]
        good = request(entries)
        invalid = [b'', good[:15], good[:-1], good + b'x', request(entries[:2]),
                   request(entries, b'HIANAM01'), request(entries, b'HIAREL01'),
                   request([entries[0], entries[0], entries[2]]),
                   request([('unknown.hepta', b'x'), *entries[1:]]),
                   request([(seed.ROLE_NAMES[0], b''), *entries[1:]]),
                   request([(seed.ROLE_NAMES[0], bytes(OBJECT_BYTES + 1)), *entries[1:]])]
        for index, raw in enumerate(invalid):
            self.run_composer(raw, 'invalid-' + str(index), code=16)
        for index, args in enumerate(([], ['pack'], ['sources'], ['compile'], ['build', 'extra'])):
            self.run_composer(good, 'command-' + str(index), code=16, args=args)

    def test_actual_compile_failure_at_each_role_publishes_nothing(self):
        entries = [(name, source) for name, _, source in self.sources]
        for index in range(3):
            changed = list(entries)
            changed[index] = (changed[index][0], b'not HIA assembly')
            self.run_composer(request(changed), 'compile-failure-' + str(index), code=18)

    def test_actual_wrong_packer_fixed_prefix_is_rejected_after_compilation(self):
        source = seed.packer_source()
        prefix = int.from_bytes(seed.template()[0][:8], 'little')
        old = f'    write(o, 0, {prefix}, 8)\n'
        self.assertEqual(source.count(old), 1)
        source = source.replace(old, f'    write(o, 0, {prefix ^ 1}, 8)\n')
        changed = render_assembly(document(source, 'source_build_packer')).encode()
        entries = [(name, changed if index == 2 else raw) for index, (name, _, raw) in enumerate(self.sources)]
        changed_image = self.native_call(changed, 'compile', self.seed_app, self.case, 'changed-packer-image')
        selected = self.run_composer(request(entries), 'changed-embedded-packer')
        self.assertEqual(selected, seed_tests.expected_elf((self.policy_image, self.compiler_image, changed_image)))
        images = (self.composer_image, self.compiler_image, changed_image)
        group = seed_tests.bundle([(name + '.bin', 0o400, image)
                                  for name, image in zip(seed.ROLE_NAMES, images, strict=True)])
        faulty = self.native_call(group, 'pack', self.seed_app, self.case, 'faulty-composer-pack')
        self.assertEqual(faulty, seed_tests.expected_elf(images))
        path = self.case / 'wrong-prefix-composer'
        path.write_bytes(faulty)
        path.chmod(0o500)
        original = [(name, raw) for name, _, raw in self.sources]
        self.run_composer(request(original), 'invalid-packer-prefix', code=18, app=path)

    def test_actual_old_transport_workspace_is_refused_before_input(self):
        layout = dict(seed.LAYOUT)
        old_bytes = seed.MIN_POLICY_WORK_BYTES
        for name in ('COMPWORK', 'FRAME', 'OUT', 'WIRE', 'MAPSIZE'):
            layout[name] -= seed.POLICY_WORK_BYTES - old_bytes
        scope = dict(seed.template.__globals__, POLICY_WORK_BYTES=old_bytes, LAYOUT=layout)
        prefix, holes = FunctionType(seed.template.__code__, scope)()
        images = (self.composer_image, self.compiler_image, self.packer_image)
        raw = bytearray(prefix + b''.join(images))
        struct.pack_into('<2Q', raw, 96, len(raw), len(raw))
        for name, at in holes.items():
            target = len(prefix)
            if name in ('compiler_hole', 'packer_hole'):
                target += len(images[0])
            if name == 'packer_hole':
                target += len(images[1])
            struct.pack_into('<i', raw, at, target - at - 4)
        path = self.case / 'old-workspace-composer'
        path.write_bytes(raw)
        path.chmod(0o500)
        self.run_composer(b'', 'old-workspace-refusal', code=17, app=path)

if __name__ == '__main__':
    unittest.main()
