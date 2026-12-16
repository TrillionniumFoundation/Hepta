"""Read immutable public Git payloads; execute no project or product code."""
from pathlib import Path
import hashlib
import json
import subprocess
import time

ROOT = Path(__file__).resolve().parent
PLAN = json.loads((ROOT/'PUBLIC_PLAN.json').read_bytes())

def git(*args):
    return subprocess.check_output(['git','-c','credential.helper=',
        '-c','http.sslVerify=true','-c','http.sslCAInfo=/opt/codex/browser-runtime/acs-proxy-ca-bundle.pem',
        '--git-dir='+PLAN['git_dir'],*args])

def pin(raw):
    return dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest(),
                git_blob=hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest())

def encoded(v):
    return (json.dumps(v,sort_keys=True,indent=2)+'\n').encode()

def tree_hash(rows):
    root={}
    for row in rows:
        at=root
        pieces=row['path'].split('/')
        for part in pieces[:-1]: at=at.setdefault(part,{})
        assert pieces[-1] not in at
        at[pieces[-1]]=(row['mode'],row['git_blob'])
    def visit(node):
        items=[]
        for name,v in node.items():
            if isinstance(v,dict): mode,digest,key='40000',visit(v),name.encode()+b'/'
            else: mode,digest=v;key=name.encode()
            items.append((key,mode.encode()+b' '+name.encode()+b'\0'+bytes.fromhex(digest)))
        raw=b''.join(v for _,v in sorted(items))
        return hashlib.sha1(b'tree '+str(len(raw)).encode()+b'\0'+raw).hexdigest()
    return visit(root)

started=time.monotonic_ns()
commit=PLAN['commit']
assert git('rev-parse',commit+'^{tree}').decode().strip()==PLAN['tree']
old={r['path']:dict(path=r['path'],mode=r['mode'],bytes=r['size'],git_blob=r['sha'])
     for r in PLAN['prior_tree']['tree'] if r['type']=='blob'}
expected=dict(old)
for row in PLAN['files']:
    assert row['path'] not in expected
    expected[row['path']]={k:row[k] for k in ('path','mode','bytes','git_blob')}
rows=[]
for line in git('ls-tree','-rz','-l',commit).split(b'\0'):
    if not line: continue
    header,name=line.split(b'\t',1)
    mode,typ,blob,size=header.decode().split()
    assert typ=='blob'
    row=dict(path=name.decode(),mode=mode,git_blob=blob,bytes=int(size))
    rows.append(row)
assert {r['path']:r for r in rows}==expected
assert tree_hash(rows)==PLAN['tree']
verified=[]
parts=[]
for row in PLAN['files']:
    raw=git('show',commit+':'+row['path'])
    actual=pin(raw)
    for k in ('bytes','sha256','git_blob'):
        if k in row: assert actual[k]==row[k],(row['path'],k)
    verified.append(dict(path=row['path'],mode=row['mode'],**actual))
    if '/artifact/ORIGINAL.zip.part' in row['path']:
        parts.append((row['offset'],raw,row))
parts.sort(key=lambda t:t[0])
sha=hashlib.sha256()
gitsha=hashlib.sha1(b'blob 111495575\0')
offset=0
with Path(PLAN['original']).open('rb') as stream:
    for at,raw,row in parts:
        assert at==offset
        assert stream.read(len(raw))==raw
        sha.update(raw);gitsha.update(raw);offset+=len(raw)
    assert stream.read(1)==b''
assert len(parts)==36 and offset==111495575
assert sha.hexdigest()=='4a30feab898b3b38bd45d228c84d85fc8ebd0c3c7331c533ce96219f2a29eb8a'
assert gitsha.hexdigest()=='bc2adca859ca28cfd5a6b6d2a34a53b2340d65e8'
result=dict(schema='hepta.audit.construct-export-public-readback.v1',status='PASS',
    commit=commit,tree=PLAN['tree'],tree_files=len(rows),tree_bytes=sum(x['bytes'] for x in rows),
    unchanged_prior_files=len(old),new_files=len(verified),all_new_public_bytes_read_back=True,
    all_prior_modes_bytes_git_unchanged=True,whole_merkle_exact=True,
    original_archive=dict(bytes=offset,sha256=sha.hexdigest(),git_blob=gitsha.hexdigest(),parts=len(parts)),
    entire_public_archive_equal_to_original_download=True,
    product_executed=False,product_imported=False,whole_cold_qualified=False,
    elapsed_ns=time.monotonic_ns()-started,files=verified)
(ROOT/'PUBLIC_READBACK.json').write_bytes(encoded(result))
part_result=dict(schema='hepta.audit.construct-export-public-parts.v1',complete=True,
    commit=commit,prefix=PLAN['prefix'],archive=result['original_archive'],
    parts=[{k:row[k] for k in ('path','offset','bytes','sha256','git_blob')} for _,_,row in parts],
    full_public_bytes_readback=True,original_member_readback='PASS',
    product_executed=False,whole_cold_qualified=False)
(ROOT/'PARTS_PUBLIC.json').write_bytes(encoded(part_result))
print(json.dumps({k:v for k,v in result.items() if k!='files'}))
