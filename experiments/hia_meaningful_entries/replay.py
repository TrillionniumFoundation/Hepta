"""Only compile and call the fixed, admitted HIA inputs selected in samples.py."""
from concurrent.futures import ProcessPoolExecutor
from hashlib import sha256
from pathlib import Path
from unittest.mock import patch
import argparse
import json
import os
import platform
import struct
import sys
import tempfile

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import author
import samples

PARENT = 'c6303adaae5df83ad5a36f8f75452ede9e12d6792e8d2d6f47cb5eb9b3fa7c6c'
PRIOR = 'e372a9035401ef55c4ba1f0ea6c2aea4e08fb04327015c00dbebe714762af499'
WIRE = 'a37c708bc21f2bacab27f13f88f849052efde0efd14879d8d1a0d5fdcfd7e9cd'
WIRE_IMAGE = '2c921c8366cd904a76862725c49dc100085546d0579ff41113a149db1393675a'
MIB = 1 << 20


def require(ok,detail):
    if not ok:
        raise ValueError(detail)


def digest(data):
    return sha256(data).hexdigest()


def pin(path,sha):
    raw=path.read_bytes()
    require(digest(raw)==sha,str(path))
    return raw


def load(prior):
    pin(prior/'replay_entries.py',PARENT)
    sys.path.insert(0,str(prior))
    import replay_entries
    return replay_entries


def initialize(prior,root,allocator,scratch):
    global e
    e=load(prior)
    e.init(root,allocator,scratch)
    pin(scratch/'wire',WIRE_IMAGE)


def vm(ref,test):
    from hepta.hia_program_runtime import _Machine,_View,_Owner
    machine=_Machine(ref,3_000_000,MIB,None,128)
    s=_Owner(-1,bytearray(test.data))
    o=_Owner(-2,bytearray(test.out))
    w=_Owner(-3,bytearray(test.work))
    w.data[:len(test.initial)] = test.initial
    result,=machine.invoke(next(iter(machine.functions.values())),[_View(s,False),_View(o,True),_View(w,True)])
    require(s.data==test.data and 0<=result<1<<32,'VM signature')
    return result,bytes(o.data[:test.a]),bytes(w.data[:test.b]),machine.steps


def observe(raw,test,reference,ordinary,wide):
    k,o,w,a,b=len(test.initial),test.out,test.work,test.a,test.b
    result,output,state,_=reference
    require((len(test.data)>0 or test.group=='nullary') and k+len(test.data)<=8*MIB and k<=w<=16*MIB and b<=w and
            0<=a<=o<=8*MIB and 0<=b and a+b+4<=8*MIB,'invalid trial size')
    request = struct.pack('<6Q',k,o,w,a,b,a+b+4)+raw
    image=e.build(e.SCRATCH/'wire',request)
    require(image==author.assemble(k,o,w,a,b)+raw,'adapter readback')
    program=e.filtered(image)
    with tempfile.TemporaryDirectory(dir=e.SCRATCH) as name:
        p=e.private(Path(name)/'observe',program)
        pin(p,digest(program))
        child=e.limited_entry(p,test.initial+test.data,False)
        require(child.returncode==0 and not child.stderr and
                child.stdout==output+state+struct.pack('<I',result),'native output, state or u32 mismatch')
        ordinary_run = (not k and (o,w)==((MIB,3*MIB) if wide else (8*MIB,16*MIB)) and
                        result <= a and result <= o)
        if ordinary_run:
            app=e.private(Path(name)/'entry',ordinary)
            pin(app,digest(ordinary))
            child=e.limited_entry(app,test.data,wide)
            require(child.returncode==0 and not child.stderr and child.stdout==output[:result],
                    'ordinary executable mismatch')
    return dict(adapter=digest(program),ordinary=ordinary_run)


