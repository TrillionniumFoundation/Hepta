"""Actual member groups, retained-object lifetimes, and shared transport bounds."""
from __future__ import annotations
from functools import lru_cache
from hashlib import sha256
import json
import os
from pathlib import Path
import struct
from types import FunctionType
import unittest
from hepta.hia_agent_assembly import assemble_program, render_assembly
from hepta.hia_program_runtime import _Machine, _Owner, _View
from tools import generate_hia_source_build as seed
from tools.generate_hia_artifact_publication import document
from tools.generate_hia_native_filter import template as filter_template
from tools.qualify_hia_selfhost_cli import inspect_executable
from tests import test_hia_source_build as seed_tests
from tests import test_hia_source_release_kit as kit_tests

ROOT = Path(__file__).resolve().parents[1]
EXAMPLES = ROOT / 'examples/hia_bootstrap'
FILTER = EXAMPLES / 'source_filter_member.hepta'
MEMBERS = EXAMPLES / 'current_release_member_sources.tsv'
OLD_WORK, GROUP_WORK, OLD_FRAME = 4259840, 5308416, 3149824
GROUP_FOUR = ('hia-workspace-compile', 'hia-core', 'hia-job-submit')
FRAME_SHAPES = {
    'hia-directory-package-build': (b'HIAINS01', False),
    'hia-workspace-compile': (b'HIAWCP02', True),
    'hia-core': (b'HIACS001', False),
    'hia-job-submit': (b'HIAJSBK1', False),
}

def word(state, at, value):
    struct.pack_into('<Q', state, at, value)

def member_rows():
    lines = MEMBERS.read_text().splitlines()
    if lines[0] != 'members\t201' or len(lines) != 202:
        raise ValueError('complete current member domain differs')
    rows = {}
    for line in lines[1:]:
        name, packer, *sources = line.split('\t')
        if name in rows:
            raise ValueError('duplicate member')
        rows[name] = (packer, tuple(tuple(item.split('=', 1)) for item in sources))
    return rows

def member_sources(name):
    return [(alias, (EXAMPLES / path).read_bytes()) for alias, path in member_rows()[name][1]]

def group_request(sources):
    raw = bytearray(struct.pack('<8sQ', b'HIAMUL01', len(sources)))
    for name, source in sources:
        name = name.encode('ascii')
        raw += struct.pack('<2Q', len(name), len(source)) + name + source
    return bytes(raw)

@lru_cache(maxsize=1)
def filter_program():
    return assemble_program(FILTER.read_bytes())

def call_vm(name, data=b'', output=b'', work=b'', scalars=()):
    program = filter_program()
    machine = _Machine(program, 4000000, 64 << 20, None, 256)
    source, target, state = bytearray(data), bytearray(output), bytearray(work)
    s, o, w = _Owner(-1, source), _Owner(-2, target), _Owner(-3, state)
    function = next(f for f in program.as_dict()['functions'] if f['name'] == name)
    if name == 'admit_source_group':
        args = [_View(s, False), _View(w, True)]
    elif name == 'retain_group_object':
        args = [_View(w, True), *scalars]
    else:
        args = [_View(s, False), _View(o, True), _View(w, True)]
    result = machine.invoke(function, args)[0]
    if bytes(source) != data:
        raise AssertionError('readonly member input changed')
    return result, bytes(target), bytes(state)

def frame_oracle(name, images):
    magic, profile = FRAME_SHAPES[name]
    return (magic + struct.pack('<' + 'Q' * len(images), *map(len, images))
            + (struct.pack('<Q', 1) if profile else b'') + b''.join(images))

def publication_oracle(executable, images):
    """The checked filter appends original-order objects and HIAOBJS1."""
    if not 2 <= len(images) <= 4 or any(not 0 < len(raw) <= seed.IMAGE_LIMIT for raw in images):
        raise ValueError('bounded complete object group required')
    inspect_executable(executable)
    footer = struct.pack('<' + 'Q' * (len(images) + 2) + '8s',
                         len(executable), *map(len, images), len(images), b'HIAOBJS1')
    return executable + b''.join(images) + footer

