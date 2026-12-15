from pathlib import Path
import concurrent.futures,hashlib,json,ssl,urllib.request,time,os,stat,traceback,zipfile
BASE=Path('/tmp/runtime-pr473-audited-original-38b4-v1')
OUT=BASE/'public-readback-v2';OUT.mkdir(exist_ok=False)
INPUT=Path('/workspace/scratch/38b49c2e4241/runtime-38b4/pr473-audited-original-v1/ZIP-PARTS-INPUTS.json')
inp_raw=INPUT.read_bytes();m=json.loads(inp_raw)
COMMIT='e8295b727ee8ae51c0378a13f885bc00c60d9e28'
PREFIX='docs/audit/evidence/runtime-pair-58062c-pr473-38b4/audited/original-zip/artifact/'
ORIGINAL=BASE/'actions-original.zip'
def pin(raw):return dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest(),git_blob=hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest())
def wire(v):return (json.dumps(v,sort_keys=True,indent=2)+'\n').encode()
def physical(st):return dict(dev=st.st_dev,ino=st.st_ino,size=st.st_size,mode=st.st_mode,nlink=st.st_nlink,mtime_ns=st.st_mtime_ns,ctime_ns=st.st_ctime_ns)
started=time.monotonic_ns();deadline=time.monotonic()+600;rows=[];ctx=ssl.create_default_context(cafile='/opt/codex/browser-runtime/acs-proxy-ca-bundle.pem')
h=hashlib.sha256();g=hashlib.sha1(b'blob '+str(m['archive']['bytes']).encode()+b'\0');total=0
result=dict(schema='runtime-pr473-original-artifact-public-stream-readback.v2',commit=COMMIT,artifact_id=16862632152,run_id=49495039081,job_id=152370803705,input_manifest=pin(inp_raw),parts_total=len(m['parts']),archive_expected=m['archive'],native_reexecuted=False,product_reexecuted=False,new_qualification_claimed=False,second_archive_copy_written=False,transport_deadline_seconds=600,max_concurrent_requests=4,prior_readback_failure='public-readback-v1: ENOSPC while creating duplicate ZIP; verified partial removed; original retained')
def fetch(row):
    remaining=deadline-time.monotonic();assert remaining>0,'transport deadline'
    url='https://raw.githubusercontent.com/TrillionniumFoundation/Hepta/'+COMMIT+'/'+PREFIX+row['name']
    with urllib.request.urlopen(url,context=ctx,timeout=min(90,remaining)) as response:raw=response.read(row['bytes']+1)
    assert pin(raw)=={k:row[k] for k in ('bytes','sha256','git_blob')},row['name']
    return raw
try:
    before=ORIGINAL.stat();assert stat.S_ISREG(before.st_mode) and before.st_nlink==1 and before.st_size==m['archive']['bytes']
    result['original_physical_before']=physical(before)
    with ORIGINAL.open('rb') as original,concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
        assert physical(os.fstat(original.fileno()))==physical(before)
        for start in range(0,len(m['parts']),4):
            block=m['parts'][start:start+4];futures=[pool.submit(fetch,row) for row in block]
            for row,future in zip(block,futures):
                raw=future.result(timeout=max(.01,deadline-time.monotonic()))
                assert row['offset']==total and raw==original.read(len(raw)),row['name']+' original byte mismatch'
                h.update(raw);g.update(raw);total+=len(raw);rows.append({k:row[k] for k in ('name','offset','bytes','sha256','git_blob')})
            (OUT/'PROGRESS.json').write_bytes(wire({'parts':len(rows),'bytes':total,'elapsed_ns':time.monotonic_ns()-started}))
        assert original.read(1)==b'' and physical(os.fstat(original.fileno()))==physical(before)
    actual=dict(bytes=total,sha256=h.hexdigest(),git_blob=g.hexdigest());assert actual==m['archive']
    assert physical(ORIGINAL.stat())==physical(before) and INPUT.read_bytes()==inp_raw
    # CRC reads use the byte-identical retained original; no second ZIP is created.
    crc_members=0;expanded=0
    with zipfile.ZipFile(ORIGINAL) as archive:
        for member in archive.infolist():
            if member.is_dir():continue
            with archive.open(member) as stream:
                count=0
                while chunk:=stream.read(1048576):count+=len(chunk)
            assert count==member.file_size
            crc_members+=1;expanded+=count
    assert crc_members==5927 and expanded==672928671
    result.update(passed=True,archive=actual,parts=rows,all_public_part_bytes_sha256_git_matched=True,all_public_bytes_equal_retained_original=True,ordered_full_public_sha256_git_matched=True,retained_original_crc_members=crc_members,retained_original_expanded_bytes=expanded,original_unchanged=True,elapsed_ns=time.monotonic_ns()-started)
    (OUT/'PUBLIC-READBACK.json').write_bytes(wire(result))
    persistent=INPUT.parent/'ZIP-PUBLIC-READBACK-v2.json';persistent.write_bytes(wire(result))
    print(json.dumps({k:v for k,v in result.items() if k!='parts'}))
except BaseException as exc:
    result.update(passed=False,error_type=type(exc).__name__,error=str(exc),parts=rows,bytes_verified=total,elapsed_ns=time.monotonic_ns()-started,traceback=traceback.format_exc())
    (OUT/'FAILED.json').write_bytes(wire(result));print(json.dumps({k:v for k,v in result.items() if k!='parts'}));raise
