"""Finite source/Core-VM controls for normally generated slot-observation programs.

No Worker, installed native image, ledger installation or deployment is created.
The original JournalSourceTests are selected separately by the original gate.
"""
from pathlib import Path
import copy
import hashlib
import json
import os
import struct
import sys
import types
import unittest

ROOT = Path.cwd()
OUT = Path(os.environ['SLOT_GENERATION_OUT']).resolve(strict=True)
RETAINED = Path(__file__).resolve().parent / 'inputs'
PROGRAMS = {
    'input': 'agent_schema.hepta',
    'response': 'agent_response_schema.hepta',
    'verify': 'agent_verify_response_schema.hepta',
    'payload': 'agent_payload_schema.hepta',
    'plan': 'agent_plan_schema.hepta',
}
OLD_TOOLS = ('hia_describe', 'hia_artifact', 'hia_read', 'hia_context',
             'hia_inspect', 'hia_candidate', 'hia_verify', 'hia_emit',
             'hia_evaluate', 'hia_adopt', 'hia_rollback')
OLD_PINS = {
    'retained_extended.json': 'ecbaecaa9cf622ce7a0c3513a8da9861998176f55c9c45a6bb82b7ff9c22cf29',
    'retained_native.json': '5fa3f5dd168df0eb4c3017df5326d916da0983ccc70c9ad2f4d862bb9913ca68',
    'generate_hia_agent_schema_before.py': '719d9a97a575a2a4b8b30ef974a35a61e8c5dd4ae20eaa4ad8530ad932bb4b42',
}


def pin(raw):
    return {'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest(),
            'git_blob': hashlib.sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()}


def retain(label, value):
    path = OUT / 'control-details' / (label + '.json')
    path.parent.mkdir(exist_ok=True)
    path.write_text(json.dumps(value, indent=2, sort_keys=True) + '\n')


def wire(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(',', ':')).encode()


