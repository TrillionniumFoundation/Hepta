"""Independent HIA VM checks for the three classic Core JSON CLI profiles."""
import json
import struct
import unittest

from hepta.hia_agent_assembly import assemble_program
from hepta.hia_program_runtime import _Machine, _Owner, _View
from hepta.hia_program_selfhost import SOURCE_FILES, PROFILE, SCHEMA, TARGET
from tools.build_hia_core_json_cli import build
from tools.generate_hia_core_json_build import OUTPUT, generate, BEFORE, AFTER
from tools.hia_core_json_native_build import check_frame, verify_selection


def row(data):
    return struct.pack('<Q', len(data)) + data


class CoreJsonBuildTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.program = assemble_program(OUTPUT.read_bytes())

    def invoke(self, request, expected=None, *, capacity=2048, code=0xffffffff):
        untouched = b'\xa5' * capacity
        owners = [_Owner(-1, bytearray(request)), _Owner(-2, bytearray(untouched)),
                  _Owner(-3, bytearray(b'\xa5' * 8))]
        vm = _Machine(self.program, 2_000_000, 64 << 20, None, 128)
        count, = vm.invoke(self.program.as_dict()['functions'][0],
                           [_View(owner, i != 0) for i, owner in enumerate(owners)])
        self.assertEqual(owners[0].data, request)
        self.assertEqual(count, code if expected is None else len(expected))
        value = expected or b''
        self.assertEqual(owners[1].data, value + untouched[len(value):])

    def test_generator_and_packer_body(self):
        self.assertEqual(generate(), OUTPUT.read_bytes())
        data = b'\xff\0demo'
        self.invoke(b'P' + BEFORE + data, AFTER + data, capacity=len(AFTER + data))
        self.invoke(b'P' + BEFORE + data, capacity=len(AFTER + data)-1, code=0xfffffffe)
        for bad in (b'', b'X?', b'P', b'P' + BEFORE, b'P' + BEFORE.replace(b'v8', b'v9') + data,
                    b'P' + BEFORE.replace(b'packer', b'kernel') + data):
            self.invoke(bad)

    def test_exact_frames_and_refusals(self):
        a, b = b'a\0', b'\xffxyz'
        for tag, name in enumerate(('flat', 'elf', 'exec')):
            data = bytes([70, tag]) + row(a) + row(b)
            expected = struct.pack('<8s3Q', b'HIAJCLI1', len(a), len(b), tag) + a + b
            self.invoke(data, expected, capacity=len(expected))
            self.invoke(data, capacity=len(expected)-1, code=0xfffffffe)
            check_frame(expected, a, b, name)
            for at in (0, 8, 16, 24, 32, len(expected)-1):
                changed = bytearray(expected)
                changed[at] ^= 1
                with self.assertRaises(ValueError):
                    check_frame(bytes(changed), a, b, name)
        for bad in (b'F', b'F\x03' + row(a) + row(b), data[:-1], data + b'!', b'F\0' + row(b'') + row(b),
                    b'F\0' + row(a) + row(b''), b'F\0' + b'\xff' * 8 + row(b), b'F\0' + row(a) + b'\xff' * 9):
            self.invoke(bad)

    def test_classic_selection_is_canonical_and_bound_to_payload_length(self):
        hashes = [bytes([i]) * 32 for i in range(1, 10)]
        bundle = b'M' + b''.join(hashes)
        for count in (1, 9, 10, 99, 100, 1000):
            expected = dict(cold_report_sha256=hashes[0].hex(), compiler_sha256=hashes[1].hex(),
                            executable_bytes=count, executable_path='hia-core-json',
                            executable_sha256=hashes[2].hex(), frontend_sha256=hashes[3].hex(),
                            output_profile='elf', packer_sha256=hashes[4].hex(),
                            profile=PROFILE, schema=SCHEMA, target=TARGET,
                            source_sha256=dict(zip(sorted(SOURCE_FILES), (h.hex() for h in hashes[5:]), strict=True)))
            raw = (json.dumps(expected, indent=2, sort_keys=True) + '\n').encode()
            self.invoke(bundle + bytes(count), raw, capacity=len(raw))
            verify_selection(raw, expected)
        self.invoke(bundle)
        self.invoke(bundle + bytes(count), capacity=len(raw)-1, code=0xfffffffe)
        for bad in (raw + b'\n', raw.replace(b'1000,', b'1e3,'), raw.replace(b'elf"', b'exec"'),
                    raw.replace(b'  "profile"', b'   "profile"'), raw.replace(b'v1"', b'v2"'),
                    raw.replace(b'{\n', b'{\n  "target": "x86_64-unknown-linux-gnu",\n', 1)):
            with self.assertRaises(ValueError):
                verify_selection(bad, expected)

    def test_different_compiler_families_do_not_mix(self):
        pair = dict(source_builder_manifest='builder', source_builder_manifest_sha256='a' * 64)
        for options in (dict(source_builder_manifest='builder'), dict(source_builder_manifest_sha256='a' * 64),
                        dict(keyword_qualification='keyword', output_profile='elf', **pair),
                        dict(keyword_qualification='keyword', output_profile='exec', **pair),
                        dict(output_profile='keyword', **pair)):
            with self.assertRaises(ValueError):
                build(None, None, None, **options)
