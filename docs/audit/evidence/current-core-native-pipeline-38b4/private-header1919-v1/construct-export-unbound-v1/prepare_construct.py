"""Prepare the ordinary 1919 construct/export observer without inventing input results."""
from pathlib import Path
import ast
import difflib
import hashlib
import json

ROOT = Path(__file__).resolve().parent
OUT = ROOT / 'construct-unbound'
base = (ROOT / 'RETAINED_CONSTRUCT_OBSERVER.py').read_text()

def pin(raw):
    if isinstance(raw, str): raw = raw.encode()
    return dict(bytes=len(raw), sha256=hashlib.sha256(raw).hexdigest(),
                git_blob=hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest())

assert pin(base)['git_blob'] == '3b47f1d86e4d491bf186dd8686a2ebfe110cc8a2'

def source_nodes(text):
    lines=text.splitlines(keepends=True)
    return {node.name:''.join(lines[node.lineno-1:node.end_lineno])
            for node in ast.parse(text).body if isinstance(node, ast.FunctionDef)}

result = base
edits=[]
def edit(old,new,label):
    global result
    assert old != new and result.count(old)==1,label
    result=result.replace(old,new,1)
    edits.append(dict(label=label,before=old,after=new))

def assign(name, replacement):
    lines=result.splitlines(keepends=True)
    nodes=[n for n in ast.parse(result).body if isinstance(n,ast.Assign)
           and len(n.targets)==1 and isinstance(n.targets[0],ast.Name) and n.targets[0].id==name]
    assert len(nodes)==1,name
    n=nodes[0];old=''.join(lines[n.lineno-1:n.end_lineno])
    edit('\n'+old,'\n'+name+' = '+replacement+'\n','binding '+name)

edit(base[:base.index('from pathlib import Path')],
     '"""Observe ordinary construction/export on the exact fresh-prepared 1919 source.\n\n'
     'The prior same-HEAD fresh61 and normal11 originals must be completely read.\n'
     'Native commands, process ownership and stage budgets remain unchanged.\n'
     'This draft rejects unbound observations and grants no cold/installed status.\n"""\n',
     'explicit actual 1919 scope')
for name in ('PREPARED_FROM_TREE','PREPARED_FROM_BYTES','ORIGINAL_NORMAL_RUN','ORIGINAL_NORMAL_JOB',
             'ORIGINAL_NORMAL_RUNNER','ORIGINAL_NORMAL_RUNNER_TREE','ORIGINAL_NORMAL_OBSERVER_PIN',
             'NORMAL_ARCHIVE_MEMBER_COUNT','NORMAL_ARCHIVE_PART_COUNT','NORMAL_ARCHIVE_EXPANDED_BYTES',
             'NORMAL_OUTER_PIN','HEAD','TREE','PREPARED_FROM','COUNT','SOURCE_BYTES','PREPARATION_PIN',
             'PRESEED_PIN','PUBLIC_INPUTS','ROOTS'):
    assign(name,'None')
assign('RUNNER_BRANCH',repr('audit/hia-private-header-core-pipeline-construct-export-38b4-v1'))
assign('RUNNER_FILES',repr(('.github/workflows/hia-private-header-core-pipeline-construct-export.yml','observe_native_construct_export.py')))
assign('AUTHORITY_SHA256',repr('8f6c00e4c2db454dce8c5a1ecc8a1d536cdfa6689e589b97c09e53f511dd9c35'))
edit("assert original['schema'] == 'hepta.audit.fresh-preseed-normal-preparation-actions.v1'",
     "assert original['schema'] == 'hepta.audit.private-header-core-pipeline-fresh-preseed-normal.v1'", 'real fresh1919 report schema')
edit("assert original['native_source_count'] == 1914 and original['normal_preparation_calls'] == 11",
     "assert original['native_source_count'] == 1919 and original['normal_preparation_calls'] == 11\n"
     "    assert original['core_component_profile'] == 'current-budgeted-core-components-v1'\n"
     "    assert original['core_pipeline_profile'] == 'current-core-native-pipeline-v1'\n"
     "    assert original['private_header_profile'] == 'private-header-core-native-pipeline-v1'\n"
     "    assert original['same_head_preseed_and_preparation'] is True\n"
     "    assert original['source_modified'] is False and original['changed_sources'] == []",
     'complete explicit native profiles and same-HEAD completion')
edit("'source_control_actual_map_matches', 'head_index_unchanged', 'authority_unchanged',",
     "'same_head_preseed_and_preparation', 'head_index_unchanged', 'authority_unchanged',",
     'actual same-HEAD observation without historical source72 qualification')
edit("assert original['calls'][1]['argv'][2:] == ['-m', 'tools.hia_native_cold_prepare',",
     "assert original['calls'][1]['argv'][2:] == ['-m', 'tools.hia_private_header_core_pipeline_native_prepare',",
     'actual current normal entry')
