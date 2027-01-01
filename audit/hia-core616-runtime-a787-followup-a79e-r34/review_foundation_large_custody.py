import base64, hashlib, io, json, pathlib, zipfile
ROOT=pathlib.Path(__file__).parent
P=pathlib.Path('/tmp/hia-foundation1531-custody-archive-a79e-r1')
sha=lambda b:hashlib.sha256(b).hexdigest()
blob=lambda b:hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()
handoff=json.loads((P/'handoff/HANDOFF.json').read_bytes())
outer=(P/'handoff/COMPLETE_READBACK_ORIGINALS.zip').read_bytes()
assert len(outer)==7626731 and sha(outer)=='0e95ed100623865820c3e7eaa2245c6c346afcabdd93ff133f1222d3545c399d'
with zipfile.ZipFile(io.BytesIO(outer)) as z:
    assert z.testzip() is None and len(z.infolist())==128
    assert set(z.namelist())=={r['path'] for r in handoff['outer_archive']['members']}
    for r in handoff['outer_archive']['members']:
        b=z.read(r['path']);assert len(b)==r['bytes'] and sha(b)==r['sha256'] and blob(b)==r['git_blob']
        assert (z.getinfo(r['path']).external_attr>>16)&0o777 == r['source_mode']==r['zip_mode']
    chunks=[];offset=0
    names=sorted(n for n in z.namelist() if n.startswith('ZIP_') and n.endswith('.binary.mcp.json'))
    assert len(names)==108
    for n in names:
        raw=json.loads(z.read(n));assert raw['isError'] is False
        d=json.loads(raw['content'][0]['text']);b=base64.b64decode(d['data_base64'],validate=True)
        assert d['offset']==offset and sha(b)==d['chunk_sha256'] and d['version']==handoff['inner_version']
        offset+=len(b);assert d['next_offset']==offset;chunks.append(b)
    assert d['eof'] and offset==7031956
    inner=b''.join(chunks);assert inner==(P/'ORIGINALS.zip').read_bytes()
    assert sha(inner)=='fe4bd4072184be9343098cfe65959f295e375b436e55ea9e1fa3f1cd4ffd8ada'
    report=json.loads(z.read('REPORT.json'));final=json.loads(z.read('FINAL.json'))
    assert report['before']==report['after'] and report['tool_before']==report['tool_after']
    assert report['status']==final['status']=='PASS_METADATA_ONLY'
    assert report['product_execution']==report['children_started']==0 and report['ECHILD'] and report['closure']==[]
    assert report['seconds']==180 and report['cleanup_seconds']==3
    assert report['original_result']==final['original_result']=='FAIL'
    assert sha(z.read('REPORT.json'))==final['report']['sha256']
members=[]
with zipfile.ZipFile(io.BytesIO(inner)) as z:
    assert z.testzip() is None and len(z.infolist())==4
    for r in handoff['four_originals']:
        name=r['path'];b=z.read(name)
        assert len(b)==r['bytes'] and sha(b)==r['sha256'] and blob(b)==r['git_blob']
        assert (z.getinfo(name).external_attr>>16)&0o777==0o600
        d=json.loads(b)
        if name.endswith('CAPTURED_INPUTS.json'):
            for path,v in d.items():
                assert set(v) in ({'path','bytes','sha256','native9'}, {'path','bytes','sha256','native9','execution_system_tool'})
                assert isinstance(v['native9'],dict) and len(v['native9'])==9
        members.append({'path':name,'bytes':len(b),'sha256':sha(b),'entries':len(d),'mode':'0600'})
assert sum(x['bytes'] for x in members)==67960944
result={'schema':'hepta.audit.foundation1531-large-custody.root.v1','source_job':'1a2d22e7ed3-5600-1531',
 'source_product_result':'FAIL','archive_job':'1a2d252ef09-5600-169a','outer_bytes':len(outer),
 'outer_sha256':sha(outer),'outer_originals':128,'raw_binary_chunks_verified':108,'inner_sha256':sha(inner),
 'originals':members,'full_source_and_tool_native9_bookends_equal':True,'metadata_only':True,
 'new_product_execution':0,'original_failure_reclassified':False,'original_transport_errors_preserved':True}
out=ROOT/'foundation1531-large-custody-root-review.json';out.write_text(json.dumps(result,indent=2)+'\n')
archive=ROOT/'HIA_b931_db57_Foundation_Failed_1531_Full_Custody_Originals.zip'
if archive.exists():assert archive.read_bytes()==outer
else:archive.write_bytes(outer)
print(json.dumps({'review':str(out),'sha256':sha(out.read_bytes()),'originals':members,'archive':str(archive)},indent=2))
