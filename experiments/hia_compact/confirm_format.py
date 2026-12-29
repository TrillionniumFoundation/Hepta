"""Native v2 emission with independent Core round trips. No user code is run."""
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import json
import sys
import zlib
from tempfile import TemporaryDirectory

HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE),str(HERE.parent/'hia_a64_driver'),str(HERE.parent/'hia_a64_status')]
from canonical import ROOT,asm,files_at,REF,need,pin
from replay import X86,QEMU,emit
from confirm import STATUS
from execute import fixed

SOURCE='0d0d644ae3e29d5c6c25af34893ae43f0ec8ccf3575bb56b8423d4252472f87e'
CORE='98defa2afef1bf4f78f2ab4caa37a86cfb9709b5e82a98543af0bd3dd418a40a'
NATIVE='7b53a7a73e2e77ec79071e06731db0418a56cc117d79586e11bc7a7c9284c02c'
A64='9566a13e0e6cdb64b65dd1d21dd4f5b030e1b37786efb7b3aad1b89462c2e999'
REFERENCE='77ac105a79697e5564d7472d3f3432ee4cabd33777315be96cb03ed4ea5eb823'


def views(folder,r):
    data=zlib.decompress((folder/pin(r['path'].encode())).read_bytes())
    a,b=data[:r['normal']],data[r['normal']:]
    need(pin(a)==r['v1'] and pin(b)==r['v2'] and len(b)==r['compact'],r['path'])
    return a,b


def run(x86,arm,qemu,folder):
    fixed(qemu,QEMU)
    fixed(x86,X86)
    fixed(arm,STATUS)
    report=json.loads(fixed(HERE/'source.json',REFERENCE))
    need(report['head']==REF and report['driver']==pin((HERE/'canonical.py').read_bytes()),'reference')
    code=fixed(HERE/'compact.hepta',SOURCE)
    checked=asm.assemble_program(code)
    need(checked.sha256==CORE,'formatter')
    rows=[r for r in report['rows'] if r['kind']=='assembly']
    with TemporaryDirectory() as temp:
        commands=[]
        for target,compiler,digest in [('x86',[x86],NATIVE),('a64',[qemu,arm],A64)]:
            rc,image=emit(compiler,code,temp)
            need(not rc and pin(image)==digest,target)
            tool=Path(temp)/target
            tool.write_bytes(image)
            tool.chmod(0o500)
            commands.append(compiler[:-1]+[tool])
        invalid=[b'',b'hia-asm.v1 ',b'hia-asm.v1 X',b'wrong-asm.v1 X\n',code,b'hia-asm.v1 A\nfn f\n']
        for cmd in commands:
            for src in invalid:
                need(emit(cmd,src,temp)==(2,b''),'invalid header or missing entry')
        def one(r):
            a,b=views(folder,r)
            for cmd in commands:
                rc,y=emit(cmd,a,temp)
                if y!=b or rc:
                    first=next((i for i in range(min(len(y),len(b))) if y[i]!=b[i]),min(len(y),len(b)))
                    raise ValueError((r['path'],cmd[-1].name,rc,first,y[first:first+75],b[first:first+75]))
            return [r['path'],r['v1'],r['v2'],r['core']]
        seen=[]
        with ThreadPoolExecutor(max_workers=3) as workers:
            for i,r in enumerate(workers.map(one,rows)):
                seen.append(r)
                if not i%50:
                    print(i,r[0],file=sys.stderr,flush=True)
        # Rebuild this tool with the short form it produces from its own canonical source.
        wire=asm.render_assembly(checked).encode()
        compact=emit(commands[0],wire,temp)[1]
        need(compact==emit(commands[1],wire,temp)[1] and
             asm.assemble_program(compact).canonical_bytes==checked.canonical_bytes,'self')
        for compiler,expected in (([x86],NATIVE),([qemu,arm],A64)):
            for src in [wire,compact]:
                rc,image=emit(compiler,src,temp)
                need(not rc and pin(image)==expected,'rebuilt')
    return dict(schema='hia.experimental.compact-replay.v1',status='PASS',snapshot=REF,reference=REFERENCE,
                driver=pin(Path(__file__).read_bytes()),emulator=QEMU,core=CORE,source=SOURCE,x86=NATIVE,arm=A64,
                files=len(seen),pairs=len(seen),invalid_each=len(invalid),self_normal=pin(wire),
                self_compact=pin(compact),self_rebuilt=4,complete_compiler_proof=False,
                physical_arm=False,user_code_executed=False,totals=report['totals'],transforms=report['transforms'],
                ordered=pin(json.dumps(seen,sort_keys=True,separators=(',',':')).encode()))


if __name__=='__main__':
    print(json.dumps(run(*(Path(p).resolve() for p in sys.argv[1:])),sort_keys=True,indent=2))
