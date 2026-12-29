"""Exercise every Worker source and manifest role before native command execution."""
from importlib import import_module
import json
import unittest

from hepta.hia_agent_assembly import assemble_program
from hepta.hia_program_runtime import _Machine, _Owner, _View
from tools.generate_hia_worker_build import OUTPUT, OWNERS, generate
from tools.hia_worker_native_build import IMAGES, TAGS, SOURCES


class WorkerBuildTests(unittest.TestCase):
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

    def test_exact_historical_schema_and_failure_canaries(self):
        self.assertEqual(generate(), OUTPUT.read_bytes())
        self.assertEqual(tuple(IMAGES), OWNERS)
        self.assertEqual(set(SOURCES), set(OWNERS))
        self.assertEqual(len(set(TAGS.values())), 12)
        self.assertEqual(SOURCES['slot_result'], 'examples/hia_bootstrap/slot_status_result.hepta')
        data = bytes(range(96))
        for name, tag in TAGS.items():
            if name == 'bundle':
                request = tag + data[:64]
                expected = {'schema': 'hepta.hia.worker-report-bundle.v1',
                            'policy_manifest': 'policy/manifest.json', 'policy_manifest_sha256': data[:32].hex(),
                            'wire_manifest': 'wire/manifest.json', 'wire_manifest_sha256': data[32:64].hex()}
            else:
                request = tag + data
                protocol = name.replace('_', '-')
                expected = {'schema': 'hepta.hia.' + protocol + '-native.v1',
                            'image_path': protocol + '.image.bin', 'compiler_sha256': data[:32].hex(),
                            'image_sha256': data[32:64].hex(), 'source_sha256': data[64:].hex()}
            raw = (json.dumps(expected, sort_keys=True, indent=2)+'\n').encode()
            self.invoke(request, raw, capacity=len(raw))
            self.invoke(request, capacity=len(raw)-1, code=0xfffffffe)
            for bad in (b'', request[:-1], request+b'x', b'\x00'+request[1:], b'\xff'+request[1:]):
                self.invoke(bad)

    def test_additive_owner_keeps_every_historical_wire_tag(self):
        self.assertEqual({name: tag[0] for name, tag in TAGS.items()}, {
            'worker_report': 129, 'json_wire': 130, 'execution_budget': 131,
            'slot_ledger': 132, 'slot_result': 133, 'retirement_state': 134,
            'agent_data_json': 135, 'agent_identity': 136, 'agent_binary64': 137,
            'agent_binary64_format': 138, 'bundle': 139, 'owned_lease_transition': 140,
        })

    def test_selection_is_explicit_and_development_is_separate(self):
        for name in OWNERS:
            builder = import_module('tools.build_hia_' + name)
            for options in (dict(source_builder_manifest='builder'), dict(source_builder_manifest_sha256='a'*64)):
                with self.assertRaises(ValueError):
                    builder.build(None, None, None, **options)
            if hasattr(builder, 'build_development'):
                with self.assertRaises(TypeError):
                    builder.build_development(None, None, source_builder_manifest='builder',
                                              source_builder_manifest_sha256='a'*64)
