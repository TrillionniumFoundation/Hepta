"""Compare every tracked textual assembly, preserving source identity and explicit modes."""
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256,sha1
from pathlib import Path
import json
import subprocess
import sys
import tempfile

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
BASE=ROOT/'examples/hia_selfhost_capacity'
HEAD='eb126aa1b68c81116abab1caa94156b744626291'
X86='a4d8a66057e9660690d5251ab71c8753740bb35700898c1cac3d127a7376d3cb'
ARM='c12249539353ba935455b728b2e0155fff3e0acd2177cab8c71ad832e3faed95'
UNIT='94ca8294f24db8388752ce6726b11efc219a510de6c9694ecf0cb3de5b38b4a8'
QEMU='73cc2584f119f9e74c85c0a8549dbb6fd104ae3897a06a7500797f9e5b4d0943'
SELECTOR='bd02cb0de4024846b51bfa5511a068c7742fe7317c3511ccf3279a49711dd815'
PRIVATE=b'local-elf\n'


def pin(data):
    return sha256(data).hexdigest()


def need(ok,what):
    if not ok:
        raise ValueError(what)


def files_at(head):
    listed=subprocess.check_output(['git','ls-tree','-r','-z',head,'--'],cwd=ROOT).decode().split('\0')[:-1]
    files={}
    for line in listed:
        info,path=line.split('\t',1)
        if path.endswith('.hepta'):
            mode,kind,oid=info.split()
            raw=(ROOT/path).read_bytes()
            need(mode in ('100644','100755') and kind=='blob' and not (ROOT/path).is_symlink() and
                 sha1(b'blob %d\0'%len(raw)+raw,usedforsecurity=False).hexdigest()==oid,path)
            files[path]=raw
    return len(listed),files


def emit(cmd,data,tmp):
    p=subprocess.run(cmd,cwd=tmp,input=data,capture_output=True,timeout=90,env={'PATH':''})
    need(not p.stderr and p.returncode in (0,2,3) and bool(p.stdout)==(p.returncode==0),
         str(cmd[-1])+' status '+str(p.returncode))
    return p.returncode,p.stdout


def identity(data):
    if not data:
        return ['refused',0,None]
    mode='flat'
    if data.startswith(b'\x7fELF'):
        need(data[4:7]==b'\2\1\1','ELF64')
        mode={1:'object',2:'executable',3:'dynamic'}[int.from_bytes(data[16:18],'little')]
    return [mode,len(data),pin(data)]


def run(qemu,arm,prior,x86,selector):
    def check():
        for name,digest in [(qemu,QEMU),(arm,ARM),(prior,UNIT),(x86,X86),(selector,SELECTOR)]:
            need(pin(name.read_bytes())==digest,name.name)
    check()
    total,files=files_at(HEAD)
    sources={k:v for k,v in files.items() if not v.lstrip().startswith(b'{')}
    need((len(files),len(sources))==(536,480),'snapshot')
    def load(name):
        return json.loads((BASE/name).read_bytes())
    products={r['name']:r['products'] for r in load('residual/audit.json')['rows']}
    exports={r['name']:r for r in load('exports/execution.json')['rows']}
    loans={p['stem']:p for p in load('borrowed/plans.json')}
    roles={}
    for line in (HERE.parent/'hia_wide_direct/native.list').read_text().splitlines():
        name,abi,src,flat,elf=line.split()
        if abi=='HBR1':
            roles['examples/hia_bootstrap/'+name+'.hepta']=(src,flat,elf)

    def one(path):
        raw=sources[path]
        exe=raw.splitlines()[0].endswith(b' selfhost_exec')
        with tempfile.TemporaryDirectory() as tmp:
            def on_arm(data,tool=arm):
                return emit([qemu,tool],data,tmp)
            def on_x(data):
                return emit([x86],data,tmp)
            default_x,x=on_x(raw)
            default_a,a=on_arm(raw)
            row=dict(path=path,source=pin(raw),explicit=exe,default_x=default_x,default_arm=default_a)
            xmode='raw'
            xs=[x]
            if default_x:
                xs=[]
                if path in roles:
                    xmode='HBR1'
                    src,flat,elf=roles[path]
                    need(pin(raw)==src,path)
                    for tag,expected in ((b'F',flat),(b'O',elf)):
                        code,packet=emit([selector],tag+raw,tmp)
                        status,x=on_x(packet)
                        need(not code and not status and pin(x)==expected,path)
                        xs.append(x)
                elif path in exports:
                    xmode='export'
                    plan,=products[path]
                    packet=('exports('+','.join(plan['exports'])+')\n').encode()+raw
                    status,x=on_x(packet)
                    need(not status and pin(packet)==exports[path]['wire'] and pin(x)==exports[path]['sha256'],path)
                    xs.append(x)
                elif path in products:
                    xmode='borrowed'
                    for plan in products[path]:
                        loan=loans[plan['stem']]
                        status,x=on_x((loan['mode']+'('+loan['entry']+')\n').encode()+raw)
                        need(not status and pin(x)==loan['sha256'],path)
                        xs.append(x)
                else:
                    xmode='refused'
            private=False
            if default_a:
                code,a=on_arm(PRIVATE+raw)
                if not code:
                    private=True
                    need(not exe and (code,a)==on_arm(raw,prior),'private mode '+path)
            if a:
                need(a[:4]==b'\x7fELF' and a[18:20]==b'\xb7\x00' and
                     (not private or identity(a)[0]=='object') and (not exe or identity(a)[0]=='executable'),path)
            need(not any(Path(tmp).iterdir()),path)
            return dict(row,x_mode=xmode,x=[identity(x) for x in xs],arm_mode='local' if private else
                        ('raw' if a else 'refused'),arm=identity(a))

    rows=[]
    with ThreadPoolExecutor(max_workers=2) as pool:
        for j,r in enumerate(pool.map(one,sorted(sources))):
            rows.append(r)
            if j%50==0 or r['arm_mode']=='refused' or not r['x']:
                print(j,r['path'],r['arm_mode'],r['x_mode'],file=sys.stderr,flush=True)
    check()
    def both(r):
        return bool(r['x'] and r['arm_mode']!='refused')
    return dict(schema='hia.experimental.driver-dispatch.v1',head=HEAD,tracked=total,hia=len(files),
                assembly=len(rows),json_separate=len(files)-len(rows),driver=pin(Path(__file__).read_bytes()),
                tools=dict(arm=ARM,prior=UNIT,x86=X86,qemu=QEMU,selector=SELECTOR),
                arm=Counter(r['arm_mode'] for r in rows),x86=Counter(r['x_mode'] for r in rows),
                x86_formats=Counter(x[0] for r in rows for x in r['x']),
                arm_formats=Counter(r['arm'][0] for r in rows),
                both=sum(both(r) for r in rows),both_raw=sum(not r['default_x'] and not r['default_arm'] for r in rows),
                explicit=sum(r['explicit'] for r in rows),
                explicit_both=sum(r['explicit'] and both(r) for r in rows),
                missing=[r for r in rows if not both(r)],routed=[r for r in rows if r['default_arm'] or r['default_x']],
                records=pin(json.dumps(rows,sort_keys=True,separators=(',',':')).encode()),
                outputs_executed=False,all_abis_verified=False,physical_device=False)


if __name__=='__main__':
    print(json.dumps(run(*(Path(p).resolve(strict=True) for p in sys.argv[1:])),sort_keys=True,indent=2))