def retained_state(images):
    state = bytearray(GROUP_WORK)
    word(state, 24, len(images))
    word(state, 96, 196616)
    cursor = len(state)
    for index, image in enumerate(images):
        cursor -= len(image)
        state[cursor:cursor + len(image)] = image
        word(state, 112 + 16 * index, seed.WIRE_LIMIT + cursor)
        word(state, 120 + 16 * index, len(image))
    word(state, 1024, cursor)
    return state

def transport(images, work_bytes=None, frame_bytes=None):
    """Same full adapter and objects, varying only the declared resource bounds."""
    work_bytes = seed.POLICY_WORK_BYTES if work_bytes is None else work_bytes
    frame_bytes = seed.LAYOUT['FRAME_CAP'] if frame_bytes is None else frame_bytes
    layout = dict(seed.LAYOUT)
    work_delta = seed.POLICY_WORK_BYTES - work_bytes
    frame_delta = seed.LAYOUT['FRAME_CAP'] - frame_bytes
    for name in ('COMPWORK', 'FRAME'):
        layout[name] -= work_delta
    for name in ('OUT', 'WIRE', 'MAPSIZE'):
        layout[name] -= work_delta + frame_delta
    layout['FRAME_CAP'] = frame_bytes
    scope = dict(seed.template.__globals__, POLICY_WORK_BYTES=work_bytes, LAYOUT=layout)
    prefix, holes = FunctionType(seed.template.__code__, scope)()
    raw = bytearray(prefix + b''.join(images))
    struct.pack_into('<2Q', raw, 96, len(raw), len(raw))
    for name, at in holes.items():
        target = len(prefix)
        if name in ('compiler_hole', 'packer_hole'):
            target += len(images[0])
        if name == 'packer_hole':
            target += len(images[1])
        struct.pack_into('<i', raw, at, target - at - 4)
    return bytes(raw), layout

