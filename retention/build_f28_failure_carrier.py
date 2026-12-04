#!/usr/bin/env python3
import base64, hashlib, json, os, time, zipfile, zlib
from pathlib import Path
START=time.monotonic_ns()
ROOT=Path('/workspace/scratch/a0c846c577cc/f28-original-derivation-failure-v1')
OUT=Path('/tmp/f28-original-derivation-failure-carrier-v1')
def deadline():
    if time.monotonic_ns()-START >= 60_000_000_000: raise TimeoutError('data custody 60 seconds')
def pin(b):
    return {'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest(),'git_blob':hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()}
def stamp(p):
    s=p.stat()
    return [s.st_dev,s.st_ino,s.st_mode,s.st_nlink,s.st_uid,s.st_gid,s.st_size,s.st_mtime_ns,s.st_ctime_ns]
def save(name,b):
    p=OUT/name;p.parent.mkdir(parents=True,exist_ok=True)
    with p.open('xb') as f: f.write(b);f.flush();os.fsync(f.fileno())
    assert p.read_bytes()==b
    return pin(b)
def dump(x): return (json.dumps(x,sort_keys=True,indent=2)+'\n').encode()
OUT.mkdir(exist_ok=False)
names=sorted(p.relative_to(ROOT).as_posix() for p in ROOT.rglob('*') if p.is_file())
before={n:stamp(ROOT/n) for n in names}
inputs={}
for n in names:
    deadline();b=(ROOT/n).read_bytes();inputs[n]=pin(b)
original=(ROOT/'original.zip').read_bytes()
assert len(original)==6050323 and hashlib.sha256(original).hexdigest()=='ad1ebe424eadfb7112990cc9d7f05084ad4e3a4078d583ae51c6d991ba499015'
frozen=json.loads((ROOT/'full-archive-readback.json').read_bytes())
expected={r['path']:r for r in frozen['members']}
assert len(expected)==len(frozen['members'])==222
rows=[]
with zipfile.ZipFile(ROOT/'original.zip') as z:
    infos=z.infolist()
    assert len(infos)==222 and len({i.filename for i in infos})==222
    for info in infos:
        deadline()
        h=hashlib.sha256();g=hashlib.sha1(b'blob '+str(info.file_size).encode()+b'\0');n=0;crc=0
        with z.open(info) as f:
            while True:
                b=f.read(1024*1024)
                if not b: break
                deadline();n+=len(b);h.update(b);g.update(b);crc=zlib.crc32(b,crc)
        row={'path':info.filename,'bytes':n,'sha256':h.hexdigest(),'git_blob':g.hexdigest(),'crc32':crc}
        assert n==info.file_size and crc==info.CRC
        assert row==expected[info.filename], (row,expected[info.filename])
        rows.append(row)
assert sum(r['bytes'] for r in rows)==38474914
for name,p in inputs.items():
    if name.startswith('selected/'):
        e=expected[name[len('selected/'):]]
        assert all(p[k]==e[k] for k in ('bytes','sha256','git_blob'))
parts=[]
for i,off in enumerate(range(0,len(original),480*1024)):
    deadline();b=original[off:off+480*1024];encoded=base64.b64encode(b)+b'\n'
    assert len(encoded)<=700*1024 and base64.b64decode(encoded,validate=False)==b
    name=f'carrier/{i:04d}.b64'
    parts.append({'index':i,'name':name,'offset':off,'raw':pin(b),'encoded':save(name,encoded)})
after={n:stamp(ROOT/n) for n in names}
assert before==after
assert names==sorted(p.relative_to(ROOT).as_posix() for p in ROOT.rglob('*') if p.is_file())
index={'schema':'hepta.f28.original-derivation-failure-whole-zip-carrier.v1','original':pin(original),'original_run':47396555520,'original_job':145263524211,'artifact':15876555106,'raw_block':480*1024,'ascii_limit':700*1024,'parts':parts}
ip=save('carrier-index.json',dump(index))
report={'schema':'hepta.f28.original-derivation-failure-independent-custody-read.v1','status':'PASS_DATA_ONLY_ORIGINAL_FAILURE_RETAINED','native_executed':False,'original_run':47396555520,'original_job':145263524211,'artifact':15876555106,'original':pin(original),'member_count':len(rows),'decoded_bytes':sum(r['bytes'] for r in rows),'all_members_crc_sha_git_exact_root_report':True,'root_report':inputs['full-archive-readback.json'],'all_selected_bytes_match_archive':True,'input_pins':inputs,'source_before':before,'source_after':after,'carrier_index':ip,'part_count':len(parts),'elapsed_ns':time.monotonic_ns()-START,'budget_seconds':60}
rp=save('independent-custody-read.json',dump(report));deadline()
print(json.dumps({'report':rp,'index':ip,'parts':len(parts),'inputs':len(inputs),'elapsed_ns':time.monotonic_ns()-START}),flush=True);deadline()
