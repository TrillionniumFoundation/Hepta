"""Compile only reviewed, versioned selfhost_exec programs and record both independent images."""
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import json
import sys
import tempfile

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from replay import HEAD,ROOT,files_at,need,emit,pin,identity,X86,ARM,QEMU
sys.path.insert(0,str(ROOT))
from hepta.hia_agent_assembly import assemble_program


def run(qemu,arm,x86,out):
    def check():
        for p,d in [(qemu,QEMU),(arm,ARM),(x86,X86)]:
            need(pin(p.read_bytes())==d,p.name)
    check()
    _,files=files_at(HEAD)
    sources={k:v for k,v in files.items() if v.splitlines()[0].endswith(b' selfhost_exec')}
    need(len(sources)==109,'execution profile')
    out.mkdir(mode=0o700)
    def build(pair):
        n,path=pair
        src=sources[path]
        core=assemble_program(src)
        doc=core.as_dict()
        need(doc['module']=='selfhost_exec' and not doc.get('exports'),path)
        rec=dict(path=path,sha256=pin(src),core=pin(json.dumps(doc,sort_keys=True,separators=(',',':')).encode()))
        with tempfile.TemporaryDirectory() as tmp:
            for name,cmd,kind in [('arm',[qemu,arm],183),('x86',[x86],62)]:
                code,raw=emit(cmd,src,tmp)
                need(not code and identity(raw)[0]=='executable' and int.from_bytes(raw[18:20],'little')==kind,path)
                label=str(n)+'-'+name
                (out/label).write_bytes(raw)
                rec[name]=dict(file=label,bytes=len(raw),sha256=pin(raw))
            need(not list(Path(tmp).iterdir()),path)
        return rec
    rows=[]
    with ThreadPoolExecutor(max_workers=2) as pool:
        for i,entry in enumerate(pool.map(build,enumerate(sorted(sources)))):
            if i%10==0:
                print(i,entry['path'],file=sys.stderr,flush=True)
            rows.append(entry)
    check()
    return dict(schema='hia.experimental.explicit-elf.v1',head=HEAD,arm=ARM,x86=X86,qemu=QEMU,
                sources=len(rows),images=2*len(rows),builder=pin(Path(__file__).read_bytes()),
                rows=rows,programs_executed=False)


if __name__=='__main__':
    print(json.dumps(run(*(Path(p).resolve() for p in sys.argv[1:])),sort_keys=True,indent=2))
