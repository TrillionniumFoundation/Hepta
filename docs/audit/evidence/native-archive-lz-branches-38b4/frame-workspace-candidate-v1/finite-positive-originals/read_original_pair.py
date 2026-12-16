"""Independent stdlib-only readback of the six completed ordinary calls."""
from pathlib import Path
import collections,hashlib,json,os,stat,struct,time,zipfile
R=Path(__file__).resolve().parent
U64=(1<<64)-1

def pin(b):return dict(bytes=len(b),sha256=hashlib.sha256(b).hexdigest(),git_blob=hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest())
def read(p):return p.read_bytes()
def js(p):return json.loads(read(p))
def q(b,a=0):return struct.unpack_from('<Q',b,a)[0]
def require(raw,want):assert all(pin(raw)[k]==want[k] for k in ('bytes','sha256','git_blob'))

def physical(p):
    s=p.lstat();assert stat.S_ISREG(s.st_mode) and s.st_nlink==1
    return [s.st_dev,s.st_ino,s.st_mode,s.st_nlink,s.st_uid,s.st_gid,s.st_size,s.st_mtime_ns,s.st_ctime_ns]

def check_snapshot(snapshot):
    assert not snapshot['errors']
    for name,row in snapshot['files'].items():
        p=Path(name);assert physical(p)==row['physical'];require(read(p),row)
        assert stat.S_IMODE(p.stat().st_mode)==row['mode']
        for parent,expected in row['parents'].items():
            s=Path(parent).lstat();assert [s.st_dev,s.st_ino,s.st_mode,s.st_uid,s.st_gid]==expected

def fingerprint(raw):
    value=14695981039346656037;at=0
    while at+8<=len(raw):value=((value^q(raw,at))*1099511628211)&U64;at+=8
    for byte in raw[at:]:value=((value^byte)*1099511628211)&U64
    return value

def decode(raw):
    assert 33<=len(raw)<=65536 and raw[:8] in (b'HIAQAZ01',b'HIAQAZ02')
    size,n,mode=struct.unpack_from('<3Q',raw,8);assert 1<=size<=65504 and n==len(raw)-32 and mode<=2
    if mode==0:assert n==size;return raw[32:]
    out=bytearray();at=32
    if mode==1:
        while at<len(raw):
            assert len(raw)-at>=8;token=q(raw,at);at+=8;count=token>>1;assert count>0
            if token&1:
                assert len(raw)-at>=8 and count<=(size-len(out))//8
                out.extend(raw[at:at+8]*count);at+=8
            else:
                assert count<=len(raw)-at and count<=size-len(out)
                out.extend(raw[at:at+count]);at+=count
    else:
        assert raw[:8]==b'HIAQAZ02'
        while at<len(raw):
            assert len(raw)-at>=3;kind=raw[at];count=int.from_bytes(raw[at+1:at+3],'little');at+=3
            assert count>0 and count<=size-len(out)
            if kind==0:
                assert count<=len(raw)-at;out.extend(raw[at:at+count]);at+=count
            else:
                assert kind==1 and count>=8 and len(raw)-at>=2
                distance=int.from_bytes(raw[at:at+2],'little');at+=2;assert 0<distance<=len(out)
                for _ in range(count):out.append(out[-distance])
    assert at==len(raw) and len(out)==size
    return bytes(out)

def parse_plan(plan):
    assert plan[:8]==b'HIAQPL01' and struct.unpack_from('<3Q',plan,8)==(258,0,0)
    at=32;nodes=[]
    for i in range(258):
        assert len(plan)-at>=32;op,target,argc,size=struct.unpack_from('<4Q',plan,at);at+=32
        assert argc<=128 and size<=1048576 and argc*8+size<=len(plan)-at
        body=plan[at:at+argc*8+size];args=list(struct.unpack_from('<'+'Q'*argc,body));payload=body[argc*8:];at+=len(body)
        expected=(1,1,[],b'sample') if i==0 else (11,0,[1],b'') if i==257 else (3,2,[1,0,U64],b'') if i%2 else (11,0,[2],b'')
        assert (op,target,args,payload)==expected
        nodes.append((op,target,argc,size,body))
    assert at==len(plan)==12398
    return nodes

def logical_segments(nodes,sample):
    for i,(op,target,argc,size,body) in enumerate(nodes):
        value=sample if op in (1,3) else b''
        yield b'HIAQJL01'+struct.pack('<7Q',i,op,target,argc,size,len(value),0)
        yield body
        yield value

