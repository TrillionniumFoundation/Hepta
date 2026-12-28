"""Native scalar leaf producer delivery and exact nested manifest controls."""
import json
import unittest

from hepta.hia_agent_assembly import assemble_program
from hepta.hia_program_runtime import _Machine, _Owner, _View
from tools import build_hia_scalar_leaf_native as v1, build_hia_scalar_leaf_immediates_native as v2
from tools.generate_hia_leaf_build import OUTPUT, generate
from tools.hia_leaf_native_build import PROFILES, check_profile, verify_manifest


class LeafBuildTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.program = assemble_program(OUTPUT.read_bytes())

    def invoke(self, request, expected=None, *, capacity=2048, code=0xffffffff):
        untouched = b'\xa5' * capacity
        owners = [_Owner(-1, bytearray(request)), _Owner(-2, bytearray(untouched)),
                  _Owner(-3, bytearray(b'\xa5' * 8))]
        vm = _Machine(self.program, 4_000_000, 64 << 20, None, 128)
        count, = vm.invoke(self.program.as_dict()['functions'][0],
                           [_View(owner, i != 0) for i, owner in enumerate(owners)])
        self.assertEqual(owners[0].data, request)
        self.assertEqual(count, code if expected is None else len(expected))
        value = expected or b''
        self.assertEqual(owners[1].data, value + untouched[len(value):])

    def test_headers_and_roles_stay_distinct(self):
        self.assertEqual(generate(), OUTPUT.read_bytes())
        for version, builder in enumerate((v1, v2), 1):
            source = builder.SOURCE.read_bytes()
            header = source.split(b'\n', 1)[0] + b'\n'
            sample = header + b'x'
            request = b'P' + bytes([version]) + sample
            standalone = builder.executable_source(sample)
            self.invoke(request, standalone)
            self.invoke(request, capacity=len(standalone)-1, code=0xfffffffe)
            self.invoke(request[:-1])
            self.invoke(b'P' + bytes([3-version]) + sample)
            self.invoke(b'P' + bytes([version]) + standalone)
            check_profile(sample, standalone, PROFILES[version].module)
            for bad in (sample, standalone[:-1], standalone+b'x'):
                with self.assertRaises(ValueError):
                    check_profile(sample, bad, PROFILES[version].module)
            with self.assertRaises(ValueError):
                check_profile(sample+sample, standalone+sample, PROFILES[version].module)

    def test_all_fields_and_canonical_bytes_before_selection(self):
        for version, p in PROFILES.items():
            names = sorted(p.owner.SOURCE_FILES)
            keys = [bytes([i])*32 for i in range(len(names)+4)]
            request = b'M' + bytes([version]) + b''.join(keys)
            expected = {'schema': p.owner.wire.MANIFEST_SCHEMA, 'profile': p.owner.wire.PRODUCER_PROFILE,
                        'target': p.owner.wire.TARGET, 'output_profile': 'elf-relocatable',
                        'executable_bytes': 79384 if version == 1 else 90216,
                        'executable_path': p.prefix + 'exec.elf',
                        'cold_report_sha256': keys[0].hex(), 'compiler_sha256': keys[1].hex(),
                        'executable_sha256': keys[2].hex(), 'image_sha256': keys[3].hex(),
                        'source_sha256': {k: v.hex() for k,v in zip(names,keys[4:],strict=True)}}
            raw = (json.dumps(expected, sort_keys=True, indent=2)+'\n').encode()
            self.invoke(request, raw, capacity=len(raw))
            self.invoke(request, capacity=len(raw)-1, code=0xfffffffe)
            verify_manifest(raw, expected)
            for bad in (raw[:-1], raw+b'\n', raw.replace(b': ', b':  ', 1), raw.replace(b'00', b'10', 1)):
                with self.assertRaises(ValueError):
                    verify_manifest(bad, expected)
            for bad in (b'', request[:-1], request+b'X', b'M'+bytes([3-version])+request[2:], b'X'+request[1:]):
                self.invoke(bad)

    def test_options_must_be_paired_before_io(self):
        for builder in (v1, v2):
            for options in (dict(source_builder_manifest='builder'), dict(source_builder_manifest_sha256='a' * 64)):
                with self.assertRaises(ValueError):
                    builder.build(None, None, None, **options)
