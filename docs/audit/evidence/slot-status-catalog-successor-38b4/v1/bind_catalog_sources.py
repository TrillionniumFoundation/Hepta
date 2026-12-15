"""Bind actual JSON-author output; retain complete old catalogues separately."""
from build_candidate import ROOT, AFTER, read, write, replace
import hashlib
import json

OLD_EXTENDED = 'ecbaecaa9cf622ce7a0c3513a8da9861998176f55c9c45a6bb82b7ff9c22cf29'
OLD_C703 = '5fa3f5dd168df0eb4c3017df5326d916da0983ccc70c9ad2f4d862bb9913ca68'
raw = {}
for profile in ('agent-extended-v1', 'native-c703-v1'):
    raw[profile] = (ROOT / 'catalog-authors-v1' / profile / 'HIA_AGENT_NATIVE_TOOL_CATALOG.json').read_bytes()
pins = {key: hashlib.sha256(value).hexdigest() for key, value in raw.items()}

for path in ('tools/generate_hia_agent_native_contract.py', 'hepta/hia_agent_contract_profile.py'):
    text = read('hepta', path)
    text = replace(text, OLD_EXTENDED, pins['agent-extended-v1'])
    text = replace(text, OLD_C703, pins['native-c703-v1'])
    if path.startswith('hepta/'):
        text = replace(text, ', 330970)', ', ' + str(len(raw['agent-extended-v1'])) + ')')
        text = replace(text, ', 237692)', ', ' + str(len(raw['native-c703-v1'])) + ')')
    write('hepta', path, text)

for profile, name in (('agent-extended-v1', 'hia_tool_catalog.json'),
                      ('native-c703-v1', 'hia_tool_catalog_c703_native_v1.json')):
    write('runtime', 'src/mcp/' + name, raw[profile].decode())

for path in ('src/mcp/hia_contract_tests.rs', 'tests/hia_mcp_catalog_tests.py'):
    text = read('runtime', path)
    text = replace(text, OLD_EXTENDED, pins['agent-extended-v1'])
    text = replace(text, OLD_C703, pins['native-c703-v1'])
    if path.endswith('.rs'):
        text = replace(text, 'assert_eq!(tools.len(), 11);', 'assert_eq!(tools.len(), 12);')
        text = replace(text, 'assert_eq!(catalog["tools"].as_array().unwrap().len(), 11);',
                       'assert_eq!(catalog["tools"].as_array().unwrap().len(), 12);')
        text = replace(text, 'assert_eq!(TOOLS.len(), 11);', 'assert_eq!(TOOLS.len(), 12);')
        text = replace(text, 'versioned_arm_owner_catalog_retains_eleven_closed_caller_schemas',
                       'versioned_arm_owner_catalog_retains_twelve_closed_caller_schemas')
    else:
        text = replace(text, 'self.assertEqual(len(tools), 11)', 'self.assertEqual(len(tools), 12)')
        text = replace(text, 'explicit eleven-tool contract', 'explicit twelve-tool contract')
        text = replace(text, '# The explicit C703 build contract remains a distinct, unchanged file.',
                       '# The explicit C703 build contract remains a distinct fixed catalogue.')
    write('runtime', path, text)

path = 'src/mcp/hia_provider_tests.rs'
text = read('runtime', path)
text = replace(text, '"' + OLD_C703 + '".to_owned()', '"' + pins['native-c703-v1'] + '".to_owned()')
text = replace(text, 'assert_eq!(hia_contract::TOOLS.len(), 11);', 'assert_eq!(hia_contract::TOOLS.len(), 12);')
write('runtime', path, text)

path = 'src/mcp/hia_contract_retained_tests.rs'
text = read('runtime', path)
text = replace(text, 'assert_eq!(old["tools"].as_array().unwrap().len(), TOOLS.len());',
               'assert_eq!(old["tools"].as_array().unwrap().len(), LEGACY_TOOLS.len());')
write('runtime', path, text)