class SlotGenerationControls(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from hepta.hia_agent_assembly import assemble_program
        from hepta.hia_default_native import capture_default_bundle
        from hepta import hia_default_native_pin
        if hia_default_native_pin.RELEASE_PIN is not None or capture_default_bundle() is not None:
            raise AssertionError('source controls require the original portable source profile')
        cls.catalog_raw = (ROOT / 'docs/HIA_AGENT_NATIVE_TOOL_CATALOG.json').read_bytes()
        cls.catalog = json.loads(cls.catalog_raw)
        cls.digest = hashlib.sha256(cls.catalog_raw).hexdigest()
        cls.programs = {name: assemble_program((ROOT / 'examples/hia_bootstrap' / path).read_bytes())
                        for name, path in PROGRAMS.items()}
        cls.journal = assemble_program((ROOT / 'examples/hia_bootstrap/agent_journal.hepta').read_bytes())
        old_raw = (OUT / 'inputs/agent_journal.hepta').read_bytes()
        if pin(old_raw)['git_blob'] != 'eb7d841eee2094250aa77382848abaf960079421':
            raise AssertionError('retained original journal changed')
        cls.old_journal = assemble_program(old_raw)
        for name, digest in OLD_PINS.items():
            if hashlib.sha256((RETAINED / name).read_bytes()).hexdigest() != digest:
                raise AssertionError('retained source input changed: ' + name)

    def test_current_outputs_are_normal_and_within_original_native_bounds(self):
        from hepta.hia_agent_assembly import render_assembly
        from tools import generate_hia_agent_schema as schema
        from tools import generate_hia_agent_journal as journal
        rows = []
        cases = [(name, program, schema.document(self.catalog_raw, profile=name), filename)
                 for name, filename in PROGRAMS.items() for program in (self.programs[name],)]
        cases.append(('journal', self.journal, journal.document(), 'agent_journal.hepta'))
        failures = []
        for label, checked, authored, filename in cases:
            actual = (ROOT / 'examples/hia_bootstrap' / filename).read_bytes()
            normal = render_assembly(authored).encode()
            self.assertEqual(actual, normal, label + ' complete normal output')
            doc = checked.as_dict()
            functions = doc['functions']
            row = {'program': label, 'functions': len(functions),
                   'blocks': sum(len(f['blocks']) for f in functions),
                   'operations': sum(len(b['ops']) for f in functions for b in f['blocks']),
                   'max_local_blocks': max(len(f['blocks']) for f in functions),
                   **pin(actual), 'normal_bytes_equal': actual == normal}
            row['within_original_bounds'] = (row['functions'] <= 128 and row['blocks'] <= 1536
                    and row['operations'] <= 8192 and row['max_local_blocks'] <= 256
                    and row['bytes'] <= 1048576)
            if not row['within_original_bounds']:
                failures.append(label)
            rows.append(row)
        retain('current-capacity', {'catalog_sha256': self.digest, 'programs': rows,
               'native_compile_or_execution_qualification': False})
        self.assertEqual(failures, [], 'unchanged native extent refused programs')

    def test_retained_eleven_tool_catalogs_keep_complete_schema_bytes(self):
        from tools import generate_hia_agent_schema as current
        from hepta.hia_agent_assembly import render_assembly
        path = RETAINED / 'generate_hia_agent_schema_before.py'
        original = types.ModuleType('_slot_retained_schema_author')
        original.__file__ = str(path)
        exec(compile(path.read_bytes(), str(path), 'exec'), original.__dict__)
        rows = []
        for name in ('retained_native.json', 'retained_extended.json'):
            raw = (RETAINED / name).read_bytes()
            self.assertEqual(tuple(tool['name'] for tool in json.loads(raw)['tools']), OLD_TOOLS)
            for profile in PROGRAMS:
                before = render_assembly(original.document(raw, profile=profile)).encode()
                after = render_assembly(current.document(raw, profile=profile)).encode()
                self.assertEqual(before, after, name + ':' + profile)
                rows.append({'catalog': name, 'profile': profile, **pin(after),
                             'full_old_new_bytes_equal': True})
        retain('retained-eleven-schema-bytes', {'cases': rows,
                'historical_native_qualification_transferred': False})
        self.assertEqual(current.HELPERS, original.HELPERS)
        bounded = {'type': 'integer', 'minimum': 0, 'maximum': 1 << 30}
        self.assertEqual(current.Catalog().function('bounded', bounded),
                         original.Catalog().function('bounded', bounded))
        wide = {'type': 'integer', 'minimum': 0, 'maximum': (1 << 64) - 1}
        self.assertIn('unsigned_u64_integer', current.Catalog().function('bounded', wide))
        rejected = []
        for low, high in ((False, (1 << 64) - 1), (0, True),
                          (1, (1 << 64) - 1), (-1, (1 << 64) - 1),
                          (0, 1 << 64), (0, 1 << 31), (0, None)):
            with self.assertRaisesRegex(ValueError, 'unsupported numeric bounds'):
                current.Catalog().function('bounded',
                    {'type': 'integer', 'minimum': low, 'maximum': high})
            rejected.append({'minimum': low, 'maximum': high})
        retain('u64-author-numeric-domain', {'legacy_helpers_complete_bytes_equal': True,
                'legacy_small_interval_rule_complete_bytes_equal': True,
                'new_exact_interval': [0, (1 << 64) - 1],
                'unsupported_intervals_rejected': rejected})

    def schema_result(self, profile, body):
        from hepta.hia_json_decode_native import arena_sizes
        from hepta.hia_program_runtime import _Machine, _Owner, _View
        raw = wire(body)
        arena, output = arena_sizes(len(raw), 262144, 128)
        workspace = bytearray(max(128, arena) + 8192)
        struct.pack_into('<Q64s', workspace, 0, 12, self.digest.encode())
        owners = (_Owner(-1, bytearray(raw)), _Owner(-2, bytearray(output)), _Owner(-3, workspace))
        checked = self.programs[profile]
        machine = _Machine(checked, 10000000, 16 << 20, None, 128)
        result = machine.invoke(checked.as_dict()['functions'][0],
                  [_View(owners[0], False), _View(owners[1], True), _View(owners[2], True)])[0]
        self.assertEqual(bytes(owners[0].data), raw)
        return result

    def test_slot_input_and_response_core_vm_agree_with_independent_schema(self):
        from jsonschema import Draft202012Validator
        tools = self.catalog['tools']
        self.assertEqual(tuple(tool['name'] for tool in tools), (*OLD_TOOLS, 'hia_slot_status'))
        tool = tools[-1]
        request = {'catalog_sha256': self.digest, 'observation_id': 'case:one',
                   'target_slot': 'case:slot'}
        requests = [request, {**request, 'observation_id': 'case:two'},
                    {**request, 'observation_id': ''}, {**request, 'observation_id': None},
                    {**request, 'observation_id': 'contains space'},
                    {**request, 'request_key': 'legacy'}, {**request, 'host': 'caller'},
                    {**request, 'expected_current': {'generation': '0', 'epoch': '0'}}]
        response = {'contract_version': 'hepta.hia.agent-native.v1', 'request_id': 'case:report',
            'status': 'completed', 'result': {'observation_id': 'case:one', 'target_slot': 'case:slot',
            'current': {'generation': '0', 'epoch': '0'}, 'active_artifact': None, 'context': None,
            'in_flight_leases': 0, 'snapshot_is_adoption_authority': False,
            'snapshot_replayed': False, 'observation_delivery': 'worker_observation',
            'observation_operation': None}}
        responses = [response]
        for key, value in (('in_flight_leases', 18446744073709551615),
                           ('in_flight_leases', 18446744073709551616),
                           ('in_flight_leases', False), ('snapshot_is_adoption_authority', True),
                           ('snapshot_replayed', 0)):
            changed = copy.deepcopy(response);changed['result'][key] = value;responses.append(changed)
        for value in (1, 1 << 30, (1 << 30) + 1, (1 << 63) - 1, 1 << 63,
                      (1 << 64) - 2, (1 << 64) * 10, -1, -((1 << 64) - 1),
                      True, -0.0, 0.0, 1.0, 1.5, -1.0,
                      18446744073709549568.0, 18446744073709551616.0):
            changed = copy.deepcopy(response)
            changed['result']['in_flight_leases'] = value
            responses.append(changed)
        for delivery, replayed, operation in (
                ('new_observation', False, {'host': 'worker', 'job_id': 'job',
                 'request_sha256': 'e' * 64, 'report_artifact': None}),
                ('original_observation', True, {'host': 'worker', 'job_id': 'job',
                 'request_sha256': 'e' * 64, 'report_artifact': None}),
                ('new_observation', True, {'host': 'worker', 'job_id': 'job',
                 'request_sha256': 'e' * 64, 'report_artifact': None}),
                ('original_observation', True, None)):
            changed = copy.deepcopy(response)
            changed['result'].update(observation_delivery=delivery,
                  snapshot_replayed=replayed, observation_operation=operation)
            responses.append(changed)
        rows = []
        for profile, field, bodies in (('input', 'inputSchema', requests),
                                        ('response', 'outputSchema', responses)):
            validator = Draft202012Validator(tool[field])
            for index, body in enumerate(bodies):
                expected = 0 if validator.is_valid(body) else 1
                result = self.schema_result(profile, body)
                rows.append({'profile': profile, 'index': index, 'input': body,
                             'expected': expected, 'actual': result})
                self.assertEqual(result, expected, (profile, index, body))
        retain('slot-schema-core-vm', {'cases': rows, 'native_image_loaded': False})

    def journal_step(self, checked, stage, raw, state=None):
        from hepta.hia_program_runtime import _Machine, _Owner, _View
        from hepta.hia_agent_journal_native import buffer_sizes, HEADER_OFFSET
        output, workspace = buffer_sizes(len(raw))
        owners = (_Owner(-1, bytearray(raw)), _Owner(-2, bytearray(output)),
                  _Owner(-3, bytearray(workspace)))
        struct.pack_into('<2Q', owners[2].data, 0, stage, sys.get_int_max_str_digits())
        if state is not None:
            self.assertEqual(len(state), 512)
            owners[2].data[workspace - 32768:workspace - 32768 + 512] = state
        machine = _Machine(checked, 20000000, 64 << 20, None, 128)
        code = machine.invoke(checked.as_dict()['functions'][0],
                  [_View(owners[0], False), _View(owners[1], True), _View(owners[2], True)])[0]
        self.assertEqual(bytes(owners[0].data), raw)
        state = bytes(owners[1].data[HEADER_OFFSET:HEADER_OFFSET + 512])
        return {'code': code, 'state_hex': state.hex(), 'output': pin(bytes(owners[1].data)),
                'workspace': pin(bytes(owners[2].data))}, state

    def test_actual_journal_old_roles_alias_and_durable_observation_identity(self):
        from hepta.hia_agent_journal_native import TOOLS
        self.assertEqual(TOOLS, (*OLD_TOOLS, 'hia_slot_status', 'hia_resource_read'))
        rows = []
        for role, tool in enumerate(OLD_TOOLS, 1):
            states = [None, None]
            stages = ((0, wire({'tool': tool, 'arguments': {'request_key': 'case:' + tool}})),
                      (1, b'null'), (2, b''), (5, b''))
            for stage, raw in stages:
                pair = []
                for index, checked in enumerate((self.old_journal, self.journal)):
                    row, states[index] = self.journal_step(checked, stage, raw, states[index])
                    pair.append(row)
                self.assertEqual(pair[0], pair[1], (tool, stage, 'complete VM result/output/workspace'))
                rows.append({'tool': tool, 'stage': stage, 'old_new_equal': True, **pair[1]})
            self.assertEqual(struct.unpack_from('<Q', states[1], 328)[0], role)
            self.assertEqual(pair[1]['code'], 8 if role in (10, 11) else 1)
        observed = []
        for identifier, slot in (('case:one', 'slot:a'), ('case:one', 'slot:b'),
                                 ('case:two', 'slot:a')):
            body = {'tool': 'hia_slot_status', 'arguments': {'catalog_sha256': self.digest,
                    'observation_id': identifier, 'target_slot': slot}}
            row, state = self.journal_step(self.journal, 0, wire(body))
            expected_key = hashlib.sha256(wire({'key': identifier, 'tool': 'hia_slot_status'})).hexdigest()
            self.assertEqual(row['code'], 2)
            self.assertEqual(state[64:128].decode(), hashlib.sha256(wire(body)).hexdigest())
            self.assertEqual(state[128:192].decode(), expected_key)
            self.assertEqual(struct.unpack_from('<Q', state, 16)[0], 12)
            self.assertEqual(struct.unpack_from('<Q', state, 32)[0], 0)
            observed.append((row, state))
            rows.append({'tool': 'hia_slot_status', 'input': body, 'stage': 0, **row})
        self.assertEqual(observed[0][1][128:192], observed[1][1][128:192])
        self.assertNotEqual(observed[0][1][64:128], observed[1][1][64:128])
        self.assertNotEqual(observed[0][1][128:192], observed[2][1][128:192])
        state = observed[0][1]
        for stage, raw, code in ((1, b'null', 3), (2, b'', 1), (5, b'', 1)):
            row, state = self.journal_step(self.journal, stage, raw, state)
            self.assertEqual(row['code'], code)
            rows.append({'tool': 'hia_slot_status', 'stage': stage, **row})
        self.assertEqual(struct.unpack_from('<Q', state, 328)[0], 12)
        alias = wire({'tool': 'hia_resource_read', 'arguments': {}})
        old_row, old_state = self.journal_step(self.old_journal, 0, alias)
        new_row, new_state = self.journal_step(self.journal, 0, alias)
        self.assertEqual((old_row['code'], new_row['code']), (7, 7))
        self.assertEqual((struct.unpack_from('<Q', old_state, 16)[0],
                          struct.unpack_from('<Q', new_state, 16)[0]), (12, 13))
        for stage in (4, 5):
            old_row, old_state = self.journal_step(self.old_journal, stage, b'', old_state)
            new_row, new_state = self.journal_step(self.journal, stage, b'', new_state)
            self.assertEqual(old_row, new_row)
            rows.append({'tool': 'hia_resource_read', 'stage': stage,
                         'old_new_equal_after_alias': True, **new_row})
        self.assertEqual(struct.unpack_from('<Q', new_state, 328)[0], 3)
        retain('journal-core-vm', {'calls': rows, 'native_image_loaded': False,
                'scope': 'Journal transition protocol only; tool business preconditions are not exercised.',
                'slot_ledger_adoption_authority': False})
