#!/usr/bin/env python3
import base64,hashlib,json,os,time,zipfile,zlib
from pathlib import Path
START=time.monotonic_ns()
ROOT=Path('/tmp/f29-original-source-controls-v1')
ROOTS={'source-controls':ROOT,'integration':Path('/workspace/scratch/a0c846c577cc/f29-source-history-integration-v1'),'peer':Path('/workspace/scratch/a0c846c577cc/f29-source-history-independent-review-v1')}
OUT=Path('/tmp/f29-history-source-custody-v1')
def deadline():
    if time.monotonic_ns()-START>=60_000_000_000:raise TimeoutError('data custody 60 seconds')
def pin(b):return {'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest(),'git_blob':hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()}
def stamp(p):
    s=p.stat();return [s.st_dev,s.st_ino,s.st_mode,s.st_nlink,s.st_uid,s.st_gid,s.st_size,s.st_mtime_ns,s.st_ctime_ns]
def namespace():
    return {a+'/'+p.relative_to(root).as_posix():p for a,root in ROOTS.items() for p in sorted(root.rglob('*')) if p.is_file()}
def dump(x):return (json.dumps(x,sort_keys=True,indent=2)+'\n').encode()
def save(n,b):
    p=OUT/n;p.parent.mkdir(parents=True,exist_ok=True)
    with p.open('xb') as f:f.write(b);f.flush();os.fsync(f.fileno())
    assert p.read_bytes()==b;return pin(b)
OUT.mkdir(exist_ok=False)
paths=namespace();before={n:stamp(p) for n,p in paths.items()};input_pins={}
for n,p in paths.items():deadline();input_pins[n]=pin(p.read_bytes())
b=(ROOT/'original.zip').read_bytes()
assert len(b)==4692063 and hashlib.sha256(b).hexdigest()=='40690a5e86eb09a026c7ea5d7fa5a8655a7711bdf484f2c07ea6f5da40acaea6'
ranges=sorted((ROOT/'chunks').glob('*.bin'))
assert len(ranges)==72
offset=0
for p in ranges:
    deadline();raw=p.read_bytes()
    assert int(p.stem)==offset and raw==b[offset:offset+len(raw)]
    offset+=len(raw)
assert offset==len(b)
frozen=json.loads((ROOT/'full-archive-readback.json').read_bytes())
expected={r['path']:r for r in frozen['members']}
assert len(expected)==45
rows=[]
with zipfile.ZipFile(ROOT/'original.zip') as z:
    infos=z.infolist();assert len(infos)==len({i.filename for i in infos})==45
    for info in infos:
        deadline();h=hashlib.sha256();g=hashlib.sha1(b'blob '+str(info.file_size).encode()+b'\0');n=0;crc=0
        with z.open(info) as f:
            while True:
                chunk=f.read(1024*1024)
                if not chunk:break
                deadline();n+=len(chunk);h.update(chunk);g.update(chunk);crc=zlib.crc32(chunk,crc)
        row={'path':info.filename,'bytes':n,'sha256':h.hexdigest(),'git_blob':g.hexdigest()}
        assert n==info.file_size and crc==info.CRC and row==expected[info.filename]
        local=input_pins['source-controls/files/'+info.filename]
        assert all(local[k]==row[k] for k in ('bytes','sha256','git_blob'))
        rows.append({**row,'crc32':crc})
assert sum(x['bytes'] for x in rows)==10499682
parts=[]
for i,off in enumerate(range(0,len(b),480*1024)):
    deadline();raw=b[off:off+480*1024];enc=base64.b64encode(raw)+b'\n'
    assert len(enc)<=700*1024 and base64.b64decode(enc)==raw
    n=f'carrier/{i:04d}.b64';parts.append({'index':i,'name':n,'offset':off,'raw':pin(raw),'encoded':save(n,enc)})
after={n:stamp(p) for n,p in paths.items()}
assert before==after and set(paths)==set(namespace())
idx={'schema':'hepta.f29.original-source-controls-whole-zip-carrier.v1','original':pin(b),'raw_block':480*1024,'ascii_limit':700*1024,'parts':parts,'original_ranges':72,'original_control_status':'SOURCE_CONTROLS_FAILED','all_45_decoded_members_reconstructable':True}
ip=save('carrier-index.json',dump(idx))
actual=json.loads((ROOT/'files/actual/report.json').read_bytes())
assert actual['status']=='SOURCE_CONTROLS_FAILED' and actual['native_executed'] is False and actual['whole_derivation_gate_qualified'] is False
rep={'schema':'hepta.f29.original-source-controls-independent-custody.v1','status':'PASS_DATA_READ_ORIGINAL_SOURCE_CONTROLS_FAILED_RETAINED','original':pin(b),'original_ranges_full_reconstruction':72,'all_45_members_crc_sha_git_and_local_bytes_match':True,'member_count':45,'decoded_bytes':10499682,'original_control_outcome':frozen['original_control_outcome'],'root_readback':pin((ROOT/'full-archive-readback.json').read_bytes()),'original_actual_report':pin((ROOT/'files/actual/report.json').read_bytes()),'input_pins':input_pins,'before':before,'after':after,'members':rows,'carrier_index':ip,'part_count':len(parts),'budget_seconds':60,'elapsed_ns':time.monotonic_ns()-START,'native_executed':False}
rp=save('independent-custody-read.json',dump(rep));deadline()
print(json.dumps({'report':rp,'index':ip,'parts':len(parts),'inputs':len(paths),'elapsed_ns':time.monotonic_ns()-START}),flush=True);deadline()
