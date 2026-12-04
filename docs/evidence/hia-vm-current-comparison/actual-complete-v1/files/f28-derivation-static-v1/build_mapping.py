from pathlib import Path
from hashlib import sha1, sha256
import json
import yaml

BASE = Path(__file__).resolve().parent
WORKSPACE = BASE.parents[1]
WORKFLOW = WORKSPACE / 'f27-paired-cold-request-v1/reference/native_source_derivation.yml'
HEAD = '0054e4851ddaffe4cb8caa10de25a886d4f8bcb7'
TREE = '1dfd5d3dd4fab01b1c6a47dff0f50b6d30c5b065'

def pin(raw):
    return {'bytes': len(raw), 'sha256': sha256(raw).hexdigest(),
            'git_blob': sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()}

def write(relative, raw):
    p = BASE / relative
    p.parent.mkdir(parents=True, exist_ok=True)
    with p.open('xb') as stream:
        assert stream.write(raw) == len(raw)
    assert p.read_bytes() == raw
    return pin(raw)

raw = WORKFLOW.read_bytes()
assert pin(raw)['git_blob'] == '386d08fe4c79f195a393dbdda08261e156f87c8d'
document = yaml.safe_load(raw)
job = document['jobs']['derive-components']
assert job['runs-on'] == 'ubuntu-24.04' and job['timeout-minutes'] == 20
assert job['env'] == {'HIA_EXPECTED_HEAD': '${{ github.sha }}'}
assert document.get('on', document.get(True))['workflow_dispatch'] is None
actions, scripts, order = [], [], []
for ordinal, row in enumerate(job['steps'], 1):
    source = dict(row)
    if 'run' in source:
        body = source.pop('run').encode()
        filename = f'original-scripts/{ordinal:02d}-{row.get("id", "select-output" if ordinal == 1 else "outcomes")}.sh'
        actual = write(filename, body)
        # This is an exact YAML block export. No command, predicate, budget,
        # shell option, source path or diagnostic is rewritten.
        assert (BASE / filename).read_bytes() == row['run'].encode()
        item = {'ordinal': ordinal, 'metadata': source, 'path': filename,
                'script': actual, 'command_bytes_changed': False}
        scripts.append(item)
        order.append({'ordinal': ordinal, 'kind': 'original-shell-block',
                      'script_path': filename, 'step_id': row.get('id'),
                      'if': row.get('if')})
    else:
        actions.append({'ordinal': ordinal, 'metadata': source})
        order.append({'ordinal': ordinal, 'kind': 'action', 'uses': row['uses'],
                      'if': row.get('if')})
assert len(scripts) == 14 and len(actions) == 4 and len(order) == 18
assert [x['metadata'].get('id') for x in scripts] == [
    None, 'inputs', 'source_capture', 'tracing', 'preseed', 'direct_edges',
    'digest_memo', 'preparation', 'authoring', 'construction', 'bootstrap',
    'frontend', 'delivery', None]

