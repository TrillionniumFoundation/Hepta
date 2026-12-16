"""Recover immutable actual samples and normal roots; never execute a product."""
from pathlib import Path
import ast,collections,hashlib,importlib.util,io,json,os,struct,time,zipfile

HERE=Path(__file__).resolve().parent
BASE=HERE.parent
BUILD=BASE/'normal-build'
ANALYSIS=Path('/tmp/hepta-native-continuation-38b4-current-cold-original-001/analysis')
COLD=ANALYSIS.parent/'original.zip'
CONSTRUCT=Path('/tmp/hepta-native-continuation-38b4-construct-recovery-002/original.zip')

def pin(raw):
    return dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest(),git_blob=hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest())

def state(p):
    s=p.lstat()
    return [s.st_dev,s.st_ino,s.st_mode,s.st_nlink,s.st_uid,s.st_gid,s.st_size,s.st_mtime_ns,s.st_ctime_ns]

def exact(p,git,sha=None,size=None):
    before=state(p);raw=p.read_bytes();after=state(p)
    assert before==after and pin(raw)['git_blob']==git
    if sha is not None:assert pin(raw)['sha256']==sha
    if size is not None:assert len(raw)==size
    return raw,dict(path=str(p),pin=pin(raw),physical=before)

def save(name,raw,mode=0o400):
    p=HERE/name
    with p.open('xb') as f:f.write(raw)
    p.chmod(mode)
    return dict(path=str(p),mode=mode,**pin(raw))

def module(p,name):
    spec=importlib.util.spec_from_file_location(name,p)
    m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m

def first_result(z,m,prefix_module,nodes,name):
    raw=z.read(name)
    assert pin(raw)=={'bytes':48733025,'git_blob':'dd481ea77999f0898f4cb7c7a7dab6cdcf1adb82','sha256':'275e2784f46b185f1220ef2f128fd02b8050323956585865a98ff84a6a639f4e'}
    p=prefix_module.Prefix(nodes);logical=bytearray();cache=[None]*8192;locations={};at=0;chunks=0;backrefs=0
    while at<len(raw):
        h=raw[at:at+32];assert len(h)==32
        magic,size,payload,mode=struct.unpack('<4Q',h);assert 1<=size<=65504
        if h[:8]==b'HIAQAZ03':
            assert payload==8 and mode==3
            prior=m.q(raw,at+32);assert prior<at and at-prior>=64 and prior in locations
            fp,old_at,encoded,body=locations[prior]
            assert cache[fp&8191]==locations[prior] and m.fingerprint(body)==fp and encoded<=at-prior
            assert m.q(body,8)==size and body[:8] in (b'HIAQAZ01',b'HIAQAZ02')
            advance=40;backrefs+=1
        else:
            assert h[:8] in (b'HIAQAZ01',b'HIAQAZ02') and 1<=payload<=65504
            body=raw[at:at+32+payload];assert len(body)==32+payload;advance=len(body)
            if len(body)>=64:
                fp=m.fingerprint(body);slot=fp&8191
                if cache[slot] is not None:locations.pop(cache[slot][1],None)
                cache[slot]=(fp,at,len(body),body);locations[at]=cache[slot]
        decoded=m.decode(body);assert len(decoded)==size;chunks+=1;at+=advance;logical.extend(decoded)
        try:p.feed(decoded)
        except prefix_module.Found:
            row=p.row
            assert row['node_index']==28 and row['result_bytes']==2146481 and row['logical_prefix_bytes']==16448880
            assert at==4667781 and chunks==1073 and backrefs==2
            end=row['logical_prefix_bytes'];sample=bytes(logical[end-row['result_bytes']:end])
            assert len(sample)==row['result_bytes'] and sample[:8]==b'HIAQRR01'
            return sample,dict(original_journal=pin(raw),journal_member=name,record=row,physical_prefix_bytes=at,chunks=chunks,backrefs=backrefs,complete_original_member_crc_checked=True,only_first_complete_execution_result_decoded=True)
        assert at<32*1024*1024 and p.logical<128*1024*1024
    raise AssertionError('original complete result record missing')