edit("        '--reference-vm-profile', 'current-guarded-word-v1']\n",
     "        '--reference-vm-profile', 'current-guarded-word-v1',\n"
     "        '--core-components-profile', 'current-budgeted-core-components-v1',\n"
     "        '--core-pipeline-profile', 'current-core-native-pipeline-v1',\n"
     "        '--private-header-profile', 'private-header-core-native-pipeline-v1']\n",
     'three additional explicit profile argv')
edit("assert len(authority_raw) == 115076 and hashlib.sha256(authority_raw).hexdigest() == AUTHORITY_SHA256",
     "assert len(authority_raw) == 115403 and hashlib.sha256(authority_raw).hexdigest() == AUTHORITY_SHA256", 'actual1919 full authority')
edit("assert len(authority['paths']) == 1914 and authority['paths'] == sorted(set(authority['paths']))",
     "assert len(authority['paths']) == 1919 and authority['paths'] == sorted(set(authority['paths']))", 'actual1919 authority cardinality')
edit("assert prep['source_count'] == 1914 and prep['phase_count'] == 60",
     "assert prep['source_count'] == 1919 and prep['phase_count'] == 60\n"
     "    assert prep['core_component_profile'] == 'current-budgeted-core-components-v1'\n"
     "    assert prep['core_pipeline_profile'] == 'current-core-native-pipeline-v1'\n"
     "    assert prep['private_header_profile'] == 'private-header-core-native-pipeline-v1'\n"
     "    assert prep['changed_sources'] == [] and prep['changed_development_artifacts'] == []",
     'real preparation profiles and zero changes')
edit("assert len(sources) == 1914 and set(sources) == set(authority['paths'])",
     "assert len(sources) == 1919 and set(sources) == set(authority['paths'])", 'actual1919 source manifest')
edit("assert len(source_pins) == 1916 and set(source_pins) == set(authority['paths']) | development_plans",
     "assert len(source_pins) == 1921 and set(source_pins) == set(authority['paths']) | development_plans", 'actual1919 plus two development plans')
edit("assert inner['source_count'] == 1914 and len(inner['stages']) == 7",
     "assert inner['source_count'] == 1919 and len(inner['stages']) == 7", 'actual constructor source count')
edit("assert inner['current_source_count'] == 1914 and len(inner['cases']) == 2",
     "assert inner['current_source_count'] == 1919 and len(inner['cases']) == 2", 'actual export source count')
edit("parser = argparse.ArgumentParser(description=__doc__)\n",
     "assert HEAD == PREPARED_FROM and TREE == PREPARED_FROM_TREE and SOURCE_BYTES == PREPARED_FROM_BYTES\n"
     "assert NORMAL_CHANGED_COUNT == 0 and NORMAL_CHANGED_PATHS == ()\n\n"
     "parser = argparse.ArgumentParser(description=__doc__)\n", 'strict bound same-HEAD input identities')
physical_reader = (ROOT / 'check_recorded_physical.py').read_text()
assert len(ast.parse(physical_reader).body) == 1
edit('def read_original_archives():\n',
     physical_reader + '\n\ndef read_original_archives():\n', 'complete recorded normal physical maps')
edit("    assert first_physical == last_physical and set(json.loads(first_physical)) == set(row['path'] for row in before_rows)\n",
     "    assert first_physical == last_physical and set(json.loads(first_physical)) == set(row['path'] for row in before_rows)\n"
     "    report['original_normal_physical_readback'] = check_original_normal_physical(\n"
     "        members, original, before_rows, after_rows, authority)\n", 'check original full physical maps with precise writer domains')

# Add a separate complete physical capture; preserve the original content rows and final rejection path.
edit('def capture(label):\n    rows, errors = [], []\n',
     'source_physical_before = {}\n\n\ndef capture(label):\n    rows, errors, physical = [], [], {}\n', 'physical complete-source observation')
edit("            row['actual_mode'] = actual['mode']\n",
     "            row['actual_mode'] = actual['mode']\n            physical[name] = actual['physical_stamp']\n", 'retain same-read physical stamp')
edit("    summary = dict(path=label + '.json.gz', files=len(rows), errors=errors, unknown=unknown,\n        source_bytes=sum(row.get('bytes', 0) for row in rows), **pin(raw))\n",
     "    physical_raw = encoded(physical)\n"
     "    physical_packed = gzip.compress(physical_raw, mtime=0)\n"
     "    physical_name = label + '_PHYSICAL.json.gz'\n"
     "    with (OUT / physical_name).open('xb') as stream:\n"
     "        stream.write(physical_packed)\n"
     "    if label == 'SOURCE_BEFORE':\n"
     "        assert not source_physical_before\n"
     "        source_physical_before.update(physical)\n"
     "    else:\n"
     "        if physical != source_physical_before:\n"
     "            errors.append(dict(phase='whole-source-physical',\n"
     "                changed=sorted(name for name in set(physical) | set(source_physical_before)\n"
     "                    if physical.get(name) != source_physical_before.get(name))))\n"
     "    summary = dict(path=label + '.json.gz', files=len(rows), errors=errors, unknown=unknown,\n"
     "        source_bytes=sum(row.get('bytes', 0) for row in rows), **pin(raw),\n"
     "        physical_source=dict(path=physical_name, files=len(physical), **pin(physical_raw),\n"
     "            compressed=pin(physical_packed),\n"
     "            fields=['dev', 'ino', 'bytes', 'mtime_ns', 'ctime_ns', 'mode', 'uid', 'nlink']))\n",
     'preserve every physical source identity through original finally')