def compare(raw,nodes,sample):
    expected=iter(logical_segments(nodes,sample));part=b'';cursor=0;total=0;digest=hashlib.sha256()
    cache=[None]*8192;original_chunks={};at=0;count=0;backrefs=0;modes=collections.Counter();largest=0
    def next_nonempty():
        nonlocal part,cursor
        while cursor==len(part):part=next(expected);cursor=0
    while at<len(raw):
        assert len(raw)-at>=32;signature=raw[at:at+8];size,payload,mode=struct.unpack_from('<3Q',raw,at+8)
        assert 1<=size<=65504;largest=max(largest,size)
        if signature==b'HIAQAZ03':
            assert mode==3 and payload==8 and len(raw)-at>=40
            previous=q(raw,at+32);assert previous<at and at-previous>=64 and previous in original_chunks
            body,decoded,fp=original_chunks[previous]
            assert len(body)<=at-previous and raw[previous:previous+len(body)]==body
            assert cache[fp&8191]==previous and len(body)>=64 and len(decoded)==size
            advance=40;backrefs+=1
        else:
            assert signature in (b'HIAQAZ01',b'HIAQAZ02') and 1<=payload<=65504
            advance=32+payload;assert advance<=len(raw)-at
            body=raw[at:at+advance];decoded=decode(body);assert len(decoded)==size
            if len(body)>=64:
                fp=fingerprint(body);cache[fp&8191]=at;original_chunks[at]=(body,decoded,fp)
        offset=0
        while offset<len(decoded):
            next_nonempty();n=min(len(decoded)-offset,len(part)-cursor)
            assert decoded[offset:offset+n]==part[cursor:cursor+n],('independent complete logical byte mismatch',total)
            digest.update(decoded[offset:offset+n]);offset+=n;cursor+=n;total+=n
        at+=advance;count+=1;modes[mode]+=1
    assert at==len(raw) and total==129*len(sample)+20622
    try:next_nonempty()
    except StopIteration:pass
    else:raise AssertionError('expected logical bytes remain')
    return dict(logical_bytes=total,logical_sha256=digest.hexdigest(),physical_bytes_consumed=at,physical_chunks=count,backreferences=backrefs,chunk_modes=dict(modes),largest_raw_chunk=largest,logical_record_count=258)

