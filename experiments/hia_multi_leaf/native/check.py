"""Check every ordered +/- plan for 2–6 SysV byte arguments, from HIA to ELF."""
from itertools import product
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT))
from experiments.hia_multi_leaf.build import (PIN, FUSED, EMITTER, PLANS, POLICY, _explicit_selection,
    assemble_program, digest, invoke, link, read, require, source, verify)
from hepta.hia_machine_elf import _reference_write_elf_object

OBJECT = '76bbbeb3ae20010b78065335b7536351d0486ffe30540d500ed5556f6a74f79d'
SOURCE = 'e660b129e6ae9b558d43a14c460d33cef6b194867c8a3b731b2b3015d370c1ea'


def core_for(plan):
    n = (len(plan)+1)//2
    names = iter('add' if op=='+' else 'sub' for op in plan[1::2])
    text = re.sub(r'int\.(?:add|sub)\.wrap',lambda _: 'int.'+next(names)+'.wrap',source(n).decode())
    return assemble_program(text.encode())


def run(classic, fused, work):
    _explicit_selection()
    raw = read(HERE/'object.hepta')
    require(digest(raw)==SOURCE, 'source')
    admitted = assemble_program(raw)
    tools = [read(tool) for tool in (classic,fused)]
    require(list(map(digest, tools))==[PIN,FUSED], 'unrecognized assembler')
    emitter, second = [invoke(tool, raw, work) for tool in tools]
    require(emitter==second and digest(emitter)==OBJECT, 'native object producer identity')
    reference = invoke(tools[0], read(HERE.parent/'emit.hepta'), work)
    require(digest(reference)==EMITTER,'original raw emitter')
    measured = json.loads(read(HERE.parent/'proof.json'))
    ld = Path(shutil.which('ld') or '').resolve(strict=True)
    ld_pin = digest(ld.read_bytes())
    baseline = {r['plan']:r['fold'] for r in measured['rows']}
    require(tuple(baseline)==PLANS,'matched reference set')
    observations = []
    for n in range(2,7):
        for signs in product('+-',repeat=n-1):
            plan='a'+''.join(x+y for x,y in zip(signs,'bcdef'[:n-1],strict=True))
            body=invoke(reference,plan.encode(),work)
            require(len(body)==8+n*3, 'code size')
            variants={}
            for name in ('combine','X','_3','N_'+'a'*190):
                packet=(plan+':'+name).encode()
                obj=invoke(emitter,packet,work)
                symbol={'name':name,'offset':0,'size':len(body),'global':True}
                ref=_reference_write_elf_object(body,[symbol],[])
                require(obj==ref and len(obj)<=872, 'text or ELF container mismatch')
                variants[str(len(name))]=digest(obj)
                if name=='combine':
                    core=core_for(plan)
                    stamp='check'+str(len(observations))
                    elf=link(work,stamp,ld,obj)
                    result=verify(core,work,stamp,obj,elf,n,POLICY)
                    require(result['subject']['object_sha256']==digest(obj),'subject')
                    if plan in baseline:
                        prior=baseline[plan]
                        require(prior['subject']==result['subject'] and prior['queries']==result['queries'],
                                'measured artifact changed')
            observations.append(dict(plan=plan,variants=variants,core=core.sha256,
                elf=digest(elf),queries=result['queries'],text_bytes=len(body)))
    require(len(observations)==62 and digest(ld.read_bytes())==ld_pin, 'completeness')
    tool=work/'object'
    tool.write_bytes(emitter)
    tool.chmod(0o500)
    bad=[b'',b'a:x',b'a+b',b'a+b:',b'a+:x',b'a+a:X',b'b+a:x',b'a*b:x',b'a+c:x',b'a+b:0',
         b'a+b:f:',b'a+b:x ',b'a+b:x\n',b'a+b:x\0',b'a+b:\x80',b'a+b+x:x',b'a+b:1x',
         b'a+b+c+d+e+f+g:x',b'a+b:'+b'Z'*193,b'a+b+c+d+e+f:'+b'X'*193]
    for wire in bad:
        r=subprocess.run([tool],cwd=work,env={'PATH':''},input=wire,capture_output=True,timeout=5)
        require(r.returncode==2 and not r.stdout and not r.stderr, 'malformed plan or identifier')
    return dict(schema='hia.experimental.multi-leaf-et-rel.v1',assembler=PIN,fused=FUSED,
                source=SOURCE,core=admitted.sha256,encoder=OBJECT,encoder_bytes=len(emitter),
                producer='HIA',raw_reference=EMITTER,linker=ld_pin,reference_objects=len(observations)*4,
                measured_unchanged=len(baseline),diagnostics=[wire.hex() for wire in bad],
                rows=observations,checker=digest(read(Path(__file__))),executed_proposals=False,
                solver_queries=sum(len(v['queries']) for v in observations))


if __name__=='__main__':
    with TemporaryDirectory() as path:
        print(json.dumps(run(*(Path(p).resolve(strict=True) for p in sys.argv[1:]),Path(path)),
                         sort_keys=True,indent=2))
