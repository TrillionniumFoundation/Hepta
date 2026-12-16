"""Read complete original source/data evidence using only the Python standard library."""
from pathlib import Path
import hashlib, json, stat, struct, time, zipfile

P=Path(__file__).resolve().parent;S=P/'source';A=P/'source-data-attempt001';O=P/'source-data-readback-v1'
def pin(raw):return {'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest(),'git_blob':hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()}
def wire(obj):return json.dumps(obj,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False).encode()
def capture(path):
    st=path.lstat();assert stat.S_ISREG(st.st_mode) and not path.is_symlink() and st.st_nlink==1
    raw=path.read_bytes()
    return raw,{'pin':pin(raw),'physical':{k:getattr(st,k) for k in ('st_dev','st_ino','st_nlink','st_size','st_mode','st_mtime_ns','st_ctime_ns')}}
def save(name,raw):
    with (O/name).open('xb') as f:f.write(raw)

def main():
    start=time.monotonic_ns();O.mkdir(mode=0o700)
    raw,result_capture=capture(A/'RESULT.json');result=json.loads(raw)
    assert result['passed'] is True and result['before']==result['after'] and result['all_inputs_unchanged']
    assert result['forbidden_events']==[] and result['unexpected_project_files']==[]
    assert all(result[k]==0 for k in ('native_component_calls','vm_calls','external_assembler_calls'))
    assert {k:result['tests'][k] for k in ('count','ran','errors','failures','skips')}=={'count':13,'ran':13,'errors':0,'failures':0,'skips':0}
    assert len(result['before'])==164
    for path,row in result['before'].items():assert capture(Path(path))[1]==row,path
    assert len(result['calls'])==6
    assert [c['name'] for c in result['calls']]==['generate','check','hia-requests','hia-requests-check','core-requests','core-requests-check']
    for row in result['calls']:
        assert row['returncode']==0
        for stream in ('stdout','stderr'):
            actual=(A/(row['name']+'.'+stream)).read_bytes();assert pin(actual)==row[stream]
            if stream=='stderr':assert actual==b''
    for path,row in result['products'].items():assert pin((A/path).read_bytes())==row,path
    for path,row in result['generated_after'].items():assert capture(Path(path))[1]==row,path
    core_raw=(A/'generated/generic_budgeted_8262.core.json').read_bytes();core=json.loads(core_raw)
    assert core_raw==wire(core)
    hia=(A/'generated/generic_budgeted_8262.hepta').read_bytes()
    part_raw=(A/'generated/generic_budgeted_8262.partition.json').read_bytes();part=json.loads(part_raw)
    assert part_raw==wire(part) and part['scope']=='whole-program' and part['root'] is None
    functions=core['functions'];by_name={f['name']:f for f in functions};indexes={f['name']:i for i,f in enumerate(functions)}
    assert len(functions)==len(by_name)==65
    assert sum(len(b['ops']) for f in functions for b in f['blocks'])==8262
    assigned={n:i for i,m in enumerate(part['modules']) for n in m['functions']}
    assert len(assigned)==65 and sum(len(m['functions']) for m in part['modules'])==65
    expected_calls=[{'caller_index':indexes[f['name']],'block_index':bi,'operation_index':oi,'target_index':indexes[op['attrs']['function']],'target_module':assigned[op['attrs']['function']]} for f in functions for bi,b in enumerate(f['blocks']) for oi,op in enumerate(b['ops']) if op['op']=='call']
    assert len(expected_calls)==64 and [r['target_index'] for r in expected_calls]==list(range(1,65))
    requests=[]
    for directory,kind,origin in [('hia-requests','hia-source',hia),('core-requests','linked-core',core_raw)]:
        projected_raw=(A/directory/'projection.json').read_bytes();projected=json.loads(projected_raw)
        request_raw=(A/directory/'requests.json').read_bytes();request=json.loads(request_raw);requests.append(request)
        assert (A/directory/'complete.core.json').read_bytes()==core_raw
        assert projected_raw==wire(projected) and request_raw==wire(request)
        assert projected['origin']=={'kind':'hepta.hia.generic-budgeted-complete-modules.v1','input_kind':kind,'input':pin(origin),'public_entry':'f0'}
        assert projected['core']==pin(core_raw) and projected['partition']==part
        assert projected['call_bindings']==expected_calls and projected['omitted_function_indices']==[]
        assert request['input_kind']==kind and request['input']==pin(origin) and request['partition']==pin(part_raw)
        assert request['projection']==pin(projected_raw) and request['core']==pin(core_raw)
        assert [m['operations'] for m in projected['modules']]==[4166,4096]
        assert [m['function_records_including_imports'] for m in projected['modules']]==[65,32]
        assert len(request['core_relations'])==65 and request['all_source_functions_projected_once'] is True
        for i,(module,req) in enumerate(zip(projected['modules'],request['module_requests'])):
            names=part['modules'][i]['functions'];selected=[by_name[n] for n in names]
            assert module['projected_core']['functions']==selected
            assert module['function_indices']==[indexes[n] for n in names]
            assert req['json_input']['core']['functions']==selected
            assert req['json_input_pin']==pin(wire(req['json_input']))
            assert req['json_input']['core']['module']==module['name']==part['modules'][i]['name']
            assert req['module_index']==i and req['public_roots']==(['f0'] if i==0 else [])
            expected_targets=sorted({op['attrs']['function'] for f in selected for b in f['blocks'] for op in b['ops'] if op['op']=='call' and assigned[op['attrs']['function']]!=i},key=indexes.__getitem__)
            assert [row['symbol'] for row in module['imports']]==expected_targets
            assert [row['symbol'] for row in req['json_input']['imports']]==expected_targets
            for row in module['imports']:
                target=by_name[row['symbol']];sig={'params':[v['type'] for v in target['params']],'param_names':[v['name'] for v in target['params']],'returns':target['returns'],'effects':target['effects']}
                assert row['signature']==sig==request['actual_signatures'][target['name']]
        assert all(request[k] is False for k in ('object_emitted','linked','target_executed','native_abi_qualified','old_profile_qualification_inherited'))
    assert requests[0]['module_requests']==requests[1]['module_requests']
    files=[]
    for root,prefix in [(S,'source'),(A,'actual')]:
        files.extend((p,prefix+'/'+p.relative_to(root).as_posix()) for p in sorted(root.rglob('*')) if p.is_file())
    for name in ('BASE_COMMIT.json','BASE_SOURCE_FILES.json','SOURCE_DATA_INPUTS.json','SOURCE_DATA_STATIC.json','observe_source_data.py','read_source_data.py'):
        files.append((P/name,'observation/'+name))
    captured={name:capture(path) for path,name in files};assert len(captured)==len(files)
    archive=O/'ORIGINALS.zip'
    with zipfile.ZipFile(archive,'x',compression=zipfile.ZIP_DEFLATED,compresslevel=6) as z:
        for name,(raw,cap) in captured.items():
            info=zipfile.ZipInfo(name,(1980,1,1,0,0,0));info.create_system=3;info.compress_type=zipfile.ZIP_DEFLATED
            info.external_attr=(stat.S_IFREG|stat.S_IMODE(cap['physical']['st_mode']))<<16
            z.writestr(info,raw)
    members=[]
    with zipfile.ZipFile(archive) as z:
        assert z.testzip() is None and set(z.namelist())==set(captured)
        for info in z.infolist():
            raw=z.read(info);expected,cap=captured[info.filename]
            assert raw==expected and (info.external_attr>>16)==cap['physical']['st_mode']
            members.append({'path':info.filename,**pin(raw),'mode':stat.S_IMODE(info.external_attr>>16),'crc32':info.CRC})
    for path,name in files:assert capture(path)[1]==captured[name][1]
    manifest=(json.dumps({'members':members},sort_keys=True,indent=2)+'\n').encode();save('MANIFEST.json',manifest)
    readback={'schema':'hepta.audit.generic-budgeted-source-readback.v1','status':'SOURCE_DATA_COMPLETE_ORIGINAL_READBACK_PASS','result':result_capture['pin'],'calls':6,'controls':13,'source_files':165,'retained_source_files':157,'all_164_original_inputs_physical_and_bytes_unchanged':True,'all_8262_ops_preserved':True,'module_ops':[4166,4096],'actual_calls':64,'cross_module_calls':32,'full_hia_core_requests_equal':True,'zip':pin(archive.read_bytes()),'manifest':pin(manifest),'members':len(members),'expanded_bytes':sum(m['bytes'] for m in members),'new_native_calls':0,'project_imports':0,'elapsed_ns':time.monotonic_ns()-start}
    save('READBACK.json',(json.dumps(readback,sort_keys=True,indent=2)+'\n').encode());print(json.dumps(readback,sort_keys=True))
if __name__=='__main__':main()