class SourceFilterWorkspaceSourceTests(unittest.TestCase):
    def test_public_contract_matches_shared_transport_layout(self):
        from tools.hia_selfhost_contract import support_contract
        declared = support_contract(ROOT)['native_assembly_source_build']
        expected = {
            'maximum_input_and_output_bytes': seed.WIRE_LIMIT,
            'maximum_source_and_image_bytes': seed.IMAGE_LIMIT,
            'mapping_bytes': seed.LAYOUT['MAPSIZE'],
            'minimum_policy_bytes': seed.MIN_POLICY_WORK_BYTES,
            'transport_policy_bytes': seed.POLICY_WORK_BYTES,
            'retained_composer_objects': seed.RETAINED_KIT_OBJECTS,
            'retained_source_group_objects': seed.RETAINED_GROUP_OBJECTS,
            'transport_retained_objects': seed.RETAINED_OBJECTS,
            'transport_frame_bytes': seed.LAYOUT['FRAME_CAP'],
            'compiler_input_output_workspace_bytes_each': seed.COMPILER_WORK_BYTES,
        }
        self.assertEqual({key: declared[key] for key in expected}, expected)
        # The admitted member table and simultaneous memory lifetimes are
        # checked separately; discovery must expose that same tested layout.
        self.assertEqual(declared['retained_composer_objects'], 3)
        self.assertEqual(declared['retained_source_group_objects'],
                         max(len(sources) for _, sources in member_rows().values()))
        self.assertEqual(declared['mapping_bytes'],
                         seed.LAYOUT['WIRE'] + seed.LAYOUT['WIRE_CAP'])

    def test_complete_transport_regions_cover_four_simultaneously_retained_objects(self):
        self.assertEqual((seed.RETAINED_KIT_OBJECTS, seed.RETAINED_GROUP_OBJECTS, seed.RETAINED_OBJECTS), (3, 4, 4))
        self.assertEqual(seed.POLICY_WORK_BYTES, GROUP_WORK)
        self.assertEqual(seed.MIN_POLICY_WORK_BYTES + 4 * seed.IMAGE_LIMIT, GROUP_WORK)
        self.assertEqual((seed.IMAGE_LIMIT, seed.COMPILER_WORK_BYTES, seed.WIRE_LIMIT), (1 << 20, 1 << 20, 64 << 20))
        spans = [(seed.LAYOUT['ARGS'], 4096), (seed.LAYOUT['WORK'], GROUP_WORK),
                 (seed.LAYOUT['COMPWORK'], seed.COMPILER_WORK_BYTES),
                 (seed.LAYOUT['FRAME'], seed.LAYOUT['FRAME_CAP']),
                 (seed.LAYOUT['OUT'], seed.WIRE_LIMIT), (seed.LAYOUT['WIRE'], seed.LAYOUT['WIRE_CAP'])]
        self.assertEqual([a + n for a, n in spans[:-1]], [a for a, _ in spans[1:]])
        self.assertTrue(all(a % 4096 == n % 4096 == 0 for a, n in spans))
        self.assertEqual(spans[-1][0] + spans[-1][1], seed.LAYOUT['MAPSIZE'])
        self.assertEqual(seed.LAYOUT['MAPSIZE'], 144781312)
        self.assertEqual(seed.LAYOUT['FRAME_CAP'], 4 * seed.IMAGE_LIMIT + 4096)
        self.assertLessEqual(48 + 4 * seed.IMAGE_LIMIT, seed.LAYOUT['FRAME_CAP'])

    def test_complete_current_member_table_and_actual_policy_group_bounds_agree(self):
        import re
        rows = member_rows()
        self.assertEqual(max(len(sources) for _, sources in rows.values()), seed.RETAINED_GROUP_OBJECTS)
        self.assertEqual(tuple(name for name, (_, sources) in rows.items() if len(sources) == 4), GROUP_FOUR)
        self.assertEqual(len(rows['hia-directory-package-build'][1]), 2)
        text = FILTER.read_text()
        body = text[text.index('fn admit_source_group('):].split('\nend', 1)[0]
        # Bind both comparisons of the same loaded count; a changed upper bound
        # must change the shared resource contract instead of silently drifting.
        counts = re.findall(r'  \w+:bool = compare\.lt\((\w+),(\w+)\)\n  (\w+):u64 = const\(\) \{"value":(\d+)\}\n  \w+:bool = compare\.gt\(\1,\3\)', body)
        self.assertEqual(len(counts), 1)
        constants = dict(re.findall(r'  (\w+):u64 = const\(\) \{"value":(\d+)\}', body))
        self.assertEqual(int(constants[counts[0][1]]), 2)
        self.assertEqual(int(counts[0][3]), seed.RETAINED_GROUP_OBJECTS)
        first = body.split('block b1', 1)[0]
        self.assertIn('"value":' + str(seed.MIN_POLICY_WORK_BYTES + seed.RETAINED_GROUP_OBJECTS * seed.IMAGE_LIMIT), first)

    def test_actual_first_and_all_four_source_groups_are_admitted_without_image_writes(self):
        for name in ('hia-directory-package-build', *GROUP_FOUR):
            with self.subTest(member=name):
                raw = group_request(member_sources(name))
                state = bytearray(GROUP_WORK)
                word(state, 0, 1)
                word(state, 8, 1)
                rc, output, after = call_vm('build_member', raw, b'output-canary', state)
                self.assertEqual((rc, output), (0, b'output-canary'))
                self.assertEqual(struct.unpack_from('<Q', after, 8)[0], 2)
                self.assertEqual(struct.unpack_from('<Q', after, 24)[0], len(member_sources(name)))
                self.assertEqual(struct.unpack_from('<Q', after, 40)[0], len(raw))
                self.assertEqual(struct.unpack_from('<Q', after, 1024)[0], GROUP_WORK)
                self.assertEqual(after[seed.IMAGE_AT:], bytes(state[seed.IMAGE_AT:]))

    def test_old_and_one_byte_short_workspace_refuse_first_without_writes(self):
        good = group_request(member_sources(GROUP_FOUR[0]))
        for size in (OLD_WORK, GROUP_WORK - 1):
            for raw in (good, b'HIAMUL01' + bytes(16)):
                with self.subTest(size=size, input_bytes=len(raw)):
                    state = bytearray([37]) * size
                    word(state, 0, 1)
                    word(state, 8, 1)
                    rc, output, after = call_vm('build_member', raw, b'output-canary', state)
                    self.assertEqual((rc, output, after), (17, b'output-canary', bytes(state)))
            # admit_source_images requires 24 bytes before inspecting the tag.
            # These inputs never reach admit_source_group's workspace guard.
            for input_size in range(24):
                with self.subTest(size=size, early_input_bytes=input_size):
                    state = bytearray([37]) * size
                    word(state, 0, 1)
                    word(state, 8, 1)
                    raw = (b'HIAMUL01' + bytes(16))[:input_size]
                    self.assertEqual(call_vm('build_member', raw, b'canary', state),
                                     (16, b'canary', bytes(state)))

    def test_four_retained_objects_survive_every_active_result_reuse(self):
        images = (b'alpha', bytes(range(64)), b'charlie' * 7, b'\xff\x00delta' * 9)
        state = bytearray([0x5a]) * GROUP_WORK
        word(state, 1024, GROUP_WORK)
        cursor = GROUP_WORK
        for index, image in enumerate(images):
            state[seed.IMAGE_AT:seed.MIN_POLICY_WORK_BYTES] = bytes([0x35]) * seed.IMAGE_LIMIT
            state[seed.IMAGE_AT:seed.IMAGE_AT + len(image)] = image
            word(state, 280 + 32 * index, index)
            expected = bytearray(state)
            cursor -= len(image)
            expected[cursor:cursor + len(image)] = image
            word(expected, 112 + 16 * index, seed.WIRE_LIMIT + cursor)
            word(expected, 120 + 16 * index, len(image))
            word(expected, 272 + 32 * index, seed.WIRE_LIMIT + cursor)
            word(expected, 280 + 32 * index, len(image))
            word(expected, 1024, cursor)
            rc, _, after = call_vm('retain_group_object', work=state, scalars=(index, len(image)))
            self.assertEqual((rc, after), (1, bytes(expected)))
            state = bytearray(after)
        self.assertEqual(bytes(state[cursor:]), b''.join(reversed(images)))

    def test_frame_preserves_complete_image_order_profile_and_canary(self):
        images = (b'a' * 7, b'bc' * 11, b'def' * 13, b'g' * 53)
        expected = frame_oracle(GROUP_FOUR[0], images)
        state = retained_state(images)
        after_expected = bytearray(state)
        word(after_expected, 80, len(expected))
        word(after_expected, 8, 5)
        rc, output, after = call_vm('frame_images', b'', bytes([0xa5]) * (len(expected) + 19), state)
        self.assertEqual((rc, output, after), (0, expected + bytes([0xa5]) * 19, bytes(after_expected)))

    def test_frame_header_capacity_refusal_has_no_writes(self):
        state = retained_state((b'a', b'b', b'c', b'd'))
        output = bytes([0xa5]) * 47
        self.assertEqual(call_vm('frame_images', b'', output, state), (17, output, bytes(state)))

    def test_late_frame_refusal_preserves_the_exact_preceding_write_sequence(self):
        images = (b'a' * 7, b'bc' * 11, b'def' * 13, b'g' * 53)
        whole = frame_oracle(GROUP_FOUR[0], images)
        state = retained_state(images)
        output = bytearray([0xa5]) * (len(whole) - 1)
        expected = bytearray(output)
        expected[:8] = b'HIAWCP02'
        word(expected, 40, 1)
        cursor = 48
        for index, image in enumerate(images[:3]):
            word(expected, 8 + 8 * index, len(image))
            expected[cursor:cursor + len(image)] = image
            cursor += len(image)
        self.assertEqual(call_vm('frame_images', b'', output, state), (17, bytes(expected), bytes(state)))

class SourceFilterWorkspaceNativeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        previous = os.environ.get('HEPTA_HIA_SOURCE_RELEASE_KIT_OBSERVATIONS')
        selected = os.environ.get('HEPTA_HIA_SOURCE_FILTER_WORKSPACE_OBSERVATIONS')
        if selected:
            os.environ['HEPTA_HIA_SOURCE_RELEASE_KIT_OBSERVATIONS'] = selected
        else:
            os.environ.pop('HEPTA_HIA_SOURCE_RELEASE_KIT_OBSERVATIONS', None)
        try:
            kit_tests.SourceReleaseKitNativeTests.setUpClass.__func__(cls)
        finally:
            if previous is None:
                os.environ.pop('HEPTA_HIA_SOURCE_RELEASE_KIT_OBSERVATIONS', None)
            else:
                os.environ['HEPTA_HIA_SOURCE_RELEASE_KIT_OBSERVATIONS'] = previous
        cls.filters, cls.group_cases = {}, []
        cls.evidence_scope += '; member filter workspace and frame component'

    setUp = kit_tests.SourceReleaseKitNativeTests.setUp
    native_call = classmethod(kit_tests.SourceReleaseKitNativeTests.native_call.__func__)
    run_composer = kit_tests.SourceReleaseKitNativeTests.run_composer

    @classmethod
    def tearDownClass(cls):
        record = {'schema': 'hepta.hia.source-filter-workspace-observations.v1',
                  'scope': cls.evidence_scope, 'filter_source_sha256': sha256(FILTER.read_bytes()).hexdigest(),
                  'member_table_sha256': sha256(MEMBERS.read_bytes()).hexdigest(),
                  'observations': cls.observations, 'groups': cls.group_cases,
                  'memory_layout': seed.LAYOUT, 'whole_native_delivery_qualified': False}
        (cls.folder / 'observations.json').write_text(json.dumps(record, sort_keys=True, indent=2) + '\n')
        if cls.temporary is not None:
            cls.temporary.cleanup()

    def executable(self, raw, label):
        path = self.case / label
        with path.open('xb') as stream:
            stream.write(raw)
        path.chmod(0o500)
        inspect_executable(raw)
        return path

    def current_filter(self, member):
        packer, _ = member_rows()[member]
        if packer not in self.filters:
            entries = [(seed.ROLE_NAMES[0], FILTER.read_bytes()),
                       (seed.ROLE_NAMES[1], self.sources[1][2]),
                       (seed.ROLE_NAMES[2], (EXAMPLES / packer).read_bytes())]
            attested = self.run_composer(kit_tests.request(entries, b'HIAKOBJ1'), 'filter-' + member)
            executable, selected = kit_tests.attested_objects(attested)
            images = tuple(selected[name] for name in seed.ROLE_NAMES)
            self.assertEqual(executable, seed_tests.expected_elf(images))
            path = self.executable(executable, 'filter-' + member)
            self.filters[packer] = path, images
        return self.filters[packer]

    def packed_oracle(self, member, images, packer_image, label):
        # Existing large-output adapter, with the original compiler workspace.
        # No synthetic ELF is accepted as the member's packed output.
        prefix, site = filter_template(output_bytes=seed.WIRE_LIMIT, workspace_bytes=seed.COMPILER_WORK_BYTES)
        raw = bytearray(prefix + packer_image)
        struct.pack_into('<2Q', raw, 96, len(raw), len(raw))
        struct.pack_into('<i', raw, site, len(prefix) - site - 4)
        packer = self.executable(bytes(raw), label + '-packer')
        frame = frame_oracle(member, images)
        return self.native_call(frame, '', packer, self.case, label + '-packing', args=[])

    def check_actual_member(self, name):
        app, embedded = self.current_filter(name)
        sources = member_sources(name)
        request = group_request(sources)
        actual = self.native_call(request, 'build', app, self.case, name + '-actual')
        images = [self.native_call(raw, 'compile', self.seed_app, self.case, name + '-independent-' + str(index))
                  for index, (_, raw) in enumerate(sources)]
        packed = self.packed_oracle(name, images, embedded[2], name + '-oracle')
        expected = publication_oracle(packed, images)
        self.assertEqual(actual, expected)
        inspect_executable(actual[:len(packed)])
        self.group_cases.append({'member': name, 'sources': len(sources),
                                 'input_bytes': len(request), 'input_sha256': sha256(request).hexdigest(),
                                 'image_bytes': list(map(len, images)),
                                 'image_sha256': [sha256(raw).hexdigest() for raw in images],
                                 'output_bytes': len(actual), 'output_sha256': sha256(actual).hexdigest(),
                                 'independent_complete_output_equal': True})

    def test_actual_first_member_matches_independent_native_compilation_and_packing(self):
        self.check_actual_member('hia-directory-package-build')

    def test_actual_all_three_four_source_groups_match_full_native_oracles(self):
        for member in GROUP_FOUR:
            with self.subTest(member=member):
                self.check_actual_member(member)

    def test_original_transport_work_refuses_actual_first_and_four_source_inputs(self):
        for member in ('hia-directory-package-build', GROUP_FOUR[0]):
            _, images = self.current_filter(member)
            raw, layout = transport(images, OLD_WORK, OLD_FRAME)
            self.assertEqual((layout['MAPSIZE'], layout['WIRE']), (142684160, 75571200))
            app = self.executable(raw, member + '-original-transport')
            self.native_call(group_request(member_sources(member)), 'build', app, self.case,
                             member + '-original-work-refusal', code=17)

    def test_maximum_four_objects_and_old_frame_refusal_use_actual_native_packer(self):
        member = GROUP_FOUR[0]
        _, embedded = self.current_filter(member)
        # Explicit resource fixture: produces four distinguishable maximum-size
        # images. It does not claim compilation or execution of their contents.
        # The real filter and real packer process every byte under their limits.
        source = '''def compile(s:readbuf, o:mutbuf, w:mutbuf) -> u32:
    if length(o) < 1048576:
        return 4294967295
    i = 0
    while i < 1048576:
        write(o, i, length(s), 8)
        i = i + 8
    return 1048576
'''
        source += seed.POLICY[seed.POLICY.index('\ndef copy_bytes('):]
        assembly = render_assembly(document(source, 'four_object_resource_fixture')).encode()
        test_compiler = self.native_call(assembly, 'compile', self.seed_app, self.case, 'resource-compiler')
        images = (embedded[0], test_compiler, embedded[2])
        app = self.executable(transport(images)[0], 'four-maximum-object-filter')
        sources = member_sources(member)
        self.assertEqual(len(set(len(raw) for _, raw in sources)), 4)
        objects = [struct.pack('<Q', len(raw)) * (seed.IMAGE_LIMIT // 8) for _, raw in sources]
        self.assertTrue(all(len(raw) == seed.IMAGE_LIMIT for raw in objects))
        frame = frame_oracle(member, objects)
        self.assertGreater(len(frame), OLD_FRAME)
        self.assertLessEqual(len(frame), seed.LAYOUT['FRAME_CAP'])
        actual = self.native_call(group_request(sources), 'build', app, self.case, 'four-maximum-objects')
        packed = self.packed_oracle(member, objects, embedded[2], 'four-maximum-oracle')
        expected = publication_oracle(packed, objects)
        self.assertEqual(actual, expected)
        inspect_executable(actual[:len(packed)])
        limited = self.executable(transport(images, frame_bytes=OLD_FRAME)[0], 'old-frame-filter')
        self.native_call(group_request(sources), 'build', limited, self.case, 'old-frame-refusal', code=17)
        self.group_cases.append({'member': member, 'resource_fixture': True, 'compiled_source_semantics_claimed': False,
                                 'retained_objects': 4, 'each_object_bytes': seed.IMAGE_LIMIT,
                                 'frame_bytes': len(frame), 'old_frame_bytes': OLD_FRAME,
                                 'old_frame_returncode': 17, 'output_sha256': sha256(actual).hexdigest(),
                                 'independent_complete_output_equal': True})

    def test_actual_source_group_domain_and_per_image_limits_remain_strict(self):
        app, _ = self.current_filter(GROUP_FOUR[0])
        sources = member_sources(GROUP_FOUR[0])
        valid = group_request(sources)
        invalid = [group_request([]), group_request(sources[:1]), group_request(sources + sources[:1]),
                   valid[:-1], group_request([(sources[0][0], bytes(seed.IMAGE_LIMIT + 1)), *sources[1:]])]
        for index, raw in enumerate(invalid):
            self.native_call(raw, 'build', app, self.case, 'invalid-' + str(index), code=16)

if __name__ == '__main__':
    unittest.main()
