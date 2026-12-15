import hashlib, io, json, stat, zipfile
from pathlib import Path, PurePosixPath
ROOT=Path(__file__).resolve().parent
ARCHIVE=ROOT/'actions-original.zip'
EXPECTED_SHA='2fa87432cdce30dbafb9dcfbd35c96bf1e4ec4ccdb4cb02c51626317cdda9305'
def sha(raw): return hashlib.sha256(raw).hexdigest()
def git(raw): return hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()
def safe(name):
    p=PurePosixPath(name)
    assert not p.is_absolute() and name==p.as_posix() and '..' not in p.parts and p.parts
def streamed(z,e):
    assert not e.is_dir()
    safe(e.filename)
    a=hashlib.sha256(); b=hashlib.sha1(b'blob '+str(e.file_size).encode()+b'\0'); n=0
    with z.open(e) as f:
        while block:=f.read(1048576): a.update(block); b.update(block); n+=len(block)
    assert n==e.file_size
    return {'bytes':n,'sha256':a.hexdigest(),'git_blob':b.hexdigest(),'mode':e.external_attr>>16}
def tree_hash(rows):
    root={}
    for path,row in rows.items():
        safe(path); here=root; bits=path.split('/')
        for x in bits[:-1]:
            here=here.setdefault(x,{})
            assert isinstance(here,dict)
        assert bits[-1] not in here
        assert row['mode'] in ('100644','100755')
        here[bits[-1]]=(row['mode'],row['git_blob'])
    def visit(d):
        raw=b''
        for name,v in sorted(d.items(),key=lambda kv:(kv[0]+('/' if isinstance(kv[1],dict) else '')).encode()):
            mode,digest=('40000',visit(v)) if isinstance(v,dict) else v
            raw+=mode.encode()+b' '+name.encode()+b'\0'+bytes.fromhex(digest)
        return hashlib.sha1(b'tree '+str(len(raw)).encode()+b'\0'+raw).hexdigest()
    return visit(root)