CONTROLS = '''# Slot-observation wire controls do not invoke a Worker or native ledger.
slot_input = {'catalog_sha256': 'd' * 64, 'observation_id': 'fixture:observation',
              'target_slot': 'fixture:slot'}
validate_case('hia_slot_status', 'inputSchema', slot_input, True, 'slot_status.closed_input')
for name, value in [('request_key', 'legacy-key'), ('expected_current', {'generation': '0', 'epoch': '0'}),
                    ('host', 'caller-selected'), ('native_helpers_manifest', '/caller/path')]:
    validate_case('hia_slot_status', 'inputSchema', {**slot_input, name: value}, False,
                  'slot_status.reject_caller_' + name)
for value in ['', None, False, 'x' * 193, 'contains space']:
    validate_case('hia_slot_status', 'inputSchema', {**slot_input, 'observation_id': value}, False,
                  'slot_status.reject_observation_id.' + repr(value)[:20])
slot_response = {'contract_version': 'hepta.hia.agent-native.v1', 'request_id': 'fixture:report',
    'status': 'completed', 'result': {'observation_id': 'fixture:observation',
        'target_slot': 'fixture:slot', 'current': {'generation': '0', 'epoch': '0'},
        'active_artifact': None, 'context': None, 'in_flight_leases': 0,
        'snapshot_is_adoption_authority': False, 'snapshot_replayed': False,
        'observation_delivery': 'worker_observation', 'observation_operation': None}}
validate_case('hia_slot_status', 'outputSchema', slot_response, True, 'slot_status.native_absent_snapshot')
for field, value in [('snapshot_is_adoption_authority', True), ('in_flight_leases', False),
                     ('in_flight_leases', -1), ('snapshot_replayed', 0)]:
    changed_slot = copy.deepcopy(slot_response)
    changed_slot['result'][field] = value
    validate_case('hia_slot_status', 'outputSchema', changed_slot, False,
                  'slot_status.reject_result.' + field + '.' + repr(value))
slot_operation = {'host': 'worker', 'job_id': 'original-job', 'request_sha256': 'e' * 64,
                  'report_artifact': None}
for delivery, replayed in [('new_observation', False), ('original_observation', False),
                           ('original_observation', True)]:
    changed_slot = copy.deepcopy(slot_response)
    changed_slot['result'].update(observation_delivery=delivery,
        snapshot_replayed=replayed, observation_operation=slot_operation)
    validate_case('hia_slot_status', 'outputSchema', changed_slot, True,
                  'slot_status.delivery.' + delivery + '.' + str(replayed))
    changed_slot['result']['observation_operation'] = None
    validate_case('hia_slot_status', 'outputSchema', changed_slot, False,
                  'slot_status.delivery_requires_operation.' + delivery + '.' + str(replayed))
changed_slot = copy.deepcopy(slot_response)
changed_slot['result'].update(observation_delivery='new_observation', snapshot_replayed=True,
                              observation_operation=slot_operation)
validate_case('hia_slot_status', 'outputSchema', changed_slot, False, 'slot_status.no_new_from_worker_replay')

'''
for name in ('generate_hia_agent_native_contract_c703.py', 'generate_hia_agent_native_contract_extended.py'):
    path = 'tools/' + name
    text = (AFTER / 'hepta' / path).read_text()
    text = replace(text, "runtime_check = {'status': 'not_run'}\n", CONTROLS + "runtime_check = {'status': 'not_run'}\n")
    write('hepta', path, text)

doc = read('hepta', 'docs/HIA_AGENT_NATIVE_RUNTIME_CONTRACT.md')
doc += '''

## Slot observation catalogue successor

The catalogue successor adds `hia_slot_status` after the eleven existing tools.
The exact old ecba and native-C703 5fa catalogues remain separate observation-only
domains for already persisted Runtime owners. They do not admit this twelfth tool.
The new tool is an Agent artifact-slot observation, not an installed-Worker release
selection or a replacement for its administrative status protocol.

Supply the current `catalog_sha256`, a nonempty `observation_id`, and `target_slot`.
The Runtime durable owner is keyed by the tool and observation ID; the native Agent
journal likewise uses that ID instead of `request_key`. Identical retries read the
original owner and retained snapshot. A changed slot, catalogue, or profile with
the same ID conflicts with its original request. A genuinely new observation uses
a new ID. An UNKNOWN original request is preserved without a replacement launch;
allocating another ID is not recovery of that original request.

The native slot ledger's existing opcode 2 supplies generation, epoch, active
artifact, context, and active-lease count. The public route requires that selected
native ledger and refuses a reference fallback. Its coherent read uses the
existing store transaction and retains normal journal/owner bookkeeping. It
does not execute an artifact, adopt, roll back, release an Agent artifact lease,
or retire its code. The enclosing Worker job retains its existing installed-release
lease admission and terminal-consumer lifecycle.

The response echoes `observation_id` and always sets
`snapshot_is_adoption_authority` to false. A direct Worker report has
`observation_delivery: worker_observation`; its `snapshot_replayed` field reports
whether the Agent journal supplied an old snapshot. The Runtime authenticates the
original request and native job before adding `observation_operation` and marking
`new_observation` or `original_observation`. A new marker requires an actual native
`reused: false` admission receipt and no Worker snapshot replay. Absence before
admission, a timestamp, and eventual successful completion are insufficient.

This is a point-in-time observation. Adopt and rollback still compare the supplied
generation/epoch against current state through the unchanged conditional ledger
operation and require their original evidence. A snapshot never grants adoption
authority or extends a lease. New catalogue, schema, journal, and Worker images
require normal generation and their own qualification before installation; an
old catalogue's passed tests do not qualify this successor.
'''
write('hepta', 'docs/HIA_AGENT_NATIVE_RUNTIME_CONTRACT.md', doc)
print(json.dumps({'actual_catalog_pins': pins, 'normal_native_generation': False}, indent=2))
