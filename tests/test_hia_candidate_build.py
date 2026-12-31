"""Check all original candidate shapes against the independent HIA VM."""
from collections import Counter
import json
import struct
import unittest

from hepta.hia_agent_assembly import assemble_program
from hepta.hia_program_runtime import _Machine, _Owner, _View
from tools.build_hia_json_preflight import CANDIDATES, CANDIDATE_ROLES, ROOT, build, protocol_version
from tools.generate_hia_candidate_build import OUTPUT, generate
from tools.hia_candidate_native_build import IMAGES, member


class CandidateBuildTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.program = assemble_program(OUTPUT.read_bytes())

    def invoke(self, request, expected=None, *, capacity=512, scratch=85, code=0xffffffff):
        untouched = b'\xa5' * capacity
        owners = [_Owner(-1, bytearray(request)), _Owner(-2, bytearray(untouched)),
                  _Owner(-3, bytearray(b'\xa5' * scratch))]
        vm = _Machine(self.program, 2_000_000, 64 << 20, None, 128)
        count, = vm.invoke(self.program.as_dict()['functions'][0],
                           [_View(owner, i != 0) for i, owner in enumerate(owners)])
        self.assertEqual(owners[0].data, request)
        self.assertEqual(count, code if expected is None else len(expected))
        value = expected or b''
        self.assertEqual(owners[1].data, value + untouched[len(value):])

    def test_source_and_reviewed_candidate_set(self):
        self.assertEqual(OUTPUT.read_bytes(), generate())
        self.assertEqual(set(CANDIDATES), set(IMAGES))
        self.assertEqual(len(CANDIDATES), 55)
        self.assertEqual(Counter(protocol_version(k) for k in CANDIDATES), {'1': 46, '2': 6, '3': 3})

    def test_legacy_wire_roles_remain_stable(self):
        original = (
            'agent-journal',
            'agent-slice',
            'agent-snapshot',
            'agent-snapshot-json',
            'arm64-encoding',
            'arm64-object-container',
            'arm64-scalar-lowering',
            'arm64-scalar-packet',
            'assembly-core',
            'assembly-renderer',
            'borrowed-cfg-module-frontend',
            'borrowed-cfg-module-linker',
            'borrowed-cfg-module-object',
            'borrowed-module-frontend',
            'borrowed-module-linker',
            'borrowed-module-object',
            'borrowed-write-module-frontend',
            'borrowed-write-module-linker',
            'borrowed-write-module-object',
            'candidate-budget',
            'canonical',
            'capability-renaming',
            'composite-constructor-owner',
            'composite-constructor-render',
            'composite-function-admit',
            'composite-function-advanced',
            'composite-function-records',
            'composite-function-render',
            'composite-function-terms',
            'composite-outer-owner',
            'composite-outer-render',
            'composite-types',
            'core-admission',
            'core-frontend',
            'core-module-graph',
            'core-workspace-facts',
            'core-workspace-json',
            'core-workspace-materialize',
            'decode',
            'elf-linker',
            'execution-budget',
            'function-shape',
            'instruction-policy',
            'machine-encoding',
            'machine-plan',
            'native-filter',
            'preflight',
            'program-shape',
            'retirement-state',
            'scalar-helper-module-frontend',
            'scalar-helper-module-object',
            'scalar-module-object',
            'task-helpers',
            'worker-request',
        )
        self.assertEqual({key: CANDIDATE_ROLES[key] for key in original},
                         {key: tag for tag, key in enumerate(original, 1)})
        self.assertEqual(CANDIDATE_ROLES['decode-positions'], 55)
        self.assertEqual(set(CANDIDATE_ROLES), set(CANDIDATES))
        self.assertEqual(set(CANDIDATE_ROLES.values()), set(range(1, 56)))

    def test_every_candidate_name_original_header_and_manifest(self):
        keys = bytes(range(96))
        for key, tag in sorted(CANDIDATE_ROLES.items(), key=lambda item: item[1]):
            name, protocol = CANDIDATES[key]
            with self.subTest(candidate=key):
                label = (name + '.hepta').encode()
                header = (ROOT / 'examples/hia_bootstrap' / label.decode()).read_bytes().split(b'\n', 1)[0]
                data = header + b'\n\xff'
                package = struct.pack('<8s5Q', b'HIAREL01', 1, 0, len(label), 0o400, len(data)) + label + data
                self.invoke(bytes([87, tag]) + data, package, capacity=len(package))
                member(package, data, name, 1)
                record = {'schema': 'hepta.hia.' + protocol + '-native.v' + protocol_version(key),
                          'image_path': protocol + '.image.bin', 'compiler_sha256': keys[:32].hex(),
                          'image_sha256': keys[32:64].hex(), 'source_sha256': keys[64:].hex()}
                raw = (json.dumps(record, sort_keys=True, indent=2) + '\n').encode()
                self.invoke(bytes([77, tag]) + keys, raw, capacity=len(raw))

    def test_malformed_and_capacity_failures_leave_output_intact(self):
        keys = bytes(96)
        source = b'W\x01hia-asm.v1 hepta.hia.program.v8 agent_journal\nx'
        for bad in (b'', b'M', b'M\0' + keys, b'M\x38' + keys, b'M\xff' + keys,
                    b'M\x01' + keys[:-1], b'M\x01' + keys + b'x', b'X\x01' + keys, source[:-1],
                    source.replace(b'v8', b'v9'), source.replace(b'\x01', b'\x02'),
                    source.replace(b'agent_journal', b'selfhost')):
            self.invoke(bad)
        self.invoke(source, scratch=84, code=0xfffffffe)
        self.invoke(source, capacity=16, code=0xfffffffe)
        self.invoke(b'M\x01' + keys, capacity=16, code=0xfffffffe)

    def test_native_selection_is_explicit_and_separate_from_keyword(self):
        for options in ({'source_builder_manifest': 'builder'}, {'source_builder_manifest_sha256': '0' * 64},
                        {'candidate': 'unreviewed'}, {'keyword_qualification': 'fixture'},
                        {'candidate': 'core-frontend', 'keyword_qualification': 'fixture',
                         'source_builder_manifest': 'builder', 'source_builder_manifest_sha256': '0' * 64}):
            with self.assertRaises(ValueError):
                build(None, None, None, **options)

    def test_bounded_echo_and_image_are_independent(self):
        name = 'owner'
        label = b'owner.hepta'
        source = b'source'
        header = struct.pack('<8s5Q', b'HIAREL01', 2, 0, len(label), 0o400, len(source))
        image = b'image'
        output = label + b'.bin'
        good = header + label + source + struct.pack('<3Q', len(output), 0o400, len(image)) + output + image
        self.assertEqual(member(good, source, name, 2), image)
        for bad in (good[:-1], good + b'!', good.replace(b'owner', b'other'), good.replace(b'source', b'echoed'),
                    good.replace(output, b'owner.hepta.bad'), good.replace(b'HIAREL01', b'HIAREL02')):
            with self.assertRaises(ValueError):
                member(bad, source, name, 2)
