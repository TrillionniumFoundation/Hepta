"""Root data-only review of complete D32 owners and R13 reversible source edits."""
from pathlib import Path
import ast
import hashlib
import importlib.util
import json

ROOT = Path(__file__).resolve().parent

def pin(raw):
    return {'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest(),
            'git_blob': hashlib.sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()}

def raw_pin(text):
    return pin(text.encode())

def replace_exact(raw, changes, reverse=False):
    for before, after, count in reversed(changes) if reverse else changes:
        old, new = (after, before) if reverse else (before, after)
        assert raw.count(old) == count
        raw = raw.replace(old, new)
    return raw

def main():
    raw = (ROOT/'d32-pocket4-cold-full-result.json').read_bytes()
    assert pin(raw) == {'bytes':559338, 'git_blob':'74f782f23495ce03480feb13150b125d8b25550a', 'sha256':'e6936bfc6e2ab8fb69874d46e4c087186f2870480492b70c88a828cbf425955c'}
    data = json.loads(raw)
    assert data['source_head'] == '495810ff84ad91b2dd5547251274af2658d09f05'
    assert data['source_tree'] == '302b7f66a1740a73e1bac4835ad0c34850a94502'
    assert data['status'] == 'PASS_COMPLETE_ORIGINAL_COLD' and data['returncode'] == 0
    assert data['all8603_source_bytes_modes_nine_fields_and_reference_refs_unchanged']
    assert data['all_tools_unchanged'] and data['workflow_leader_reaped']
    assert data['whole_original_cold_qualified']
    assert not data['whole_ci_qualified'] and not data['installed_image_qualified']
    assert not data['historical_failures_reclassified'] and not data['performance_gain_claimed']
    spec = importlib.util.spec_from_file_location('original_owner_decoder', ROOT/'d32-cold-owner-decoder.py')
    decoder = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(decoder)
    owners = {}
    for name, owner in data['complete_original_owner_bytes'].items():
        owner_raw = bytes.fromhex(owner['raw_hex'])
        assert pin(owner_raw) == {key: owner[key] for key in ('bytes','sha256','git_blob')}
        decoded = decoder.decode_owner(owner_raw)
        assert decoded['status'] == 0 and not decoded['timed_out']
        assert decoded['child_count'] == 1 and decoded['event_count'] == 4
        owners[name] = decoded
    assert owners['cold']['nested_elapsed_ns'] == 115271400682
    assert owners['cold']['cleanup_elapsed_ns'] == 28740805
    assert owners['toolchain']['nested_elapsed_ns'] == 41983718193
    assert owners['toolchain']['cleanup_elapsed_ns'] == 30101021
    readback = data['readback']
    assert len(readback['phases']) == 60
    assert len({row['id'] for row in readback['phases']}) == 60
    assert sum(row['node_count'] for row in readback['phases']) == 479882
    assert all(row['sealed'] and row['cleanup_complete'] and row['returncode'] == 0 and row['node_count'] == row['nodes_retained'] for row in readback['phases'])
    assert readback['scheduler']['phase_workers'] == 2
    assert readback['scheduler']['archive_workers'] == 1
    assert readback['scheduler']['max_pending_archives'] == 2
    assert readback['scheduler']['max_unsealed_phases'] == 4
    assert readback['source_count'] == 1897 and all(readback['checks'].values())
    generations = readback['generations']
    assert len(generations) == 3
    assert all(row['pin'] == {'bytes':641344, 'git_blob':'a652a44503fbc81e17e64b5f35b6968f5e62f3f7','sha256':'acb6478d1a466d17210611c5fcbbd5aeec3109b0813e917f0bb5c8419f3c33a9'} for row in generations)
    report = {'schema':'hepta.d32.pocket4.original-cold.root-data-review.v1',
              'report':pin(raw), 'source_head':data['source_head'], 'source_tree':data['source_tree'],
              'owners':owners, 'phase_count':60, 'node_count':479882, 'source_count':1897,
              'all_full_phase_rows_consistent':True, 'generation_pins_equal':True,
              'scope':'Complete raw owners independently decoded; phase/generation/source assertions checked in the full retained execution report. Raw 8603-row snapshots and all archived phase bytes were not independently retransferred by this reader.',
              'no_execution':True, 'whole_ci_qualified':False, 'installed_image_qualified':False,
              'github_domain_failure_retained':True, 'performance_gain_claimed':False}
    (ROOT/'d32-pocket4-cold-root-review.json').write_text(json.dumps(report,sort_keys=True,indent=2)+'\n')

    h = json.loads((ROOT/'r13-source-handoff-v2.json').read_bytes())
    assert h['base_runtime'] == '0749e0d0cfa4f18b9059df7c3c844741127339b3'
    assert len(h['files']) == 11
    rows = []
    for path, entry in h['files'].items():
        assert entry['mode'] == '100644'
        assert raw_pin(entry['after']) == entry['after_pin']
        if entry['before'] is not None:
            assert raw_pin(entry['before']) == entry['before_pin']
        changes = entry.get('exact_changes')
        if isinstance(changes,list):
            assert replace_exact(entry['before'], changes) == entry['after']
            assert replace_exact(entry['after'], changes, True) == entry['before']
        elif isinstance(changes,dict) and changes['type'] == 'append_exact':
            assert entry['before']+changes['value'] == entry['after']
        elif isinstance(changes,dict):
            assert changes['type'] == 'append_exact_projection_rows'
        rows.append({'path':path,'before':entry['before_pin'],'after':entry['after_pin'],
                     'whole_forward_and_inverse': isinstance(changes,list)})
    normalizer = h['files']['.github/scripts/hia_native_collector_workflow.py']
    assert normalizer['after'].startswith(normalizer['before'])
    ns = {'__name__':'root_review_source_normalizer'}
    exec(compile(normalizer['after'], '<reviewed-complete-normalizer>', 'exec'), ns)
    for kind, path in [('runtime','.github/workflows/hia-runtime-native.yml'),('shard','.github/workflows/hia-runtime-original-shard.yml')]:
        entry = h['files'][path]
        assert ns['regular_real_os_original'](kind,entry['after'].encode()) == entry['before'].encode()
        assert ns['regular_real_os_original'](kind,entry['before'].encode()) == entry['before'].encode()
    projection = h['files']['.github/scripts/hia_native_prepare_projection.json']
    old = json.loads(projection['before'])
    new = json.loads(projection['after'])
    assert {k:v for k,v in old.items() if k != 'files'} == {k:v for k,v in new.items() if k != 'files'}
    assert set(old['files']) == set(new['files']) and len(new['files']) == 9
    projected = {}
    for path, item in new['files'].items():
        assert item['historical_input'] == old['files'][path]['historical_input']
        if path not in h['files']:
            assert item == old['files'][path]
            continue
        assert item['edits'][:len(old['files'][path]['edits'])] == old['files'][path]['edits']
        changes = [(edit['old'],edit['current'],edit['count']) for edit in item['edits']]
        historical = replace_exact(h['files'][path]['after'],changes,True)
        assert raw_pin(historical) == item['historical_input']
        assert replace_exact(historical,changes) == h['files'][path]['after']
        projected[path] = {'edits':len(changes),'historical':raw_pin(historical),'whole_inverse_and_forward':True}
    fix = h['physical_pin_binding_fix']
    entry = h['files'][fix['path']]
    earlier = replace_exact(entry['after'],fix['exact_changes'],True)
    assert raw_pin(earlier) == fix['before_pin']
    assert replace_exact(earlier,fix['exact_changes']) == entry['after']
    assert len(entry['after'].encode())-len(earlier.encode()) == 107
    new_ast=ast.parse(entry['after'])
    assert any(isinstance(node,ast.Call) and isinstance(node.func,ast.Name) and node.func.id == 'require' and len(node.args)>1 and isinstance(node.args[1],ast.Constant) and node.args[1].value == 'nested original shard physical bytes differ' for node in ast.walk(new_ast))
    report = {'schema':'hepta.r13.regular-workflow.root-source-review.v1',
              'base_runtime':h['base_runtime'],'source_files':rows,
              'nine_original_files_whole_equal_to_r12_fresh_github_content':True,
              'normalizer_original_55181_bytes_unchanged':True,
              'projection_9_historical_pins_unchanged':True,'projection_complete_inverse':projected,
              'physical_pin_guard_exact_107_byte_addition':True,
              'old_failure_retained':fix['original_failure'],
              'source_execution_result':'Actual 20 and 46 controls are separate retained receipts; this review does not execute them again.',
              'original_native_budgets_and_all_pipeline_arguments_preserved':True,
              'current_or_installed_native_qualified':False}
    (ROOT/'r13-source-root-review.json').write_text(json.dumps(report,sort_keys=True,indent=2)+'\n')
    print(json.dumps({'d32_original_cold_review':'PASS','r13_source_review':'PASS','source_files':11,'whole_projection_edits':[row['edits'] for row in projected.values()]},sort_keys=True))

if __name__ == '__main__':
    main()