mapping = {
    'schema': 'hepta.hia.native-source-derivation.original-rog-static-map.v1',
    'status': 'STATIC_MAPPING_ONLY_NO_NATIVE_EXECUTION',
    'workflow': {'path': '.github/workflows/hia-native-source-derivation.yml', **pin(raw)},
    'source': {'head': HEAD, 'tree': TREE, 'files': 8603,
               'parent': '631af998eeee403f6cb0e26c9677eb6128e68f72',
               'parent_tree': '0e2479bbeaeec211c361165ed27c94724b4d3e71',
               'full_inventory': '../f28-original-ci/full-leaf-inventory.json',
               'full_inventory_readback': '../f28-original-ci/full-tree-readback.json',
               'all_workflows_unchanged_in_four_path_vm_candidate': True},
    'original_job': {'runs_on': job['runs-on'], 'timeout_minutes': job['timeout-minutes'],
                     'python_version': '3.12.14', 'env': job['env']},
    'ordered_steps': order, 'shell_blocks': scripts, 'actions': actions,
    'non_action_mapping_requirements': [
        {'action_ordinal': 2, 'action': 'actions/checkout@v4',
         'required_result': 'New independent owned clean F28 checkout, exact head/tree and all 8603 physical source files; no reuse of the active ABBA object store or worktrees.',
         'current_state': 'NOT_MATERIALIZED'},
        {'action_ordinal': 3, 'action': 'actions/setup-python@v5',
         'required_result': 'Actual exact CPython 3.12.14 with interpreter bytes and complete version recorded; tools and dependency imports must be observed before launch.',
         'current_state': 'NOT_OBSERVED_ON_ROG',
         'known_distinct_environment': 'Earlier ROG source controls used CPython 3.14.4; that does not satisfy this exact setup.'},
        {'action_ordinal': 17, 'action': 'actions/upload-artifact@v4',
         'required_result': 'When original delivery step succeeds, retain all original delivery.tar, delivery-manifest.json and ci-outcomes.json bytes with a full inventory and independent readback.'},
        {'action_ordinal': 18, 'action': 'actions/upload-artifact@v4',
         'required_result': 'On every outcome retain complete original evidence, including both current development-plan JSONs, all raw call inputs/outputs/owners and failure/skipped outcomes; exclude only original delivery directory/tar as in this action.'}],
    'environment_bindings_to_supply_before_an_executable_request': {
        'GITHUB_WORKSPACE': 'New owned clean exact F28 checkout; concrete path pending isolated materialization request.',
        'RUNNER_TEMP': 'New owned development output parent; concrete path pending.',
        'GITHUB_ENV': 'New owned append-only environment handoff file; the original first step remains unchanged.',
        'HIA_DERIVATION': 'Value written by the unchanged original first step and loaded by the orchestration wrapper.',
        'HIA_EXPECTED_HEAD': HEAD,
        'HIA_STEP_RESULTS': 'Actual ordered original step outcomes/conclusions produced by the wrapper, never predeclared success.',
        'GITHUB_RUN_ID': 'Explicit non-GitHub ROG execution identity required; must not reuse any real Actions run ID or claim this execution occurred on Actions.',
        'GITHUB_RUN_ATTEMPT': 'Explicit ROG attempt identity required and distinguished from an Actions attempt.',
        'PATH': 'Must select observed CPython 3.12.14 and existing required tools without changing native child budgets or original argv.',
        'TMPDIR': 'No silent override; preserve and record the actual original/default setting.'},
    'original_construction_limits': {'work_seconds': 180, 'cleanup_seconds': 3,
                                     'outer_seconds': 360, 'aggregate_job_seconds': 1200,
                                     'native_source_files': 1897, 'phase_count': 60,
                                     'qualification_nodes': 479882},
    'remaining_prerequisites': [
        'ABBA job 1a2421dca64-e37d-abe7 reaches terminal and original owner cleanup is observed before any native launch.',
        'New independent materialization request supplies complete F28 and original root carrier commit/parent objects; no writes or new worktrees in the active ABBA store.',
        'Exact original Python setup is actually observed; an environment change cannot silently be reported as the original Actions environment.',
        'Review a complete launcher/request that preserves every exported shell byte, failure/always semantics, original limits and raw artifact retention.'
    ],
    'source_derivation_only': True, 'whole_cold_qualified': False,
    'whole_native_delivery_qualified': False, 'native_execution_performed': False,
    'production_authority_changed': False,
}
write('workflow.yml', raw)
encoded = (json.dumps(mapping, sort_keys=True, indent=2) + '\n').encode()
write('mapping.json', encoded)
print(json.dumps({'mapping': pin(encoded), 'workflow': pin(raw),
                  'shell_blocks': len(scripts), 'actions': len(actions),
                  'native_execution_performed': False}, sort_keys=True))
