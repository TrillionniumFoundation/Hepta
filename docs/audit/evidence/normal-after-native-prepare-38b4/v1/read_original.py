"""Read only the original normal package artifact; never import its code."""
from pathlib import Path
from hashlib import sha256, sha1
import ast, base64, gzip, json, zipfile

HERE = Path(__file__).absolute().parent
ARCHIVE = HERE/'ORIGINAL_ARTIFACT.zip'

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
assert len(raw)==17014986 and sha256(raw).hexdigest()=='df307c10042396e2aeed4bfc5cd7986d633e92d67bc3930c7c838efcc24f85e8'
with zipfile.ZipFile(ARCHIVE) as z:
    infos=z.infolist()
    assert len(infos)==30 and len({i.filename for i in infos})==30
    assert sum(i.file_size for i in infos)==32548549
    assert z.testzip() is None
    data={i.filename:z.read(i) for i in infos}

manifest=doc(data['published-data/MANIFEST.json'])
readback=doc(data['published-data/READBACK.json'])
receipt=doc(data['published-data/RECEIPT.json'])
assert readback['status']=='ORIGINAL_NORMAL_PASS_DATA_PUBLISHED'
assert receipt['readback']=={**pin(data['published-data/READBACK.json']), 'complete_git_readback':True}
assert readback['manifest']=={**pin(data['published-data/MANIFEST.json']), 'complete_git_readback':True}
assert len(manifest['members'])==27 and manifest['captured_bytes']==32517496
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
assert result['status']=='PASS' and result['source_input']=='eef512b1173168e3dac589ffc03b816ce419d3df'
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
assert sum(r['bytes'] for r in after.values())==722051693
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
assert current['tree']==result['source_tree']=='0591696d1114d0eb275c7137e6e144d52d2f44fc'
assert len(current['entries'])==11342
prior=history['prior_buffers']; retained=doc((HERE.parent/'normal-package-original-readback-001/retained_selected.json').read_bytes())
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
# Independent original-data Merkle and final native input coherence checks.
from pathlib import PurePosixPath

def tree_hash(rows):
    root={}
    for row in rows:
        path=PurePosixPath(row['path'])
        assert not path.is_absolute() and '..' not in path.parts and str(path)==row['path']
        directory=root
        for part in path.parts[:-1]:
            directory=directory.setdefault(part,{})
            assert isinstance(directory,dict)
        assert path.name not in directory
        directory[path.name]=(row['mode'],row['sha'])
    def emit(directory):
        records=[]
        for name,value in directory.items():
            nested=isinstance(value,dict)
            mode,digest=('40000',emit(value)) if nested else value
            records.append(((name+'/' if nested else name).encode(),mode.encode()+b' '+name.encode()+b'\0'+bytes.fromhex(digest)))
        raw=b''.join(value for _,value in sorted(records))
        return sha1(b'tree '+str(len(raw)).encode()+b'\0'+raw).hexdigest()
    return emit(root)

assert tree_hash(index)=='0591696d1114d0eb275c7137e6e144d52d2f44fc'
after_tree=tree_hash([{'path':name,'mode':'100755' if row['mode']&0o111 else '100644','sha':row['git_blob']} for name,row in after.items()])
assert after_tree==readback['generated_tree']=='21d6514982d9a055a45e321b7de81a98d41835b2'
contract_raw=(HERE.parent/'normal61-original-review-001/original/generated/docs/HIA_SELFHOST_CORE_SUPPORT.json').read_bytes()
assert pin(contract_raw)=={k:after['docs/HIA_SELFHOST_CORE_SUPPORT.json'][k] for k in ('bytes','sha256','git_blob')}
identities=doc(contract_raw)['source_identity']['files']
assert len(identities)==1912 and all(after[name]['sha256']==digest for name,digest in identities.items())
assert readback['environment']['GITHUB_RUN_ID']=='49653875265' and readback['environment']['GITHUB_RUN_ATTEMPT']=='1'
assert readback['environment']['GITHUB_SHA']=='0c59dbecc694cd06379a1994feaf98b13fc2e77d'
assert readback['generated_source_files']==11344 and readback['generated_source_bytes']==722051693
for field in ('capture_errors','missing_original_members','publication_errors','retained_data_errors','validation_errors'):
    assert readback[field]==[],field
for field in ('complete_input_map_verified','complete_original_byte_and_physical_recheck','complete_success_protocol_verified','data_integrity_passed','original_success_accepted','publication_complete'):
    assert readback[field] is True,field
for name,expected in manifest['members'].items():
    if name.startswith('reader/'):
        actual=(HERE.parent/'normal-after-prepare-candidate-001/bound'/name[len('reader/'):]).read_bytes()
        assert pin(actual)==expected['pin'],name

summary={
    'schema':'hepta.normal-package-root-original-readback.v1',
    'run':49653875265,'attempt':1,'job':152933761614,'artifact':16935341724,
    'artifact_pin':pin(raw),'members':30,'expanded_bytes':32548549,
    'complete_zip_crc_and_all_27_original_pins_verified':True,
    'complete_original_stage_and_streams_verified':True,
    'input_index_and_physical_maps_consistent':True,
    'generated_outputs':result['generated_outputs'],
    'generated_tree':'21d6514982d9a055a45e321b7de81a98d41835b2',
    'input_and_final_git_merkle_trees_recomputed':True,
    'native_contract_unchanged_and_all_1912_inputs_match':True,
    'runner_original_bytes_match_activated_candidate':True,
    'generated_files':11344,'generated_bytes':722051693,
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