# Bind the code identity after only the two source-count assertions in this original block changed.
start=result.index('    sys.path.insert(0, str(SOURCE))\n')
end=result.index('\nexcept BaseException:\n    report',start)
block=result[start:end]
assign('CURRENT_EXECUTION_PIN',repr({k:pin(block)[k] for k in ('bytes','sha256')}))
old_start=base.index('    sys.path.insert(0, str(SOURCE))\n');old_end=base.index('\nexcept BaseException:\n    report',old_start)
assign('ORIGINAL_EXECUTION_PIN',repr({k:pin(base[old_start:old_end])[k] for k in ('bytes','sha256')}))
ast.parse(result)
restored=result
for row in reversed(edits):
    assert restored.count(row['after'])==1,row['label']
    restored=restored.replace(row['after'],row['before'],1)
assert restored==base
old_fns,new_fns=source_nodes(base),source_nodes(result)
unchanged=[name for name in old_fns if old_fns[name]==new_fns.get(name)]
assert set(old_fns)-set(unchanged)=={'capture','read_original_archives'}
assert block.replace("inner['source_count'] == 1919","inner['source_count'] == 1914").replace("inner['current_source_count'] == 1919","inner['current_source_count'] == 1914")==base[old_start:old_end]
tail=base[old_end:];assert result[result.index('\nexcept BaseException:\n    report',start):]==tail
OUT.mkdir(exist_ok=True)
(OUT/'observe_native_construct_export.py').write_text(result)
(OUT/'SOURCE.diff').write_text(''.join(difflib.unified_diff(base.splitlines(True),result.splitlines(True),fromfile='3b47f1d/observer',tofile='fresh1919/observer')))
(OUT/'EDITS.json').write_text(json.dumps(edits,indent=2,sort_keys=True)+'\n')
report=dict(schema='hepta.private-header-construct-observer-static.v1',status='STATIC_PASS_UNBOUND_NOT_EXECUTED',
            before=pin(base),after=pin(result),full_inverse=True,unchanged_functions=unchanged,
            modified_functions=['capture','read_original_archives'],original_execution=pin(base[old_start:old_end]),
            added_original_physical_reader=pin(physical_reader),
            current_execution=pin(block),execution_inverse_changes='only two 1914-to-1919 authority counts',
            exception_finally_exit_full_unchanged=pin(tail),
            original_product_drivers_unchanged=True,old_source72_qualification_transferred=False,
            native_executed=False,cold_or_installed_qualification=False)
(OUT/'STATIC.json').write_text(json.dumps(report,sort_keys=True,indent=2)+'\n')
workflow=(ROOT/'RETAINED_CONSTRUCT_WORKFLOW.yml').read_text()
assert pin(workflow)['git_blob']=='1badba59ade496838b6a972acdbd45db5eaf0c7f'
wf_edits=[
 ('name: Exact authority-entry native construct and export', 'name: Same-HEAD private-header 1919 native construct and export'),
 ('audit/hia-current-base-final-construct-export-38b4-v1', 'audit/hia-private-header-core-pipeline-construct-export-38b4-v1'),
 ('group: hia-current-base-final-construct-export-38b4-v1', 'group: hia-private-header-core-pipeline-construct-export-38b4-v1'),
 ('ref: 1900c0382b5bd5a4fd4dc6d39f94f0c3a46b17b0', 'ref: UNBOUND_FRESH_PREPARED_HEAD'),
 ('hia-authority-entry-construct', 'hia-private-header1919-construct'),
]
wf_after=workflow
wf_records=[]
for old,new in wf_edits:
    count=wf_after.count(old)
    assert count>0 and new not in wf_after
    wf_after=wf_after.replace(old,new)
    wf_records.append(dict(before=old,after=new,occurrences=count))
restored_wf=wf_after
for row in reversed(wf_records):
    assert restored_wf.count(row['after'])==row['occurrences']
    restored_wf=restored_wf.replace(row['after'],row['before'])
assert restored_wf==workflow
(OUT/'hia-private-header-core-pipeline-construct-export.yml').write_text(wf_after)
(OUT/'WORKFLOW.diff').write_text(''.join(difflib.unified_diff(workflow.splitlines(True),wf_after.splitlines(True),fromfile='1badba59/workflow',tofile='fresh1919/workflow')))
(OUT/'WORKFLOW_EDITS.json').write_text(json.dumps(wf_records,sort_keys=True,indent=2)+'\n')
(OUT/'WORKFLOW_STATIC.json').write_text(json.dumps(dict(status='UNBOUND_STATIC_ONLY',before=pin(workflow),after=pin(wf_after),complete_inverse=True,
    job_minutes=30,step_minutes=15,always_upload_complete_hidden=True,original_setup_and_action_pins_unchanged=True),sort_keys=True,indent=2)+'\n')
print(json.dumps(report,sort_keys=True))
