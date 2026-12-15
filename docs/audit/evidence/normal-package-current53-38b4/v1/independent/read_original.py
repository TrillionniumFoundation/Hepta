"""Read only the original normal package artifact; never import its code."""
from pathlib import Path
from hashlib import sha256, sha1
import ast, base64, gzip, json, zipfile

HERE = Path(__file__).absolute().parent
ARCHIVE = Path('/tmp/hia-normal-package-49633842651-original-38b4-v1/original.zip')

def pin(b):
    return dict(bytes=len(b), sha256=sha256(b).hexdigest(),
                git_blob=sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest())

def unique(rows):
    out={}
    for k,v in rows:
        assert k not in out
        out[k]=v
    return out

def doc(b):
    return json.loads(b, object_pairs_hook=unique,
                      parse_constant=lambda s: (_ for _ in ()).throw(ValueError(s)))

raw=ARCHIVE.read_bytes()
assert len(raw)==16995049 and sha256(raw).hexdigest()=='26609707dcd912b0cbb42ae0e03c82ed9406fcf964f06770ea1495ee85d39d90'
with zipfile.ZipFile(ARCHIVE) as z:
    infos=z.infolist()
    assert len(infos)==30 and len({i.filename for i in infos})==30
    assert sum(i.file_size for i in infos)==32594485
    assert z.testzip() is None
    data={i.filename:z.read(i) for i in infos}

manifest=doc(data['published-data/MANIFEST.json'])
readback=doc(data['published-data/READBACK.json'])
receipt=doc(data['published-data/RECEIPT.json'])
assert readback['status']=='ORIGINAL_NORMAL_PASS_DATA_PUBLISHED'
assert receipt['readback']=={**pin(data['published-data/READBACK.json']), 'complete_git_readback':True}
assert readback['manifest']=={**pin(data['published-data/MANIFEST.json']), 'complete_git_readback':True}
assert len(manifest['members'])==27 and manifest['captured_bytes']==32563405
for name,row in manifest['members'].items():
    if name.startswith('original/'):
        member='normal-author-001/'+name[len('original/'):]
    elif name.startswith('support/'):
        member=name[len('support/'):]
    else:
        assert name.startswith('reader/')
        member='published-data/'+name
    assert pin(data[member])==row['pin']
    assert readback['transport'][name]=={**row['pin'],'complete_git_readback':True}

result=doc(data['normal-author-001/RESULT.json'])
tests=doc(data['normal-author-001/TESTS.json'])
assert result['status']=='PASS' and result['source_input']=='c5ba1b963bc6c0b993c4b0ed79591526fa154d94'
assert tests==dict(tests_run=8,failures=0,errors=0,skipped=0,successful=True)
assert result['tests']==tests and readback['tests']==tests
for stage in ['generate','check','controls']:
    r=doc(data['normal-author-001/'+stage+'/RESULT.json'])
    assert result['stages'][stage]==r
    assert r['successful'] and r['returncode']==0 and not r['timed_out']
    assert r['timeout_seconds']==180 and r['cleanup_grace_seconds']==[3,3]
    assert r['root_process_reaped'] and not r['process_group_present_after_cleanup']
    assert not r['residual_process_group_after_root_wait'] and r['exception'] is None
    assert not r['cleanup_errors']
    for stream in ['stdout','stderr']:
        assert pin(data['normal-author-001/'+stage+'/'+stream])==r[stream]

maps={k:doc(data['normal-author-001/'+k+'.json']) for k in ['BEFORE','AFTER_GENERATE','AFTER_CHECK','AFTER_CONTROLS']}
assert all(not v['errors'] for v in maps.values())
assert maps['AFTER_GENERATE']==maps['AFTER_CHECK']==maps['AFTER_CONTROLS']
before=maps['BEFORE']['files']; after=maps['AFTER_CONTROLS']['files']
assert len(before)==11342 and len(after)==11344
assert sum(r['bytes'] for r in before.values())==709247002
assert sum(r['bytes'] for r in after.values())==722051881
index=doc(data['INPUT_TREE.json'])['entries']
assert set(before)=={r['path'] for r in index}
for r in index:
    b=before[r['path']]
    assert (r['sha'],r['size'],r['mode'])==(b['git_blob'],b['bytes'],'100755' if b['mode']&0o111 else '100644')
