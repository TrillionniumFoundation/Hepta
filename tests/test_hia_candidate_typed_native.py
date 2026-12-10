"""Actual native policy calls over synthetic, non-qualifying metadata fixtures.

HIA_CANDIDATE_TYPED_IMAGE must select a compiled policy. Final installed Worker
qualification remains a separate same-source release and installation campaign.
"""
from copy import deepcopy
import ctypes
from hashlib import sha256
import json
import os
from pathlib import Path
import struct
import unittest

from hepta.hia_json_preflight_native import NativeHiaJsonImage
from hepta.hia_nominal_program_native import PROFILE as NP, SCHEMA as NS, SOURCE_FILES as NOMINAL
from hepta.hia_typed_native_coordinator import (
    PROFILE, ROLE_SOURCES, ROLES, WORKSPACE_SCHEMA, EXECUTABLE_LIMIT,
)
from hepta.hia_typed_native_product import NATIVE_SOURCE_FILES, SCHEMA


def encode(value):
    return (json.dumps(value, sort_keys=True, separators=(',', ':')) + '\n').encode()


def manifests():
    digest = lambda value: sha256(value.encode()).hexdigest()
    sources = {name: digest(name) for name in NATIVE_SOURCE_FILES}
    nominal = {'schema': NS, 'profile': NP, 'executable_path': 'hia-nominal-constructor',
               'executable_bytes': 1024, 'executable_sha256': digest('fixture nominal'),
               'compiler_sha256': digest('fixture compiler'), 'cold_report_sha256': digest('fixture cold'),
               'source_sha256': {name: sources[name] for name in NOMINAL}}
    roles, cursor = {}, 512
    for name, _, schema in ROLES:
        roles[name] = {'schema': schema, 'source_path': ROLE_SOURCES[name],
                       'source_sha256': sources[ROLE_SOURCES[name]],
                       'image_sha256': digest('fixture image ' + name), 'image_bytes': 100, 'offset': cursor}
        cursor += 100
    product = {'schema': SCHEMA, 'profile': PROFILE, 'workspace_schema': WORKSPACE_SCHEMA,
               'nominal_profile': 4, 'compiler_sha256': nominal['compiler_sha256'],
               'cold_report_sha256': nominal['cold_report_sha256'],
               'source_authority_sha256': sources['docs/HIA_NATIVE_SOURCE_AUTHORITY.json'],
               'source_contract_sha256': sources['docs/HIA_SELFHOST_CORE_SUPPORT.json'],
               'executable_path': 'hia-typed-workspace', 'executable_bytes': cursor + 1024,
               'executable_sha256': digest('fixture coordinator'),
               'nominal_manifest_path': 'hia-typed-workspace-nominal.json',
               'nominal_manifest_sha256': sha256(encode(nominal)).hexdigest(),
               'packer_image_sha256': digest('fixture packer'), 'roles': roles, 'source_sha256': sources}
    return product, nominal