raw=ARCHIVE.read_bytes()
assert len(raw)==63003765 and sha(raw)==EXPECTED_SHA
archive_pin={'bytes':len(raw),'sha256':sha(raw),'git_blob':git(raw)}
del raw
with zipfile.ZipFile(ARCHIVE) as z:
    entries=z.infolist(); assert len(entries)==2013
    names={e.filename for e in entries}; assert len(names)==len(entries)
    assert sum(e.file_size for e in entries)==278846928
    mraw=z.read('MANIFEST.json'); manifest=json.loads(mraw)
    expected={r['path']:r for r in manifest['files']}
    assert len(expected)==2012 and names==set(expected)|{'MANIFEST.json'}
    actual={}
    for e in entries:
        r=streamed(z,e); actual[e.filename]=r
        if e.filename!='MANIFEST.json':
            want=expected[e.filename]
            assert all(r[k]==want[k] for k in ('bytes','sha256','git_blob')),e.filename
            assert stat.S_IMODE(r['mode'])==int(want['mode'],8),e.filename
            assert stat.S_ISREG(r['mode']),e.filename
    before_raw=z.read('before.source-map.json'); after_raw=z.read('after.source-map.json')
    physical_raw=z.read('before.physical-map.json')
    assert before_raw==after_raw and physical_raw==z.read('after.physical-map.json')
    before=json.loads(before_raw); physical=json.loads(physical_raw)
    assert len(before)==len(physical)==3372 and set(before)==set(physical)
    assert sum(r['bytes'] for r in before.values())==91092753
    assert tree_hash(before)=='308d61456d9765d0cf095b9001f0f3b813edab7d'
    for path,row in before.items():
        pr=physical[path]; assert pr['bytes']==row['bytes'] and pr['mode']==int(row['mode'],8) and pr['nlink']==1,path
    result=json.loads(z.read('RESULT.json')); cold=json.loads(z.read('cold.json'))
    assert git(z.read('RESULT.json'))=='56a3fdb3dceb291604633aca69daca46dc7e0123'
    assert result['status']=='PASS' and result['outer_returncode']==0
    assert result['source_head']=='58062c5f39e73b652f1979e979e4a7908203dcc6'
    assert result['source_tree']=='308d61456d9765d0cf095b9001f0f3b813edab7d'
    assert (result['qualification_seconds'],result['cleanup_seconds'],result['qualification_workers'])==(180,3,2)
    assert result['product_call_count']==1 and result['whole_runtime_qualified'] is False and result['production_activated'] is False
    assert cold['status']=='COLD_SELFHOST_REPLAY_PASS' and cold['returncode']==0
    assert len(cold['checks'])==11 and all(x is True for x in cold['checks'].values())
    assert cold['wall_elapsed_ns']==142935062192 and cold['wall_elapsed_ns']<180000000000
    owner=cold['process_owner']
    assert owner['timed_out'] is False and owner['returncode']==0 and owner['exit_observed_before_deadline'] is True
    assert all(owner['cleanup'][k] is True for k in ('complete','leader_reaped','observed_echild'))
    assert owner['cleanup']['elapsed_ns']<=3000000000 and not owner['cleanup']['remaining_direct_children']
    exports=cold['source_manifest']
    assert len(exports)==1143
    for path,digest in exports.items():
        actual_name='cold.cold/source/'+path
        assert actual_name in actual,path
        assert actual[actual_name]['sha256']==digest==before[path]['sha256'],path
        assert actual[actual_name]['git_blob']==before[path]['git_blob'],path
    hidden=sorted(p for p in exports if p.startswith('.github/'))
    assert len(hidden)==3 and all('cold.cold/source/'+p in names for p in hidden)
    qraw=z.read('cold.cold/qualification.json'); q=json.loads(qraw)
    assert sha(qraw)==cold['nested_report_sha256']
    assert q['status']=='SELF_HOSTED_FIXED_CORE_PASS'
    assert len(q['checks'])==5149 and all(v is True for v in q['checks'].values())
    assert q['source_manifest']==exports
    for row in q['generations']+q['modified_generations']:
        p=row['produced_image'].split('/evidence/',1)[1]
        assert actual[p]['bytes']==row['produced_bytes'] and actual[p]['sha256']==row['produced_sha256']
    generations=[r['produced_sha256'] for r in q['generations']]
    modified=[r['produced_sha256'] for r in q['modified_generations']]
    assert generations==cold['generation_sha256'] and len(set(generations))==1
    assert modified==cold['modified_generation_sha256'] and modified[0]!=modified[1]==modified[2] and modified[2]!=generations[0]
    index=json.loads(z.read('cold.cold/qualification.evidence/phase-index.json'))
    assert index['completed']==38 and index['exceptions']==0 and len(index['phases'])==38
    for row in index['phases']:
        assert row['state']=='completed' and row['report_status']=='PASS'
        proc=json.loads(z.read(row['process_receipt'].split('/evidence/',1)[1]))
        report_raw=z.read(row['report'].split('/evidence/',1)[1])
        assert proc['returncode']==0 and sha(report_raw)==proc['report_sha256']
    schedule=q['qualification_scheduling']
    assert schedule['maximum_host_oracle_workers']==2 and schedule['maximum_archive_workers']==1
    assert schedule['maximum_pending_archives']==2 and schedule['maximum_unsealed_phase_directories']==4
    assert schedule['native_child_processes_reused'] is False and schedule['phase_completed_only_after_verified_archive'] is True
    nested=[]
    for phase in schedule['phases']:
        descriptor=phase['raw_artifacts']; name=descriptor['archive'].split('/evidence/',1)[1]
        packed=z.read(name)
        assert len(packed)==descriptor['packed_bytes'] and sha(packed)==descriptor['archive_sha256']
        with zipfile.ZipFile(io.BytesIO(packed)) as inner:
            ins=inner.infolist(); im_raw=inner.read('HIA_ARCHIVE_MANIFEST.json'); im=json.loads(im_raw)
            assert sha(im_raw)==descriptor['manifest_sha256']
            assert {x.filename for x in ins}==set(im['files'])|{'HIA_ARCHIVE_MANIFEST.json'}
            assert len(ins)==len(im['files'])+1
            count=total=0
            for e in ins:
                row=streamed(inner,e)
                if e.filename=='HIA_ARCHIVE_MANIFEST.json': continue
                want=im['files'][e.filename]
                assert row['bytes']==want['bytes'] and row['sha256']==want['sha256'],(name,e.filename)
                assert stat.S_IMODE(row['mode'])==want['mode'],(name,e.filename)
                count+=1;total+=row['bytes']
            assert count==descriptor['files']==len(im['files'])
            assert total==descriptor['unpacked_bytes']==im['unpacked_bytes']
        nested.append({'family':phase['family'],'compiler_label':phase['compiler_label'],'archive':name,'bytes':len(packed),'sha256':sha(packed),'files':count,'expanded_bytes':total,'manifest_sha256':sha(im_raw),'returncode':phase['returncode']})
    assert len(nested)==38 and all(x['returncode']==0 for x in nested)
    (ROOT/'FULL-MEMBER-PINS.json').write_text(json.dumps(actual,indent=2,sort_keys=True)+'\n')
    selected=['MANIFEST.json','RESULT.json','cold.json','cold.stdout','cold.stderr','before.source-map.json','after.source-map.json','before.physical-map.json','after.physical-map.json','cold.cold/process-owner.json','cold.cold/request.json','cold.cold/qualification.json','cold.cold/qualification.evidence/phase-index.json']
    for name in selected:
        target=ROOT/'originals'/name; target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(z.read(name))
    report={'schema':'hepta.audit.original-cold-archive-readback.v1','status':'FULL_DATA_READBACK_PASS','source_head':result['source_head'],'source_tree':result['source_tree'],'run':49484996190,'job':152337404135,'artifact':16855224432,'archive':archive_pin,'outer_members':len(entries),'outer_expanded_bytes':sum(e.file_size for e in entries),'manifest':actual['MANIFEST.json'],'every_outer_member_sha_git_mode_and_crc_checked':True,'manifest_paths_complete':True,'source_map_tree_recomputed':True,'source_files':len(before),'source_total_bytes':sum(r['bytes'] for r in before.values()),'source_maps_byte_equal':True,'physical_maps_byte_equal':True,'source_map':actual['before.source-map.json'],'physical_map':actual['before.physical-map.json'],'exported_source_files_fully_read':len(exports),'hidden_workflow_exports_present':hidden,'budget_seconds':180,'cleanup_seconds':3,'workers':2,'cold_elapsed_ns':cold['wall_elapsed_ns'],'cold_checks_passed':11,'qualification_checks_passed':len(q['checks']),'phase_count':len(nested),'phase_exceptions':0,'all_original_phase_archives_read':nested,'phase_archive_member_files':sum(x['files'] for x in nested),'phase_archive_expanded_bytes':sum(x['expanded_bytes'] for x in nested),'generations':generations,'modified_generations':modified,'owner_cleanup_complete':True,'new_native_execution':False,'runtime_pair_qualification':False,'whole_native_runtime':False,'production_activated':False}
(ROOT/'FULL-READBACK.json').write_text(json.dumps(report,indent=2,sort_keys=True)+'\n')
print(json.dumps({k:v for k,v in report.items() if k!='all_original_phase_archives_read'},indent=2))