changed={p for p in set(before)|set(after) if before.get(p)!=after.get(p)}
assert changed==set(result['generated_outputs']) and len(changed)==3
for name,p in result['generated_outputs'].items():
    b=data['normal-author-001/outputs/'+name]
    assert pin(b)==p and all(after[name][k]==v for k,v in p.items())

prefix='normal-author-001/outputs/'
profile_bytes=data[prefix+'tests/fixtures/hia_build_profile_current_package_v1.json']
profile=doc(profile_bytes)
compressed=data[prefix+'tests/fixtures/hia_build_profile_current_package_history_v1.json.gz']
history_raw=gzip.decompress(compressed)
assert {k:pin(compressed)[k] for k in ['bytes','sha256']}==profile['history']['compressed']
assert {k:pin(history_raw)[k] for k in ['bytes','sha256']}==profile['history']['raw']
history=doc(history_raw); current=history['current_git']
commit=base64.b64decode(current['commit_base64'],validate=True)
assert commit==data['INPUT_COMMIT.bin']
assert sha1(b'commit '+str(len(commit)).encode()+b'\0'+commit).hexdigest()==current['head']==result['source_input']
assert current['tree']==result['source_tree']=='c15c2f8884d44074892c747485dc8fc753fa0937'
assert len(current['entries'])==11342
prior=history['prior_buffers']; retained=doc((HERE/'retained_selected.json').read_bytes())
assert set(prior)==set(retained) and len(prior)==340
for name,row in prior.items():
    b=base64.b64decode(row['base64'],validate=True)
    assert pin(b)=={k:v for k,v in row.items() if k!='base64'}
    assert row['git_blob']==retained[name]['sha'] and row['bytes']==retained[name]['bytes']
reader=data[prefix+'tools/hia_build_profile_current_package.py']
lines=reader.decode().splitlines(keepends=True)
nodes=[n for n in ast.parse(reader).body if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='PROFILE_PIN' for t in n.targets)]
assert len(nodes)==1 and nodes[0].lineno==nodes[0].end_lineno
n=nodes[0]
assert ast.literal_eval(n.value)=={k:pin(profile_bytes)[k] for k in ['bytes','sha256']}
lines[n.lineno-1]='PROFILE_PIN = None\n'; template=''.join(lines).encode()
assert {k:pin(template)[k] for k in ['bytes','sha256']}==profile['reader_template']
assert pin(template)['git_blob']=='7b535314301644dba2b9517774e97c9dc8f99477'
assert all(v is False for v in profile['qualification'].values())
summary={
    'schema':'hepta.normal-package-root-original-readback.v1',
    'run':49633842651,'attempt':1,'job':152861976504,'artifact':16924104533,
    'artifact_pin':pin(raw),'members':30,'expanded_bytes':32594485,
    'complete_zip_crc_and_all_27_original_pins_verified':True,
    'complete_original_stage_and_streams_verified':True,
    'input_index_and_physical_maps_consistent':True,
    'generated_outputs':result['generated_outputs'],
    'generated_tree':'d62ba5cbf0c34b6c2cd15e7ce6b7713ca0d4b2df',
    'generated_files':11344,'generated_bytes':722051881,
    'history_compressed':pin(compressed),'history_raw':pin(history_raw),
    'all_prior_buffers_decoded_and_pin_checked':True,
    'prior_buffers':340,'prior_bytes':sum(r['bytes'] for r in prior.values()),
    'all_prior_endpoint_git_shas_match_actual_retained_tree':True,
    'retained_tree':'5cfd3f02d3c156686bb3c5ccee9283a1eaa1cefc',
    'reader_only_profile_binding_changed_from_unbound_template':True,
    'tests':tests,'stage_wall_ns':{k:v['wall_ns'] for k,v in result['stages'].items()},
    'original_wall_ns':result['wall_ns'],'project_code_imported_or_executed':False,
    'source_bytes_physically_reread_by_this_data_reader':False,
    'historical_descendant_inventory_complete':False,
    'source53_passed':False,'whole_native_delivery_qualified':False,
}
(HERE/'ROOT_READBACK.json').write_text(json.dumps(summary,indent=2,sort_keys=True)+'\n')
print(json.dumps(summary,indent=2,sort_keys=True))