def item(pair):
    path=pair['path']
    label='-'
    try:
        src=pin(e.ROOT/path,pair['v1_sha256'])
        wide=pair['command']==['exec-wide']
        ref=e.admit(src,wide)
        ordinary,raw=e.package(pair,src,wide)
        require(digest(ordinary)==pair['ordinary'],'ordinary final ELF differs')
        records=[]
        for test in samples.cases(path,e.ROOT):
            label=test.label
            reference=vm(ref,test)
            result,out,state,ticks=reference
            facts=samples.check(test,result,out,state)
            observed=observe(raw,test,reference,ordinary,wide)
            if test.next_state is not None:
                test.next_state.append(state)
            records.append(dict(case=label,group=test.group,input=digest(test.data),bytes=len(test.data),
                                initial=digest(test.initial),capacity=[test.out,test.work],capture=[test.a,test.b],
                                output=digest(out),workspace=digest(state),u32=result,vm_ticks=ticks,
                                **observed,facts=facts))
        require(records and any(r['group']!='negative' for r in records),'empty selection')
        return dict(path=path,object=pair['sha256'],elf=pair['ordinary'],checks=records)
    except Exception as err:
        return dict(path=path,case=label,error=repr(err)[:360])


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for name in ('compiler','allocator','entries','ledger','scratch','root'):
        p.add_argument('--'+name,required=True,type=lambda s:Path(s).resolve(strict=True))
    p.add_argument('--jobs',type=int,choices=(1,2),default=2)
    args=p.parse_args()
    require(sys.platform=='linux' and platform.machine()=='x86_64' and os.sysconf('SC_PAGESIZE')==4096,
            'Linux x86-64 with 4 KiB pages required')
    base=load(args.entries)
    ledger=[json.loads(line) for line in pin(args.ledger,base.LEDGER).splitlines()]
    prior={r['path']:r['elf'] for r in map(json.loads,pin(args.entries/'entries.jsonl',PRIOR).splitlines())
           if len(r['checks'])==1}
    pin(args.root/'tools/generate_hia_selfhost_keyword_modules.py',
        'f3b8595229ce941fd41d853d04e85037e8b1304e89b3b26622c31fcc28a934a5')
    pin(args.root/'hepta/hia_agent_contract.py','d34a7f327ba6ae98b6a737f0cda77ea28052063aa3144d316df1b9f488039c87')
    pin(args.root/'hepta/hia_agent_data_json_native.py',
        '1a1539bd66536aa118ce36ae817d17a716a6a2cde60a05d1524c5b42271bf505')
    sys.path.insert(0,str(args.root))
    selected=[dict(r,ordinary=prior[r['path']]) for r in ledger if r['path'] in prior and samples.select(r['path'],args.root)]
    require(len(prior)==409 and len(selected)==131,'unknown prior scope')
    pin(args.allocator/'limits.py','f44e1ad2bca8dc41041061dc075e94f9d4421b20d329438b5b9df031eb6d0c26')
    pin(args.root/'tools/generate_hia_native_filter.py','28ab8964f5ff1531cdf035abdc1eae1466b7297a563931f2925b602ca0aec480')
    pin(args.root/'hepta/hia_agent_assembly.py','2c7c2a62ec3a118f7118bc586adc6dd53ce38c9a51f7997548a0f887c9b6f2a7')
    pin(args.root/'hepta/hia_program_runtime.py','db118314608168799a0d2c1210cec04ba38981a329e8da6cf4debcd07b267aa0')
    pin(args.root/'docs/HIA_AGENT_NATIVE_TOOL_CATALOG.json',samples.CATALOG)
    sys.path.insert(0,str(args.allocator))
    with tempfile.TemporaryDirectory(dir=args.scratch) as tmp,patch.dict(os.environ,{},clear=True):
        scratch=Path(tmp)
        compiler=base.private(scratch/'compiler',pin(args.compiler,base.COMPILER))
        pack=pin(args.root/'examples/hia_bootstrap/native_filter_packer.hepta',
                 '63ec799f8b427e089c2a66bc345c1ca1ed6b022c12e6af5bfebd6953d66b4c2d')
        pack=pack.replace(b' native_filter_packer\n',b' selfhost_exec\n',1)
        wire=pin(HERE/'wire.hepta',WIRE)
        require(wire==author.source().encode(),'different HIA authoring')
        for name,source,sha in [('packer',pack,base.PACKER),
                                ('observer',pin(args.entries/'observe.hepta',base.SOURCE),base.OBSERVER),
                                ('wire',wire,WIRE_IMAGE)]:
            output=base.build(compiler,source)
            require(digest(output)==sha,name)
            base.private(scratch/name,output)
        bad=[]
        with ProcessPoolExecutor(max_workers=args.jobs,initializer=initialize,
            initargs=(args.entries,args.root,args.allocator,scratch)) as workers:
            for row in workers.map(item,selected):
                if 'error' in row:
                    bad.append(row['path'])
                print(json.dumps(row,sort_keys=True,separators=(',',':')),flush=True)
        require(not bad,bad)


if __name__ == '__main__':
    main()