def main():
    started=time.monotonic_ns();outer=js(R/'attempt001/RESULT.json');phase=js(R/'attempt001/phase/RESULT.json');owner=js(R/'attempt001/owner.json');request=js(R/'attempt001/owner.json.request.json');config=js(R/'INPUTS.json')
    assert outer['status']==phase['status']=='FINITE_JOURNAL_PAIR_PASS' and len(phase['calls'])==6 and len(phase['pairs'])==3
    assert outer['inputs_before']==outer['inputs_after'] and phase['inputs_before']==phase['inputs_after']
    check_snapshot(outer['inputs_after']);check_snapshot(phase['inputs_after'])
    returned=outer['owner']
    assert returned==owner|{'supervisor_returncode':0,'receipt_sha256':hashlib.sha256(read(R/'attempt001/owner.json')).hexdigest()}
    assert owner['status']=='OWNED_PROCESS_COMPLETED' and owner['returncode']==0 and not owner['timed_out']
    assert owner['qualification_seconds']==180 and owner['cleanup_seconds']==3 and owner['cleanup']['complete'] and owner['cleanup']['observed_echild'] and not owner['cleanup']['remaining_direct_children']
    assert request['deadline_ns']-request['started_ns']==180_000_000_000 and request['qualification_seconds']==180 and request['cleanup_seconds']==3
    assert hashlib.sha256(read(R/'attempt001/owner.json.request.json')).hexdigest()==owner['request_sha256']
    inputs={k:read(Path(v['path'])) for k,v in config['inputs'].items()}
    for k,v in config['inputs'].items():require(inputs[k],v)
    for n,p in config['sources'].items():require(read(R/n),p)
    plan=inputs['plan'];nodes=parse_plan(plan);checks=[]
    for i,row in enumerate(phase['calls']):
        group=('policy','hia','result')[i//2];variant=('original','candidate')[i%2];label='%02d-%s-%s'%(i+1,group,variant);folder=R/'attempt001/phase/calls'/label
        assert row['label']==label and row['returncode']==0 and row['root_reaped'] and not row['timed_out'] and not row['group_present_after_cleanup'] and not row['observation_errors']
        original=js(folder/'RESULT.json');assert original=={k:v for k,v in row.items() if k!='logical_comparison'}
        assert row['image_before']==row['image_after'];require(inputs[variant+'_driver'],row['image_before'])
        streams={n:read(folder/n) for n in ('stdin.bin','stdout.bin','stderr.bin','evidence.hiaqj')}
        for n,b in streams.items():require(b,row[n]);assert physical(folder/n)==row[n+'_observed']['physical']
        wire=streams['stdin.bin'];assert len(wire)==704
        words=list(struct.unpack_from('<11Q',wire));assert words==row['request_words']
        assert words[:3]==[int.from_bytes(b'HIAQDR01','little'),owner['qualification_pid'],request['deadline_ns']] and words[8:]==[3,len(plan),258]
        assert wire[88:120]==hashlib.sha256(plan).digest() and wire[120:128]==bytes(8)
        sample=inputs['sample_'+group]
        for j,(name,b) in enumerate((('fast',inputs['fast']),('cold',inputs['cold']),('sample',sample))):
            at=128+j*192;fd,size,length,reserved=struct.unpack_from('<4Q',wire,at)
            assert (size,length,reserved)==(len(b),len(name),0) and fd==row['imports'][j]['fd'] and row['imports'][j]['seals']==15
            assert wire[at+32:at+64]==hashlib.sha256(b).digest() and wire[at+64:at+192]==name.encode().ljust(128,b'\0')
            require(b,row['imports'][j]['source'])
        assert words[4:6]==[row['imports'][0]['fd'],row['imports'][1]['fd']]
        receipt=streams['stdout.bin'];journal=streams['evidence.hiaqj'];assert not streams['stderr.bin'] and len(receipt)==64
        assert receipt[:8]==b'HIAQOK01' and struct.unpack_from('<3Q',receipt,8)==(258,len(plan),len(journal)) and receipt[32:]==hashlib.sha256(journal).digest()
        actual=compare(journal,nodes,sample);reported=row['logical_comparison']
        for k,v in actual.items():assert reported[k]==({str(a):b for a,b in v.items()} if k=='chunk_modes' else v)
        assert js(folder/'LOGICAL_COMPARISON.json')==reported
        checks.append(dict(label=label,receipt=pin(receipt),journal=pin(journal),independent_logical_comparison=actual,native_elapsed_ns=row['native_elapsed_ns']))
    for i in (0,2,4):
        assert checks[i]['independent_logical_comparison']['logical_sha256']==checks[i+1]['independent_logical_comparison']['logical_sha256']
        for name in ('evidence.hiaqj','stdout.bin'):
            assert read(R/'attempt001/phase/calls'/checks[i]['label']/name)==read(R/'attempt001/phase/calls'/checks[i+1]['label']/name)
    members=[];capsule=R/'JOURNAL_PAIR_ORIGINALS.zip'
    for p in sorted(R.rglob('*')):
        if not p.is_file() or p.relative_to(R).parts[0]=='retained' or p.name=='SOURCE_INPUTS.zip':continue
        assert not p.is_symlink() and p.name not in ('JOURNAL_PAIR_READBACK.json','JOURNAL_PAIR_ORIGINALS.zip')
        raw=read(p);members.append(dict(path=p.relative_to(R).as_posix(),mode=stat.S_IMODE(p.stat().st_mode),archive_mode=p.stat().st_mode,**pin(raw)))
    with zipfile.ZipFile(capsule,'x',compression=zipfile.ZIP_DEFLATED,compresslevel=6) as z:
        for x in members:
            zi=zipfile.ZipInfo(x['path']);zi.create_system=3;zi.external_attr=x['archive_mode']<<16;zi.compress_type=zipfile.ZIP_DEFLATED
            raw=read(R/x['path']);require(raw,x);z.writestr(zi,raw)
    with zipfile.ZipFile(capsule) as z:
        assert len(z.infolist())==len(members)
        for row in members:
            raw=z.read(row['path']);require(raw,row);assert z.getinfo(row['path']).external_attr>>16==row['archive_mode']
    check_snapshot(outer['inputs_after']);check_snapshot(phase['inputs_after'])
    report=dict(schema='hepta.private-frame-workspace.journal-complete-original-readback.v1',status='COMPLETE_ORIGINAL_READBACK_PASS',pure_stdlib_data_reader=True,product_imports=0,repeated_native_calls=0,
        actual_normal_driver_calls=6,target_programs_executed=False,installed_entry_executed=False,whole_cold_qualified=False,statistical_speedup_claimed=False,
        source_head=config['source_head'],source_tree=config['source_tree'],all_complete_frozen_physical_and_byte_maps_checked=True,original_owner_180_plus_3_cleanup_checked=True,
        all_six_full704_requests_and64_receipts_checked=True,independent_rle_lz_backreference_decode=True,all_258_record_bytes_compared_per_journal=True,
        budget_equivalence_claimed=False,default_flag=False,all_three_physical_journals_and_full_receipts_byte_equal=True,retained_transport_inputs_excluded_from_new_capsule=True,
        mixed_component_timings=phase['pairs'],checks=checks,capsule=pin(read(capsule)),member_count=len(members),expanded_bytes=sum(x['bytes'] for x in members),members=members,seconds=(time.monotonic_ns()-started)/1e9)
    raw=(json.dumps(report,sort_keys=True,indent=2)+'\n').encode()
    with (R/'JOURNAL_PAIR_READBACK.json').open('xb') as f:f.write(raw)
    print(json.dumps(dict(status=report['status'],capsule=report['capsule'],members=len(members),expanded=report['expanded_bytes'],result=pin(raw),seconds=report['seconds'])))

if __name__=='__main__':main()