def main():
    started=time.monotonic_ns();os.umask(0o077)
    (HERE/'inputs').mkdir(mode=0o700)
    before=[];outputs={}
    specs=[
      (ANALYSIS/'read_journals_actual.py','cabc5dcbc1cb7e9837d2700b7c8904bdb17f1164','retained_decoder_reader.py'),
      (ANALYSIS/'common.py','a5ebb4e05b9f32cbfc50b879a3bfb2afa37f25a2','common.py'),
      (BUILD/'observation_io.py','e05f32426fd720e2141bb1f918d1bfe2aa29ed3e','observation_io.py'),
      (BUILD/'process_owner.py','6f600ab75894859b9840c0311cc8891a67b6c53a','process_owner.py'),
      (BUILD/'attempt001/phase/RESULT.json','f6e1d5eae611ab1088387ffcf31818e66909ede3','inputs/BUILD_PHASE.json'),
      (BUILD/'attempt001/RESULT.json','0ecd186816a0a2dfaa638991f03b4e4f49a15375','inputs/BUILD_OUTER.json'),
      (BUILD/'NORMAL_BUILD_READBACK.json','0f385d086c7bb815bb775c87124d2df054e6913f','inputs/BUILD_READBACK.json'),
      (BASE/'original-policy.py.txt','4655f5a8c8a6faf92ad4752f9abfb605136dba94','inputs/sample-policy.bin'),
      (BASE/'original.hepta','c76d2d21e392ad024ddfd9fade4af4692414d048','inputs/sample-hia.bin'),
      (BUILD/'attempt001/phase/original-driver.elf','096c3647e91980d787e8aff77befc85dc16a23f8','inputs/original-driver.elf'),
      (BUILD/'attempt001/phase/candidate-driver.elf','2d1f3681a5c0cfd8cc1fa8fb6f959dbc89590f86','inputs/candidate-driver.elf')]
    for p,g,name in specs:
        raw,row=exact(p,g);before.append(row)
        outputs[name]=save(name,raw,0o500 if name.endswith('-driver.elf') else 0o400)
    _,row=exact(ANALYSIS/'read_prefix_actual.py','66f61a80a322e2fbb29779133754b656f44c5f45');before.append(row)
    prefix_module=module(ANALYSIS/'read_prefix_actual.py','bounded_original_prefix_reader')
    m=prefix_module.m
    cold,row=exact(COLD,'d626be58d0321ef833367c68b7f44cff614a1e49','00ff6c4a4e97d94713dd232a60540583112457cf8e44ddc3fa39988a987264cf',159398095);before.append(row)
    with zipfile.ZipFile(io.BytesIO(cold)) as z:
        plan_name='chain/cold/source/examples/hia_bootstrap/cold_plans/original-signed.hiacases'
        original_plan=z.read(plan_name)
        assert pin(original_plan)=={'bytes':1253233,'git_blob':'5c79f82c1d1185e93bda1fda9db7379db5c5fc88','sha256':'64ad2d153e1b6decb9a471fffc3bfd8a5e77c00cf31f42266799f71d5c4d9bd6'}
        sample,origin=first_result(z,m,prefix_module,m.plan(original_plan),'chain/cold/qualification/original-signed/evidence.hiaqj')
    outputs['inputs/sample-result.bin']=save('inputs/sample-result.bin',sample)
    outputs['inputs/original-signed.hiacases']=save('inputs/original-signed.hiacases',original_plan)
    origin['plan_member']=plan_name;origin['complete_original_plan']=pin(original_plan)
    del cold
    construct,row=exact(CONSTRUCT,'262556a3d90c95fbe6824ba20b47125f292078f5',size=116654727);before.append(row)
    with zipfile.ZipFile(io.BytesIO(construct)) as z:
        roots=[('build/bootstrap/hia-independent-subprocess','c6628c3cb45c245c02cfe3d529142cfed7f2c71b','inputs/fast.elf'),('build/bootstrap/hia-cold-process-owner','07d5c2961e0a632056555a67c871adb161a9bb9f','inputs/cold.elf')]
        for name,g,dst in roots:
            raw=z.read(name);assert pin(raw)['git_blob']==g
            outputs[dst]=save(dst,raw,0o400)|dict(original_member=name,complete_member_crc_checked=True)
    del construct
    source=BASE/'reference/tools/generate_hia_cold_qualification_plan.py'
    sr,row=exact(source,'9155e4051ea4f44834e28ef3dcd006c5dd0fa8ab','27d8da85a60748977cc9017eb3ecb78a47cfeb4a39cdd4d23a36d2baea7384ce',4083);before.append(row)
    tree=ast.parse(sr);classes=[n for n in tree.body if isinstance(n,ast.ClassDef) and n.name=='Plan'];assert len(classes)==1
    cls=ast.get_source_segment(sr.decode(),classes[0]);normal=('import struct\nU64=(1<<64)-1\n'+cls+'\n').encode()
    outputs['normal_plan.py']=save('normal_plan.py',normal)
    ns={'struct':struct,'U64':(1<<64)-1};exec(compile(cls,'retained-normal-Plan-class','exec'),ns)
    p=ns['Plan']();original=p.imported('sample')
    for i in range(128):
        handle=p.slice(original);p.drop(handle)
    p.drop(original);packed=p.pack();nodes=m.plan(packed)
    assert len(nodes)==258 and collections.Counter(n['op'] for n in nodes)=={1:1,3:128,11:129}
    assert all(n['payload']==b'' for n in nodes[1:]) and not p.live
    outputs['inputs/finite.hiacases']=save('inputs/finite.hiacases',packed)
    description=(json.dumps(p.describe(),sort_keys=True,indent=2)+'\n').encode()
    outputs['inputs/finite-plan.json']=save('inputs/finite-plan.json',description)
    after=[]
    for row in before:
        raw,new=exact(Path(row['path']),row['pin']['git_blob'],row['pin']['sha256'],row['pin']['bytes']);after.append(new)
    assert before==after
    report=dict(schema='hepta.private-wide-chunks.actual-journal-inputs.v1',source_head='1900c0382b5bd5a4fd4dc6d39f94f0c3a46b17b0',pure_data=True,native_calls=0,originals_before=before,originals_after=after,all_source_bytes_and_captured_physical_identity_unchanged=True,outputs=outputs,result_sample_origin=origin,normal_plan_class_source=pin(cls.encode()),normal_plan_class_full_bytes_retained=True,nodes=258,repetitions=128,operations={'1':1,'3':128,'11':129},target_execution_operations=0,scope='Positive finite import/slice/drop component using actual byte samples; no full cold qualification.',passed=True,wall_ns=time.monotonic_ns()-started)
    data=(json.dumps(report,sort_keys=True,indent=2)+'\n').encode();save('PREPARED_INPUTS.json',data)
    print(json.dumps(dict(passed=True,readback=pin(data),outputs=len(outputs),sample=pin(sample),finite_plan=pin(packed),wall_ns=report['wall_ns'])))

if __name__=='__main__':main()