@unittest.skipUnless(os.environ.get('HIA_CANDIDATE_TYPED_IMAGE'), 'requires the actual native policy image')
class CandidateTypedNativeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        raw = Path(os.environ['HIA_CANDIDATE_TYPED_IMAGE']).read_bytes()
        cls.image = NativeHiaJsonImage(raw, sha256(raw).hexdigest())

    def invoke(self, payload, *, refused=False):
        source = ctypes.create_string_buffer(payload)
        output = ctypes.create_string_buffer(4 << 20)
        work = ctypes.create_string_buffer(1 << 20)
        count = self.image._entry(source, len(payload), output, len(output), work, len(work))
        self.assertEqual(source.raw, payload + b'\0')
        if refused:
            self.assertEqual(count, 0xfffffffd)
            return None
        self.assertLess(count, len(output))
        self.assertGreater(count, 0)
        return output.raw[:count]

    def binding(self):
        product, nominal = manifests()
        binding = self.invoke(encode([product, nominal]))
        self.assertEqual(len(binding), 248)
        self.assertEqual(binding[:8], b'HIATBD01')
        self.assertEqual(struct.unpack_from('<2Q', binding, 8), (product['executable_bytes'], 1024))
        expected = (product['compiler_sha256'], product['cold_report_sha256'],
                    product['source_authority_sha256'], product['source_contract_sha256'],
                    product['executable_sha256'], nominal['executable_sha256'], product['nominal_manifest_sha256'])
        self.assertEqual(binding[24:], b''.join(bytes.fromhex(value) for value in expected))
        return product, nominal, binding

    def test_exact_product_nominal_and_all_source_bindings(self):
        self.binding()

    def test_original_product_envelope_and_complete_explicit_source_inventory(self):
        product, nominal = manifests()
        added = 'examples/hia_bootstrap/core_cli/source_input.hepta'
        self.assertEqual((len(product['source_sha256']), len(nominal['source_sha256'])), (39, 26))
        self.assertIn(added, product['source_sha256'])
        self.assertIn(added, nominal['source_sha256'])
        # Product metadata retains its original envelope. The installed Worker
        # additionally retains its separate eight MiB sealed-role limit.
        cursor = 65536
        for role, _, _ in ROLES:
            product['roles'][role]['offset'] = cursor
            product['roles'][role]['image_bytes'] = 1 << 20
            cursor += 1 << 20
        nominal['executable_bytes'] = 8 << 20
        product['executable_bytes'] = cursor + nominal['executable_bytes']
        product['nominal_manifest_sha256'] = sha256(encode(nominal)).hexdigest()
        self.assertEqual(product['executable_bytes'], EXECUTABLE_LIMIT)
        self.assertEqual(struct.unpack_from('<Q', self.invoke(encode([product, nominal])), 8)[0], EXECUTABLE_LIMIT)
        bad = deepcopy(product); bad['executable_bytes'] += 1
        self.invoke(encode([bad, nominal]), refused=True)
        old_product, old_nominal = deepcopy(product), deepcopy(nominal)
        del old_product['source_sha256'][added]
        del old_nominal['source_sha256'][added]
        old_product['nominal_manifest_sha256'] = sha256(encode(old_nominal)).hexdigest()
        self.invoke(encode([old_product, old_nominal]), refused=True)
        for target in (0, 1):
            p, n = deepcopy(product), deepcopy(nominal)
            (p, n)[target]['source_sha256'][added] = '7' * 64
            p['nominal_manifest_sha256'] = sha256(encode(n)).hexdigest()
            self.invoke(encode([p, n]), refused=True)

    def test_metadata_neighbours_are_refused(self):
        product, nominal = manifests()
        cases = []
        for key, value in [('schema', 'other'), ('nominal_profile', 3), ('nominal_profile', 4.0),
                           ('executable_path', '../hia-typed-workspace'), ('compiler_sha256', '0' * 64),
                           ('cold_report_sha256', '1' * 64), ('source_authority_sha256', '2' * 64),
                           ('source_contract_sha256', '3' * 64),
                           ('executable_bytes', product['executable_bytes'] + 1),
                           ('nominal_manifest_path', 'other.json')]:
            p = deepcopy(product); p[key] = value
            cases.append((key, p, nominal))
        for target in (0, 1):
            p, n = deepcopy(product), deepcopy(nominal)
            changed = (p, n)[target]
            changed['source_sha256'][next(iter(changed['source_sha256']))] = '4' * 64
            cases.append(('source-' + str(target), p, n))
            p, n = deepcopy(product), deepcopy(nominal)
            (p, n)[target]['unexpected'] = True
            cases.append(('extra-' + str(target), p, n))
        for key, value in [('offset', 513), ('image_bytes', 0), ('schema', 'other'), ('source_path', 'other')]:
            p = deepcopy(product); p['roles']['facts'][key] = value
            cases.append(('role-' + key, p, nominal))
        for name, p, n in cases:
            with self.subTest(name=name): self.invoke(encode([p, n]), refused=True)
        raw = encode([product, nominal])
        self.invoke(raw.replace(b'"profile":', b'"profile":0,"profile":', 1), refused=True)
        self.invoke(raw[:-2], refused=True)

    def observation(self, tag, first, second, source_size, code):
        product, _, binding = self.binding()
        header = struct.pack('<8s5Q', tag, code, source_size, len(first), len(second), len(binding))
        return header + sha256(encode(product)).digest() + binding + first + second

    @staticmethod
    def receipt(raw):
        return b'{"sha256":"' + sha256(raw).hexdigest().encode() + b'","bytes":' + str(len(raw)).encode() + b'}\n'

    def test_success_binds_source_core_and_native_tuple(self):
        source, core = b'{"workspace":6}', b'{"primitive":9}'
        wire = self.observation(b'HIATOK01', self.receipt(core), self.receipt(source), len(source), len(core))
        report = json.loads(self.invoke(wire))
        self.assertEqual(report['core_sha256'], sha256(core).hexdigest())
        self.assertEqual(report['input_sha256'], sha256(source).hexdigest())
        typed = report['typed_workspace_import']
        self.assertEqual(typed['native_process_returncode'], 0)
        self.assertFalse(typed['host_semantic_fallback'])
        self.assertFalse(typed['whole_language_qualified'])
        self.assertEqual(typed['native_required_stages'], ['facts', 'types', 'functions', 'materializer', 'nominal', 'exports', 'primitive'])
        self.assertEqual(len(typed['current_build']), 8)
        self.invoke(wire + b'x', refused=True)
        self.invoke(wire.replace(b'"bytes":15', b'"bytes":16', 1), refused=True)

    def test_complete_refusal_and_unsigned_status_are_retained(self):
        source = b'{"workspace":6}'
        for rc, stage, status, diagnostic in ((2, 1, 0xffffffff, b''), (3, 2, 0xfffffffe, b''),
                (2, 5, 2, b'{"native":"nominal rejected"}'), (4, 5, 0xffffffffffffffff, bytes(range(256)) * 256)):
            with self.subTest(rc=rc, stage=stage):
                frame = struct.pack('<8s3Q', b'HIATERR1', stage, status, len(diagnostic)) + diagnostic
                wire = self.observation(b'HIATEV01', self.receipt(source), frame, len(source), rc)
                report = json.loads(self.invoke(wire))
                self.assertEqual(report['coordinator_returncode'], rc)
                self.assertEqual(report['stage_index'], stage)
                self.assertEqual(report['status_bits'], str(status))
                self.assertEqual(bytes.fromhex(report['raw_stderr_hex']), frame)
                self.assertEqual(bytes.fromhex(report['nominal_diagnostic_hex']), diagnostic)

    def test_malformed_refusal_never_becomes_evidence(self):
        for rc, stage, status, diagnostic in ((0, 1, 0, b''), (2, 0, 1, b''), (2, 8, 1, b''),
                (2, 1, 0, b''), (2, 1, 0xfffffffe, b''), (2, 5, 2, b''), (3, 1, 1, b''), (4, 1, 1, b'x')):
            frame = struct.pack('<8s3Q', b'HIATERR1', stage, status, len(diagnostic)) + diagnostic
            self.invoke(self.observation(b'HIATEV01', self.receipt(b'{}'), frame, 2, rc), refused=True)

    def test_public_refusal_keeps_immutable_details_reference(self):
        reference = encode({'id': 'a-' + 'a' * 32, 'sha256': 'b' * 64, 'uri': 'hia://artifacts/' + 'a' * 32})[:-1]
        self.assertEqual(len(reference), 176)
        receipt = struct.pack('<8s2Q', b'HIADOC01', 176, 0) + reference
        for rc in (2, 3, 4):
            wire = struct.pack('<8s3Q', b'HIATRS01', rc, 5, 0) + receipt
            result = self.invoke(wire)
            self.assertEqual(result[:8], b'HIACDJ01')
            self.assertEqual(struct.unpack_from('<Q', result, 8)[0], len(result) - 16)
            report = json.loads(result[16:])
            self.assertEqual(report['code'], {2: 'E_HIA_TYPED_REJECTED', 3: 'E_HIA_TYPED_SPACE', 4: 'E_HIA_TYPED_IO'}[rc])
            self.assertEqual(report['retry_action'], 'observe_original' if rc == 4 else 'correct_input')
            self.assertEqual(report['details_artifact'], json.loads(reference))
        self.invoke(wire[:-1], refused=True)


if __name__ == '__main__': unittest.main()
