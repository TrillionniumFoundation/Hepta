"""Replay every tracked textual HIA assembly at one commit on both development tools."""
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha1,sha256
import json
from pathlib import Path
import subprocess
import sys
import tempfile

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
HEAD='cfbcea61d2344a321d2c922e2b616e7eacb065ac'
PREVIOUS='194bf4977edd99aff2b50a2b9b617811d75ff88eba53bc13a864babb69edb6b2'
PAIR='3b48d4bf2730051aded4bee697a99da71f43dabd3d1f82e734a5fdb273533c27'
TUPLES='f5f2049d94439e6f6a6d60358bd9b1fce4195705a3b58df893fa839b450e2ece'
EMU='73cc2584f119f9e74c85c0a8549dbb6fd104ae3897a06a7500797f9e5b4d0943'
ADDED={
    'examples/hia_selfhost_capacity/author.hepta':'b5abd7f32b9e913ef62841b0875f12f13dd37ca21ef1dbde53abf5790b9bf767',
    'experiments/hia_multi_leaf/native/link.hepta':'a059d089f50ff0c25ae634b4a3b1d84875b104a15e536636893df7a61a01535c',
    'experiments/hia_multi_leaf/native/object.hepta':'11037fa3a446cadae8ad311c96b2f98c49b2817ac17063fde75436945442d5ba',
}


def pin(data):
    return sha256(data).hexdigest()


def need(ok,label):
    if not ok:
        raise ValueError(label)


def run(tuples,export,pair,qemu):
    def check_tools():
        for file,expected in ((tuples,TUPLES),(export,PREVIOUS),(pair,PAIR),(qemu,EMU)):
            need(pin(file.read_bytes())==expected,'tool '+file.name)
    check_tools()
    listed=subprocess.check_output(['git','ls-tree','-r','-z',HEAD,'--'],cwd=ROOT).decode().split('\0')[:-1]
    files={}
    for row in listed:
        info,path=row.split('\t',1)
        if path.endswith('.hepta'):
            mode,kind,oid=info.split()
            data=(ROOT/path).read_bytes()
            need(mode in ('100644','100755') and kind=='blob' and not (ROOT/path).is_symlink() and
                 sha1(b'blob %d\0'%len(data)+data,usedforsecurity=False).hexdigest()==oid,path)
            files[path]=data
    inputs={k:v for k,v in files.items() if not v.lstrip().startswith(b'{')}
    need(len(files)==533 and len(inputs)==477,'tracked scope')
    def one(path):
        raw=inputs[path]
        with tempfile.TemporaryDirectory() as tmp:
            def emit(*cmd):
                p=subprocess.run(cmd,input=raw,env={'PATH':''},cwd=tmp,capture_output=True,timeout=90)
                need(not p.stderr and p.returncode in (0,2,3) and bool(p.stdout)==(p.returncode==0),path)
                return p.returncode,p.stdout
            x=emit(tuples)
            prior=emit(qemu,export)
            arm=emit(qemu,pair)
            if path in ADDED:
                need(prior==(2,b'') and arm[0]==0 and pin(arm[1])==ADDED[path],path)
            else:
                need(arm==prior,'changed '+path)
            need(not list(Path(tmp).iterdir()),'unexpected outputs')
            def identity(item):
                status,data=item
                return [status,len(data),pin(data)]
            mode='refused'
            if arm[0]==0:
                need(arm[1][:4]==b'\x7fELF' and arm[1][18:20]==b'\xb7\0','ELF machine')
                mode={1:'object',2:'executable'}[int.from_bytes(arm[1][16:18],'little')]
            return dict(path=path,source=pin(raw),x86=identity(x),arm64=identity(arm),previous=identity(prior),
                        mode=mode,explicit=raw.splitlines()[0].endswith(b' selfhost_exec'))
    rows=[]
    with ThreadPoolExecutor(max_workers=2) as pool:
        for j,item in enumerate(pool.map(one,sorted(inputs))):
            if j%50==0:
                print(j,file=sys.stderr,flush=True)
            rows.append(item)
    check_tools()
    counts=Counter(r['mode'] for r in rows)
    def failures(target):
        return [r['path'] for r in rows if r[target][0]]
    return dict(schema='hia.experimental.combined-replay.v1',head=HEAD,all_paths=len(listed),
                hia_paths=len(files),assembly=len(rows),json_separate=len(files)-len(rows),
                x86=TUPLES,arm64=PAIR,emulator=EMU,previous=PREVIOUS,
                arm64_modes=counts,x86_output=sum(not r['x86'][0] for r in rows),
                previous_refused=failures('previous'),x86_refused=failures('x86'),arm64_refused=failures('arm64'),
                explicit=sum(r['explicit'] for r in rows),both=sum(not r['x86'][0] and not r['arm64'][0] for r in rows),
                explicit_both=sum(r['explicit'] and not r['x86'][0] and not r['arm64'][0] for r in rows),
                input_count_by_command=len(rows),driver=pin(Path(__file__).read_bytes()),
                unchanged_arm64=len(rows)-len(ADDED),changed=ADDED,
                rows=pin(json.dumps(rows,sort_keys=True,separators=(',',':')).encode()),
                corpus_outputs_executed=False,all_abis_verified=False,physical_android=False)


if __name__=='__main__':
    print(json.dumps(run(*(Path(p).resolve(strict=True) for p in sys.argv[1:])),sort_keys=True,indent=2))
